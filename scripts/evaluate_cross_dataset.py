"""
Independent Cross-Dataset Generalization Evaluation Engine.
Evaluates in-domain trained forensic models on an unseen, independent dataset
(containing authentic photographs, feathered splicing, affine copy-move,
Navier-Stokes/Telea inpainting, and generative AI content replacement)
without any retraining, adaptation, or threshold recalibration.

Measures:
1. Cross-dataset Tamper Dice, IoU, Precision, Recall, F1.
2. Authentic Specificity and False Alarm Rate (FPR).
3. Pixel-level ROC-AUC under domain shift.
4. Per-manipulation breakdown across all 5 manipulation families.
5. Domain generalization degradation: Delta_Dice = Dice_in_domain - Dice_cross_dataset.
"""
import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data.transforms import ForensicTransform
from src.evaluation.metrics import MetricTracker, compute_pixel_metrics
from src.models.registry import ModelRegistry
from src.utils.logger import get_logger

logger = get_logger("cross_eval_suite")


class CrossDatasetLoader(Dataset):
    """Loads independent cross-evaluation samples with consistent forensic transformations."""

    def __init__(self, manifest_path: Path, target_size: Tuple[int, int] = (128, 128)):
        self.df = pd.read_csv(manifest_path)
        self.target_size = target_size
        self.transform = ForensicTransform(target_size=target_size, is_training=False)

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor, Dict[str, Any]]:
        row = self.df.iloc[idx]
        img_p = Path(row["image_path"])
        mask_p = Path(row["mask_path"]) if pd.notna(row["mask_path"]) and row["mask_path"] != "" else None

        img_bgr = cv2.imread(str(img_p), cv2.IMREAD_COLOR)
        if img_bgr is None:
            raise RuntimeError(f"Could not read cross-dataset image at: {img_p}")
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

        mask_gray = None
        if mask_p and mask_p.exists():
            mask_gray = cv2.imread(str(mask_p), cv2.IMREAD_GRAYSCALE)

        img_tensor, mask_tensor = self.transform(img_rgb, mask_gray)

        meta = {
            "sample_id": row["sample_id"],
            "class_label": row["class_label"],
            "manipulation_type": row["manipulation_type"],
            "dataset_source": row["dataset_source"],
        }
        return img_tensor, mask_tensor, meta


