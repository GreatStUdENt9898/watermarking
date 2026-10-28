"""
Integrated Self-Authenticating Digital Image Forensics Pipeline.
Unites invisible watermarking, cryptographic digital signatures (Ed25519),
SHA-256 integrity commitments, and AI-based pixel-level tamper localization.
"""
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from src.data.transforms import ForensicTransform
from src.models.base import BaseForensicModel
from src.models.registry import ModelRegistry
from src.security.crypto import compute_image_sha256, CryptoSigner, KeyManager
from src.security.payload import AuthenticationPayload
from src.security.verifier import (
    CryptographicVerificationResult,
    CryptographicVerifier,
    IntegrityStatus,
    SignatureStatus,
    WatermarkStatus,
)
from src.security.watermark.base import BaseWatermarker
from src.security.watermark.dct import DCTWatermarker
from src.utils.logger import get_logger

logger = get_logger("self_authenticating_pipeline")


class PipelineJointState(str, Enum):
    """Joint forensic state classifications spanning cryptographic provenance and AI localization."""

    VERIFIED_AUTHENTIC = "VERIFIED_AUTHENTIC"
    AUTHENTICATED_TAMPERED = "AUTHENTICATED_TAMPERED"
    INTEGRITY_MISMATCH_NO_LOCALIZATION = "INTEGRITY_MISMATCH_NO_LOCALIZATION"
    FORGERY_UNAUTHENTICATED_SOURCE = "FORGERY_UNAUTHENTICATED_SOURCE"
    UNWATERMARKED_CLEAN = "UNWATERMARKED_CLEAN"
    INVALID_SIGNATURE_CLEAN = "INVALID_SIGNATURE_CLEAN"
    INCONCLUSIVE = "INCONCLUSIVE"


@dataclass
class ForensicInspectionResult:
    """Complete integrated forensic evaluation result."""

    joint_state: PipelineJointState
    summary: str
    crypto_result: CryptographicVerificationResult
    ai_tamper_detected: bool
    tamper_ratio: float
    tamper_pixel_count: int
    probability_heatmap: np.ndarray
    predicted_mask: np.ndarray
    annotated_panel: Optional[np.ndarray] = None
    confidence_score: float = 0.0
    limitations: str = ""
    processing_time_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "joint_state": self.joint_state.value,
            "summary": self.summary,
            "ai_tamper_detected": self.ai_tamper_detected,
            "tamper_ratio": round(self.tamper_ratio, 6),
            "tamper_pixel_count": self.tamper_pixel_count,
            "confidence_score": round(self.confidence_score, 4),
            "processing_time_ms": round(self.processing_time_ms, 2),
            "limitations": self.limitations,
            "crypto_verification": self.crypto_result.to_dict(),
        }


