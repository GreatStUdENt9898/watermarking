"""
Abstract Base Class for Digital Image Watermarking.
Defines common interface for payload embedding, extraction, capacity profiling,
and visual imperceptibility evaluation (PSNR, SSIM).
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Tuple, Union

import cv2
import numpy as np

from src.security.payload import AuthenticationPayload


def compute_psnr(orig: np.ndarray, mod: np.ndarray) -> float:
    """Computes Peak Signal-to-Noise Ratio (PSNR) in decibels (dB)."""
    orig_f = orig.astype(np.float64)
    mod_f = mod.astype(np.float64)
    mse = np.mean((orig_f - mod_f) ** 2)
    if mse == 0.0:
        return 100.0
    max_pixel = 255.0
    return float(20.0 * np.log10(max_pixel / np.sqrt(mse)))


def compute_ssim(orig: np.ndarray, mod: np.ndarray) -> float:
    """Computes Mean Structural Similarity Index Measure (SSIM) across RGB channels."""
    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2

    orig_f = orig.astype(np.float64)
    mod_f = mod.astype(np.float64)

    ssims = []
    channels = orig.shape[2] if len(orig.shape) == 3 else 1

    for ch in range(channels):
        img1 = orig_f[:, :, ch] if channels > 1 else orig_f
        img2 = mod_f[:, :, ch] if channels > 1 else mod_f

        # Gaussian smoothing kernel
        k = cv2.getGaussianKernel(11, 1.5)
        window = k @ k.T

        mu1 = cv2.filter2D(img1, -1, window)[5:-5, 5:-5]
        mu2 = cv2.filter2D(img2, -1, window)[5:-5, 5:-5]

        mu1_sq = mu1 ** 2
        mu2_sq = mu2 ** 2
        mu1_mu2 = mu1 * mu2

        sigma1_sq = cv2.filter2D(img1 ** 2, -1, window)[5:-5, 5:-5] - mu1_sq
        sigma2_sq = cv2.filter2D(img2 ** 2, -1, window)[5:-5, 5:-5] - mu2_sq
        sigma12 = cv2.filter2D(img1 * img2, -1, window)[5:-5, 5:-5] - mu1_mu2

        ssim_map = ((2.0 * mu1_mu2 + c1) * (2.0 * sigma12 + c2)) / (
            (mu1_sq + mu2_sq + c1) * (sigma1_sq + sigma2_sq + c2) + 1e-10
        )
        ssims.append(np.mean(ssim_map))

    return float(np.mean(ssims))


def bytes_to_bits(data: bytes) -> np.ndarray:
    """Converts bytes to 1D uint8 array of binary bits {0, 1}."""
    byte_arr = np.frombuffer(data, dtype=np.uint8)
    return np.unpackbits(byte_arr)


def bits_to_bytes(bits: np.ndarray) -> bytes:
    """Converts 1D uint8 array of binary bits {0, 1} to bytes."""
    # Truncate to multiple of 8 if necessary
    rem = len(bits) % 8
    if rem != 0:
        bits = bits[:-rem]
    packed = np.packbits(bits)
    return packed.tobytes()


class BaseWatermarker(ABC):
    """Abstract interface for invisible forensic watermarking engines."""

    @property
    @abstractmethod
    def method_name(self) -> str:
        """Human-readable identifier of the watermarking algorithm."""
        pass

    @property
    @abstractmethod
    def domain(self) -> str:
        """Domain type: 'frequency_dct', 'frequency_dwt', or 'spatial_lsb'."""
        pass

    @abstractmethod
    def get_capacity_bits(self, image_shape: Tuple[int, int, ...]) -> int:
        """Computes maximum payload capacity in bits for a given image shape."""
        pass

    @abstractmethod
    def embed(
        self, image: np.ndarray, payload: Union[bytes, AuthenticationPayload], **kwargs
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """Embeds binary payload or AuthenticationPayload into the host image.

        Args:
            image: RGB image as uint8 array (H, W, 3).
            payload: Raw bytes or AuthenticationPayload instance.

        Returns:
            Tuple of:
            - watermarked_image: uint8 RGB array (H, W, 3)
            - stats: dictionary with PSNR, SSIM, capacity, bit length, elapsed time.
        """
        pass

    @abstractmethod
    def extract(self, image: np.ndarray, **kwargs) -> Tuple[Optional[bytes], Dict[str, Any]]:
        """Extracts embedded payload bytes from container image.

        Args:
            image: Potentially altered RGB image as uint8 array (H, W, 3).

        Returns:
            Tuple of:
            - extracted_bytes: bytes if valid packet recovered, None if unreadable.
            - stats: extraction diagnostics, packet validation status, CRC check.
        """
        pass
