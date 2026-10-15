"""
Unit tests for ForensicModelTrainer and checkpoint lifecycle.
"""
from pathlib import Path
import shutil
import tempfile
import unittest

import torch
import torch.nn as nn
from torch.optim import AdamW
from torch.utils.data import DataLoader, TensorDataset

from src.models.unet import UNet
from src.training.losses import BCEDiceLoss
from src.training.trainer import ForensicModelTrainer, set_seed


class TestTrainer(unittest.TestCase):

    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp())
        set_seed(42)

        # Create dummy TensorDatasets
        x_train = torch.randn(4, 3, 32, 32)
        y_train = torch.randint(0, 2, (4, 1, 32, 32)).float()
        x_val = torch.randn(2, 3, 32, 32)
        y_val = torch.randint(0, 2, (2, 1, 32, 32)).float()

        self.train_loader = DataLoader(TensorDataset(x_train, y_train, torch.zeros(4)), batch_size=2)
        self.val_loader = DataLoader(TensorDataset(x_val, y_val, torch.zeros(2)), batch_size=2)

        self.model = UNet(in_channels=3, out_channels=1, init_features=8)
        self.criterion = BCEDiceLoss()
        self.optimizer = AdamW(self.model.parameters(), lr=0.01)

        self.config = {
            "training": {
                "epochs": 2,
                "early_stopping": True,
                "early_stopping_patience": 2,
                "early_stopping_metric": "val_loss",
                "early_stopping_mode": "min",
                "mixed_precision": False,
            },
            "model": {"threshold": 0.5},
            "paths": {
                "checkpoint_dir": str(self.test_dir / "checkpoints"),
                "best_checkpoint": str(self.test_dir / "checkpoints" / "best.pt"),
                "latest_checkpoint": str(self.test_dir / "checkpoints" / "latest.pt"),
                "history_path": str(self.test_dir / "checkpoints" / "history.json"),
            },
        }

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_train_and_checkpoint_lifecycle(self):
        """Tests that training runs, reports metrics, and serializes restorable checkpoints."""
        trainer = ForensicModelTrainer(
            model=self.model,
            train_loader=self.train_loader,
            val_loader=self.val_loader,
            criterion=self.criterion,
            optimizer=self.optimizer,
            config=self.config,
            device=torch.device("cpu"),
        )

        history = trainer.fit()

        self.assertEqual(len(history), 2)
        self.assertIn("train_loss", history[0])
        self.assertIn("val_f1", history[0])
        self.assertIn("val_iou", history[0])

        # Verify best checkpoint was created
        best_pt = Path(self.config["paths"]["best_checkpoint"])
        self.assertTrue(best_pt.exists())
        latest_pt = Path(self.config["paths"]["latest_checkpoint"])
        self.assertTrue(latest_pt.exists())

        # Verify checkpoint loading and state restoration from latest.pt
        checkpoint = torch.load(latest_pt, map_location="cpu")
        self.assertIn("model_state_dict", checkpoint)
        self.assertIn("optimizer_state_dict", checkpoint)
        self.assertIn("val_metrics", checkpoint)
        self.assertIn("epoch", checkpoint)
        self.assertEqual(checkpoint["epoch"], 2)

        # Restore into new model
        new_model = UNet(in_channels=3, out_channels=1, init_features=8)
        new_model.load_state_dict(checkpoint["model_state_dict"])
        new_model.eval()
        self.model.eval()

        # Output matches original model
        test_input = torch.randn(1, 3, 32, 32)
        with torch.no_grad():
            out_orig = self.model(test_input)
            out_restored = new_model(test_input)
        self.assertTrue(torch.allclose(out_orig, out_restored, atol=1e-5))


if __name__ == "__main__":
    unittest.main()
