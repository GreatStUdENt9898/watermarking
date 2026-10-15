"""
CLI Command: Evaluate trained tamper localization model checkpoint on a split.
Usage:
    python evaluate.py --help
    python evaluate.py --checkpoint checkpoints/best_unet_baseline.pt --split val
    python evaluate.py --checkpoint checkpoints/best_unet_baseline.pt --split test
"""
import argparse
import json
from pathlib import Path
import sys

import pandas as pd
import torch
from torch.utils.data import DataLoader

from src.data.dataset import ForensicTamperDataset
from src.evaluation.metrics import MetricTracker, compute_pixel_metrics
from src.models.unet import UNet
from src.utils.logger import get_logger

logger = get_logger("evaluate_cli")


def main():
    parser = argparse.ArgumentParser(description="Evaluate Forensic Localization Checkpoint")
    parser.add_argument(
        "--checkpoint",
        type=str,
        default="checkpoints/best_unet_baseline.pt",
        help="Path to trained checkpoint (.pt file)",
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
        help="Dataset split to evaluate ('val' for validation, 'test' for final unseen testing)",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Binary classification threshold for tampering probability",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="evaluation_results",
        help="Directory to save evaluation reports",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Compute device (cpu, cuda)",
    )

    args = parser.parse_args()

    checkpoint_path = Path(args.checkpoint)
    if not checkpoint_path.exists():
        logger.error(f"Checkpoint not found at: {checkpoint_path}")
        sys.exit(1)

    # Resolve device
    if args.device:
        device = torch.device(args.device)
    else:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Load checkpoint
    logger.info(f"Loading checkpoint from: {checkpoint_path}")
    checkpoint = torch.load(checkpoint_path, map_location=device)
    config = checkpoint.get("config", {})

    model_cfg = config.get("model", {})
    model = UNet(
        in_channels=model_cfg.get("in_channels", 3),
        out_channels=model_cfg.get("out_channels", 1),
        init_features=model_cfg.get("init_features", 32),
        dropout_prob=model_cfg.get("dropout_prob", 0.1),
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()

    total_p, trainable_p = model.get_num_parameters()
    logger.info(
        f"Restored model from epoch {checkpoint.get('epoch', 'N/A')} "
        f"with {trainable_p:,} trainable parameters ({total_p:,} total)."
    )

    # Load dataset
    manifest_path = Path(args.manifest)
    target_size = tuple(config.get("training", {}).get("target_size", [128, 128]))

    dataset = ForensicTamperDataset(
        manifest=manifest_path,
        split=args.split,
        target_size=target_size,
        is_training=False,
    )

    if len(dataset) == 0:
        logger.error(f"Selected split '{args.split}' contains 0 valid samples in manifest.")
        sys.exit(1)

    loader = DataLoader(dataset, batch_size=1, shuffle=False)

    tracker = MetricTracker()
    sample_records = []

    logger.info(f"Evaluating {len(dataset)} samples on split='{args.split}' (threshold={args.threshold})...")

    with torch.no_grad():
        for i, (images, masks, meta) in enumerate(loader):
            images = images.to(device)
            masks = masks.to(device)

            probs = model.predict_probability(images)
            pred_mask = (probs >= args.threshold).float()

            metrics = compute_pixel_metrics(pred_mask[0], masks[0])
            tracker.update(metrics, batch_size=1)

            sample_records.append({
                "sample_id": meta["sample_id"][0],
                "manipulation_type": meta["manipulation_type"][0],
                "class_label": meta["class_label"][0],
                "source_group_id": meta["source_group_id"][0],
                "dice": round(metrics["dice"], 4),
                "iou": round(metrics["iou"], 4),
                "precision": round(metrics["precision"], 4),
                "recall": round(metrics["recall"], 4),
                "f1": round(metrics["f1"], 4),
                "specificity": round(metrics["specificity"], 4),
            })

    overall_metrics = tracker.get_averages()

    # Save output artifacts
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    summary_file = output_dir / f"metrics_{args.split}.json"
    samples_file = output_dir / f"sample_predictions_{args.split}.csv"

    eval_summary = {
        "split": args.split,
        "checkpoint": str(checkpoint_path),
        "threshold": args.threshold,
        "sample_count": len(dataset),
        "overall_metrics": overall_metrics,
    }

    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(eval_summary, f, indent=2)

    df_samples = pd.DataFrame(sample_records)
    df_samples.to_csv(samples_file, index=False)

    # Report results table
    logger.info("=" * 60)
    logger.info(f"EVALUATION RESULTS ON SPLIT: [{args.split.upper()}] ({len(dataset)} samples)")
    logger.info(f"Dice Coefficient: {overall_metrics['dice']:.4f}")
    logger.info(f"Mean IoU:         {overall_metrics['iou']:.4f}")
    logger.info(f"Precision:        {overall_metrics['precision']:.4f}")
    logger.info(f"Recall:           {overall_metrics['recall']:.4f}")
    logger.info(f"F1-Score:         {overall_metrics['f1']:.4f}")
    logger.info(f"Specificity:      {overall_metrics['specificity']:.4f}")
    logger.info("=" * 60)
    logger.info(f"Saved evaluation metrics to: {summary_file}")
    logger.info(f"Saved per-sample details to: {samples_file}")


if __name__ == "__main__":
    main()
