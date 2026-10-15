"""
API Router: Report Generation & Download.
Endpoints for generating downloadable Markdown, JSON, and PDF forensic inspection reports.
"""
from fastapi import APIRouter, Body, HTTPException, Response

from src.web.schemas import FullAnalysisResponse
from src.web.services.report_service import ReportService

router = APIRouter(prefix="/api/reports", tags=["Forensic Reports"])


@router.post("/markdown")
def generate_markdown_report_endpoint(analysis: FullAnalysisResponse = Body(...)):
    """Generates a formatted Markdown report string from an analysis result."""
    md = ReportService.generate_markdown_report(analysis)
    return {"markdown": md}


@router.post("/download")
def download_report_endpoint(
    analysis: FullAnalysisResponse = Body(...),
    format: str = "markdown",
):
    """Generates and serves a downloadable file attachment (Markdown or JSON) of the forensic report."""
    if format.lower() == "json":
        content = ReportService.generate_json_report(analysis)
        media_type = "application/json"
        ext = "json"
    else:
        content = ReportService.generate_markdown_report(analysis)
        media_type = "text/markdown"
        ext = "md"

    filename = f"forensic_report_{analysis.analysis_id[:8]}.{ext}"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
