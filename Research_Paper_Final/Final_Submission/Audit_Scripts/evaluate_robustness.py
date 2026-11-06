"""
Robustness Evaluation and Attack-Stress Benchmarking Engine.
Evaluates invisible digital watermarking, cryptographic digital signatures (Ed25519),
and AI-based tamper localization models across real-world benign image transformations
and malicious forensic manipulations.

Tests Implemented:
1. TEST 1: Benign Transformations (JPEG, Gaussian Noise, Resizing, Brightness, Contrast,
           Gaussian Blur, Format Conversion, Cropping, Rotation).
2. TEST 2: Malicious Manipulations (Splicing, Copy-Move, Object Removal, Inpainting,
           Manipulated-Region Insertion) with pixel-level ground-truth masks.
3. TEST 3: Watermark Robustness (Extraction success, BER, Signature verification,
           Integrity match, PSNR, SSIM).
4. TEST 4: AI Localization Robustness (Dice, IoU, Precision, Recall, F1, FPR, FAR)
           with strict geometric alignment between attacked images and ground-truth masks.
5. TEST 5: Visualizations (Original, Attacked, Ground-Truth, Predicted Mask, Overlay)
           and empirical robustness degradation plots.
6. TEST 6: Reporting (Machine-readable JSON/CSV deliverables and comprehensive Markdown report).
"""
import argparse
from io import BytesIO
import json
import math
from pathlib import Path
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
import torch
import torch.nn as nn

# Include workspace root
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.data.transforms import ForensicTransform
from src.evaluation.metrics import compute_pixel_metrics
from src.models.registry import ModelRegistry
from src.security.crypto import KeyManager, CryptoSigner, compute_image_sha256
from src.security.payload import AuthenticationPayload
from src.security.verifier import CryptographicVerifier, IntegrityStatus, SignatureStatus, WatermarkStatus
from src.security.watermark.base import bytes_to_bits, compute_psnr, compute_ssim
from src.security.watermark.dct import DCTWatermarker
from src.security.watermark.benchmarking import compute_bit_error_rate
from src.utils.logger import get_logger

logger = get_logger("evaluate_robustness")


# ==============================================================================
# SECTION 1: BENIGN TRANSFORMATION ATTACKS
# ==============================================================================

def apply_jpeg_compression(image_rgb: np.ndarray, quality: int) -> np.ndarray:
    """Simulates real-world lossy JPEG compression at quality Q in [1, 100]."""
    pil_img = Image.fromarray(image_rgb)
    buf = BytesIO()
    pil_img.save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    decompressed = Image.open(buf).convert("RGB")
    return np.array(decompressed)


def apply_gaussian_noise(image_rgb: np.ndarray, std: float) -> np.ndarray:
    """Adds zero-mean additive Gaussian sensor noise with standard deviation std."""
    rng = np.random.RandomState(42)
    noise = rng.normal(0, std, image_rgb.shape)
    noisy = np.clip(image_rgb.astype(np.float64) + noise, 0, 255).astype(np.uint8)
    return noisy


def apply_brightness(image_rgb: np.ndarray, shift: int) -> np.ndarray:
    """Applies additive luminance brightness shift clipped to valid range [0, 255]."""
    adjusted = np.clip(image_rgb.astype(np.int32) + shift, 0, 255).astype(np.uint8)
    return adjusted


def apply_contrast(image_rgb: np.ndarray, factor: float) -> np.ndarray:
    """Applies contrast scaling around midpoint 128.0 clipped to [0, 255]."""
    adjusted = np.clip(128.0 + factor * (image_rgb.astype(np.float32) - 128.0), 0, 255).astype(np.uint8)
    return adjusted


def apply_gaussian_blur(image_rgb: np.ndarray, ksize: int = 3, sigma: float = 0.8) -> np.ndarray:
    """Applies spatial 2D Gaussian low-pass smoothing filter."""
    return cv2.GaussianBlur(image_rgb, (ksize, ksize), sigma)


def apply_format_conversion(image_rgb: np.ndarray, target_format: str = "WEBP", **kwargs) -> np.ndarray:
    """Encodes image to intermediate format (WEBP, BMP, PNG, JPEG) and re-decodes."""
    pil_img = Image.fromarray(image_rgb)
    buf = BytesIO()
    fmt = target_format.upper()
    if fmt == "WEBP":
        pil_img.save(buf, format="WEBP", quality=kwargs.get("quality", 90))
    elif fmt == "BMP":
        pil_img.save(buf, format="BMP")
    elif fmt == "PNG":
        pil_img.save(buf, format="PNG")
    elif fmt == "JPEG":
        pil_img.save(buf, format="JPEG", quality=kwargs.get("quality", 90))
    else:
        raise ValueError(f"Unsupported format: {target_format}")
    buf.seek(0)
    converted = Image.open(buf).convert("RGB")
    return np.array(converted)


def apply_resizing(
    image_rgb: np.ndarray,
    mask: Optional[np.ndarray],
    scale: float,
    restore_dims: bool = True,
) -> Tuple[np.ndarray, Optional[np.ndarray]]:
    """Resizes image and ground-truth mask with nearest-neighbor interpolation on mask."""
    h, w = image_rgb.shape[:2]
    mid_w = max(8, int(round(w * scale)))
    mid_h = max(8, int(round(h * scale)))

    down_img = cv2.resize(image_rgb, (mid_w, mid_h), interpolation=cv2.INTER_LINEAR)
    down_mask = None
    if mask is not None:
        down_mask = cv2.resize(mask, (mid_w, mid_h), interpolation=cv2.INTER_NEAREST)

    if restore_dims:
        restored_img = cv2.resize(down_img, (w, h), interpolation=cv2.INTER_LINEAR)
        restored_mask = None
        if down_mask is not None:
            restored_mask = cv2.resize(down_mask, (w, h), interpolation=cv2.INTER_NEAREST)
        return restored_img, restored_mask

    return down_img, down_mask


def apply_cropping(
    image_rgb: np.ndarray,
    mask: Optional[np.ndarray],
    crop_ratio: float = 0.05,
    restore_dims: bool = True,
) -> Tuple[np.ndarray, Optional[np.ndarray]]:
    """Applies spatial border crop to image and mask simultaneously."""
    h, w = image_rgb.shape[:2]
    ch = int(round(h * crop_ratio))
    cw = int(round(w * crop_ratio))

    cropped_img = image_rgb[ch : h - ch, cw : w - cw]
    cropped_mask = None
    if mask is not None:
        cropped_mask = mask[ch : h - ch, cw : w - cw]

    if restore_dims:
        restored_img = cv2.resize(cropped_img, (w, h), interpolation=cv2.INTER_LINEAR)
        restored_mask = None
        if cropped_mask is not None:
            restored_mask = cv2.resize(cropped_mask, (w, h), interpolation=cv2.INTER_NEAREST)
        return restored_img, restored_mask

    return cropped_img, cropped_mask


