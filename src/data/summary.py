"""
Forensic dataset statistics and summary generation module.
Computes dataset-level distribution metrics, mask coverage percentiles,
dimension profiles, and rejected sample diagnostic tallies.
"""
import json
from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd

from src.utils.logger import get_logger

logger = get_logger("dataset_summary")


class DatasetSummaryGenerator:
    """Calculates comprehensive dataset statistics and exports JSON reports."""

    @staticmethod
    def generate_summary(manifest_df: pd.DataFrame) -> Dict[str, Any]:
        """Calculates detailed summary metrics across the manifest."""
        total_samples = len(manifest_df)
        if total_samples == 0:
            return {"total_samples": 0, "message": "Manifest is empty."}

        # Status breakdown
        status_counts = manifest_df["validation_status"].value_counts().to_dict()
        valid_samples = int(status_counts.get("VALID", 0))
        rejected_samples = total_samples - valid_samples

        # Class breakdown (on valid samples)
        valid_df = manifest_df[manifest_df["validation_status"] == "VALID"]
        class_counts = valid_df["class_label"].value_counts().to_dict()

        # Manipulation types (on valid samples)
        manipulation_counts = valid_df["manipulation_type"].value_counts().to_dict()

        # Dataset source breakdown
        source_counts = manifest_df["dataset_source"].value_counts().to_dict()

        # Split counts
        split_counts = manifest_df["split"].value_counts().to_dict()

        # Tamper coverage statistics (only for valid tampered samples)
        valid_tampered = valid_df[valid_df["class_label"] == "tampered"]
        if not valid_tampered.empty:
            tamper_ratios = valid_tampered["tamper_ratio"].dropna().values
            coverage_stats = {
                "mean_ratio": float(np.mean(tamper_ratios)),
                "std_ratio": float(np.std(tamper_ratios)),
                "median_ratio": float(np.median(tamper_ratios)),
                "min_ratio": float(np.min(tamper_ratios)),
                "max_ratio": float(np.max(tamper_ratios)),
                "p25_ratio": float(np.percentile(tamper_ratios, 25)),
                "p75_ratio": float(np.percentile(tamper_ratios, 75)),
            }
        else:
            coverage_stats = {"mean_ratio": 0.0, "message": "No valid tampered samples found."}

        # Image dimension distribution
        dimension_summary = {
            "mean_width": float(manifest_df["image_width"].mean()),
            "mean_height": float(manifest_df["image_height"].mean()),
            "min_width": int(manifest_df["image_width"].min()),
            "max_width": int(manifest_df["image_width"].max()),
            "min_height": int(manifest_df["image_height"].min()),
            "max_height": int(manifest_df["image_height"].max()),
        }

        # Source groups count (leakage prevention units)
        num_source_groups = int(manifest_df["source_group_id"].nunique())

        summary = {
            "total_samples": total_samples,
            "valid_samples": valid_samples,
            "rejected_samples": rejected_samples,
            "rejection_rate_percent": round((rejected_samples / total_samples) * 100, 2),
            "status_breakdown": status_counts,
            "class_distribution_valid": class_counts,
            "manipulation_type_distribution": manipulation_counts,
            "dataset_sources": source_counts,
            "split_distribution": split_counts,
            "num_unique_source_groups": num_source_groups,
            "tamper_mask_coverage": coverage_stats,
            "dimension_summary": dimension_summary,
        }

        return summary

    @classmethod
    def export_summary(cls, manifest_df: pd.DataFrame, output_json: Path) -> Path:
        """Generates and writes summary JSON to disk."""
        summary = cls.generate_summary(manifest_df)
        output_json = Path(output_json)
        output_json.parent.mkdir(parents=True, exist_ok=True)
        with open(output_json, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        logger.info(f"Dataset summary exported to {output_json}")
        return output_json
