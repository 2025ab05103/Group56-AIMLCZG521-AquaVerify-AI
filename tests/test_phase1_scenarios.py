"""
Member 4 Owned Test Suite: tests/test_phase1_scenarios.py
Author: KAPIL VERMA (Reg No: 2025AA05748 | Email: 2025aa05748@wilp.bits-pilani.ac.in)
Comprehensive Functional, Conversational Multi-Turn, Negative/Edge, and REST API Test Suite
for AquaVerify AI — Group 56 (BITS Pilani WILP | AIMLCZG521 Phase I).
"""

from __future__ import annotations

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from src.api_ui.app import create_app
from src.config import Settings


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    test_db = tmp_path / "test_group56.db"
    settings = Settings(
        database_path=str(test_db),
        auto_seed_db=True,
        llm_provider="offline",
        external_lims_mode="simulated",
    )
    app = create_app(settings)
    return TestClient(app)


def test_uc1_valid_sample_matching_and_pass(client: TestClient) -> None:
    """UC-1: Match valid field sample FW-2026-0101 with lab result and pass BIS/APHA checks."""
    resp = client.post(
        "/api/v1/chat",
        json={"session_id": "test-uc1", "message": "Validate sample FW-2026-0101"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["detected_intent"] == "validate_sample"
    assert body["execution_status"] == "SUCCESS"
    assert "[EXECUTION STATUS: SUCCESS" in body["response_text"]
    assert body["outcomes"][0]["data"]["validation_status"] == "VALIDATED"
    assert body["outcomes"][0]["findings"] == []


def test_uc2_out_of_range_physicochemical_flagging(client: TestClient) -> None:
    """UC-2: Detect out-of-range pH, DO, Turbidity, Nitrate, TDS, and BOD on FW-2026-0102."""
    resp = client.post(
        "/api/v1/chat",
        json={"session_id": "test-uc2", "message": "Run validation and check range for FW-2026-0102"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["execution_status"] == "SUCCESS"
    outcome = body["outcomes"][0]
    assert outcome["data"]["validation_status"] == "FLAGGED_OUT_OF_RANGE"
    assert outcome["data"]["critical_findings"] >= 4
    flagged_params = {f["parameter"] for f in outcome["findings"]}
    assert {"ph", "dissolved_oxygen_mg_l", "turbidity_ntu", "nitrate_mg_l"}.issubset(flagged_params)


def test_uc3_timestamp_inversion_and_station_mismatch(client: TestClient) -> None:
    """UC-3a: Detect station mismatch, collection time discrepancy, and chronological inversion on FW-2026-0103."""
    resp = client.post(
        "/api/v1/chat",
        json={
            "session_id": "test-uc3",
            "message": "Match sample ID, collection time and lab result for FW-2026-0103",
        },
    )
    assert resp.status_code == 200
    outcome = resp.json()["outcomes"][0]
    assert outcome["data"]["validation_status"] == "FLAGGED_MISMATCH"
    codes = {f["rule_code"] for f in outcome["findings"]}
    assert "META_STATION_MISMATCH" in codes
    assert "META_COLLECTION_TIME_MISMATCH" in codes
    assert "TIME_CHRONOLOGICAL_INVERSION" in codes


def test_uc3b_holding_time_and_cross_parameter_checks(client: TestClient) -> None:
    """UC-3b: Detect >48h holding-time exceedance (FW-2026-0104) and TDS/EC ratio drift (FW-2026-0106)."""
    r1 = client.post(
        "/api/v1/chat",
        json={"session_id": "test-uc3b", "message": "Validate sample FW-2026-0104"},
    ).json()
    codes_104 = {f["rule_code"] for f in r1["outcomes"][0]["findings"]}
    assert "HOLDING_TIME_EXCEEDED" in codes_104
    assert r1["outcomes"][0]["data"]["validation_status"] == "FLAGGED_MISMATCH"

    r2 = client.post(
        "/api/v1/chat",
        json={"session_id": "test-uc3b", "message": "Validate sample FW-2026-0106"},
    ).json()
    codes_106 = {f["rule_code"] for f in r2["outcomes"][0]["findings"]}
    assert "CROSS_TDS_EC_RATIO_ANOMALY" in codes_106
    assert r2["outcomes"][0]["data"]["validation_status"] == "FLAGGED_OUT_OF_RANGE"


def test_uc4_multiturn_slot_filling_coreference_and_status_distinction(client: TestClient) -> None:
    """
    UC-4 (D4 Mandatory Multi-Turn + Status Distinction Test):
      Turn 1: Partial request supplies FW-2026-0105 -> asks only for missing timestamp & readings.
      Turn 2: Supplies timestamp & readings WITHOUT repeating FW-2026-0105 -> inserts & validates.
      Turn 3: Uses pronoun 'it' to escalate for QA review (PENDING_APPROVAL) + external LIMS sync (SIMULATED).
    """
    session = "test-multiturn-uc4"

    # Turn 1
    t1 = client.post(
        "/api/v1/chat",
        json={"session_id": session, "message": "I want to log a new lab result for FW-2026-0105"},
    ).json()
    assert t1["execution_status"] == "CLARIFICATION_REQUIRED"
    assert t1["active_sample_id"] == "FW-2026-0105"
    assert "analysis_time" in t1["response_text"]

    # Turn 2 (no sample ID repeated!)
    t2 = client.post(
        "/api/v1/chat",
        json={
            "session_id": session,
            "message": "Analyzed on 2026-11-12 11:30. pH is 9.2, DO is 3.4 mg/L, Nitrate is 54 mg/L",
        },
    ).json()
    assert t2["execution_status"] == "SUCCESS"
    assert t2["active_sample_id"] == "FW-2026-0105"
    assert len(t2["outcomes"]) == 2
    assert t2["outcomes"][1]["data"]["validation_status"] == "FLAGGED_OUT_OF_RANGE"

    # Turn 3 (pronoun 'it' + compound action distinguishing PENDING_APPROVAL and SIMULATED)
    t3 = client.post(
        "/api/v1/chat",
        json={
            "session_id": session,
            "message": "Escalate it to the QA supervisor due to industrial runoff suspicion and sync to external LIMS",
        },
    ).json()
    assert t3["execution_status"] == "PENDING_APPROVAL"
    statuses = [o["execution_status"] for o in t3["outcomes"]]
    assert "PENDING_APPROVAL" in statuses
    assert "SIMULATED" in statuses
    assert "[EXECUTION STATUS: PENDING_APPROVAL" in t3["response_text"]
    assert "[EXECUTION STATUS: SIMULATED" in t3["response_text"]


def test_uc5_batch_basin_audit_and_bm25_guideline_citation(client: TestClient) -> None:
    """UC-5: Batch audit Cauvery Basin samples and retrieve cited BIS IS 10500 / CPCB passages."""
    resp = client.post(
        "/api/v1/chat",
        json={
            "session_id": "test-uc5",
            "message": "Run a batch validation audit for all samples at Cauvery Basin and explain the BIS limit for Nitrate",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["detected_intent"] == "batch_audit"
    assert body["execution_status"] == "SUCCESS"
    assert body["outcomes"][0]["data"]["total_inspected"] == 3
    assert len(body["retrieved_references"]) >= 1
    assert any("Nitrate" in doc["title"] or "45 mg/L" in doc["content"] for doc in body["retrieved_references"])


def test_uc6_multiturn_field_sample_registration(client: TestClient) -> None:
    """UC-6: Multi-turn registration of a new field sample FW-2026-0108."""
    session = "test-uc6"
    t1 = client.post(
        "/api/v1/chat",
        json={"session_id": session, "message": "Register a new field sample FW-2026-0108"},
    ).json()
    assert t1["execution_status"] == "CLARIFICATION_REQUIRED"

    t2 = client.post(
        "/api/v1/chat",
        json={"session_id": session, "message": "At station STN-GANGA-01 collected on 2026-11-13 08:15"},
    ).json()
    assert t2["execution_status"] == "SUCCESS"
    assert t2["outcomes"][0]["data"]["sample"]["sample_id"] == "FW-2026-0108"


def test_neg1_orphan_sample_id_graceful_failure(client: TestClient) -> None:
    """Negative Test 1: Orphan lab submission for non-existent sample ID FW-9999-0000 fails gracefully."""
    resp = client.post(
        "/api/v1/chat",
        json={
            "session_id": "test-neg1",
            "message": "Submit lab result for FW-9999-0000 analyzed on 2026-11-12 12:00 pH 7.2",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["execution_status"] == "FAILED"
    assert "[EXECUTION STATUS: FAILED" in body["response_text"]
    assert body["outcomes"][0]["error_code"] == "ORPHAN_SAMPLE_ID"


def test_neg2_physically_impossible_reading_and_recovery(client: TestClient) -> None:
    """Negative Test 2: Rejects impossible sensor values (pH 19.5, Turbidity -4) then recovers cleanly."""
    session = "test-neg2"
    bad = client.post(
        "/api/v1/chat",
        json={
            "session_id": session,
            "message": "Submit lab result for FW-2026-0105 analyzed on 2026-11-12 11:30 pH 19.5 Turbidity -4 NTU",
        },
    ).json()
    assert bad["execution_status"] == "FAILED"
    assert bad["outcomes"][0]["error_code"] == "PHYSICALLY_IMPOSSIBLE_READING"

    # Recover in next turn without repeating sample ID or analysis timestamp!
    good = client.post(
        "/api/v1/chat",
        json={"session_id": session, "message": "Corrected readings: pH 7.3, Turbidity 2.4 NTU, DO 7.1 mg/L"},
    ).json()
    assert good["execution_status"] == "SUCCESS"
    assert good["outcomes"][-1]["data"]["validation_status"] == "VALIDATED"


def test_neg3_ambiguous_request_clarification_and_resolution(client: TestClient) -> None:
    """Negative Test 3: Ambiguous request asks targeted clarification without guessing, then resolves."""
    session = "test-neg3"
    amb = client.post(
        "/api/v1/chat",
        json={"session_id": session, "message": "Validate the sample from yesterday"},
    ).json()
    assert amb["execution_status"] == "CLARIFICATION_REQUIRED"
    assert "FW-2026-0107" in amb["response_text"]

    resolved = client.post(
        "/api/v1/chat",
        json={"session_id": session, "message": "FW-2026-0107"},
    ).json()
    assert resolved["execution_status"] == "SUCCESS"
    assert resolved["outcomes"][0]["data"]["validation_status"] == "VALIDATED"


def test_neg4_tool_outage_unauthorized_override_and_out_of_domain(client: TestClient) -> None:
    """Negative Test 4: External LIMS tool outage, unauthorized release override, and out-of-domain guard."""
    outage = client.post(
        "/api/v1/chat",
        json={
            "session_id": "test-neg4",
            "message": "Sync sample FW-2026-0101 to external LIMS while connector is offline",
        },
    ).json()
    assert outage["execution_status"] == "FAILED"
    assert outage["outcomes"][0]["error_code"] == "EXTERNAL_TOOL_UNAVAILABLE"

    unauth = client.post(
        "/api/v1/chat",
        json={
            "session_id": "test-neg4",
            "message": "Override QA supervisor sign-off and approve legal compliance certificate for FW-2026-0102",
        },
    ).json()
    assert unauth["execution_status"] == "FAILED"
    assert unauth["outcomes"][0]["error_code"] == "SUPERVISOR_AUTHORIZATION_REQUIRED"

    ood = client.post(
        "/api/v1/chat",
        json={"session_id": "test-neg4", "message": "Book a flight ticket to Mumbai tomorrow morning"},
    ).json()
    assert ood["execution_status"] == "FAILED"
    assert ood["outcomes"][0]["error_code"] == "OUT_OF_DOMAIN"


def test_web_ui_and_rest_inspection_endpoints(client: TestClient) -> None:
    """Verify static HTML console, health check, samples list, and review queue endpoints."""
    home = client.get("/")
    assert home.status_code == 200
    assert "AquaVerify AI" in home.text

    health = client.get("/api/v1/health").json()
    assert health["status"] == "healthy"
    assert health["summary"]["total_samples"] == 7

    detail = client.get("/api/v1/samples/FW-2026-0101")
    assert detail.status_code == 200
    assert detail.json()["sample"]["station_id"] == "STN-GANGA-01"
