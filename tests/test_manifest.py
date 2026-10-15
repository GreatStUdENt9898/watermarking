"""
Unit tests for ManifestManager and ForensicTamperDataset.
"""
from pathlib import Path
import shutil
import tempfile
import unittest

import cv2
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader

from src.data.dataset import ForensicTamperDataset
from src.data.discovery import DatasetSample
from src.data.manifest import ManifestManager
from src.data.split import LeakageFreeSplitter
from src.data.validators import ForensicDatasetValidator


class TestManifestAndDataset(unittest.TestCase):

    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp())
        self.validator = ForensicDatasetValidator()
        self.splitter = LeakageFreeSplitter(train_ratio=0.6, val_ratio=0.2, test_ratio=0.2, random_seed=42)

        # Create valid test image & mask
        self.img_path = self.test_dir / "valid_img.png"
        self.mask_path = self.test_dir / "valid_mask.png"
        img = np.ones((100, 100, 3), dtype=np.uint8) * 150
        mask = np.zeros((100, 100), dtype=np.uint8)
        mask[20:50, 20:50] = 255
        cv2.imwrite(str(self.img_path), img)
        cv2.imwrite(str(self.mask_path), mask)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_manifest_creation_and_filtering(self):
        sample = DatasetSample(
            sample_id="sample_01",
            image_path=self.img_path,
            mask_path=self.mask_path,
            class_label="tampered",
            manipulation_type="splicing",
            dataset_source="test_src",
            source_group_id="group_test",
        )
        res = self.validator.validate_sample(sample)
        manifest_df = ManifestManager.create_manifest([res], splitter=self.splitter)

        self.assertEqual(len(manifest_df), 1)
        self.assertEqual(manifest_df.iloc[0]["validation_status"], "VALID")
        self.assertIn(manifest_df.iloc[0]["split"], ["train", "val", "test"])

        # Test save and load
        csv_out = self.test_dir / "manifest.csv"
        ManifestManager.save_manifest(manifest_df, csv_out)
        self.assertTrue(csv_out.exists())

        loaded_df = ManifestManager.load_manifest(csv_out)
        self.assertEqual(len(loaded_df), 1)

        # Test PyTorch dataset integration
        dataset = ForensicTamperDataset(manifest=loaded_df, target_size=(64, 64))
        self.assertEqual(len(dataset), 1)

        img_t, mask_t, meta = dataset[0]
        self.assertEqual(img_t.shape, (3, 64, 64))
        self.assertEqual(mask_t.shape, (1, 64, 64))
        self.assertEqual(meta["sample_id"], "sample_01")

        # Test PyTorch DataLoader batching
        loader = DataLoader(dataset, batch_size=1)
        for b_img, b_mask, b_meta in loader:
            self.assertEqual(b_img.shape, (1, 3, 64, 64))
            self.assertEqual(b_mask.shape, (1, 1, 64, 64))


if __name__ == "__main__":
    unittest.main()
