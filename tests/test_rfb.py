"""
Unit tests for Receptive Field Block (RFB) and RFBNet forensic architecture.
"""
import unittest

import torch

from src.models.registry import ModelRegistry
from src.models.rfb import BasicRFB, RFBNetForensic


class TestRFBNet(unittest.TestCase):
    """Verifies RFB building blocks and full RFBNet forensic architecture."""

    def test_basic_rfb_shape_and_residual(self):
        rfb = BasicRFB(in_channels=32, out_channels=32, stride=1, scale=0.1)
        x = torch.randn(2, 32, 16, 16)
        out = rfb(x)
        self.assertEqual(out.shape, (2, 32, 16, 16))
        self.assertFalse(torch.isnan(out).any())

    def test_basic_rfb_channel_projection(self):
        rfb = BasicRFB(in_channels=64, out_channels=32, stride=1)
        x = torch.randn(2, 64, 16, 16)
        out = rfb(x)
        self.assertEqual(out.shape, (2, 32, 16, 16))

    def test_rfb_net_forensic_forward_and_probs(self):
        model = RFBNetForensic(in_channels=3, base_channels=16)
        x = torch.randn(2, 3, 64, 64)

        # Forward pass returning raw logits
        logits = model(x)
        self.assertEqual(logits.shape, (2, 1, 64, 64))

        # Probability prediction in [0.0, 1.0]
        probs = model.predict_probability(x)
        self.assertEqual(probs.shape, (2, 1, 64, 64))
        self.assertTrue((probs >= 0.0).all() and (probs <= 1.0).all())

        # Mask prediction {0.0, 1.0}
        mask = model.predict_mask(x, threshold=0.5)
        self.assertEqual(mask.shape, (2, 1, 64, 64))
        unique_vals = torch.unique(mask)
        for v in unique_vals:
            self.assertIn(v.item(), [0.0, 1.0])

    def test_registry_integration(self):
        self.assertTrue(ModelRegistry.is_registered("rfb_net"))
        self.assertTrue(ModelRegistry.is_registered("rfbnet"))
        model = ModelRegistry.create("rfb_net", base_channels=16)
        self.assertIsInstance(model, RFBNetForensic)
        self.assertEqual(model.model_family, "rfb_net")
        total_p, train_p = model.get_num_parameters()
        self.assertGreater(train_p, 0)
        self.assertEqual(total_p, train_p)


if __name__ == "__main__":
    unittest.main()
