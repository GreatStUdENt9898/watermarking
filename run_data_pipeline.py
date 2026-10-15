"""
Executable pipeline runner for forensic dataset discovery, inspection, and preparation.
Usage:
    python run_data_pipeline.py --help
    python run_data_pipeline.py --config config/dataset_config.yaml
    python run_data_pipeline.py --generate-smoke
"""
import argparse
import json
from pathlib import Path
import sys

import yaml

from src.data.discovery import DatasetDiscoverer
from src.data.manifest import ManifestManager
from src.data.sample_generator import ForensicSampleGenerator
from src.data.split import LeakageFreeSplitter
from src.data.summary import DatasetSummaryGenerator
from src.data.validators import ForensicDatasetValidator
from src.data.visualization import ForensicVisualizer
from src.utils.logger import get_logger

logger = get_logger("data_pipeline_runner")


def load_config(config_path: Path) -> dict:
    """Loads YAML configuration file."""
    if not config_path.exists():
        logger.warning(f"Config file not found: {config_path}. Using internal defaults.")
        return {}
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(
        description="Forensic Dataset Discovery, Inspection, and Manifest Preparation Pipeline"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/dataset_config.yaml",
        help="Path to YAML configuration file",
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default=None,
        help="Override raw data directory to scan",
    )
    parser.add_argument(
        "--generate-smoke",
        action="store_true",
        help="Generate synthetic verification suite before running discovery",
    )
    parser.add_argument(
        "--visualize-samples",
        type=int,
        default=3,
        help="Number of valid tampered samples to generate visual inspection overlays for",
    )

    args = parser.parse_args()
    config = load_config(Path(args.config))

    # Resolve paths
    raw_dir = Path(args.data_dir or config.get("paths", {}).get("raw_data_dir", "data/raw"))
    processed_dir = Path(config.get("paths", {}).get("processed_data_dir", "data/processed"))
    manifest_path = Path(config.get("paths", {}).get("manifest_path", "data/processed/dataset_manifest.csv"))
    summary_path = Path(config.get("paths", {}).get("summary_path", "data/processed/dataset_summary.json"))
    vis_dir = Path(config.get("paths", {}).get("visualizations_dir", "data/visualizations"))

    processed_dir.mkdir(parents=True, exist_ok=True)
    vis_dir.mkdir(parents=True, exist_ok=True)

    # 1. Check or generate smoke test dataset
    if args.generate_smoke or not any(raw_dir.glob("**/*.*")):
        smoke_dir = raw_dir / "synthetic_smoke"
        logger.info(f"Generating synthetic verification dataset at: {smoke_dir}")
        generator = ForensicSampleGenerator(smoke_dir)
        generator.generate_verification_suite()

    # 2. Dataset Discovery
    logger.info(f"Scanning for forensic datasets in: {raw_dir.resolve()}")
    discoverer = DatasetDiscoverer(raw_dir)
    discovered_samples = discoverer.discover_all()

    if not discovered_samples:
        logger.warning("No dataset samples discovered! Verify raw_data_dir or run with --generate-smoke.")
        sys.exit(0)

    # 3. Validation & Sanitization
    validator = ForensicDatasetValidator(
        allow_trusted_authentic_zero_mask=config.get("validation_rules", {}).get("allow_trusted_authentic_zero_mask", True),
        min_tamper_pixel_ratio=config.get("validation_rules", {}).get("min_tamper_pixel_ratio", 0.0001),
        max_tamper_pixel_ratio=config.get("validation_rules", {}).get("max_tamper_pixel_ratio", 0.999),
        detect_duplicates=config.get("validation_rules", {}).get("detect_duplicates", True),
    )
    validation_results = validator.validate_all(discovered_samples)

    # 4. Leakage-Free Splitter
    split_cfg = config.get("split", {})
    splitter = LeakageFreeSplitter(
        train_ratio=split_cfg.get("train_ratio", 0.70),
        val_ratio=split_cfg.get("val_ratio", 0.15),
        test_ratio=split_cfg.get("test_ratio", 0.15),
        random_seed=split_cfg.get("random_seed", 42),
    )

    # 5. Manifest Generation & Split Assignment
    manifest_df = ManifestManager.create_manifest(validation_results, splitter=splitter)
    splitter.verify_no_leakage(manifest_df, group_col="source_group_id")
    ManifestManager.save_manifest(manifest_df, manifest_path)

    # 6. Summary Report
    summary = DatasetSummaryGenerator.generate_summary(manifest_df)
    DatasetSummaryGenerator.export_summary(manifest_df, summary_path)

    # Print summary highlights to console
    logger.info("=" * 60)
    logger.info("DATASET PIPELINE SUMMARY")
    logger.info(f"Total Discovered: {summary['total_samples']}")
    logger.info(f"Valid Samples:    {summary['valid_samples']}")
    logger.info(f"Rejected Samples: {summary['rejected_samples']} ({summary['rejection_rate_percent']}%)")
    logger.info(f"Rejection Causes: {summary['status_breakdown']}")
    logger.info(f"Split Breakdown:  {summary['split_distribution']}")
    logger.info("=" * 60)

    # 7. Visualization Overlays
    if args.visualize_samples > 0:
        valid_tampered = manifest_df[
            (manifest_df["validation_status"] == "VALID")
            & (manifest_df["class_label"] == "tampered")
        ]
        sample_rows = valid_tampered.head(args.visualize_samples)
        for _, row in sample_rows.iterrows():
            vis_file = vis_dir / f"overlay_{row['sample_id']}.png"
            ForensicVisualizer.create_inspection_panel(
                image_path=row["image_path"],
                mask_path=row["mask_path"],
                title=f"Sample: {row['sample_id']} ({row['manipulation_type']})",
                save_path=vis_file,
            )

    logger.info("Pipeline executed successfully.")


if __name__ == "__main__":
    main()
