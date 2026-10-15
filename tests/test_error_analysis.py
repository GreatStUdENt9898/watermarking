"""
Unit tests for forensic error analysis and diagnostic visualization.
"""
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch

from src.evaluation.error_analysis import (
    analyze_boundary_vs_interior_errors,
    create_error_map,
    denormalize_image,
)


class TestErrorAnalysis(unittest.TestCase):
    """Verifies error map logic, boundary/interior error decomposition, and image denormalization."""

    def test_denormalize_image_shape_and_bounds(self):
        """Verifies (3, H, W) normalized tensor converts to uint8 RGB (H, W, 3) in [0, 255]."""
        tensor = torch.zeros((3, 64, 64), dtype=torch.float32)
        rgb = denormalize_image(tensor)
        self.assertEqual(rgb.shape, (64, 64, 3))
        self.assertEqual(rgb.dtype, np.uint8)
        self.assertTrue(np.all(rgb >= 0))
        self.assertTrue(np.all(rgb <= 255))

    def test_create_error_map_pixel_counts(self):
        """Verifies exact TP, FP, FN, TN pixel counting."""
        target = np.zeros((10, 10), dtype=np.uint8)
        pred = np.zeros((10, 10), dtype=np.uint8)

        # Set 4 target tampered pixels
        target[2:4, 2:4] = 1

        # Model correctly predicts 2 of them (TP=2), misses 2 (FN=2), and predicts 3 false alarms (FP=3)
        pred[2, 2:4] = 1  # 2 TP
        pred[5, 5:8] = 1  # 3 FP

        error_map, counts = create_error_map(target, pred)

        self.assertEqual(counts["tp_pixels"], 2)
        self.assertEqual(counts["fp_pixels"], 3)
        self.assertEqual(counts["fn_pixels"], 2)
        self.assertEqual(counts["tn_pixels"], 100 - (2 + 3 + 2))
        self.assertEqual(counts["total_pixels"], 100)
        self.assertEqual(error_map.shape, (10, 10, 3))

    def test_boundary_vs_interior_spatial_analysis(self):
        """Verifies separation of missed pixels into boundary vs interior bands."""
        # 20x20 mask with a 10x10 tampered box in center
        target = np.zeros((30, 30), dtype=np.uint8)
        target[10:20, 10:20] = 1

        # Empty prediction: all 100 tampered pixels are FN
        pred = np.zeros((30, 30), dtype=np.uint8)

        analysis = analyze_boundary_vs_interior_errors(target, pred, boundary_width=1)
        self.assertTrue(analysis["has_tamper"])
        self.assertEqual(analysis["total_fn"], 100)
        self.assertGreater(analysis["boundary_fn_ratio"], 0.0)
        self.assertGreater(analysis["interior_fn_ratio"], 0.0)
        self.assertAlmostEqual(analysis["boundary_fn_ratio"] + analysis["interior_fn_ratio"], 1.0, places=3)

    def test_authentic_sample_has_zero_boundary(self):
        """Verifies authentic all-zero mask returns has_tamper=False."""
        target = np.zeros((20, 20), dtype=np.uint8)
        pred = np.zeros((20, 20), dtype=np.uint8)

        analysis = analyze_boundary_vs_interior_errors(target, pred)
        self.assertFalse(analysis["has_tamper"])
        self.assertEqual(analysis["boundary_fn_ratio"], 0.0)


if __name__ == "__main__":
    unittest.main()
