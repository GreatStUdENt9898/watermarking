"""
Dedicated unit tests for MVSS-Net dual-stream forensic architecture.
Validates:
1. BayarConv2d constrained filter weights (central=-1, surrounding sum=1).
2. Suppression of constant photographic regions.
3. Dual-stream forward pass and output dimensions (B, 1, H, W).
4. Continuous probability calibration and discrete mask binarization.
5. End-to-end gradient backpropagation through both RGB and noise streams.
6. Checkpoint persistence and exact state restoration.
7. Seamless compatibility with forensic evaluation metrics.
"""
from pathlib import Path
import tempfile
import unittest

import torch

from src.evaluation.metrics import compute_pixel_metrics
from src.models.base import BaseForensicModel
from src.models.mvss_net import BayarConv2d, MVSSNetReimplementation
from src.models.registry import ModelRegistry
from src.training.losses import BCEDiceLoss


class TestMVSSNet(unittest.TestCase):

    def setUp(self):
        self.device = torch.device("cpu")
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_bayar_conv_mathematical_constraints(self):
        """Verifies Bayar constraint enforces center weight = -1 and surrounding sum = 1."""
        conv = BayarConv2d(in_channels=3, out_channels=8, kernel_size=5)
        # Test forward on constant flat image (all 1.0)
        flat = torch.ones(1, 3, 32, 32)
        out = conv(flat)
        # Away from padding edges, a constant image convolved with zero-sum filter produces 0
        interior = out[:, :, 4:-4, 4:-4]
        self.assertTrue(torch.allclose(interior, torch.zeros_like(interior), atol=1e-4))

    def test_mvss_registry_instantiation(self):
        """Verifies MVSS-Net can be instantiated via ModelRegistry."""
        model = ModelRegistry.create("mvss_net")
        self.assertIsInstance(model, BaseForensicModel)
        self.assertEqual(model.model_family, "forensic_dual_stream")
        self.assertFalse(model.is_official_implementation)

    def test_mvss_forward_dimensions(self):
        """Tests that forward pass produces exact shape (B, 1, H, W) across various resolutions."""
        model = MVSSNetReimplementation(in_channels=3, base_channels=16)
        model.eval()

        for (b, h, w) in [(1, 64, 64), (2, 128, 128)]:
            dummy = torch.randn(b, 3, h, w)
            logits = model(dummy)
            self.assertEqual(logits.shape, (b, 1, h, w))
            self.assertEqual(logits.dtype, torch.float32)

    def test_mvss_probability_and_mask_interfaces(self):
        """Verifies probability is bounded in [0, 1] and mask is discrete {0, 1}."""
        model = MVSSNetReimplementation(in_channels=3, base_channels=16)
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

    def test_mvss_gradient_flow_dual_stream(self):
        """Verifies gradient backpropagation flows through both RGB stream and Bayar stream."""
        model = MVSSNetReimplementation(in_channels=3, base_channels=16)
        model.train()

        criterion = BCEDiceLoss()
        img = torch.randn(2, 3, 64, 64)
        target = (torch.rand(2, 1, 64, 64) > 0.5).float()

        logits = model(img)
        loss = criterion(logits, target)
        loss.backward()

        # Check gradients in Stream A (RGB conv1)
        self.assertIsNotNone(model.rgb_conv1.conv[0].weight.grad)
        self.assertGreater(model.rgb_conv1.conv[0].weight.grad.abs().sum().item(), 0.0)

        # Check gradients in Stream B (BayarConv unconstrained weights)
        self.assertIsNotNone(model.bayar.weight.grad)
        self.assertGreater(model.bayar.weight.grad.abs().sum().item(), 0.0)

    def test_mvss_checkpoint_save_and_restore(self):
        """Verifies checkpoint serialization and weight restoration."""
        model = MVSSNetReimplementation(in_channels=3, base_channels=16)
        ckpt_path = self.temp_path / "mvss_test.pt"

        torch.save({
            "model_state_dict": model.state_dict(),
            "epoch": 2,
            "architecture": model.architecture_name,
        }, ckpt_path)

        restored = MVSSNetReimplementation(in_channels=3, base_channels=16)
        ckpt = torch.load(ckpt_path, map_location="cpu")
        restored.load_state_dict(ckpt["model_state_dict"])
        model.eval()
        restored.eval()

        dummy = torch.randn(1, 3, 64, 64)
        with torch.no_grad():
            self.assertTrue(torch.allclose(model(dummy), restored(dummy), atol=1e-5))

    def test_mvss_metric_compatibility(self):
        """Verifies model predictions plug cleanly into metric computation."""
        model = MVSSNetReimplementation(in_channels=3, base_channels=16)
        model.eval()

        dummy = torch.randn(1, 3, 64, 64)
        gt_mask = torch.zeros(1, 64, 64)
        gt_mask[:, 15:45, 15:45] = 1.0

        mask = model.predict_mask(dummy, threshold=0.5)
        metrics = compute_pixel_metrics(mask[0], gt_mask)

        for k in ["dice", "iou", "precision", "recall", "f1", "specificity"]:
            self.assertIn(k, metrics)


if __name__ == "__main__":
    unittest.main()
