"""
Member 4 Owned File: src/api_ui/app.py
Author: KAPIL VERMA (Reg No: 2025AA05748 | Email: 2025aa05748@wilp.bits-pilani.ac.in)
FastAPI Application Factory wiring SQLite Repository (Member 1 - MOHAN RAO D),
Freshwater Validation Engine (Member 2 - KRISHNAGOPAL RAJAGOPAL NAIR),
Conversational Dialogue Manager (Member 3 - PRANJAY GUPTA),
and Static Web Console + REST Routes (Member 4 - KAPIL VERMA).
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.config import Settings, get_settings
from src.database.db_manager import DatabaseManager
from src.database.seed_data import seed_initial_database
from src.nlu_dialogue.dialogue_manager import ConversationalDialogueManager
from src.validation.reconciler import FreshwaterValidationEngine
from .routes import router as api_router

STATIC_DIR = Path(__file__).resolve().parent / "static"


def create_app(custom_settings: Optional[Settings] = None) -> FastAPI:
    settings = custom_settings or get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=(
            "Group 56 Phase I Implementation — Context-Aware Freshwater Sampling & "
            "Laboratory-Result Validation Assistant (BITS Pilani WILP AIMLCZG521)."
        ),
    )

    db = DatabaseManager(settings.database_path)
    if settings.auto_seed_db:
        seed_initial_database(db, force_reset=False)

    validator = FreshwaterValidationEngine(db)
    dialogue_manager = ConversationalDialogueManager(
        db=db, validator=validator, settings=settings
    )

    app.state.settings = settings
    app.state.db = db
    app.state.validator = validator
    app.state.dialogue_manager = dialogue_manager

    app.include_router(api_router)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def serve_web_console() -> FileResponse:
        return FileResponse(str(STATIC_DIR / "index.html"))

    return app


app = create_app()
