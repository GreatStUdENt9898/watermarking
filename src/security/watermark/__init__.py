"""
Invisible watermarking package supporting DCT, DWT, and LSB embedding schemes.
"""
from src.security.watermark.base import (
    BaseWatermarker,
    bits_to_bytes,
    bytes_to_bits,
    compute_psnr,
    compute_ssim,
)
from src.security.watermark.benchmarking import WatermarkBenchmarkEngine
from src.security.watermark.dct import DCTWatermarker
from src.security.watermark.dwt import DWTWatermarker
from src.security.watermark.lsb import LSBWatermarker

__all__ = [
    "BaseWatermarker",
    "DCTWatermarker",
    "DWTWatermarker",
    "LSBWatermarker",
    "WatermarkBenchmarkEngine",
    "compute_psnr",
    "compute_ssim",
    "bytes_to_bits",
    "bits_to_bytes",
]
