"""
Forensic dataset validation and integrity verification module.
Performs rigorous sanity checks on image readability, mask fidelity,
dimension consistency, duplicate detection, and annotation integrity.
"""
from enum import Enum
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import cv2
import numpy as np
from PIL import Image

from src.data.discovery import DatasetSample
from src.utils.logger import get_logger

logger = get_logger("dataset_validator")


class ValidationStatus(str, Enum):
    VALID = "VALID"
    UNREADABLE_IMAGE = "UNREADABLE_IMAGE"
    UNREADABLE_MASK = "UNREADABLE_MASK"
    MISSING_MASK = "MISSING_MASK"
    EMPTY_TAMPERED_MASK = "EMPTY_TAMPERED_MASK"
    SUSPICIOUS_FULL_MASK = "SUSPICIOUS_FULL_MASK"
    DIMENSION_MISMATCH = "DIMENSION_MISMATCH"
    DUPLICATE_IMAGE = "DUPLICATE_IMAGE"
    INCONSISTENT_ANNOTATION = "INCONSISTENT_ANNOTATION"


class SampleValidationResult:
    """Detailed validation outcome for a single dataset sample."""

    def __init__(
        self,
        sample: DatasetSample,
        status: ValidationStatus,
        details: str = "",
        image_dims: Tuple[int, int, int] = (0, 0, 0),  # (H, W, C)
        mask_dims: Tuple[int, int] = (0, 0),  # (H, W)
        tamper_ratio: float = 0.0,
        image_hash: str = "",
    ):
        self.sample = sample
        self.status = status
        self.details = details
        self.image_dims = image_dims
        self.mask_dims = mask_dims
        self.tamper_ratio = tamper_ratio
        self.image_hash = image_hash

    @property
    def is_valid(self) -> bool:
        return self.status == ValidationStatus.VALID

    def to_dict(self) -> Dict:
        return {
            "sample_id": self.sample.sample_id,
            "image_path": str(self.sample.image_path),
            "mask_path": str(self.sample.mask_path) if self.sample.mask_path else "",
            "image_width": self.image_dims[1],
            "image_height": self.image_dims[0],
            "image_channels": self.image_dims[2],
            "mask_width": self.mask_dims[1] if self.mask_dims[0] > 0 else 0,
            "mask_height": self.mask_dims[0] if self.mask_dims[0] > 0 else 0,
            "class_label": self.sample.class_label,
            "manipulation_type": self.sample.manipulation_type,
            "dataset_source": self.sample.dataset_source,
            "source_group_id": self.sample.source_group_id,
            "tamper_ratio": round(self.tamper_ratio, 6),
            "validation_status": self.status.value,
            "details": self.details,
            "image_hash": self.image_hash,
        }


