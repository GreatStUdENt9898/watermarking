"""
Final Test-Set Benchmarking Script.
Evaluates every trained forensic model checkpoint on the untouched test split (data/splits/test.csv).
Measures Dice, IoU, Precision, Recall, F1, Specificity, False Positive Rate on authentic,
Pixel ROC-AUC, per-manipulation metrics, latency, throughput, and memory footprint.
Strictly adheres to evaluation protocol: no hyperparameter or threshold tuning on test data.
"""
import json
from pathlib import Path
import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
import torch
import yaml

from src.data.dataset import ForensicTamperDataset
from src.evaluation.metrics import MetricTracker, compute_pixel_metrics
from src.models.registry import ModelRegistry
from src.utils.logger import get_logger

logger = get_logger("test_set_benchmark")


def run_test_benchmark():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    manifest_p = Path("data/processed/dataset_manifest.csv")
    out_dir = Path("evaluation_results")
    out_dir.mkdir(parents=True, exist_ok=True)

    # Load test dataset
    target_size = (128, 128)
    test_ds = ForensicTamperDataset(
        manifest=manifest_p,
        split="test",
        target_size=target_size,
        is_training=False,
    )
    logger.info(f"Loaded untouched test split: {len(test_ds)} samples.")

    # Candidate checkpoints to evaluate
    models_to_evaluate = [
        {
            "name": "mvss_net_optimized_exp7",
            "model_key": "mvss_net",
            "checkpoint": "experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt",
            "threshold": 0.9998,
            "description": "Selected Project Winner: MVSS-Net Dual-Stream (Tversky α=0.3, β=0.7, Rot90, τ=0.9998)",
        },
        {
            "name": "mvss_net_baseline",
            "model_key": "mvss_net",
            "checkpoint": "benchmark_results/checkpoints/mvss_net/best.pt",
            "threshold": 0.5,
            "description": "MVSS-Net Dual-Stream Baseline (BCE+Dice, τ=0.5)",
        },
        {
            "name": "unet_baseline",
            "model_key": "unet",
            "checkpoint": "benchmark_results/checkpoints/unet/best.pt",
            "threshold": 0.5,
            "description": "UNet Baseline (BCE+Dice, τ=0.5)",
        },
        {
            "name": "deeplab_baseline",
            "model_key": "deeplab",
            "checkpoint": "benchmark_results/checkpoints/deeplab/best.pt",
            "threshold": 0.5,
            "description": "DeepLabV3 ResNet-50 Baseline (BCE+Dice, τ=0.5)",
        },
        {
            "name": "deeplabv3plus_baseline",
            "model_key": "deeplabv3plus",
            "checkpoint": "benchmark_results/checkpoints/deeplabv3plus/best.pt",
            "threshold": 0.5,
            "description": "DeepLabV3+ ResNet-50 Baseline (BCE+Dice, τ=0.5)",
        },
        {
            "name": "resnet_fcn_baseline",
            "model_key": "resnet_fcn",
            "checkpoint": "benchmark_results/checkpoints/resnet_fcn/best.pt",
            "threshold": 0.5,
            "description": "ResNet-50 FCN Baseline (BCE+Dice, τ=0.5)",
        },
        {
            "name": "transformer_baseline",
            "model_key": "transformer",
            "checkpoint": "benchmark_results/checkpoints/transformer/best.pt",
            "threshold": 0.5,
            "description": "TransForensics Transformer Baseline (BCE+Dice, τ=0.5)",
        },
    ]

    leaderboard_records: List[Dict[str, Any]] = []
    all_sample_predictions: List[Dict[str, Any]] = []
    per_manipulation_breakdown: Dict[str, Dict[str, Any]] = {}

    input_shape = (1, 3, target_size[0], target_size[1])

    for item in models_to_evaluate:
        m_name = item["name"]
        m_key = item["model_key"]
        ckpt_p = Path(item["checkpoint"])
        threshold = item["threshold"]

        if not ckpt_p.exists():
            logger.warning(f"Checkpoint for [{m_name}] not found at {ckpt_p}. Skipping.")
            continue

        logger.info(f"Evaluating [{m_name}] on untouched test set (threshold={threshold})...")
        model = ModelRegistry.create(m_key).to(device)
        ckpt = torch.load(ckpt_p, map_location=device)
        model.load_state_dict(ckpt.get("model_state_dict", ckpt))
        model.eval()

        # Profiling
        total_p, trainable_p = model.get_num_parameters()
        latency_ms = model.measure_inference_latency(input_shape=input_shape, device=device)
        throughput_fps = round(1000.0 / latency_ms, 2) if latency_ms > 0 else 0.0
        mem_profile = model.measure_memory_footprint(input_shape=input_shape, device=device)

        tracker = MetricTracker()
        all_pred_flat = []
        all_gt_flat = []

        manipulation_trackers: Dict[str, MetricTracker] = {}

        for idx in range(len(test_ds)):
            img_tensor, mask_tensor, meta = test_ds[idx]
            img_batch = img_tensor.unsqueeze(0).to(device)
            mask_batch = mask_tensor.unsqueeze(0).to(device)

            with torch.no_grad():
                prob_tensor = model.predict_probability(img_batch)
                pred_binary = (prob_tensor >= threshold).float()

            metrics = compute_pixel_metrics(pred_binary[0], mask_batch[0])
            tracker.update(metrics, batch_size=1)

            m_type = meta["manipulation_type"]
            if m_type not in manipulation_trackers:
                manipulation_trackers[m_type] = MetricTracker()
            manipulation_trackers[m_type].update(metrics, batch_size=1)

            p_flat = prob_tensor[0, 0].cpu().numpy().flatten()
            g_flat = mask_batch[0, 0].cpu().numpy().flatten()
            all_pred_flat.extend(p_flat)
            all_gt_flat.extend(g_flat)

            all_sample_predictions.append({
                "model_name": m_name,
                "model_key": m_key,
                "sample_id": meta["sample_id"],
                "class_label": meta["class_label"],
                "manipulation_type": m_type,
                "source_group_id": meta["source_group_id"],
                "threshold": threshold,
                "dice": round(metrics["dice"], 4),
                "iou": round(metrics["iou"], 4),
                "precision": round(metrics["precision"], 4),
                "recall": round(metrics["recall"], 4),
                "f1": round(metrics["f1"], 4),
                "specificity": round(metrics["specificity"], 4),
            })

        summary = tracker.get_averages()

        # Compute Pixel ROC-AUC if positive and negative pixels both exist
        gt_arr = np.array(all_gt_flat, dtype=np.uint8)
        pred_arr = np.array(all_pred_flat, dtype=np.float32)
        if len(np.unique(gt_arr)) > 1:
            try:
                # Subsample 100k points if array is large
                if len(gt_arr) > 100000:
                    idx_sub = np.random.choice(len(gt_arr), 100000, replace=False)
                    roc_auc = float(roc_auc_score(gt_arr[idx_sub], pred_arr[idx_sub]))
                else:
                    roc_auc = float(roc_auc_score(gt_arr, pred_arr))
            except Exception:
                roc_auc = 0.5
        else:
            roc_auc = 0.5

        # False alarm rate on authentic images
        auth_tracker = manipulation_trackers.get("authentic")
        auth_fp_rate = (1.0 - auth_tracker.get_averages()["specificity"]) if auth_tracker else 0.0

        record = {
            "model_name": m_name,
            "model_key": m_key,
            "architecture": model.architecture_name,
            "description": item["description"],
            "eval_split": "test",
            "threshold": threshold,
            "total_params": total_p,
            "param_memory_mb": mem_profile["param_memory_mb"],
            "inference_latency_ms": latency_ms,
            "throughput_fps": throughput_fps,
            "test_dice": round(summary["dice"], 4),
            "test_iou": round(summary["iou"], 4),
            "test_precision": round(summary["precision"], 4),
            "test_recall": round(summary["recall"], 4),
            "test_f1": round(summary["f1"], 4),
            "test_specificity": round(summary["specificity"], 4),
            "false_alarm_rate": round(auth_fp_rate, 4),
            "pixel_roc_auc": round(roc_auc, 4),
            "checkpoint_path": str(ckpt_p),
        }
        leaderboard_records.append(record)

        per_manipulation_breakdown[m_name] = {
            m_type: {k: round(v, 4) for k, v in tr.get_averages().items()}
            for m_type, tr in manipulation_trackers.items()
        }

    # Save results
    lb_df = pd.DataFrame(leaderboard_records)
    lb_df.sort_values(by=["test_dice", "test_f1"], ascending=False, inplace=True)
    lb_df.to_csv(out_dir / "test_benchmark_leaderboard.csv", index=False)

    with open(out_dir / "test_benchmark_leaderboard.json", "w", encoding="utf-8") as f:
        json.dump(leaderboard_records, f, indent=2)

    with open(out_dir / "test_per_manipulation_breakdown.json", "w", encoding="utf-8") as f:
        json.dump(per_manipulation_breakdown, f, indent=2)

    pred_df = pd.DataFrame(all_sample_predictions)
    pred_df.to_csv(out_dir / "test_per_sample_predictions.csv", index=False)

    logger.info("Saved untouched test-set benchmark results:")
    logger.info(f" - Leaderboard CSV:  {out_dir / 'test_benchmark_leaderboard.csv'}")
    logger.info(f" - Leaderboard JSON: {out_dir / 'test_benchmark_leaderboard.json'}")
    logger.info(f" - Breakdown JSON:   {out_dir / 'test_per_manipulation_breakdown.json'}")
    logger.info(f" - Sample CSV:       {out_dir / 'test_per_sample_predictions.csv'}")


if __name__ == "__main__":
    run_test_benchmark()
