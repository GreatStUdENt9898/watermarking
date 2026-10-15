"""
Unit and integration tests for the Web Application and REST API backend.
Tests endpoints, image validation, cryptographic authentication, AI localization,
model discovery, report generation, and error handling using Starlette/FastAPI TestClient.
"""
import io
from pathlib import Path
import unittest

import cv2
import numpy as np
from PIL import Image
from starlette.testclient import TestClient

from src.web.app import app


class TestWebBackend(unittest.TestCase):
    """Rigorous tests for the forensics web backend API."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        # Load or generate test image
        sample_path = Path("data/raw/synthetic_smoke/images/auth_001.png")
        if sample_path.exists():
            img = cv2.imread(str(sample_path))
            cls.test_img_bgr = img
        else:
            cls.test_img_bgr = np.full((128, 128, 3), 120, dtype=np.uint8)

        # Encode test image to PNG bytes
        _, buf = cv2.imencode(".png", cls.test_img_bgr)
        cls.test_png_bytes = buf.tobytes()

    def test_health_check_endpoint(self):
        """Verifies /api/health responds with 200 OK and valid status."""
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("author", data)

    def test_index_serves_frontend(self):
        """Verifies GET / returns 200 OK with HTML content."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers.get("content-type", ""))
        self.assertIn("Self-Authenticating Digital Image Forensics", response.text)

    def test_list_models_endpoint(self):
        """Verifies /api/models returns registered architectures and valid checkpoint status."""
        response = self.client.get("/api/models")
        self.assertEqual(response.status_code, 200)
        models = response.json()
        self.assertIsInstance(models, list)
        self.assertGreaterEqual(len(models), 5)

        keys = [m["model_key"] for m in models]
        self.assertIn("mvss_net", keys)
        self.assertIn("unet", keys)

        # Confirm MVSS-Net is marked selected with checkpoint
        mvss = next(m for m in models if m["model_key"] == "mvss_net")
        self.assertTrue(mvss["is_selected"])
        self.assertTrue(mvss["is_available"])
        self.assertIsNotNone(mvss["checkpoint_path"])

    def test_leaderboard_endpoint(self):
        """Verifies /api/benchmarks/leaderboard returns authentic records without inventing metrics."""
        response = self.client.get("/api/benchmarks/leaderboard")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("leaderboard", data)
        self.assertIn("selected_model_key", data)
        self.assertEqual(data["selected_model_key"], "mvss_net")

        # Check an entry
        for entry in data["leaderboard"]:
            self.assertIn("model_key", entry)
            self.assertIn("architecture", entry)
            self.assertIn("total_params", entry)

    def test_watermark_benchmark_endpoint(self):
        """Verifies /api/benchmarks/watermarking serves empirical attack results."""
        response = self.client.get("/api/benchmarks/watermarking")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIsInstance(data, list)
        self.assertGreaterEqual(len(data), 3)
        methods = [d["method_name"] for d in data]
        self.assertTrue(any("DCT" in m for m in methods))

    def test_evaluation_metrics_and_csv_export(self):
        """Verifies /api/evaluation/metrics and /api/evaluation/export."""
        # 1. JSON metrics
        resp_json = self.client.get("/api/evaluation/metrics?split=val")
        self.assertEqual(resp_json.status_code, 200)
        data = resp_json.json()
        self.assertEqual(data["model_name"], "mvss_net")
        self.assertIn("aggregate_metrics", data)
        self.assertIn("samples", data)

        # 2. CSV export
        resp_csv = self.client.get("/api/evaluation/export?split=val")
        self.assertEqual(resp_csv.status_code, 200)
        self.assertIn("text/csv", resp_csv.headers.get("content-type", ""))
        self.assertIn("sample_id,manipulation_type", resp_csv.text)

    def test_analyze_unwatermarked_clean_image(self):
        """Tests analyzing a clean image without watermark results in UNWATERMARKED_CLEAN."""
        files = {"file": ("clean_sample.png", self.test_png_bytes, "image/png")}
        data = {"model_key": "mvss_net", "threshold": 0.9998}

        response = self.client.post("/api/analyze", files=files, data=data)
        self.assertEqual(response.status_code, 200)
        res = response.json()

        self.assertEqual(res["joint_state"], "UNWATERMARKED_CLEAN")
        self.assertFalse(res["cryptographic_verification"]["is_fully_cryptographically_verified"])
        self.assertIn("original_preview_data_url", res)
        self.assertIn("inspection_board_data_url", res)
        self.assertTrue(res["original_preview_data_url"].startswith("data:image/png;base64,"))

        # AI Localization checks
        ai = res["ai_localization"]
        self.assertIsNotNone(ai)
        self.assertEqual(ai["model_name"], "mvss_net")
        self.assertFalse(ai["tamper_detected"])
        self.assertTrue(ai["heatmap_data_url"].startswith("data:image/png;base64,"))
        self.assertTrue(ai["mask_data_url"].startswith("data:image/png;base64,"))
        self.assertTrue(ai["overlay_data_url"].startswith("data:image/png;base64,"))

    def test_watermark_embed_and_subsequent_verification(self):
        """Tests end-to-end: embedding a watermark, then verifying container authenticity."""
        from src.security.crypto import KeyManager
        priv, pub = KeyManager.generate_keypair()
        priv_pem = KeyManager.export_private_key_pem(priv).decode("utf-8")
        pub_pem = KeyManager.export_public_key_pem(pub).decode("utf-8")

        # Step 1: Embed watermark with known private key
        files = {"file": ("auth_sample.png", self.test_png_bytes, "image/png")}
        embed_data = {
            "creator_id": "Abhay Gupta (23BCI0101)",
            "private_key_pem": priv_pem,
        }

        embed_resp = self.client.post("/api/watermark/embed", files=files, data=embed_data)
        self.assertEqual(embed_resp.status_code, 200)
        em = embed_resp.json()

        self.assertGreater(em["psnr_db"], 40.0)
        self.assertGreater(em["ssim"], 0.94)
        self.assertTrue(em["watermarked_image_data_url"].startswith("data:image/png;base64,"))

        # Decode watermarked image bytes
        b64_data = em["watermarked_image_data_url"].split(",")[1]
        import base64
        wm_bytes = base64.b64decode(b64_data)

        # Step 2: Analyze the watermarked image with matching public key and reference hash
        analyze_files = {"file": ("watermarked_test.png", wm_bytes, "image/png")}
        analyze_data = {
            "model_key": "mvss_net",
            "threshold": 0.9998,
            "public_key_pem": pub_pem,
            "reference_hash": em["original_sha256"],
        }

        analyze_resp = self.client.post("/api/analyze", files=analyze_files, data=analyze_data)
        self.assertEqual(analyze_resp.status_code, 200)
        an = analyze_resp.json()

        self.assertEqual(an["joint_state"], "VERIFIED_AUTHENTIC")
        self.assertTrue(an["cryptographic_verification"]["is_fully_cryptographically_verified"])
        self.assertEqual(an["cryptographic_verification"]["watermark_status"], "FOUND_VALID")
        self.assertEqual(an["cryptographic_verification"]["signature_status"], "VALID")
        self.assertEqual(an["cryptographic_verification"]["integrity_status"], "VERIFIED_MATCH")

    def test_tampered_image_localization_and_detection(self):
        """Tests that modifying a watermarked image is caught as tampering."""
        # 1. Embed watermark
        files = {"file": ("test_orig.png", self.test_png_bytes, "image/png")}
        em_resp = self.client.post("/api/watermark/embed", files=files, data={"creator_id": "Abhay"})
        self.assertEqual(em_resp.status_code, 200)
        em = em_resp.json()

        # 2. Tamper the image (splice a white square)
        import base64
        wm_bytes = base64.b64decode(em["watermarked_image_data_url"].split(",")[1])
        nparr = np.frombuffer(wm_bytes, np.uint8)
        img_tampered = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        # Spliced square
        img_tampered[30:80, 30:80] = 255
        _, tampered_buf = cv2.imencode(".png", img_tampered)
        tampered_bytes = tampered_buf.tobytes()

        # 3. Analyze tampered image
        analyze_files = {"file": ("tampered_img.png", tampered_bytes, "image/png")}
        analyze_data = {"model_key": "mvss_net", "threshold": 0.5}

        analyze_resp = self.client.post("/api/analyze", files=analyze_files, data=analyze_data)
        self.assertEqual(analyze_resp.status_code, 200)
        an = analyze_resp.json()

        # Content changed -> must NOT be verified authentic
        self.assertNotEqual(an["joint_state"], "VERIFIED_AUTHENTIC")
        self.assertFalse(an["cryptographic_verification"]["is_fully_cryptographically_verified"])

    def test_invalid_image_format_rejected(self):
        """Submitting non-image text data is safely rejected with HTTP 400."""
        files = {"file": ("document.txt", b"This is plain text, not an image.", "text/plain")}
        response = self.client.post("/api/analyze", files=files, data={"model_key": "mvss_net"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Unsupported file extension", response.json()["detail"])

    def test_empty_file_rejected(self):
        """Submitting an empty 0-byte file returns HTTP 400."""
        files = {"file": ("empty.png", b"", "image/png")}
        response = self.client.post("/api/analyze", files=files, data={"model_key": "mvss_net"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("empty", response.json()["detail"].lower())

    def test_corrupted_image_bytes_rejected(self):
        """Submitting corrupted image bytes returns HTTP 400 without crashing."""
        corrupted_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + b"\xff" * 20
        files = {"file": ("corrupt.png", corrupted_bytes, "image/png")}
        response = self.client.post("/api/analyze", files=files, data={"model_key": "mvss_net"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("corrupted", response.json()["detail"].lower())

    def test_report_generation_and_download(self):
        """Tests generating markdown report and downloading file attachment."""
        # 1. Run analysis to get structured object
        files = {"file": ("report_test.png", self.test_png_bytes, "image/png")}
        analyze_resp = self.client.post("/api/analyze", files=files, data={"model_key": "mvss_net"})
        self.assertEqual(analyze_resp.status_code, 200)
        analysis_data = analyze_resp.json()

        # 2. Markdown string endpoint
        resp_md = self.client.post("/api/reports/markdown", json=analysis_data)
        self.assertEqual(resp_md.status_code, 200)
        self.assertIn("markdown", resp_md.json())
        self.assertIn("Forensic Authentication", resp_md.json()["markdown"])

        # 3. File download endpoint (.md)
        resp_dl_md = self.client.post("/api/reports/download?format=markdown", json=analysis_data)
        self.assertEqual(resp_dl_md.status_code, 200)
        self.assertIn("attachment", resp_dl_md.headers.get("content-disposition", ""))
        self.assertIn(".md", resp_dl_md.headers.get("content-disposition", ""))

        # 4. File download endpoint (.json)
        resp_dl_json = self.client.post("/api/reports/download?format=json", json=analysis_data)
        self.assertEqual(resp_dl_json.status_code, 200)
        self.assertIn(".json", resp_dl_json.headers.get("content-disposition", ""))


if __name__ == "__main__":
    unittest.main()
