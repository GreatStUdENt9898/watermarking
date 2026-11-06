import sys
from pathlib import Path
sys.path.insert(0, str(Path(".").resolve()))

from src.data.dataset import ForensicTamperDataset
from src.web.config import MANIFEST_PATH

for split in ["train", "val", "test"]:
    ds = ForensicTamperDataset(manifest=MANIFEST_PATH, split=split)
    print(f"=== Split {split}: {len(ds)} samples ===")
    for i in range(len(ds)):
        img, mask, meta = ds[i]
        tamper_sum = mask.sum().item()
        print(f"  [{i}] {meta['sample_id']}: label={meta['class_label']}, type={meta['manipulation_type']}, mask_pixels={tamper_sum:.0f}, img_shape={list(img.shape)}, mask_shape={list(mask.shape)}")
