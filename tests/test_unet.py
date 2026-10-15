"""
Unit tests for U-Net architecture.
"""
import unittest

import torch

from src.models.unet import UNet


class TestUNet(unittest.TestCase):

    def setUp(self):
        self.model = UNet(
            in_channels=3,
            out_channels=1,
            init_features=16,  # Small for fast test execution
            dropout_prob=0.1,
        )

    def test_forward_output_dimensions(self):
        """Tests that (B, 3, H, W) returns raw logits of exact shape (B, 1, H, W)."""
        x = torch.randn(2, 3, 64, 64)
        logits = self.model(x)

        self.assertEqual(logits.shape, (2, 1, 64, 64))
        self.assertEqual(logits.dtype, torch.float32)

    def test_predict_probability_range(self):
        """Tests that probability output is strictly constrained to [0.0, 1.0]."""
        x = torch.randn(2, 3, 64, 64)
        probs = self.model.predict_probability(x)

        self.assertEqual(probs.shape, (2, 1, 64, 64))
        self.assertTrue(torch.all(probs >= 0.0))
        self.assertTrue(torch.all(probs <= 1.0))

    def test_predict_mask_discrete_values(self):
        """Tests that predicted mask contains strictly discrete binary values {0.0, 1.0}."""
        x = torch.randn(2, 3, 64, 64)
        mask = self.model.predict_mask(x, threshold=0.5)

        self.assertEqual(mask.shape, (2, 1, 64, 64))
        unique_vals = torch.unique(mask).tolist()
        for val in unique_vals:
            self.assertIn(val, [0.0, 1.0])

    def test_parameter_count(self):
        """Verifies model reports positive trainable parameter count."""
        total, trainable = self.model.get_num_parameters()
        self.assertGreater(trainable, 100_000)
        self.assertEqual(total, trainable)


if __name__ == "__main__":
    unittest.main()
