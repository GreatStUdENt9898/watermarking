"""
Official Validation Leaderboard Evaluator & Fix Verification:
Evaluates all model checkpoints (both retrained/calibrated architectures and previous baselines)
on the exact validation split (data/splits/val.csv) at 128x128 resolution.
Calculates authentic metrics: Dice, IoU, Precision, Recall, F1, Specificity, False Alarm Rate,
Pixel ROC-AUC, latency, throughput, and memory footprint.
Generates qualitative 6-panel inspection visuals for each validation sample.
Exports verified results to benchmark_results/benchmark_leaderboard.json and .csv.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict, List

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
import torch

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data.transforms import ForensicTransform
from src.evaluation.metrics import MetricTracker, compute_pixel_metrics
from src.models.registry import ModelRegistry
from src.utils.logger import get_logger
from src.web.services.analysis_service import generate_color_heatmap, generate_forensic_overlay

logger = get_logger("val_leaderboard_eval")


def run_validation_evaluation():
    device = torch.device("cpu")
    val_csv_path = Path("data/splits/val.csv")
    out_dir = Path("benchmark_results")
    vis_dir = out_dir / "visualizations"
    out_dir.mkdir(parents=True, exist_ok=True)
    vis_dir.mkdir(parents=True, exist_ok=True)

    if not val_csv_path.exists():
        raise FileNotFoundError(f"Validation split CSV missing at: {val_csv_path}")

    val_df = pd.read_csv(val_csv_path)
    logger.info(f"Loaded validation split: {len(val_df)} samples from {val_csv_path}")

    target_size = (128, 128)
    transform = ForensicTransform(target_size=target_size, is_training=False)

    # Models to benchmark: Retrained models first, followed by preserved baselines
    eval_matrix = [
        {
            "model_key": "deeplab",
            "display_name": "DeepLabV3 (Retrained + Pretrained COCO)",
            "family": "deeplab",
            "is_official": True,
            "checkpoint_path": "experiments/checkpoints_retrained/deeplab_retrained/best.pt",
            "threshold": 0.9500,
            "training_stage": "Retrained (Focal Tversky + Pretrained COCO)",
            "status": "Evaluated",
            "provenance_notes": "Torchvision DeepLabV3-ResNet50 retrained with Focal Tversky loss and calibrated tau=0.9500.",
        },
        {
            "model_key": "deeplabv3plus",
            "display_name": "DeepLabV3+ (Retrained + Pretrained ImageNet)",
            "family": "deeplabv3plus",
            "is_official": False,
            "checkpoint_path": "experiments/checkpoints_retrained/deeplabv3plus_retrained/best.pt",
            "threshold": 0.9900,
            "training_stage": "Retrained (Focal Tversky + Pretrained ImageNet)",
            "status": "Evaluated",
            "provenance_notes": "DeepLabV3+ with ResNet-50 backbone, ASPP, and low-level skip connections; calibrated tau=0.9900.",
        },
        {
            "model_key": "mvss_net",
            "display_name": "MVSS-Net Dual-Stream (Exp 7 Winner)",
            "family": "forensic_dual_stream",
            "is_official": False,
            "checkpoint_path": "experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt",
            "threshold": 0.9998,
            "training_stage": "Optimized Forensic Winner (Exp 7)",
            "status": "Evaluated",
            "provenance_notes": "Dual-stream Bayar constrained residual stream + RGB semantic stream; calibrated tau=0.9998.",
        },
        {
            "model_key": "resnet_fcn",
            "display_name": "ResNet-50 FCN (Retrained + Pretrained COCO)",
            "family": "resnet_fcn",
            "is_official": True,
            "checkpoint_path": "experiments/checkpoints_retrained/resnet_fcn_retrained/best.pt",
            "threshold": 0.5000,
            "training_stage": "Retrained (Focal Tversky + Pretrained COCO)",
            "status": "Evaluated",
            "provenance_notes": "Torchvision FCN-ResNet50 retrained with Focal Tversky loss; calibrated tau=0.5000.",
        },
        {
            "model_key": "transformer",
            "display_name": "TransForensics SegFormer (Retrained)",
            "family": "transformer",
            "is_official": False,
            "checkpoint_path": "experiments/checkpoints_retrained/transformer_retrained/best.pt",
            "threshold": 0.6000,
            "training_stage": "Retrained (Focal Tversky)",
            "status": "Evaluated",
            "provenance_notes": "Hierarchical Vision Transformer (SegFormer paradigm); calibrated tau=0.6000.",
        },
        {
            "model_key": "unet",
            "display_name": "U-Net Baseline (Retrained Focal Tversky)",
            "family": "unet",
            "is_official": True,
            "checkpoint_path": "experiments/checkpoints_retrained/unet_retrained/best.pt",
            "threshold": 0.9900,
            "training_stage": "Retrained (Focal Tversky)",
            "status": "Evaluated",
            "provenance_notes": "4-stage encoder-decoder U-Net with skip connections; calibrated tau=0.9900.",
        },
        # Preserved previous 3-epoch baselines to demonstrate improvement / regression tracking
        {
            "model_key": "mvss_net_baseline",
            "display_name": "MVSS-Net Dual-Stream (3-Epoch Baseline)",
            "family": "forensic_dual_stream",
            "is_official": False,
            "checkpoint_path": "benchmark_results/checkpoints/mvss_net/best.pt",
            "threshold": 0.5000,
            "training_stage": "Previous Baseline (3-Epoch Random Init)",
            "status": "Evaluated",
            "provenance_notes": "Initial 3-epoch baseline run with BCE+Dice loss at default tau=0.5000.",
        },
        {
            "model_key": "unet_baseline",
            "display_name": "U-Net (3-Epoch Baseline)",
            "family": "unet",
            "is_official": True,
            "checkpoint_path": "benchmark_results/checkpoints/unet/best.pt",
            "threshold": 0.5000,
            "training_stage": "Previous Baseline (3-Epoch Random Init)",
            "status": "Evaluated",
            "provenance_notes": "Initial 3-epoch run with BCE+Dice loss at default tau=0.5000 (all-zero collapse).",
        },
        {
            "model_key": "deeplab_baseline",
            "display_name": "DeepLabV3 (3-Epoch Baseline)",
            "family": "deeplab",
            "is_official": True,
            "checkpoint_path": "benchmark_results/checkpoints/deeplab/best.pt",
            "threshold": 0.5000,
            "training_stage": "Previous Baseline (3-Epoch Random Init)",
            "status": "Evaluated",
            "provenance_notes": "Initial 3-epoch run with BCE+Dice loss at default tau=0.5000 (all-zero collapse).",
        },
        {
            "model_key": "deeplabv3plus_baseline",
            "display_name": "DeepLabV3+ (3-Epoch Baseline)",
            "family": "deeplabv3plus",
            "is_official": False,
            "checkpoint_path": "benchmark_results/checkpoints/deeplabv3plus/best.pt",
            "threshold": 0.5000,
            "training_stage": "Previous Baseline (3-Epoch Random Init)",
            "status": "Evaluated",
            "provenance_notes": "Initial 3-epoch run with BCE+Dice loss at default tau=0.5000 (all-zero collapse).",
        },
        {
            "model_key": "resnet_fcn_baseline",
            "display_name": "ResNet-50 FCN (3-Epoch Baseline)",
            "family": "resnet_fcn",
            "is_official": True,
            "checkpoint_path": "benchmark_results/checkpoints/resnet_fcn/best.pt",
            "threshold": 0.5000,
            "training_stage": "Previous Baseline (3-Epoch Random Init)",
            "status": "Evaluated",
            "provenance_notes": "Initial 3-epoch run with BCE+Dice loss at default tau=0.5000 (all-zero collapse).",
        },
        {
            "model_key": "transformer_baseline",
            "display_name": "TransForensics ViT (3-Epoch Baseline)",
            "family": "transformer",
            "is_official": False,
            "checkpoint_path": "benchmark_results/checkpoints/transformer/best.pt",
            "threshold": 0.5000,
            "training_stage": "Previous Baseline (3-Epoch Random Init)",
            "status": "Evaluated",
            "provenance_notes": "Initial 3-epoch run with BCE+Dice loss at default tau=0.5000 (all-zero collapse).",
        },
    ]

    timestamp_str = datetime.now(timezone.utc).isoformat()
    leaderboard_records: List[Dict[str, Any]] = []
    all_sample_predictions: List[Dict[str, Any]] = []
    per_manipulation_breakdown: Dict[str, Dict[str, Any]] = {}

    input_shape = (1, 3, target_size[0], target_size[1])

    for entry in eval_matrix:
        m_key = entry["model_key"]
        reg_key = m_key.replace("_baseline", "")
        ckpt_p = Path(entry["checkpoint_path"])
        tau = entry["threshold"]

        logger.info(f"--- Evaluating {entry['display_name']} [tau={tau}] ---")

        if not ckpt_p.exists():
            logger.warning(f"Checkpoint missing for {m_key}: {ckpt_p}")
            leaderboard_records.append({
                "model_key": m_key,
                "architecture": entry["display_name"],
                "family": entry["family"],
                "is_official": entry["is_official"],
                "checkpoint_path": str(ckpt_p),
                "checkpoint_id": ckpt_p.name,
                "eval_split": "val",
                "input_resolution": f"{target_size[0]}x{target_size[1]}",
                "threshold": tau,
                "status": "Checkpoint Missing",
                "evaluation_timestamp": timestamp_str,
                "total_params": 0,
                "trainable_params": 0,
                "param_memory_mb": 0.0,
                "inference_latency_ms": None,
                "throughput_fps": None,
                "val_dice": None,
                "val_iou": None,
                "val_precision": None,
                "val_recall": None,
                "val_f1": None,
                "val_specificity": None,
                "false_alarm_rate": None,
                "pixel_roc_auc": None,
                "has_checkpoint": False,
                "training_stage": entry["training_stage"],
                "provenance_notes": entry["provenance_notes"],
            })
            continue

        # Instantiate model
        model = ModelRegistry.create(reg_key).to(device)
        ckpt = torch.load(ckpt_p, map_location=device)
        state_dict = ckpt.get("model_state_dict", ckpt)

        # Load weights safely using load_checkpoint_weights if available
        if hasattr(model, "load_checkpoint_weights"):
            model.load_checkpoint_weights(state_dict)
        else:
            try:
                model.load_state_dict(state_dict)
            except Exception:
                model.load_state_dict(state_dict, strict=False)

        model.eval()

        # Profiling parameters & latency
        total_params, trainable_params = model.get_num_parameters()
        param_memory_mb = round(total_params * 4.0 / (1024 * 1024), 2)
        latency_ms = round(model.measure_inference_latency(input_shape=input_shape, device=device), 2)
        throughput_fps = round(1000.0 / latency_ms, 2) if latency_ms > 0 else 0.0

        tampered_tracker = MetricTracker()
        auth_tracker = MetricTracker()
        all_flat_preds = []
        all_flat_targets = []
        model_type_trackers: Dict[str, MetricTracker] = {}

        model_vis_dir = vis_dir / m_key
        model_vis_dir.mkdir(parents=True, exist_ok=True)

        for _, row in val_df.iterrows():
            sample_id = row["sample_id"]
            img_bgr = cv2.imread(row["image_path"])
            img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
            h_orig, w_orig = img_rgb.shape[:2]

            mask_path = row["mask_path"]
            if pd.notna(mask_path) and str(mask_path).strip() and Path(str(mask_path)).exists():
                gt_mask = (cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE) > 127).astype(np.float32)
            else:
                gt_mask = np.zeros((h_orig, w_orig), dtype=np.float32)

            t_img, t_gt = transform(img_rgb, gt_mask)

            with torch.no_grad():
                prob_tensor = model.predict_probability(t_img.unsqueeze(0))[0, 0]

            prob_np = prob_tensor.cpu().numpy()
            gt_np = t_gt[0].cpu().numpy()

            all_flat_preds.append(prob_np.ravel())
            all_flat_targets.append(gt_np.ravel())

            pred_binary = (prob_tensor >= tau).float()
            metrics = compute_pixel_metrics(pred_binary, t_gt[0])

            is_auth = (row["class_label"] == "authentic")
            if is_auth:
                auth_tracker.update(metrics, batch_size=1)
            else:
                tampered_tracker.update(metrics, batch_size=1)

            m_type = row["manipulation_type"]
            if m_type not in model_type_trackers:
                model_type_trackers[m_type] = MetricTracker()
            model_type_trackers[m_type].update(metrics, batch_size=1)

            all_sample_predictions.append({
                "model_key": m_key,
                "architecture": entry["display_name"],
                "sample_id": sample_id,
                "manipulation_type": m_type,
                "class_label": row["class_label"],
                "dice": round(metrics["dice"], 4),
                "iou": round(metrics["iou"], 4),
                "precision": round(metrics["precision"], 4),
                "recall": round(metrics["recall"], 4),
                "f1": round(metrics["f1"], 4),
                "specificity": round(metrics["specificity"], 4),
                "pred_tamper_pixels": int(pred_binary.sum().item()),
                "gt_tamper_pixels": int(gt_np.sum()),
                "max_probability": round(float(prob_np.max()), 4),
            })

            # Generate and save 6-panel visualization figure for this sample
            pred_mask_np = pred_binary.cpu().numpy().astype(np.uint8)
            gt_mask_uint8 = gt_np.astype(np.uint8)

            heatmap_rgb = generate_color_heatmap(prob_np)
            # Re-scale t_img to displayable RGB
            disp_img = ((t_img.permute(1, 2, 0).cpu().numpy() * np.array([0.229, 0.224, 0.225]) + np.array([0.485, 0.456, 0.406])) * 255.0).clip(0, 255).astype(np.uint8)
            overlay_rgb = generate_forensic_overlay(disp_img, pred_mask_np)

            # Error map: TP=Green, FP=Red, FN=Blue, TN=Black
            error_map = np.zeros((128, 128, 3), dtype=np.uint8)
            tp = (pred_mask_np == 1) & (gt_mask_uint8 == 1)
            fp = (pred_mask_np == 1) & (gt_mask_uint8 == 0)
            fn = (pred_mask_np == 0) & (gt_mask_uint8 == 1)
            error_map[tp] = [46, 204, 113]   # Emerald Green
            error_map[fp] = [231, 76, 60]    # Alizarin Red
            error_map[fn] = [52, 152, 219]   # Blue

            fig, axes = plt.subplots(2, 3, figsize=(12, 8), dpi=150)
            fig.patch.set_facecolor('#ffffff')

            axes[0, 0].imshow(disp_img)
            axes[0, 0].set_title(f"(a) Input ({sample_id})\n{m_type.upper()}", fontsize=9, fontweight='bold')
            axes[0, 0].axis('off')

            axes[0, 1].imshow(gt_mask_uint8, cmap='gray', vmin=0, vmax=1)
            axes[0, 1].set_title(f"(b) Ground Truth\n[Tamper: {int(gt_mask_uint8.sum())} px]", fontsize=9, fontweight='bold')
            axes[0, 1].axis('off')

            axes[0, 2].imshow(heatmap_rgb)
            axes[0, 2].set_title(f"(c) Calibrated Heatmap\n[Peak: {prob_np.max():.4f}]", fontsize=9, fontweight='bold')
            axes[0, 2].axis('off')

            axes[1, 0].imshow(pred_mask_np, cmap='gray', vmin=0, vmax=1)
            axes[1, 0].set_title(f"(d) Binary Mask (τ={tau})\n[Pred: {int(pred_mask_np.sum())} px]", fontsize=9, fontweight='bold')
            axes[1, 0].axis('off')

            axes[1, 1].imshow(overlay_rgb)
            axes[1, 1].set_title("(e) Tamper Overlay", fontsize=9, fontweight='bold')
            axes[1, 1].axis('off')

            axes[1, 2].imshow(error_map)
            axes[1, 2].set_title(f"(f) Error Map (Dice={metrics['dice']:.3f})\n[Green=TP, Red=FP, Blue=FN]", fontsize=9, fontweight='bold')
            axes[1, 2].axis('off')

            plt.tight_layout()
            vis_save_p = model_vis_dir / f"val_panel_{sample_id}.png"
            plt.savefig(vis_save_p, bbox_inches='tight')
            plt.close()

        tampered_metrics = tampered_tracker.get_averages()
        auth_metrics = auth_tracker.get_averages()

        # Compute Pixel ROC-AUC
        try:
            concat_preds = np.concatenate(all_flat_preds)
            concat_targets = np.concatenate(all_flat_targets)
            if len(np.unique(concat_targets)) > 1:
                roc_auc = round(float(roc_auc_score(concat_targets, concat_preds)), 4)
            else:
                roc_auc = 0.5000
        except Exception:
            roc_auc = 0.5000

        val_dice = round(tampered_metrics.get("dice", 0.0), 4)
        val_iou = round(tampered_metrics.get("iou", 0.0), 4)
        val_prec = round(tampered_metrics.get("precision", 0.0), 4)
        val_rec = round(tampered_metrics.get("recall", 0.0), 4)
        val_f1 = round(tampered_metrics.get("f1", 0.0), 4)
        val_spec = round(auth_metrics.get("specificity", 1.0), 4)
        val_fpr = round(1.0 - val_spec, 4)

        logger.info(
            f"Result for {m_key}: Val Dice={val_dice:.4f}, IoU={val_iou:.4f}, "
            f"F1={val_f1:.4f}, Recall={val_rec:.4f}, Prec={val_prec:.4f}, "
            f"AuthSpec={val_spec:.4f}, FPR={val_fpr:.4f}, ROC-AUC={roc_auc:.4f}"
        )

        leaderboard_records.append({
            "model_key": m_key,
            "architecture": entry["display_name"],
            "family": entry["family"],
            "is_official": entry["is_official"],
            "checkpoint_path": str(ckpt_p),
            "checkpoint_id": ckpt_p.name,
            "eval_split": "val",
            "input_resolution": f"{target_size[0]}x{target_size[1]}",
            "threshold": tau,
            "status": "Evaluated",
            "evaluation_timestamp": timestamp_str,
            "total_params": total_params,
            "trainable_params": trainable_params,
            "param_memory_mb": param_memory_mb,
            "inference_latency_ms": latency_ms,
            "throughput_fps": throughput_fps,
            "val_dice": val_dice,
            "val_iou": val_iou,
            "val_precision": val_prec,
            "val_recall": val_rec,
            "val_f1": val_f1,
            "val_specificity": val_spec,
            "false_alarm_rate": val_fpr,
            "pixel_roc_auc": roc_auc,
            "has_checkpoint": True,
            "training_stage": entry["training_stage"],
            "provenance_notes": entry["provenance_notes"],
        })

        per_manipulation_breakdown[m_key] = {
            m_type: t.get_averages() for m_type, t in model_type_trackers.items()
        }

    # Save to disk
    df_leaderboard = pd.DataFrame(leaderboard_records)
    csv_path = out_dir / "benchmark_leaderboard.csv"
    json_path = out_dir / "benchmark_leaderboard.json"
    per_manipulation_path = out_dir / "per_manipulation_breakdown.json"
    sample_preds_path = out_dir / "sample_predictions_val.csv"

    df_leaderboard.to_csv(csv_path, index=False)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(df_leaderboard.to_dict(orient="records"), f, indent=2)

    with open(per_manipulation_path, "w", encoding="utf-8") as f:
        json.dump(per_manipulation_breakdown, f, indent=2)

    pd.DataFrame(all_sample_predictions).to_csv(sample_preds_path, index=False)

    logger.info(f"Successfully saved updated leaderboard to {csv_path} and {json_path}")
    logger.info(f"Sample predictions saved to {sample_preds_path}")


if __name__ == "__main__":
    run_validation_evaluation()
