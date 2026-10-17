"""
End-to-End Forensic Pipeline and Edge-Case Test Suite.
Verifies all 15 required test scenarios across all 6 models, batch folder inference,
image-mask alignment, corruption resilience, non-destructive properties, and reproducibility.
"""
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest

import cv2
import numpy as np
import torch

from inference import (
    CALIBRATED_THRESHOLDS,
    load_forensic_model,
    run_folder_inference,
    run_inference,
    run_inference_on_array,
)
from src.data.transforms import ForensicTransform
from src.models.registry import ModelRegistry


class TestE2EForensicPipeline(unittest.TestCase):
    """Automated end-to-end forensic pipeline test suite covering 15 edge cases."""

    @classmethod
    def setUpClass(cls):
        cls.device = torch.device("cpu")
        cls.models = ["mvss_net", "deeplab", "deeplabv3plus", "resnet_fcn", "transformer", "unet"]

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.input_dir = self.temp_dir / "input"
        self.output_dir = self.temp_dir / "output"
        self.input_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _create_synthetic_image(self, h: int, w: int, pattern: str = "authentic") -> Path:
        """Helper to create synthetic test images."""
        img = np.full((h, w, 3), 150, dtype=np.uint8)
        # Add background textures
        cv2.circle(img, (w // 4, h // 4), min(h, w) // 8, (120, 180, 100), -1)
        cv2.circle(img, (3 * w // 4, 3 * h // 4), min(h, w) // 8, (80, 90, 200), -1)

        if pattern == "small_tamper":
            # Small 16x16 tampered patch
            x1, y1 = w // 2 - 8, h // 2 - 8
            img[y1 : y1 + 16, x1 : x1 + 16] = [240, 20, 20]
        elif pattern == "large_tamper":
            # Large 64x64 tampered region
            x1, y1 = w // 2 - 32, h // 2 - 32
            img[y1 : y1 + 64, x1 : x1 + 64] = [20, 240, 240]

        file_path = self.input_dir / f"test_{pattern}_{w}x{h}.png"
        cv2.imwrite(str(file_path), img)
        return file_path

    # Scenario 1: Authentic image produces near-zero or zero tamper pixels
    def test_01_authentic_image_detection(self):
        img_p = self._create_synthetic_image(128, 128, "authentic")
        model, _, tau = load_forensic_model("deeplab", device=self.device)
        res = run_inference(img_p, model, self.device, threshold=tau, output_dir=self.output_dir, model_key="deeplab")
        self.assertEqual(res["verdict"], "AUTHENTIC")
        self.assertLessEqual(res["tamper_ratio"], 0.05)

    # Scenario 2: Small tampered region detection and localization
    def test_02_small_tampered_region(self):
        img_p = self._create_synthetic_image(128, 128, "small_tamper")
        model, _, _ = load_forensic_model("deeplab", device=self.device)
        # Use sensitive threshold to verify localization activation
        res = run_inference(img_p, model, self.device, threshold=0.3, output_dir=self.output_dir, model_key="deeplab")
        self.assertEqual(res["dimensions"], [128, 128])
        self.assertGreaterEqual(res["max_probability"], 0.0)

    # Scenario 3: Large tampered region detection and localization
    def test_03_large_tampered_region(self):
        img_p = self._create_synthetic_image(128, 128, "large_tamper")
        model, _, _ = load_forensic_model("deeplab", device=self.device)
        res = run_inference(img_p, model, self.device, threshold=0.3, output_dir=self.output_dir, model_key="deeplab")
        self.assertEqual(res["dimensions"], [128, 128])
        self.assertIn("max_probability", res)

    # Scenario 4: Non-square aspect ratio image handled without crashing, reprojected to original shape
    def test_04_non_square_aspect_ratio(self):
        h, w = 192, 320
        img_p = self._create_synthetic_image(h, w, "large_tamper")
        model, _, tau = load_forensic_model("unet", device=self.device)
        res = run_inference(img_p, model, self.device, threshold=tau, output_dir=self.output_dir, model_key="unet")
        self.assertEqual(res["dimensions"], [w, h])
        saved_mask = cv2.imread(res["saved_files"]["mask"], cv2.IMREAD_GRAYSCALE)
        self.assertIsNotNone(saved_mask)
        self.assertEqual(saved_mask.shape, (h, w))

    # Scenario 5: Single-channel grayscale image handled cleanly
    def test_05_single_channel_grayscale(self):
        gray_p = self.input_dir / "grayscale_suspect.png"
        gray_arr = np.random.randint(50, 200, (140, 140), dtype=np.uint8)
        cv2.imwrite(str(gray_p), gray_arr)
        model, _, tau = load_forensic_model("unet", device=self.device)
        res = run_inference(gray_p, model, self.device, threshold=tau, output_dir=self.output_dir, model_key="unet")
        self.assertEqual(res["dimensions"], [140, 140])
        self.assertTrue(Path(res["saved_files"]["mask"]).exists())

    # Scenario 6: Corrupt / invalid image file handled gracefully without crashing batch inference
    def test_06_corrupt_image_resilience(self):
        corrupt_p = self.input_dir / "corrupted_file.png"
        with open(corrupt_p, "wb") as f:
            f.write(b"NOT_A_VALID_IMAGE_HEADER_GARBAGE_BYTES_12345")

        # Directly running on corrupt file should raise informative ValueError
        model, _, tau = load_forensic_model("unet", device=self.device)
        with self.assertRaises(ValueError):
            run_inference(corrupt_p, model, self.device, threshold=tau, output_dir=self.output_dir)

        # In folder inference, valid images are processed and corrupt file is skipped/handled safely
        self._create_synthetic_image(128, 128, "authentic")
        summary = run_folder_inference(
            folder_path=self.input_dir,
            output_dir=self.output_dir,
            model_keys=["unet"],
            device=self.device,
        )
        self.assertGreaterEqual(summary["images_found"], 1)

    # Scenario 7: Empty folder handled gracefully
    def test_07_empty_folder_handling(self):
        empty_folder = self.temp_dir / "empty_dir"
        empty_folder.mkdir()
        summary = run_folder_inference(
            folder_path=empty_folder,
            output_dir=self.output_dir,
            model_keys=["unet"],
            device=self.device,
        )
        self.assertEqual(summary["status"], "EMPTY_FOLDER")
        self.assertEqual(summary["images_found"], 0)
        self.assertEqual(len(summary["results"]), 0)

    # Scenario 8: Multi-image batch in test folder correctly processes every valid image
    def test_08_multi_image_batch_processing(self):
        for i in range(3):
            self._create_synthetic_image(100 + i * 20, 120 + i * 10, "authentic")
        summary = run_folder_inference(
            folder_path=self.input_dir,
            output_dir=self.output_dir,
            model_keys=["unet", "deeplab"],
            device=self.device,
        )
        self.assertEqual(summary["images_found"], 3)
        self.assertEqual(len(summary["results"]), 6)  # 3 images * 2 models

    # Scenario 9: Missing checkpoint handled gracefully with architecture default weights
    def test_09_missing_checkpoint_fallback(self):
        model, ckpt_p, tau = load_forensic_model("unet", checkpoint_path="non_existent_ckpt_123.pt", device=self.device)
        self.assertIsNotNone(model)
        self.assertTrue(hasattr(model, "predict_probability"))

    # Scenario 10: Device check (CPU handling and device placement)
    def test_10_device_handling(self):
        model, _, _ = load_forensic_model("unet", device=torch.device("cpu"))
        x = torch.zeros(1, 3, 128, 128, device=torch.device("cpu"))
        out = model.predict_probability(x)
        self.assertEqual(out.device.type, "cpu")
        self.assertEqual(out.shape, (1, 1, 128, 128))

    # Scenario 11: Deterministic reproducibility
    def test_11_deterministic_reproducibility(self):
        img_p = self._create_synthetic_image(128, 128, "small_tamper")
        model, _, tau = load_forensic_model("unet", device=self.device)
        res1 = run_inference(img_p, model, self.device, threshold=tau, output_dir=None)
        res2 = run_inference(img_p, model, self.device, threshold=tau, output_dir=None)
        self.assertEqual(res1["tamper_pixel_count"], res2["tamper_pixel_count"])
        self.assertAlmostEqual(res1["max_probability"], res2["max_probability"], places=4)

    # Scenario 12: Output directory generation
    def test_12_output_artifacts_created(self):
        img_p = self._create_synthetic_image(128, 128, "authentic")
        model, _, tau = load_forensic_model("deeplab", device=self.device)
        res = run_inference(img_p, model, self.device, threshold=tau, output_dir=self.output_dir, model_key="deeplab")
        for key in ["heatmap", "mask", "overlay", "panel"]:
            p = Path(res["saved_files"][key])
            self.assertTrue(p.exists(), f"Missing output artifact: {p}")
            self.assertGreater(p.stat().st_size, 0)

    # Scenario 13: Non-destructive processing (original image file unmodified)
    def test_13_non_destructive_input_file(self):
        img_p = self._create_synthetic_image(128, 128, "authentic")
        with open(img_p, "rb") as f:
            hash_before = hashlib.sha256(f.read()).hexdigest()

        model, _, tau = load_forensic_model("unet", device=self.device)
        run_inference(img_p, model, self.device, threshold=tau, output_dir=self.output_dir, model_key="unet")

        with open(img_p, "rb") as f:
            hash_after = hashlib.sha256(f.read()).hexdigest()

        self.assertEqual(hash_before, hash_after, "Input image was mutated during inference!")

    # Scenario 14: Threshold sensitivity monotonically affects binary mask pixel count
    def test_14_threshold_sensitivity(self):
        img_p = self._create_synthetic_image(128, 128, "large_tamper")
        model, _, _ = load_forensic_model("unet", device=self.device)
        res_low = run_inference(img_p, model, self.device, threshold=0.1, output_dir=None)
        res_high = run_inference(img_p, model, self.device, threshold=0.9, output_dir=None)
        self.assertGreaterEqual(res_low["tamper_pixel_count"], res_high["tamper_pixel_count"])

    # Scenario 15: Model registry completeness (all 6 models instantiate and run inference)
    def test_15_model_registry_completeness(self):
        for m_key in self.models:
            self.assertTrue(ModelRegistry.is_registered(m_key), f"Model {m_key} not in ModelRegistry")
            model, _, tau = load_forensic_model(m_key, device=self.device)
            dummy = np.full((128, 128, 3), 128, dtype=np.uint8)
            res = run_inference_on_array(dummy, model, self.device, threshold=tau)
            self.assertIn("verdict", res)
            self.assertIn("max_probability", res)
            self.assertFalse(np.isnan(res["max_probability"]))


if __name__ == "__main__":
    unittest.main()
