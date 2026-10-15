"""
Discrete Wavelet Transform (DWT) Invisible Watermarking.
Embeds payload bits into mid-frequency detail subbands (LH) of the luminance channel
via differential coefficient pair modulation, providing robust, imperceptible frequency embedding.
"""
import time
from typing import Any, Dict, Optional, Tuple, Union

import cv2
import numpy as np
import pywt

from src.security.payload import AuthenticationPayload, MAGIC_HEADER
from src.security.watermark.base import (
    BaseWatermarker,
    bits_to_bytes,
    bytes_to_bits,
    compute_psnr,
    compute_ssim,
)
from src.utils.logger import get_logger

logger = get_logger("dwt_watermark")


class DWTWatermarker(BaseWatermarker):
    """Frequency-domain invisible watermarking using 2D Haar DWT and differential coefficient pairing."""

    def __init__(
        self,
        delta: float = 16.0,
        step_q: Optional[float] = None,
        wavelet: str = "haar",
        subband: str = "LH",
    ):
        self.delta = float(step_q if step_q is not None else delta)
        self.wavelet = wavelet
        self.subband = subband.upper()


    @property
    def method_name(self) -> str:
        return f"DWT-2D-{self.wavelet.upper()}-DiffMod (Delta={self.delta:.1f}, {self.subband})"

    @property
    def domain(self) -> str:
        return "frequency_dwt"

    def get_capacity_bits(self, image_shape: Tuple[int, int, ...]) -> int:
        h, w = image_shape[:2]
        sub_h = h // 2
        sub_w = w // 2
        # 1 bit per pair of coefficients
        return (sub_h * sub_w) // 2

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
                f"Payload size ({num_bits} bits) exceeds DWT capacity ({capacity} bits) "
                f"for image dimensions {w}x{h}."
            )

        # Repetition factor
        repetition = max(1, capacity // num_bits)
        effective_bits_len = num_bits * repetition

        # 1. Convert to YCrCb
        img_ycrcb = cv2.cvtColor(image, cv2.COLOR_RGB2YCrCb).astype(np.float64)
        y_channel = img_ycrcb[:, :, 0]

        # 2. 2D DWT Decomposition
        coeffs = pywt.dwt2(y_channel, self.wavelet)
        ll, (lh, hl, hh) = coeffs

        target_subband = lh if self.subband == "LH" else hl
        sub_flat = target_subband.flatten().copy()

        # 3. Differential Coefficient Pair Modulation
        for i in range(effective_bits_len):
            b = payload_bits[i % num_bits]
            c1 = sub_flat[2 * i]
            c2 = sub_flat[2 * i + 1]

            if b == 1:
                if (c1 - c2) < self.delta:
                    diff = self.delta - (c1 - c2)
                    c1 += diff / 2.0
                    c2 -= diff / 2.0
            else:
                if (c2 - c1) < self.delta:
                    diff = self.delta - (c2 - c1)
                    c2 += diff / 2.0
                    c1 -= diff / 2.0

            sub_flat[2 * i] = c1
            sub_flat[2 * i + 1] = c2

        # Reshape subband
        if self.subband == "LH":
            lh_mod = sub_flat.reshape(lh.shape)
            hl_mod = hl
        else:
            lh_mod = lh
            hl_mod = sub_flat.reshape(hl.shape)

        # 4. Inverse 2D DWT Reconstruction
        mod_coeffs = (ll, (lh_mod, hl_mod, hh))
        y_recon = pywt.idwt2(mod_coeffs, self.wavelet)

        y_recon = y_recon[:h, :w]
        y_recon = np.clip(y_recon, 0, 255)

        img_ycrcb[:, :, 0] = y_recon
        watermarked_rgb = cv2.cvtColor(img_ycrcb.astype(np.uint8), cv2.COLOR_YCrCb2RGB)

        elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        psnr_val = compute_psnr(image, watermarked_rgb)
        ssim_val = compute_ssim(image, watermarked_rgb)

        stats = {
            "method": self.method_name,
            "domain": self.domain,
            "psnr_db": round(psnr_val, 2),
            "ssim": round(ssim_val, 4),
            "payload_bytes": len(payload_bytes),
            "payload_bits": num_bits,
            "capacity_bits": capacity,
            "repetition_factor": repetition,
            "embedding_time_ms": round(elapsed_ms, 2),
        }

        return watermarked_rgb, stats

    def extract(self, image: np.ndarray, **kwargs) -> Tuple[Optional[bytes], Dict[str, Any]]:
        t_start = time.perf_counter()
        h, w = image.shape[:2]
        capacity = self.get_capacity_bits((h, w))

        # 1. Convert to YCrCb
        img_ycrcb = cv2.cvtColor(image, cv2.COLOR_RGB2YCrCb).astype(np.float64)
        y_channel = img_ycrcb[:, :, 0]

        # 2. 2D DWT Decomposition
        coeffs = pywt.dwt2(y_channel, self.wavelet)
        _, (lh, hl, _) = coeffs
        target_subband = lh if self.subband == "LH" else hl
        sub_flat = target_subband.flatten()

        # 3. Read differential bits from coefficient pairs
        raw_bits = []
        for i in range(capacity):
            c1 = sub_flat[2 * i]
            c2 = sub_flat[2 * i + 1]
            raw_bits.append(1 if c1 > c2 else 0)

        raw_bits_arr = np.array(raw_bits, dtype=np.uint8)
        raw_bytes = bits_to_bytes(raw_bits_arr)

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
                logger.debug(f"Direct DWT packet decode failed: {e}")

        # Fallback to majority voting across repetition factors
        if not crc_valid and capacity >= 100:
            for rep in [2, 3, 4, 5, 6, 8]:
                num_voted = capacity // rep
                if num_voted < 80:
                    continue
                truncated = raw_bits_arr[: num_voted * rep].reshape((num_voted, rep))
                voted_bits = (np.mean(truncated, axis=1) >= 0.5).astype(np.uint8)
                voted_bytes = bits_to_bytes(voted_bits)
                m_idx = voted_bytes.find(MAGIC_HEADER)
                if m_idx != -1:
                    try:
                        parsed_payload = AuthenticationPayload.from_binary(voted_bytes[m_idx:])
                        extracted_bytes = parsed_payload.to_binary()
                        crc_valid = True
                        break
                    except Exception:
                        continue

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
