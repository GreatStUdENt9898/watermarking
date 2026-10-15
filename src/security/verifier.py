"""
Forensic Cryptographic Integrity Verification Engine.
Orchestrates watermark extraction, signature validation, and content hash comparison
following strict digital forensics protocols.
"""
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional, Union

from cryptography.hazmat.primitives.asymmetric import ed25519
import numpy as np

from src.security.crypto import compute_image_sha256, CryptoSigner
from src.security.payload import AuthenticationPayload
from src.security.watermark.base import BaseWatermarker
from src.security.watermark.dct import DCTWatermarker
from src.utils.logger import get_logger

logger = get_logger("integrity_verifier")


class WatermarkStatus(str, Enum):
    FOUND_VALID = "FOUND_VALID"
    FOUND_CORRUPTED = "FOUND_CORRUPTED"
    NOT_FOUND = "NOT_FOUND"


class SignatureStatus(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    MISSING = "MISSING"
    UNTRUSTED_KEY = "UNTRUSTED_KEY"
    UNSUPPORTED_ALGORITHM = "UNSUPPORTED_ALGORITHM"


class IntegrityStatus(str, Enum):
    VERIFIED_MATCH = "VERIFIED_MATCH"
    HASH_MISMATCH = "HASH_MISMATCH"
    UNVERIFIED_NO_PAYLOAD = "UNVERIFIED_NO_PAYLOAD"


@dataclass
class CryptographicVerificationResult:
    """Individual status reports for watermark, signature, and cryptographic integrity."""

    watermark_status: WatermarkStatus
    signature_status: SignatureStatus
    integrity_status: IntegrityStatus
    current_image_hash: str
    authenticated_integrity_hash: Optional[str] = None
    payload: Optional[AuthenticationPayload] = None
    is_fully_cryptographically_verified: bool = False
    diagnostics: Dict[str, Any] = field(default_factory=dict)
    limitations: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "watermark_status": self.watermark_status.value,
            "signature_status": self.signature_status.value,
            "integrity_status": self.integrity_status.value,
            "current_image_hash": self.current_image_hash,
            "authenticated_integrity_hash": self.authenticated_integrity_hash,
            "is_fully_cryptographically_verified": self.is_fully_cryptographically_verified,
            "payload": self.payload.to_dict() if self.payload else None,
            "diagnostics": self.diagnostics,
            "limitations": self.limitations,
        }


class CryptographicVerifier:
    """Performs the full cryptographic integrity verification sequence."""

    def __init__(
        self,
        watermarker: Optional[BaseWatermarker] = None,
        public_key: Optional[ed25519.Ed25519PublicKey] = None,
    ):
        self.watermarker = watermarker or DCTWatermarker()
        self.public_key = public_key

    def verify(
        self,
        image: np.ndarray,
        public_key: Optional[ed25519.Ed25519PublicKey] = None,
        reference_hash: Optional[str] = None,
    ) -> CryptographicVerificationResult:
        """Executes the full forensic verification sequence on an input image.

        Workflow:
        1. Extract the embedded authentication payload via watermarking engine.
        2. Verify payload cryptographic digital signature using public key.
        3. Compare current image hash against the authenticated integrity hash commitment.
        4. Report results and explicit limitations.
        """
        current_hash = compute_image_sha256(image)
        pub_key = public_key or self.public_key

        # Step 1: Watermark Extraction
        extracted_bytes, wm_stats = self.watermarker.extract(image)
        payload: Optional[AuthenticationPayload] = None

        if extracted_bytes is not None and wm_stats.get("crc_verified", False):
            wm_status = WatermarkStatus.FOUND_VALID
            try:
                payload = AuthenticationPayload.from_binary(extracted_bytes)
            except Exception as e:
                logger.warning(f"Payload parsing failed after extraction: {e}")
                wm_status = WatermarkStatus.FOUND_CORRUPTED
        elif wm_stats.get("magic_found", False):
            wm_status = WatermarkStatus.FOUND_CORRUPTED
        else:
            wm_status = WatermarkStatus.NOT_FOUND

        # Step 2: Digital Signature Verification
        if payload is None:
            sig_status = SignatureStatus.MISSING
            integ_status = IntegrityStatus.UNVERIFIED_NO_PAYLOAD
            commit_hash = None
            is_verified = False
            limitations = (
                "Watermark missing or unreadable. Image authenticity cannot be established "
                "via cryptographic provenance."
            )
        else:
            commit_hash = payload.integrity_hash
            if pub_key is None:
                sig_status = SignatureStatus.UNTRUSTED_KEY
                integ_status = IntegrityStatus.UNVERIFIED_NO_PAYLOAD
                is_verified = False
                limitations = (
                    "No trusted public key was provided to verify the payload signature. "
                    "Cannot validate author provenance."
                )
            else:
                is_sig_valid = CryptoSigner.verify_payload_signature(payload, pub_key)
                if is_sig_valid:
                    sig_status = SignatureStatus.VALID
                else:
                    sig_status = SignatureStatus.INVALID

                # Step 3: Cryptographic Integrity Validation
                # Target hash to match: if reference_hash given, compare; otherwise compare current_hash
                target_hash = reference_hash.lower() if reference_hash else current_hash.lower()
                if commit_hash.lower() == target_hash:
                    integ_status = IntegrityStatus.VERIFIED_MATCH
                else:
                    integ_status = IntegrityStatus.HASH_MISMATCH

                is_verified = (sig_status == SignatureStatus.VALID) and (
                    integ_status == IntegrityStatus.VERIFIED_MATCH
                )

                if is_verified:
                    limitations = (
                        "Image is cryptographically authentic: signature matches authorized creator "
                        "and content hash matches committed reference."
                    )
                elif sig_status == SignatureStatus.VALID and integ_status == IntegrityStatus.HASH_MISMATCH:
                    limitations = (
                        "Digital signature is authentic, but content hash differs from committed original. "
                        "The image container was modified after initial authentication."
                    )
                else:
                    limitations = (
                        "Cryptographic verification rejected: digital signature is invalid or payload "
                        "has been altered."
                    )

        return CryptographicVerificationResult(
            watermark_status=wm_status,
            signature_status=sig_status,
            integrity_status=integ_status,
            current_image_hash=current_hash,
            authenticated_integrity_hash=commit_hash,
            payload=payload,
            is_fully_cryptographically_verified=is_verified,
            diagnostics={
                "watermarker_method": self.watermarker.method_name,
                "extraction_stats": wm_stats,
            },
            limitations=limitations,
        )
