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
from src.security.watermark.dwt import DWTWatermarker
from src.security.watermark.lsb import LSBWatermarker
from src.security.verifier import CryptographicVerifier, SignatureStatus, IntegrityStatus
from src.security.watermark.benchmarking import compute_bit_error_rate
from src.security.watermark.base import compute_psnr, compute_ssim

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

def run_evaluation():
    manifest_path = ROOT_DIR / "data" / "manifest_watermarking_500.csv"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")

    # Load core 500 images
    images_to_test = []
    with open(manifest_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("selected_in_core_500", "").lower() in ["true", "1"]:
                images_to_test.append(row)

    print(f"Loaded {len(images_to_test)} images for expanded evaluation.")
    assert len(images_to_test) == 500, f"Expected 500 images, got {len(images_to_test)}"

    # Generate authoritative keypair for signer
    priv_key, pub_key = KeyManager.generate_keypair()
    # Also generate an attacker keypair for key-substitution test
    attacker_priv, attacker_pub = KeyManager.generate_keypair()

    # Primary Watermarker: DCT-QIM (Delta=18.0)
    dct_wm = DCTWatermarker(delta=18.0)
    verifier = CryptographicVerifier(watermarker=dct_wm)

    # Warm-up runs (10 runs)
    print("Performing 10 warm-up runs...")
    dummy_img = cv2.imread(str(ROOT_DIR / images_to_test[0]["filepath"]))
    if len(dummy_img.shape) == 2 or dummy_img.shape[2] == 1:
        dummy_img = cv2.cvtColor(dummy_img, cv2.COLOR_GRAY2BGR)
    for _ in range(10):
        h, w = dummy_img.shape[:2]
        p_dummy = AuthenticationPayload(image_id="warmup", integrity_hash=compute_image_sha256(dummy_img), creator_id="bench", version=2, image_width=w, image_height=h)
        s_dummy = CryptoSigner.sign_payload(p_dummy, priv_key)
        w_dummy, _ = dct_wm.embed(dummy_img, s_dummy)
        _ = dct_wm.extract(w_dummy)

    # Containers for results
    imperceptibility_records = []
    timing_records = []
    condition_records = []
    crypto_records = []

    conditions_list = [
        ("Clean Baseline", lambda im: im),
        ("JPEG Q95", lambda im: apply_jpeg(im, 95)),
        ("JPEG Q85", lambda im: apply_jpeg(im, 85)),
        ("JPEG Q70", lambda im: apply_jpeg(im, 70)),
        ("JPEG Q50", lambda im: apply_jpeg(im, 50)),
        ("Gaussian noise SD 2", lambda im: apply_gaussian_noise(im, 2.0, seed=42)),
        ("Gaussian noise SD 5", lambda im: apply_gaussian_noise(im, 5.0, seed=42)),
        ("Gaussian blur 3 × 3", lambda im: apply_gaussian_blur(im, 3, 0.8)),
        ("Resize down-up 0.9×", lambda im: apply_resize_down_up(im, 0.9)),
        ("Brightness +25", lambda im: apply_brightness(im, 25)),
        ("Contrast 1.2×", lambda im: apply_contrast(im, 1.2)),
    ]

    print(f"Beginning evaluation across 500 images and 11 conditions (5,500 condition trials)...")
    t_start_total = time.perf_counter()

    for idx, meta in enumerate(images_to_test):
        if (idx + 1) % 50 == 0 or idx == 0:
            print(f"  Processing image {idx + 1}/500: {meta['image_id']} ({meta['dataset_name']})...")

        img_path = ROOT_DIR / meta["filepath"]
        img = cv2.imread(str(img_path))
        if img is None:
            raise ValueError(f"Failed to load image: {img_path}")
        if len(img.shape) == 2:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        elif img.shape[2] == 1:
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
        payload_bits = len(raw_payload_bytes) * 8
        capacity_bits = dct_wm.get_capacity_bits((h, w))

        # 2. Embedding (Imperceptibility & Timing)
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
            "payload_bits": payload_bits,
            "capacity_bits": capacity_bits,
            "repetition_factor": embed_stats.get("repetition_factor", 1),
            "embed_time_ms": t_embed_ms
        })

        # 3. Clean Extraction Timing
        t_ext_0 = time.perf_counter()
        rec_bytes_clean, ext_stats_clean = dct_wm.extract(watermarked_img)
        t_ext_ms = (time.perf_counter() - t_ext_0) * 1000.0

        # Verification Timing
        t_ver_0 = time.perf_counter()
        ver_res_clean = verifier.verify(watermarked_img, pub_key, reference_hash=container_hash)
        t_ver_ms = (time.perf_counter() - t_ver_0) * 1000.0

        timing_records.append({
            "image_id": meta["image_id"],
            "dataset_name": meta["dataset_name"],
            "embed_time_ms": t_embed_ms,
            "extract_time_ms": t_ext_ms,
            "sign_time_ms": t_sign_ms,
            "verify_time_ms": t_ver_ms
        })

        # 4. Cryptographic Security Checks (Category 4)
        # Test 4A: Key substitution with attacker's public key
        ver_attacker = verifier.verify(watermarked_img, attacker_pub, reference_hash=container_hash)
        # Test 4B: 1-byte tamper in image
        tampered_1byte = watermarked_img.copy()
        tampered_1byte[h // 2, w // 2, 0] = (int(tampered_1byte[h // 2, w // 2, 0]) ^ 1)
        ver_tampered = verifier.verify(tampered_1byte, pub_key, reference_hash=container_hash)

        crypto_records.append({
            "image_id": meta["image_id"],
            "dataset_name": meta["dataset_name"],
            "clean_sig_valid": (ver_res_clean.signature_status == SignatureStatus.VALID),
            "clean_hash_match": (ver_res_clean.integrity_status == IntegrityStatus.VERIFIED_MATCH),
            "attacker_key_rejected": (ver_attacker.signature_status == SignatureStatus.INVALID),
            "tampered_hash_mismatch": (ver_tampered.integrity_status == IntegrityStatus.HASH_MISMATCH),
        })

        # 5. Robustness & Benign Transformations (11 Conditions)
        for cond_name, trans_fn in conditions_list:
            attacked = trans_fn(watermarked_img)
            rec_b, ext_s = dct_wm.extract(attacked)
            ext_ok = ext_s.get("extraction_success", False)
            ber_val, _ = compute_bit_error_rate(raw_payload_bytes, rec_b)
            v_res = verifier.verify(attacked, pub_key, reference_hash=container_hash)
            sig_ok = (v_res.signature_status == SignatureStatus.VALID)
            hash_ok = (v_res.integrity_status == IntegrityStatus.VERIFIED_MATCH)

            condition_records.append({
                "image_id": meta["image_id"],
                "dataset_name": meta["dataset_name"],
                "condition": cond_name,
                "extraction_success": ext_ok,
                "ber": ber_val,
                "signature_valid": sig_ok,
                "hash_match": hash_ok,
            })

    t_total_elapsed = time.perf_counter() - t_start_total
    print(f"Completed 5,500 trials across 500 images in {t_total_elapsed:.2f} seconds ({t_total_elapsed/5500*1000:.2f} ms/trial).")

    # =========================================================================
    # AGGREGATION & REPORTING
    # =========================================================================
    results = {}

    # 1. Imperceptibility Aggregation (Table 8)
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

    results["imperceptibility_combined"] = {
        "psnr_db": agg_stats(psnrs),
        "ssim": agg_stats(ssims)
    }

    # Dataset-wise imperceptibility
    by_ds_imp = {}
    for ds in ["BSDS500", "USC_SIPI", "Kodak"]:
        ds_psnrs = [r["psnr_db"] for r in imperceptibility_records if r["dataset_name"] == ds]
        ds_ssims = [r["ssim"] for r in imperceptibility_records if r["dataset_name"] == ds]
        by_ds_imp[ds] = {
            "psnr_db": agg_stats(ds_psnrs),
            "ssim": agg_stats(ds_ssims)
        }
    results["imperceptibility_by_dataset"] = by_ds_imp

    # 2. Timing Aggregation (Table 8)
    results["timing_efficiency"] = {
        "embed_time_ms": agg_stats([r["embed_time_ms"] for r in timing_records]),
        "extract_time_ms": agg_stats([r["extract_time_ms"] for r in timing_records]),
        "sign_time_ms": agg_stats([r["sign_time_ms"] for r in timing_records]),
        "verify_time_ms": agg_stats([r["verify_time_ms"] for r in timing_records])
    }

    # 3. Robustness & Benign Transformations Aggregation (Table 9)
    condition_summary = []
    for cond_name, _ in conditions_list:
        sub = [r for r in condition_records if r["condition"] == cond_name]
        n_trials = len(sub)
        succ_ext = sum(1 for r in sub if r["extraction_success"])
        succ_sig = sum(1 for r in sub if r["signature_valid"])
        succ_hash = sum(1 for r in sub if r["hash_match"])
        bers = [r["ber"] for r in sub]

        ext_ci_low, ext_ci_high = clopper_pearson_ci(succ_ext, n_trials)
        sig_ci_low, sig_ci_high = clopper_pearson_ci(succ_sig, n_trials)

        # Dataset-wise breakdown
        ds_breakdown = {}
        for ds in ["BSDS500", "USC_SIPI", "Kodak"]:
            ds_sub = [r for r in sub if r["dataset_name"] == ds]
            ds_n = len(ds_sub)
            ds_ext = sum(1 for r in ds_sub if r["extraction_success"])
            ds_sig = sum(1 for r in ds_sub if r["signature_valid"])
            ds_ext_ci = clopper_pearson_ci(ds_ext, ds_n)
            ds_sig_ci = clopper_pearson_ci(ds_sig, ds_n)
            ds_breakdown[ds] = {
                "n": ds_n,
                "ext_success_count": ds_ext,
                "ext_rate_pct": round(ds_ext / ds_n * 100.0, 2),
                "ext_ci_95": [round(ds_ext_ci[0] * 100.0, 2), round(ds_ext_ci[1] * 100.0, 2)],
                "sig_valid_count": ds_sig,
                "sig_rate_pct": round(ds_sig / ds_n * 100.0, 2),
                "sig_ci_95": [round(ds_sig_ci[0] * 100.0, 2), round(ds_sig_ci[1] * 100.0, 2)],
                "mean_ber": round(float(np.mean([r["ber"] for r in ds_sub])), 4)
            }

        cond_entry = {
            "condition": cond_name,
            "unique_n": n_trials,
            "completed_trials": n_trials,
            "failed_trials": n_trials - succ_ext,
            "mean_ber": round(float(np.mean(bers)), 4),
            "std_ber": round(float(np.std(bers, ddof=1)), 4),
            "min_ber": round(float(np.min(bers)), 4),
            "max_ber": round(float(np.max(bers)), 4),
            "ext_success_count": succ_ext,
            "ext_recovery_rate_pct": round(succ_ext / n_trials * 100.0, 2),
            "ext_ci_95": [round(ext_ci_low * 100.0, 2), round(ext_ci_high * 100.0, 2)],
            "sig_valid_count": succ_sig,
            "sig_verification_rate_pct": round(succ_sig / n_trials * 100.0, 2),
            "sig_ci_95": [round(sig_ci_low * 100.0, 2), round(sig_ci_high * 100.0, 2)],
            "hash_match_count": succ_hash,
            "hash_match_rate_pct": round(succ_hash / n_trials * 100.0, 2),
            "dataset_breakdown": ds_breakdown
        }
        condition_summary.append(cond_entry)

    results["conditions_summary"] = condition_summary

    # 4. Cryptographic Verification Summary (Category 4)
    results["cryptographic_verification"] = {
        "n_samples": len(crypto_records),
        "clean_sig_valid_count": sum(1 for r in crypto_records if r["clean_sig_valid"]),
        "clean_hash_match_count": sum(1 for r in crypto_records if r["clean_hash_match"]),
        "attacker_key_rejection_count": sum(1 for r in crypto_records if r["attacker_key_rejected"]),
        "attacker_key_false_acceptance": sum(1 for r in crypto_records if not r["attacker_key_rejected"]),
        "tampered_hash_mismatch_count": sum(1 for r in crypto_records if r["tampered_hash_mismatch"]),
        "tampered_hash_false_acceptance": sum(1 for r in crypto_records if not r["tampered_hash_mismatch"])
    }

    # Save complete JSON
    out_dir = ROOT_DIR / "evaluation_results"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / "expanded_watermarking_500_evaluation.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    # Save per-condition CSV
    out_csv = out_dir / "expanded_watermarking_500_conditions.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "condition", "unique_n", "completed_trials", "failed_trials",
            "mean_ber", "std_ber", "ext_success_count", "ext_recovery_rate_pct",
            "ext_ci_95_low", "ext_ci_95_high", "sig_valid_count", "sig_verification_rate_pct",
            "sig_ci_95_low", "sig_ci_95_high", "hash_match_count", "hash_match_rate_pct"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for c in condition_summary:
            writer.writerow({
                "condition": c["condition"],
                "unique_n": c["unique_n"],
                "completed_trials": c["completed_trials"],
                "failed_trials": c["failed_trials"],
                "mean_ber": c["mean_ber"],
                "std_ber": c["std_ber"],
                "ext_success_count": c["ext_success_count"],
                "ext_recovery_rate_pct": c["ext_recovery_rate_pct"],
                "ext_ci_95_low": c["ext_ci_95"][0],
                "ext_ci_95_high": c["ext_ci_95"][1],
                "sig_valid_count": c["sig_valid_count"],
                "sig_verification_rate_pct": c["sig_verification_rate_pct"],
                "sig_ci_95_low": c["sig_ci_95"][0],
                "sig_ci_95_high": c["sig_ci_95"][1],
                "hash_match_count": c["hash_match_count"],
                "hash_match_rate_pct": c["hash_match_rate_pct"]
            })

    print(f"Results successfully written to {out_json} and {out_csv}.")
    return results

if __name__ == "__main__":
    run_evaluation()
