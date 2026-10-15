"""
Simple Checkpoint Benchmarking Script for Digital Image Tamper Localization.
Evaluates a single model checkpoint against the validation split using the common
forensic model interface and ModelRegistry.

Usage:
    python benchmark_checkpoint.py --help
    python benchmark_checkpoint.py --checkpoint checkpoints/best_unet_baseline.pt --split val
"""
import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader

from src.data.dataset import ForensicTamperDataset
from src.evaluation.metrics import MetricTracker, compute_pixel_metrics
from src.models.registry import ModelRegistry
from src.utils.logger import get_logger

logger = get_logger("benchmark_checkpoint")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Evaluate a single forensic segmentation checkpoint on validation data"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="unet",
        help="Registered model key (default: 'unet' baseline)",
    )
    parser.add_argument(
        "--checkpoint",
        type=str,
        default="checkpoints/best_unet_baseline.pt",
        help="Path to model checkpoint (.pt)",
    )
    parser.add_argument(
        "--manifest",
        type=str,
        default="data/processed/dataset_manifest.csv",
        help="Path to dataset manifest CSV",
    )
    parser.add_argument(
        "--split",
        type=str,
        default="val",
        choices=["val", "test", "train"],
        help="Dataset split to evaluate on (default: 'val')",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Binarization probability threshold (default: 0.5)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="benchmark_results/baseline_unet_eval.json",
        help="Path to save evaluation summary JSON",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Compute device ('cpu', 'cuda')",
    )
    return parser.parse_args()


def benchmark_single_checkpoint(
    model_name: str,
    checkpoint_path: Path,
    manifest_path: Path,
    split: str = "val",
    threshold: float = 0.5,
    device: torch.device = torch.device("cpu"),
) -> Dict[str, Any]:
    """Evaluates a checkpoint on a specified split using the common interface."""
    if not checkpoint_path.exists():
        raise FileNotFoundError(f"Checkpoint not found at: {checkpoint_path}")
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found at: {manifest_path}")

    logger.info(f"Loading checkpoint from: {checkpoint_path}")
    checkpoint = torch.load(checkpoint_path, map_location=device)
    config = checkpoint.get("config", {})

    # Instantiate model via ModelRegistry using checkpoint config if available
    model_cfg = config.get("model", {})
    init_kwargs = {}
    if "init_features" in model_cfg:
        init_kwargs["init_features"] = model_cfg["init_features"]
    if "dropout_prob" in model_cfg:
        init_kwargs["dropout_prob"] = model_cfg["dropout_prob"]

    model = ModelRegistry.create(model_name, **init_kwargs)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()

    total_params, trainable_params = model.get_num_parameters()
    logger.info(
        f"Initialized '{model.architecture_name}' ({trainable_params:,} trainable parameters) "
        f"from epoch {checkpoint.get('epoch', 'N/A')}."
    )

    # Load dataset
    target_size = tuple(config.get("training", {}).get("target_size", [128, 128]))
    dataset = ForensicTamperDataset(
        manifest=manifest_path,
        split=split,
        target_size=target_size,
        is_training=False,
    )

    if len(dataset) == 0:
        raise ValueError(f"Split '{split}' has 0 valid samples in {manifest_path}")

    loader = DataLoader(dataset, batch_size=1, shuffle=False)
    tracker = MetricTracker()
    per_type_trackers: Dict[str, MetricTracker] = {}
    sample_records = []

    logger.info(f"Evaluating {len(dataset)} samples on '{split}' split (threshold={threshold})...")

    # Measure per-sample latency
    latencies = []

    with torch.no_grad():
        for images, masks, meta in loader:
            images = images.to(device)
            masks = masks.to(device)

            t0 = time.perf_counter()
            probs = model.predict_probability(images)
            t1 = time.perf_counter()
            latencies.append((t1 - t0) * 1000.0)

            pred_mask = (probs >= threshold).float()
            metrics = compute_pixel_metrics(pred_mask[0], masks[0])
            tracker.update(metrics, batch_size=1)

            m_type = meta["manipulation_type"][0]
            if m_type not in per_type_trackers:
                per_type_trackers[m_type] = MetricTracker()
            per_type_trackers[m_type].update(metrics, batch_size=1)

            sample_records.append({
                "sample_id": meta["sample_id"][0],
                "manipulation_type": m_type,
                "class_label": meta["class_label"][0],
                "dice": round(metrics["dice"], 4),
                "iou": round(metrics["iou"], 4),
                "precision": round(metrics["precision"], 4),
                "recall": round(metrics["recall"], 4),
                "f1": round(metrics["f1"], 4),
                "specificity": round(metrics["specificity"], 4),
            })

    overall_metrics = tracker.get_averages()
    false_alarm_rate = round(1.0 - overall_metrics.get("specificity", 1.0), 4)
    overall_metrics["false_alarm_rate"] = false_alarm_rate

    avg_latency_ms = round(float(np.mean(latencies)), 2)
    memory_footprint = model.measure_memory_footprint(
        input_shape=(1, 3, target_size[0], target_size[1]), device=device
    )

    per_type_summary = {
        m_type: t.get_averages() for m_type, t in per_type_trackers.items()
    }

    result = {
        "model_key": model_name,
        "architecture": model.architecture_name,
        "family": model.model_family,
        "checkpoint": str(checkpoint_path),
        "split": split,
        "threshold": threshold,
        "sample_count": len(dataset),
        "total_params": total_params,
        "trainable_params": trainable_params,
        "param_memory_mb": memory_footprint["param_memory_mb"],
        "avg_inference_latency_ms": avg_latency_ms,
        "overall_metrics": overall_metrics,
        "per_manipulation_breakdown": per_type_summary,
        "sample_details": sample_records,
    }

    return result


