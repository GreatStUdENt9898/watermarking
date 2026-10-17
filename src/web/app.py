"""
Main FastAPI Web Application.
Connects all modular forensic services, mounts the responsive frontend dashboard,
enforces security limits, and serves the REST API.
"""
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from src.utils.logger import get_logger
from src.web.api.router_analyze import router as analyze_router
from src.web.api.router_evaluation import router as eval_router
from src.web.api.router_models import router as models_router
from src.web.api.router_reports import router as reports_router
from src.web.config import STATIC_DIR

logger = get_logger("web_app")


def create_app() -> FastAPI:
    """Application factory for the digital image forensics web server."""
    app = FastAPI(
        title="Self-Authenticating Digital Image Forensics System",
        description=(
            "Cryptographic provenance verification and AI-based pixel-level tamper localization. "
            "Academic Project by Abhay Gupta (Reg No: 23BCI0101, School of Computer Science & Engineering, VIT)."
        ),
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )

    # CORS configuration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Global sanitized exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception on {request.url.path}: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred while processing the forensic request."},
        )

    # Register API Routers
    app.include_router(analyze_router)
    app.include_router(models_router)
    app.include_router(eval_router)
    app.include_router(reports_router)

    # Health check endpoint
    @app.get("/api/health")
    def health_check():
        return {
            "status": "healthy",
            "system": "Self-Authenticating Image Forensics",
            "version": "1.0.0",
            "author": "Abhay Gupta (23BCI0101)",
        }

    # Mount static assets
    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    # Mount inference outputs and test images for direct inspection
    out_dir = Path("inference_output")
    out_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/inference_output", StaticFiles(directory=str(out_dir)), name="inference_output")

    test_dir = Path("test_images")
    test_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/test_images", StaticFiles(directory=str(test_dir)), name="test_images")

    # Serve Single-Page Frontend Dashboard
    @app.get("/")
    def index():
        index_file = STATIC_DIR / "index.html"
        if index_file.exists():
            return FileResponse(str(index_file))
        return {
            "message": "Self-Authenticating Image Forensics API is online. Static UI file not found. Visit /api/docs for API documentation."
        }

    return app


app = create_app()
