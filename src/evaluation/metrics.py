"""
Pixel-level forensic evaluation metrics.
Computes Dice, IoU, Precision, Recall, F1-Score, and Specificity
with special handling for authentic (all-zero target) images.
"""
from typing import Dict, Tuple

import numpy as np
import torch


def compute_pixel_metrics(
    pred_mask: torch.Tensor, target_mask: torch.Tensor, eps: float = 1e-7
) -> Dict[str, float]:
    """Computes pixel-level localization metrics for a single sample or batch.

    Args:
        pred_mask: Binary prediction tensor in {0.0, 1.0} of shape (B, 1, H, W) or (H, W).
        target_mask: Ground-truth binary mask in {0.0, 1.0} of shape (B, 1, H, W) or (H, W).
        eps: Small epsilon to prevent division by zero.

    Returns:
        Dictionary of scalar metrics: 'dice', 'iou', 'precision', 'recall', 'f1', 'specificity'.
    """
    # Flatten tensors
    pred = (pred_mask.view(-1) > 0.5).float()
    target = (target_mask.view(-1) > 0.5).float()

    tp = (pred * target).sum().item()
    fp = (pred * (1.0 - target)).sum().item()
    fn = ((1.0 - pred) * target).sum().item()
    tn = ((1.0 - pred) * (1.0 - target)).sum().item()

    num_target_tampered = tp + fn
    num_pred_tampered = tp + fp

    # Edge Case: Both target and prediction are completely authentic (all zeros)
    if num_target_tampered == 0:
        if num_pred_tampered == 0:
            # Perfect authentic prediction
            return {
                "dice": 1.0,
                "iou": 1.0,
                "precision": 1.0,
                "recall": 1.0,
                "f1": 1.0,
                "specificity": 1.0,
            }
        else:
            # False alarms on authentic image
            specificity = tn / (tn + fp + eps)
            return {
                "dice": 0.0,
                "iou": 0.0,
                "precision": 0.0,
                "recall": 1.0,  # All 0 actual positives were detected
                "f1": 0.0,
                "specificity": float(specificity),
            }

    # Standard case: Target has tampered pixels
    precision = tp / (tp + fp + eps)
    recall = tp / (tp + fn + eps)
    f1 = (2.0 * precision * recall) / (precision + recall + eps)
    iou = tp / (tp + fp + fn + eps)
    dice = (2.0 * tp) / (2.0 * tp + fp + fn + eps)
    specificity = tn / (tn + fp + eps)

    return {
        "dice": float(dice),
        "iou": float(iou),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "specificity": float(specificity),
    }


class MetricTracker:
    """Accumulates batch metrics during validation and reports epoch averages."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.metrics_sum = {
            "dice": 0.0,
            "iou": 0.0,
            "precision": 0.0,
            "recall": 0.0,
            "f1": 0.0,
            "specificity": 0.0,
        }
        self.count = 0

    def update(self, batch_metrics: Dict[str, float], batch_size: int = 1):
        for k, v in batch_metrics.items():
            if k in self.metrics_sum:
                self.metrics_sum[k] += v * batch_size
        self.count += batch_size

    def get_averages(self) -> Dict[str, float]:
        if self.count == 0:
            return {k: 0.0 for k in self.metrics_sum}
        return {k: round(v / self.count, 4) for k, v in self.metrics_sum.items()}
