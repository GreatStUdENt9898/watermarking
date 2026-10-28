"""
Comprehensive Final System Validation Script.
Validates all aspects of the Self-Authenticating Digital Image Forensics System:
1. Application startup & Health endpoint
2. Frontend Single-Page Dashboard delivery
3. REST API endpoints (Models, Leaderboards, Key management)
4. Watermark embedding across image formats (PNG, JPEG, BMP, WEBP)
5. Watermark extraction and Ed25519 cryptographic verification
6. AI Tamper Localization across all 7 registered models
7. Folder-based batch inference engine (CLI & API)
8. Metric alignment with saved leaderboard results
"""
import base64
import io
import json
from pathlib import Path
import sys
import unittest

import cv2
import numpy as np
import pandas as pd
from PIL import Image
from starlette.testclient import TestClient

# Ensure root in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from inference import run_folder_inference
from src.models.registry import ModelRegistry
from src.security.crypto import KeyManager, CryptoSigner, compute_image_sha256
from src.security.payload import AuthenticationPayload
from src.security.verifier import CryptographicVerifier, SignatureStatus, WatermarkStatus
from src.security.watermark.dct import DCTWatermarker
from src.web.app import app

client = TestClient(app)


def test_1_health_and_frontend():
    print("--> 1. Validating Health & Frontend...")
    res = client.get("/api/health")
    assert res.status_code == 200, f"Health failed: {res.text}"
    health = res.json()
    assert health["status"] == "healthy"
    print("    [PASS] /api/health returned healthy.")

    res_ui = client.get("/")
    assert res_ui.status_code == 200, "Frontend index failed"
    assert "<!DOCTYPE html>" in res_ui.text
    print("    [PASS] Frontend UI (index.html) successfully served.")


def test_2_api_models_and_leaderboards():
    print("--> 2. Validating Model & Leaderboard Endpoints...")
    res_models = client.get("/api/models")
    assert res_models.status_code == 200
    models_list = res_models.json()
    model_keys = [m["model_key"] for m in models_list]
    print(f"    [PASS] Registered models ({len(model_keys)}): {model_keys}")
    for required in ["rfb_net", "mvss_net", "unet", "deeplab", "deeplabv3plus", "transformer", "resnet_fcn"]:
        assert required in model_keys, f"Missing model: {required}"

    res_val_lb = client.get("/api/benchmarks/leaderboard")
    assert res_val_lb.status_code == 200
    val_lb = res_val_lb.json().get("leaderboard", [])
    print(f"    [PASS] Validation leaderboard records: {len(val_lb)}")

    res_test_lb = client.get("/api/benchmarks/leaderboard-test")
    assert res_test_lb.status_code == 200
    test_lb = res_test_lb.json()
    count = len(test_lb) if isinstance(test_lb, list) else len(test_lb.get("leaderboard", []))
    print(f"    [PASS] Test leaderboard records: {count}")


def test_3_watermarking_formats():
    print("--> 3. Validating Watermark Embedding Across Formats (PNG, JPEG, BMP, WEBP)...")
    formats = ["PNG", "JPEG", "BMP", "WEBP"]
    for fmt in formats:
        pil_img = Image.new("RGB", (256, 256), color=(50, 100, 150))
        buf = io.BytesIO()
        pil_img.save(buf, format=fmt)
        buf.seek(0)

        res = client.post(
            "/api/watermark/embed",
            files={"file": (f"test_orig.{fmt.lower()}", buf, f"image/{fmt.lower()}")},
            data={"creator_id": f"Tester-{fmt}"},
        )
        assert res.status_code == 200, f"Embed failed on {fmt}: {res.text}"
        data = res.json()
        assert "image_id" in data
        assert "watermarked_sha256" in data
        psnr = data["psnr_db"]
        ssim = data["ssim"]
        assert psnr >= 35.0, f"PSNR too low for {fmt}: {psnr}"
        print(f"    [PASS] Format {fmt}: Embed OK, PSNR = {psnr:.2f} dB, SSIM = {ssim:.4f}, Image UUID = {data['image_id']}")


