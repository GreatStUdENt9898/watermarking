"""
Forensic mask visualization and verification overlay module.
Generates side-by-side inspection plates with highlighted tamper boundaries.
"""
from pathlib import Path
from typing import Optional, Tuple, Union

import cv2
import numpy as np
from PIL import Image

from src.utils.logger import get_logger

logger = get_logger("dataset_visualization")


class ForensicVisualizer:
    """Renders forensic overlay maps and side-by-side comparison panels."""

    @staticmethod
    def create_overlay(
        image_rgb: np.ndarray,
        binary_mask: np.ndarray,
        color: Tuple[int, int, int] = (255, 50, 50),  # Red tint for tampered region
        alpha: float = 0.45,
        contour_thickness: int = 2,
    ) -> np.ndarray:
        """Overlays binary tamper mask onto RGB image with translucent color tint and sharp contours."""
        h, w = image_rgb.shape[:2]
        # Ensure mask is 2D binary uint8 {0, 1}
        if len(binary_mask.shape) == 3:
            binary_mask = cv2.cvtColor(binary_mask, cv2.COLOR_RGB2GRAY)
        mask_binary = (binary_mask > 0).astype(np.uint8)

        # Vectorized alpha blend where mask == 1
        overlay = image_rgb.copy().astype(np.float32)
        mask_3d = np.expand_dims(mask_binary, axis=-1).astype(np.float32)
        color_arr = np.array(color, dtype=np.float32).reshape(1, 1, 3)

        overlay = overlay * (1.0 - alpha * mask_3d) + color_arr * (alpha * mask_3d)
        overlay = np.clip(overlay, 0, 255).astype(np.uint8)

        # Find and draw sharp outer contours along tamper boundary
        if np.any(mask_binary > 0):
            contours, _ = cv2.findContours(
                mask_binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            cv2.drawContours(overlay, contours, -1, (255, 255, 0), contour_thickness)  # Yellow border

        return overlay

    @classmethod
    def create_inspection_panel(
        cls,
        image_path: Union[str, Path],
        mask_path: Optional[Union[str, Path]] = None,
        title: str = "",
        save_path: Optional[Union[str, Path]] = None,
    ) -> np.ndarray:
        """Builds a horizontal comparison plate: [Image] | [Binary Mask] | [Overlay]."""
        image_path = Path(image_path)
        img_bgr = cv2.imread(str(image_path))
        if img_bgr is None:
            raise ValueError(f"Could not read image at: {image_path}")
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        h, w = img_rgb.shape[:2]

        if mask_path and Path(mask_path).exists():
            mask_gray = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
            if mask_gray is None or mask_gray.shape[:2] != (h, w):
                mask_gray = np.zeros((h, w), dtype=np.uint8)
        else:
            mask_gray = np.zeros((h, w), dtype=np.uint8)

        # Binary mask rendered in RGB (0=black, 255=white)
        mask_vis = (mask_gray > 0).astype(np.uint8) * 255
        mask_rgb = cv2.cvtColor(mask_vis, cv2.COLOR_GRAY2RGB)

        # Create overlay
        overlay_rgb = cls.create_overlay(img_rgb, mask_vis)

        # Annotate panels with titles
        def put_text(img: np.ndarray, text: str) -> np.ndarray:
            annotated = img.copy()
            cv2.rectangle(annotated, (0, 0), (w, 35), (20, 20, 20), -1)
            cv2.putText(
                annotated,
                text,
                (10, 24),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )
            return annotated

        panel_img = put_text(img_rgb, f"Input Image ({w}x{h})")
        panel_mask = put_text(mask_rgb, f"Ground Truth Mask ({int(np.sum(mask_gray>0))} px)")
        panel_overlay = put_text(overlay_rgb, "Forensic Overlay (Tamper Highlight)")

        # Stack horizontally
        panel = np.hstack([panel_img, panel_mask, panel_overlay])

        if save_path:
            save_path = Path(save_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(save_path), cv2.cvtColor(panel, cv2.COLOR_RGB2BGR))
            logger.info(f"Saved inspection panel to {save_path}")

        return panel
