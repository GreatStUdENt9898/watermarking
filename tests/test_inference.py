"""
Unit tests for inference module.
"""
from pathlib import Path
import shutil
import tempfile
import unittest

import cv2
import numpy as np
import torch

from inference import run_inference
from src.data.transforms import ForensicTransform
from src.models.unet import UNet


class TestInference(unittest.TestCase):

    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp())
        self.output_dir = self.test_dir / "out"

        # Create dummy test image
        self.img_path = self.test_dir / "test_suspect.png"
        img = np.ones((120, 160, 3), dtype=np.uint8) * 180
        # Draw small dark rectangle
        cv2.rectangle(img, (40, 40), (80, 80), (20, 20, 20), -1)
        cv2.imwrite(str(self.img_path), img)

        self.model = UNet(in_channels=3, out_channels=1, init_features=8)
        self.model.eval()

        self.transform = ForensicTransform(target_size=(64, 64), is_training=False)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_run_inference_outputs(self):
        """Tests that inference outputs probability heatmap, binary mask, and inspection panel."""
        results = run_inference(
            image_path=self.img_path,
            model=self.model,
            transform=self.transform,
            device=torch.device("cpu"),
            threshold=0.5,
            output_dir=self.output_dir,
        )

        self.assertIn("verdict", results)
        self.assertIn("max_probability", results)
        self.assertIn("tamper_ratio", results)
        self.assertEqual(results["dimensions"], [160, 120])

        # Check output files on disk
        heatmap_file = self.output_dir / "test_suspect_heatmap.png"
        mask_file = self.output_dir / "test_suspect_mask.png"
        panel_file = self.output_dir / "test_suspect_inspection_panel.png"

        self.assertTrue(heatmap_file.exists())
        self.assertTrue(mask_file.exists())
        self.assertTrue(panel_file.exists())

        # Verify output mask dimensions match original image dimensions
        saved_mask = cv2.imread(str(mask_file), cv2.IMREAD_GRAYSCALE)
        self.assertEqual(saved_mask.shape, (120, 160))


if __name__ == "__main__":
    unittest.main()
