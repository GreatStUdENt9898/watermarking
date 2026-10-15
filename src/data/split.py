"""
Leakage-free dataset splitting module.
Guarantees zero data leakage between train/validation/test sets by strictly
partitioning samples based on source-group identity (donor/host provenance).
"""
import random
from typing import Dict, List, Set, Tuple

import pandas as pd

from src.utils.logger import get_logger

logger = get_logger("dataset_split")


class LeakageFreeSplitter:
    """Partitions forensic datasets preventing source-image contamination."""

    def __init__(
        self,
        train_ratio: float = 0.70,
        val_ratio: float = 0.15,
        test_ratio: float = 0.15,
        random_seed: int = 42,
    ):
        total = train_ratio + val_ratio + test_ratio
        assert abs(total - 1.0) < 1e-4, f"Split ratios must sum to 1.0, got {total}"
        self.train_ratio = train_ratio
        self.val_ratio = val_ratio
        self.test_ratio = test_ratio
        self.random_seed = random_seed

    def split_dataframe(
        self, df: pd.DataFrame, group_col: str = "source_group_id"
    ) -> pd.DataFrame:
        """Splits a manifest DataFrame into train/val/test splits without leakage."""
        if df.empty:
            df["split"] = []
            return df

        # Filter to valid samples for partition assignment (or partition all)
        df = df.copy()
        if "split" not in df.columns:
            df["split"] = "unassigned"

        # Unique group IDs
        groups = df[group_col].unique().tolist()
        random.seed(self.random_seed)
        random.shuffle(groups)

        num_groups = len(groups)
        num_train = int(round(num_groups * self.train_ratio))
        num_val = int(round(num_groups * self.val_ratio))

        train_groups = set(groups[:num_train])
        val_groups = set(groups[num_train : num_train + num_val])
        test_groups = set(groups[num_train + num_val :])

        # Verify no intersection between group sets
        assert train_groups.isdisjoint(val_groups), "Leakage detected: train & val overlap"
        assert train_groups.isdisjoint(test_groups), "Leakage detected: train & test overlap"
        assert val_groups.isdisjoint(test_groups), "Leakage detected: val & test overlap"

        # Assign split labels
        def assign_split(gid: str) -> str:
            if gid in train_groups:
                return "train"
            elif gid in val_groups:
                return "val"
            elif gid in test_groups:
                return "test"
            return "unassigned"

        df["split"] = df[group_col].apply(assign_split)

        # Log split breakdown
        train_count = (df["split"] == "train").sum()
        val_count = (df["split"] == "val").sum()
        test_count = (df["split"] == "test").sum()

        logger.info(
            f"Group-aware split generated: {len(train_groups)} train groups ({train_count} samples), "
            f"{len(val_groups)} val groups ({val_count} samples), "
            f"{len(test_groups)} test groups ({test_count} samples)."
        )

        return df

    def verify_no_leakage(
        self, df: pd.DataFrame, group_col: str = "source_group_id"
    ) -> bool:
        """Asserts that no source_group_id crosses split boundaries."""
        train_groups = set(df[df["split"] == "train"][group_col])
        val_groups = set(df[df["split"] == "val"][group_col])
        test_groups = set(df[df["split"] == "test"][group_col])

        overlap_tv = train_groups.intersection(val_groups)
        overlap_tt = train_groups.intersection(test_groups)
        overlap_vt = val_groups.intersection(test_groups)

        if overlap_tv or overlap_tt or overlap_vt:
            logger.error(
                f"Data leakage detected! Train-Val overlap: {len(overlap_tv)}, "
                f"Train-Test overlap: {len(overlap_tt)}, Val-Test overlap: {len(overlap_vt)}"
            )
            return False

        logger.info("Verification passed: Zero source-image leakage across splits.")
        return True