def main():
    args = parse_args()

    device = (
        torch.device(args.device)
        if args.device
        else torch.device("cuda" if torch.cuda.is_available() else "cpu")
    )

    try:
        metrics = benchmark_single_checkpoint(
            model_name=args.model,
            checkpoint_path=Path(args.checkpoint),
            manifest_path=Path(args.manifest),
            split=args.split,
            threshold=args.threshold,
            device=device,
        )
    except Exception as e:
        logger.error(f"Benchmark failed: {str(e)}")
        sys.exit(1)

    # Save output
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    logger.info("=" * 65)
    logger.info("CHECKPOINT BENCHMARK SUMMARY")
    logger.info("=" * 65)
    logger.info(f"Model:                    {metrics['architecture']}")
    logger.info(f"Family:                   {metrics['family']}")
    logger.info(f"Checkpoint:               {metrics['checkpoint']}")
    logger.info(f"Evaluation Split:         {metrics['split']} ({metrics['sample_count']} samples)")
    logger.info(f"Parameters:               {metrics['total_params']:,} ({metrics['param_memory_mb']} MB)")
    logger.info(f"Avg Inference Latency:    {metrics['avg_inference_latency_ms']} ms / image")
    logger.info(f"Validation Dice:          {metrics['overall_metrics']['dice']:.4f}")
    logger.info(f"Validation IoU:           {metrics['overall_metrics']['iou']:.4f}")
    logger.info(f"Validation Precision:     {metrics['overall_metrics']['precision']:.4f}")
    logger.info(f"Validation Recall:        {metrics['overall_metrics']['recall']:.4f}")
    logger.info(f"Validation F1-Score:      {metrics['overall_metrics']['f1']:.4f}")
    logger.info(f"Validation Specificity:   {metrics['overall_metrics']['specificity']:.4f}")
    logger.info(f"False Alarm Rate (auth):  {metrics['overall_metrics']['false_alarm_rate']:.4f}")
    logger.info("=" * 65)
    logger.info(f"Per-type breakdown:       {json.dumps(metrics['per_manipulation_breakdown'])}")
    logger.info(f"Metrics saved to:         {output_path}")


if __name__ == "__main__":
    main()
