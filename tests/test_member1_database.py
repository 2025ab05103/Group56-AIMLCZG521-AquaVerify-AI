"""
Member 1 Owned Unit Tests: tests/test_member1_database.py
Author: MOHAN RAO D (Reg No: 2025AB05103 | Email: 2025ab05103@wilp.bits-pilani.ac.in) — Coordinator
Direct unit tests for SQLite WAL persistence, foreign-key integrity, duplicate/orphan guards,
and ActionExecutionStatus audit logging in `src/database/`.
"""

from __future__ import annotations

from pathlib import Path

from src.database.db_manager import DatabaseManager
from src.database.schemas import ActionExecutionStatus, FieldSampleRecord, LabResultRecord
from src.database.seed_data import seed_initial_database


def test_sqlite_seed_and_station_registry(tmp_path: Path) -> None:
    db = DatabaseManager(str(tmp_path / "m1_unit.db"))
    seeded = seed_initial_database(db, force_reset=True)
    assert seeded is True
    assert len(db.list_stations()) == 4
    assert len(db.list_samples()) == 7


def test_duplicate_sample_and_unknown_station_guards(tmp_path: Path) -> None:
    db = DatabaseManager(str(tmp_path / "m1_guards.db"))
    seed_initial_database(db, force_reset=True)

    unknown_station = db.register_field_sample(
        FieldSampleRecord(
            sample_id="FW-2026-0999",
            station_id="STN-UNKNOWN-99",
            collection_time="2026-11-14T08:00:00Z",
        )
    )
    assert unknown_station.execution_status == ActionExecutionStatus.FAILED
    assert unknown_station.error_code == "UNKNOWN_STATION"

    duplicate = db.register_field_sample(
        FieldSampleRecord(
            sample_id="FW-2026-0101",
            station_id="STN-GANGA-01",
            collection_time="2026-11-14T08:00:00Z",
        )
    )
    assert duplicate.execution_status == ActionExecutionStatus.FAILED
    assert duplicate.error_code == "DUPLICATE_SAMPLE_ID"


def test_orphan_lab_result_blocked_and_review_pending_approval(tmp_path: Path) -> None:
    db = DatabaseManager(str(tmp_path / "m1_orphan.db"))
    seed_initial_database(db, force_reset=True)

    orphan = db.insert_lab_result(
        LabResultRecord(
            sample_id="FW-9999-9999",
            analysis_time="2026-11-14T10:00:00Z",
            parameters={"ph": 7.1},
        )
    )
    assert orphan.execution_status == ActionExecutionStatus.FAILED
    assert orphan.error_code == "ORPHAN_LAB_RESULT"

    review = db.create_review_escalation(
        sample_id="FW-2026-0102",
        reason="High alkaline pH and hypoxic DO verification",
        requested_by="MOHAN_RAO_D",
    )
    assert review.execution_status == ActionExecutionStatus.PENDING_APPROVAL
    assert len(db.list_reviews()) == 1