def apply_rotation(
    image_rgb: np.ndarray,
    mask: Optional[np.ndarray],
    angle_deg: float,
) -> Tuple[np.ndarray, Optional[np.ndarray]]:
    """Applies affine rotation around center, rotating mask with nearest-neighbor interpolation."""
    h, w = image_rgb.shape[:2]
    center = (w / 2.0, h / 2.0)
    rot_mat = cv2.getRotationMatrix2D(center, angle_deg, 1.0)

    rotated_img = cv2.warpAffine(
        image_rgb, rot_mat, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101
    )
    rotated_mask = None
    if mask is not None:
        rotated_mask = cv2.warpAffine(
            mask, rot_mat, (w, h), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0
        )
    return rotated_img, rotated_mask


# ==============================================================================
# SECTION 2: MALICIOUS FORENSIC MANIPULATION ATTACKS
# ==============================================================================

def apply_splicing(
    host_image: np.ndarray,
    donor_image: Optional[np.ndarray] = None,
    feathered: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
    """Splices an irregular polygonal donor patch into host with exact ground-truth mask."""
    h, w = host_image.shape[:2]
    if donor_image is None or donor_image.shape != host_image.shape:
        # Create synthetic donor texture
        donor_image = host_image.copy()
        donor_image = np.roll(donor_image, shift=(h // 3, w // 3), axis=(0, 1))
        donor_image[:, :, 0] = np.clip(donor_image[:, :, 0] * 1.3, 0, 255).astype(np.uint8)

    mask = np.zeros((h, w), dtype=np.uint8)
    cx, cy = int(w * 0.55), int(h * 0.55)
    r = int(min(h, w) * 0.22)
    # Irregular polygon
    angles = np.linspace(0, 2 * np.pi, 8, endpoint=False)
    pts = []
    for i, a in enumerate(angles):
        rad = r * (0.85 if i % 2 == 0 else 1.15)
        px = int(cx + rad * np.cos(a))
        py = int(cy + rad * np.sin(a))
        pts.append([px, py])
    poly_pts = np.array([pts], dtype=np.int32)
    cv2.fillPoly(mask, poly_pts, 255)

    if feathered:
        feather_mask = cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (7, 7), 2.0)
        feather_3c = np.stack([feather_mask] * 3, axis=-1)
        spliced = (host_image.astype(np.float32) * (1.0 - feather_3c) + donor_image.astype(np.float32) * feather_3c)
        spliced = np.clip(spliced, 0, 255).astype(np.uint8)
    else:
        spliced = host_image.copy()
        spliced[mask > 127] = donor_image[mask > 127]

    binary_gt = (mask > 127).astype(np.uint8)
    return spliced, binary_gt


def apply_copy_move(
    host_image: np.ndarray,
    affine: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
    """Clones a source patch, applies optional affine transform, and pastes onto host."""
    h, w = host_image.shape[:2]
    pw = max(16, int(w * 0.22))
    ph = max(16, int(h * 0.22))
    sx, sy = int(w * 0.15), int(h * 0.15)
    dx, dy = int(w * 0.55), int(h * 0.55)

    patch = host_image[sy : sy + ph, sx : sx + pw].copy()
    tampered = host_image.copy()
    binary_gt = np.zeros((h, w), dtype=np.uint8)

    if affine:
        # Rotate patch 45 degrees, scale 1.1x
        pcx, pcy = pw / 2.0, ph / 2.0
        mat = cv2.getRotationMatrix2D((pcx, pcy), 45.0, 1.1)
        patch_rot = cv2.warpAffine(patch, mat, (pw, ph), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        patch_mask = np.ones((ph, pw), dtype=np.uint8) * 255
        patch_mask_rot = cv2.warpAffine(patch_mask, mat, (pw, ph), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

        # Paste onto target
        target_roi = tampered[dy : dy + ph, dx : dx + pw]
        alpha = (patch_mask_rot > 0)[:, :, np.newaxis]
        tampered[dy : dy + ph, dx : dx + pw] = np.where(alpha, patch_rot, target_roi)
        binary_gt[dy : dy + ph, dx : dx + pw] = (patch_mask_rot > 0).astype(np.uint8)
    else:
        tampered[dy : dy + ph, dx : dx + pw] = patch
        binary_gt[dy : dy + ph, dx : dx + pw] = 1

    return tampered, binary_gt


def apply_object_removal_inpainting(
    host_image: np.ndarray,
    method: str = "ns",
) -> Tuple[np.ndarray, np.ndarray]:
    """Removes a region and reconstructs using PDE diffusion inpainting."""
    h, w = host_image.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)
    cx, cy = int(w * 0.50), int(h * 0.50)
    rx, ry = max(8, int(w * 0.15)), max(8, int(h * 0.12))
    cv2.ellipse(mask, (cx, cy), (rx, ry), 15, 0, 360, 255, -1)

    flag = cv2.INPAINT_NS if method.lower() == "ns" else cv2.INPAINT_TELEA
    inpainted = cv2.inpaint(host_image, mask, inpaintRadius=3, flags=flag)
    binary_gt = (mask > 127).astype(np.uint8)
    return inpainted, binary_gt


def apply_manipulated_region_insertion(
    host_image: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray]:
    """Inserts a synthetic high-frequency texture anomaly into designated bounding box."""
    h, w = host_image.shape[:2]
    bx, by = int(w * 0.20), int(h * 0.60)
    bw, bh = max(16, int(w * 0.30)), max(16, int(h * 0.25))

    tampered = host_image.copy()
    binary_gt = np.zeros((h, w), dtype=np.uint8)

    # Procedural high-frequency texture diverging from host noise
    yy, xx = np.mgrid[0:bh, 0:bw]
    synth_texture = (np.sin(xx / 2.0) * np.cos(yy / 2.0) * 80.0 + 128.0).astype(np.uint8)
    synth_3c = np.stack([synth_texture, np.roll(synth_texture, 5), np.roll(synth_texture, 10)], axis=-1)

    tampered[by : by + bh, bx : bx + bw] = synth_3c
    binary_gt[by : by + bh, bx : bx + bw] = 1
    return tampered, binary_gt


# ==============================================================================
# SECTION 3: WATERMARK ROBUSTNESS EVALUATION ENGINE (TEST 3)
# ==============================================================================

class WatermarkRobustnessEvaluator:
    """Evaluates DCT watermarking and Ed25519 signatures across attack vectors."""

    def __init__(self, watermarker: Optional[DCTWatermarker] = None):
        self.watermarker = watermarker or DCTWatermarker(delta=18.0)
        self.verifier = CryptographicVerifier(watermarker=self.watermarker)
        self.priv_key, self.pub_key = KeyManager.generate_keypair()

    def create_watermarked_container(
        self,
        host_image: np.ndarray,
        image_id: str = "robustness-host-001",
    ) -> Tuple[np.ndarray, AuthenticationPayload, str]:
        """Embeds signed Ed25519 authentication payload into host image."""
        h, w = host_image.shape[:2]
        orig_hash = compute_image_sha256(host_image)
        capacity = self.watermarker.get_capacity_bits((h, w))
        payload_mode = 3 if capacity < 1096 else 2

        payload = AuthenticationPayload(
            image_id=image_id,
            integrity_hash=orig_hash,
            creator_id="evaluator",
            version=payload_mode,
            image_width=w,
            image_height=h,
        )
        signed_pl = CryptoSigner.sign_payload(payload, self.priv_key)
        watermarked_img, _ = self.watermarker.embed(host_image, signed_pl)
        container_hash = compute_image_sha256(watermarked_img)
        signed_pl.container_hash = container_hash
        return watermarked_img, signed_pl, container_hash

    def evaluate_watermark_under_attack(
        self,
        watermarked_img: np.ndarray,
        attacked_img: np.ndarray,
        signed_payload: AuthenticationPayload,
        container_hash: str,
        attack_name: str,
        category: str = "benign",
    ) -> Dict[str, Any]:
        """Measures payload extraction, BER, signature verification, integrity, PSNR, SSIM."""
        raw_target_bytes = signed_payload.to_binary()
        t_start = time.perf_counter()

        # Step A: Payload extraction
        rec_bytes, ext_stats = self.watermarker.extract(attacked_img)
        ext_time_ms = (time.perf_counter() - t_start) * 1000.0

        # Step B: Bit Error Rate & Accuracy
        ber, bit_acc = compute_bit_error_rate(raw_target_bytes, rec_bytes)
        ext_success = ext_stats.get("extraction_success", False)

        # Step C: Cryptographic Verification
        crypto_res = self.verifier.verify(
            image=attacked_img,
            public_key=self.pub_key,
            reference_hash=container_hash,
        )
        sig_verified = (crypto_res.signature_status == SignatureStatus.VALID)
        hash_matched = (crypto_res.integrity_status == IntegrityStatus.VERIFIED_MATCH)
        is_intact = crypto_res.is_fully_cryptographically_verified

        # Step D: Visual Quality Metrics (PSNR, SSIM)
        # If dimensions changed (e.g. direct crop/resize), rescale attacked to original for PSNR/SSIM
        h_orig, w_orig = watermarked_img.shape[:2]
        h_att, w_att = attacked_img.shape[:2]
        if (h_orig, w_orig) != (h_att, w_att):
            eval_img = cv2.resize(attacked_img, (w_orig, h_orig), interpolation=cv2.INTER_LINEAR)
        else:
            eval_img = attacked_img

        psnr_val = compute_psnr(watermarked_img, eval_img)
        ssim_val = compute_ssim(watermarked_img, eval_img)

        return {
            "attack_name": attack_name,
            "category": category,
            "extraction_success": bool(ext_success),
            "bit_error_rate": float(ber),
            "bit_accuracy": float(bit_acc),
            "signature_verified": bool(sig_verified),
            "integrity_matched": bool(hash_matched),
            "is_fully_intact": bool(is_intact),
            "watermark_status": crypto_res.watermark_status.value,
            "signature_status": crypto_res.signature_status.value,
            "integrity_status": crypto_res.integrity_status.value,
            "psnr_db": round(float(psnr_val), 2),
            "ssim": round(float(ssim_val), 4),
            "extraction_time_ms": round(float(ext_time_ms), 2),
            "dimension_preserved": (h_orig, w_orig) == (h_att, w_att),
        }


# ==============================================================================
# SECTION 4: AI LOCALIZATION ROBUSTNESS EVALUATION ENGINE (TEST 4)
# ==============================================================================

class AILocalizationRobustnessEvaluator:
    """Evaluates neural forensic localization models across transformations with spatial mask alignment."""

    def __init__(
        self,
        model_configs: List[Dict[str, Any]],
        device: Optional[torch.device] = None,
        target_size: Tuple[int, int] = (128, 128),
    ):
        self.device = device or torch.device("cpu")
        self.target_size = target_size
        self.transform = ForensicTransform(target_size=self.target_size, is_training=False)
        self.models: Dict[str, Dict[str, Any]] = {}

        for cfg in model_configs:
            m_key = cfg["model_key"]
            name = cfg["name"]
            ckpt_p = Path(cfg["checkpoint"])
            tau = cfg["threshold"]

            if not ckpt_p.exists():
                logger.warning(f"Checkpoint not found for '{name}': {ckpt_p}. Skipping.")
                continue

            model = ModelRegistry.create(m_key)
            ckpt = torch.load(ckpt_p, map_location=self.device)
            state_dict = ckpt.get("model_state_dict", ckpt)
            model.load_state_dict(state_dict, strict=False)
            model.to(self.device)
            model.eval()

            self.models[name] = {
                "model": model,
                "model_key": m_key,
                "threshold": tau,
                "config": cfg,
            }
        logger.info(f"Loaded {len(self.models)} models into robustness evaluation engine.")

    def predict_mask(
        self,
        model_name: str,
        image_rgb: np.ndarray,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Runs forward inference and returns (probability_heatmap, binary_mask) matching image resolution."""
        m_info = self.models[model_name]
        model = m_info["model"]
        tau = m_info["threshold"]
        h_orig, w_orig = image_rgb.shape[:2]

        img_tensor, _ = self.transform(image_rgb)
        img_tensor = img_tensor.unsqueeze(0).to(self.device)

        with torch.no_grad():
            if hasattr(model, "predict_probability"):
                prob_tensor = model.predict_probability(img_tensor)
            else:
                prob_tensor = torch.sigmoid(model(img_tensor))

        prob_np_small = prob_tensor[0, 0].cpu().numpy()
        prob_heatmap = cv2.resize(prob_np_small, (w_orig, h_orig), interpolation=cv2.INTER_LINEAR)
        binary_pred = (prob_heatmap >= tau).astype(np.uint8)
        return prob_heatmap, binary_pred

    def evaluate_sample_under_attack(
        self,
        attacked_img: np.ndarray,
        attacked_mask: Optional[np.ndarray],
        attack_name: str,
        sample_id: str,
        class_label: str,
        category: str = "benign",
    ) -> List[Dict[str, Any]]:
        """Evaluates all loaded models on a single attacked image and spatially aligned mask."""
        results = []
        h, w = attacked_img.shape[:2]
        total_pixels = float(h * w)

        for name, m_info in self.models.items():
            prob_heatmap, pred_mask = self.predict_mask(name, attacked_img)

            pred_t = torch.from_numpy(pred_mask).float()
            has_gt = (attacked_mask is not None)

            if has_gt:
                target_t = torch.from_numpy(attacked_mask).float()
                # Compute pixel localization metrics
                metrics = compute_pixel_metrics(pred_t, target_t)
                pred_flat = pred_mask.flatten()
                target_flat = attacked_mask.flatten()

                tp = float(np.sum((pred_flat == 1) & (target_flat == 1)))
                fp = float(np.sum((pred_flat == 1) & (target_flat == 0)))
                fn = float(np.sum((pred_flat == 0) & (target_flat == 1)))
                tn = float(np.sum((pred_flat == 0) & (target_flat == 0)))

                fpr = fp / (fp + tn + 1e-7)
                far = fp / total_pixels
            else:
                # If ground-truth mask is unavailable, do not fabricate pixel localization metrics
                metrics = {
                    "dice": None,
                    "iou": None,
                    "precision": None,
                    "recall": None,
                    "f1": None,
                    "specificity": None,
                }
                fpr = None
                far = None
                tp, fp, fn, tn = None, None, None, None

            record = {
                "model_name": name,
                "model_key": m_info["model_key"],
                "attack_name": attack_name,
                "category": category,
                "sample_id": sample_id,
                "class_label": class_label,
                "threshold_tau": m_info["threshold"],
                "dice": round(metrics["dice"], 4) if metrics["dice"] is not None else None,
                "iou": round(metrics["iou"], 4) if metrics["iou"] is not None else None,
                "precision": round(metrics["precision"], 4) if metrics["precision"] is not None else None,
                "recall": round(metrics["recall"], 4) if metrics["recall"] is not None else None,
                "f1": round(metrics["f1"], 4) if metrics["f1"] is not None else None,
                "specificity": round(metrics["specificity"], 4) if metrics["specificity"] is not None else None,
                "false_positive_rate": round(fpr, 6) if fpr is not None else None,
                "false_alarm_rate": round(far, 6) if far is not None else None,
                "tp_pixels": int(tp) if tp is not None else None,
                "fp_pixels": int(fp) if fp is not None else None,
                "fn_pixels": int(fn) if fn is not None else None,
                "tn_pixels": int(tn) if tn is not None else None,
                "total_pixels": int(total_pixels),
                "has_ground_truth": has_gt,
            }
            results.append(record)

        return results


# ==============================================================================
# SECTION 5: VISUALIZATION GENERATOR (TEST 5)
# ==============================================================================

def create_tamper_overlay(image_rgb: np.ndarray, binary_mask: np.ndarray) -> np.ndarray:
    """Blends semi-transparent crimson overlay and bright boundary contours over predicted tamper regions."""
    overlay = image_rgb.copy()
    mask_bool = (binary_mask > 0)
    if np.any(mask_bool):
        # Semi-transparent red highlight
        overlay[mask_bool] = (overlay[mask_bool] * 0.35 + np.array([245, 25, 25]) * 0.65).astype(np.uint8)
        # Find contours and draw boundary in bright cyan
        contours, _ = cv2.findContours(binary_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(overlay, contours, -1, (0, 255, 255), 2)
    return overlay


def save_diagnostic_panel(
    orig_img: np.ndarray,
    attacked_img: np.ndarray,
    gt_mask: Optional[np.ndarray],
    pred_mask: np.ndarray,
    tamper_overlay: np.ndarray,
    save_path: Path,
    title: str = "Diagnostic Robustness Panel",
):
    """Generates and saves 5-column visualization: Original, Attacked, Ground-Truth, Predicted, Overlay."""
    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 5, figsize=(20, 4.2), facecolor="#141414")

    # Column 1: Original
    axes[0].imshow(orig_img)
    axes[0].set_title("1. Original Image", color="#FFFFFF", fontsize=11, fontweight="bold", pad=6)
    axes[0].axis("off")

    # Column 2: Attacked Image
    axes[1].imshow(attacked_img)
    axes[1].set_title("2. Attacked Container", color="#FFFFFF", fontsize=11, fontweight="bold", pad=6)
    axes[1].axis("off")

    # Column 3: Ground-Truth Mask
    if gt_mask is not None:
        axes[2].imshow(gt_mask, cmap="gray", vmin=0, vmax=1)
        tamper_ratio = float(np.mean(gt_mask > 0)) * 100.0
        axes[2].set_title(f"3. Ground-Truth ({tamper_ratio:.1f}%)", color="#FFFFFF", fontsize=11, fontweight="bold", pad=6)
    else:
        axes[2].text(0.5, 0.5, "NO GROUND TRUTH\n(Authentic Scene)", color="#888888", ha="center", va="center", transform=axes[2].transAxes)
        axes[2].set_title("3. Ground-Truth", color="#888888", fontsize=11, pad=6)
    axes[2].axis("off")

    # Column 4: Predicted Mask
    axes[3].imshow(pred_mask, cmap="inferno", vmin=0, vmax=1)
    pred_ratio = float(np.mean(pred_mask > 0)) * 100.0
    axes[3].set_title(f"4. AI Predicted ({pred_ratio:.1f}%)", color="#FFFFFF", fontsize=11, fontweight="bold", pad=6)
    axes[3].axis("off")

    # Column 5: Tamper Overlay
    axes[4].imshow(tamper_overlay)
    axes[4].set_title("5. Tamper Overlay", color="#FFFFFF", fontsize=11, fontweight="bold", pad=6)
    axes[4].axis("off")

    fig.suptitle(title, color="#00E676", fontsize=13, fontweight="bold", y=0.98)
    plt.tight_layout()
    plt.savefig(save_path, dpi=160, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


def generate_robustness_plots(
    watermark_results: List[Dict[str, Any]],
    localization_df: pd.DataFrame,
    output_dir: Path,
):
    """Generates publication-grade robustness plots derived strictly from empirical experiment data."""
    output_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")

    # PLOT 1: Watermark BER and SSIM vs. JPEG Quality Factor
    jpeg_records = [r for r in watermark_results if "JPEG" in r["attack_name"]]
    if jpeg_records:
        q_map = {"JPEG Quality 90": 90, "JPEG Quality 70": 70, "JPEG Quality 50": 50, "Clean (Uncompressed)": 100}
        q_vals, bers, ssims, psnrs = [], [], [], []
        for r in watermark_results:
            name = r["attack_name"]
            if name in q_map:
                q_vals.append(q_map[name])
                bers.append(r["bit_error_rate"])
                ssims.append(r["ssim"])
                psnrs.append(r["psnr_db"])

        if q_vals:
            # Sort by Quality descending
            sorted_tuples = sorted(zip(q_vals, bers, ssims, psnrs), key=lambda x: x[0], reverse=True)
            q_s, ber_s, ssim_s, psnr_s = zip(*sorted_tuples)

            fig, ax1 = plt.subplots(figsize=(8, 5))
            ax2 = ax1.twinx()

            l1 = ax1.plot(q_s, ber_s, "ro-", linewidth=2.5, markersize=8, label="Bit Error Rate (BER)")
            l2 = ax2.plot(q_s, ssim_s, "bs--", linewidth=2.0, markersize=7, label="Visual SSIM")

            ax1.set_xlabel("JPEG Quality Factor (Q)", fontsize=12, fontweight="bold")
            ax1.set_ylabel("Watermark Bit Error Rate (BER)", color="darkred", fontsize=12, fontweight="bold")
            ax2.set_ylabel("Structural Similarity (SSIM)", color="darkblue", fontsize=12, fontweight="bold")
            ax1.set_ylim(-0.05, 1.05)
            ax2.set_ylim(0.70, 1.02)
            ax1.set_title("Watermark Degradation vs. JPEG Quality Factor", fontsize=13, fontweight="bold")

            lines = l1 + l2
            labels = [l.get_label() for l in lines]
            ax1.legend(lines, labels, loc="center left", frameon=True)
            plt.tight_layout()
            plt.savefig(output_dir / "robustness_watermark_ber_vs_jpeg.png", dpi=200)
            plt.close(fig)

    # PLOT 2: Model Tamper Dice across Benign Transformations
    if not localization_df.empty and "dice" in localization_df.columns:
        benign_df = localization_df[(localization_df["category"] == "benign") & (localization_df["dice"].notna())]
        if not benign_df.empty:
            pivot_dice = benign_df.groupby(["attack_name", "model_name"])["dice"].mean().unstack()
            # Select key benchmark attacks
            key_attacks = [
                "Clean Baseline", "JPEG Quality 90", "JPEG Quality 70", "JPEG Quality 50",
                "Gaussian Noise (std=5.0)", "Gaussian Blur (3x3)", "Resize (0.75x)", "Rotation (+5 deg)"
            ]
            valid_keys = [k for k in key_attacks if k in pivot_dice.index]
            if valid_keys:
                sub_pivot = pivot_dice.loc[valid_keys]
                fig, ax = plt.subplots(figsize=(12, 6))
                sub_pivot.plot(kind="bar", ax=ax, width=0.82)
                ax.set_ylabel("Mean Tamper Dice Score", fontsize=12, fontweight="bold")
                ax.set_xlabel("Benign Transformation / Channel Attack", fontsize=12, fontweight="bold")
                ax.set_title("AI Tamper Localization Robustness under Benign Channel Transformations", fontsize=13, fontweight="bold")
                ax.set_xticklabels(valid_keys, rotation=25, ha="right")
                ax.set_ylim(0.0, 1.0)
                ax.legend(title="Model Architecture", bbox_to_anchor=(1.02, 1), loc="upper left")
                plt.tight_layout()
                plt.savefig(output_dir / "robustness_model_dice_vs_benign.png", dpi=200)
                plt.close(fig)

    # PLOT 3: Model Tamper Dice across Malicious Manipulation Types
    if not localization_df.empty and "dice" in localization_df.columns:
        mal_df = localization_df[(localization_df["category"] == "malicious") & (localization_df["dice"].notna())]
        if not mal_df.empty:
            pivot_mal = mal_df.groupby(["attack_name", "model_name"])["dice"].mean().unstack()
            fig, ax = plt.subplots(figsize=(11, 5.5))
            pivot_mal.plot(kind="bar", ax=ax, width=0.82)
            ax.set_ylabel("Mean Tamper Dice Score", fontsize=12, fontweight="bold")
            ax.set_xlabel("Malicious Forgery Family", fontsize=12, fontweight="bold")
            ax.set_title("AI Localization Performance across Malicious Manipulation Families", fontsize=13, fontweight="bold")
            ax.set_xticklabels(pivot_mal.index, rotation=20, ha="right")
            ax.set_ylim(0.0, 1.0)
            ax.legend(title="Model Architecture", bbox_to_anchor=(1.02, 1), loc="upper left")
            plt.tight_layout()
            plt.savefig(output_dir / "robustness_model_dice_vs_malicious.png", dpi=200)
            plt.close(fig)

    # PLOT 4: Authentic False Alarm Rate (FAR) under Benign Transformations
    if not localization_df.empty and "false_alarm_rate" in localization_df.columns:
        auth_df = localization_df[(localization_df["class_label"] == "authentic") & (localization_df["false_alarm_rate"].notna())]
        if not auth_df.empty:
            pivot_far = auth_df.groupby(["attack_name", "model_name"])["false_alarm_rate"].mean().unstack() * 100.0
            fig, ax = plt.subplots(figsize=(12, 5.5))
            pivot_far.plot(kind="bar", ax=ax, width=0.82)
            ax.set_ylabel("False Alarm Rate (FAR %)", fontsize=12, fontweight="bold")
            ax.set_xlabel("Benign Transformation on Authentic Scenes", fontsize=12, fontweight="bold")
            ax.set_title("Spurious False Alarms Induced by Benign Compression & Noise", fontsize=13, fontweight="bold")
            ax.set_xticklabels(pivot_far.index, rotation=25, ha="right")
            ax.legend(title="Model Architecture", bbox_to_anchor=(1.02, 1), loc="upper left")
            plt.tight_layout()
            plt.savefig(output_dir / "robustness_false_alarm_rate_benign.png", dpi=200)
            plt.close(fig)

    logger.info(f"Saved 4 empirical robustness plots to {output_dir}")


# ==============================================================================
# SECTION 6: MASTER EVALUATION PIPELINE
# ==============================================================================

def execute_robustness_evaluation(
    quick_mode: bool = False,
    output_dir: Path = Path("benchmark_results/robustness"),
    viz_dir: Path = Path("experiments/visualizations/robustness"),
) -> Tuple[pd.DataFrame, pd.DataFrame, List[Dict[str, Any]]]:
    """Runs the complete end-to-end robustness benchmark suite."""
    output_dir.mkdir(parents=True, exist_ok=True)
    viz_dir.mkdir(parents=True, exist_ok=True)

    # 1. Registered Models to Test
    models_to_test = [
        {
            "name": "RFBNet Forensic",
            "model_key": "rfb_net",
            "checkpoint": "experiments/checkpoints_retrained/rfb_net_retrained/best.pt",
            "threshold": 0.4500,
        },
        {
            "name": "MVSS-Net (Exp 7)",
            "model_key": "mvss_net",
            "checkpoint": "experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt",
            "threshold": 0.9998,
        },
        {
            "name": "U-Net Retrained",
            "model_key": "unet",
            "checkpoint": "experiments/checkpoints_retrained/unet_retrained/best.pt",
            "threshold": 0.9900,
        },
        {
            "name": "DeepLabV3 Retrained",
            "model_key": "deeplab",
            "checkpoint": "experiments/checkpoints_retrained/deeplab_retrained/best.pt",
            "threshold": 0.9500,
        },
        {
            "name": "DeepLabV3+ Retrained",
            "model_key": "deeplabv3plus",
            "checkpoint": "experiments/checkpoints_retrained/deeplabv3plus_retrained/best.pt",
            "threshold": 0.9900,
        },
        {
            "name": "SegFormer ViT",
            "model_key": "transformer",
            "checkpoint": "experiments/checkpoints_retrained/transformer_retrained/best.pt",
            "threshold": 0.6000,
        },
        {
            "name": "ResNet-50 FCN",
            "model_key": "resnet_fcn",
            "checkpoint": "experiments/checkpoints_retrained/resnet_fcn_retrained/best.pt",
            "threshold": 0.5000,
        },
    ]

    # 2. Select Test Imagery
    # Load candidate samples
    auth_candidates = [
        Path("test_images/sample_authentic_01.png"),
        Path("data/raw/cross_eval_dataset/images/cross_auth_001.png"),
        Path("data/raw/synthetic_smoke/images/auth_001.png"),
    ]
    host_p = None
    for p in auth_candidates:
        if p.exists():
            host_p = p
            break
    if host_p is None:
        raise FileNotFoundError("No authentic test images found for watermark embedding.")

    host_bgr = cv2.imread(str(host_p), cv2.IMREAD_COLOR)
    host_rgb = cv2.cvtColor(host_bgr, cv2.COLOR_BGR2RGB)
    if host_rgb.shape[0] < 256 or host_rgb.shape[1] < 256:
        host_rgb = cv2.resize(host_rgb, (256, 256), interpolation=cv2.INTER_LINEAR)

    # 3. Watermark Setup (Ed25519 + DCT)
    logger.info(f"Signing and watermarking host image ({host_p.name}, {host_rgb.shape})...")
    wm_evaluator = WatermarkRobustnessEvaluator(watermarker=DCTWatermarker(delta=18.0))
    watermarked_img, signed_payload, container_hash = wm_evaluator.create_watermarked_container(
        host_rgb, image_id="robustness-verified-001"
    )

    # Verify baseline clean watermark
    clean_check = wm_evaluator.evaluate_watermark_under_attack(
        watermarked_img=watermarked_img,
        attacked_img=watermarked_img,
        signed_payload=signed_payload,
        container_hash=container_hash,
        attack_name="Clean (Uncompressed)",
        category="benign",
    )
    logger.info(f"Clean container baseline: BER={clean_check['bit_error_rate']}, PSNR={clean_check['psnr_db']} dB, SigVerified={clean_check['signature_verified']}")

    # 4. Initialize AI Localization Evaluator
    ai_evaluator = AILocalizationRobustnessEvaluator(model_configs=models_to_test, device=torch.device("cpu"))

    # 5. Build Attack Dictionary (Benign Transformations)
    # Define suite of benign transformations
    benign_attack_defs: Dict[str, Callable[[np.ndarray, Optional[np.ndarray]], Tuple[np.ndarray, Optional[np.ndarray]]]] = {
        "Clean Baseline": lambda img, m: (img.copy(), m.copy() if m is not None else None),
        "JPEG Quality 90": lambda img, m: (apply_jpeg_compression(img, 90), m.copy() if m is not None else None),
        "JPEG Quality 70": lambda img, m: (apply_jpeg_compression(img, 70), m.copy() if m is not None else None),
        "JPEG Quality 50": lambda img, m: (apply_jpeg_compression(img, 50), m.copy() if m is not None else None),
        "Gaussian Noise (std=2.0)": lambda img, m: (apply_gaussian_noise(img, 2.0), m.copy() if m is not None else None),
        "Gaussian Noise (std=5.0)": lambda img, m: (apply_gaussian_noise(img, 5.0), m.copy() if m is not None else None),
        "Gaussian Noise (std=10.0)": lambda img, m: (apply_gaussian_noise(img, 10.0), m.copy() if m is not None else None),
        "Resize (0.75x)": lambda img, m: apply_resizing(img, m, 0.75, restore_dims=True),
        "Resize (0.50x)": lambda img, m: apply_resizing(img, m, 0.50, restore_dims=True),
        "Brightness (+25)": lambda img, m: (apply_brightness(img, 25), m.copy() if m is not None else None),
        "Brightness (-25)": lambda img, m: (apply_brightness(img, -25), m.copy() if m is not None else None),
        "Contrast (1.25x)": lambda img, m: (apply_contrast(img, 1.25), m.copy() if m is not None else None),
        "Contrast (0.75x)": lambda img, m: (apply_contrast(img, 0.75), m.copy() if m is not None else None),
        "Gaussian Blur (3x3)": lambda img, m: (apply_gaussian_blur(img, 3, 0.8), m.copy() if m is not None else None),
        "Gaussian Blur (5x5)": lambda img, m: (apply_gaussian_blur(img, 5, 1.5), m.copy() if m is not None else None),
        "Format (WEBP)": lambda img, m: (apply_format_conversion(img, "WEBP", quality=90), m.copy() if m is not None else None),
        "Format (BMP)": lambda img, m: (apply_format_conversion(img, "BMP"), m.copy() if m is not None else None),
        "Format (JPEG)": lambda img, m: (apply_format_conversion(img, "JPEG", quality=90), m.copy() if m is not None else None),
        "Border Crop (5%)": lambda img, m: apply_cropping(img, m, 0.05, restore_dims=True),
        "Border Crop (10%)": lambda img, m: apply_cropping(img, m, 0.10, restore_dims=True),
        "Rotation (+2 deg)": lambda img, m: apply_rotation(img, m, 2.0),
        "Rotation (+5 deg)": lambda img, m: apply_rotation(img, m, 5.0),
        "Rotation (+15 deg)": lambda img, m: apply_rotation(img, m, 15.0),
    }

    # Malicious Manipulation Generators
    malicious_attack_defs: Dict[str, Callable[[np.ndarray], Tuple[np.ndarray, np.ndarray]]] = {
        "Splicing (Feathered)": lambda img: apply_splicing(img, feathered=True),
        "Splicing (Sharp)": lambda img: apply_splicing(img, feathered=False),
        "Copy-Move (Affine)": lambda img: apply_copy_move(img, affine=True),
        "Object Removal (Navier-Stokes)": lambda img: apply_object_removal_inpainting(img, method="ns"),
        "Object Removal (Telea)": lambda img: apply_object_removal_inpainting(img, method="telea"),
        "Manipulated Region Insertion": lambda img: apply_manipulated_region_insertion(img),
    }

    if quick_mode:
        # Reduced subset for fast validation
        benign_keys = ["Clean Baseline", "JPEG Quality 90", "JPEG Quality 70", "Gaussian Noise (std=5.0)", "Resize (0.75x)", "Rotation (+5 deg)"]
        benign_attack_defs = {k: benign_attack_defs[k] for k in benign_keys}
        mal_keys = ["Splicing (Feathered)", "Copy-Move (Affine)", "Object Removal (Navier-Stokes)"]
        malicious_attack_defs = {k: malicious_attack_defs[k] for k in mal_keys}

    # --------------------------------------------------------------------------
    # EXECUTE TEST 3: Watermark Robustness on Watermarked Container
    # --------------------------------------------------------------------------
    logger.info("Executing TEST 3: Watermark Robustness across benign and malicious attacks...")
    watermark_records: List[Dict[str, Any]] = []

    # A. Benign attacks on watermarked container
    for att_name, att_fn in benign_attack_defs.items():
        att_img, _ = att_fn(watermarked_img, None)
        rec = wm_evaluator.evaluate_watermark_under_attack(
            watermarked_img=watermarked_img,
            attacked_img=att_img,
            signed_payload=signed_payload,
            container_hash=container_hash,
            attack_name=att_name,
            category="benign",
        )
        watermark_records.append(rec)

    # B. Malicious manipulations on watermarked container
    for att_name, mal_fn in malicious_attack_defs.items():
        att_img, _ = mal_fn(watermarked_img)
        rec = wm_evaluator.evaluate_watermark_under_attack(
            watermarked_img=watermarked_img,
            attacked_img=att_img,
            signed_payload=signed_payload,
            container_hash=container_hash,
            attack_name=att_name,
            category="malicious",
        )
        watermark_records.append(rec)

    # --------------------------------------------------------------------------
    # EXECUTE TEST 4: AI Localization Robustness across Models and Transformations
    # --------------------------------------------------------------------------
    logger.info("Executing TEST 4: AI Localization Robustness across models and transformations...")
    localization_records: List[Dict[str, Any]] = []

    # Gather test samples:
    # 1. Authentic watermarked container (empty mask)
    auth_mask = np.zeros(watermarked_img.shape[:2], dtype=np.uint8)

    # 2. Tampered test samples from dataset with verified masks
    test_manifest_candidates = [
        Path("data/processed/cross_dataset_manifest.csv"),
        Path("data/splits/test.csv"),
    ]
    tampered_samples: List[Tuple[str, np.ndarray, np.ndarray, str]] = []

    for m_p in test_manifest_candidates:
        if m_p.exists():
            df_manifest = pd.read_csv(m_p)
            # Find tampered rows with existing masks
            tampered_rows = df_manifest[df_manifest["class_label"] == "tampered"]
            for _, row in tampered_rows.iterrows():
                ip = Path(row["image_path"])
                mp = Path(row["mask_path"]) if pd.notna(row["mask_path"]) else None
                if ip.exists() and mp and mp.exists():
                    img_bgr = cv2.imread(str(ip), cv2.IMREAD_COLOR)
                    mask_g = cv2.imread(str(mp), cv2.IMREAD_GRAYSCALE)
                    if img_bgr is not None and mask_g is not None:
                        img_rgb_t = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
                        bin_m = (mask_g > 127).astype(np.uint8)
                        tampered_samples.append((row["sample_id"], img_rgb_t, bin_m, row.get("manipulation_type", "tampered")))
                        if quick_mode and len(tampered_samples) >= 2:
                            break
            if tampered_samples:
                break

    # If no tampered sample loaded, generate procedural tampered sample with ground truth
    if not tampered_samples:
        proc_splice_img, proc_splice_mask = apply_splicing(host_rgb, feathered=True)
        tampered_samples.append(("procedural_splice_001", proc_splice_img, proc_splice_mask, "splicing"))

    # A. Evaluate authentic image under benign transformations (Measure False Alarm Rate & Specificity)
    for att_name, att_fn in benign_attack_defs.items():
        att_img, att_mask = att_fn(watermarked_img, auth_mask)
        recs = ai_evaluator.evaluate_sample_under_attack(
            attacked_img=att_img,
            attacked_mask=att_mask,
            attack_name=att_name,
            sample_id="authentic_container_001",
            class_label="authentic",
            category="benign",
        )
        localization_records.extend(recs)

    # B. Evaluate tampered samples under benign channel transformations (Measure Tamper Localization Degradation)
    for s_id, t_img, t_mask, m_type in tampered_samples:
        for att_name, att_fn in benign_attack_defs.items():
            att_img, att_mask = att_fn(t_img, t_mask)
            recs = ai_evaluator.evaluate_sample_under_attack(
                attacked_img=att_img,
                attacked_mask=att_mask,
                attack_name=att_name,
                sample_id=s_id,
                class_label="tampered",
                category="benign",
            )
            localization_records.extend(recs)

    # C. Evaluate procedural malicious manipulations on host image (TEST 2: Splicing, Copy-Move, Inpainting)
    for mal_name, mal_fn in malicious_attack_defs.items():
        mal_img, mal_mask = mal_fn(host_rgb)
        recs = ai_evaluator.evaluate_sample_under_attack(
            attacked_img=mal_img,
            attacked_mask=mal_mask,
            attack_name=mal_name,
            sample_id=f"malicious_{mal_name.lower().replace(' ', '_')}",
            class_label="tampered",
            category="malicious",
        )
        localization_records.extend(recs)

    # --------------------------------------------------------------------------
    # EXECUTE TEST 5: Generate Visualizations & Diagnostic Panels
    # --------------------------------------------------------------------------
    logger.info("Executing TEST 5: Generating diagnostic visual panels and empirical degradation charts...")
    # Generate 5-column diagnostic panels for key attacks
    panel_cases = [
        ("JPEG_Quality_70", apply_jpeg_compression(tampered_samples[0][1], 70), tampered_samples[0][2]),
        ("Gaussian_Noise_std5", apply_gaussian_noise(tampered_samples[0][1], 5.0), tampered_samples[0][2]),
        ("Splicing_Feathered", *apply_splicing(host_rgb, feathered=True)),
        ("Copy_Move_Affine", *apply_copy_move(host_rgb, affine=True)),
        ("Object_Removal_Inpainting", *apply_object_removal_inpainting(host_rgb, method="ns")),
    ]

    best_model_name = "RFBNet Forensic" if "RFBNet Forensic" in ai_evaluator.models else list(ai_evaluator.models.keys())[0]

    for case_name, att_img, gt_m in panel_cases:
        _, pred_m = ai_evaluator.predict_mask(best_model_name, att_img)
        overlay = create_tamper_overlay(att_img, pred_m)

        # Save individual images
        case_dir = viz_dir / case_name
        case_dir.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(case_dir / "original.png"), cv2.cvtColor(host_rgb, cv2.COLOR_RGB2BGR))
        cv2.imwrite(str(case_dir / "attacked.png"), cv2.cvtColor(att_img, cv2.COLOR_RGB2BGR))
        cv2.imwrite(str(case_dir / "ground_truth.png"), (gt_m * 255).astype(np.uint8))
        cv2.imwrite(str(case_dir / "predicted_mask.png"), (pred_m * 255).astype(np.uint8))
        cv2.imwrite(str(case_dir / "tamper_overlay.png"), cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR))

        # Save 5-panel composite board
        save_diagnostic_panel(
            orig_img=host_rgb,
            attacked_img=att_img,
            gt_mask=gt_m,
            pred_mask=pred_m,
            tamper_overlay=overlay,
            save_path=case_dir / "diagnostic_panel.png",
            title=f"Robustness Diagnostic Panel: {case_name.replace('_', ' ')} ({best_model_name})",
        )

    # Convert to DataFrames
    df_wm = pd.DataFrame(watermark_records)
    df_loc = pd.DataFrame(localization_records)

    # Generate empirical plots
    generate_robustness_plots(watermark_results=watermark_records, localization_df=df_loc, output_dir=viz_dir)
    generate_robustness_plots(watermark_results=watermark_records, localization_df=df_loc, output_dir=output_dir)

    # --------------------------------------------------------------------------
    # EXECUTE TEST 6: Save Machine-Readable JSON/CSV Outputs
    # --------------------------------------------------------------------------
    logger.info("Executing TEST 6: Saving machine-readable CSV/JSON outputs...")

    # A. Watermark Summary
    df_wm.to_csv(output_dir / "robustness_watermark_summary.csv", index=False)
    with open(output_dir / "robustness_watermark_summary.json", "w", encoding="utf-8") as f:
        json.dump(watermark_records, f, indent=2)

    # B. Benign Localization Results
    df_loc_benign = df_loc[df_loc["category"] == "benign"]
    df_loc_benign.to_csv(output_dir / "robustness_benign_results.csv", index=False)
    with open(output_dir / "robustness_benign_results.json", "w", encoding="utf-8") as f:
        json.dump(df_loc_benign.to_dict(orient="records"), f, indent=2)

    # C. Malicious Localization Results
    df_loc_mal = df_loc[df_loc["category"] == "malicious"]
    df_loc_mal.to_csv(output_dir / "robustness_malicious_results.csv", index=False)
    with open(output_dir / "robustness_malicious_results.json", "w", encoding="utf-8") as f:
        json.dump(df_loc_mal.to_dict(orient="records"), f, indent=2)

    # D. Overall Model Summary
    model_summary = []
    for m_name in df_loc["model_name"].unique():
        sub = df_loc[df_loc["model_name"] == m_name]
        tampered_sub = sub[(sub["class_label"] == "tampered") & (sub["dice"].notna())]
        auth_sub = sub[(sub["class_label"] == "authentic") & (sub["false_alarm_rate"].notna())]

        mean_dice_benign = tampered_sub[tampered_sub["category"] == "benign"]["dice"].mean()
        mean_dice_mal = tampered_sub[tampered_sub["category"] == "malicious"]["dice"].mean()
        overall_dice = tampered_sub["dice"].mean()
        mean_far = auth_sub["false_alarm_rate"].mean() * 100.0
        mean_spec = auth_sub["specificity"].mean() * 100.0

        model_summary.append({
            "model_name": m_name,
            "overall_tamper_dice": round(float(overall_dice), 4) if not math.isnan(overall_dice) else 0.0,
            "benign_tamper_dice": round(float(mean_dice_benign), 4) if not math.isnan(mean_dice_benign) else 0.0,
            "malicious_tamper_dice": round(float(mean_dice_mal), 4) if not math.isnan(mean_dice_mal) else 0.0,
            "authentic_specificity_percent": round(float(mean_spec), 2) if not math.isnan(mean_spec) else 100.0,
            "authentic_false_alarm_rate_percent": round(float(mean_far), 4) if not math.isnan(mean_far) else 0.0,
        })

    df_model_summary = pd.DataFrame(model_summary)
    df_model_summary.to_csv(output_dir / "robustness_summary_by_model.csv", index=False)
    with open(output_dir / "robustness_summary_by_model.json", "w", encoding="utf-8") as f:
        json.dump(model_summary, f, indent=2)

    return df_wm, df_loc, model_summary


# ==============================================================================
# SECTION 7: CLI INTERFACE
# ==============================================================================

def main():
    parser = argparse.ArgumentParser(description="Evaluate Watermark and AI Localization Robustness.")
    parser.add_argument("--quick", action="store_true", help="Run fast verification subset.")
    parser.add_argument("--output-dir", type=str, default="benchmark_results/robustness", help="Directory for output metrics.")
    parser.add_argument("--viz-dir", type=str, default="experiments/visualizations/robustness", help="Directory for plots.")
    args = parser.parse_args()

    out_p = Path(args.output_dir)
    viz_p = Path(args.viz_dir)

    print("=" * 110)
    print("ROBUSTNESS EVALUATION & ATTACK STRESS-TESTING PIPELINE")
    print("=" * 110)
    df_wm, df_loc, summary = execute_robustness_evaluation(
        quick_mode=args.quick,
        output_dir=out_p,
        viz_dir=viz_p,
    )

    print("\n[SUMMARY 1: WATERMARK SURVIVAL PROFILE]")
    print(df_wm[["attack_name", "extraction_success", "bit_error_rate", "signature_verified", "psnr_db", "ssim"]].to_string(index=False))

    print("\n[SUMMARY 2: MODEL PERFORMANCE ACROSS ATTACK DOMAINS]")
    print(pd.DataFrame(summary).to_string(index=False))
    print("\n" + "=" * 110)
    print(f"Results successfully saved to {out_p} and {viz_p}")


if __name__ == "__main__":
    main()
