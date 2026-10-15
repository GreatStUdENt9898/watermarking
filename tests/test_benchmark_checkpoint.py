"""
Unit tests for benchmark_checkpoint script and baseline model registry queries.
"""
from pathlib import Path
import tempfile
import unittest

import torch

from benchmark_checkpoint import benchmark_single_checkpoint
from src.models.base import BaseForensicModel
from src.models.registry import ModelRegistry
from src.models.unet import UNet


class TestBenchmarkCheckpoint(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_registry_baseline_resolution(self):
        """Verifies ModelRegistry returns and instantiates U-Net as baseline."""
        baseline_name = ModelRegistry.get_baseline_name()
        self.assertEqual(baseline_name, "unet")

        model = ModelRegistry.create_baseline(init_features=16)
        self.assertIsInstance(model, BaseForensicModel)
        self.assertIsInstance(model, UNet)
        self.assertEqual(model.model_family, "unet")

    def test_benchmark_single_checkpoint_execution(self):
        """Tests that benchmark_single_checkpoint loads a checkpoint and evaluates validation split."""
        model = UNet(in_channels=3, out_channels=1, init_features=16)
        ckpt_path = self.temp_path / "test_model.pt"

        torch.save({
            "epoch": 1,
            "model_state_dict": model.state_dict(),
            "config": {
                "model": {"init_features": 16, "dropout_prob": 0.0},
                "training": {"target_size": [64, 64]},
            },
        }, ckpt_path)

        manifest_path = Path("data/processed/dataset_manifest.csv")
        if not manifest_path.exists():
            self.skipTest("Manifest file not found, skipping validation split test.")

        result = benchmark_single_checkpoint(
            model_name="unet",
            checkpoint_path=ckpt_path,
            manifest_path=manifest_path,
            split="val",
            threshold=0.5,
            device=torch.device("cpu"),
        )

        self.assertIn("overall_metrics", result)
        self.assertIn("dice", result["overall_metrics"])
        self.assertIn("iou", result["overall_metrics"])
        self.assertIn("avg_inference_latency_ms", result)
        self.assertGreater(result["total_params"], 0)
        self.assertEqual(result["model_key"], "unet")


if __name__ == "__main__":
    unittest.main()
