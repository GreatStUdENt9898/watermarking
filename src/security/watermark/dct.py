"""
Discrete Cosine Transform (DCT) Block-Based Invisible Watermarking.
Embeds payload bits into mid-frequency AC coefficient pairs of 8x8 luminance (Y) blocks
using differential modulation across two mid-frequency diagonals with optional repetition coding.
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

logger = get_logger("dct_watermark")


class DCTWatermarker(BaseWatermarker):
    """Frequency-domain invisible watermarking via block 8x8 DCT differential modulation."""

    def __init__(
        self,
        delta: float = 16.0,
        block_size: int = 8,
    ):
        self.delta = float(delta)
        self.block_size = block_size
        # Two complementary mid-frequency pairs at diagonal 7
        self.pair1 = ((4, 3), (3, 4))
        self.pair2 = ((5, 2), (2, 5))

    @property
    def method_name(self) -> str:
        return f"DCT-Block8x8-DualPair (Delta={self.delta:.1f})"

    @property
    def domain(self) -> str:
        return "frequency_dct"

    def get_capacity_bits(self, image_shape: Tuple[int, int, ...]) -> int:
        h, w = image_shape[:2]
        num_blocks_y = h // self.block_size
        num_blocks_x = w // self.block_size
        # 2 bits per 8x8 block (one per pair)
        return num_blocks_y * num_blocks_x * 2

    def _prepare_payload_bytes(self, payload: Union[bytes, AuthenticationPayload], capacity: int) -> bytes:
        if isinstance(payload, AuthenticationPayload):
            # If capacity is constrained (< 1096 bits) and payload is MODE_COMPACT (137 bytes = 1096 bits),
            # adaptively switch to MODE_LOCATOR (64 bytes = 512 bits) so it fits into 128x128 images.
            if payload.version == 2 and capacity < 1096 and capacity >= 512:
                logger.info(
                    f"Image capacity ({capacity} bits) < MODE_COMPACT (1096 bits). "
                    f"Adapting payload to compact MODE_LOCATOR (512 bits) for container embedding."
                )
                payload.version = 3
            return payload.to_binary()
        return payload

    def embed(
        self, image: np.ndarray, payload: Union[bytes, AuthenticationPayload], **kwargs
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        t_start = time.perf_counter()
        h, w = image.shape[:2]
        capacity = self.get_capacity_bits((h, w))
        payload_bytes = self._prepare_payload_bytes(payload, capacity)
        payload_bits = bytes_to_bits(payload_bytes)
        num_bits = len(payload_bits)

        if num_bits > capacity:
            raise ValueError(
                f"Payload size ({num_bits} bits) exceeds image capacity ({capacity} bits) "
                f"for image dimensions {w}x{h}."
            )

        # Repetition factor across available capacity
        repetition = max(1, capacity // num_bits)
        effective_bits_len = num_bits * repetition

        bs = self.block_size
        ny = h // bs
        nx = w // bs

        # Closed-loop adaptive embedding with verification feedback
        current_delta = self.delta
        max_attempts = kwargs.get("max_attempts", 3)
        watermarked_rgb = None
        attempt_stats = {}

        for attempt in range(max_attempts):
            # 1. Convert to YCrCb
            img_ycrcb = cv2.cvtColor(image, cv2.COLOR_RGB2YCrCb).astype(np.float32)
            y_channel = img_ycrcb[:, :, 0]

            bit_idx = 0
            for by in range(ny):
                for bx in range(nx):
                    if bit_idx >= effective_bits_len:
                        break

                    y_block = y_channel[by * bs : (by + 1) * bs, bx * bs : (bx + 1) * bs]
                    dct_block = cv2.dct(y_block)

                    # Embed Bit 1 in Pair 1
                    if bit_idx < effective_bits_len:
                        b1 = payload_bits[bit_idx % num_bits]
                        u1, v1 = self.pair1[0]
                        u2, v2 = self.pair1[1]
                        c1 = dct_block[u1, v1]
                        c2 = dct_block[u2, v2]

                        if b1 == 1:
                            if (c1 - c2) < current_delta:
                                diff = current_delta - (c1 - c2)
                                c1 += diff / 2.0
                                c2 -= diff / 2.0
                        else:
                            if (c2 - c1) < current_delta:
                                diff = current_delta - (c2 - c1)
                                c2 += diff / 2.0
                                c1 -= diff / 2.0

                        dct_block[u1, v1] = c1
                        dct_block[u2, v2] = c2
                        bit_idx += 1

                    # Embed Bit 2 in Pair 2
                    if bit_idx < effective_bits_len:
                        b2 = payload_bits[bit_idx % num_bits]
                        u3, v3 = self.pair2[0]
                        u4, v4 = self.pair2[1]
                        c3 = dct_block[u3, v3]
                        c4 = dct_block[u4, v4]

                        if b2 == 1:
                            if (c3 - c4) < current_delta:
                                diff = current_delta - (c3 - c4)
                                c3 += diff / 2.0
                                c4 -= diff / 2.0
                        else:
                            if (c4 - c3) < current_delta:
                                diff = current_delta - (c4 - c3)
                                c4 += diff / 2.0
                                c3 -= diff / 2.0

                        dct_block[u3, v3] = c3
                        dct_block[u4, v4] = c4
                        bit_idx += 1

                    y_channel[by * bs : (by + 1) * bs, bx * bs : (bx + 1) * bs] = cv2.idct(dct_block)

                if bit_idx >= effective_bits_len:
                    break

            y_channel = np.clip(y_channel, 0, 255)
            img_ycrcb[:, :, 0] = y_channel
            candidate_rgb = cv2.cvtColor(img_ycrcb.astype(np.uint8), cv2.COLOR_YCrCb2RGB)

            # Verification feedback check
            _, verify_stats = self.extract(candidate_rgb)
            if verify_stats.get("extraction_success", False):
                watermarked_rgb = candidate_rgb
                attempt_stats = {
                    "verified_closed_loop": True,
                    "attempts": attempt + 1,
                    "final_delta": current_delta,
                }
                break
            else:
                current_delta += 4.0  # Adaptively increase delta for next attempt

        if watermarked_rgb is None:
            watermarked_rgb = candidate_rgb
            attempt_stats = {
                "verified_closed_loop": False,
                "attempts": max_attempts,
                "final_delta": current_delta,
            }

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
            **attempt_stats,
        }

        return watermarked_rgb, stats

    def extract(self, image: np.ndarray, **kwargs) -> Tuple[Optional[bytes], Dict[str, Any]]:
        t_start = time.perf_counter()
        h, w = image.shape[:2]
        bs = self.block_size
        ny = h // bs
        nx = w // bs
        capacity = self.get_capacity_bits((h, w))

        # 1. Convert to YCrCb
        img_ycrcb = cv2.cvtColor(image, cv2.COLOR_RGB2YCrCb).astype(np.float32)
        y_channel = img_ycrcb[:, :, 0]

        # 2. Extract bits from Pair 1 and Pair 2
        raw_bits = []
        for by in range(ny):
            for bx in range(nx):
                y_block = y_channel[by * bs : (by + 1) * bs, bx * bs : (bx + 1) * bs]
                dct_block = cv2.dct(y_block)

                # Pair 1
                c1 = dct_block[self.pair1[0][0], self.pair1[0][1]]
                c2 = dct_block[self.pair1[1][0], self.pair1[1][1]]
                raw_bits.append(1 if c1 > c2 else 0)

                # Pair 2
                c3 = dct_block[self.pair2[0][0], self.pair2[0][1]]
                c4 = dct_block[self.pair2[1][0], self.pair2[1][1]]
                raw_bits.append(1 if c3 > c4 else 0)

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
                logger.debug(f"Direct DCT packet decode failed: {e}")

        # Majority voting across repetition cycles
        # In embed(), payload bits of length L are repeated cyclically: payload_bits[bit_idx % L]
        # Therefore, bit j is located at positions j, j + L, j + 2L, ...
        # Correct majority voting requires reshaping to (rep, L) and taking np.mean(axis=0)
        if not crc_valid:
            for cycle_len in [1096, 512]:
                if capacity >= cycle_len * 2:
                    rep = capacity // cycle_len
                    truncated = raw_bits_arr[: rep * cycle_len].reshape((rep, cycle_len))
                    voted_bits = (np.mean(truncated, axis=0) >= 0.5).astype(np.uint8)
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
            "raw_bits": raw_bits_arr,
            "extraction_time_ms": round(elapsed_ms, 2),
        }

        return extracted_bytes, stats
