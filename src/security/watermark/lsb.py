"""
Least Significant Bit (LSB) Spatial Domain Watermarking.
Provides a fast, high-fidelity spatial baseline with PRNG key-based spatial dispersion.
Serves as a fragile watermark baseline to compare against robust frequency-domain methods.
"""
import time
from typing import Any, Dict, Optional, Tuple, Union

import cv2
import numpy as np

from src.security.payload import AuthenticationPayload, MAGIC_HEADER
from src.security.watermark.base import (
    BaseWatermarker,
    bits_to_bytes,
    bytes_to_bits,
    compute_psnr,
    compute_ssim,
)
from src.utils.logger import get_logger

logger = get_logger("lsb_watermark")


class LSBWatermarker(BaseWatermarker):
    """Spatial domain Least Significant Bit (LSB) watermarking baseline with seeded permutation."""

    def __init__(self, seed: int = 42, channel: int = 2):
        self.seed = seed
        self.channel = channel  # Blue channel by default (lowest human perceptual sensitivity)

    @property
    def method_name(self) -> str:
        return f"LSB-Spatial-PRNG (Seed={self.seed}, Channel={self.channel})"

    @property
    def domain(self) -> str:
        return "spatial_lsb"

    def get_capacity_bits(self, image_shape: Tuple[int, int, ...]) -> int:
        h, w = image_shape[:2]
        return h * w

    def _prepare_payload_bytes(self, payload: Union[bytes, AuthenticationPayload]) -> bytes:
        if isinstance(payload, AuthenticationPayload):
            return payload.to_binary()
        return payload

    def embed(
        self, image: np.ndarray, payload: Union[bytes, AuthenticationPayload], **kwargs
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        t_start = time.perf_counter()
        payload_bytes = self._prepare_payload_bytes(payload)
        payload_bits = bytes_to_bits(payload_bytes)
        num_bits = len(payload_bits)

        h, w = image.shape[:2]
        capacity = self.get_capacity_bits((h, w))

        if num_bits > capacity:
            raise ValueError(
                f"Payload size ({num_bits} bits) exceeds spatial capacity ({capacity} bits)."
            )

        watermarked = image.copy()
        flat_ch = watermarked[:, :, self.channel].flatten()

        # Seeded permutation indices for dispersion across spatial domain
        rng = np.random.default_rng(self.seed)
        indices = rng.permutation(capacity)[:num_bits]

        # Embed bit into LSB: clear bit 0, OR with target bit
        for i, bit in enumerate(payload_bits):
            idx = indices[i]
            flat_ch[idx] = (flat_ch[idx] & 0xFE) | int(bit)

        watermarked[:, :, self.channel] = flat_ch.reshape((h, w))

        elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        psnr_val = compute_psnr(image, watermarked)
        ssim_val = compute_ssim(image, watermarked)

        stats = {
            "method": self.method_name,
            "domain": self.domain,
            "psnr_db": round(psnr_val, 2),
            "ssim": round(ssim_val, 4),
            "payload_bytes": len(payload_bytes),
            "payload_bits": num_bits,
            "capacity_bits": capacity,
            "embedding_time_ms": round(elapsed_ms, 2),
        }

        return watermarked, stats

    def extract(self, image: np.ndarray, **kwargs) -> Tuple[Optional[bytes], Dict[str, Any]]:
        t_start = time.perf_counter()
        h, w = image.shape[:2]
        capacity = self.get_capacity_bits((h, w))

        flat_ch = image[:, :, self.channel].flatten()

        rng = np.random.default_rng(self.seed)
        indices = rng.permutation(capacity)

        # Read LSBs in permuted order
        raw_bits = (flat_ch[indices] & 0x01).astype(np.uint8)
        raw_bytes = bits_to_bytes(raw_bits)

        extracted_bytes = None
        magic_offset = raw_bytes.find(MAGIC_HEADER)
        crc_valid = False
        parsed_payload = None

        if magic_offset != -1:
            try:
                parsed_payload = AuthenticationPayload.from_binary(raw_bytes[magic_offset:])
                extracted_bytes = parsed_payload.to_binary()
                crc_valid = True
            except Exception as e:
                logger.debug(f"LSB packet decode failed: {e}")

        elapsed_ms = (time.perf_counter() - t_start) * 1000.0

        stats = {
            "method": self.method_name,
            "extraction_success": crc_valid,
            "crc_verified": crc_valid,
            "capacity_bits": capacity,
            "magic_found": (magic_offset != -1),
            "payload_object": parsed_payload,
            "extraction_time_ms": round(elapsed_ms, 2),
        }

        return extracted_bytes, stats
