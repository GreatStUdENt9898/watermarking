import os
import hashlib
from pathlib import Path
import cv2
import numpy as np
import csv

def compute_sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def compute_dhash(img_gray, hash_size=8):
    resized = cv2.resize(img_gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    return sum([2 ** i for (i, v) in enumerate(diff.flatten()) if v])

def hamming_distance(h1, h2):
    return bin(h1 ^ h2).count("1")

DATA_DIR = Path("data/standard_datasets")
bsds_dir = DATA_DIR / "BSDS500" / "images"
kodak_dir = DATA_DIR / "Kodak"
usc_dir = DATA_DIR / "USC_SIPI"

all_candidates = []

# 1. BSDS500
for split in ["train", "val", "test"]:
    for p in sorted((bsds_dir / split).glob("*.jpg")):
        all_candidates.append({
            "source": "BSDS500",
            "subset": split,
            "path": p,
            "id": f"bsds_{p.stem}"
        })

# 2. Kodak
for p in sorted(kodak_dir.glob("*.png")):
    all_candidates.append({
        "source": "Kodak",
        "subset": "full",
        "path": p,
        "id": f"kodak_{p.stem}"
    })

# 3. USC-SIPI
for p in sorted(usc_dir.glob("*.tiff")):
    # filter out corrupt/tiny files if any
    if p.stat().st_size > 10000:
        all_candidates.append({
            "source": "USC_SIPI",
            "subset": "misc",
            "path": p,
            "id": f"sipi_{p.stem}"
        })

print(f"Total candidate images found: {len(all_candidates)}")

# Integrity, deduplication, and quality inspection
valid_images = []
seen_sha256 = set()
hashes_list = []
exclusions = []

for item in all_candidates:
    p = item["path"]
    sha = compute_sha256(p)
    if sha in seen_sha256:
        exclusions.append((p.name, "Exact SHA-256 duplicate"))
        continue
    
    # Read image
    img = cv2.imread(str(p))
    if img is None:
        exclusions.append((p.name, "Unreadable image format"))
        continue
    
    h, w = img.shape[:2]
    if h < 64 or w < 64:
        exclusions.append((p.name, f"Resolution too low: {w}x{h}"))
        continue
        
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    dh = compute_dhash(gray)
    
    # Check near-duplicates
    is_near_dup = False
    for other_id, other_dh in hashes_list:
        if hamming_distance(dh, other_dh) <= 2:
            exclusions.append((p.name, f"Near-duplicate of {other_id} (dHash distance <= 2)"))
            is_near_dup = True
            break
            
    if is_near_dup:
        continue
        
    seen_sha256.add(sha)
    hashes_list.append((item["id"], dh))
    
    channels = 1 if len(img.shape) == 2 else img.shape[2]
    item["sha256"] = sha
    item["dhash"] = str(dh)
    item["width"] = w
    item["height"] = h
    item["channels"] = channels
    valid_images.append(item)

print(f"Valid deduplicated images: {len(valid_images)}")
print(f"Exclusions ({len(exclusions)}): {exclusions[:10]}")

# Breakdown by source
from collections import Counter
counts = Counter(x["source"] for x in valid_images)
print("Breakdown by source:", counts)
