"""
Differentiable loss functions for pixel-level tamper localization.
Implements BCE + Dice loss, Focal loss, and Tversky loss to address
the extreme class imbalance typical of small forged regions.
"""
from typing import Dict, Optional

import torch
import torch.nn as nn
import torch.nn.functional as F


class DiceLoss(nn.Module):
    """Soft Dice Loss with Laplace smoothing."""

    def __init__(self, smooth: float = 1.0):
        super().__init__()
        self.smooth = smooth

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        logits: Raw predictions of shape (B, 1, H, W).
        targets: Binary ground-truth of shape (B, 1, H, W) in {0.0, 1.0}.
        """
        probs = torch.sigmoid(logits)

        # Flatten spatial dimensions per batch sample
        probs_flat = probs.view(probs.size(0), -1)
        targets_flat = targets.view(targets.size(0), -1)

        intersection = (probs_flat * targets_flat).sum(dim=1)
        cardinality = (probs_flat * probs_flat).sum(dim=1) + (targets_flat * targets_flat).sum(dim=1)

        dice_score = (2.0 * intersection + self.smooth) / (cardinality + self.smooth)
        loss = 1.0 - dice_score
        return loss.mean()


class BCEDiceLoss(nn.Module):
    """Hybrid loss combining Binary Cross-Entropy with Logits and Soft Dice Loss."""

    def __init__(
        self,
        bce_weight: float = 0.5,
        dice_weight: float = 0.5,
        smooth: float = 1.0,
        pos_weight: Optional[float] = None,
    ):
        super().__init__()
        self.bce_weight = bce_weight
        self.dice_weight = dice_weight
        pos_weight_tensor = torch.tensor([pos_weight]) if pos_weight is not None else None
        self.bce = nn.BCEWithLogitsLoss(pos_weight=pos_weight_tensor)
        self.dice = DiceLoss(smooth=smooth)

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        bce_loss = self.bce(logits, targets)
        dice_loss = self.dice(logits, targets)
        return (self.bce_weight * bce_loss) + (self.dice_weight * dice_loss)


class FocalLoss(nn.Module):
    """Binary Focal Loss to address severe foreground/background class imbalance."""

    def __init__(self, alpha: float = 0.75, gamma: float = 2.0):
        super().__init__()
        self.alpha = alpha
        self.gamma = gamma

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        bce_loss = F.binary_cross_entropy_with_logits(logits, targets, reduction="none")
        probs = torch.sigmoid(logits)
        p_t = probs * targets + (1.0 - probs) * (1.0 - targets)
        alpha_t = self.alpha * targets + (1.0 - self.alpha) * (1.0 - targets)
        focal_weight = alpha_t * torch.pow((1.0 - p_t), self.gamma)
        loss = focal_weight * bce_loss
        return loss.mean()


class FocalTverskyLoss(nn.Module):
    """Focal Tversky Loss optimizing precision vs. recall trade-off on small tampered patches."""

    def __init__(
        self, alpha: float = 0.7, beta: float = 0.3, gamma: float = 0.75, smooth: float = 1.0
    ):
        super().__init__()
        self.alpha = alpha  # Weight for False Positives (precision)
        self.beta = beta    # Weight for False Negatives (recall)
        self.gamma = gamma  # Focusing parameter
        self.smooth = smooth

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        probs = torch.sigmoid(logits)
        probs_flat = probs.view(probs.size(0), -1)
        targets_flat = targets.view(targets.size(0), -1)

        true_pos = (probs_flat * targets_flat).sum(dim=1)
        false_pos = (probs_flat * (1.0 - targets_flat)).sum(dim=1)
        false_neg = ((1.0 - probs_flat) * targets_flat).sum(dim=1)

        tversky = (true_pos + self.smooth) / (
            true_pos + self.alpha * false_pos + self.beta * false_neg + self.smooth
        )
        focal_tversky = torch.pow((1.0 - tversky), self.gamma)
        return focal_tversky.mean()


def get_loss_function(config: Dict) -> nn.Module:
    """Factory creating configured loss module from configuration dictionary."""
    loss_cfg = config.get("loss", {})
    loss_type = loss_cfg.get("type", "bce_dice").lower()

    if loss_type == "bce_dice":
        return BCEDiceLoss(
            bce_weight=loss_cfg.get("bce_weight", 0.5),
            dice_weight=loss_cfg.get("dice_weight", 0.5),
            smooth=loss_cfg.get("smooth", 1.0),
            pos_weight=loss_cfg.get("pos_weight", None),
        )
    elif loss_type == "dice":
        return DiceLoss(smooth=loss_cfg.get("smooth", 1.0))
    elif loss_type == "focal":
        return FocalLoss(
            alpha=loss_cfg.get("focal_alpha", 0.75),
            gamma=loss_cfg.get("focal_gamma", 2.0),
        )
    elif loss_type == "focal_tversky":
        return FocalTverskyLoss(
            alpha=loss_cfg.get("tversky_alpha", 0.7),
            beta=loss_cfg.get("tversky_beta", 0.3),
            gamma=loss_cfg.get("tversky_gamma", 0.75),
            smooth=loss_cfg.get("smooth", 1.0),
        )
    else:
        raise ValueError(f"Unrecognized loss type: {loss_type}")
