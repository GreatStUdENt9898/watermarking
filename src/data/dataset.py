"""
PyTorch Dataset module for digital image tampering localization.
Loads validated image-mask pairs from manifest and applies synchronized transformations.
"""
from pathlib import Path
from typing import Callable, Dict, Optional, Tuple, Union

import cv2
import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset

from src.data.manifest import ManifestManager
from src.data.transforms import ForensicTransform
from src.data.validators import ValidationStatus
from src.utils.logger import get_logger

logger = get_logger("forensic_dataset")


class ForensicTamperDataset(Dataset):
    """PyTorch Dataset loading validated image and ground-truth mask pairs."""

    def __init__(
        self,
        manifest: Union[pd.DataFrame, str, Path],
        split: Optional[str] = None,
        transform: Optional[Callable] = None,
        target_size: Tuple[int, int] = (256, 256),
        is_training: bool = False,
    ):
        if isinstance(manifest, (str, Path)):
            self.df = ManifestManager.load_manifest(Path(manifest))
        else:
            self.df = manifest.copy()

        # Strict validation: Filter to VALID samples eligible for supervised localization
        self.df = ManifestManager.get_supervised_training_set(self.df)

        # Filter by split if specified
        if split is not None:
            self.df = self.df[self.df["split"] == split].reset_index(drop=True)
        else:
            self.df = self.df.reset_index(drop=True)

        self.transform = transform or ForensicTransform(
            target_size=target_size, is_training=is_training
        )

        logger.info(
            f"Initialized ForensicTamperDataset (split='{split}'): {len(self.df)} valid samples."
        )

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor, Dict]:
        row = self.df.iloc[idx]
        img_path = Path(row["image_path"])
        mask_path = Path(row["mask_path"]) if pd.notna(row["mask_path"]) and row["mask_path"] != "" else None

        # Load RGB image
        img_bgr = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
        if img_bgr is None:
            raise RuntimeError(f"Failed to read image at runtime: {img_path}")
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

        # Load Mask
        mask_gray = None
        if mask_path and mask_path.exists():
            mask_gray = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)

        # Apply synchronized transform
        image_tensor, mask_tensor = self.transform(img_rgb, mask_gray)

        metadata = {
            "sample_id": row["sample_id"],
            "image_path": str(img_path),
            "class_label": row["class_label"],
            "manipulation_type": row["manipulation_type"],
            "dataset_source": row["dataset_source"],
            "source_group_id": row["source_group_id"],
            "split": row.get("split", "unassigned"),
        }

        return image_tensor, mask_tensor, metadata
