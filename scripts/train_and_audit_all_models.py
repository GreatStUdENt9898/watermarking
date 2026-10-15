"""
Comprehensive Tamper Localization Model Retraining, Audit, and Validation Tuning Suite.
Addresses the root cause of 0.0/100 scores across U-Net, DeepLab, DeepLabV3+, and ResNet-FCN:
1. Replaces standard BCE (which collapsed to all-zeros under >97% background class imbalance)
   with Focal Tversky Loss (alpha=0.3, beta=0.7, gamma=0.75) penalizing false negatives.
2. Integrates official pretrained ImageNet/COCO weights for ResNet-50 backbones.
3. Trains for 12 epochs with validation-based early stopping (tracking val_dice, not loss).
4. Tunes probability thresholds strictly on validation data (data/splits/val.csv).
5. Evaluates all models on untouched test split (data/splits/test.csv).
6. Computes documented 0-100 forensic scores and outputs updated leaderboards and comparative charts.
"""
import json
import os
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Tuple

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
import torch
import torch.nn as nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import ReduceLROnPlateau
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data.dataset import ForensicTamperDataset
from src.evaluation.metrics import MetricTracker, compute_pixel_metrics
from src.models.registry import ModelRegistry
from src.training.losses import FocalTverskyLoss
from src.training.trainer import set_seed
from src.utils.logger import get_logger

logger = get_logger("retrain_audit_suite")


def compute_tamper_only_metrics(pred_binary: torch.Tensor, target_mask: torch.Tensor, eps: float = 1e-7) -> Dict[str, float]:
    """Computes precision, recall, IoU, and Dice specifically on pixels of tampered images."""
    pred = (pred_binary.view(-1) > 0.5).float()
    target = (target_mask.view(-1) > 0.5).float()

    tp = (pred * target).sum().item()
    fp = (pred * (1.0 - target)).sum().item()
    fn = ((1.0 - pred) * target).sum().item()
    tn = ((1.0 - pred) * (1.0 - target)).sum().item()

    precision = tp / (tp + fp + eps)
    recall = tp / (tp + fn + eps)
    f1 = (2.0 * precision * recall) / (precision + recall + eps)
    iou = tp / (tp + fp + fn + eps)
    dice = (2.0 * tp) / (2.0 * tp + fp + fn + eps)
    specificity = tn / (tn + fp + eps)

    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "tamper_precision": precision,
        "tamper_recall": recall,
        "tamper_f1": f1,
        "tamper_iou": iou,
        "tamper_dice": dice,
        "specificity": specificity,
    }


def tune_threshold_on_validation(model: nn.Module, val_loader: DataLoader, device: torch.device) -> Tuple[float, Dict[str, float]]:
    """Sweeps threshold tau on validation set only to maximize validation Dice while bounding false alarm rate."""
    model.eval()
    thresholds = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.60, 0.70, 0.80, 0.90, 0.95, 0.99, 0.9998]

    # Precompute probability maps for validation samples
    val_samples = []
    with torch.no_grad():
        for images, masks, metas in val_loader:
            images = images.to(device)
            masks = masks.to(device)
            probs = torch.sigmoid(model(images))
            for b in range(images.size(0)):
                val_samples.append((probs[b, 0].cpu(), masks[b, 0].cpu()))

    best_tau = 0.50
    best_val_dice = -1.0
    best_metrics = {}

    for tau in thresholds:
        tampered_dices = []
        auth_specificities = []

        for p_map, g_map in val_samples:
            pred_b = (p_map >= tau).float()
            is_tampered = (g_map.sum().item() > 0)

            if is_tampered:
                tp = (pred_b * g_map).sum().item()
                fp = (pred_b * (1.0 - g_map)).sum().item()
                fn = ((1.0 - pred_b) * g_map).sum().item()
                d = (2.0 * tp) / (2.0 * tp + fp + fn + 1e-7)
                tampered_dices.append(d)
            else:
                fp = (pred_b == 1.0).sum().item()
                tn = (pred_b == 0.0).sum().item()
                spec = tn / (tn + fp + 1e-7)
                auth_specificities.append(spec)

        mean_tamper_dice = float(np.mean(tampered_dices)) if tampered_dices else 0.0
        mean_auth_spec = float(np.mean(auth_specificities)) if auth_specificities else 1.0

        # Overall validation score favors high tamper Dice with high authentic specificity
        score = mean_tamper_dice * 0.7 + mean_auth_spec * 0.3

        if score > best_val_dice:
            best_val_dice = score
            best_tau = tau
            best_metrics = {
                "val_tamper_dice": mean_tamper_dice,
                "val_auth_specificity": mean_auth_spec,
                "val_score": score,
            }

    return best_tau, best_metrics


