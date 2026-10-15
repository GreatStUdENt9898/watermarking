"""
Unit tests for ForensicTransform.
"""
import unittest

import numpy as np
import torch

from src.data.transforms import ForensicTransform


class TestForensicTransforms(unittest.TestCase):

    def setUp(self):
        self.transform = ForensicTransform(
            target_size=(128, 128),
            is_training=False,
            normalize_imagenet=True,
        )

    def test_synchronized_resizing_and_types(self):
        """Tests that image and mask resize to target dimensions with correct discrete values."""
        # Arbitrary non-square shape
        img = np.random.randint(0, 256, (345, 512, 3), dtype=np.uint8)
        mask = np.zeros((345, 512), dtype=np.uint8)
        mask[100:200, 150:300] = 255  # Tampered patch

        img_t, mask_t = self.transform(img, mask)

        self.assertEqual(img_t.shape, (3, 128, 128))
        self.assertEqual(mask_t.shape, (1, 128, 128))
        self.assertEqual(img_t.dtype, torch.float32)
        self.assertEqual(mask_t.dtype, torch.float32)

        # Nearest neighbor interpolation ensures mask contains ONLY 0.0 or 1.0 (no blurred values)
        unique_vals = torch.unique(mask_t).tolist()
        for v in unique_vals:
            self.assertIn(v, [0.0, 1.0])

    def test_authentic_virtual_mask(self):
        """Passing None for mask produces an exact all-zero mask tensor."""
        img = np.ones((200, 200, 3), dtype=np.uint8) * 100
        img_t, mask_t = self.transform(img, mask=None)

        self.assertEqual(mask_t.shape, (1, 128, 128))
        self.assertEqual(torch.sum(mask_t).item(), 0.0)


if __name__ == "__main__":
    unittest.main()
