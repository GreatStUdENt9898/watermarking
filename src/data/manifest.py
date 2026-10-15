"""
Dataset manifest generator and query manager.
Exports standardized CSV manifests with full provenance, validation, and split tracking.
"""
from pathlib import Path
from typing import List, Optional

import pandas as pd

from src.data.split import LeakageFreeSplitter
from src.data.validators import SampleValidationResult, ValidationStatus
from src.utils.logger import get_logger

logger = get_logger("dataset_manifest")


class ManifestManager:
    """Creates, saves, queries, and filters forensic dataset manifests."""

    MANIFEST_COLUMNS = [
        "sample_id",
        "image_path",
        "mask_path",
        "image_width",
        "image_height",
        "image_channels",
        "mask_width",
        "mask_height",
        "class_label",
        "manipulation_type",
        "dataset_source",
        "source_group_id",
        "tamper_ratio",
        "validation_status",
        "details",
        "image_hash",
        "split",
    ]

    @classmethod
    def create_manifest(
        cls,
        validation_results: List[SampleValidationResult],
        splitter: Optional[LeakageFreeSplitter] = None,
    ) -> pd.DataFrame:
        """Converts validation results to a structured manifest with train/val/test splits."""
        records = [r.to_dict() for r in validation_results]
        df = pd.DataFrame(records)

        if df.empty:
            df = pd.DataFrame(columns=cls.MANIFEST_COLUMNS)
            return df

        if splitter is not None:
            # Apply group-aware split
            df = splitter.split_dataframe(df, group_col="source_group_id")
        else:
            df["split"] = "unassigned"

        # Ensure all columns present
        for col in cls.MANIFEST_COLUMNS:
            if col not in df.columns:
                df[col] = ""

        return df[cls.MANIFEST_COLUMNS]

    @classmethod
    def save_manifest(cls, df: pd.DataFrame, output_csv: Path) -> Path:
        """Saves manifest DataFrame to CSV ensuring parent directories exist."""
        output_csv = Path(output_csv)
        output_csv.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_csv, index=False)
        logger.info(f"Manifest successfully saved to {output_csv} ({len(df)} records).")
        return output_csv

    @classmethod
    def load_manifest(cls, manifest_csv: Path) -> pd.DataFrame:
        """Loads and verifies a manifest CSV."""
        manifest_csv = Path(manifest_csv)
        if not manifest_csv.exists():
            raise FileNotFoundError(f"Manifest not found: {manifest_csv}")
        df = pd.read_csv(manifest_csv)
        return df

    @classmethod
    def get_supervised_training_set(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Filters manifest strictly to samples eligible for supervised pixel-level training.
        Requirements:
        1. validation_status == 'VALID'
        2. Either trusted authentic (virtual zero mask) OR tampered with verified mask.
        """
        valid_df = df[df["validation_status"] == ValidationStatus.VALID.value]
        # Ensure tampered has valid mask_path
        eligible = valid_df[
            (valid_df["class_label"] == "authentic")
            | (
                (valid_df["class_label"] == "tampered")
                & (valid_df["mask_path"].notna())
                & (valid_df["mask_path"] != "")
            )
        ]
        return eligible
