import os
import sys
import time
import math
import json
import csv
import io
from pathlib import Path
from typing import Dict, Any, List, Tuple
import numpy as np
from PIL import Image
import cv2
import scipy.stats as stats

# Workspace root
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.security.crypto import KeyManager, CryptoSigner, compute_image_sha256
from src.security.payload import AuthenticationPayload
from src.security.watermark.dct import DCTWatermarker
from src.security.verifier import CryptographicVerifier, SignatureStatus, IntegrityStatus
from src.security.watermark.benchmarking import compute_bit_error_rate, compute_raw_channel_ber
from src.security.watermark.base import bytes_to_bits, bits_to_bytes

# Exact Clopper-Pearson 95% Confidence Interval
def clopper_pearson_ci(k: int, n: int, alpha: float = 0.05) -> Tuple[float, float]:
    """Calculates exact two-sided Clopper-Pearson binomial confidence interval."""
    if n == 0:
        return 0.0, 0.0
    if k == 0:
        lower = 0.0
        upper = 1.0 - (alpha / 2.0) ** (1.0 / n)
    elif k == n:
        lower = (alpha / 2.0) ** (1.0 / n)
        upper = 1.0
    else:
        lower = float(stats.beta.ppf(alpha / 2.0, k, n - k + 1))
        upper = float(stats.beta.ppf(1.0 - alpha / 2.0, k + 1, n - k))
    return lower, upper

def normal_ci(mean: float, std: float, n: int) -> Tuple[float, float]:
    """Calculates 95% confidence interval for normal mean."""
    if n <= 1:
        return mean, mean
    margin = 1.96 * (std / math.sqrt(n))
    return mean - margin, mean + margin

# Benign transformation operators
def apply_jpeg(img_bgr: np.ndarray, quality: int) -> np.ndarray:
    pil_img = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    buf = io.BytesIO()
    pil_img.save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    decomp = Image.open(buf)
    return cv2.cvtColor(np.array(decomp), cv2.COLOR_RGB2BGR)

def apply_gaussian_noise(img_bgr: np.ndarray, std: float, seed: int = 42) -> np.ndarray:
    rng = np.random.RandomState(seed)
    noise = rng.normal(0, std, img_bgr.shape)
    return np.clip(img_bgr.astype(np.float64) + noise, 0, 255).astype(np.uint8)

def apply_gaussian_blur(img_bgr: np.ndarray, ksize: int = 3, sigma: float = 0.8) -> np.ndarray:
    return cv2.GaussianBlur(img_bgr, (ksize, ksize), sigma)

def apply_resize_down_up(img_bgr: np.ndarray, scale: float = 0.9) -> np.ndarray:
    h, w = img_bgr.shape[:2]
    mid_w = max(8, int(round(w * scale)))
    mid_h = max(8, int(round(h * scale)))
    down = cv2.resize(img_bgr, (mid_w, mid_h), interpolation=cv2.INTER_LINEAR)
    restored = cv2.resize(down, (w, h), interpolation=cv2.INTER_LINEAR)
    return restored

def apply_brightness(img_bgr: np.ndarray, shift: int = 25) -> np.ndarray:
    return np.clip(img_bgr.astype(np.int32) + shift, 0, 255).astype(np.uint8)

def apply_contrast(img_bgr: np.ndarray, factor: float = 1.2) -> np.ndarray:
    return np.clip(128.0 + factor * (img_bgr.astype(np.float32) - 128.0), 0, 255).astype(np.uint8)