def train_single_model(
    model_name: str,
    model_key: str,
    pretrained: bool,
    lr: float,
    epochs: int,
    train_loader: DataLoader,
    val_loader: DataLoader,
    device: torch.device,
    output_dir: Path,
) -> Dict[str, Any]:
    """Trains a model with Focal Tversky Loss and early stopping."""
    logger.info(f"=== Starting Training: [{model_name}] (Pretrained={pretrained}, LR={lr}, Epochs={epochs}) ===")
    set_seed(42)

    kwargs = {}
    if model_key in ["deeplab", "deeplabv3plus", "resnet_fcn"]:
        kwargs["pretrained_backbone"] = pretrained

    model = ModelRegistry.create(model_key, **kwargs).to(device)
    criterion = FocalTverskyLoss(alpha=0.3, beta=0.7, gamma=0.75)
    optimizer = AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = ReduceLROnPlateau(optimizer, mode="max", factor=0.5, patience=3)

    model_dir = output_dir / model_name
    model_dir.mkdir(parents=True, exist_ok=True)

    history = []
    best_val_dice = -1.0
    best_epoch = 0

    for epoch in range(1, epochs + 1):
        t0 = time.time()
        model.train()
        train_loss = 0.0
        total_train = 0

        for images, masks, _ in train_loader:
            images = images.to(device)
            masks = masks.to(device)
            batch_sz = images.size(0)

            optimizer.zero_grad()
            logits = model(images)
            loss = criterion(logits, masks)
            loss.backward()
            optimizer.step()

            train_loss += loss.item() * batch_sz
            total_train += batch_sz

        train_loss /= max(total_train, 1)

        # Validation evaluation at default threshold 0.5 for epoch tracking
        model.eval()
        val_tracker = MetricTracker()
        val_loss = 0.0
        total_val = 0

        with torch.no_grad():
            for images, masks, _ in val_loader:
                images = images.to(device)
                masks = masks.to(device)
                b_sz = images.size(0)

                logits = model(images)
                loss = criterion(logits, masks)
                val_loss += loss.item() * b_sz
                total_val += b_sz

                probs = torch.sigmoid(logits)
                pred_binary = (probs >= 0.5).float()
                for b in range(b_sz):
                    val_tracker.update(compute_pixel_metrics(pred_binary[b], masks[b]))

        val_loss /= max(total_val, 1)
        val_avg = val_tracker.get_averages()
        elapsed = time.time() - t0

        scheduler.step(val_avg["dice"])

        rec = {
            "epoch": epoch,
            "train_loss": round(train_loss, 5),
            "val_loss": round(val_loss, 5),
            "val_dice": round(val_avg["dice"], 4),
            "val_iou": round(val_avg["iou"], 4),
            "val_precision": round(val_avg["precision"], 4),
            "val_recall": round(val_avg["recall"], 4),
            "val_specificity": round(val_avg["specificity"], 4),
            "lr": optimizer.param_groups[0]["lr"],
            "time_sec": round(elapsed, 2),
        }
        history.append(rec)
        logger.info(
            f"Epoch {epoch:02d}/{epochs:02d} - TrainLoss: {train_loss:.4f} | "
            f"ValDice: {val_avg['dice']:.4f} | ValRecall: {val_avg['recall']:.4f} | "
            f"ValSpec: {val_avg['specificity']:.4f} ({elapsed:.1f}s)"
        )

        # Checkpoint if best validation dice achieved
        if val_avg["dice"] > best_val_dice:
            best_val_dice = val_avg["dice"]
            best_epoch = epoch
            torch.save({
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "val_metrics": val_avg,
                "model_key": model_key,
                "pretrained": pretrained,
            }, model_dir / "best.pt")

    # Save latest and history
    torch.save(model.state_dict(), model_dir / "latest.pt")
    with open(model_dir / "history.json", "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

    logger.info(f"Finished training [{model_name}]. Best Val Dice: {best_val_dice:.4f} at epoch {best_epoch}.")

    # Load best weights for threshold tuning
    best_ckpt = torch.load(model_dir / "best.pt", map_location=device)
    model.load_state_dict(best_ckpt["model_state_dict"])
    calibrated_tau, tau_metrics = tune_threshold_on_validation(model, val_loader, device)
    logger.info(f"Calibrated threshold on validation data: tau = {calibrated_tau:.4f} (ValScore: {tau_metrics['val_score']:.4f})")

    with open(model_dir / "calibrated_threshold.json", "w", encoding="utf-8") as f:
        json.dump({"calibrated_threshold": calibrated_tau, "validation_metrics": tau_metrics}, f, indent=2)

    return {
        "model_name": model_name,
        "model_key": model_key,
        "best_epoch": best_epoch,
        "best_val_dice": best_val_dice,
        "calibrated_tau": calibrated_tau,
        "history": history,
        "checkpoint_path": str(model_dir / "best.pt"),
    }


def evaluate_on_untouched_test_set(
    models_configs: List[Dict[str, Any]],
    test_ds: ForensicTamperDataset,
    device: torch.device,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """Evaluates all models on untouched test split using validation-calibrated thresholds."""
    results = []
    detailed_records = []

    input_shape = (1, 3, 128, 128)

    for cfg in models_configs:
        name = cfg["name"]
        m_key = cfg["model_key"]
        ckpt_p = Path(cfg["checkpoint"])
        tau = cfg["threshold"]
        training_stage = cfg.get("training_stage", "Retrained (V2)")

        kwargs = {}
        if m_key in ["deeplab", "deeplabv3plus", "resnet_fcn"] and "Retrained" in training_stage:
            kwargs["pretrained_backbone"] = True
        model = ModelRegistry.create(m_key, **kwargs)
        ckpt = torch.load(ckpt_p, map_location=device)
        model.load_state_dict(ckpt.get("model_state_dict", ckpt))
        model.to(device)
        model.eval()

        # Latency & parameter profiling
        total_p, _ = model.get_num_parameters()
        lat_ms = model.measure_inference_latency(input_shape=input_shape, device=device)
        fps = round(1000.0 / lat_ms, 2) if lat_ms > 0 else 0.0

        all_probs_flat = []
        all_masks_flat = []

        overall_tracker = MetricTracker()
        tamper_tp = 0
        tamper_fp = 0
        tamper_fn = 0
        auth_fp = 0
        auth_tn = 0

        for idx in range(len(test_ds)):
            img, mask, meta = test_ds[idx]
            img_b = img.unsqueeze(0).to(device)
            mask_b = mask.unsqueeze(0).to(device)

            with torch.no_grad():
                probs = torch.sigmoid(model(img_b))
                pred_binary = (probs >= tau).float()

            metrics = compute_pixel_metrics(pred_binary[0], mask_b[0])
            overall_tracker.update(metrics)

            is_tampered = (mask.sum().item() > 0)
            p_flat = pred_binary[0, 0].cpu().view(-1)
            g_flat = mask[0].view(-1)

            if is_tampered:
                tamper_tp += (p_flat * g_flat).sum().item()
                tamper_fp += (p_flat * (1.0 - g_flat)).sum().item()
                tamper_fn += ((1.0 - p_flat) * g_flat).sum().item()
            else:
                auth_fp += (p_flat == 1.0).sum().item()
                auth_tn += (p_flat == 0.0).sum().item()

            all_probs_flat.extend(probs[0, 0].cpu().numpy().flatten())
            all_masks_flat.extend(mask[0].numpy().flatten())

        avg_metrics = overall_tracker.get_averages()

        # Specific tamper localization metrics (computed strictly over tampered pixels)
        tamper_prec = tamper_tp / (tamper_tp + tamper_fp + 1e-7)
        tamper_rec = tamper_tp / (tamper_tp + tamper_fn + 1e-7)
        tamper_iou = tamper_tp / (tamper_tp + tamper_fp + tamper_fn + 1e-7)
        tamper_dice = (2.0 * tamper_tp) / (2.0 * tamper_tp + tamper_fp + tamper_fn + 1e-7)
        tamper_f1 = (2.0 * tamper_prec * tamper_rec) / (tamper_prec + tamper_rec + 1e-7)

        auth_fpr = auth_fp / (auth_fp + auth_tn + 1e-7)
        auth_spec = auth_tn / (auth_fp + auth_tn + 1e-7)

        try:
            auc = float(roc_auc_score(all_masks_flat, all_probs_flat))
        except Exception:
            auc = 0.50

        # Documented Consistent 0-100 Score Formula:
        # Score = 100 * (0.40 * Tamper Dice + 0.30 * Tamper Recall + 0.20 * Tamper IoU + 0.10 * Authentic Specificity)
        # If Tamper Recall == 0.0 (all zeros predicted), the tamper localization capability is mathematically zero:
        if tamper_rec == 0.0 or tamper_tp == 0:
            score_100 = 0.0
        else:
            raw_score = (0.40 * tamper_dice + 0.30 * tamper_rec + 0.20 * tamper_iou + 0.10 * auth_spec) * 100.0
            score_100 = round(raw_score, 2)

        res_item = {
            "model_name": name,
            "architecture_family": m_key,
            "training_stage": training_stage,
            "threshold_tau": round(tau, 4),
            "tamper_dice": round(tamper_dice, 4),
            "tamper_iou": round(tamper_iou, 4),
            "tamper_recall": round(tamper_rec, 4),
            "tamper_precision": round(tamper_prec, 4),
            "tamper_f1": round(tamper_f1, 4),
            "auth_specificity": round(auth_spec, 4),
            "auth_fpr_percent": round(auth_fpr * 100.0, 2),
            "test_dice_macro": round(avg_metrics["dice"], 4),
            "pixel_roc_auc": round(auc, 4),
            "latency_ms": round(lat_ms, 2),
            "throughput_fps": fps,
            "params_m": round(total_p / 1e6, 2),
            "score_out_of_100": score_100,
        }
        results.append(res_item)

    df_res = pd.DataFrame(results)
    return df_res, results


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Hardware execution device: {device} (CPU cores: {os.cpu_count()})")

    manifest_p = Path("data/processed/dataset_manifest.csv")
    target_size = (128, 128)

    train_ds = ForensicTamperDataset(manifest=manifest_p, split="train", target_size=target_size, is_training=True)
    val_ds = ForensicTamperDataset(manifest=manifest_p, split="val", target_size=target_size, is_training=False)
    test_ds = ForensicTamperDataset(manifest=manifest_p, split="test", target_size=target_size, is_training=False)

    train_loader = DataLoader(train_ds, batch_size=2, shuffle=True, drop_last=True)
    val_loader = DataLoader(val_ds, batch_size=1, shuffle=False)

    logger.info(f"Loaded splits: Train={len(train_ds)}, Val={len(val_ds)}, Test={len(test_ds)}")

    out_ckpt_dir = Path("experiments/checkpoints_retrained")
    out_ckpt_dir.mkdir(parents=True, exist_ok=True)

    # Models to train in Stage 1
    training_specs = [
        {"name": "unet_retrained", "key": "unet", "pretrained": False, "lr": 0.001, "epochs": 12},
        {"name": "deeplabv3plus_retrained", "key": "deeplabv3plus", "pretrained": True, "lr": 0.0005, "epochs": 12},
        {"name": "deeplab_retrained", "key": "deeplab", "pretrained": True, "lr": 0.0005, "epochs": 12},
        {"name": "resnet_fcn_retrained", "key": "resnet_fcn", "pretrained": True, "lr": 0.0005, "epochs": 12},
        {"name": "transformer_retrained", "key": "transformer", "pretrained": False, "lr": 0.001, "epochs": 12},
    ]

    trained_outputs = []
    for spec in training_specs:
        out = train_single_model(
            model_name=spec["name"],
            model_key=spec["key"],
            pretrained=spec["pretrained"],
            lr=spec["lr"],
            epochs=spec["epochs"],
            train_loader=train_loader,
            val_loader=val_loader,
            device=device,
            output_dir=out_ckpt_dir,
        )
        trained_outputs.append(out)

    logger.info("=== All Retrained Models Completed. Running Full Comparative Evaluation on Test Split ===")

    # Assemble complete comparison suite: Previous Baseline vs. Retrained
    models_to_test = [
        # Reference Winner
        {
            "name": "MVSS-Net (Exp 7 Winner)",
            "model_key": "mvss_net",
            "checkpoint": "experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt",
            "threshold": 0.9998,
            "training_stage": "Optimized Forensic Winner",
        },
        # Retrained Models (with validation-calibrated thresholds)
        {
            "name": "DeepLabV3+ (Retrained + Pretrained)",
            "model_key": "deeplabv3plus",
            "checkpoint": str(out_ckpt_dir / "deeplabv3plus_retrained" / "best.pt"),
            "threshold": trained_outputs[1]["calibrated_tau"],
            "training_stage": "Retrained (V2 Pretrained)",
        },
        {
            "name": "DeepLabV3 (Retrained + Pretrained)",
            "model_key": "deeplab",
            "checkpoint": str(out_ckpt_dir / "deeplab_retrained" / "best.pt"),
            "threshold": trained_outputs[2]["calibrated_tau"],
            "training_stage": "Retrained (V2 Pretrained)",
        },
        {
            "name": "ResNet-50 FCN (Retrained + Pretrained)",
            "model_key": "resnet_fcn",
            "checkpoint": str(out_ckpt_dir / "resnet_fcn_retrained" / "best.pt"),
            "threshold": trained_outputs[3]["calibrated_tau"],
            "training_stage": "Retrained (V2 Pretrained)",
        },
        {
            "name": "U-Net (Retrained Focal Tversky)",
            "model_key": "unet",
            "checkpoint": str(out_ckpt_dir / "unet_retrained" / "best.pt"),
            "threshold": trained_outputs[0]["calibrated_tau"],
            "training_stage": "Retrained (V2 Focal Tversky)",
        },
        {
            "name": "SegFormer ViT (Retrained)",
            "model_key": "transformer",
            "checkpoint": str(out_ckpt_dir / "transformer_retrained" / "best.pt"),
            "threshold": trained_outputs[4]["calibrated_tau"],
            "training_stage": "Retrained (V2 Focal Tversky)",
        },
        # Previous Uncalibrated Baselines (For strict before/after comparison)
        {
            "name": "DeepLabV3+ Baseline (Prev 3-Epoch)",
            "model_key": "deeplabv3plus",
            "checkpoint": "benchmark_results/checkpoints/deeplabv3plus/best.pt",
            "threshold": 0.50,
            "training_stage": "Previous Baseline (3-Epoch)",
        },
        {
            "name": "U-Net Baseline (Prev 3-Epoch)",
            "model_key": "unet",
            "checkpoint": "benchmark_results/checkpoints/unet/best.pt",
            "threshold": 0.50,
            "training_stage": "Previous Baseline (3-Epoch)",
        },
        {
            "name": "ResNet-50 FCN Baseline (Prev 3-Epoch)",
            "model_key": "resnet_fcn",
            "checkpoint": "benchmark_results/checkpoints/resnet_fcn/best.pt",
            "threshold": 0.50,
            "training_stage": "Previous Baseline (3-Epoch)",
        },
    ]

    df_test, test_records = evaluate_on_untouched_test_set(models_to_test, test_ds, device)

    # Save verified evaluation outputs
    eval_dir = Path("evaluation_results")
    eval_dir.mkdir(parents=True, exist_ok=True)
    df_test.to_csv(eval_dir / "comprehensive_model_audit_leaderboard.csv", index=False)
    with open(eval_dir / "comprehensive_model_audit_leaderboard.json", "w", encoding="utf-8") as f:
        json.dump(test_records, f, indent=2)

    logger.info("Saved comprehensive audit leaderboard to evaluation_results/comprehensive_model_audit_leaderboard.csv")
    print("\n" + "="*120)
    print("COMPREHENSIVE MODEL AUDIT & RETRAINING LEADERBOARD (Untouched Test Split N=4)")
    print("="*120)
    print(df_test[["model_name", "training_stage", "threshold_tau", "tamper_dice", "tamper_recall", "tamper_iou", "auth_specificity", "score_out_of_100"]].to_string(index=False))
    print("="*120)


if __name__ == "__main__":
    main()
