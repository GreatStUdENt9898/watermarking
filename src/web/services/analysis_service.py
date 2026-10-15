"""
Analysis Service: Modular backend engine for image forensics.
Connects image validation, invisible watermark extraction, Ed25519 signature verification,
SHA-256 integrity verification, neural tamper localization, and diagnostic visualization.
"""
import base64
from datetime import datetime, timezone
import io
from pathlib import Path
import time
from typing import Any, Dict, Optional, Tuple
import uuid

import cv2
from fastapi import HTTPException, UploadFile
import numpy as np
from PIL import Image
import torch

from src.data.transforms import ForensicTransform
from src.models.base import BaseForensicModel
from src.models.registry import ModelRegistry
from src.security.crypto import KeyManager, compute_image_sha256
from src.security.pipeline import (
    ForensicInspectionResult,
    PipelineJointState,
    SelfAuthenticatingPipeline,
)
from src.security.verifier import (
    CryptographicVerificationResult,
    CryptographicVerifier,
    IntegrityStatus,
    SignatureStatus,
    WatermarkStatus,
)
from src.security.watermark.dct import DCTWatermarker
from src.utils.logger import get_logger
from src.web.config import (
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_MIME_TYPES,
    DEFAULT_CHECKPOINT_PATH,
    DEFAULT_MODEL_KEY,
    DEFAULT_THRESHOLD,
    FALLBACK_CHECKPOINT_PATH,
    MAX_IMAGE_DIM,
    MAX_UPLOAD_SIZE_BYTES,
    MIN_IMAGE_DIM,
    MIN_TAMPER_RATIO,
)
from src.web.schemas import (
    AILocalizationResultSchema,
    AuthorProvenance,
    CryptographicVerificationResultSchema,
    FullAnalysisResponse,
    ImageMetadataSchema,
)

logger = get_logger("analysis_service")


def array_to_base64_png(image_array: np.ndarray, is_bgr: bool = False) -> str:
    """Encodes a NumPy image array to a base64 PNG data URL."""
    if is_bgr:
        img_rgb = cv2.cvtColor(image_array, cv2.COLOR_BGR2RGB)
    else:
        img_rgb = image_array

    pil_img = Image.fromarray(img_rgb.astype(np.uint8))
    buffered = io.BytesIO()
    pil_img.save(buffered, format="PNG")
    b64_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{b64_str}"


def generate_color_heatmap(prob_map: np.ndarray) -> np.ndarray:
    """Converts a [0, 1] float probability map into a vibrant RGB JET heatmap."""
    prob_scaled = (np.clip(prob_map, 0.0, 1.0) * 255).astype(np.uint8)
    heatmap_bgr = cv2.applyColorMap(prob_scaled, cv2.COLORMAP_JET)
    return cv2.cvtColor(heatmap_bgr, cv2.COLOR_BGR2RGB)


