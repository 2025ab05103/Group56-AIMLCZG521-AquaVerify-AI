"""
Member 4 Owned Unit Tests: tests/test_member4_api_ui.py
Author: KAPIL VERMA (Reg No: 2025AA05748 | Email: 2025aa05748@wilp.bits-pilani.ac.in)
Direct REST API, Team Roster Health Metadata, and Audit-Ledger Endpoint tests.
"""

from pathlib import Path
from fastapi.testclient import TestClient
from src.api_ui.app import create_app
from src.config import Settings


def test_health_endpoint_includes_group56_roster(tmp_path: Path) -> None:
    settings = Settings(database_path=str(tmp_path / "m4_health.db"), auto_seed_db=True)
    client = TestClient(create_app(settings))

    health = client.get("/api/v1/health").json()
    assert health["group"] == "Group 56"
    reg_nos = {m["reg_no"] for m in health["team_members"]}
    assert reg_nos == {"2025AB05103", "2025AA05451", "2025AA05052", "2025AA05748"}


def test_direct_rest_validation_endpoint(tmp_path: Path) -> None:
    settings = Settings(database_path=str(tmp_path / "m4_val.db"), auto_seed_db=True)
    client = TestClient(create_app(settings))

    val = client.post("/api/v1/validate/FW-2026-0102")
    assert val.status_code == 200
    assert val.json()["execution_status"] == "SUCCESS"
    assert val.json()["data"]["validation_status"] == "FLAGGED_OUT_OF_RANGE"


def test_audit_logs_endpoint_records_statuses(tmp_path: Path) -> None:
    settings = Settings(database_path=str(tmp_path / "m4_audit.db"), auto_seed_db=True)
    client = TestClient(create_app(settings))

    client.post("/api/v1/validate/FW-2026-0101")
    logs = client.get("/api/v1/audit-logs?limit=10")
    assert logs.status_code == 200
    assert logs.json()["count"] >= 1