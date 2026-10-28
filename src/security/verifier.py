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
        manifest: Optional[Union[Dict[str, Any], Path, str]] = None,
    ) -> CryptographicVerificationResult:
        """Executes the full forensic verification sequence on an input image following strict forensic protocols.

        Workflow:
        1. Extract the embedded authentication payload via watermarking engine (Level 1: Robust Channel).
        2. Verify payload cryptographic digital signature using public key (Level 2: Provenance Manifest).
        3. Compare current image hash against the authenticated integrity hash commitment (Level 3: Exact Integrity).
        4. Report results, 4-level diagnostics, and explicit forensic limitations.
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

        # If external manifest is provided and payload is MODE_LOCATOR, link manifest data
        if payload is not None and payload.version == 3 and manifest is not None:
            try:
                if isinstance(manifest, (str, Path)):
                    manifest_payload = AuthenticationPayload.load_manifest(manifest)
                elif isinstance(manifest, dict):
                    manifest_payload = AuthenticationPayload.from_dict(manifest)
                else:
                    manifest_payload = None

                if manifest_payload:
                    payload.signature = manifest_payload.signature
                    payload.container_hash = manifest_payload.container_hash
                    payload.creator_id = manifest_payload.creator_id
                    payload.public_key_id = manifest_payload.public_key_id
            except Exception as e:
                logger.warning(f"Failed to link external manifest: {e}")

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
                is_sig_valid = False
                if payload.signature:
                    is_sig_valid = CryptoSigner.verify_payload_signature(payload, pub_key)
                elif payload.version == 3:
                    # In locator mode without external manifest, signature is deferred to manifest
                    sig_status = SignatureStatus.MISSING
                    limitations = "Authenticated locator found; external signed manifest required to verify Ed25519 signature."

                if payload.signature:
                    sig_status = SignatureStatus.VALID if is_sig_valid else SignatureStatus.INVALID

                # Step 3: Cryptographic Integrity Validation
                # If reference_hash is given, verify that committed payload integrity hash matches reference,
                # or that current image pixels match reference hash (e.g. verifying against container reference).
                if reference_hash:
                    is_match = bool(
                        (commit_hash and commit_hash.lower() == reference_hash.lower())
                        or (current_hash.lower() == reference_hash.lower())
                    )
                elif payload.container_hash and current_hash.lower() == payload.container_hash.lower():
                    is_match = True
                else:
                    is_match = bool(commit_hash and current_hash.lower() == commit_hash.lower())

                if is_match:
                    integ_status = IntegrityStatus.VERIFIED_MATCH
                else:
                    integ_status = IntegrityStatus.HASH_MISMATCH

                is_verified = (sig_status == SignatureStatus.VALID) and (
                    integ_status == IntegrityStatus.VERIFIED_MATCH
                )

                if is_verified:
                    limitations = (
                        "Image is cryptographically authentic: signature matches authorized creator "
                        "and pixel content hash matches committed reference."
                    )
                elif sig_status == SignatureStatus.VALID and integ_status == IntegrityStatus.HASH_MISMATCH:
                    limitations = (
                        "Creator provenance cryptographically authenticated. Pixel content differs from original "
                        "committed master hash (consistent with watermarked container distribution, compression, or local modification). "
                        "AI localization recommended."
                    )
                else:
                    limitations = (
                        "Cryptographic verification rejected: digital signature is invalid or payload "
                        "has been altered."
                    )

        diagnostics = {
            "watermarker_method": self.watermarker.method_name,
            "extraction_stats": wm_stats,
            "level_1_watermark_extracted": (wm_status == WatermarkStatus.FOUND_VALID),
            "level_2_manifest_signature_valid": (sig_status == SignatureStatus.VALID),
            "level_3_exact_integrity_match": (integ_status == IntegrityStatus.VERIFIED_MATCH),
            "is_master_hash_match": (current_hash.lower() == commit_hash.lower()) if commit_hash else False,
            "is_container_hash_match": bool(payload and payload.container_hash and current_hash.lower() == payload.container_hash.lower()),
            "payload_mode": "MODE_LOCATOR" if (payload and payload.version == 3) else ("MODE_COMPACT" if (payload and payload.version == 2) else "UNKNOWN"),
        }

        return CryptographicVerificationResult(
            watermark_status=wm_status,
            signature_status=sig_status,
            integrity_status=integ_status,
            current_image_hash=current_hash,
            authenticated_integrity_hash=commit_hash,
            payload=payload,
            is_fully_cryptographically_verified=is_verified,
            diagnostics=diagnostics,
            limitations=limitations,
        )
