"""
Unit tests for LeakageFreeSplitter.
"""
import unittest

import pandas as pd

from src.data.split import LeakageFreeSplitter


class TestLeakageFreeSplitter(unittest.TestCase):

    def setUp(self):
        self.splitter = LeakageFreeSplitter(
            train_ratio=0.70, val_ratio=0.15, test_ratio=0.15, random_seed=42
        )

    def test_zero_leakage_across_splits(self):
        """Ensures that distinct source groups NEVER cross partition boundaries."""
        # Create a mock manifest where each group has multiple samples
        records = []
        for group_id in range(1, 31):
            gid_str = f"donor_host_{group_id}"
            # 3 samples per group (e.g. authentic, copy-move variant, spliced variant)
            for s_id in range(1, 4):
                records.append({
                    "sample_id": f"sample_{group_id}_{s_id}",
                    "source_group_id": gid_str,
                    "validation_status": "VALID",
                })

        df = pd.DataFrame(records)
        split_df = self.splitter.split_dataframe(df, group_col="source_group_id")

        self.assertIn("split", split_df.columns)
        self.assertTrue(self.splitter.verify_no_leakage(split_df, group_col="source_group_id"))

        # Check disjoint sets
        train_groups = set(split_df[split_df["split"] == "train"]["source_group_id"])
        val_groups = set(split_df[split_df["split"] == "val"]["source_group_id"])
        test_groups = set(split_df[split_df["split"] == "test"]["source_group_id"])

        self.assertTrue(train_groups.isdisjoint(val_groups))
        self.assertTrue(train_groups.isdisjoint(test_groups))
        self.assertTrue(val_groups.isdisjoint(test_groups))


if __name__ == "__main__":
    unittest.main()
