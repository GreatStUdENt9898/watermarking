import json
import csv
import io
from pathlib import Path
from typing import Dict, Any, List, Tuple
import numpy as np
from PIL import Image
import cv2
import scipy.stats as stats

import sys
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.security.crypto import KeyManager, CryptoSigner, compute_image_sha256
from src.security.payload import AuthenticationPayload
from src.security.watermark.dct import DCTWatermarker
from src.security.verifier import CryptographicVerifier, SignatureStatus, IntegrityStatus
from src.security.watermark.benchmarking import compute_raw_channel_ber
from src.security.watermark.base import bytes_to_bits

def clopper_pearson_ci(k: int, n: int, alpha: float = 0.05) -> Tuple[float, float]:
    if n == 0: return 0.0, 0.0
    if k == 0: lower = 0.0; upper = 1.0 - (alpha / 2.0) ** (1.0 / n)
    elif k == n: lower = (alpha / 2.0) ** (1.0 / n); upper = 1.0
    else:
        lower = float(stats.beta.ppf(alpha / 2.0, k, n - k + 1))
        upper = float(stats.beta.ppf(1.0 - alpha / 2.0, k + 1, n - k))
    return lower, upper

def apply_jpeg(img_bgr, quality):
    pil_img = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    buf = io.BytesIO()
    pil_img.save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    return cv2.cvtColor(np.array(Image.open(buf)), cv2.COLOR_RGB2BGR)

def apply_gaussian_noise(img_bgr, std, seed=42):
    rng = np.random.RandomState(seed)
    noise = rng.normal(0, std, img_bgr.shape)
    return np.clip(img_bgr.astype(np.float64) + noise, 0, 255).astype(np.uint8)

def apply_gaussian_blur(img_bgr, ksize=3, sigma=0.8):
    return cv2.GaussianBlur(img_bgr, (ksize, ksize), sigma)

def apply_resize_down_up(img_bgr, scale=0.9):
    h, w = img_bgr.shape[:2]
    mid_w = max(8, int(round(w * scale)))
    mid_h = max(8, int(round(h * scale)))
    down = cv2.resize(img_bgr, (mid_w, mid_h), interpolation=cv2.INTER_LINEAR)
    return cv2.resize(down, (w, h), interpolation=cv2.INTER_LINEAR)

def apply_brightness(img_bgr, shift=25):
    return np.clip(img_bgr.astype(np.int32) + shift, 0, 255).astype(np.uint8)

def apply_contrast(img_bgr, factor=1.2):
    return np.clip(128.0 + factor * (img_bgr.astype(np.float32) - 128.0), 0, 255).astype(np.uint8)

