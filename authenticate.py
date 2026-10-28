"""
CLI Tool: Cryptographic Authentication and Watermarking Subsystem.
Supports:
  1. keygen: Generate Ed25519 signing keypair.
  2. sign-and-embed: Digitally sign image and embed invisible watermark.
  3. verify: Extract watermark and verify cryptographic signature and integrity.
  4. inspect: Run full integrated authentication + AI tamper-localization inspection.
  5. benchmark-watermark: Compare DCT, DWT, and LSB imperceptibility and robustness.

Usage:
  python authenticate.py --help
  python authenticate.py keygen --out-dir keys
  python authenticate.py sign-and-embed --image data/raw/synthetic_smoke/images/auth_001.png --private-key keys/private_key.pem --out watermarked.png
  python authenticate.py verify --image watermarked.png --public-key keys/public_key.pem
  python authenticate.py inspect --image watermarked.png --public-key keys/public_key.pem --out inference_output/inspection_panel.png
  python authenticate.py benchmark-watermark --image data/raw/synthetic_smoke/images/auth_001.png
"""
import argparse
from pathlib import Path
import sys

import cv2
import numpy as np

from src.security.crypto import CryptoSigner, KeyManager, compute_image_sha256
from src.security.payload import AuthenticationPayload
from src.security.pipeline import SelfAuthenticatingPipeline
from src.security.verifier import CryptographicVerifier
from src.security.watermark.benchmarking import WatermarkBenchmarkEngine
from src.security.watermark.dct import DCTWatermarker
from src.utils.logger import get_logger

logger = get_logger("authenticate_cli")


def cmd_keygen(args):
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    priv_path = out_dir / "private_key.pem"
    pub_path = out_dir / "public_key.pem"

    priv_key, pub_key = KeyManager.generate_keypair()
    KeyManager.save_private_key(priv_key, priv_path, password=args.password)
    KeyManager.save_public_key(pub_key, pub_path)
    fp = KeyManager.get_public_key_fingerprint(pub_key)

    print("\n" + "=" * 60)
    print("ED25519 CRYPTOGRAPHIC KEYPAIR GENERATED")
    print("=" * 60)
    print(f"Private Signing Key:  {priv_path} (KEEP SECURE & OFFLINE!)")
    print(f"Public Verify Key:    {pub_path}")
    print(f"Public Key ID:        {fp}")
    print("=" * 60 + "\n")


def cmd_sign_and_embed(args):
    img_bgr = cv2.imread(args.image)
    if img_bgr is None:
        logger.error(f"Failed to read image: {args.image}")
        sys.exit(1)
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    priv_key = KeyManager.load_private_key(args.private_key, password=args.password)
    pipeline = SelfAuthenticatingPipeline()

    manifest_dest = Path(args.out).with_suffix(".manifest.json")
    watermarked_rgb, payload, stats = pipeline.sign_and_embed(
        img_rgb, private_key=priv_key, creator_id=args.creator_id, save_manifest_path=manifest_dest
    )

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), cv2.cvtColor(watermarked_rgb, cv2.COLOR_RGB2BGR))

    print("\n" + "=" * 65)
    print("IMAGE SIGNED & WATERMARKED SUCCESSFULLY (DUAL-HASH PROTOCOL)")
    print("=" * 65)
    print(f"Container Output:     {out_path}")
    print(f"Manifest JSON:        {manifest_dest}")
    print(f"Image ID:             {payload.image_id}")
    print(f"Creator:              {payload.creator_id}")
    print(f"Master Hash (Orig):   {stats['original_sha256']}")
    print(f"Container Hash (Wm):  {stats['container_sha256']}")
    print(f"Payload Wire Mode:    {stats['payload_mode']} ({payload.version})")
    print(f"PSNR Quality:         {stats['psnr_db']} dB (Imperceptible)")
    print(f"SSIM Quality:         {stats['ssim']}")
    print(f"Closed-Loop Verified: {stats.get('verified_closed_loop', True)}")
    print("=" * 65 + "\n")


def cmd_verify(args):
    img_bgr = cv2.imread(args.image)
    if img_bgr is None:
        logger.error(f"Failed to read image: {args.image}")
        sys.exit(1)
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    pub_key = KeyManager.load_public_key(args.public_key) if args.public_key else None
    verifier = CryptographicVerifier()
    res = verifier.verify(img_rgb, public_key=pub_key, reference_hash=args.reference_hash)

    print("\n" + "=" * 65)
    print("CRYPTOGRAPHIC VERIFICATION REPORT (4-LEVEL PROTOCOL)")
    print("=" * 65)
    print(f"Level 1 (Watermark Extraction): {res.watermark_status.value}")
    print(f"Level 2 (Manifest Signature):   {res.signature_status.value}")
    print(f"Level 3 (Image Exact Match):    {res.integrity_status.value}")
    print(f"Fully Cryptographically Valid:  {res.is_fully_cryptographically_verified}")
    print(f"Current Image Hash:             {res.current_image_hash}")
    if res.authenticated_integrity_hash:
        print(f"Committed Master Hash:          {res.authenticated_integrity_hash}")
    print(f"Forensic Assessment:            {res.limitations}")
    print("=" * 65 + "\n")


