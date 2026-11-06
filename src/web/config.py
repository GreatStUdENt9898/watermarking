"""
Configuration settings for the Web Application and API Service.
Enforces security limits, supported image formats, model checkpoint paths,
and storage directories.
"""
from pathlib import Path
from typing import Set

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent.parent
STATIC_DIR = Path(__file__).resolve().parent / "static"
TEMP_DIR = BASE_DIR / "data" / "temp_uploads"
REPORTS_DIR = BASE_DIR / "evaluation_results" / "reports"

# Ensure runtime directories exist
TEMP_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Upload & Security Limits
MAX_UPLOAD_SIZE_BYTES: int = 15 * 1024 * 1024  # 15 MB
MIN_IMAGE_DIM: int = 32
MAX_IMAGE_DIM: int = 4096

ALLOWED_IMAGE_EXTENSIONS: Set[str] = {
    ".png",
    ".jpg",
    ".jpeg",
    ".bmp",
    ".webp",
    ".tif",
    ".tiff",
}

ALLOWED_MIME_TYPES: Set[str] = {
    "image/png",
    "image/jpeg",
    "image/bmp",
    "image/webp",
    "image/tiff",
}

# Model and Checkpoint Configuration
DEFAULT_MODEL_KEY: str = "mvss_net"
DEFAULT_CHECKPOINT_PATH: Path = (
    BASE_DIR / "experiments" / "checkpoints_retrained" / "mvss_net_retrained" / "best.pt"
)
FALLBACK_CHECKPOINT_PATH: Path = (
    BASE_DIR / "experiments" / "checkpoints" / "exp7_optimized_tversky_rot90_tau9998" / "best.pt"
)
DEFAULT_THRESHOLD: float = 0.9998
MIN_TAMPER_RATIO: float = 0.02  # 2% tamper area threshold to suppress noise floor

# Data and Artifact Paths
MANIFEST_PATH: Path = BASE_DIR / "data" / "processed" / "dataset_manifest.csv"
VAL_SPLIT_PATH: Path = BASE_DIR / "data" / "splits" / "val.csv"
TEST_SPLIT_PATH: Path = BASE_DIR / "data" / "splits" / "test.csv"
LEADERBOARD_JSON_PATH: Path = BASE_DIR / "benchmark_results" / "benchmark_leaderboard.json"
TEST_LEADERBOARD_JSON_PATH: Path = BASE_DIR / "benchmark_results" / "test_set_leaderboard.json"
PER_MANIPULATION_JSON_PATH: Path = BASE_DIR / "benchmark_results" / "per_manipulation_breakdown.json"
WATERMARK_BENCHMARK_JSON_PATH: Path = (
    BASE_DIR / "benchmark_results" / "watermarking" / "watermark_benchmark_results.json"
)
EXP7_ERROR_ANALYSIS_PATH: Path = (
    BASE_DIR
    / "experiments"
    / "visualizations"
    / "exp7_optimized_tversky_rot90_tau9998"
    / "error_analysis_summary.json"
)
