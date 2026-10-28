"""
Unit tests for Data Leakage Auditing and Cross-Dataset Benchmark components.
"""
import unittest
from pathlib import Path
import tempfile
import cv2
import numpy as np
import pandas as pd
import torch

from scripts.create_reproducible_split import audit_split_leakage
from src.data.cross_dataset_generator import CrossDatasetBenchmarkGenerator


class TestDataLeakageAndCrossDataset(unittest.TestCase):
    """Verifies leakage detection and cross-dataset benchmark generator integrity."""

    def test_leakage_audit_detects_clean_split(self):
        clean_df = pd.DataFrame([
            {"sample_id": "s1", "source_group_id": "g1", "image_hash": "h1", "split": "train", "class_label": "tampered", "manipulation_type": "splicing"},
            {"sample_id": "s2", "source_group_id": "g1", "image_hash": "h2", "split": "train", "class_label": "authentic", "manipulation_type": "authentic"},
            {"sample_id": "s3", "source_group_id": "g2", "image_hash": "h3", "split": "val", "class_label": "tampered", "manipulation_type": "copy-move"},
            {"sample_id": "s4", "source_group_id": "g3", "image_hash": "h4", "split": "test", "class_label": "tampered", "manipulation_type": "splicing"},
        ])
        res = audit_split_leakage(clean_df)
        self.assertTrue(res["leakage_passed"])
        self.assertFalse(res["has_group_leakage"])
        self.assertFalse(res["has_hash_leakage"])

    def test_leakage_audit_catches_group_leakage(self):
        leaky_df = pd.DataFrame([
            {"sample_id": "s1", "source_group_id": "shared_group", "image_hash": "h1", "split": "train", "class_label": "authentic", "manipulation_type": "authentic"},
            {"sample_id": "s2", "source_group_id": "shared_group", "image_hash": "h2", "split": "test", "class_label": "tampered", "manipulation_type": "splicing"},
            {"sample_id": "s3", "source_group_id": "g2", "image_hash": "h3", "split": "val", "class_label": "tampered", "manipulation_type": "copy-move"},
        ])
        res = audit_split_leakage(leaky_df)
        self.assertFalse(res["leakage_passed"])
        self.assertTrue(res["has_group_leakage"])
        self.assertIn("shared_group", res["group_overlaps"]["train_test"])

    def test_leakage_audit_catches_hash_leakage(self):
        duplicate_hash_df = pd.DataFrame([
            {"sample_id": "s1", "source_group_id": "g1", "image_hash": "duplicate_hash_val", "split": "train", "class_label": "authentic", "manipulation_type": "authentic"},
            {"sample_id": "s2", "source_group_id": "g2", "image_hash": "duplicate_hash_val", "split": "test", "class_label": "tampered", "manipulation_type": "splicing"},
            {"sample_id": "s3", "source_group_id": "g3", "image_hash": "h3", "split": "val", "class_label": "tampered", "manipulation_type": "copy-move"},
        ])
        res = audit_split_leakage(duplicate_hash_df)
        self.assertFalse(res["leakage_passed"])
        self.assertTrue(res["has_hash_leakage"])
        self.assertIn("duplicate_hash_val", res["hash_overlaps"]["train_test"])

    def test_cross_dataset_generator_output(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            gen = CrossDatasetBenchmarkGenerator(output_dir=Path(tmp_dir), image_size=(128, 128))
            df = gen.build_cross_dataset()
            self.assertEqual(len(df), 20)
            self.assertEqual(len(df[df["class_label"] == "authentic"]), 4)
            self.assertEqual(len(df[df["manipulation_type"] == "splicing"]), 4)
            self.assertEqual(len(df[df["manipulation_type"] == "copy-move"]), 4)
            self.assertEqual(len(df[df["manipulation_type"] == "inpainting"]), 4)
            self.assertEqual(len(df[df["manipulation_type"] == "generative_inpaint"]), 4)

            # Check that files were created and are readable
            for _, row in df.iterrows():
                self.assertTrue(Path(row["image_path"]).exists())
                if row["class_label"] == "tampered":
                    self.assertTrue(Path(row["mask_path"]).exists())
                    mask = cv2.imread(row["mask_path"], cv2.IMREAD_GRAYSCALE)
                    self.assertGreater(mask.sum(), 0)


if __name__ == "__main__":
    unittest.main()
