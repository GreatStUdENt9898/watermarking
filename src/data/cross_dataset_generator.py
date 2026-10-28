"""
Independent Cross-Dataset Benchmark Generator.
Generates an out-of-distribution forensic test suite for cross-dataset generalization evaluation:
1. Authentic photographic scenes.
2. Spliced composites with feathered alpha blending (CASIA / Columbia paradigm).
3. Copy-Move with affine rotation and scaling (CoMoFoD / COVERAGE paradigm).
4. Object Removal & Diffusion Inpainting via Navier-Stokes and Telea algorithms.
5. Generative AI Inpainting with residual frequency anomalies.

Strictly independent from the training dataset to evaluate zero-shot cross-dataset transferability.
"""
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
import pandas as pd

from src.utils.logger import get_logger

logger = get_logger("cross_dataset_gen")


class CrossDatasetBenchmarkGenerator:
    """Creates an independent multi-technique forensic benchmark dataset."""

    def __init__(self, output_dir: Path, image_size: Tuple[int, int] = (256, 256)):
        self.output_dir = Path(output_dir)
        self.image_size = image_size
        self.img_dir = self.output_dir / "images"
        self.mask_dir = self.output_dir / "masks"

        self.img_dir.mkdir(parents=True, exist_ok=True)
        self.mask_dir.mkdir(parents=True, exist_ok=True)

    def _generate_photographic_scene(self, seed: int) -> np.ndarray:
        """Procedurally renders a rich multi-layer photographic scene with sky, terrain, and structures."""
        np.random.seed(seed)
        h, w = self.image_size

        # Multi-frequency base landscape
        y, x = np.mgrid[0:h, 0:w]
        # Sky gradient
        sky_r = 135 + 80 * (y / h) + np.sin(x / 30.0 + seed) * 15
        sky_g = 180 + 50 * (y / h) + np.cos(y / 40.0 + seed) * 10
        sky_b = 235 - 30 * (y / h)
        sky = np.stack([sky_r, sky_g, sky_b], axis=-1)

        # Terrain hills
        hill1_y = int(h * 0.55) + (np.sin(x[0] / 25.0 + seed) * 30).astype(int)
        hill2_y = int(h * 0.70) + (np.cos(x[0] / 35.0 + seed * 2) * 25).astype(int)

        img = sky.copy()
        for col in range(w):
            h1 = max(0, min(h, hill1_y[col]))
            img[h1:, col] = [45 + (seed % 30), 120 + (seed % 40), 50 + (seed % 20)]
            h2 = max(0, min(h, hill2_y[col]))
            img[h2:, col] = [35 + (seed % 20), 85 + (seed % 30), 30 + (seed % 15)]

        # Add architectural element / building for realistic forensic edge contrast
        bx = (seed * 37) % (w - 70) + 10
        by = int(h * 0.40) + ((seed * 19) % 40)
        bw = 50 + (seed % 25)
        bh = 60 + (seed % 30)
        cv2.rectangle(img, (bx, by), (bx + bw, by + bh), (180 + seed % 40, 160 + seed % 30, 140 + seed % 20), -1)

        # Windows
        for wx in range(bx + 8, bx + bw - 10, 16):
            for wy in range(by + 10, by + bh - 15, 20):
                cv2.rectangle(img, (wx, wy), (wx + 8, wy + 12), (50, 60, 80), -1)

        # Add Gaussian photographic sensor grain
        noise = np.random.normal(0, 4.0, (h, w, 3))
        img = np.clip(img + noise, 0, 255).astype(np.uint8)
        return img

    def build_cross_dataset(self) -> pd.DataFrame:
        """Builds all 20 independent cross-dataset samples and compiles the manifest."""
        samples = []
        h, w = self.image_size

        # 1. Authentic Photographic Samples (4 samples)
        for i in range(1, 5):
            sid = f"cross_auth_{i:03d}"
            img = self._generate_photographic_scene(seed=1000 + i)
            img_path = self.img_dir / f"{sid}.png"
            cv2.imwrite(str(img_path), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))

            samples.append({
                "sample_id": sid,
                "image_path": str(img_path),
                "mask_path": "",
                "class_label": "authentic",
                "manipulation_type": "authentic",
                "dataset_source": "independent_cross_eval",
                "source_group_id": sid,
                "tamper_ratio": 0.0,
                "validation_status": "VALID",
                "split": "test_cross",
            })

        # 2. Spliced Composites with Feathered Boundary Blending (4 samples)
        for i in range(1, 5):
            sid = f"cross_splice_{i:03d}"
            host = self._generate_photographic_scene(seed=2000 + i)
            donor = self._generate_photographic_scene(seed=7000 + i)

            mask = np.zeros((h, w), dtype=np.uint8)
            # Irregular spliced polygonal region scaled to (h, w)
            pts = np.array([
                [int(w * 0.22 + i * 4), int(h * 0.28 + i * 2)],
                [int(w * 0.54 + i * 3), int(h * 0.26 + i * 2)],
                [int(w * 0.62 + i * 2), int(h * 0.56 + i * 2)],
                [int(w * 0.36 + i * 2), int(h * 0.62 + i * 3)],
                [int(w * 0.18 + i * 3), int(h * 0.46 + i * 2)],
            ], np.int32)
            cv2.fillPoly(mask, [pts], 255)

            # Soft feathered blending for realistic splicing seams
            mask_blur = cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (7, 7), 2.0)
            mask_3d = np.repeat(mask_blur[:, :, np.newaxis], 3, axis=2)

            tampered = (donor.astype(np.float32) * mask_3d + host.astype(np.float32) * (1.0 - mask_3d)).astype(np.uint8)

            img_path = self.img_dir / f"{sid}.png"
            mask_path = self.mask_dir / f"{sid}.png"
            cv2.imwrite(str(img_path), cv2.cvtColor(tampered, cv2.COLOR_RGB2BGR))
            cv2.imwrite(str(mask_path), mask)

            tamper_ratio = float((mask > 0).sum()) / (h * w)
            samples.append({
                "sample_id": sid,
                "image_path": str(img_path),
                "mask_path": str(mask_path),
                "class_label": "tampered",
                "manipulation_type": "splicing",
                "dataset_source": "independent_cross_eval",
                "source_group_id": sid,
                "tamper_ratio": round(tamper_ratio, 5),
                "validation_status": "VALID",
                "split": "test_cross",
            })

        # 3. Copy-Move with Affine Rotation and Scaling (4 samples)
        for i in range(1, 5):
            sid = f"cross_cm_{i:03d}"
            base = self._generate_photographic_scene(seed=3000 + i)
            mask = np.zeros((h, w), dtype=np.uint8)

            # Source patch scaled to image dimensions
            sw_p, sh_p = max(16, int(w * 0.20)), max(16, int(h * 0.20))
            sx, sy = int(w * 0.12 + i * 3), int(h * 0.15 + i * 3)
            patch = base[sy : sy + sh_p, sx : sx + sw_p].copy()

            # Apply affine transform: rotate 35 degrees + scale 1.1x
            center = (sw_p // 2, sh_p // 2)
            angle = 35.0 + i * 10.0
            scale = 1.05 + i * 0.05
            M = cv2.getRotationMatrix2D(center, angle, scale)
            warped_patch = cv2.warpAffine(patch, M, (sw_p, sh_p), borderMode=cv2.BORDER_REFLECT)

            # Destination scaled within bounds
            dx = min(w - sw_p - 1, int(w * 0.55 + i * 3))
            dy = min(h - sh_p - 1, int(h * 0.50 + i * 3))
            tampered = base.copy()
            tampered[dy : dy + sh_p, dx : dx + sw_p] = warped_patch
            mask[dy : dy + sh_p, dx : dx + sw_p] = 255

            img_path = self.img_dir / f"{sid}.png"
            mask_path = self.mask_dir / f"{sid}.png"
            cv2.imwrite(str(img_path), cv2.cvtColor(tampered, cv2.COLOR_RGB2BGR))
            cv2.imwrite(str(mask_path), mask)

            tamper_ratio = float((mask > 0).sum()) / (h * w)
            samples.append({
                "sample_id": sid,
                "image_path": str(img_path),
                "mask_path": str(mask_path),
                "class_label": "tampered",
                "manipulation_type": "copy-move",
                "dataset_source": "independent_cross_eval",
                "source_group_id": sid,
                "tamper_ratio": round(tamper_ratio, 5),
                "validation_status": "VALID",
                "split": "test_cross",
            })

        # 4. Object Removal & Diffusion Inpainting (4 samples)
        for i in range(1, 5):
            sid = f"cross_inpaint_{i:03d}"
            base = self._generate_photographic_scene(seed=4000 + i)
            inpaint_mask = np.zeros((h, w), dtype=np.uint8)

            # Define object to be removed scaled to dimensions
            ox, oy = int(w * 0.35 + i * 5), int(h * 0.45 + i * 4)
            rad = int(min(h, w) * 0.08 + i * 2)
            cv2.circle(inpaint_mask, (ox, oy), rad, 255, -1)

            # Inpaint using Navier-Stokes (i%2==0) or Telea (i%2==1)
            flag = cv2.INPAINT_NS if i % 2 == 0 else cv2.INPAINT_TELEA
            inpainted = cv2.inpaint(base, inpaint_mask, inpaintRadius=5, flags=flag)

            img_path = self.img_dir / f"{sid}.png"
            mask_path = self.mask_dir / f"{sid}.png"
            cv2.imwrite(str(img_path), cv2.cvtColor(inpainted, cv2.COLOR_RGB2BGR))
            cv2.imwrite(str(mask_path), inpaint_mask)

            tamper_ratio = float((inpaint_mask > 0).sum()) / (h * w)
            samples.append({
                "sample_id": sid,
                "image_path": str(img_path),
                "mask_path": str(mask_path),
                "class_label": "tampered",
                "manipulation_type": "inpainting",
                "dataset_source": "independent_cross_eval",
                "source_group_id": sid,
                "tamper_ratio": round(tamper_ratio, 5),
                "validation_status": "VALID",
                "split": "test_cross",
            })

        # 5. Generative AI Inpainting / Content Replacement (4 samples)
        for i in range(1, 5):
            sid = f"cross_genai_{i:03d}"
            base = self._generate_photographic_scene(seed=5000 + i)
            gen_mask = np.zeros((h, w), dtype=np.uint8)

            # Bounding box for generative fill scaled within dimensions
            gw_box, gh_box = max(16, int(w * 0.20)), max(16, int(h * 0.20))
            gx = min(w - gw_box - 1, int(w * 0.45 + i * 4))
            gy = min(h - gh_box - 1, int(h * 0.30 + i * 4))
            gen_mask[gy : gy + gh_box, gx : gx + gw_box] = 255

            # Synthesize generative patch with high-frequency frequency discrepancy
            np.random.seed(9000 + i)
            gen_patch = np.zeros((gh_box, gw_box, 3), dtype=np.float32)
            gy_coords, gx_coords = np.mgrid[0:gh_box, 0:gw_box]
            gen_patch[:, :, 0] = np.sin(gx_coords / 4.0) * 80 + 120
            gen_patch[:, :, 1] = np.cos(gy_coords / 5.0) * 70 + 130
            gen_patch[:, :, 2] = np.sin((gx_coords + gy_coords) / 6.0) * 60 + 140
            gen_patch += np.random.normal(0, 10.0, gen_patch.shape)
            gen_patch = np.clip(gen_patch, 0, 255).astype(np.uint8)

            tampered = base.copy()
            tampered[gy : gy + gh_box, gx : gx + gw_box] = gen_patch

            img_path = self.img_dir / f"{sid}.png"
            mask_path = self.mask_dir / f"{sid}.png"
            cv2.imwrite(str(img_path), cv2.cvtColor(tampered, cv2.COLOR_RGB2BGR))
            cv2.imwrite(str(mask_path), gen_mask)

            tamper_ratio = float((gen_mask > 0).sum()) / (h * w)
            samples.append({
                "sample_id": sid,
                "image_path": str(img_path),
                "mask_path": str(mask_path),
                "class_label": "tampered",
                "manipulation_type": "generative_inpaint",
                "dataset_source": "independent_cross_eval",
                "source_group_id": sid,
                "tamper_ratio": round(tamper_ratio, 5),
                "validation_status": "VALID",
                "split": "test_cross",
            })

        df = pd.DataFrame(samples)
        logger.info(f"Built independent cross-dataset benchmark suite: {len(df)} samples across 5 manipulation families.")
        return df


def generate_cross_dataset(output_root: Path = Path("data/raw/cross_eval_dataset")) -> Tuple[Path, pd.DataFrame]:
    """Generates cross-dataset files and compiles the manifest."""
    generator = CrossDatasetBenchmarkGenerator(output_dir=output_root)
    df = generator.build_cross_dataset()

    manifest_p = Path("data/processed/cross_dataset_manifest.csv")
    manifest_p.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(manifest_p, index=False)
    logger.info(f"Saved cross-dataset manifest to {manifest_p}")
    return manifest_p, df


if __name__ == "__main__":
    generate_cross_dataset()