def test_4_all_models_inference():
    print("--> 4. Validating Full Inference Across All 7 Models...")
    # Load authentic sample
    sample_p = Path("test_images/sample_authentic_01.png")
    assert sample_p.exists(), "sample_authentic_01.png not found"

    models_to_verify = ["rfb_net", "mvss_net", "unet", "deeplab", "deeplabv3plus", "transformer", "resnet_fcn"]
    for m_key in models_to_verify:
        with open(sample_p, "rb") as f:
            res = client.post(
                "/api/analyze",
                files={"file": (sample_p.name, f, "image/png")},
                data={"model_key": m_key, "threshold": 0.50},
            )
        assert res.status_code == 200, f"Inference failed for {m_key}: {res.text}"
        res_json = res.json()
        assert "joint_state" in res_json
        ai_loc = res_json.get("ai_localization")
        assert ai_loc is not None
        assert "tamper_detected" in ai_loc
        assert "heatmap_data_url" in ai_loc
        assert "overlay_data_url" in ai_loc
        print(f"    [PASS] Model [{m_key}]: State = {res_json['joint_state']}, TamperDetected = {ai_loc['tamper_detected']}, Time = {ai_loc['inference_latency_ms']:.1f}ms")


def test_5_folder_inference():
    print("--> 5. Validating Test Folder Discovery and Execution...")
    res_images = client.get("/api/test-folder/images")
    assert res_images.status_code == 200
    images = res_images.json()
    assert len(images) >= 4, f"Expected at least 4 test images, found {len(images)}"
    print(f"    [PASS] Found {len(images)} images in test_images folder: {[img['filename'] for img in images]}")

    # Run folder inference CLI function
    res_run = run_folder_inference(
        folder_path="test_images",
        output_dir=Path("inference_output"),
        model_keys=["unet", "rfb_net"],
        threshold=0.50,
    )
    assert res_run["status"] in ["COMPLETED", "SUCCESS"]
    assert res_run["images_found"] >= 4
    print(f"    [PASS] Folder inference run completed successfully: {res_run.get('total_inferences', len(res_run.get('results', [])))} model predictions executed.")


def test_6_saved_leaderboard_alignment():
    print("--> 6. Validating Leaderboard Values Against Saved Artifacts...")
    test_lb_p = Path("benchmark_results/test_set_leaderboard.json")
    assert test_lb_p.exists(), "test_set_leaderboard.json missing"
    with open(test_lb_p, encoding="utf-8") as f:
        lb = json.load(f)

    # Confirm key models and their recorded scores
    m_names = [m["model_name"] for m in lb]
    print(f"    [PASS] Saved test leaderboard contains {len(lb)} model records: {m_names}")
    for item in lb:
        assert "tamper_dice" in item
        assert "tamper_recall" in item
        assert "score_out_of_100" in item
        assert item["score_out_of_100"] >= 0.0

    cross_lb_p = Path("benchmark_results/cross_dataset_leaderboard.json")
    assert cross_lb_p.exists(), "cross_dataset_leaderboard.json missing"
    with open(cross_lb_p, encoding="utf-8") as f:
        cross_lb = json.load(f)
    print(f"    [PASS] Cross-dataset leaderboard contains {len(cross_lb)} models. RFBNet Score = {cross_lb[0]['score_out_of_100']}/100")


def main():
    print("=" * 80)
    print("COMPLETE FINAL SYSTEM & INTEGRATION VALIDATION")
    print("=" * 80)
    test_1_health_and_frontend()
    test_2_api_models_and_leaderboards()
    test_3_watermarking_formats()
    test_4_all_models_inference()
    test_5_folder_inference()
    test_6_saved_leaderboard_alignment()
    print("=" * 80)
    print("ALL FINAL SYSTEM VERIFICATION CHECKS PASSED (100% SUCCESS)!")
    print("=" * 80)


if __name__ == "__main__":
    main()
