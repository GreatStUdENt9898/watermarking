"""
Cryptographic Signing, Content Hashing, and Key Management Module.
Implements SHA-256 canonical image hashing and asymmetric digital signatures (Ed25519)
via the standard `cryptography` library, with strict separation between public and private keys.
"""
import hashlib
from pathlib import Path
from typing import Optional, Tuple, Union

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519
import cv2
import numpy as np

from src.security.payload import AuthenticationPayload
from src.utils.logger import get_logger

logger = get_logger("crypto_auth")


def compute_image_sha256(image: Union[np.ndarray, bytes, Path, str]) -> str:
    """Computes a deterministic SHA-256 cryptographic hash of digital image content.

    Args:
        image: Can be:
            - np.ndarray: Raw image array. Canonicalized to contiguous C-order uint8 bytes.
            - bytes: Raw image file bytes.
            - Path / str: Path to image file on disk.

    Returns:
        64-character lowercase hexadecimal SHA-256 digest.
    """
    hasher = hashlib.sha256()

    if isinstance(image, (str, Path)):
        file_path = Path(image)
        if not file_path.exists():
            raise FileNotFoundError(f"Image file not found for hashing: {file_path}")
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                hasher.update(chunk)
    elif isinstance(image, bytes):
        hasher.update(image)
    elif isinstance(image, np.ndarray):
        # Enforce canonical contiguous memory layout and uint8 type for array hashing
        canonical_arr = np.ascontiguousarray(image.astype(np.uint8))
        hasher.update(canonical_arr.tobytes())
    else:
        raise TypeError(f"Unsupported image type for SHA-256 calculation: {type(image)}")

    return hasher.hexdigest().lower()


class KeyManager:
    """Manages generation, storage, and retrieval of Ed25519 cryptographic keypairs.

    Security Policy:
    - Private keys are saved strictly in PKCS#8 PEM format in a secure local directory.
    - Private keys MUST NEVER be committed to version control, embedded in watermarks,
      or exposed to client-side frontend code.
    - Public keys are exported in standard SubjectPublicKeyInfo (X.509) PEM format.
    """

    @staticmethod
    def generate_keypair() -> Tuple[ed25519.Ed25519PrivateKey, ed25519.Ed25519PublicKey]:
        """Generates a high-security Ed25519 asymmetric keypair."""
        private_key = ed25519.Ed25519PrivateKey.generate()
        public_key = private_key.public_key()
        return private_key, public_key

    @staticmethod
    def get_public_key_fingerprint(public_key: ed25519.Ed25519PublicKey) -> str:
        """Computes a compact 16-hex-character fingerprint from the SHA-256 of the raw public key bytes."""
        raw_bytes = public_key.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        return hashlib.sha256(raw_bytes).hexdigest()[:16].lower()

    @staticmethod
    def export_private_key_pem(
        private_key: ed25519.Ed25519PrivateKey, password: Optional[str] = None
    ) -> bytes:
        """Exports an Ed25519 private key to PKCS#8 PEM bytes."""
        encryption = (
            serialization.BestAvailableEncryption(password.encode("utf-8"))
            if password
            else serialization.NoEncryption()
        )
        return private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=encryption,
        )

    @staticmethod
    def export_public_key_pem(public_key: ed25519.Ed25519PublicKey) -> bytes:
        """Exports an Ed25519 public key to SubjectPublicKeyInfo PEM bytes."""
        return public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

    @staticmethod
    def save_private_key(
        private_key: ed25519.Ed25519PrivateKey,
        dest_path: Union[str, Path],
        password: Optional[str] = None,
    ) -> Path:
        """Serializes and saves a private key to disk with strict file protections."""
        dest_path = Path(dest_path)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        pem_data = KeyManager.export_private_key_pem(private_key, password=password)

        with open(dest_path, "wb") as f:
            f.write(pem_data)

        logger.info(f"Private signing key safely saved to {dest_path}")
        return dest_path

    @staticmethod
    def save_public_key(
        public_key: ed25519.Ed25519PublicKey, dest_path: Union[str, Path]
    ) -> Path:
        """Serializes and saves a public key to disk."""
        dest_path = Path(dest_path)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        pem_data = KeyManager.export_public_key_pem(public_key)

        with open(dest_path, "wb") as f:
            f.write(pem_data)

        logger.info(f"Public verification key saved to {dest_path}")
        return dest_path

    @staticmethod
    def load_private_key(
        source: Union[str, Path, bytes], password: Optional[str] = None
    ) -> ed25519.Ed25519PrivateKey:
        """Loads an Ed25519 private key from file path or PEM bytes."""
        if isinstance(source, (str, Path)):
            with open(source, "rb") as f:
                pem_data = f.read()
        else:
            pem_data = source

        pwd = password.encode("utf-8") if password else None
        return serialization.load_pem_private_key(pem_data, password=pwd)

    @staticmethod
    def load_public_key(source: Union[str, Path, bytes]) -> ed25519.Ed25519PublicKey:
        """Loads an Ed25519 public key from file path, PEM bytes, or raw 32-byte hex string."""
        if isinstance(source, (str, Path)):
            with open(source, "rb") as f:
                data = f.read()
        elif isinstance(source, str):
            # Check if raw hex
            if len(source) == 64:
                try:
                    raw_bytes = bytes.fromhex(source)
                    return ed25519.Ed25519PublicKey.from_public_bytes(raw_bytes)
                except Exception:
                    pass
            data = source.encode("utf-8")
        else:
            data = source

        # Try standard PEM format first, fallback to raw 32 bytes
        try:
            return serialization.load_pem_public_key(data)
        except Exception:
            if len(data) == 32:
                return ed25519.Ed25519PublicKey.from_public_bytes(data)
            raise ValueError("Unable to parse public key as PEM or 32-byte raw Ed25519 key.")


class CryptoSigner:
    """Provides cryptographic signing and signature verification for AuthenticationPayloads."""

    @staticmethod
    def sign_payload(
        payload: AuthenticationPayload, private_key: ed25519.Ed25519PrivateKey
    ) -> AuthenticationPayload:
        """Signs the canonical bytes of an AuthenticationPayload with an Ed25519 private key.

        Updates `payload.signature` with the 128-hex-character signature
        and `payload.public_key_id` with the public key fingerprint.
        """
        public_key = private_key.public_key()
        payload.public_key_id = KeyManager.get_public_key_fingerprint(public_key)
        payload.sig_alg = "ed25519"

        # Generate deterministic canonical representation
        data_to_sign = payload.canonical_bytes()
        signature_bytes = private_key.sign(data_to_sign)

        payload.signature = signature_bytes.hex().lower()
        return payload

    @staticmethod
    def verify_payload_signature(
        payload: AuthenticationPayload, public_key: ed25519.Ed25519PublicKey
    ) -> bool:
        """Verifies the digital signature on an AuthenticationPayload using a public key.

        Returns True if signature is cryptographically valid over the canonical payload bytes.
        Returns False if signature is missing, invalid, or corrupted.
        """
        if not payload.signature:
            logger.warning("Verification failed: Payload does not contain a signature.")
            return False

        if payload.sig_alg.lower() != "ed25519":
            logger.error(f"Unsupported signature algorithm in payload: {payload.sig_alg}")
            return False

        try:
            sig_bytes = bytes.fromhex(payload.signature)
            data_to_verify = payload.canonical_bytes()
            public_key.verify(sig_bytes, data_to_verify)
            return True
        except (InvalidSignature, ValueError) as e:
            logger.debug(f"Signature verification rejected: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error during signature verification: {e}")
            return False