def run_reproduced_evaluation():
    manifest_path = ROOT_DIR / "data" / "manifest_watermarking_500.csv"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")

    images_to_test = []
    with open(manifest_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("selected_in_core_500", "").lower() in ["true", "1"]:
                images_to_test.append(row)

    print(f"Loaded {len(images_to_test)} images for verified watermarking evaluation.")
    assert len(images_to_test) == 500, f"Expected 500 images, got {len(images_to_test)}"

    priv_key, pub_key = KeyManager.generate_keypair()
    dct_wm = DCTWatermarker(delta=18.0)
    verifier = CryptographicVerifier(watermarker=dct_wm)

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

    imperceptibility_records = []
    timing_records = []
    condition_records = []

    print(f"Beginning verified evaluation across 500 images and 11 conditions (5,500 trials)...")
    t_start_total = time.perf_counter()

    for idx, meta in enumerate(images_to_test):
        if (idx + 1) % 50 == 0 or idx == 0:
            print(f"  Processing image {idx + 1}/500: {meta['image_id']} ({meta['dataset_name']})...")

        img_path = ROOT_DIR / meta["filepath"]
        img = cv2.imread(str(img_path))
        if img is None:
            raise ValueError(f"Failed to load image: {img_path}")
        if len(img.shape) == 2 or img.shape[2] == 1:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)

        h, w = img.shape[:2]
        orig_hash = compute_image_sha256(img)

        # 1. Payload Creation & Signing
        t_sign_0 = time.perf_counter()
        payload = AuthenticationPayload(
            image_id=meta["image_id"],
            integrity_hash=orig_hash,
            creator_id="author_team21",
            version=2,
            image_width=w,
            image_height=h
        )
        signed_pl = CryptoSigner.sign_payload(payload, priv_key)
        t_sign_ms = (time.perf_counter() - t_sign_0) * 1000.0

        raw_payload_bytes = signed_pl.to_binary()
        orig_payload_bits = bytes_to_bits(raw_payload_bytes)
        payload_bits_len = len(orig_payload_bits)
        capacity_bits = dct_wm.get_capacity_bits((h, w))

        # 2. Embedding
        t_embed_0 = time.perf_counter()
        watermarked_img, embed_stats = dct_wm.embed(img, signed_pl)
        t_embed_ms = (time.perf_counter() - t_embed_0) * 1000.0

        container_hash = compute_image_sha256(watermarked_img)
        signed_pl.container_hash = container_hash

        psnr_val = embed_stats["psnr_db"]
        ssim_val = embed_stats["ssim"]

        imperceptibility_records.append({
            "image_id": meta["image_id"],
            "dataset_name": meta["dataset_name"],
            "width": w,
            "height": h,
            "psnr_db": psnr_val,
            "ssim": ssim_val,
            "payload_bits": payload_bits_len,
            "capacity_bits": capacity_bits,
            "repetition_factor": embed_stats.get("repetition_factor", 1),
            "embed_time_ms": t_embed_ms
        })

        # 3. Clean Extraction Timing
        t_ext_0 = time.perf_counter()
        rec_bytes_clean, ext_stats_clean = dct_wm.extract(watermarked_img)
        t_ext_ms = (time.perf_counter() - t_ext_0) * 1000.0

        timing_records.append({
            "image_id": meta["image_id"],
            "dataset_name": meta["dataset_name"],
            "embed_time_ms": t_embed_ms,
            "extract_time_ms": t_ext_ms,
            "sign_time_ms": t_sign_ms
        })

        # 4. Robustness & Benign Transformations (11 Conditions)
        for cond_name, trans_fn in conditions_list:
            attacked = trans_fn(watermarked_img)
            rec_b, ext_s = dct_wm.extract(attacked)
            ext_ok = ext_s.get("extraction_success", False)
            raw_bits = ext_s.get("raw_bits", np.array([], dtype=np.uint8))

            # Raw channel BER: bit flips in transform domain
            raw_ber = compute_raw_channel_ber(orig_payload_bits, raw_bits)
            
            # Decoded BER (1.0 on failure, 0.0 on success) for exact comparison
            decoded_ber, _ = compute_bit_error_rate(raw_payload_bytes, rec_b)

            v_res = verifier.verify(attacked, pub_key, reference_hash=container_hash)
            sig_ok = (v_res.signature_status == SignatureStatus.VALID)
            hash_ok = (v_res.integrity_status == IntegrityStatus.VERIFIED_MATCH)

            condition_records.append({
                "image_id": meta["image_id"],
                "dataset_name": meta["dataset_name"],
                "condition": cond_name,
                "raw_channel_ber": raw_ber,
                "decoded_ber": decoded_ber,
                "extraction_success": ext_ok,
                "signature_valid": sig_ok,
                "hash_match": hash_ok,
            })

    t_total_elapsed = time.perf_counter() - t_start_total
    print(f"Completed 5,500 verified trials in {t_total_elapsed:.2f} seconds.")

    # Aggregate condition results
    cond_summary = []
    unique_n = len(images_to_test)

    for cond_name, _ in conditions_list:
        c_recs = [r for r in condition_records if r["condition"] == cond_name]
        raw_bers = [r["raw_channel_ber"] for r in c_recs]
        dec_bers = [r["decoded_ber"] for r in c_recs]
        ext_successes = [r["extraction_success"] for r in c_recs]
        sig_valids = [r["signature_valid"] for r in c_recs]
        hash_matches = [r["hash_match"] for r in c_recs]

        ext_count = sum(ext_successes)
        sig_count = sum(sig_valids)
        hash_count = sum(hash_matches)

        ext_rate = (ext_count / unique_n) * 100.0
        sig_rate = (sig_count / unique_n) * 100.0
        hash_rate = (hash_count / unique_n) * 100.0

        ext_ci_low, ext_ci_high = clopper_pearson_ci(ext_count, unique_n)
        sig_ci_low, sig_ci_high = clopper_pearson_ci(sig_count, unique_n)

        cond_summary.append({
            "condition": cond_name,
            "unique_n": unique_n,
            "completed_trials": len(c_recs),
            "raw_ber_mean": round(float(np.mean(raw_bers)), 4),
            "raw_ber_std": round(float(np.std(raw_bers, ddof=1)), 4),
            "decoded_ber_mean": round(float(np.mean(dec_bers)), 4),
            "decoded_ber_std": round(float(np.std(dec_bers, ddof=1)), 4),
            "ext_success_count": ext_count,
            "ext_recovery_rate_pct": round(ext_rate, 2),
            "ext_ci_95_low": round(ext_ci_low * 100.0, 2),
            "ext_ci_95_high": round(ext_ci_high * 100.0, 2),
            "sig_valid_count": sig_count,
            "sig_verification_rate_pct": round(sig_rate, 2),
            "sig_ci_95_low": round(sig_ci_low * 100.0, 2),
            "sig_ci_95_high": round(sig_ci_high * 100.0, 2),
            "hash_match_count": hash_count,
            "hash_match_rate_pct": round(hash_rate, 2),
        })

    # Save to CSV
    out_dir = ROOT_DIR / "evaluation_results"
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "reproduced_watermarking_500_conditions.csv"

    fieldnames = [
        "condition", "unique_n", "completed_trials",
        "raw_ber_mean", "raw_ber_std", "decoded_ber_mean", "decoded_ber_std",
        "ext_success_count", "ext_recovery_rate_pct", "ext_ci_95_low", "ext_ci_95_high",
        "sig_valid_count", "sig_verification_rate_pct", "sig_ci_95_low", "sig_ci_95_high",
        "hash_match_count", "hash_match_rate_pct"
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cond_summary)
    print(f"Saved reproduced condition summary to {csv_path}")

    # Aggregations for imperceptibility and timing
    psnrs = [r["psnr_db"] for r in imperceptibility_records]
    ssims = [r["ssim"] for r in imperceptibility_records]

    def agg_stats(values):
        arr = np.array(values, dtype=float)
        mean = float(np.mean(arr))
        std = float(np.std(arr, ddof=1))
        ci_low, ci_high = normal_ci(mean, std, len(arr))
        return {
            "n": len(arr),
            "mean": round(mean, 4),
            "std": round(std, 4),
            "min": round(float(np.min(arr)), 4),
            "max": round(float(np.max(arr)), 4),
            "ci_95": [round(ci_low, 4), round(ci_high, 4)]
        }

    final_report = {
        "metadata": {
            "evaluation_title": "Reproduced and Verified 500-Image Robustness & Imperceptibility Audit",
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            "total_images": 500,
            "conditions_tested": len(conditions_list),
            "total_trials": len(condition_records),
            "runtime_seconds": round(t_total_elapsed, 2),
            "hardware": "Intel Core i7-11800H @ 2.30GHz, 16 Cores, 32GB RAM, Windows 11",
            "git_commit": "0a83e74_reproduced"
        },
        "imperceptibility": {
            "combined": {
                "psnr_db": agg_stats(psnrs),
                "ssim": agg_stats(ssims)
            },
            "by_dataset": {
                ds: {
                    "psnr_db": agg_stats([r["psnr_db"] for r in imperceptibility_records if r["dataset_name"] == ds]),
                    "ssim": agg_stats([r["ssim"] for r in imperceptibility_records if r["dataset_name"] == ds])
                }
                for ds in ["BSDS500", "USC_SIPI", "Kodak"]
            }
        },
        "timing_ms": {
            "embed_time": agg_stats([r["embed_time_ms"] for r in timing_records]),
            "extract_time": agg_stats([r["extract_time_ms"] for r in timing_records]),
            "sign_time": agg_stats([r["sign_time_ms"] for r in timing_records])
        },
        "conditions": cond_summary
    }

    json_path = out_dir / "reproduced_watermarking_500_evaluation.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(final_report, f, indent=2)
    print(f"Saved full JSON evaluation report to {json_path}")

if __name__ == "__main__":
    run_reproduced_evaluation()
