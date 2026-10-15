"""
CLI Server Launcher: Starts the digital forensics web server.
Usage:
    python serve.py
    python serve.py --port 8000 --host 0.0.0.0 --reload
"""
import argparse
import sys
import uvicorn

from src.utils.logger import get_logger

logger = get_logger("serve_cli")


def main():
    parser = argparse.ArgumentParser(description="Launch the Digital Image Forensics Web Application")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host interface to bind to (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload on code modifications")
    parser.add_argument("--workers", type=int, default=1, help="Number of worker processes")
    args = parser.parse_args()

    print("\n" + "=" * 70)
    print(" SELF-AUTHENTICATING DIGITAL IMAGE FORENSICS WEB APPLICATION")
    print(" Researcher: Abhay Gupta (Reg No: 23BCI0101, SCOPE, VIT)")
    print("=" * 70)
    print(f" Web Dashboard:  http://{args.host}:{args.port}/")
    print(f" API Docs:       http://{args.host}:{args.port}/api/docs")
    print(f" ReDoc:          http://{args.host}:{args.port}/api/redoc")
    print("=" * 70 + "\n")

    uvicorn.run(
        "src.web.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        workers=args.workers,
        log_level="info",
    )


if __name__ == "__main__":
    main()
