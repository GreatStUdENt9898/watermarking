"""
API Router: Image Analysis, Watermarking, and Tamper Localization.
Endpoints for analyzing images, embedding invisible watermarks, and verifying container authenticity.
"""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import cv2
from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile

from inference import SUPPORTED_EXTENSIONS, run_folder_inference
from src.security.crypto import CryptoSigner, KeyManager, compute_image_sha256
from src.security.payload import AuthenticationPayload
from src.security.watermark.dct import DCTWatermarker
from src.utils.logger import get_logger
from src.web.schemas import (
    FullAnalysisResponse,
    TestFolderImageItem,
    TestFolderRunRequest,
    TestFolderRunResponse,
    WatermarkEmbedResponse,
)
from src.web.services.analysis_service import (
    ForensicAnalysisService,
    array_to_base64_png,
)

logger = get_logger("router_analyze")
router = APIRouter(prefix="/api", tags=["Analysis & Watermarking"])

# Initialize singleton analysis service
analysis_service = ForensicAnalysisService()


@router.post("/analyze", response_model=FullAnalysisResponse)
async def analyze_image_endpoint(
    file: UploadFile = File(..., description="Suspect image file to forensically analyze"),
    model_key: str = Form(default="mvss_net", description="Forensic model key from registry"),
    threshold: float = Form(default=0.9998, ge=0.01, le=0.9999, description="Decision threshold"),
    public_key_pem: Optional[str] = Form(default=None, description="Optional author public verification key (PEM format)"),
    reference_hash: Optional[str] = Form(default=None, description="Optional committed original image SHA-256 hash"),
):
    """Executes integrated cryptographic authentication and AI tamper localization on an uploaded image."""
    try:
        file_bytes = await file.read()
        image_rgb, metadata = analysis_service.validate_and_decode_upload(
            file_bytes=file_bytes,
            filename=file.filename or "upload.png",
            content_type=file.content_type,
        )

        result = analysis_service.analyze_image(
            image_rgb=image_rgb,
            metadata=metadata,
            model_key=model_key,
            threshold=threshold,
            public_key_pem=public_key_pem,
            reference_hash=reference_hash,
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Analysis failed unexpectedly: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error during image forensic analysis.")


@router.post("/watermark/embed", response_model=WatermarkEmbedResponse)
async def embed_watermark_endpoint(
    file: UploadFile = File(..., description="Original image to authenticate and watermark"),
    creator_id: str = Form(default="Abhay Gupta", description="Author, camera, or organization name"),
    private_key_pem: Optional[str] = Form(default=None, description="Optional Ed25519 private key PEM (if omitted, ephemeral keypair is generated)"),
):
    """Digitally signs an authentic image and embeds an invisible DCT watermark into the container."""
    try:
        file_bytes = await file.read()
        image_rgb, metadata = analysis_service.validate_and_decode_upload(
            file_bytes=file_bytes,
            filename=file.filename or "original.png",
            content_type=file.content_type,
        )

        # Keypair resolution
        pub_key = None
        if private_key_pem and private_key_pem.strip():
            try:
                priv_key = KeyManager.load_private_key(private_key_pem.strip().encode("utf-8"))
                pub_key = priv_key.public_key()
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Invalid private key PEM: {e}")
        else:
            default_priv_path = Path("keys/private_key.pem")
            default_pub_path = Path("keys/public_key.pem")
            if default_priv_path.exists() and default_pub_path.exists():
                try:
                    priv_key = KeyManager.load_private_key(default_priv_path)
                    pub_key = KeyManager.load_public_key(default_pub_path)
                except Exception:
                    priv_key, pub_key = KeyManager.generate_keypair()
            else:
                default_priv_path.parent.mkdir(parents=True, exist_ok=True)
                priv_key, pub_key = KeyManager.generate_keypair()
                KeyManager.save_private_key(priv_key, default_priv_path)
                KeyManager.save_public_key(pub_key, default_pub_path)

        orig_hash = compute_image_sha256(image_rgb)
        payload = AuthenticationPayload(
            integrity_hash=orig_hash,
            creator_id=creator_id,
        )
        signed_payload = CryptoSigner.sign_payload(payload, priv_key)

        watermarker = DCTWatermarker(delta=18.0)
        watermarked_rgb, stats = watermarker.embed(image_rgb, signed_payload)
        watermarked_hash = compute_image_sha256(watermarked_rgb)

        data_url = array_to_base64_png(watermarked_rgb)
        pub_pem = KeyManager.export_public_key_pem(pub_key) if pub_key else None

        return WatermarkEmbedResponse(
            image_id=signed_payload.image_id,
            creator_id=signed_payload.creator_id,
            timestamp=signed_payload.timestamp,
            original_sha256=orig_hash,
            watermarked_sha256=watermarked_hash,
            public_key_pem=pub_pem,
            psnr_db=stats["psnr_db"],
            ssim=stats["ssim"],
            capacity_bits=stats["capacity_bits"],
            method=stats["method"],
            watermarked_image_data_url=data_url,
            filename=f"watermarked_{metadata.filename}",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Watermark embedding failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error during watermark embedding.")


@router.get("/keys/default")
def get_default_public_key_endpoint():
    """Returns the default trusted authority public key in PEM format."""
    candidates = [
        Path("keys/public_key.pem"),
        Path("demo_keys/public_key.pem"),
    ]
    for c in candidates:
        if c.exists():
            try:
                with open(c, "r", encoding="utf-8") as f:
                    return {"public_key_pem": f.read().strip()}
            except Exception:
                pass
    return {"public_key_pem": None}


# ---------------------------------------------------------------------------
# Test Images Folder Inference Endpoints
# ---------------------------------------------------------------------------
@router.get("/test-folder/images", response_model=List[TestFolderImageItem])
def list_test_folder_images_endpoint(folder_path: str = "test_images"):
    """Lists all discovery candidate images currently present in the designated test folder."""
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        return []
    items = []
    for f in sorted(folder.iterdir()):
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS:
            if any(f.stem.endswith(sfx) for sfx in ["_heatmap", "_mask", "_overlay", "_panel"]):
                continue
            w, h = None, None
            try:
                img = cv2.imread(str(f))
                if img is not None:
                    h, w = img.shape[:2]
            except Exception:
                pass
            items.append(
                TestFolderImageItem(
                    filename=f.name,
                    file_size_bytes=f.stat().st_size,
                    width=w,
                    height=h,
                )
            )
    return items


@router.get("/test-folder/status")
def get_test_folder_status_endpoint(folder_path: str = "test_images"):
    """Checks the status of the test-image folder and returns latest inference run summary if present."""
    folder = Path(folder_path)
    img_count = 0
    if folder.exists() and folder.is_dir():
        img_count = sum(
            1
            for f in folder.iterdir()
            if f.is_file()
            and f.suffix.lower() in SUPPORTED_EXTENSIONS
            and not any(f.stem.endswith(s) for s in ["_heatmap", "_mask", "_overlay", "_panel"])
        )

    summary_p = Path("inference_output/batch_summary.json")
    has_summary = summary_p.exists()
    latest_summary = None
    if has_summary:
        try:
            with open(summary_p, "r", encoding="utf-8") as f:
                latest_summary = json.load(f)
        except Exception:
            pass

    return {
        "folder": str(folder),
        "exists": folder.exists(),
        "image_count": img_count,
        "has_recent_run": has_summary,
        "summary": latest_summary,
    }


@router.post("/test-folder/run", response_model=TestFolderRunResponse)
def run_test_folder_endpoint(req: TestFolderRunRequest):
    """Executes multi-model pixel-level forensic inference over all images in the designated test folder."""
    try:
        res = run_folder_inference(
            folder_path=req.folder_path,
            output_dir=Path("inference_output"),
            model_keys=req.model_keys,
            threshold=req.threshold,
        )
        return TestFolderRunResponse(
            status=res.get("status", "SUCCESS"),
            folder=res.get("folder", req.folder_path),
            images_found=res.get("images_found", 0),
            total_runs=res.get("total_runs", len(res.get("results", []))),
            results=res.get("results", []),
            summary_file_json=res.get("summary_file_json"),
            summary_file_csv=res.get("summary_file_csv"),
        )
    except Exception as e:
        logger.error(f"Error running folder inference: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