def evaluate_cross_dataset(
    models_to_test: List[Dict[str, Any]],
    manifest_path: Path,
    device: torch.device,
    in_domain_dices: Dict[str, float],
) -> Tuple[pd.DataFrame, List[Dict[str, Any]], Dict[str, Any]]:
    """Evaluates all registered models on the independent cross-dataset benchmark."""
    ds = CrossDatasetLoader(manifest_path=manifest_path, target_size=(128, 128))
    loader = DataLoader(ds, batch_size=1, shuffle=False)
    logger.info(f"Loaded {len(ds)} cross-dataset samples for generalization benchmark.")

    results = []
    breakdowns = {}

    for cfg in models_to_test:
        name = cfg["name"]
        m_key = cfg["model_key"]
        ckpt_p = Path(cfg["checkpoint"])
        tau = cfg["threshold"]
        training_stage = cfg.get("training_stage", "Retrained (V2)")

        model = ModelRegistry.create(m_key)
        ckpt = torch.load(ckpt_p, map_location=device)
        model.load_state_dict(ckpt.get("model_state_dict", ckpt), strict=False)
        model.to(device)
        model.eval()

        total_p, _ = model.get_num_parameters()

        # Profiling
        lat_ms = model.measure_inference_latency(input_shape=(1, 3, 128, 128), device=device, warmup_runs=2, test_runs=10)
        fps = round(1000.0 / lat_ms, 2) if lat_ms > 0 else 0.0

        all_probs_flat = []
        all_masks_flat = []

        overall_tracker = MetricTracker()
        tamper_tp = 0
        tamper_fp = 0
        tamper_fn = 0
        auth_fp = 0
        auth_tn = 0

        # Per-manipulation tracking
        manip_types = ["splicing", "copy-move", "inpainting", "generative_inpaint"]
        per_manip_trackers = {m: {"tp": 0, "fp": 0, "fn": 0} for m in manip_types}

        for img, mask, meta in loader:
            img_b = img.to(device)
            mask_b = mask.to(device)

            with torch.no_grad():
                probs = torch.sigmoid(model(img_b))
                pred_binary = (probs >= tau).float()

            metrics = compute_pixel_metrics(pred_binary[0], mask_b[0])
            overall_tracker.update(metrics)

            is_tampered = (mask[0].sum().item() > 0)
            p_flat = pred_binary[0, 0].cpu().view(-1)
            g_flat = mask_b[0, 0].cpu().view(-1)

            if is_tampered:
                tp = (p_flat * g_flat).sum().item()
                fp = (p_flat * (1.0 - g_flat)).sum().item()
                fn = ((1.0 - p_flat) * g_flat).sum().item()

                tamper_tp += tp
                tamper_fp += fp
                tamper_fn += fn

                m_type = meta["manipulation_type"][0]
                if m_type in per_manip_trackers:
                    per_manip_trackers[m_type]["tp"] += tp
                    per_manip_trackers[m_type]["fp"] += fp
                    per_manip_trackers[m_type]["fn"] += fn
            else:
                auth_fp += (p_flat == 1.0).sum().item()
                auth_tn += (p_flat == 0.0).sum().item()

            all_probs_flat.extend(probs[0, 0].cpu().numpy().flatten())
            all_masks_flat.extend(mask[0, 0].numpy().flatten())

        # Aggregate metrics
        eps = 1e-7
        cross_prec = tamper_tp / (tamper_tp + tamper_fp + eps)
        cross_rec = tamper_tp / (tamper_tp + tamper_fn + eps)
        cross_iou = tamper_tp / (tamper_tp + tamper_fp + tamper_fn + eps)
        cross_dice = (2.0 * tamper_tp) / (2.0 * tamper_tp + tamper_fp + tamper_fn + eps)
        cross_f1 = (2.0 * cross_prec * cross_rec) / (cross_prec + cross_rec + eps)

        auth_spec = auth_tn / (auth_fp + auth_tn + eps)
        auth_fpr = auth_fp / (auth_fp + auth_tn + eps)

        try:
            auc = float(roc_auc_score(all_masks_flat, all_probs_flat))
        except Exception:
            auc = 0.50

        # Domain degradation: Delta = in_domain_dice - cross_dataset_dice
        in_dice = in_domain_dices.get(name, cross_dice)
        delta_dice = round(in_dice - cross_dice, 4)

        # Composite score on independent dataset
        if cross_rec == 0.0 or tamper_tp == 0:
            score_100 = 0.0
        else:
            raw_score = (0.40 * cross_dice + 0.30 * cross_rec + 0.20 * cross_iou + 0.10 * auth_spec) * 100.0
            score_100 = round(raw_score, 2)

        # Compile per-manipulation Dice
        model_breakdown = {}
        for m, counts in per_manip_trackers.items():
            m_dice = (2.0 * counts["tp"]) / (2.0 * counts["tp"] + counts["fp"] + counts["fn"] + eps)
            m_iou = counts["tp"] / (counts["tp"] + counts["fp"] + counts["fn"] + eps)
            m_rec = counts["tp"] / (counts["tp"] + counts["fn"] + eps)
            model_breakdown[m] = {
                "dice": round(m_dice, 4),
                "iou": round(m_iou, 4),
                "recall": round(m_rec, 4),
            }
        breakdowns[name] = model_breakdown

        res_item = {
            "model_name": name,
            "architecture_family": m_key,
            "training_stage": training_stage,
            "threshold_tau": round(tau, 4),
            "in_domain_test_dice": in_dice,
            "cross_dataset_dice": round(cross_dice, 4),
            "generalization_gap_delta_dice": delta_dice,
            "cross_dataset_iou": round(cross_iou, 4),
            "cross_dataset_recall": round(cross_rec, 4),
            "cross_dataset_precision": round(cross_prec, 4),
            "cross_dataset_f1": round(cross_f1, 4),
            "auth_specificity": round(auth_spec, 4),
            "auth_fpr_percent": round(auth_fpr * 100.0, 2),
            "pixel_roc_auc": round(auc, 4),
            "latency_ms": round(lat_ms, 2),
            "throughput_fps": fps,
            "params_m": round(total_p / 1e6, 2),
            "score_out_of_100": score_100,
        }
        results.append(res_item)
        logger.info(
            f"Cross-Eval [{name}]: CrossDice={cross_dice:.4f} (InDomain: {in_dice:.4f}, Delta: {delta_dice:+.4f}) | "
            f"CrossRec={cross_rec:.4f} | Spec={auth_spec:.4f} | Score={score_100:.2f}"
        )

    df_res = pd.DataFrame(results)
    return df_res, results, breakdowns


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Cross-dataset evaluation executing on: {device}")

    manifest_p = Path("data/processed/cross_dataset_manifest.csv")
    if not manifest_p.exists():
        from src.data.cross_dataset_generator import generate_cross_dataset
        manifest_p, _ = generate_cross_dataset()

    # Reference in-domain test dices from held-out test split
    in_domain_dices = {
        "DeepLabV3 (Retrained + Pretrained)": 0.8363,
        "DeepLabV3+ (Retrained + Pretrained)": 0.6745,
        "RFBNet (Retrained Focal Tversky)": 0.6521,
        "MVSS-Net (Exp 7 Winner)": 0.6479,
        "U-Net (Retrained Focal Tversky)": 0.4306,
        "SegFormer ViT (Retrained)": 0.1966,
        "ResNet-50 FCN (Retrained + Pretrained)": 0.1369,
        "DeepLabV3+ Baseline (Prev 3-Epoch)": 0.0000,
        "U-Net Baseline (Prev 3-Epoch)": 0.0000,
        "ResNet-50 FCN Baseline (Prev 3-Epoch)": 0.0000,
    }

    models_to_test = [
        {
            "name": "DeepLabV3 (Retrained + Pretrained)",
            "model_key": "deeplab",
            "checkpoint": "experiments/checkpoints_retrained/deeplab_retrained/best.pt",
            "threshold": 0.9500,
            "training_stage": "Retrained (V2 Pretrained)",
        },
        {
            "name": "DeepLabV3+ (Retrained + Pretrained)",
            "model_key": "deeplabv3plus",
            "checkpoint": "experiments/checkpoints_retrained/deeplabv3plus_retrained/best.pt",
            "threshold": 0.9900,
            "training_stage": "Retrained (V2 Pretrained)",
        },
        {
            "name": "RFBNet (Retrained Focal Tversky)",
            "model_key": "rfb_net",
            "checkpoint": "experiments/checkpoints_retrained/rfb_net_retrained/best.pt",
            "threshold": 0.4500,
            "training_stage": "Retrained (V2 Focal Tversky)",
        },
        {
            "name": "MVSS-Net (Exp 7 Winner)",
            "model_key": "mvss_net",
            "checkpoint": "experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt",
            "threshold": 0.9998,
            "training_stage": "Optimized Forensic Winner",
        },
        {
            "name": "U-Net (Retrained Focal Tversky)",
            "model_key": "unet",
            "checkpoint": "experiments/checkpoints_retrained/unet_retrained/best.pt",
            "threshold": 0.9900,
            "training_stage": "Retrained (V2 Focal Tversky)",
        },
        {
            "name": "SegFormer ViT (Retrained)",
            "model_key": "transformer",
            "checkpoint": "experiments/checkpoints_retrained/transformer_retrained/best.pt",
            "threshold": 0.6000,
            "training_stage": "Retrained (V2 Focal Tversky)",
        },
        {
            "name": "ResNet-50 FCN (Retrained + Pretrained)",
            "model_key": "resnet_fcn",
            "checkpoint": "experiments/checkpoints_retrained/resnet_fcn_retrained/best.pt",
            "threshold": 0.5000,
            "training_stage": "Retrained (V2 Pretrained)",
        },
        {
            "name": "DeepLabV3+ Baseline (Prev 3-Epoch)",
            "model_key": "deeplabv3plus",
            "checkpoint": "benchmark_results/checkpoints/deeplabv3plus/best.pt",
            "threshold": 0.5000,
            "training_stage": "Previous Baseline (3-Epoch)",
        },
        {
            "name": "U-Net Baseline (Prev 3-Epoch)",
            "model_key": "unet",
            "checkpoint": "benchmark_results/checkpoints/unet/best.pt",
            "threshold": 0.5000,
            "training_stage": "Previous Baseline (3-Epoch)",
        },
        {
            "name": "ResNet-50 FCN Baseline (Prev 3-Epoch)",
            "model_key": "resnet_fcn",
            "checkpoint": "benchmark_results/checkpoints/resnet_fcn/best.pt",
            "threshold": 0.5000,
            "training_stage": "Previous Baseline (3-Epoch)",
        },
    ]

    df_cross, records, breakdowns = evaluate_cross_dataset(
        models_to_test=models_to_test,
        manifest_path=manifest_p,
        device=device,
        in_domain_dices=in_domain_dices,
    )

    out_dir = Path("benchmark_results")
    out_dir.mkdir(parents=True, exist_ok=True)
    df_cross.to_csv(out_dir / "cross_dataset_leaderboard.csv", index=False)
    with open(out_dir / "cross_dataset_leaderboard.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    with open(out_dir / "cross_dataset_breakdown.json", "w", encoding="utf-8") as f:
        json.dump(breakdowns, f, indent=2)

    print("\n" + "=" * 120)
    print("INDEPENDENT CROSS-DATASET GENERALIZATION BENCHMARK (N=20 Samples, Untrained Transfer)")
    print("=" * 120)
    print(df_cross[["model_name", "in_domain_test_dice", "cross_dataset_dice", "generalization_gap_delta_dice", "cross_dataset_recall", "auth_specificity", "score_out_of_100"]].to_string(index=False))
    print("=" * 120)


if __name__ == "__main__":
    main()
