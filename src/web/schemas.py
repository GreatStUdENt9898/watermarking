"""
Pydantic Request and Response Schemas for the Web API.
Provides strict validation, serialization, and OpenAPI documentation for
all image forensics, cryptographic authentication, and benchmarking endpoints.
"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Cryptographic Schemas
# ---------------------------------------------------------------------------
class AuthorProvenance(BaseModel):
    image_id: str = Field(..., description="Unique UUID of the authentic image")
    creator_id: str = Field(..., description="Author, camera, or organization identifier")
    timestamp: str = Field(..., description="ISO 8601 UTC creation timestamp")
    public_key_id: str = Field(..., description="Fingerprint prefix of the signing public key")
    sig_alg: str = Field(default="ed25519", description="Cryptographic digital signature algorithm")


class CryptographicVerificationResultSchema(BaseModel):
    watermark_status: str = Field(..., description="FOUND_VALID, FOUND_CORRUPTED, or NOT_FOUND")
    signature_status: str = Field(..., description="VALID, INVALID, MISSING, or UNTRUSTED_KEY")
    integrity_status: str = Field(..., description="VERIFIED_MATCH, HASH_MISMATCH, or UNVERIFIED_NO_PAYLOAD")
    current_image_hash: str = Field(..., description="SHA-256 hash of the received image container")
    authenticated_integrity_hash: Optional[str] = Field(None, description="SHA-256 hash committed in payload")
    is_fully_cryptographically_verified: bool = Field(..., description="True if signature & hash match authentic provenance")
    author_provenance: Optional[AuthorProvenance] = Field(None, description="Signed author metadata if available")
    assessment: str = Field(..., description="Forensic provenance assessment")
    limitations: str = Field(..., description="Explicit cryptographic boundaries and caveats")


# ---------------------------------------------------------------------------
# AI Tamper Localization Schemas
# ---------------------------------------------------------------------------
class AILocalizationResultSchema(BaseModel):
    model_name: str = Field(..., description="Model key from registry (e.g., mvss_net, unet)")
    architecture: str = Field(..., description="Human-readable model architecture description")
    checkpoint_identifier: str = Field(..., description="Checkpoint name or path used for inference")
    threshold: float = Field(..., description="Decision threshold applied to generate binary mask")
    tamper_detected: bool = Field(..., description="True if localized tamper exceeds noise threshold")
    tamper_pixels: int = Field(..., description="Number of predicted manipulated pixels")
    tamper_ratio: float = Field(..., description="Fraction of image area flagged as manipulated")
    mean_tamper_confidence: float = Field(..., description="Mean neural probability over tampered region")
    inference_latency_ms: float = Field(..., description="Model forward pass latency in milliseconds")
    heatmap_data_url: str = Field(..., description="Base64 encoded PNG probability heatmap")
    mask_data_url: str = Field(..., description="Base64 encoded PNG thresholded binary mask")
    overlay_data_url: str = Field(..., description="Base64 encoded PNG tamper overlay on original image")


# ---------------------------------------------------------------------------
# Comprehensive Analysis Response Schema
# ---------------------------------------------------------------------------
class ImageMetadataSchema(BaseModel):
    filename: str
    width: int
    height: int
    channels: int
    file_size_bytes: int
    sha256: str
    mime_type: str


class FullAnalysisResponse(BaseModel):
    analysis_id: str = Field(..., description="Unique UUID for this analysis session")
    timestamp: str = Field(..., description="ISO 8601 UTC timestamp of analysis")
    image_metadata: ImageMetadataSchema
    original_preview_data_url: str = Field(..., description="Base64 encoded PNG of input image")
    joint_state: str = Field(..., description="Forensic joint state (e.g. VERIFIED_AUTHENTIC, AUTHENTICATED_TAMPERED)")
    verdict_summary: str = Field(..., description="High-level human-readable verdict headline")
    forensic_assessment: str = Field(..., description="Detailed technical breakdown of findings")
    limitations: str = Field(..., description="Explicit scientific caveats and guardrails")
    cryptographic_verification: CryptographicVerificationResultSchema
    ai_localization: Optional[AILocalizationResultSchema] = Field(None, description="Neural localization results if available")
    inspection_board_data_url: Optional[str] = Field(None, description="4-panel forensic diagnostic board")


# ---------------------------------------------------------------------------
# Model Registry & Benchmarking Schemas
# ---------------------------------------------------------------------------
class ModelInfoSchema(BaseModel):
    model_key: str
    architecture: str
    family: str
    is_official: bool
    is_baseline: bool
    is_selected: bool
    selection_criterion: Optional[str] = None
    is_available: bool
    checkpoint_path: Optional[str] = None
    total_params: int
    param_memory_mb: float
    default_threshold: float = 0.5


class LeaderboardEntrySchema(BaseModel):
    model_key: str
    architecture: str
    family: str
    is_official: bool
    total_params: int
    param_memory_mb: float
    inference_latency_ms: Optional[float] = None
    throughput_fps: Optional[float] = None
    val_dice: Optional[float] = None
    val_iou: Optional[float] = None
    val_precision: Optional[float] = None
    val_recall: Optional[float] = None
    val_f1: Optional[float] = None
    val_specificity: Optional[float] = None
    false_alarm_rate: Optional[float] = None
    pixel_roc_auc: Optional[float] = None
    eval_split: str = "val"
    input_resolution: str = "128x128"
    threshold: Optional[float] = 0.5
    status: str = "Evaluated"
    evaluation_timestamp: Optional[str] = None
    checkpoint_id: Optional[str] = None
    checkpoint_path: Optional[str] = None
    has_checkpoint: bool = True
    training_stage: Optional[str] = None
    provenance_notes: Optional[str] = None


class PerManipulationMetricsSchema(BaseModel):
    sample_count: int
    mean_dice: float
    mean_recall: float
    mean_precision: float
    tp_pixels: int
    fp_pixels: int
    fn_pixels: int
    tn_pixels: int


class BenchmarkOverviewResponse(BaseModel):
    leaderboard: List[LeaderboardEntrySchema]
    per_manipulation: Dict[str, Any]
    selected_model_key: str
    selected_model_reason: str
    total_models_evaluated: int


# ---------------------------------------------------------------------------
# Watermarking Studio Schemas
# ---------------------------------------------------------------------------
class WatermarkEmbedResponse(BaseModel):
    image_id: str
    creator_id: str
    timestamp: str
    original_sha256: str
    watermarked_sha256: str
    public_key_pem: Optional[str] = None
    psnr_db: float
    ssim: float
    capacity_bits: int
    method: str
    watermarked_image_data_url: str
    filename: str


class WatermarkBenchmarkReportSchema(BaseModel):
    methods: List[Dict[str, Any]]
    attack_matrix: List[Dict[str, Any]]
    recommendation: str


# ---------------------------------------------------------------------------
# Research Evaluation Schemas
# ---------------------------------------------------------------------------
class ResearchSampleResultSchema(BaseModel):
    sample_id: str
    manipulation_type: str
    class_label: str
    dice: float
    iou: float
    precision: float
    recall: float
    f1: float
    specificity: float
    tp_pixels: int
    fp_pixels: int
    fn_pixels: int
    tn_pixels: int
    has_tamper: bool


class ResearchEvaluationResponse(BaseModel):
    model_name: str
    split: str
    threshold: float
    total_samples: int
    aggregate_metrics: Dict[str, float]
    per_manipulation_breakdown: Dict[str, Any]
    samples: List[ResearchSampleResultSchema]


# ---------------------------------------------------------------------------
# Test Folder Inference Schemas
# ---------------------------------------------------------------------------
class TestFolderImageItem(BaseModel):
    filename: str
    file_size_bytes: int
    width: Optional[int] = None
    height: Optional[int] = None


class TestFolderRunRequest(BaseModel):
    folder_path: str = Field(default="test_images", description="Relative or absolute path to test images folder")
    model_keys: Optional[List[str]] = Field(default=None, description="List of model keys or None for all")
    threshold: Optional[float] = Field(default=None, description="Optional override threshold (None for calibrated)")


class TestFolderRunResponse(BaseModel):
    status: str
    folder: str
    images_found: int
    total_runs: int
    results: List[Dict[str, Any]]
    summary_file_json: Optional[str] = None
    summary_file_csv: Optional[str] = None

