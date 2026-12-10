import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.curate_benchmark_500 import valid_images

random.seed(42)

# Group by source
by_source = {"BSDS500": [], "USC_SIPI": [], "Kodak": []}
for img in valid_images:
    by_source[img["source"]].append(img)

# We have:
# Kodak: 24 images
# USC_SIPI: 35 images
# BSDS500: 500 images
# Total: 559 images

# For the primary 500-image multi-dataset benchmark:
# Select all 24 Kodak, all 35 USC_SIPI, and 441 BSDS500 (441 + 35 + 24 = 500)
# Ensure BSDS500 selection is balanced across its splits:
bsds_train = [x for x in by_source["BSDS500"] if x["subset"] == "train"]  # 200
bsds_val = [x for x in by_source["BSDS500"] if x["subset"] == "val"]      # 100
bsds_test = [x for x in by_source["BSDS500"] if x["subset"] == "test"]    # 200

# Proportional sampling: train: 176, val: 89, test: 176 -> 176 + 89 + 176 = 441
random.shuffle(bsds_train)
random.shuffle(bsds_val)
random.shuffle(bsds_test)

selected_bsds = set(
    [x["id"] for x in bsds_train[:176]] +
    [x["id"] for x in bsds_val[:89]] +
    [x["id"] for x in bsds_test[:176]]
)

manifest_rows = []
for item in valid_images:
    is_sel_500 = False
    if item["source"] in ["Kodak", "USC_SIPI"]:
        is_sel_500 = True
    elif item["id"] in selected_bsds:
        is_sel_500 = True
        
    manifest_rows.append({
        "image_id": item["id"],
        "dataset_name": item["source"],
        "subset": item["subset"],
        "filepath": str(item["path"]).replace("\\", "/"),
        "width": item["width"],
        "height": item["height"],
        "channels": item["channels"],
        "sha256": item["sha256"],
        "dhash": item["dhash"],
        "selected_in_core_500": is_sel_500
    })

out_path = Path("data/manifest_watermarking_500.csv")
with open(out_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(manifest_rows[0].keys()))
    writer.writeheader()
    writer.writerows(manifest_rows)

core_500 = [r for r in manifest_rows if r["selected_in_core_500"]]
print(f"Manifest written to {out_path} with {len(manifest_rows)} total rows.")
print(f"Core 500 count: {len(core_500)}")
from collections import Counter
print("Core 500 breakdown:", Counter(r["dataset_name"] for r in core_500))
