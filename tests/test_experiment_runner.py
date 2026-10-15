"""
Unit tests for the Controlled Experiment Manager.
"""
from pathlib import Path
import shutil
import tempfile
import unittest

import pandas as pd
import torch

from src.training.experiment_runner import ControlledExperimentManager


class TestExperimentRunner(unittest.TestCase):
    """Verifies experiment runner initialization, execution, and artifact generation."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.output_dir = Path(self.temp_dir) / "experiments"
        self.manifest_path = Path("data/processed/dataset_manifest.csv")

        self.base_config = {
            "model": {
                "architecture": "mvss_net",
                "threshold": 0.5,
            },
            "loss": {
                "type": "bce_dice",
                "bce_weight": 0.5,
                "dice_weight": 0.5,
            },
            "training": {
                "batch_size": 2,
                "epochs": 1,
                "learning_rate": 0.001,
                "target_size": [64, 64],
                "random_seed": 42,
                "early_stopping": False,
            },
            "paths": {},
        }

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_single_experiment_execution(self):
        """Verifies running a 1-epoch experiment completes, saves checkpoint and returns record."""
        manager = ControlledExperimentManager(
            base_config=self.base_config,
            manifest_path=self.manifest_path,
            output_dir=self.output_dir,
            device=torch.device("cpu"),
        )

        exp_cfg = {
            "experiment_id": "test_exp_smoke",
            "experiment_name": "Test Smoke Run",
            "factor_tested": "smoke_test",
            "hypothesis": "Smoke test for experiment execution.",
            "model_name": "mvss_net",
            "threshold": 0.5,
            "loss": {"type": "bce_dice"},
            "training": {"epochs": 1, "target_size": [64, 64]},
        }

        res = manager.run_single_experiment(exp_cfg)
        record = res["record"]

        self.assertEqual(record["experiment_id"], "test_exp_smoke")
        self.assertIn("val_f1", record)
        self.assertIn("val_iou", record)
        self.assertIn("authentic_fpr", record)
        self.assertTrue(Path(record["checkpoint_path"]).exists())


if __name__ == "__main__":
    unittest.main()