def run():
    manifest_path = ROOT_DIR / "data" / "manifest_watermarking_500.csv"
    with open(manifest_path, "r", encoding="utf-8") as f:
        images = [r for r in csv.DictReader(f) if r.get("selected_in_core_500", "").lower() in ["true", "1"]]

    priv_k, pub_k = KeyManager.generate_keypair()
    wm = DCTWatermarker(delta=18.0)
    verifier = CryptographicVerifier(watermarker=wm)

    conditions_list = [
        ("Clean Baseline", lambda im: im),
        ("JPEG Q95", lambda im: apply_jpeg(im, 95)),
        ("JPEG Q85", lambda im: apply_jpeg(im, 85)),
        ("JPEG Q70", lambda im: apply_jpeg(im, 70)),
        ("JPEG Q50", lambda im: apply_jpeg(im, 50)),
        ("Gaussian noise SD 2", lambda im: apply_gaussian_noise(im, 2.0, seed=42)),
        ("Gaussian noise SD 5", lambda im: apply_gaussian_noise(im, 5.0, seed=42)),
        ("Gaussian blur 3 \u00d7 3", lambda im: apply_gaussian_blur(im, 3, 0.8)),
        ("Resize down-up 0.9\u00d7", lambda im: apply_resize_down_up(im, 0.9)),
        ("Brightness +25", lambda im: apply_brightness(im, 25)),
        ("Contrast 1.2\u00d7", lambda im: apply_contrast(im, 1.2)),
    ]

    records = []
    print("Evaluating 500 images for dataset-wise breakdown...")
    for idx, meta in enumerate(images):
        img_path = ROOT_DIR / meta["filepath"]
        img = cv2.imread(str(img_path))
        if len(img.shape) == 2 or img.shape[2] == 1:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        h, w = img.shape[:2]
        orig_hash = compute_image_sha256(img)

        pl = CryptoSigner.sign_payload(AuthenticationPayload(
            image_id=meta["image_id"], integrity_hash=orig_hash, creator_id="bench",
            version=2, image_width=w, image_height=h
        ), priv_k)

        raw_bytes = pl.to_binary()
        orig_bits = bytes_to_bits(raw_bytes)

        w_img, _ = wm.embed(img, pl)
        c_hash = compute_image_sha256(w_img)

        for cond_name, fn in conditions_list:
            att = fn(w_img)
            rec_b, ext_s = wm.extract(att)
            ext_ok = ext_s.get("extraction_success", False)
            raw_bits = ext_s.get("raw_bits", np.array([], dtype=np.uint8))
            raw_ber = compute_raw_channel_ber(orig_bits, raw_bits)
            v_res = verifier.verify(att, pub_k, reference_hash=c_hash)
            sig_ok = (v_res.signature_status == SignatureStatus.VALID)
            hash_ok = (v_res.integrity_status == IntegrityStatus.VERIFIED_MATCH)

            records.append({
                "dataset": meta["dataset_name"],
                "condition": cond_name,
                "raw_ber": raw_ber,
                "ext_ok": ext_ok,
                "sig_ok": sig_ok,
                "hash_ok": hash_ok
            })

    # Aggregate by (dataset, condition) and by condition (combined)
    summary = []
    datasets = ["BSDS500", "USC_SIPI", "Kodak", "Combined"]

    for cond_name, _ in conditions_list:
        for ds in datasets:
            if ds == "Combined":
                sub = [r for r in records if r["condition"] == cond_name]
            else:
                sub = [r for r in records if r["condition"] == cond_name and r["dataset"] == ds]

            n = len(sub)
            ext_c = sum(r["ext_ok"] for r in sub)
            sig_c = sum(r["sig_ok"] for r in sub)
            hash_c = sum(r["hash_ok"] for r in sub)
            raw_bers = [r["raw_ber"] for r in sub]

            ext_rate = (ext_c / n) * 100.0 if n > 0 else 0.0
            sig_rate = (sig_c / n) * 100.0 if n > 0 else 0.0
            hash_rate = (hash_c / n) * 100.0 if n > 0 else 0.0

            low, high = clopper_pearson_ci(ext_c, n)

            summary.append({
                "condition": cond_name,
                "dataset": ds,
                "n": n,
                "raw_ber_mean": round(float(np.mean(raw_bers)), 4),
                "raw_ber_std": round(float(np.std(raw_bers, ddof=1)), 4) if n > 1 else 0.0,
                "ext_success_count": ext_c,
                "ext_failed_count": n - ext_c,
                "ext_recovery_rate_pct": round(ext_rate, 2),
                "ext_ci_95_low": round(low * 100.0, 2),
                "ext_ci_95_high": round(high * 100.0, 2),
                "sig_valid_count": sig_c,
                "sig_rate_pct": round(sig_rate, 2),
                "hash_match_count": hash_c,
                "hash_rate_pct": round(hash_rate, 2)
            })

    out_csv = ROOT_DIR / "evaluation_results" / "watermarking_dataset_wise_breakdown.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)
    print(f"Saved dataset-wise condition breakdown to {out_csv}")

    out_json = ROOT_DIR / "evaluation_results" / "watermarking_dataset_wise_breakdown.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"Saved dataset-wise condition breakdown to {out_json}")

if __name__ == "__main__":
    run()
