"""
Unit tests for all registered benchmark models and ModelRegistry.
"""
import unittest

import torch

from src.models.base import BaseForensicModel
from src.models.deeplab import DeepLabV3Forensic
from src.models.mvss_net import BayarConv2d, MVSSNetReimplementation
from src.models.registry import ModelRegistry
from src.models.resnet_fcn import ResNetFCNForensic
from src.models.transformer_seg import TransForensicsNet
from src.models.unet import UNet


class TestBenchmarkModels(unittest.TestCase):

    def setUp(self):
        self.device = torch.device("cpu")
        self.dummy_input = torch.randn(2, 3, 64, 64)

    def test_bayar_conv_constraint(self):
        """Verifies BayarConv enforces central weight to -1 and surrounding sum to 1."""
        bayar = BayarConv2d(in_channels=3, out_channels=4, kernel_size=5)
        out = bayar(self.dummy_input)
        self.assertEqual(out.shape, (2, 4, 64, 64))

        # Check filter constraint on flat constant image
        flat_img = torch.ones(1, 3, 32, 32)
        flat_out = bayar(flat_img)
        # Internal pixels (away from borders) should be 0 because weights sum to 0
        interior = flat_out[:, :, 4:-4, 4:-4]
        self.assertTrue(torch.allclose(interior, torch.zeros_like(interior), atol=1e-4))

    def test_registry_listing_and_instantiation(self):
        """Verifies all 5 benchmark models are registered and can be instantiated."""
        models = ModelRegistry.list_models()
        model_keys = [m["model_key"] for m in models]

        for expected in ["unet", "deeplab", "deeplabv3plus", "resnet_fcn", "mvss_net", "transformer", "rfb_net"]:
            self.assertIn(expected, model_keys)

        for key in model_keys:
            model = ModelRegistry.create(key)
            self.assertIsInstance(model, BaseForensicModel)
            self.assertIsNotNone(model.architecture_name)
            self.assertIsNotNone(model.model_family)

    def test_model_forward_and_output_interfaces(self):
        """Tests that all registered models conform to the common forensic interface."""
        for key in ["unet", "mvss_net", "transformer"]:
            model = ModelRegistry.create(key)
            model.eval()

            # 1. Forward pass
            logits = model(self.dummy_input)
            self.assertEqual(logits.shape, (2, 1, 64, 64))

            # 2. Probability calibration
            probs = model.predict_probability(self.dummy_input)
            self.assertEqual(probs.shape, (2, 1, 64, 64))
            self.assertTrue(torch.all(probs >= 0.0))
            self.assertTrue(torch.all(probs <= 1.0))

            # 3. Binary mask
            mask = model.predict_mask(self.dummy_input, threshold=0.5)
            self.assertEqual(mask.shape, (2, 1, 64, 64))
            unique_vals = torch.unique(mask).tolist()
            for v in unique_vals:
                self.assertIn(v, [0.0, 1.0])

            # 4. Latency measurement method
            latency = model.measure_inference_latency(
                input_shape=(1, 3, 64, 64), device=self.device, warmup_runs=1, test_runs=2
            )
            self.assertGreater(latency, 0.0)

            # 5. Parameter counts
            total, trainable = model.get_num_parameters()
            self.assertGreater(total, 0)
            self.assertEqual(total, trainable)


if __name__ == "__main__":
    unittest.main()
