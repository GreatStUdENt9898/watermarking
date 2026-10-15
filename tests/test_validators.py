"""
Unit tests for ForensicDatasetValidator.
"""
from pathlib import Path
import shutil
import tempfile
import unittest

import cv2
import numpy as np

from src.data.discovery import DatasetSample
from src.data.validators import ForensicDatasetValidator, ValidationStatus


class TestForensicValidators(unittest.TestCase):

    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp())
        self.validator = ForensicDatasetValidator(
            allow_trusted_authentic_zero_mask=True,
            min_tamper_pixel_ratio=0.001,
            max_tamper_pixel_ratio=0.99,
            detect_duplicates=True,
        )

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_valid_authentic_image(self):
        """Trusted authentic image with no mask is VALID."""
        img_path = self.test_dir / "auth.png"
        img = np.ones((100, 100, 3), dtype=np.uint8) * 128
        cv2.imwrite(str(img_path), img)

        sample = DatasetSample(
            sample_id="test_auth",
            image_path=img_path,
            mask_path=None,
            class_label="authentic",
            manipulation_type="authentic",
            dataset_source="test",
            source_group_id="group_1",
            is_trusted_authentic=True,
        )
        res = self.validator.validate_sample(sample)
        self.assertEqual(res.status, ValidationStatus.VALID)
        self.assertTrue(res.is_valid)
        self.assertEqual(res.image_dims, (100, 100, 3))
        self.assertEqual(res.tamper_ratio, 0.0)

    def test_missing_mask_for_tampered_rejected(self):
        """Tampered image without mask is REJECTED (MISSING_MASK)."""
        img_path = self.test_dir / "tampered.png"
        img = np.ones((100, 100, 3), dtype=np.uint8) * 128
        cv2.imwrite(str(img_path), img)

        sample = DatasetSample(
            sample_id="test_tp_no_mask",
            image_path=img_path,
            mask_path=None,
            class_label="tampered",
            manipulation_type="splicing",
            dataset_source="test",
            source_group_id="group_2",
            is_trusted_authentic=False,
        )
        res = self.validator.validate_sample(sample)
        self.assertEqual(res.status, ValidationStatus.MISSING_MASK)
        self.assertFalse(res.is_valid)

    def test_empty_mask_rejected(self):
        """Tampered image with all-zero mask is REJECTED (EMPTY_TAMPERED_MASK)."""
        img_path = self.test_dir / "tp_empty.png"
        mask_path = self.test_dir / "mask_empty.png"
        img = np.ones((100, 100, 3), dtype=np.uint8) * 128
        mask = np.zeros((100, 100), dtype=np.uint8)
        cv2.imwrite(str(img_path), img)
        cv2.imwrite(str(mask_path), mask)

        sample = DatasetSample(
            sample_id="test_tp_empty",
            image_path=img_path,
            mask_path=mask_path,
            class_label="tampered",
            manipulation_type="splicing",
            dataset_source="test",
            source_group_id="group_3",
            is_trusted_authentic=False,
        )
        res = self.validator.validate_sample(sample)
        self.assertEqual(res.status, ValidationStatus.EMPTY_TAMPERED_MASK)
        self.assertFalse(res.is_valid)

    def test_dimension_mismatch_rejected(self):
        """Image and mask with differing dimensions are REJECTED (DIMENSION_MISMATCH)."""
        img_path = self.test_dir / "tp_mismatch.png"
        mask_path = self.test_dir / "mask_mismatch.png"
        img = np.ones((100, 100, 3), dtype=np.uint8) * 128
        mask = np.ones((80, 80), dtype=np.uint8) * 255
        cv2.imwrite(str(img_path), img)
        cv2.imwrite(str(mask_path), mask)

        sample = DatasetSample(
            sample_id="test_tp_mismatch",
            image_path=img_path,
            mask_path=mask_path,
            class_label="tampered",
            manipulation_type="splicing",
            dataset_source="test",
            source_group_id="group_4",
            is_trusted_authentic=False,
        )
        res = self.validator.validate_sample(sample)
        self.assertEqual(res.status, ValidationStatus.DIMENSION_MISMATCH)
        self.assertFalse(res.is_valid)

    def test_duplicate_image_rejected(self):
        """Exact duplicate image byte content is REJECTED (DUPLICATE_IMAGE)."""
        img1 = self.test_dir / "img1.png"
        img2 = self.test_dir / "img2.png"
        data = np.ones((100, 100, 3), dtype=np.uint8) * 200
        cv2.imwrite(str(img1), data)
        cv2.imwrite(str(img2), data)

        sample1 = DatasetSample("s1", img1, None, "authentic", "authentic", "test", "g1", True)
        sample2 = DatasetSample("s2", img2, None, "authentic", "authentic", "test", "g2", True)

        res1 = self.validator.validate_sample(sample1)
        res2 = self.validator.validate_sample(sample2)

        self.assertEqual(res1.status, ValidationStatus.VALID)
        self.assertEqual(res2.status, ValidationStatus.DUPLICATE_IMAGE)


if __name__ == "__main__":
    unittest.main()
