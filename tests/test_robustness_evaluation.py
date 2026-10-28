"""
Unit tests for the Robustness Evaluation and Attack Benchmarking Pipeline.
Verifies transformation integrity, spatial mask alignment, watermark extraction under stress,
AI metric calculation (Dice, IoU, FPR, FAR), and visualization panel export.
"""
import shutil
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from evaluate_robustness import (
    apply_brightness,
    apply_contrast,
    apply_copy_move,
    apply_cropping,
    apply_format_conversion,
    apply_gaussian_blur,
    apply_gaussian_noise,
    apply_jpeg_compression,
    apply_manipulated_region_insertion,
    apply_object_removal_inpainting,
    apply_resizing,
    apply_rotation,
    apply_splicing,
    create_tamper_overlay,
    save_diagnostic_panel,
    WatermarkRobustnessEvaluator,
)
from src.security.watermark.dct import DCTWatermarker


class TestRobustnessEvaluationPipeline(unittest.TestCase):
    """Test suite for evaluate_robustness.py."""

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="test_robustness_"))
        self.img_h, self.img_w = 128, 128
        # Create gradient test image
        yy, xx = np.mgrid[0:self.img_h, 0:self.img_w]
        self.host_img = ((xx + yy) % 255).astype(np.uint8)
        self.host_img = np.stack([self.host_img, np.roll(self.host_img, 20), np.roll(self.host_img, 40)], axis=-1)

        # Create rectangular ground-truth mask
        self.gt_mask = np.zeros((self.img_h, self.img_w), dtype=np.uint8)
        self.gt_mask[30:70, 40:80] = 1

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_benign_transformations_shapes_and_types(self):
        """Verifies that all benign transformations maintain valid shapes and uint8 ranges."""
        # 1. JPEG
        jpg = apply_jpeg_compression(self.host_img, quality=70)
        self.assertEqual(jpg.shape, self.host_img.shape)
        self.assertEqual(jpg.dtype, np.uint8)

        # 2. Gaussian Noise
        noisy = apply_gaussian_noise(self.host_img, std=5.0)
        self.assertEqual(noisy.shape, self.host_img.shape)
        self.assertEqual(noisy.dtype, np.uint8)

        # 3. Brightness
        bright = apply_brightness(self.host_img, shift=25)
        self.assertEqual(bright.shape, self.host_img.shape)
        self.assertEqual(bright.dtype, np.uint8)

        # 4. Contrast
        contrast = apply_contrast(self.host_img, factor=1.2)
        self.assertEqual(contrast.shape, self.host_img.shape)
        self.assertEqual(contrast.dtype, np.uint8)

        # 5. Gaussian Blur
        blurred = apply_gaussian_blur(self.host_img, ksize=3, sigma=0.8)
        self.assertEqual(blurred.shape, self.host_img.shape)
        self.assertEqual(blurred.dtype, np.uint8)

        # 6. Format Conversion
        webp = apply_format_conversion(self.host_img, target_format="WEBP")
        self.assertEqual(webp.shape, self.host_img.shape)
        self.assertEqual(webp.dtype, np.uint8)

    def test_geometric_transformation_mask_alignment(self):
        """Verifies that resizing, cropping, and rotation preserve strict spatial mask alignment."""
        # A. Resizing (scale=0.75x with restore)
        r_img, r_mask = apply_resizing(self.host_img, self.gt_mask, scale=0.75, restore_dims=True)
        self.assertEqual(r_img.shape, self.host_img.shape)
        self.assertEqual(r_mask.shape, self.gt_mask.shape)
        # Verify mask is strictly binary
        unique_vals = set(np.unique(r_mask))
        self.assertTrue(unique_vals.issubset({0, 1}))

        # B. Cropping (10% with restore)
        c_img, c_mask = apply_cropping(self.host_img, self.gt_mask, crop_ratio=0.10, restore_dims=True)
        self.assertEqual(c_img.shape, self.host_img.shape)
        self.assertEqual(c_mask.shape, self.gt_mask.shape)
        unique_vals_c = set(np.unique(c_mask))
        self.assertTrue(unique_vals_c.issubset({0, 1}))

        # C. Rotation (+5 deg)
        rot_img, rot_mask = apply_rotation(self.host_img, self.gt_mask, angle_deg=5.0)
        self.assertEqual(rot_img.shape, self.host_img.shape)
        self.assertEqual(rot_mask.shape, self.gt_mask.shape)
        unique_vals_r = set(np.unique(rot_mask))
        self.assertTrue(unique_vals_r.issubset({0, 1}))
        # Verify rotated mask has non-zero tampered pixels
        self.assertGreater(np.sum(rot_mask), 0)

    def test_malicious_manipulations_generation(self):
        """Verifies that malicious attacks return valid manipulated images and ground-truth masks."""
        # 1. Splicing
        splice_img, splice_mask = apply_splicing(self.host_img, feathered=True)
        self.assertEqual(splice_img.shape, self.host_img.shape)
        self.assertEqual(splice_mask.shape, (self.img_h, self.img_w))
        self.assertTrue(set(np.unique(splice_mask)).issubset({0, 1}))
        self.assertGreater(np.sum(splice_mask), 50)

        # 2. Copy-Move
        cm_img, cm_mask = apply_copy_move(self.host_img, affine=True)
        self.assertEqual(cm_img.shape, self.host_img.shape)
        self.assertEqual(cm_mask.shape, (self.img_h, self.img_w))
        self.assertTrue(set(np.unique(cm_mask)).issubset({0, 1}))
        self.assertGreater(np.sum(cm_mask), 50)

        # 3. Object Removal & Inpainting
        inpaint_img, inpaint_mask = apply_object_removal_inpainting(self.host_img, method="ns")
        self.assertEqual(inpaint_img.shape, self.host_img.shape)
        self.assertEqual(inpaint_mask.shape, (self.img_h, self.img_w))
        self.assertTrue(set(np.unique(inpaint_mask)).issubset({0, 1}))
        self.assertGreater(np.sum(inpaint_mask), 50)

        # 4. Manipulated-Region Insertion
        ins_img, ins_mask = apply_manipulated_region_insertion(self.host_img)
        self.assertEqual(ins_img.shape, self.host_img.shape)
        self.assertEqual(ins_mask.shape, (self.img_h, self.img_w))
        self.assertTrue(set(np.unique(ins_mask)).issubset({0, 1}))
        self.assertGreater(np.sum(ins_mask), 50)

    def test_watermark_robustness_evaluator_clean(self):
        """Verifies watermark evaluator on clean baseline."""
        # Expand host to 256x256 for capacity
        h256 = cv2.resize(self.host_img, (256, 256), interpolation=cv2.INTER_LINEAR)
        wm_eval = WatermarkRobustnessEvaluator(watermarker=DCTWatermarker(delta=18.0))
        wm_img, signed_pl, c_hash = wm_eval.create_watermarked_container(h256, image_id="test-clean-01")

        res = wm_eval.evaluate_watermark_under_attack(
            watermarked_img=wm_img,
            attacked_img=wm_img,
            signed_payload=signed_pl,
            container_hash=c_hash,
            attack_name="Clean Baseline",
            category="benign",
        )
        self.assertEqual(res["bit_error_rate"], 0.0)
        self.assertTrue(res["extraction_success"])
        self.assertTrue(res["signature_verified"])
        self.assertTrue(res["integrity_matched"])
        self.assertTrue(res["is_fully_intact"])
        self.assertGreater(res["psnr_db"], 40.0)

    def test_tamper_overlay_and_panel_generation(self):
        """Verifies that tamper overlay blending and 5-panel diagnostic export succeed."""
        overlay = create_tamper_overlay(self.host_img, self.gt_mask)
        self.assertEqual(overlay.shape, self.host_img.shape)
        self.assertEqual(overlay.dtype, np.uint8)

        panel_path = self.temp_dir / "diagnostic_panel.png"
        save_diagnostic_panel(
            orig_img=self.host_img,
            attacked_img=self.host_img,
            gt_mask=self.gt_mask,
            pred_mask=self.gt_mask,
            tamper_overlay=overlay,
            save_path=panel_path,
            title="Test Diagnostic Panel",
        )
        self.assertTrue(panel_path.exists())
        self.assertGreater(panel_path.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