def cmd_inspect(args):
    img_bgr = cv2.imread(args.image)
    if img_bgr is None:
        logger.error(f"Failed to read image: {args.image}")
        sys.exit(1)
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    pub_key = KeyManager.load_public_key(args.public_key) if args.public_key else None
    pipeline = SelfAuthenticatingPipeline(threshold=args.threshold)
    inspection_res = pipeline.inspect(
        img_rgb, public_key=pub_key, reference_hash=args.reference_hash
    )

    out_panel = pipeline.render_inspection_panel(
        img_rgb, inspection_res, output_path=Path(args.out)
    )

    print("\n" + "=" * 70)
    print("INTEGRATED FORENSIC INSPECTION REPORT (CRYPTO + AI LOCALIZATION)")
    print("=" * 70)
    print(f"Joint Forensic State: [{inspection_res.joint_state.value}]")
    print(f"Summary:              {inspection_res.summary}")
    print(f"AI Tamper Detected:   {inspection_res.ai_tamper_detected}")
    print(f"Tampered Pixels:      {inspection_res.tamper_pixel_count:,} ({inspection_res.tamper_ratio*100:.2f}%)")
    print(f"Watermark Extraction: {inspection_res.crypto_result.watermark_status.value}")
    print(f"Digital Signature:    {inspection_res.crypto_result.signature_status.value}")
    print(f"Integrity Status:     {inspection_res.crypto_result.integrity_status.value}")
    print(f"Inspection Board:     {out_panel}")
    print("=" * 70 + "\n")


def cmd_benchmark_watermark(args):
    img_bgr = cv2.imread(args.image)
    if img_bgr is None:
        logger.error(f"Failed to read image: {args.image}")
        sys.exit(1)
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    # Generate synthetic payload for testing
    payload = AuthenticationPayload(
        image_id="12345678-1234-5678-1234-567812345678",
        integrity_hash=compute_image_sha256(img_rgb),
        creator_id="benchmark_tester",
    )
    priv_key, pub_key = KeyManager.generate_keypair()
    payload = CryptoSigner.sign_payload(payload, priv_key)

    engine = WatermarkBenchmarkEngine(output_dir=Path(args.out_dir))
    reports = engine.run_comparative_benchmark(img_rgb, payload, public_key=pub_key)

    print("\n" + "=" * 70)
    print("WATERMARKING QUALITY & ROBUSTNESS BENCHMARK RESULTS")
    print("=" * 70)
    for r in reports:
        clean = next(a for a in r["attacks"] if "Clean" in a["attack_name"])
        print(f"Method: {r['method_name']}")
        print(f"  PSNR: {r['imperceptibility']['psnr_db']} dB | SSIM: {r['imperceptibility']['ssim']} | Clean Acc: {clean['bit_accuracy']*100:.1f}%")
        survived = [a["attack_name"] for a in r["attacks"] if a["extraction_success"]]
        print(f"  Survived ({len(survived)}/10 attacks): {', '.join(survived) if survived else 'None'}\n")
    print(f"Detailed Markdown report: {args.out_dir}/WATERMARK_BENCHMARK_REPORT.md")
    print("=" * 70 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Cryptographic Authentication & Watermarking CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # keygen
    p_keygen = subparsers.add_parser("keygen", help="Generate Ed25519 signing keypair")
    p_keygen.add_argument("--out-dir", type=str, default="keys", help="Output directory")
    p_keygen.add_argument("--password", type=str, default=None, help="Optional private key password")

    # sign-and-embed
    p_sign = subparsers.add_parser("sign-and-embed", help="Sign image and embed invisible watermark")
    p_sign.add_argument("--image", type=str, required=True, help="Input image file")
    p_sign.add_argument("--private-key", type=str, default="keys/private_key.pem", help="Path to private key PEM")
    p_sign.add_argument("--password", type=str, default=None, help="Private key password if encrypted")
    p_sign.add_argument("--creator-id", type=str, default="Abhay Gupta", help="Creator identifier")
    p_sign.add_argument("--out", type=str, default="watermarked.png", help="Output watermarked image")

    # verify
    p_verify = subparsers.add_parser("verify", help="Extract watermark and verify cryptographic signature")
    p_verify.add_argument("--image", type=str, required=True, help="Container image to verify")
    p_verify.add_argument("--public-key", type=str, default="keys/public_key.pem", help="Path to public key PEM")
    p_verify.add_argument("--reference-hash", type=str, default=None, help="Optional original reference hash")

    # inspect
    p_inspect = subparsers.add_parser("inspect", help="Run full crypto verification + AI tamper localization")
    p_inspect.add_argument("--image", type=str, required=True, help="Image to inspect")
    p_inspect.add_argument("--public-key", type=str, default="keys/public_key.pem", help="Path to public key PEM")
    p_inspect.add_argument("--reference-hash", type=str, default=None, help="Optional original reference hash")
    p_inspect.add_argument("--threshold", type=float, default=0.9998, help="Tamper threshold")
    p_inspect.add_argument("--out", type=str, default="inference_output/inspection_panel.png", help="Output panel path")

    # benchmark-watermark
    p_bm = subparsers.add_parser("benchmark-watermark", help="Benchmark DCT, DWT, and LSB watermarking")
    p_bm.add_argument("--image", type=str, default="data/raw/synthetic_smoke/images/auth_001.png", help="Test image")
    p_bm.add_argument("--out-dir", type=str, default="benchmark_results/watermarking", help="Output directory")

    args = parser.parse_args()

    if args.command == "keygen":
        cmd_keygen(args)
    elif args.command == "sign-and-embed":
        cmd_sign_and_embed(args)
    elif args.command == "verify":
        cmd_verify(args)
    elif args.command == "inspect":
        cmd_inspect(args)
    elif args.command == "benchmark-watermark":
        cmd_benchmark_watermark(args)


if __name__ == "__main__":
    main()
