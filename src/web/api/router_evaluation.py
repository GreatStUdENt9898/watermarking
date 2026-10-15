"""
API Router: Research Evaluation.
Endpoints for reviewing ground-truth validation/test metrics, per-manipulation breakdowns,
and downloading CSV evaluation results.
"""
from fastapi import APIRouter, HTTPException, Query, Response

from src.web.schemas import ResearchEvaluationResponse
from src.web.services.evaluation_service import EvaluationService

router = APIRouter(prefix="/api/evaluation", tags=["Research Evaluation"])


@router.get("/metrics", response_model=ResearchEvaluationResponse)
def get_evaluation_metrics_endpoint(split: str = Query(default="val", pattern="^(val|test|train)$")):
    """Returns verified ground-truth evaluation metrics, confusion matrices, and per-sample diagnostics."""
    data = EvaluationService.get_evaluation_data(split=split)
    if not data:
        raise HTTPException(
            status_code=404,
            detail=f"Research evaluation results for split '{split}' not found on disk. Run experiments first.",
        )
    return data


@router.get("/export")
def export_evaluation_csv_endpoint(split: str = Query(default="val", pattern="^(val|test|train)$")):
    """Exports per-sample research evaluation results as a downloadable CSV file."""
    csv_content = EvaluationService.export_evaluation_csv(split=split)
    filename = f"forensic_evaluation_{split}.csv"
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
