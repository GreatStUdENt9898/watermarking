"""
Training engine for pixel-level tamper localization models.
Manages epoch loops, metric evaluation, early stopping, and checkpoint management.
"""
import json
from pathlib import Path
import time
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
from torch.optim import Optimizer
from torch.optim.lr_scheduler import _LRScheduler, ReduceLROnPlateau
from torch.utils.data import DataLoader

from src.evaluation.metrics import MetricTracker, compute_pixel_metrics
from src.utils.logger import get_logger

logger = get_logger("model_trainer")


def set_seed(seed: int = 42):
    """Sets deterministic random seeds across PyTorch and NumPy."""
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    np.random.seed(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


class ForensicModelTrainer:
    """Orchestrates model training, validation, early stopping, and checkpointing."""

    def __init__(
        self,
        model: nn.Module,
        train_loader: DataLoader,
        val_loader: DataLoader,
        criterion: nn.Module,
        optimizer: Optimizer,
        config: Dict,
        device: torch.device,
        scheduler: Optional[_LRScheduler] = None,
    ):
        self.model = model.to(device)
        self.train_loader = train_loader
        self.val_loader = val_loader
        self.criterion = criterion
        self.optimizer = optimizer
        self.config = config
        self.device = device
        self.scheduler = scheduler

        # Training configs
        train_cfg = config.get("training", {})
        self.epochs = train_cfg.get("epochs", 5)
        self.threshold = config.get("model", {}).get("threshold", 0.5)
        self.mixed_precision = (
            train_cfg.get("mixed_precision", False) and device.type == "cuda"
        )
        if hasattr(torch, "amp") and hasattr(torch.amp, "GradScaler"):
            self.scaler = torch.amp.GradScaler("cuda", enabled=self.mixed_precision)
        else:
            self.scaler = torch.cuda.amp.GradScaler(enabled=self.mixed_precision)

        # Early stopping configs
        self.early_stopping_enabled = train_cfg.get("early_stopping", True)
        self.early_stopping_patience = train_cfg.get("early_stopping_patience", 4)
        self.early_stopping_metric = train_cfg.get("early_stopping_metric", "val_loss")
        self.early_stopping_mode = train_cfg.get("early_stopping_mode", "min")
        self.patience_counter = 0

        self.best_metric_value = (
            float("inf") if self.early_stopping_mode == "min" else float("-inf")
        )

        # Paths
        paths_cfg = config.get("paths", {})
        self.checkpoint_dir = Path(paths_cfg.get("checkpoint_dir", "checkpoints"))
        self.best_checkpoint_path = Path(
            paths_cfg.get("best_checkpoint", "checkpoints/best_unet_baseline.pt")
        )
        self.latest_checkpoint_path = Path(
            paths_cfg.get("latest_checkpoint", "checkpoints/latest_checkpoint.pt")
        )
        self.history_path = Path(
            paths_cfg.get("history_path", "checkpoints/training_history.json")
        )

        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self.history: List[Dict] = []

    def train_epoch(self) -> float:
        """Executes a single training epoch."""
        self.model.train()
        running_loss = 0.0
        total_samples = 0

        for images, masks, _ in self.train_loader:
            images = images.to(self.device)
            masks = masks.to(self.device)
            batch_size = images.size(0)

            self.optimizer.zero_grad()

            if self.mixed_precision:
                with torch.cuda.amp.autocast():
                    logits = self.model(images)
                    loss = self.criterion(logits, masks)
                self.scaler.scale(loss).backward()
                self.scaler.step(self.optimizer)
                self.scaler.update()
            else:
                logits = self.model(images)
                loss = self.criterion(logits, masks)
                loss.backward()
                self.optimizer.step()

            running_loss += loss.item() * batch_size
            total_samples += batch_size

        epoch_loss = running_loss / max(total_samples, 1)
        return epoch_loss

    def validate(self) -> Tuple[float, Dict[str, float]]:
        """Evaluates model performance on the validation set."""
        self.model.eval()
        running_loss = 0.0
        total_samples = 0
        tracker = MetricTracker()

        with torch.no_grad():
            for images, masks, _ in self.val_loader:
                images = images.to(self.device)
                masks = masks.to(self.device)
                batch_size = images.size(0)

                logits = self.model(images)
                loss = self.criterion(logits, masks)
                running_loss += loss.item() * batch_size
                total_samples += batch_size

                # Compute pixel metrics on predictions
                probs = torch.sigmoid(logits)
                pred_binary = (probs >= self.threshold).float()

                for b in range(batch_size):
                    sample_metrics = compute_pixel_metrics(
                        pred_binary[b], masks[b]
                    )
                    tracker.update(sample_metrics, batch_size=1)

        val_loss = running_loss / max(total_samples, 1)
        val_metrics = tracker.get_averages()
        return val_loss, val_metrics

    def _is_improvement(self, current_val: float) -> bool:
        """Checks if current metric is strictly an improvement."""
        if self.early_stopping_mode == "min":
            return current_val < self.best_metric_value
        else:
            return current_val > self.best_metric_value

    def save_checkpoint(
        self,
        epoch: int,
        val_loss: float,
        val_metrics: Dict[str, float],
        is_best: bool = False,
    ):
        """Serializes model weights, optimizer state, and training metadata."""
        checkpoint_data = {
            "epoch": epoch,
            "model_state_dict": self.model.state_dict(),
            "optimizer_state_dict": self.optimizer.state_dict(),
            "val_loss": val_loss,
            "val_metrics": val_metrics,
            "config": self.config,
            "training_history": self.history,
        }

        # Save latest
        torch.save(checkpoint_data, self.latest_checkpoint_path)

        # Save best
        if is_best:
            metric_val = (
                val_loss
                if "loss" in self.early_stopping_metric
                else val_metrics.get("f1", 0.0)
            )
            torch.save(checkpoint_data, self.best_checkpoint_path)
            logger.info(
                f"Saved new best checkpoint to {self.best_checkpoint_path} "
                f"({self.early_stopping_metric}: {metric_val:.4f})"
            )

    def fit(self) -> List[Dict]:
        """Runs the complete training and validation pipeline."""
        logger.info(
            f"Starting U-Net baseline training: {self.epochs} epochs on device '{self.device}' "
            f"({len(self.train_loader.dataset)} train samples, {len(self.val_loader.dataset)} val samples)."
        )

        start_time = time.time()

        for epoch in range(1, self.epochs + 1):
            epoch_start = time.time()

            # Train and Validate
            train_loss = self.train_epoch()
            val_loss, val_metrics = self.validate()

            elapsed_epoch = time.time() - epoch_start
            current_lr = self.optimizer.param_groups[0]["lr"]

            # Step scheduler
            if isinstance(self.scheduler, ReduceLROnPlateau):
                self.scheduler.step(val_loss)
            elif self.scheduler is not None:
                self.scheduler.step()

            # Record epoch log
            epoch_record = {
                "epoch": epoch,
                "train_loss": round(train_loss, 5),
                "val_loss": round(val_loss, 5),
                "val_dice": val_metrics["dice"],
                "val_iou": val_metrics["iou"],
                "val_precision": val_metrics["precision"],
                "val_recall": val_metrics["recall"],
                "val_f1": val_metrics["f1"],
                "val_specificity": val_metrics["specificity"],
                "lr": current_lr,
                "time_sec": round(elapsed_epoch, 2),
            }
            self.history.append(epoch_record)

            # Log formatted report per epoch
            logger.info(
                f"Epoch [{epoch:02d}/{self.epochs:02d}] "
                f"Train Loss: {train_loss:.4f} | Val Loss: {val_loss:.4f} | "
                f"Val F1: {val_metrics['f1']:.4f} | Val IoU: {val_metrics['iou']:.4f} | "
                f"Val Dice: {val_metrics['dice']:.4f} | "
                f"P: {val_metrics['precision']:.4f} R: {val_metrics['recall']:.4f} | "
                f"LR: {current_lr:.6f} | Time: {elapsed_epoch:.1f}s"
            )

            # Determine checkpoint target metric
            target_metric = (
                val_loss
                if self.early_stopping_metric == "val_loss"
                else val_metrics.get("f1", 0.0)
            )

            is_best = self._is_improvement(target_metric)
            if is_best:
                self.best_metric_value = target_metric
                self.patience_counter = 0
                self.save_checkpoint(epoch, val_loss, val_metrics, is_best=True)
            else:
                self.patience_counter += 1
                self.save_checkpoint(epoch, val_loss, val_metrics, is_best=False)

            # Early stopping check
            if (
                self.early_stopping_enabled
                and self.patience_counter >= self.early_stopping_patience
            ):
                logger.info(
                    f"Early stopping triggered at epoch {epoch} (no improvement in {self.patience_counter} epochs)."
                )
                break

        total_time = time.time() - start_time
        logger.info(f"Training completed in {total_time:.1f}s.")

        # Export training history JSON
        with open(self.history_path, "w", encoding="utf-8") as f:
            json.dump(self.history, f, indent=2)
        logger.info(f"Training history saved to {self.history_path}")

        return self.history
