"""
API Router: Model Registry & Benchmarks.
Endpoints for enumerating registered forensic models, inspecting leaderboard results,
and accessing empirical quality/robustness benchmarks.
"""
from typing import Any, Dict, List
from fastapi import APIRouter

from src.web.schemas import (
    BenchmarkOverviewResponse,
    ModelInfoSchema,
)
from src.web.services.model_service import ModelService

router = APIRouter(prefix="/api", tags=["Models & Benchmarks"])


@router.get("/models", response_model=List[ModelInfoSchema])
def list_models_endpoint():
    """Returns all registered forensic architectures with checkpoint availability and parameter metadata."""
    return ModelService.get_registered_models()


@router.get("/benchmarks/leaderboard", response_model=BenchmarkOverviewResponse)
def get_leaderboard_endpoint():
    """Returns empirical benchmark metrics and leaderboard rankings across all trained model families."""
    return ModelService.get_leaderboard_data()


@router.get("/benchmarks/leaderboard-test", response_model=Any)
def get_test_leaderboard_endpoint():
    """Returns empirical held-out test split benchmark metrics and 0-100 forensic scores."""
    return ModelService.get_test_leaderboard_data()


@router.get("/benchmarks/watermarking", response_model=Any)
def get_watermarking_benchmark_endpoint():
    """Returns empirical imperceptibility and robustness benchmarks across DCT, DWT, and LSB under 10 attacks."""
    return ModelService.get_watermarking_benchmark_data()