class ForensicDatasetValidator:
    """Validates raw image-mask pairs with forensic rigor."""

    def __init__(
        self,
        allow_trusted_authentic_zero_mask: bool = True,
        min_tamper_pixel_ratio: float = 0.0001,
        max_tamper_pixel_ratio: float = 0.999,
        detect_duplicates: bool = True,
    ):
        self.allow_trusted_authentic = allow_trusted_authentic_zero_mask
        self.min_tamper_ratio = min_tamper_pixel_ratio
        self.max_tamper_ratio = max_tamper_pixel_ratio
        self.detect_duplicates = detect_duplicates
        self._seen_hashes: Set[str] = set()

    def _compute_hash(self, file_path: Path) -> str:
        """Computes SHA-256 hash of file content to detect duplicates."""
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    def validate_sample(self, sample: DatasetSample) -> SampleValidationResult:
        """Performs full integrity validation on a sample."""
        # 1. Check image file existence & readability
        if not sample.image_path.exists():
            return SampleValidationResult(
                sample, ValidationStatus.UNREADABLE_IMAGE, "Image file not found on disk."
            )

        # Compute hash for duplicate tracking
        try:
            img_hash = self._compute_hash(sample.image_path)
            if self.detect_duplicates and img_hash in self._seen_hashes:
                return SampleValidationResult(
                    sample,
                    ValidationStatus.DUPLICATE_IMAGE,
                    "Identical file hash already present in dataset.",
                    image_hash=img_hash,
                )
            self._seen_hashes.add(img_hash)
        except Exception as e:
            return SampleValidationResult(
                sample,
                ValidationStatus.UNREADABLE_IMAGE,
                f"Error hashing image file: {str(e)}",
            )

        # Read image
        try:
            with Image.open(sample.image_path) as pil_img:
                pil_img.verify()  # Verifies image header & integrity
            # Load with OpenCV for shape verification
            img_cv = cv2.imread(str(sample.image_path), cv2.IMREAD_COLOR)
            if img_cv is None:
                return SampleValidationResult(
                    sample,
                    ValidationStatus.UNREADABLE_IMAGE,
                    "cv2.imread failed to decode image pixels.",
                    image_hash=img_hash,
                )
            h, w = img_cv.shape[:2]
            c = img_cv.shape[2] if len(img_cv.shape) > 2 else 1
            image_dims = (h, w, c)
        except Exception as e:
            return SampleValidationResult(
                sample,
                ValidationStatus.UNREADABLE_IMAGE,
                f"PIL/OpenCV decode error: {str(e)}",
                image_hash=img_hash,
            )

        # 2. Case: Sample is labeled Authentic
        if sample.class_label == "authentic":
            if not sample.is_trusted_authentic:
                return SampleValidationResult(
                    sample,
                    ValidationStatus.INCONSISTENT_ANNOTATION,
                    "Image marked authentic without trusted provenance.",
                    image_dims=image_dims,
                    image_hash=img_hash,
                )
            if sample.mask_path and sample.mask_path.exists():
                # An authentic image should not have an existing non-empty mask
                mask_cv = cv2.imread(str(sample.mask_path), cv2.IMREAD_GRAYSCALE)
                if mask_cv is not None and np.any(mask_cv > 0):
                    return SampleValidationResult(
                        sample,
                        ValidationStatus.INCONSISTENT_ANNOTATION,
                        "Authentic image accompanied by non-zero mask.",
                        image_dims=image_dims,
                        image_hash=img_hash,
                    )

            # Valid authentic image (virtual all-zero mask is allowed only for trusted authentic)
            return SampleValidationResult(
                sample,
                ValidationStatus.VALID,
                "Verified authentic image.",
                image_dims=image_dims,
                mask_dims=(h, w),
                tamper_ratio=0.0,
                image_hash=img_hash,
            )

        # 3. Case: Sample is labeled Tampered
        if sample.class_label == "tampered":
            # Missing mask check: NEVER treat missing mask as authentic or synthesize fake mask
            if not sample.mask_path or not sample.mask_path.exists():
                return SampleValidationResult(
                    sample,
                    ValidationStatus.MISSING_MASK,
                    "Tampered image lacks a ground-truth mask. Excluded from supervised training.",
                    image_dims=image_dims,
                    image_hash=img_hash,
                )

            # Read mask
            try:
                mask_cv = cv2.imread(str(sample.mask_path), cv2.IMREAD_GRAYSCALE)
                if mask_cv is None:
                    return SampleValidationResult(
                        sample,
                        ValidationStatus.UNREADABLE_MASK,
                        "Failed to decode mask image.",
                        image_dims=image_dims,
                        image_hash=img_hash,
                    )
                mh, mw = mask_cv.shape[:2]
                mask_dims = (mh, mw)
            except Exception as e:
                return SampleValidationResult(
                    sample,
                    ValidationStatus.UNREADABLE_MASK,
                    f"Mask decode error: {str(e)}",
                    image_dims=image_dims,
                    image_hash=img_hash,
                )

            # Dimension consistency check
            if (h, w) != (mh, mw):
                return SampleValidationResult(
                    sample,
                    ValidationStatus.DIMENSION_MISMATCH,
                    f"Dimension mismatch: Image ({w}x{h}) vs Mask ({mw}x{mh}).",
                    image_dims=image_dims,
                    mask_dims=mask_dims,
                    image_hash=img_hash,
                )

            # Binarize mask and calculate tamper pixel ratio
            binary_mask = (mask_cv > 0).astype(np.uint8)
            tampered_pixels = int(np.sum(binary_mask))
            total_pixels = h * w
            tamper_ratio = tampered_pixels / total_pixels

            # Check for empty mask
            if tamper_ratio < self.min_tamper_ratio:
                return SampleValidationResult(
                    sample,
                    ValidationStatus.EMPTY_TAMPERED_MASK,
                    f"Tampered image mask contains 0 or near-zero tampered pixels ({tampered_pixels}/{total_pixels}).",
                    image_dims=image_dims,
                    mask_dims=mask_dims,
                    tamper_ratio=tamper_ratio,
                    image_hash=img_hash,
                )

            # Check for inverted / full mask error
            if tamper_ratio > self.max_tamper_ratio:
                return SampleValidationResult(
                    sample,
                    ValidationStatus.SUSPICIOUS_FULL_MASK,
                    f"Mask covers > {self.max_tamper_ratio*100}% of image pixels ({tamper_ratio:.4f}); likely inverted.",
                    image_dims=image_dims,
                    mask_dims=mask_dims,
                    tamper_ratio=tamper_ratio,
                    image_hash=img_hash,
                )

            # Valid tampered sample
            return SampleValidationResult(
                sample,
                ValidationStatus.VALID,
                "Verified valid tampered image and ground-truth mask pair.",
                image_dims=image_dims,
                mask_dims=mask_dims,
                tamper_ratio=tamper_ratio,
                image_hash=img_hash,
            )

        # Unknown label
        return SampleValidationResult(
            sample,
            ValidationStatus.INCONSISTENT_ANNOTATION,
            f"Unrecognized class label: {sample.class_label}",
            image_dims=image_dims,
            image_hash=img_hash,
        )

    def validate_all(self, samples: List[DatasetSample]) -> List[SampleValidationResult]:
        """Validates all samples and logs a breakdown."""
        logger.info(f"Starting forensic validation for {len(samples)} samples...")
        results = [self.validate_sample(s) for s in samples]

        # Status tally
        tally: Dict[str, int] = {}
        for r in results:
            tally[r.status.value] = tally.get(r.status.value, 0) + 1

        logger.info(f"Validation complete. Results tally: {tally}")
        return results
