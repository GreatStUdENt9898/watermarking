"""
Synthetic verification and smoke test dataset generator.
Generates controlled authentic, copy-move, and spliced image-mask pairs,
as well as intentional edge-case samples (corrupted files, missing masks,
dimension mismatches) to thoroughly stress-test the validation pipeline.
"""
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np

from src.utils.logger import get_logger

logger = get_logger("sample_generator")


class ForensicSampleGenerator:
    """Creates controlled test datasets for local pipeline verification."""

    def __init__(self, output_dir: Path, image_size: Tuple[int, int] = (300, 300)):
        self.output_dir = Path(output_dir)
        self.image_size = image_size
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _generate_textured_background(self, seed: int) -> np.ndarray:
        """Generates a rich, synthetic textured RGB image."""
        np.random.seed(seed)
        h, w = self.image_size
        # Base gradient
        x = np.linspace(0, 1, w, dtype=np.float32)
        y = np.linspace(0, 1, h, dtype=np.float32)
        xx, yy = np.meshgrid(x, y)
        r = (np.sin(xx * 10 + seed) * 0.5 + 0.5) * 200 + 30
        g = (np.cos(yy * 8 + seed) * 0.5 + 0.5) * 200 + 30
        b = (np.sin((xx + yy) * 6 + seed) * 0.5 + 0.5) * 200 + 30
        img = np.stack([r, g, b], axis=-1).astype(np.uint8)

        # Add geometric shapes for texture
        cv2.circle(img, (w // 4, h // 4), 30, (50, 180, 220), -1)
        cv2.rectangle(img, (w // 2, h // 2), (w // 2 + 60, h // 2 + 50), (220, 100, 50), -1)
        return img

    def generate_verification_suite(self) -> Dict[str, List[Path]]:
        """Generates a complete suite of valid and edge-case samples."""
        created_files: Dict[str, List[Path]] = {
            "authentic": [],
            "copy_move": [],
            "spliced": [],
            "edge_cases": [],
        }

        h, w = self.image_size
        img_dir = self.output_dir / "images"
        mask_dir = self.output_dir / "masks"
        img_dir.mkdir(parents=True, exist_ok=True)
        mask_dir.mkdir(parents=True, exist_ok=True)

        # 1. Valid Authentic Images (No mask needed; trusted authentic)
        for i in range(1, 7):
            img = self._generate_textured_background(seed=100 + i)
            path = img_dir / f"auth_{i:03d}.png"
            cv2.imwrite(str(path), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
            created_files["authentic"].append(path)

        # 2. Valid Copy-Move Tampered Images with Binary Masks
        for i in range(1, 7):
            base_img = self._generate_textured_background(seed=200 + i)
            mask = np.zeros((h, w), dtype=np.uint8)

            # Copy patch from (30, 30) to (180, 180)
            patch_h, patch_w = 50, 50
            src_y, src_x = 30, 30
            dst_y, dst_x = 180, 180
            patch = base_img[src_y : src_y + patch_h, src_x : src_x + patch_w].copy()

            tampered_img = base_img.copy()
            tampered_img[dst_y : dst_y + patch_h, dst_x : dst_x + patch_w] = patch

            # In copy-move forensics, target copy is tampered
            mask[dst_y : dst_y + patch_h, dst_x : dst_x + patch_w] = 255

            img_path = img_dir / f"cm_{i:03d}.png"
            mask_path = mask_dir / f"cm_{i:03d}.png"

            cv2.imwrite(str(img_path), cv2.cvtColor(tampered_img, cv2.COLOR_RGB2BGR))
            cv2.imwrite(str(mask_path), mask)
            created_files["copy_move"].append(img_path)

        # 3. Valid Spliced Tampered Images with Binary Masks
        for i in range(1, 7):
            host_img = self._generate_textured_background(seed=300 + i)
            donor_img = self._generate_textured_background(seed=800 + i)
            mask = np.zeros((h, w), dtype=np.uint8)

            # Splice circular donor region into host
            center = (150, 150)
            radius = 35
            rr, cc = np.ogrid[:h, :w]
            circle_idx = (rr - center[0]) ** 2 + (cc - center[1]) ** 2 <= radius**2

            tampered_img = host_img.copy()
            tampered_img[circle_idx] = donor_img[circle_idx]
            mask[circle_idx] = 255

            img_path = img_dir / f"splice_{i:03d}.png"
            mask_path = mask_dir / f"splice_{i:03d}.png"

            cv2.imwrite(str(img_path), cv2.cvtColor(tampered_img, cv2.COLOR_RGB2BGR))
            cv2.imwrite(str(mask_path), mask)
            created_files["spliced"].append(img_path)

        # 4. Intentional Edge Cases to Test Pipeline Robustness
        # Edge Case A: Tampered image with MISSING mask
        img_missing_mask = self._generate_textured_background(seed=901)
        path_a = img_dir / "edge_missing_mask.png"
        cv2.imwrite(str(path_a), cv2.cvtColor(img_missing_mask, cv2.COLOR_RGB2BGR))
        created_files["edge_cases"].append(path_a)

        # Edge Case B: Tampered image with EMPTY mask (all zeros)
        img_empty_mask = self._generate_textured_background(seed=902)
        path_b = img_dir / "edge_empty_mask.png"
        mask_b = mask_dir / "edge_empty_mask.png"
        cv2.imwrite(str(path_b), cv2.cvtColor(img_empty_mask, cv2.COLOR_RGB2BGR))
        cv2.imwrite(str(mask_b), np.zeros((h, w), dtype=np.uint8))
        created_files["edge_cases"].append(path_b)

        # Edge Case C: Mismatched dimensions (image is 300x300, mask is 200x200)
        img_mismatch = self._generate_textured_background(seed=903)
        path_c = img_dir / "edge_mismatch.png"
        mask_c = mask_dir / "edge_mismatch.png"
        cv2.imwrite(str(path_c), cv2.cvtColor(img_mismatch, cv2.COLOR_RGB2BGR))
        cv2.imwrite(str(mask_c), np.ones((200, 200), dtype=np.uint8) * 255)
        created_files["edge_cases"].append(path_c)

        # Edge Case D: Corrupted/unreadable image (truncated header)
        path_d = img_dir / "edge_corrupted.png"
        with open(path_d, "wb") as f:
            f.write(b"NOT_A_VALID_IMAGE_HEADER_CORRUPTED_BYTES")
        created_files["edge_cases"].append(path_d)

        logger.info(
            f"Generated verification suite in {self.output_dir}: "
            f"{len(created_files['authentic'])} authentic, "
            f"{len(created_files['copy_move'])} copy-move, "
            f"{len(created_files['spliced'])} spliced, "
            f"{len(created_files['edge_cases'])} edge cases."
        )

        return created_files
