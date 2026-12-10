"""
Member 1 Owned File: src/database/db_manager.py
Author: MOHAN RAO D (Reg No: 2025AB05103 | Email: 2025ab05103@wilp.bits-pilani.ac.in) — Coordinator
SQLite3 Relational Repository for Freshwater Sampling, Lab Results, Validation Flags,
Supervisor Review Queue, Multi-Turn Dialogue State, and Audit Ledger.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

from .schemas import (
    ActionExecutionStatus,
    ActionOutcome,
    FieldSampleRecord,
    LabResultRecord,
    SampleValidationState,
    ValidationFinding,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class DatabaseManager:
    """Thread-safe SQLite manager with WAL journaling, foreign-key enforcement, and audit logging."""

    def __init__(self, db_path: str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize_schema()

    @contextmanager
    def connection(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize_schema(self) -> None:
        ddl = """
        CREATE TABLE IF NOT EXISTS sampling_stations (
            station_id TEXT PRIMARY KEY,
            station_name TEXT NOT NULL,
            basin_name TEXT NOT NULL,
            water_body_type TEXT NOT NULL,
            designated_class TEXT NOT NULL DEFAULT 'CPCB_CLASS_B',
            latitude REAL,
            longitude REAL
        );

        CREATE TABLE IF NOT EXISTS field_samples (
            sample_id TEXT PRIMARY KEY,
            station_id TEXT NOT NULL,
            water_body_type TEXT NOT NULL,
            collection_time TEXT NOT NULL,
            collector_name TEXT NOT NULL,
            preserved_properly INTEGER NOT NULL DEFAULT 1,
            field_temp_c REAL,
            validation_status TEXT NOT NULL DEFAULT 'PENDING_LAB',
            notes TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (station_id) REFERENCES sampling_stations(station_id)
        );

        CREATE TABLE IF NOT EXISTS lab_results (
            lab_record_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sample_id TEXT NOT NULL,
            reported_station_id TEXT,
            reported_collection_time TEXT,
            lab_received_time TEXT,
            analysis_time TEXT NOT NULL,
            analyst_id TEXT NOT NULL,
            method_standard TEXT NOT NULL,
            parameters_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (sample_id) REFERENCES field_samples(sample_id)
        );

        CREATE TABLE IF NOT EXISTS validation_flags (
            flag_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sample_id TEXT NOT NULL,
            lab_record_id INTEGER,
            rule_code TEXT NOT NULL,
            category TEXT NOT NULL,
            severity TEXT NOT NULL,
            parameter TEXT,
            observed_value TEXT,
            expected_bound TEXT,
            standard_ref TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS review_queue (
            review_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sample_id TEXT NOT NULL,
            reason TEXT NOT NULL,
            requested_by TEXT NOT NULL,
            approval_status TEXT NOT NULL DEFAULT 'PENDING_APPROVAL',
            reviewer_notes TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS conversation_sessions (
            session_id TEXT PRIMARY KEY,
            state_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS conversation_turns (
            turn_id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            turn_index INTEGER NOT NULL,
            user_message TEXT NOT NULL,
            detected_intent TEXT NOT NULL,
            execution_status TEXT NOT NULL,
            assistant_response TEXT NOT NULL,
            metadata_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS action_audit_log (
            audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            action_name TEXT NOT NULL,
            target_sample_id TEXT,
            execution_status TEXT NOT NULL,
            details_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
        with self.connection() as conn:
            conn.executescript(ddl)

    def log_audit(
        self,
        action_name: str,
        execution_status: ActionExecutionStatus,
        details: Dict[str, Any],
        session_id: Optional[str] = None,
        target_sample_id: Optional[str] = None,
    ) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO action_audit_log
                (session_id, action_name, target_sample_id, execution_status, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    action_name,
                    target_sample_id,
                    execution_status.value,
                    json.dumps(details),
                    utc_now_iso(),
                ),
            )

    def upsert_station(self, station: Dict[str, Any]) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO sampling_stations
                (station_id, station_name, basin_name, water_body_type, designated_class, latitude, longitude)
                VALUES (:station_id, :station_name, :basin_name, :water_body_type, :designated_class, :latitude, :longitude)
                ON CONFLICT(station_id) DO UPDATE SET
                    station_name=excluded.station_name,
                    basin_name=excluded.basin_name,
                    water_body_type=excluded.water_body_type,
                    designated_class=excluded.designated_class
                """,
                station,
            )

    def list_stations(self) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM sampling_stations ORDER BY station_id").fetchall()
            return [dict(r) for r in rows]

    def get_station(self, station_id: str) -> Optional[Dict[str, Any]]:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM sampling_stations WHERE UPPER(station_id) = UPPER(?)",
                (station_id,),
            ).fetchone()
            return dict(row) if row else None

    def find_stations_by_keyword(self, keyword: str) -> List[Dict[str, Any]]:
        pattern = f"%{keyword.strip()}%"
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM sampling_stations
                WHERE station_id LIKE ? OR station_name LIKE ? OR basin_name LIKE ?
                ORDER BY station_id
                """,
                (pattern, pattern, pattern),
            ).fetchall()
            return [dict(r) for r in rows]

    def register_field_sample(
        self, record: FieldSampleRecord, session_id: Optional[str] = None
    ) -> ActionOutcome:
        station = self.get_station(record.station_id)
        if not station:
            outcome = ActionOutcome(
                action_name="register_field_sample",
                execution_status=ActionExecutionStatus.FAILED,
                summary=f"Station '{record.station_id}' is not registered in the freshwater station registry.",
                error_code="UNKNOWN_STATION",
                data={"sample_id": record.sample_id, "station_id": record.station_id},
            )
            self.log_audit("register_field_sample", outcome.execution_status, outcome.data, session_id, record.sample_id)
            return outcome

        existing = self.get_field_sample(record.sample_id)
        if existing:
            outcome = ActionOutcome(
                action_name="register_field_sample",
                execution_status=ActionExecutionStatus.FAILED,
                summary=(
                    f"Sample ID '{record.sample_id}' already exists (collected at {existing['collection_time']} "
                    f"on station {existing['station_id']}). Duplicate sample registration blocked."
                ),
                error_code="DUPLICATE_SAMPLE_ID",
                data={"existing_sample": existing},
            )
            self.log_audit("register_field_sample", outcome.execution_status, outcome.data, session_id, record.sample_id)
            return outcome

        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO field_samples
                (sample_id, station_id, water_body_type, collection_time, collector_name,
                 preserved_properly, field_temp_c, validation_status, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.sample_id.upper(),
                    station["station_id"],
                    record.water_body_type or station["water_body_type"],
                    record.collection_time,
                    record.collector_name,
                    1 if record.preserved_properly else 0,
                    record.field_temp_c,
                    record.validation_status,
                    record.notes,
                    utc_now_iso(),
                ),
            )

        saved = self.get_field_sample(record.sample_id.upper())
        outcome = ActionOutcome(
            action_name="register_field_sample",
            execution_status=ActionExecutionStatus.SUCCESS,
            summary=(
                f"Field sample {record.sample_id.upper()} registered at station {station['station_id']} "
                f"({station['station_name']}) with collection timestamp {record.collection_time}."
            ),
            data={"sample": saved},
        )
        self.log_audit("register_field_sample", outcome.execution_status, outcome.data, session_id, record.sample_id.upper())
        return outcome

    def get_field_sample(self, sample_id: str) -> Optional[Dict[str, Any]]:
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT fs.*, ss.station_name, ss.basin_name, ss.designated_class
                FROM field_samples fs
                LEFT JOIN sampling_stations ss ON fs.station_id = ss.station_id
                WHERE UPPER(fs.sample_id) = UPPER(?)
                """,
                (sample_id,),
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            d["preserved_properly"] = bool(d["preserved_properly"])
            return d

    def list_samples(
        self,
        station_id: Optional[str] = None,
        basin_keyword: Optional[str] = None,
        status_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = """
            SELECT fs.*, ss.station_name, ss.basin_name, ss.designated_class,
                   (SELECT COUNT(*) FROM lab_results lr WHERE lr.sample_id = fs.sample_id) AS lab_result_count,
                   (SELECT COUNT(*) FROM validation_flags vf WHERE vf.sample_id = fs.sample_id) AS flag_count
            FROM field_samples fs
            JOIN sampling_stations ss ON fs.station_id = ss.station_id
            WHERE 1=1
        """
        params: List[Any] = []
        if station_id:
            query += " AND UPPER(fs.station_id) = UPPER(?)"
            params.append(station_id)
        if basin_keyword:
            query += " AND (UPPER(ss.basin_name) LIKE UPPER(?) OR UPPER(ss.station_name) LIKE UPPER(?))"
            params.extend([f"%{basin_keyword}%", f"%{basin_keyword}%"])
        if status_filter:
            query += " AND UPPER(fs.validation_status) = UPPER(?)"
            params.append(status_filter)
        query += " ORDER BY fs.sample_id ASC"
        with self.connection() as conn:
            rows = conn.execute(query, params).fetchall()
            results = []
            for r in rows:
                item = dict(r)
                item["preserved_properly"] = bool(item["preserved_properly"])
                results.append(item)
            return results

    def insert_lab_result(
        self, lab: LabResultRecord, session_id: Optional[str] = None
    ) -> ActionOutcome:
        sample = self.get_field_sample(lab.sample_id)
        if not sample:
            outcome = ActionOutcome(
                action_name="submit_lab_result",
                execution_status=ActionExecutionStatus.FAILED,
                summary=(
                    f"Cannot attach laboratory result: field sample '{lab.sample_id}' does not exist in chain-of-custody records. "
                    "Register the field sample first or verify the Sample ID for transcription errors."
                ),
                error_code="ORPHAN_LAB_RESULT",
                data={"attempted_sample_id": lab.sample_id},
            )
            self.log_audit("submit_lab_result", outcome.execution_status, outcome.data, session_id, lab.sample_id)
            return outcome

        if not lab.parameters:
            outcome = ActionOutcome(
                action_name="submit_lab_result",
                execution_status=ActionExecutionStatus.FAILED,
                summary="Laboratory result submission rejected because zero physicochemical parameters were supplied.",
                error_code="EMPTY_PARAMETERS",
                data={"sample_id": sample["sample_id"]},
            )
            self.log_audit("submit_lab_result", outcome.execution_status, outcome.data, session_id, sample["sample_id"])
            return outcome

        with self.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO lab_results
                (sample_id, reported_station_id, reported_collection_time, lab_received_time,
                 analysis_time, analyst_id, method_standard, parameters_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sample["sample_id"],
                    lab.reported_station_id,
                    lab.reported_collection_time,
                    lab.lab_received_time,
                    lab.analysis_time,
                    lab.analyst_id,
                    lab.method_standard,
                    json.dumps(lab.parameters),
                    utc_now_iso(),
                ),
            )
            lab_record_id = cur.lastrowid
            conn.execute(
                "UPDATE field_samples SET validation_status = ? WHERE sample_id = ?",
                (SampleValidationState.AWAITING_VALIDATION.value, sample["sample_id"]),
            )

        outcome = ActionOutcome(
            action_name="submit_lab_result",
            execution_status=ActionExecutionStatus.SUCCESS,
            summary=f"Laboratory result #{lab_record_id} recorded for sample {sample['sample_id']} (analyzed {lab.analysis_time}).",
            data={"lab_record_id": lab_record_id, "sample_id": sample["sample_id"], "parameters": lab.parameters},
        )
        self.log_audit("submit_lab_result", outcome.execution_status, outcome.data, session_id, sample["sample_id"])
        return outcome

    def get_latest_lab_result(self, sample_id: str) -> Optional[Dict[str, Any]]:
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT * FROM lab_results
                WHERE UPPER(sample_id) = UPPER(?)
                ORDER BY lab_record_id DESC LIMIT 1
                """,
                (sample_id,),
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            d["parameters"] = json.loads(d.pop("parameters_json"))
            return d

    def store_validation_findings(
        self,
        sample_id: str,
        lab_record_id: Optional[int],
        new_status: str,
        findings: List[ValidationFinding],
        session_id: Optional[str] = None,
    ) -> None:
        now = utc_now_iso()
        with self.connection() as conn:
            conn.execute("DELETE FROM validation_flags WHERE UPPER(sample_id) = UPPER(?)", (sample_id,))
            for f in findings:
                conn.execute(
                    """
                    INSERT INTO validation_flags
                    (sample_id, lab_record_id, rule_code, category, severity, parameter,
                     observed_value, expected_bound, standard_ref, message, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        sample_id.upper(),
                        lab_record_id,
                        f.rule_code,
                        f.category,
                        f.severity,
                        f.parameter,
                        f.observed_value,
                        f.expected_bound,
                        f.standard_ref,
                        f.message,
                        now,
                    ),
                )
            conn.execute(
                "UPDATE field_samples SET validation_status = ? WHERE UPPER(sample_id) = UPPER(?)",
                (new_status, sample_id),
            )
        self.log_audit(
            "store_validation_findings",
            ActionExecutionStatus.SUCCESS,
            {"new_status": new_status, "finding_count": len(findings)},
            session_id,
            sample_id.upper(),
        )

    def get_validation_flags(self, sample_id: str) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM validation_flags WHERE UPPER(sample_id) = UPPER(?) ORDER BY flag_id ASC",
                (sample_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def create_review_escalation(
        self,
        sample_id: str,
        reason: str,
        requested_by: str = "Conversational_Assistant",
        session_id: Optional[str] = None,
    ) -> ActionOutcome:
        sample = self.get_field_sample(sample_id)
        if not sample:
            outcome = ActionOutcome(
                action_name="flag_for_review",
                execution_status=ActionExecutionStatus.FAILED,
                summary=f"Cannot create review request: sample '{sample_id}' was not found.",
                error_code="SAMPLE_NOT_FOUND",
            )
            self.log_audit("flag_for_review", outcome.execution_status, {"sample_id": sample_id}, session_id, sample_id)
            return outcome

        now = utc_now_iso()
        with self.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO review_queue
                (sample_id, reason, requested_by, approval_status, reviewer_notes, created_at, updated_at)
                VALUES (?, ?, ?, 'PENDING_APPROVAL', ?, ?, ?)
                """,
                (
                    sample["sample_id"],
                    reason,
                    requested_by,
                    "Awaiting QA Supervisor verification & sign-off before regulatory reporting.",
                    now,
                    now,
                ),
            )
            review_id = cur.lastrowid
            conn.execute(
                "UPDATE field_samples SET validation_status = ? WHERE sample_id = ?",
                (SampleValidationState.QUARANTINED_PENDING_REVIEW.value, sample["sample_id"]),
            )

        outcome = ActionOutcome(
            action_name="flag_for_review",
            execution_status=ActionExecutionStatus.PENDING_APPROVAL,
            summary=(
                f"Review ticket #{review_id} created for sample {sample['sample_id']}. "
                "Record is now QUARANTINED_PENDING_REVIEW and requires human QA Supervisor approval before release."
            ),
            data={
                "review_id": review_id,
                "sample_id": sample["sample_id"],
                "reason": reason,
                "approval_status": "PENDING_APPROVAL",
            },
        )
        self.log_audit("flag_for_review", outcome.execution_status, outcome.data, session_id, sample["sample_id"])
        return outcome

    def list_reviews(self) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM review_queue ORDER BY review_id DESC").fetchall()
            return [dict(r) for r in rows]

    def load_session_state(self, session_id: str) -> Dict[str, Any]:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT state_json FROM conversation_sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            if not row:
                return {
                    "session_id": session_id,
                    "active_sample_id": None,
                    "active_station_id": None,
                    "pending_intent": None,
                    "collected_slots": {},
                    "turn_count": 0,
                    "last_action_status": None,
                }
            return json.loads(row["state_json"])

    def save_session_state(self, session_id: str, state: Dict[str, Any]) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO conversation_sessions (session_id, state_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    state_json = excluded.state_json,
                    updated_at = excluded.updated_at
                """,
                (session_id, json.dumps(state), utc_now_iso()),
            )

    def record_conversation_turn(
        self,
        session_id: str,
        turn_index: int,
        user_message: str,
        detected_intent: str,
        execution_status: str,
        assistant_response: str,
        metadata: Dict[str, Any],
    ) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO conversation_turns
                (session_id, turn_index, user_message, detected_intent, execution_status,
                 assistant_response, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    turn_index,
                    user_message,
                    detected_intent,
                    execution_status,
                    assistant_response,
                    json.dumps(metadata),
                    utc_now_iso(),
                ),
            )

    def get_session_history(self, session_id: str) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT turn_index, user_message, detected_intent, execution_status,
                       assistant_response, metadata_json, created_at
                FROM conversation_turns
                WHERE session_id = ?
                ORDER BY turn_index ASC
                """,
                (session_id,),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["metadata"] = json.loads(d.pop("metadata_json"))
                out.append(d)
            return out

    def get_dashboard_summary(self) -> Dict[str, Any]:
        with self.connection() as conn:
            total_samples = conn.execute("SELECT COUNT(*) AS c FROM field_samples").fetchone()["c"]
            by_status_rows = conn.execute(
                "SELECT validation_status, COUNT(*) AS c FROM field_samples GROUP BY validation_status"
            ).fetchall()
            total_reviews = conn.execute(
                "SELECT COUNT(*) AS c FROM review_queue WHERE approval_status = 'PENDING_APPROVAL'"
            ).fetchone()["c"]
            total_turns = conn.execute("SELECT COUNT(*) AS c FROM conversation_turns").fetchone()["c"]
            return {
                "total_samples": total_samples,
                "status_breakdown": {r["validation_status"]: r["c"] for r in by_status_rows},
                "pending_supervisor_reviews": total_reviews,
                "total_conversation_turns": total_turns,
            }
