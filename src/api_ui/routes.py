"""
Member 4 Owned File: src/api_ui/routes.py
Author: KAPIL VERMA (Reg No: 2025AA05748 | Email: 2025aa05748@wilp.bits-pilani.ac.in)
REST API Endpoints for AquaVerify AI (Group 56).
Exposes conversational multi-turn chat, field sample CRUD, laboratory result intake,
deterministic validation triggers, review queue inspection, and operational metrics.
"""

from __future__ import annotations

from typing import Any, Dict, Optional
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from src import GROUP_56_MEMBERS
from src.database.schemas import FieldSampleRecord, LabResultRecord


class ChatTurnRequest(BaseModel):
    session_id: str = Field(default="default-session", min_length=1, max_length=80)
    message: str = Field(..., description="Natural-language user message")


class ChatTurnResponse(BaseModel):
    session_id: str
    turn_index: int
    detected_intent: str
    intent_confidence: float
    execution_status: str
    response_text: str
    active_sample_id: Optional[str] = None
    session_state: Dict[str, Any]
    outcomes: list[Dict[str, Any]]
    retrieved_references: list[Dict[str, Any]]


class EscalationRequest(BaseModel):
    reason: str = Field(..., min_length=3)
    requested_by: str = Field(default="API_Operator")


router = APIRouter(prefix="/api/v1", tags=["AquaVerify-v1"])


@router.get("/health")
def health_check(request: Request) -> Dict[str, Any]:
    settings = request.app.state.settings
    db = request.app.state.db
    return {
        "status": "healthy",
        "group": "Group 56",
        "team_members": GROUP_56_MEMBERS,
        "application": settings.app_name,
        "llm_provider": settings.llm_provider,
        "external_lims_mode": settings.external_lims_mode,
        "summary": db.get_dashboard_summary(),
    }


@router.post("/chat", response_model=ChatTurnResponse)
def conversational_turn(payload: ChatTurnRequest, request: Request) -> ChatTurnResponse:
    dm = request.app.state.dialogue_manager
    out = dm.handle_turn(session_id=payload.session_id, user_message=payload.message)
    return ChatTurnResponse(
        session_id=out.session_id,
        turn_index=out.turn_index,
        detected_intent=out.detected_intent,
        intent_confidence=out.intent_confidence,
        execution_status=out.execution_status,
        response_text=out.response_text,
        active_sample_id=out.active_sample_id,
        session_state=out.session_state,
        outcomes=out.outcomes,
        retrieved_references=out.retrieved_references,
    )


@router.get("/sessions/{session_id}")
def get_session_transcript(session_id: str, request: Request) -> Dict[str, Any]:
    db = request.app.state.db
    return {
        "session_id": session_id,
        "state": db.load_session_state(session_id),
        "turns": db.get_session_history(session_id),
    }


@router.get("/stations")
def list_stations(request: Request) -> Dict[str, Any]:
    db = request.app.state.db
    stations = db.list_stations()
    return {"count": len(stations), "stations": stations}


@router.get("/samples")
def list_samples(
    request: Request,
    station_id: Optional[str] = None,
    basin: Optional[str] = None,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    db = request.app.state.db
    rows = db.list_samples(station_id=station_id, basin_keyword=basin, status_filter=status)
    return {"count": len(rows), "samples": rows}


@router.get("/samples/{sample_id}")
def get_sample_detail(sample_id: str, request: Request) -> Dict[str, Any]:
    db = request.app.state.db
    sample = db.get_field_sample(sample_id)
    if not sample:
        raise HTTPException(status_code=404, detail=f"Sample '{sample_id}' not found.")
    return {
        "sample": sample,
        "latest_lab_result": db.get_latest_lab_result(sample_id),
        "validation_flags": db.get_validation_flags(sample_id),
    }


@router.post("/samples")
def register_sample_api(record: FieldSampleRecord, request: Request) -> Dict[str, Any]:
    db = request.app.state.db
    outcome = db.register_field_sample(record, session_id="REST_API")
    return outcome.model_dump()


@router.post("/lab-results")
def submit_lab_result_api(record: LabResultRecord, request: Request) -> Dict[str, Any]:
    db = request.app.state.db
    validator = request.app.state.validator
    ins_out = db.insert_lab_result(record, session_id="REST_API")
    if ins_out.execution_status.value != "SUCCESS":
        return {"submission": ins_out.model_dump(), "validation": None}
    val_out = validator.validate_sample(record.sample_id, session_id="REST_API")
    return {"submission": ins_out.model_dump(), "validation": val_out.model_dump()}


@router.post("/validate/{sample_id}")
def validate_sample_api(sample_id: str, request: Request) -> Dict[str, Any]:
    validator = request.app.state.validator
    outcome = validator.validate_sample(sample_id, session_id="REST_API")
    return outcome.model_dump()


@router.post("/samples/{sample_id}/escalate")
def escalate_sample_api(
    sample_id: str, payload: EscalationRequest, request: Request
) -> Dict[str, Any]:
    db = request.app.state.db
    outcome = db.create_review_escalation(
        sample_id=sample_id,
        reason=payload.reason,
        requested_by=payload.requested_by,
        session_id="REST_API",
    )
    return outcome.model_dump()


@router.get("/reviews")
def list_review_queue(request: Request) -> Dict[str, Any]:
    db = request.app.state.db
    reviews = db.list_reviews()
    return {"count": len(reviews), "reviews": reviews}


@router.post("/admin/reset-seed")
def reset_synthetic_dataset(request: Request) -> Dict[str, Any]:
    from src.database.seed_data import seed_initial_database

    db = request.app.state.db
    seed_initial_database(db, force_reset=True)
    return {
        "execution_status": "SUCCESS",
        "message": "Synthetic freshwater dataset reset to clean initial Phase I baseline.",
        "summary": db.get_dashboard_summary(),
    }

@router.get("/audit-logs")
def list_recent_audit_logs(request: Request, limit: int = 25) -> Dict[str, Any]:
    """Returns recent immutable ActionExecutionStatus audit entries (Deliverable D4 verification)."""
    db = request.app.state.db
    capped = max(1, min(limit, 100))
    with db.connection() as conn:
        rows = conn.execute(
            "SELECT * FROM action_audit_log ORDER BY audit_id DESC LIMIT ?",
            (capped,),
        ).fetchall()
    return {"count": len(rows), "audit_logs": [dict(r) for r in rows]}
