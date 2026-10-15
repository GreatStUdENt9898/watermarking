"""
CLI Command: Multi-Model Forensic Benchmarking & Leaderboard Runner.
Usage:
    python benchmark.py --help
    python benchmark.py --models unet,deeplab,resnet_fcn,mvss_net,transformer --epochs 3
"""
import argparse
from pathlib import Path
import sys

import torch
import yaml

from src.evaluation.benchmark_runner import ModelBenchmarkRunner
from src.models.registry import ModelRegistry
from src.utils.logger import get_logger

logger = get_logger("benchmark_cli")


def load_config(path: Path) -> dict:
    if not path.exists():
        logger.error(f"Configuration file not found: {path}")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(description="Run Multi-Model Forensic Benchmarking Suite")
    parser.add_argument(
        "--config",
        type=str,
        default="config/model_config.yaml",
        help="Path to YAML configuration",
    )
    parser.add_argument(
        "--models",
        type=str,
        default=None,
        help="Comma-separated model keys (e.g. 'unet,deeplab,resnet_fcn,mvss_net,transformer')",
    )
    parser.add_argument(
        "--manifest",
        type=str,
        default="data/processed/dataset_manifest.csv",
        help="Path to dataset manifest CSV",
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=3,
        help="Number of training epochs per competing model",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=2,
        help="Training batch size",
    )
    parser.add_argument(
        "--image-size",
        type=int,
        nargs=2,
        default=None,
        help="Input image dimensions: H W",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="benchmark_results",
        help="Directory to save leaderboard, metrics, and charts",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Compute device (cpu, cuda)",
    )
    parser.add_argument(
        "--split",
        type=str,
        default="val",
        choices=["val", "test"],
        help="Dataset split to evaluate on (default: 'val' for model selection; 'test' for final held-out test)",
    )
    parser.add_argument(
        "--eval-only",
        action="store_true",
        help="Evaluate existing saved checkpoints on disk without re-training",
    )
    parser.add_argument(
        "--list-models",
        action="store_true",
        help="List all registered models and exit",
    )

    args = parser.parse_args()

    if args.list_models:
        print("\nRegistered Forensic Models:")
        for m in ModelRegistry.list_models():
            print(f"  • {m['model_key']:<15} | Family: {m['family']:<20} | Official: {m['is_official']}")
            print(f"    Notes: {m['provenance_notes']}")
        return

    config = load_config(Path(args.config))

    # Overrides
    config.setdefault("training", {})["epochs"] = args.epochs
    config.setdefault("training", {})["batch_size"] = args.batch_size
    if args.image_size is not None:
        config.setdefault("training", {})["target_size"] = args.image_size

    manifest_path = Path(args.manifest)
    if not manifest_path.exists():
        logger.error(f"Manifest not found: {manifest_path}. Run `python run_data_pipeline.py` first.")
        sys.exit(1)

    device = torch.device(args.device) if args.device else torch.device("cuda" if torch.cuda.is_available() else "cpu")

    selected_models = [m.strip() for m in args.models.split(",")] if args.models else None

    runner = ModelBenchmarkRunner(
        config=config,
        manifest_path=manifest_path,
        output_dir=Path(args.output_dir),
        device=device,
    )

    df_leaderboard = runner.run_benchmark(
        model_names=selected_models,
        split=args.split,
        eval_only=args.eval_only,
    )

    # Format output leaderboard to console
    logger.info("\n" + "=" * 90)
    logger.info(f"FINAL FORENSIC LOCALIZATION BENCHMARK LEADERBOARD ({args.split.upper()} SET)")
    logger.info("=" * 90)

    display_cols = [
        "model_key",
        "family",
        "total_params",
        "inference_latency_ms",
        "throughput_fps",
        "val_f1",
        "val_iou",
        "val_dice",
        "pixel_roc_auc",
        "false_alarm_rate",
    ]
    avail_cols = [c for c in display_cols if c in df_leaderboard.columns]
    formatted_table = df_leaderboard[avail_cols].to_string(index=False)
    print("\n" + formatted_table + "\n")
    logger.info(f"Artifacts exported to: {args.output_dir}/")


if __name__ == "__main__":
    main()
