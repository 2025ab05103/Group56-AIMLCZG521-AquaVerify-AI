"""
AquaVerify AI — Group 56 Startup Entrypoint.
Usage:
  python run.py                  # Starts FastAPI server + Web UI on http://127.0.0.1:8000
  python run.py --cli            # Starts interactive multi-turn terminal CLI
  python run.py --port 8080      # Custom port
"""

from __future__ import annotations

import argparse
import uvicorn

from src.api_ui.cli_client import run_interactive_cli
from src.config import get_settings


def main() -> None:
    settings = get_settings()
    parser = argparse.ArgumentParser(
        description="AquaVerify AI (Group 56) — Freshwater Sampling & Lab Validation Assistant"
    )
    parser.add_argument("--cli", action="store_true", help="Run interactive multi-turn CLI client")
    parser.add_argument("--host", default=settings.host, help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=settings.port, help="Bind port (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable uvicorn auto-reload")
    args = parser.parse_args()

    if args.cli:
        run_interactive_cli("cli-group56")
    else:
        uvicorn.run(
            "src.api_ui.app:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
        )


if __name__ == "__main__":
    main()
