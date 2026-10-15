"""
Unit and integration tests for the cryptographic authentication and watermarking subsystem.
"""
from pathlib import Path
import shutil
import tempfile
import unittest

import numpy as np
import torch

from src.security.crypto import CryptoSigner, KeyManager, compute_image_sha256
from src.security.payload import AuthenticationPayload
from src.security.pipeline import PipelineJointState, SelfAuthenticatingPipeline
from src.security.verifier import (
    CryptographicVerifier,
    IntegrityStatus,
    SignatureStatus,
    WatermarkStatus,
)
from src.security.watermark.dct import DCTWatermarker
from src.security.watermark.dwt import DWTWatermarker
from src.security.watermark.lsb import LSBWatermarker


class TestSecuritySubsystem(unittest.TestCase):
    """Rigorous forensic verification of payloads, crypto, watermarking, and pipeline integration."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.priv_key, self.pub_key = KeyManager.generate_keypair()
        # Use authentic sample image from dataset if available
        sample_path = Path("data/raw/synthetic_smoke/images/auth_001.png")
        if sample_path.exists():
            import cv2
            img = cv2.imread(str(sample_path))
            self.test_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        else:
            rng = np.random.default_rng(42)
            self.test_img = rng.integers(50, 200, (256, 256, 3), dtype=np.uint8)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_payload_canonicalization_and_serialization(self):
        """Verifies deterministic canonical JSON, binary packet framing, and CRC32 verification."""
        p1 = AuthenticationPayload(
            image_id="12345678-1234-5678-1234-567812345678",
            integrity_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            creator_id="Abhay Gupta",
            timestamp="2026-10-15T00:00:00Z",
        )
        p1 = CryptoSigner.sign_payload(p1, self.priv_key)

        binary_pkt = p1.to_binary()
        self.assertTrue(binary_pkt.startswith(b"SAIF"))

        # Reconstruct from binary
        p2 = AuthenticationPayload.from_binary(binary_pkt)
        self.assertEqual(p1.image_id, p2.image_id)
        self.assertEqual(p1.integrity_hash, p2.integrity_hash)
        self.assertEqual(p1.signature, p2.signature)
        self.assertEqual(p1.canonical_bytes(), p2.canonical_bytes())

    def test_payload_crc32_corruption_detection(self):
        """Corrupted packet bitstream is detected and rejected by CRC32 before parsing."""
        payload = AuthenticationPayload(
            image_id="corrupt-test",
            integrity_hash="0000111122223333444455556666777788889999aaaabbbbccccddddeeeeffff",
        )
        payload = CryptoSigner.sign_payload(payload, self.priv_key)
        pkt = bytearray(payload.to_binary())

        # Flip byte in body
        pkt[12] ^= 0xFF

        with self.assertRaises(ValueError) as ctx:
            AuthenticationPayload.from_binary(bytes(pkt))
        self.assertIn("CRC32", str(ctx.exception))

    def test_key_manager_generation_and_storage(self):
        """Tests keypair serialization to PEM and restoration."""
        priv_path = Path(self.temp_dir) / "test_priv.pem"
        pub_path = Path(self.temp_dir) / "test_pub.pem"

        KeyManager.save_private_key(self.priv_key, priv_path)
        KeyManager.save_public_key(self.pub_key, pub_path)

        loaded_priv = KeyManager.load_private_key(priv_path)
        loaded_pub = KeyManager.load_public_key(pub_path)

        fp1 = KeyManager.get_public_key_fingerprint(self.pub_key)
        fp2 = KeyManager.get_public_key_fingerprint(loaded_pub)
        self.assertEqual(fp1, fp2)

    def test_ed25519_sign_and_verify(self):
        """Verifies valid signature passes, and tampered payload is cryptographically rejected."""
        payload = AuthenticationPayload(
            image_id="crypto-sample",
            integrity_hash="abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789",
        )
        signed = CryptoSigner.sign_payload(payload, self.priv_key)
        self.assertTrue(CryptoSigner.verify_payload_signature(signed, self.pub_key))

        # Tamper with creator_id
        signed.creator_id = "malicious_actor"
        self.assertFalse(CryptoSigner.verify_payload_signature(signed, self.pub_key))

        # Test verification with wrong public key
        _, other_pub = KeyManager.generate_keypair()
        self.assertFalse(CryptoSigner.verify_payload_signature(signed, other_pub))

    def test_sha256_image_hashing_sensitivity(self):
        """Verifies 1-pixel alteration flips the entire SHA-256 hash."""
        h1 = compute_image_sha256(self.test_img)
        img_mod = self.test_img.copy()
        img_mod[0, 0, 0] = (int(img_mod[0, 0, 0]) + 1) % 256
        h2 = compute_image_sha256(img_mod)

        self.assertNotEqual(h1, h2)
        self.assertEqual(len(h1), 64)

    def test_dct_watermark_embed_and_extract(self):
        """Tests DCT differential modulation embedding, PSNR/SSIM quality, and bit extraction."""
        payload = AuthenticationPayload(
            image_id="12345678-1234-5678-1234-567812345678",
            integrity_hash=compute_image_sha256(self.test_img),
        )
        payload = CryptoSigner.sign_payload(payload, self.priv_key)

        wm = DCTWatermarker(delta=18.0)
        watermarked_img, stats = wm.embed(self.test_img, payload)

        self.assertGreater(stats["psnr_db"], 40.0)
        self.assertGreater(stats["ssim"], 0.94)

        extracted_bytes, ext_stats = wm.extract(watermarked_img)
        self.assertTrue(ext_stats["extraction_success"])
        self.assertTrue(ext_stats["crc_verified"])
        self.assertIsNotNone(extracted_bytes)

        rec_payload = AuthenticationPayload.from_binary(extracted_bytes)
        self.assertEqual(rec_payload.image_id, payload.image_id)
        self.assertEqual(rec_payload.signature, payload.signature)

    def test_dwt_watermark_embed_and_extract(self):
        """Tests DWT QIM embedding, imperceptibility, and bit extraction."""
        payload = AuthenticationPayload(
            image_id="12345678-1234-5678-1234-567812345678",
            integrity_hash=compute_image_sha256(self.test_img),
        )
        payload = CryptoSigner.sign_payload(payload, self.priv_key)

        wm = DWTWatermarker(delta=8.0)
        watermarked_img, stats = wm.embed(self.test_img, payload)

        self.assertGreater(stats["psnr_db"], 40.0)
        self.assertGreater(stats["ssim"], 0.94)

        extracted_bytes, ext_stats = wm.extract(watermarked_img)
        self.assertTrue(ext_stats["extraction_success"])
        self.assertIsNotNone(extracted_bytes)

    def test_lsb_watermark_embed_and_extract(self):
        """Tests spatial LSB embedding and extraction."""
        payload = AuthenticationPayload(
            image_id="12345678-1234-5678-1234-567812345678",
            integrity_hash=compute_image_sha256(self.test_img),
        )
        payload = CryptoSigner.sign_payload(payload, self.priv_key)

        wm = LSBWatermarker()
        watermarked_img, stats = wm.embed(self.test_img, payload)

        self.assertGreater(stats["psnr_db"], 50.0)

        extracted_bytes, ext_stats = wm.extract(watermarked_img)
        self.assertTrue(ext_stats["extraction_success"])

    def test_extraction_fails_gracefully_on_unwatermarked_image(self):
        """Extracting from a clean unwatermarked image returns None and extraction_success=False."""
        wm = DCTWatermarker()
        extracted, stats = wm.extract(self.test_img)
        self.assertIsNone(extracted)
        self.assertFalse(stats["extraction_success"])

    def test_cryptographic_verifier_workflow(self):
        """Tests CryptographicVerifier across authentic, corrupted, and mismatched scenarios."""
        # Authenticate image
        orig_hash = compute_image_sha256(self.test_img)
        payload = AuthenticationPayload(
            image_id="12345678-1234-5678-1234-567812345678",
            integrity_hash=orig_hash,
        )
        payload = CryptoSigner.sign_payload(payload, self.priv_key)

        wm = DCTWatermarker(delta=18.0)
        watermarked_img, _ = wm.embed(self.test_img, payload)

        verifier = CryptographicVerifier(watermarker=wm, public_key=self.pub_key)

        # 1. Authentic container verified against original reference hash
        res1 = verifier.verify(watermarked_img, reference_hash=orig_hash)
        self.assertEqual(res1.watermark_status, WatermarkStatus.FOUND_VALID)
        self.assertEqual(res1.signature_status, SignatureStatus.VALID)
        self.assertEqual(res1.integrity_status, IntegrityStatus.VERIFIED_MATCH)
        self.assertTrue(res1.is_fully_cryptographically_verified)

        # 2. Tampered content where watermark survives (hash mismatch)
        tampered_img = watermarked_img.copy()
        tampered_img[200:240, 200:240] = 0  # Black square in non-watermark area
        res2 = verifier.verify(tampered_img)
        self.assertEqual(res2.watermark_status, WatermarkStatus.FOUND_VALID)
        self.assertEqual(res2.signature_status, SignatureStatus.VALID)
        self.assertEqual(res2.integrity_status, IntegrityStatus.HASH_MISMATCH)
        self.assertFalse(res2.is_fully_cryptographically_verified)

        # 3. Severe destruction destroying watermark entirely
        severely_tampered = np.zeros_like(watermarked_img)
        res3 = verifier.verify(severely_tampered)
        self.assertFalse(res3.is_fully_cryptographically_verified)
        self.assertEqual(res3.integrity_status, IntegrityStatus.UNVERIFIED_NO_PAYLOAD)

    def test_pipeline_joint_states_and_guardrails(self):
        """Verifies end-to-end pipeline joint states and confirms AI never overrides cryptography."""
        pipeline = SelfAuthenticatingPipeline()

        # Case 1: Unwatermarked clean image
        res_clean = pipeline.inspect(self.test_img, public_key=self.pub_key)
        self.assertEqual(res_clean.joint_state, PipelineJointState.UNWATERMARKED_CLEAN)
        self.assertFalse(res_clean.crypto_result.is_fully_cryptographically_verified)

        # Case 2: Authenticated watermarked image
        watermarked, payload, _ = pipeline.sign_and_embed(self.test_img, self.priv_key)
        res_auth = pipeline.inspect(
            watermarked, public_key=self.pub_key, reference_hash=payload.integrity_hash
        )
        self.assertEqual(res_auth.joint_state, PipelineJointState.VERIFIED_AUTHENTIC)
        self.assertTrue(res_auth.crypto_result.is_fully_cryptographically_verified)

        # Case 3: Tampered image with spliced patch
        spliced = watermarked.copy()
        spliced[30:70, 30:70] = 255  # Distinct white patch
        res_tampered = pipeline.inspect(spliced, public_key=self.pub_key)
        # Content hash changed -> must NOT be verified authentic
        self.assertNotEqual(res_tampered.joint_state, PipelineJointState.VERIFIED_AUTHENTIC)
        self.assertFalse(res_tampered.crypto_result.is_fully_cryptographically_verified)


if __name__ == "__main__":
    unittest.main()
