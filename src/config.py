"""
Centralized environment configuration for AquaVerify AI (Group 56).
Loads safe defaults so the application is 100% reproducible out-of-the-box
without hardcoded secrets, while supporting `.env` overrides.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv(
        "APP_NAME",
        "AquaVerify AI — Freshwater Sampling & Lab-Result Validation Assistant",
    )
    app_env: str = os.getenv("APP_ENV", "development")
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))
    database_path: str = os.getenv(
        "DATABASE_PATH", str(PROJECT_ROOT / "data" / "aquaverify_group56.db")
    )
    auto_seed_db: bool = os.getenv("AUTO_SEED_DB", "true").lower() in {"1", "true", "yes"}
    llm_provider: str = os.getenv("LLM_PROVIDER", "offline").lower()
    llm_api_base: str = os.getenv("LLM_API_BASE", "http://127.0.0.1:11434/v1")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_model_id: str = os.getenv("LLM_MODEL_ID", "qwen2.5:3b")
    llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.1"))
    external_lims_mode: str = os.getenv("EXTERNAL_LIMS_MODE", "simulated").lower()


def get_settings() -> Settings:
    return Settings()
