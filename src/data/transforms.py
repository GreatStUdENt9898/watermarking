"""
Synchronized forensic image and mask transformations.
Ensures identical spatial transformations are applied to both image and mask,
with nearest-neighbor interpolation to preserve crisp binary mask edges.
"""
import random
from typing import Optional, Tuple, Union

import cv2
import numpy as np
import torch


class ForensicTransform:
    """Synchronized preprocessor and augmentor for image-mask pairs."""

    def __init__(
        self,
        target_size: Tuple[int, int] = (256, 256),  # (H, W)
        is_training: bool = False,
        horizontal_flip_prob: float = 0.5,
        vertical_flip_prob: float = 0.5,
        rot90_prob: float = 0.0,
        gaussian_noise_std: float = 0.0,
        normalize_imagenet: bool = True,
    ):
        self.target_size = target_size
        self.is_training = is_training
        self.h_flip_prob = horizontal_flip_prob
        self.v_flip_prob = vertical_flip_prob
        self.rot90_prob = rot90_prob
        self.noise_std = gaussian_noise_std
        self.normalize_imagenet = normalize_imagenet

        # Standard ImageNet normalization parameters
        self.mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        self.std = np.array([0.229, 0.224, 0.225], dtype=np.float32)

    def __call__(
        self, image: np.ndarray, mask: Optional[np.ndarray] = None
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """Processes an image and optional mask into PyTorch tensors.

        Args:
            image: RGB image as uint8 NumPy array of shape (H, W, 3).
            mask: Binary mask as uint8 NumPy array of shape (H, W).
                  If None, creates an all-zero authentic mask.

        Returns:
            Tuple of (image_tensor, mask_tensor):
            image_tensor: FloatTensor of shape (3, H_target, W_target) normalized.
            mask_tensor: FloatTensor of shape (1, H_target, W_target) in {0.0, 1.0}.
        """
        th, tw = self.target_size
        ih, iw = image.shape[:2]

        # 1. Handle missing mask for trusted authentic sample
        if mask is None:
            mask = np.zeros((ih, iw), dtype=np.uint8)
        else:
            # Ensure mask is 2D binary uint8 {0, 1}
            if len(mask.shape) == 3:
                mask = cv2.cvtColor(mask, cv2.COLOR_BGR2GRAY)
            mask = (mask > 0).astype(np.uint8)

        # 2. Synchronized Resizing
        # Image uses bilinear; Mask MUST use nearest neighbor to preserve discrete binary values
        resized_img = cv2.resize(image, (tw, th), interpolation=cv2.INTER_LINEAR)
        resized_mask = cv2.resize(mask, (tw, th), interpolation=cv2.INTER_NEAREST)

        # 3. Synchronized Augmentations (only during training)
        if self.is_training:
            # Random horizontal flip
            if random.random() < self.h_flip_prob:
                resized_img = np.fliplr(resized_img)
                resized_mask = np.fliplr(resized_mask)

            # Random vertical flip
            if random.random() < self.v_flip_prob:
                resized_img = np.flipud(resized_img)
                resized_mask = np.flipud(resized_mask)

            # Random 90-degree rotation (synchronized for both image and mask)
            if self.rot90_prob > 0.0 and random.random() < self.rot90_prob:
                k = random.choice([1, 2, 3])
                resized_img = np.rot90(resized_img, k=k)
                resized_mask = np.rot90(resized_mask, k=k)

            # Gaussian noise injection (image only, simulates sensor noise)
            if self.noise_std > 0.0:
                noise = np.random.normal(0, self.noise_std * 255.0, resized_img.shape).astype(np.float32)
                resized_img = np.clip(resized_img.astype(np.float32) + noise, 0, 255).astype(np.uint8)

        # Ensure array memory layout is contiguous after flips
        resized_img = np.ascontiguousarray(resized_img)
        resized_mask = np.ascontiguousarray(resized_mask)

        # 4. Normalization and Tensor Conversion
        # Image: [0, 255] -> [0.0, 1.0] -> standard score
        norm_img = resized_img.astype(np.float32) / 255.0
        if self.normalize_imagenet:
            norm_img = (norm_img - self.mean) / self.std

        # Shape conversion: (H, W, C) -> (C, H, W)
        img_tensor = torch.from_numpy(norm_img).permute(2, 0, 1).float()

        # Mask: uint8 {0, 1} -> FloatTensor (1, H, W) with exact values in {0.0, 1.0}
        mask_tensor = torch.from_numpy(resized_mask).unsqueeze(0).float()

        return img_tensor, mask_tensor