class SelfAuthenticatingPipeline:
    """End-to-end self-authenticating digital image forensics pipeline."""

    def __init__(
        self,
        model: Optional[BaseForensicModel] = None,
        model_name: str = "mvss_net",
        checkpoint_path: Optional[Union[str, Path]] = None,
        watermarker: Optional[BaseWatermarker] = None,
        threshold: float = 0.9998,
        min_tamper_ratio: float = 0.02,
        device: Optional[torch.device] = None,
        target_size: Tuple[int, int] = (128, 128),
    ):
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.target_size = target_size
        self.threshold = threshold
        self.min_tamper_ratio = min_tamper_ratio
        self.watermarker = watermarker or DCTWatermarker(delta=18.0)
        self.verifier = CryptographicVerifier(watermarker=self.watermarker)

        # 1. Initialize or load AI localization model
        if model is not None:
            self.model = model.to(self.device)
        else:
            self.model = ModelRegistry.create(model_name).to(self.device)
            # Find default checkpoint if not provided
            if checkpoint_path is None:
                candidates = [
                    Path("experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt"),
                    Path("experiments/checkpoints/exp6_tversky_rot90_tau50/best.pt"),
                    Path("benchmark_results/checkpoints/mvss_net/best.pt"),
                ]
                for c in candidates:
                    if c.exists():
                        checkpoint_path = c
                        break

            if checkpoint_path and Path(checkpoint_path).exists():
                ckpt = torch.load(checkpoint_path, map_location=self.device)
                self.model.load_state_dict(ckpt["model_state_dict"])
                logger.info(f"Loaded localization weights for pipeline from {checkpoint_path}")
            else:
                logger.warning("No model checkpoint found on disk. Initializing with uncalibrated weights.")

        self.model.eval()
        self.transform = ForensicTransform(target_size=self.target_size, is_training=False)

    def sign_and_embed(
        self,
        image_rgb: np.ndarray,
        private_key: Any,
        creator_id: str = "creator",
        image_id: Optional[str] = None,
        save_manifest_path: Optional[Union[str, Path]] = None,
    ) -> Tuple[np.ndarray, AuthenticationPayload, Dict[str, Any]]:
        """Signs an original image and embeds the invisible authentication watermark.

        Workflow:
        1. Computes deterministic SHA-256 hash of original unwatermarked master image (H_orig).
        2. Detects capacity from image dimensions (adapts to MODE_LOCATOR for 128x128).
        3. Constructs and digitally signs AuthenticationPayload using Ed25519 private key.
        4. Invisibility embeds the signed payload into the container with closed-loop verification.
        5. Computes container distribution hash (H_container) and records in manifest.
        """
        h, w = image_rgb.shape[:2]
        capacity = self.watermarker.get_capacity_bits((h, w))
        payload_mode = 3 if capacity < 1096 else 2

        orig_hash = compute_image_sha256(image_rgb)
        payload = AuthenticationPayload(
            image_id=image_id or "",
            integrity_hash=orig_hash,
            creator_id=creator_id,
            version=payload_mode,
            image_width=w,
            image_height=h,
        )

        signed_payload = CryptoSigner.sign_payload(payload, private_key)
        watermarked_img, embed_stats = self.watermarker.embed(image_rgb, signed_payload)

        # Compute container hash after watermarking
        container_hash = compute_image_sha256(watermarked_img)
        signed_payload.container_hash = container_hash
        embed_stats["original_sha256"] = orig_hash
        embed_stats["container_sha256"] = container_hash
        embed_stats["payload_mode"] = "MODE_LOCATOR" if payload_mode == 3 else "MODE_COMPACT"

        if save_manifest_path:
            signed_payload.save_manifest(save_manifest_path)

        logger.info(
            f"Successfully authenticated image (ID: {signed_payload.image_id}, mode={signed_payload.version}): "
            f"PSNR={embed_stats['psnr_db']} dB, SSIM={embed_stats['ssim']:.4f}, "
            f"OrigHash={orig_hash[:12]}..., ContainerHash={container_hash[:12]}..."
        )

        return watermarked_img, signed_payload, embed_stats

    def inspect(
        self,
        image_rgb: np.ndarray,
        public_key: Optional[Any] = None,
        reference_hash: Optional[str] = None,
        manifest: Optional[Union[Dict[str, Any], Path, str]] = None,
        min_tamper_pixel_threshold: int = 15,
    ) -> ForensicInspectionResult:
        """Executes full integrated forensic analysis: cryptographic verification + AI localization."""
        t_start = time.perf_counter()
        h_orig, w_orig = image_rgb.shape[:2]

        # STEP A: Cryptographic Integrity Verification
        crypto_res = self.verifier.verify(
            image=image_rgb,
            public_key=public_key,
            reference_hash=reference_hash,
            manifest=manifest,
        )

        # STEP B: AI Tamper Localization
        img_tensor, _ = self.transform(image_rgb)
        img_tensor = img_tensor.unsqueeze(0).to(self.device)

        with torch.no_grad():
            prob_tensor = self.model.predict_probability(img_tensor)

        # Upscale probability map back to original image dimensions
        prob_np_small = prob_tensor[0, 0].cpu().numpy()
        prob_heatmap = cv2.resize(prob_np_small, (w_orig, h_orig), interpolation=cv2.INTER_LINEAR)
        pred_mask = (prob_heatmap >= self.threshold).astype(np.uint8)

        tamper_pixels = int(np.sum(pred_mask > 0))
        total_pixels = int(h_orig * w_orig)
        tamper_ratio = tamper_pixels / total_pixels
        ai_tamper_detected = (tamper_ratio >= self.min_tamper_ratio) and (
            tamper_pixels >= min_tamper_pixel_threshold
        )

        # STEP C: Joint State Classification Logic
        is_crypto_valid = crypto_res.is_fully_cryptographically_verified
        sig_valid = crypto_res.signature_status == SignatureStatus.VALID
        hash_match = crypto_res.integrity_status == IntegrityStatus.VERIFIED_MATCH
        wm_found = crypto_res.watermark_status == WatermarkStatus.FOUND_VALID

        if is_crypto_valid and not ai_tamper_detected:
            joint_state = PipelineJointState.VERIFIED_AUTHENTIC
            summary = "AUTHENTIC: Image is verified genuine by authorized cryptographic signature and integrity hash. No tampering detected."
            limitations = "Verified authentic. Low-level frequency signature and pixel content match original provenance."
        elif sig_valid and not hash_match and ai_tamper_detected:
            joint_state = PipelineJointState.AUTHENTICATED_TAMPERED
            summary = "TAMPERED (AUTHENTICATED SOURCE): Valid digital signature proves authorized creator origin, but content hash mismatched and AI localized manipulated pixels."
            limitations = "Provenance confirmed, but image was edited post-signing. Red regions indicate AI-localized forged pixels."
        elif sig_valid and not hash_match and not ai_tamper_detected:
            joint_state = PipelineJointState.INTEGRITY_MISMATCH_NO_LOCALIZATION
            summary = "CONTENT ALTERED (GLOBAL): Valid signature from creator, but integrity hash differs. AI detected no localized object splicing (consistent with global compression, re-encoding, or subtle global filter)."
            limitations = "Content altered globally without detectable localized object insertion or deletion."
        elif not wm_found and ai_tamper_detected:
            joint_state = PipelineJointState.FORGERY_UNAUTHENTICATED_SOURCE
            summary = "FORGERY DETECTED (UNVERIFIED): No valid watermark found. AI tamper localization identified suspicious manipulated regions."
            limitations = "Image lacks digital signature provenance. Tampering confirmed by neural feature forensics."
        elif not wm_found and not ai_tamper_detected:
            joint_state = PipelineJointState.UNWATERMARKED_CLEAN
            summary = "CLEAN UNPROTECTED IMAGE: No authentication watermark present. AI localization model did not detect pixel tampering."
            limitations = "Image appears visually genuine, but lack of cryptographic watermark means original provenance cannot be proven."
        elif not sig_valid and ai_tamper_detected:
            joint_state = PipelineJointState.FORGERY_UNAUTHENTICATED_SOURCE
            summary = "FORGERY (INVALID SIGNATURE): Watermark contains an invalid signature or corrupted payload, and AI localized manipulated pixels."
            limitations = "Cryptographic signature failed. Tampering detected by forensic localization."
        elif not sig_valid and not ai_tamper_detected:
            joint_state = PipelineJointState.INVALID_SIGNATURE_CLEAN
            summary = "INVALID SIGNATURE (CLEAN CONTENT): Watermark payload contains an invalid signature, but AI detected no obvious localized manipulation."
            limitations = "Signature verification rejected. Cannot trust author provenance."
        else:
            joint_state = PipelineJointState.INCONCLUSIVE
            summary = "INCONCLUSIVE: Conflicting cryptographic and localization forensic signals."
            limitations = "Further manual inspection required."

        # Compute confidence score
        if ai_tamper_detected:
            conf = float(np.mean(prob_heatmap[pred_mask > 0])) if tamper_pixels > 0 else 0.5
        else:
            conf = float(1.0 - np.mean(prob_heatmap))

        elapsed_ms = (time.perf_counter() - t_start) * 1000.0

        return ForensicInspectionResult(
            joint_state=joint_state,
            summary=summary,
            crypto_result=crypto_res,
            ai_tamper_detected=ai_tamper_detected,
            tamper_ratio=tamper_ratio,
            tamper_pixel_count=tamper_pixels,
            probability_heatmap=prob_heatmap,
            predicted_mask=pred_mask,
            confidence_score=conf,
            limitations=limitations,
            processing_time_ms=elapsed_ms,
        )

    def render_inspection_panel(
        self,
        image_rgb: np.ndarray,
        result: ForensicInspectionResult,
        output_path: Optional[Path] = None,
    ) -> Path:
        """Renders publication-grade 4-panel visual inspection board."""
        fig, axes = plt.subplots(1, 4, figsize=(18, 4.8), dpi=150)
        fig.patch.set_facecolor("#161616")

        title_color = "#E5E5E5"

        # Panel 1: Original Image with Provenance Box
        axes[0].imshow(image_rgb)
        axes[0].set_title("Container Image", color=title_color, fontsize=11, fontweight="bold", pad=8)
        axes[0].axis("off")

        # Panel 2: Cryptographic Certificate Text Box
        axes[1].set_facecolor("#1E1E1E")
        axes[1].axis("off")
        c = result.crypto_result
        cert_text = (
            f"CRYPTOGRAPHIC STATUS\n"
            f"------------------------------------\n"
            f"Watermark:  {c.watermark_status.value}\n"
            f"Signature:  {c.signature_status.value}\n"
            f"Integrity:  {c.integrity_status.value}\n"
            f"Verified:   {c.is_fully_cryptographically_verified}\n\n"
            f"Image ID:   {c.payload.image_id[:16] + '...' if c.payload else 'None'}\n"
            f"Creator:    {c.payload.creator_id if c.payload else 'None'}\n"
            f"Key ID:     {c.payload.public_key_id if c.payload else 'None'}\n"
            f"Algorithm:  {c.payload.sig_alg.upper() if c.payload else 'None'}\n\n"
            f"Commit Hash:\n{c.authenticated_integrity_hash[:32] + '...' if c.authenticated_integrity_hash else 'N/A'}\n\n"
            f"Current Hash:\n{c.current_image_hash[:32]}..."
        )
        box_color = "#00C853" if c.is_fully_cryptographically_verified else "#D50000" if c.signature_status == SignatureStatus.INVALID else "#FF9100"
        axes[1].text(
            0.05, 0.95, cert_text,
            transform=axes[1].transAxes,
            fontsize=8.5,
            family="monospace",
            color="#E0E0E0",
            verticalalignment="top",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="#262626", edgecolor=box_color, linewidth=1.5),
        )
        axes[1].set_title("Provenance & Cryptography", color=title_color, fontsize=11, fontweight="bold", pad=8)

        # Panel 3: AI Heatmap
        im3 = axes[2].imshow(result.probability_heatmap, cmap="inferno", vmin=0.0, vmax=1.0)
        axes[2].set_title("Tamper Probability Heatmap", color=title_color, fontsize=11, fontweight="bold", pad=8)
        axes[2].axis("off")
        cbar = fig.colorbar(im3, ax=axes[2], fraction=0.046, pad=0.04)
        cbar.ax.tick_params(colors="#AAAAAA", labelsize=8)

        # Panel 4: Tamper Overlay
        overlay = image_rgb.copy()
        mask_binary = (result.predicted_mask > 0)
        if np.any(mask_binary):
            # Highlight tampered pixels in red
            overlay[mask_binary] = (overlay[mask_binary] * 0.3 + np.array([240, 20, 20]) * 0.7).astype(np.uint8)

        axes[3].imshow(overlay)
        axes[3].set_title(
            f"Localization ({result.tamper_pixel_count:,} px / {result.tamper_ratio*100:.2f}%)",
            color=title_color,
            fontsize=11,
            fontweight="bold",
            pad=8,
        )
        axes[3].axis("off")

        # Super title
        state_color = "#00E676" if result.joint_state == PipelineJointState.VERIFIED_AUTHENTIC else "#FF1744" if "TAMPERED" in result.joint_state.value or "FORGERY" in result.joint_state.value else "#FFD600"
        fig.suptitle(
            f"STATE: [{result.joint_state.value}] - {result.summary}",
            color=state_color,
            fontsize=12,
            fontweight="bold",
            y=0.98,
        )

        plt.tight_layout(rect=[0, 0.04, 1, 0.94])
        save_path = output_path or Path("inference_output/inspection_panel.png")
        save_path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(save_path, facecolor=fig.get_facecolor(), edgecolor="none")
        plt.close(fig)

        logger.info(f"Forensic inspection panel saved to: {save_path}")
        return save_path
