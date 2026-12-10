import csv
import sys
from pathlib import Path
import cv2
import numpy as np

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.security.crypto import KeyManager, CryptoSigner, compute_image_sha256
from src.security.payload import AuthenticationPayload
from src.security.watermark.dct import DCTWatermarker
from src.security.watermark.base import bytes_to_bits

# Load manifest
manifest_path = ROOT_DIR / "data/manifest_watermarking_500.csv"
images = []
with open(manifest_path, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for r in reader:
        if r.get("selected_in_core_500", "").lower() in ["true", "1"]:
            images.append(r)

priv_k, pub_k = KeyManager.generate_keypair()
wm = DCTWatermarker(delta=18.0)

failed_images = []
for idx, meta in enumerate(images):
    img_path = ROOT_DIR / meta["filepath"]
    img = cv2.imread(str(img_path))
    if len(img.shape) == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    elif img.shape[2] == 1:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)

    h, w = img.shape[:2]
    pl = CryptoSigner.sign_payload(AuthenticationPayload(image_id=meta["image_id"], integrity_hash=compute_image_sha256(img), creator_id="diag", version=2, image_width=w, image_height=h), priv_k)
    w_img, st = wm.embed(img, pl)
    rec, ext_st = wm.extract(w_img)

    if not ext_st["extraction_success"]:
        failed_images.append({
            "idx": idx,
            "id": meta["image_id"],
            "dataset": meta["dataset_name"],
            "dims": f"{w}x{h}",
            "closed_loop": st["verified_closed_loop"],
            "attempts": st["attempts"],
            "final_delta": st["final_delta"],
            "psnr": st["psnr_db"],
            "ssim": st["ssim"],
            "magic_found": ext_st["magic_found"],
            "crc_verified": ext_st["crc_verified"]
        })

print(f"Total clean baseline failures: {len(failed_images)} / {len(images)}")
for f in failed_images:
    print(f)