def generate_forensic_overlay(image_rgb: np.ndarray, binary_mask: np.ndarray, alpha: float = 0.45) -> np.ndarray:
    """Overlays localized tampered regions in semi-transparent red on original image."""
    overlay = image_rgb.copy().astype(np.float32)
    tamper_indices = binary_mask > 0

    if np.any(tamper_indices):
        red_tint = np.array([255, 30, 30], dtype=np.float32)
        overlay[tamper_indices] = (
            (1.0 - alpha) * overlay[tamper_indices] + alpha * red_tint
        )

        # Draw crisp contour boundary around tampered zones
        contours, _ = cv2.findContours(binary_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        overlay_uint8 = np.clip(overlay, 0, 255).astype(np.uint8)
        cv2.drawContours(overlay_uint8, contours, -1, (255, 230, 0), 2)
        return overlay_uint8

    return np.clip(overlay, 0, 255).astype(np.uint8)


class ForensicAnalysisService:
    """Modular service orchestrating full image provenance and tamper localization inspection."""

    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.watermarker = DCTWatermarker(delta=18.0)
        self.default_public_key = self._load_default_public_key()
        self._loaded_models: Dict[str, BaseForensicModel] = {}

    def _load_default_public_key(self) -> Optional[Any]:
        """Loads default public verification key from keys/ if present."""
        candidates = [
            Path("keys/public_key.pem"),
            Path("demo_keys/public_key.pem"),
        ]
        for c in candidates:
            if c.exists():
                try:
                    return KeyManager.load_public_key(c)
                except Exception as e:
                    logger.warning(f"Could not load key from {c}: {e}")
        return None

    def validate_and_decode_upload(self, file_bytes: bytes, filename: str, content_type: Optional[str] = None) -> Tuple[np.ndarray, ImageMetadataSchema]:
        """Safely decodes and validates an uploaded image file."""
        if len(file_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty (0 bytes).")

        if len(file_bytes) > MAX_UPLOAD_SIZE_BYTES:
            max_mb = MAX_UPLOAD_SIZE_BYTES / (1024 * 1024)
            raise HTTPException(
                status_code=400,
                detail=f"File exceeds maximum allowed size of {max_mb:.1f} MB (uploaded {len(file_bytes)/(1024*1024):.2f} MB).",
            )

        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            allowed = ", ".join(sorted(ALLOWED_IMAGE_EXTENSIONS))
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file extension '{ext}'. Supported formats: {allowed}.",
            )

        if content_type and content_type not in ALLOWED_MIME_TYPES:
            logger.info(f"MIME type '{content_type}' for {filename} passed extension check.")

        # Decode via PIL to prevent buffer-overflow vulnerabilities
        try:
            pil_image = Image.open(io.BytesIO(file_bytes))
            pil_image.verify()  # Verify integrity
            # Reopen for actual processing
            pil_image = Image.open(io.BytesIO(file_bytes))
            img_rgb = np.array(pil_image.convert("RGB"))
        except Exception as e:
            logger.warning(f"Image decode failed for {filename}: {e}")
            raise HTTPException(status_code=400, detail="Invalid, malformed, or corrupted image bitstream.")

        h, w, c = img_rgb.shape
        if h < MIN_IMAGE_DIM or w < MIN_IMAGE_DIM:
            raise HTTPException(
                status_code=400,
                detail=f"Image dimensions ({w}x{h}) are below minimum required resolution ({MIN_IMAGE_DIM}x{MIN_IMAGE_DIM}).",
            )

        if h > MAX_IMAGE_DIM or w > MAX_IMAGE_DIM:
            raise HTTPException(
                status_code=400,
                detail=f"Image dimensions ({w}x{h}) exceed maximum allowed resolution ({MAX_IMAGE_DIM}x{MAX_IMAGE_DIM}).",
            )

        sha256_hash = compute_image_sha256(img_rgb)
        metadata = ImageMetadataSchema(
            filename=Path(filename).name,
            width=w,
            height=h,
            channels=c,
            file_size_bytes=len(file_bytes),
            sha256=sha256_hash,
            mime_type=content_type or f"image/{ext.lstrip('.')}",
        )

        return img_rgb, metadata

    def get_or_load_model(self, model_key: str, checkpoint_path: Optional[Path] = None) -> Tuple[Optional[BaseForensicModel], Optional[str]]:
        """Retrieves cached model or instantiates and loads weights from disk."""
        key = model_key.lower()

        # Find best available checkpoint prioritizing verified retrained weights
        ckpt_to_use = checkpoint_path
        if ckpt_to_use is None:
            retrained_path = Path(f"experiments/checkpoints_retrained/{key}_retrained/best.pt")
            if key == "mvss_net" and DEFAULT_CHECKPOINT_PATH.exists():
                ckpt_to_use = DEFAULT_CHECKPOINT_PATH
            elif retrained_path.exists():
                ckpt_to_use = retrained_path
            elif Path(f"benchmark_results/checkpoints/{key}/best.pt").exists():
                ckpt_to_use = Path(f"benchmark_results/checkpoints/{key}/best.pt")
            elif FALLBACK_CHECKPOINT_PATH.exists() and key == "mvss_net":
                ckpt_to_use = FALLBACK_CHECKPOINT_PATH

        cache_id = f"{key}_{str(ckpt_to_use)}"
        if cache_id in self._loaded_models:
            return self._loaded_models[cache_id], str(ckpt_to_use) if ckpt_to_use else None

        try:
            model = ModelRegistry.create(key).to(self.device)
            if ckpt_to_use and ckpt_to_use.exists():
                ckpt = torch.load(ckpt_to_use, map_location=self.device)
                state_dict = ckpt.get("model_state_dict", ckpt)
                if hasattr(model, "load_checkpoint_weights"):
                    model.load_checkpoint_weights(state_dict)
                else:
                    try:
                        model.load_state_dict(state_dict)
                    except Exception:
                        model.load_state_dict(state_dict, strict=False)
                logger.info(f"Successfully loaded weights for '{key}' from {ckpt_to_use}")
            else:
                logger.warning(f"No checkpoint file found for '{key}'. Using initialized architecture.")

            model.eval()
            self._loaded_models[cache_id] = model
            return model, str(ckpt_to_use) if ckpt_to_use else "uncalibrated_weights"
        except Exception as e:
            logger.error(f"Failed to instantiate or load model '{key}': {e}")
            return None, None

    def analyze_image(
        self,
        image_rgb: np.ndarray,
        metadata: ImageMetadataSchema,
        model_key: str = DEFAULT_MODEL_KEY,
        threshold: float = DEFAULT_THRESHOLD,
        public_key_pem: Optional[str] = None,
        reference_hash: Optional[str] = None,
    ) -> FullAnalysisResponse:
        """Executes full integrated analysis separating cryptographic and neural forensic signals."""
        t_start = time.perf_counter()
        analysis_id = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()
        orig_h, orig_w = image_rgb.shape[:2]

        # ---------------------------------------------------------
        # STEP 1: Cryptographic Authentication Subsystem
        # ---------------------------------------------------------
        pub_key = None
        if public_key_pem and public_key_pem.strip():
            try:
                pub_key = KeyManager.load_public_key(public_key_pem.strip().encode("utf-8"))
            except Exception as e:
                logger.warning(f"Failed to parse user-supplied public key PEM: {e}")
        if pub_key is None:
            pub_key = self._load_default_public_key()

        verifier = CryptographicVerifier(watermarker=self.watermarker, public_key=pub_key)
        crypto_res: CryptographicVerificationResult = verifier.verify(
            image=image_rgb,
            public_key=pub_key,
            reference_hash=reference_hash,
        )

        author_prov = None
        if crypto_res.payload is not None:
            author_prov = AuthorProvenance(
                image_id=crypto_res.payload.image_id,
                creator_id=crypto_res.payload.creator_id,
                timestamp=crypto_res.payload.timestamp,
                public_key_id=crypto_res.payload.public_key_id,
                sig_alg=crypto_res.payload.sig_alg,
            )

        crypto_schema = CryptographicVerificationResultSchema(
            watermark_status=crypto_res.watermark_status.value,
            signature_status=crypto_res.signature_status.value,
            integrity_status=crypto_res.integrity_status.value,
            current_image_hash=crypto_res.current_image_hash,
            authenticated_integrity_hash=crypto_res.authenticated_integrity_hash,
            is_fully_cryptographically_verified=crypto_res.is_fully_cryptographically_verified,
            author_provenance=author_prov,
            assessment=crypto_res.limitations,
            limitations=(
                "Cryptographic verification bounds: A valid signature and matching hash prove original bit-exact "
                "container provenance. An empty AI mask alone does not prove authenticity."
            ),
        )

        # ---------------------------------------------------------
        # STEP 2: AI Tamper Localization Subsystem
        # ---------------------------------------------------------
        model, ckpt_id = self.get_or_load_model(model_key)
        ai_result: Optional[AILocalizationResultSchema] = None
        ai_tamper_detected = False
        prob_heatmap = np.zeros((orig_h, orig_w), dtype=np.float32)
        binary_mask = np.zeros((orig_h, orig_w), dtype=np.uint8)

        if model is not None:
            t_infer_start = time.perf_counter()
            transform = ForensicTransform(target_size=(128, 128), is_training=False)
            img_tensor, _ = transform(image_rgb)
            img_tensor = img_tensor.unsqueeze(0).to(self.device)

            with torch.no_grad():
                prob_tensor = model.predict_probability(img_tensor)

            t_infer_ms = (time.perf_counter() - t_infer_start) * 1000.0
            prob_small = prob_tensor[0, 0].cpu().numpy()
            prob_heatmap = cv2.resize(prob_small, (orig_w, orig_h), interpolation=cv2.INTER_LINEAR)
            binary_mask = (prob_heatmap >= threshold).astype(np.uint8)

            tamper_pixels = int(np.sum(binary_mask > 0))
            total_pixels = orig_h * orig_w
            tamper_ratio = tamper_pixels / total_pixels
            ai_tamper_detected = (tamper_ratio >= MIN_TAMPER_RATIO) and (tamper_pixels >= 15)
            mean_conf = float(np.mean(prob_heatmap[binary_mask > 0])) if tamper_pixels > 0 else 0.0

            color_heatmap = generate_color_heatmap(prob_heatmap)
            overlay_rgb = generate_forensic_overlay(image_rgb, binary_mask)
            mask_rgb = np.stack([binary_mask * 255] * 3, axis=2)

            ai_result = AILocalizationResultSchema(
                model_name=model_key,
                architecture=getattr(model, "architecture_name", model_key.upper()),
                checkpoint_identifier=ckpt_id or "uncalibrated",
                threshold=threshold,
                tamper_detected=ai_tamper_detected,
                tamper_pixels=tamper_pixels,
                tamper_ratio=round(tamper_ratio, 4),
                mean_tamper_confidence=round(mean_conf, 4),
                inference_latency_ms=round(t_infer_ms, 2),
                heatmap_data_url=array_to_base64_png(color_heatmap),
                mask_data_url=array_to_base64_png(mask_rgb),
                overlay_data_url=array_to_base64_png(overlay_rgb),
            )
        else:
            overlay_rgb = image_rgb

        # ---------------------------------------------------------
        # STEP 3: Multi-Tiered Joint State Classification
        # ---------------------------------------------------------
        is_crypto_valid = crypto_res.is_fully_cryptographically_verified
        sig_valid = crypto_res.signature_status == SignatureStatus.VALID
        hash_match = crypto_res.integrity_status == IntegrityStatus.VERIFIED_MATCH
        wm_found = crypto_res.watermark_status == WatermarkStatus.FOUND_VALID

        if model is None:
            joint_state = "MODEL_UNAVAILABLE"
            verdict_summary = "INFERENCE BLOCKED: Model unavailable or failed to initialize."
            forensic_assessment = "Cryptographic analysis completed, but AI localization model could not be executed."
            limitations = "Check model checkpoint availability."
        elif is_crypto_valid and not ai_tamper_detected:
            joint_state = PipelineJointState.VERIFIED_AUTHENTIC.value
            verdict_summary = "AUTHENTIC: Image is verified genuine by authorized cryptographic signature and integrity hash. No tampering detected."
            forensic_assessment = "Complete provenance match. Low-level frequency signature and pixel content match original provenance."
            limitations = "Cryptographically verified authentic container."
        elif sig_valid and not hash_match and ai_tamper_detected:
            joint_state = PipelineJointState.AUTHENTICATED_TAMPERED.value
            verdict_summary = "TAMPERED (AUTHENTICATED SOURCE): Valid digital signature confirms creator, but content hash differs and AI localized manipulated pixels."
            forensic_assessment = "Provenance confirmed, but container was altered post-signing. Red regions indicate localized forged pixels."
            limitations = "Author signature authentic; pixel content tampered."
        elif sig_valid and not hash_match and not ai_tamper_detected:
            joint_state = PipelineJointState.INTEGRITY_MISMATCH_NO_LOCALIZATION.value
            verdict_summary = "CONTENT ALTERED (GLOBAL): Valid creator signature, but integrity hash differs. No localized object manipulation detected."
            forensic_assessment = "Content altered globally without detectable localized object splicing (consistent with re-compression or global filter)."
            limitations = "Integrity mismatch without localized object insertion."
        elif not wm_found and ai_tamper_detected:
            joint_state = PipelineJointState.FORGERY_UNAUTHENTICATED_SOURCE.value
            verdict_summary = "FORGERY DETECTED: No valid watermark found. AI tamper localization identified suspicious manipulated regions."
            forensic_assessment = "Image lacks digital signature provenance. Tampering confirmed by neural feature forensics."
            limitations = "Unauthenticated source with localized tampering."
        elif not wm_found and not ai_tamper_detected:
            joint_state = PipelineJointState.UNWATERMARKED_CLEAN.value
            verdict_summary = "CLEAN UNPROTECTED IMAGE: No authentication watermark present. AI localization model did not detect pixel tampering."
            forensic_assessment = "Image appears visually genuine, but lack of cryptographic watermark means original provenance cannot be proven."
            limitations = "Visual appearance clean, but unauthenticated."
        elif not sig_valid and ai_tamper_detected:
            joint_state = PipelineJointState.FORGERY_UNAUTHENTICATED_SOURCE.value
            verdict_summary = "FORGERY (INVALID SIGNATURE): Watermark contains invalid signature, and AI localized manipulated pixels."
            forensic_assessment = "Cryptographic signature rejected. Tampering detected by forensic localization."
            limitations = "Counterfeit or invalid signature with localized manipulation."
        elif not sig_valid and not ai_tamper_detected:
            joint_state = PipelineJointState.INVALID_SIGNATURE_CLEAN.value
            verdict_summary = "INVALID SIGNATURE (CLEAN CONTENT): Watermark payload signature failed, but AI detected no obvious localized manipulation."
            forensic_assessment = "Signature verification rejected. Cannot trust author provenance."
            limitations = "Signature rejected; pixel content visually clean."
        else:
            joint_state = PipelineJointState.INCONCLUSIVE.value
            verdict_summary = "INCONCLUSIVE: Conflicting cryptographic and localization forensic signals."
            forensic_assessment = "Signals require further manual forensic investigation."
            limitations = "Ambiguous forensic result."

        # Generate 4-panel diagnostic board
        pipeline = SelfAuthenticatingPipeline(model=model)
        forensic_res = ForensicInspectionResult(
            joint_state=PipelineJointState(joint_state) if joint_state in [s.value for s in PipelineJointState] else PipelineJointState.INCONCLUSIVE,
            summary=verdict_summary,
            crypto_result=crypto_res,
            ai_tamper_detected=ai_tamper_detected,
            tamper_ratio=tamper_ratio if model else 0.0,
            tamper_pixel_count=tamper_pixels if model else 0,
            probability_heatmap=prob_heatmap,
            predicted_mask=binary_mask,
            confidence_score=mean_conf if model else 0.5,
            limitations=limitations,
            processing_time_ms=round(t_infer_ms, 2) if model else 0.0,
        )
        temp_panel = Path("inference_output") / f"panel_{analysis_id}.png"
        board_b64 = None
        try:
            pipeline.render_inspection_panel(image_rgb=image_rgb, result=forensic_res, output_path=temp_panel)
            if temp_panel.exists():
                with open(temp_panel, "rb") as f:
                    board_b64 = "data:image/png;base64," + base64.b64encode(f.read()).decode("utf-8")
                temp_panel.unlink(missing_ok=True)
        except Exception as e:
            logger.warning(f"Could not render 4-panel inspection board: {e}")

        return FullAnalysisResponse(
            analysis_id=analysis_id,
            timestamp=now_iso,
            image_metadata=metadata,
            original_preview_data_url=array_to_base64_png(image_rgb),
            joint_state=joint_state,
            verdict_summary=verdict_summary,
            forensic_assessment=forensic_assessment,
            limitations=limitations,
            cryptographic_verification=crypto_schema,
            ai_localization=ai_result,
            inspection_board_data_url=board_b64,
        )
