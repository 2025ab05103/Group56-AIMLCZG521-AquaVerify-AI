"""
Member 1 Owned File: src/database/schemas.py
Author: MOHAN RAO D (Reg No: 2025AB05103 | Email: 2025ab05103@wilp.bits-pilani.ac.in) — Coordinator
Domain data models and strict execution-status contracts (Deliverable D4 requirement).
Every backend/tool action returns an ActionOutcome with an explicit execution_status:
  - SUCCESS          : Operation genuinely persisted/completed against verified records.
  - SIMULATED        : Sandbox/external integration explicitly executed as a simulation.
  - FAILED           : Operation rejected or failed due to invalid input, missing prerequisite, or fault.
  - PENDING_APPROVAL : Action queued for human QA supervisor sign-off; not auto-approved.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ActionExecutionStatus(str, Enum):
    SUCCESS = "SUCCESS"
    SIMULATED = "SIMULATED"
    FAILED = "FAILED"
    PENDING_APPROVAL = "PENDING_APPROVAL"


class SampleValidationState(str, Enum):
    PENDING_LAB = "PENDING_LAB"
    AWAITING_VALIDATION = "AWAITING_VALIDATION"
    VALIDATED = "VALIDATED"
    FLAGGED_OUT_OF_RANGE = "FLAGGED_OUT_OF_RANGE"
    FLAGGED_MISMATCH = "FLAGGED_MISMATCH"
    QUARANTINED_PENDING_REVIEW = "QUARANTINED_PENDING_REVIEW"


class FieldSampleRecord(BaseModel):
    sample_id: str = Field(..., description="Unique sample identifier, e.g., FW-2026-0101")
    station_id: str = Field(..., description="Sampling station identifier, e.g., STN-GANGA-01")
    water_body_type: str = Field(default="River", description="River, Lake, Reservoir, or Stream")
    collection_time: str = Field(..., description="ISO-8601 timestamp when sample was collected")
    collector_name: str = Field(default="Field_Team_A")
    preserved_properly: bool = Field(default=True, description="Cold-chain 4C & acid preservation tag")
    field_temp_c: Optional[float] = None
    validation_status: str = Field(default=SampleValidationState.PENDING_LAB.value)
    notes: Optional[str] = None


class LabResultRecord(BaseModel):
    lab_record_id: Optional[int] = None
    sample_id: str
    reported_station_id: Optional[str] = None
    reported_collection_time: Optional[str] = None
    lab_received_time: Optional[str] = None
    analysis_time: str
    analyst_id: str = "LAB-ANALYST-01"
    method_standard: str = "APHA_24TH_ED_BIS_10500"
    parameters: Dict[str, float] = Field(
        default_factory=dict,
        description="Physicochemical readings: ph, dissolved_oxygen_mg_l, turbidity_ntu, nitrate_mg_l, tds_mg_l, conductivity_us_cm, bod_mg_l, temperature_c",
    )


class ValidationFinding(BaseModel):
    rule_code: str
    category: str  # MATCHING, TEMPORAL, HOLDING_TIME, PARAMETER_RANGE, CROSS_PARAMETER
    severity: str  # CRITICAL, WARNING, INFO
    parameter: Optional[str] = None
    observed_value: Optional[str] = None
    expected_bound: Optional[str] = None
    standard_ref: str
    message: str


class ActionOutcome(BaseModel):
    action_name: str
    execution_status: ActionExecutionStatus
    summary: str
    data: Dict[str, Any] = Field(default_factory=dict)
    findings: List[ValidationFinding] = Field(default_factory=list)
    error_code: Optional[str] = None
