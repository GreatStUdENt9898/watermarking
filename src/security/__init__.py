"""
Security, invisible watermarking, and cryptographic authentication subsystem.
"""
from src.security.crypto import CryptoSigner, KeyManager, compute_image_sha256
from src.security.payload import AuthenticationPayload
try:
    from src.security.pipeline import ForensicInspectionResult, PipelineJointState, SelfAuthenticatingPipeline
except ImportError:
    ForensicInspectionResult = None
    PipelineJointState = None
    SelfAuthenticatingPipeline = None

from src.security.verifier import (
    CryptographicVerificationResult,
    CryptographicVerifier,
    IntegrityStatus,
    SignatureStatus,
    WatermarkStatus,
)
from src.security.watermark.dct import DCTWatermarker
from src.security.watermark.dwt import DWTWatermarker
from src.security.watermark.lsb import LSBWatermarker

__all__ = [
    "AuthenticationPayload",
    "compute_image_sha256",
    "KeyManager",
    "CryptoSigner",
    "DCTWatermarker",
    "DWTWatermarker",
    "LSBWatermarker",
    "CryptographicVerifier",
    "CryptographicVerificationResult",
    "WatermarkStatus",
    "SignatureStatus",
    "IntegrityStatus",
    "SelfAuthenticatingPipeline",
    "ForensicInspectionResult",
    "PipelineJointState",
]

