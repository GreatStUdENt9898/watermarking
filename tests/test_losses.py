"""
Unit tests for segmentation loss functions.
"""
import unittest

import torch

from src.training.losses import BCEDiceLoss, DiceLoss, FocalLoss, FocalTverskyLoss, get_loss_function


class TestLossFunctions(unittest.TestCase):

    def setUp(self):
        self.b = 2
        self.c = 1
        self.h = 32
        self.w = 32

    def test_dice_loss_bounds_and_gradients(self):
        """Tests that Dice loss is bounded in [0, 1] and computes non-zero gradients."""
        loss_fn = DiceLoss(smooth=1.0)

        # Case 1: Perfect match (high logits where target is 1, low where 0)
        target = torch.zeros(self.b, self.c, self.h, self.w)
        target[:, :, 10:20, 10:20] = 1.0

        perfect_logits = (target * 20.0) - 10.0  # sigmoid -> ~1 where target 1, ~0 where target 0
        loss_perfect = loss_fn(perfect_logits, target)
        self.assertLess(loss_perfect.item(), 0.05)

        # Case 2: Inverted match (high logits where target is 0)
        inverted_logits = -perfect_logits
        loss_inverted = loss_fn(inverted_logits, target)
        self.assertGreater(loss_inverted.item(), 0.8)

        # Gradient check
        logits = torch.randn(self.b, self.c, self.h, self.w, requires_grad=True)
        loss = loss_fn(logits, target)
        loss.backward()
        self.assertIsNotNone(logits.grad)
        self.assertTrue(torch.all(torch.isfinite(logits.grad)))

    def test_bce_dice_hybrid_loss(self):
        """Tests hybrid BCEDiceLoss."""
        loss_fn = BCEDiceLoss(bce_weight=0.5, dice_weight=0.5)
        logits = torch.randn(self.b, self.c, self.h, self.w, requires_grad=True)
        target = torch.randint(0, 2, (self.b, self.c, self.h, self.w)).float()

        loss = loss_fn(logits, target)
        self.assertGreater(loss.item(), 0.0)
        loss.backward()
        self.assertIsNotNone(logits.grad)

    def test_focal_loss(self):
        """Tests FocalLoss."""
        loss_fn = FocalLoss(alpha=0.75, gamma=2.0)
        logits = torch.randn(self.b, self.c, self.h, self.w, requires_grad=True)
        target = torch.randint(0, 2, (self.b, self.c, self.h, self.w)).float()

        loss = loss_fn(logits, target)
        self.assertGreater(loss.item(), 0.0)
        loss.backward()
        self.assertIsNotNone(logits.grad)

    def test_loss_factory(self):
        """Tests get_loss_function factory with configs."""
        cfg = {"loss": {"type": "bce_dice", "bce_weight": 0.6, "dice_weight": 0.4}}
        loss = get_loss_function(cfg)
        self.assertIsInstance(loss, BCEDiceLoss)


if __name__ == "__main__":
    unittest.main()
