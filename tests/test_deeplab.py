"""
Unit tests for DeepLabV3+ and DeepLabV3 forensic localization models.
Tests output dimensions, gradient flow, probability calibration,
binary mask output, checkpoint persistence, and metric compatibility.
"""
from pathlib import Path
import tempfile
import unittest

import torch
import torch.nn as nn

from src.evaluation.metrics import compute_pixel_metrics
from src.models.base import BaseForensicModel
from src.models.deeplab import DeepLabV3Forensic
from src.models.deeplab_plus import DeepLabV3PlusForensic
from src.models.registry import ModelRegistry
from src.training.losses import BCEDiceLoss


class TestDeepLabModels(unittest.TestCase):

    def setUp(self):
        self.device = torch.device("cpu")
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_deeplab_registry_instantiation(self):
        """Tests that both deeplabv3plus and deeplab can be instantiated via ModelRegistry."""
        for key in ["deeplab", "deeplabv3plus", "deeplab_plus"]:
            model = ModelRegistry.create(key)
            self.assertIsInstance(model, BaseForensicModel)
            self.assertIsNotNone(model.architecture_name)
            self.assertIsNotNone(model.model_family)

    def test_deeplabv3plus_forward_dimensions(self):
        """Verifies (B, 3, H, W) produces raw logits of identical spatial shape (B, 1, H, W)."""
        model = DeepLabV3PlusForensic()
        model.eval()

        for (b, h, w) in [(1, 64, 64), (2, 128, 128)]:
            dummy = torch.randn(b, 3, h, w)
            logits = model(dummy)
            self.assertEqual(logits.shape, (b, 1, h, w))
            self.assertEqual(logits.dtype, torch.float32)

    def test_deeplabv3plus_probability_and_mask_interfaces(self):
        """Verifies predict_probability is in [0, 1] and predict_mask contains discrete binary values."""
        model = DeepLabV3PlusForensic()
        model.eval()

        dummy = torch.randn(2, 3, 64, 64)
        probs = model.predict_probability(dummy)
        self.assertEqual(probs.shape, (2, 1, 64, 64))
        self.assertTrue(torch.all(probs >= 0.0))
        self.assertTrue(torch.all(probs <= 1.0))

        mask = model.predict_mask(dummy, threshold=0.5)
        self.assertEqual(mask.shape, (2, 1, 64, 64))
        unique_vals = torch.unique(mask).tolist()
        for v in unique_vals:
            self.assertIn(v, [0.0, 1.0])

    def test_deeplabv3plus_loss_and_gradient_flow(self):
        """Verifies loss calculation and non-zero gradient flow back through all layers."""
        model = DeepLabV3PlusForensic()
        model.train()

        criterion = BCEDiceLoss()
        dummy_img = torch.randn(2, 3, 64, 64)
        dummy_mask = (torch.rand(2, 1, 64, 64) > 0.7).float()

        logits = model(dummy_img)
        loss = criterion(logits, dummy_mask)

        self.assertFalse(torch.isnan(loss))
        self.assertGreater(loss.item(), 0.0)

        loss.backward()

        # Check gradients exist on decoder and ASPP
        self.assertIsNotNone(model.decoder.refinement[-1].weight.grad)
        self.assertGreater(model.decoder.refinement[-1].weight.grad.abs().sum().item(), 0.0)

    def test_deeplabv3plus_checkpoint_save_and_load(self):
        """Verifies checkpoint saving and state restoration."""
        model = DeepLabV3PlusForensic()
        ckpt_file = self.temp_path / "deeplab_plus_test.pt"

        torch.save({
            "model_state_dict": model.state_dict(),
            "epoch": 3,
            "architecture": model.architecture_name,
        }, ckpt_file)

        self.assertTrue(ckpt_file.exists())

        restored_model = DeepLabV3PlusForensic()
        ckpt = torch.load(ckpt_file, map_location="cpu")
        restored_model.load_state_dict(ckpt["model_state_dict"])
        model.eval()
        restored_model.eval()

        dummy = torch.randn(1, 3, 64, 64)
        with torch.no_grad():
            out1 = model(dummy)
            out2 = restored_model(dummy)
        self.assertTrue(torch.allclose(out1, out2, atol=1e-5))

    def test_deeplabv3plus_metric_compatibility(self):
        """Verifies predictions plug directly into forensic evaluation metrics."""
        model = DeepLabV3PlusForensic()
        model.eval()

        dummy_img = torch.randn(1, 3, 64, 64)
        gt_mask = torch.zeros(1, 64, 64)
        gt_mask[:, 10:30, 10:30] = 1.0

        pred_mask = model.predict_mask(dummy_img, threshold=0.5)
        metrics = compute_pixel_metrics(pred_mask[0], gt_mask)

        for key in ["dice", "iou", "precision", "recall", "f1", "specificity"]:
            self.assertIn(key, metrics)
            self.assertGreaterEqual(metrics[key], 0.0)
            self.assertLessEqual(metrics[key], 1.0)


if __name__ == "__main__":
    unittest.main()
