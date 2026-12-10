"""
Member 2 Owned File: src/validation/reconciler.py
Author: KRISHNAGOPAL RAJAGOPAL NAIR (Reg No: 2025AA05451 | Email: 2025aa05451@wilp.bits-pilani.ac.in)
Deterministic Freshwater Sample-to-Lab Reconciliation & Validation Engine.
Performs 5-stage verification:
  Stage 1: Sample ID & Station Metadata Matching
  Stage 2: Collection vs. Reported Timestamp & Chronological Ordering
  Stage 3: Cold-Chain & APHA Maximum Holding-Time Compliance
  Stage 4: Physicochemical Range Checks (Physical Plausibility + BIS/CPCB Thresholds)
  Stage 5: Cross-Parameter Consistency Checks (TDS/EC Ratio & DO/BOD Inverse Check)
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from src.database.db_manager import DatabaseManager
from src.database.schemas import (
    ActionExecutionStatus,
    ActionOutcome,
    SampleValidationState,
    ValidationFinding,
)
from .standards import FRESHWATER_PARAMETER_SPECS


def parse_iso_timestamp(ts: str) -> Optional[datetime]:
    if not ts:
        return None
    cleaned = ts.strip().replace(" ", "T")
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


class FreshwaterValidationEngine:
    """Core scientific & chain-of-custody validator for Group 56."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def validate_sample(
        self, sample_id: str, session_id: Optional[str] = None
    ) -> ActionOutcome:
        sample = self.db.get_field_sample(sample_id)
        if not sample:
            outcome = ActionOutcome(
                action_name="validate_sample",
                execution_status=ActionExecutionStatus.FAILED,
                summary=f"Validation aborted: sample '{sample_id}' does not exist in the field sampling registry.",
                error_code="SAMPLE_NOT_FOUND",
                data={"sample_id": sample_id},
            )
            self.db.log_audit("validate_sample", outcome.execution_status, outcome.data, session_id, sample_id)
            return outcome

        lab = self.db.get_latest_lab_result(sample["sample_id"])
        if not lab:
            outcome = ActionOutcome(
                action_name="validate_sample",
                execution_status=ActionExecutionStatus.FAILED,
                summary=(
                    f"Sample {sample['sample_id']} (collected {sample['collection_time']} at {sample['station_id']}) "
                    "has no linked laboratory result yet. Submit laboratory readings before running validation."
                ),
                error_code="MISSING_LAB_RESULT",
                data={"sample": sample},
            )
            self.db.log_audit("validate_sample", outcome.execution_status, {"reason": "MISSING_LAB_RESULT"}, session_id, sample["sample_id"])
            return outcome

        findings, final_status = self.evaluate_pair(sample, lab)
        self.db.store_validation_findings(
            sample_id=sample["sample_id"],
            lab_record_id=lab["lab_record_id"],
            new_status=final_status,
            findings=findings,
            session_id=session_id,
        )

        critical_count = sum(1 for f in findings if f.severity == "CRITICAL")
        warning_count = sum(1 for f in findings if f.severity == "WARNING")

        if final_status == SampleValidationState.VALIDATED.value:
            summary = (
                f"Sample {sample['sample_id']} ({sample['station_id']}) PASSED all chain-of-custody, "
                f"holding-time, and BIS IS 10500 / CPCB parameter checks ({len(lab['parameters'])} parameters verified)."
            )
        else:
            summary = (
                f"Sample {sample['sample_id']} ({sample['station_id']}) FLAGGED as {final_status} "
                f"with {critical_count} critical and {warning_count} warning discrepancy finding(s) requiring review."
            )

        return ActionOutcome(
            action_name="validate_sample",
            execution_status=ActionExecutionStatus.SUCCESS,
            summary=summary,
            data={
                "sample_id": sample["sample_id"],
                "station_id": sample["station_id"],
                "station_name": sample.get("station_name"),
                "collection_time": sample["collection_time"],
                "analysis_time": lab["analysis_time"],
                "validation_status": final_status,
                "critical_findings": critical_count,
                "warning_findings": warning_count,
                "parameters": lab["parameters"],
            },
            findings=findings,
        )

    def batch_validate(
        self,
        station_id: Optional[str] = None,
        basin_keyword: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> ActionOutcome:
        samples = self.db.list_samples(station_id=station_id, basin_keyword=basin_keyword)
        if not samples:
            target_desc = station_id or basin_keyword or "all stations"
            return ActionOutcome(
                action_name="batch_audit",
                execution_status=ActionExecutionStatus.FAILED,
                summary=f"No freshwater samples matched filter '{target_desc}'.",
                error_code="NO_MATCHING_SAMPLES",
            )

        validated_list: List[str] = []
        flagged_list: List[Dict[str, Any]] = []
        pending_lab_list: List[str] = []

        for s in samples:
            sid = s["sample_id"]
            lab = self.db.get_latest_lab_result(sid)
            if not lab:
                pending_lab_list.append(sid)
                continue
            res = self.validate_sample(sid, session_id=session_id)
            v_status = res.data["validation_status"]
            if v_status == SampleValidationState.VALIDATED.value:
                validated_list.append(sid)
            else:
                flagged_list.append(
                    {
                        "sample_id": sid,
                        "station_id": s["station_id"],
                        "status": v_status,
                        "finding_count": len(res.findings),
                        "top_issue": res.findings[0].message if res.findings else "",
                    }
                )

        summary = (
            f"Batch validation completed across {len(samples)} sample(s): "
            f"{len(validated_list)} VALIDATED, {len(flagged_list)} FLAGGED for review, "
            f"and {len(pending_lab_list)} awaiting lab results."
        )
        return ActionOutcome(
            action_name="batch_audit",
            execution_status=ActionExecutionStatus.SUCCESS,
            summary=summary,
            data={
                "total_inspected": len(samples),
                "validated_samples": validated_list,
                "flagged_samples": flagged_list,
                "pending_lab_samples": pending_lab_list,
            },
        )

    def evaluate_pair(
        self, sample: Dict[str, Any], lab: Dict[str, Any]
    ) -> Tuple[List[ValidationFinding], str]:
        findings: List[ValidationFinding] = []
        has_mismatch_or_temporal = False
        has_range_issue = False

        # Stage 1: Station ID cross-check
        rep_station = lab.get("reported_station_id")
        if rep_station and rep_station.upper() != sample["station_id"].upper():
            has_mismatch_or_temporal = True
            findings.append(
                ValidationFinding(
                    rule_code="META_STATION_MISMATCH",
                    category="MATCHING",
                    severity="CRITICAL",
                    parameter="station_id",
                    observed_value=rep_station,
                    expected_bound=sample["station_id"],
                    standard_ref="APHA 1060-B Chain-of-Custody Integrity",
                    message=(
                        f"Lab sheet reports station '{rep_station}', which mismatches field chain-of-custody "
                        f"station '{sample['station_id']}'."
                    ),
                )
            )

        # Stage 2: Collection Time cross-check & Chronological Sequence
        col_dt = parse_iso_timestamp(sample["collection_time"])
        rep_col_ts = lab.get("reported_collection_time")
        rep_col_dt = parse_iso_timestamp(rep_col_ts) if rep_col_ts else None
        ana_dt = parse_iso_timestamp(lab["analysis_time"])
        rec_dt = parse_iso_timestamp(lab.get("lab_received_time") or "")

        if rep_col_ts and col_dt and rep_col_dt:
            diff_minutes = abs((rep_col_dt - col_dt).total_seconds()) / 60.0
            if diff_minutes > 5.0:
                has_mismatch_or_temporal = True
                findings.append(
                    ValidationFinding(
                        rule_code="META_COLLECTION_TIME_MISMATCH",
                        category="MATCHING",
                        severity="CRITICAL",
                        parameter="collection_time",
                        observed_value=rep_col_ts,
                        expected_bound=sample["collection_time"],
                        standard_ref="APHA 1060-B Chain-of-Custody Integrity",
                        message=(
                            f"Reported collection timestamp on lab record ({rep_col_ts}) deviates from field log "
                            f"({sample['collection_time']}) by {diff_minutes:.1f} minutes."
                        ),
                    )
                )

        if not col_dt or not ana_dt:
            has_mismatch_or_temporal = True
            findings.append(
                ValidationFinding(
                    rule_code="TIME_PARSE_ERROR",
                    category="TEMPORAL",
                    severity="CRITICAL",
                    parameter="analysis_time",
                    observed_value=str(lab.get("analysis_time")),
                    expected_bound="Valid ISO-8601 timestamp",
                    standard_ref="ISO-8601 / APHA 1060-B",
                    message="Invalid or unparseable collection/analysis timestamp format.",
                )
            )
        else:
            elapsed_hours = (ana_dt - col_dt).total_seconds() / 3600.0
            if elapsed_hours < 0:
                has_mismatch_or_temporal = True
                findings.append(
                    ValidationFinding(
                        rule_code="TIME_CHRONOLOGICAL_INVERSION",
                        category="TEMPORAL",
                        severity="CRITICAL",
                        parameter="analysis_time",
                        observed_value=lab["analysis_time"],
                        expected_bound=f">= {sample['collection_time']}",
                        standard_ref="APHA 1060-B Temporal Ordering",
                        message=(
                            f"Chronological inversion detected: lab analysis timestamp ({lab['analysis_time']}) "
                            f"occurs {abs(elapsed_hours):.2f} hours BEFORE field sample collection ({sample['collection_time']})."
                        ),
                    )
                )
            else:
                if rec_dt and (rec_dt < col_dt or ana_dt < rec_dt):
                    has_mismatch_or_temporal = True
                    findings.append(
                        ValidationFinding(
                            rule_code="TIME_INTAKE_SEQUENCE_ERROR",
                            category="TEMPORAL",
                            severity="WARNING",
                            parameter="lab_received_time",
                            observed_value=str(lab.get("lab_received_time")),
                            expected_bound=f"Between {sample['collection_time']} and {lab['analysis_time']}",
                            standard_ref="APHA 1060-B Custody Sequence",
                            message="Laboratory receipt timestamp falls outside [collection_time, analysis_time].",
                        )
                    )

                # Stage 3: Holding-time check against BOD / Nitrate / Turbidity
                preserved = bool(sample.get("preserved_properly", True))
                checked_holding_params = ["bod_mg_l", "nitrate_mg_l", "turbidity_ntu"]
                max_exceeded_msg: Optional[ValidationFinding] = None
                for p_key in checked_holding_params:
                    if p_key in lab["parameters"]:
                        spec = FRESHWATER_PARAMETER_SPECS[p_key]
                        limit_h = (
                            spec.max_holding_hours_preserved
                            if preserved
                            else spec.max_holding_hours_unpreserved
                        )
                        if elapsed_hours > limit_h:
                            has_mismatch_or_temporal = True
                            pres_label = "preserved (4C)" if preserved else "unpreserved/depleted cold-chain"
                            max_exceeded_msg = ValidationFinding(
                                rule_code="HOLDING_TIME_EXCEEDED",
                                category="HOLDING_TIME",
                                severity="CRITICAL" if elapsed_hours > 48.0 else "WARNING",
                                parameter=p_key,
                                observed_value=f"{elapsed_hours:.1f} hours",
                                expected_bound=f"<= {limit_h:.1f} hours ({pres_label})",
                                standard_ref="APHA Standard Methods 24th Ed. Table 1060:I",
                                message=(
                                    f"Sample elapsed holding time ({elapsed_hours:.1f} h) exceeds APHA maximum "
                                    f"of {limit_h:.1f} h for {spec.display_name} ({pres_label})."
                                ),
                            )
                            break
                if max_exceeded_msg:
                    findings.append(max_exceeded_msg)

        # Stage 4: Individual Parameter Range Checks
        params: Dict[str, float] = lab.get("parameters", {})
        for p_key, val in params.items():
            spec = FRESHWATER_PARAMETER_SPECS.get(p_key)
            if not spec:
                continue

            if val < spec.physical_min or val > spec.physical_max:
                has_range_issue = True
                findings.append(
                    ValidationFinding(
                        rule_code="PARAM_PHYSICAL_IMPOSSIBLE",
                        category="PARAMETER_RANGE",
                        severity="CRITICAL",
                        parameter=p_key,
                        observed_value=f"{val} {spec.unit}",
                        expected_bound=f"[{spec.physical_min}, {spec.physical_max}] {spec.unit}",
                        standard_ref=spec.standard_citation,
                        message=(
                            f"{spec.display_name} reading ({val} {spec.unit}) is physically implausible "
                            f"outside instrument range [{spec.physical_min}, {spec.physical_max}]."
                        ),
                    )
                )
                continue

            if spec.acceptable_min is not None and val < spec.acceptable_min:
                has_range_issue = True
                findings.append(
                    ValidationFinding(
                        rule_code="PARAM_BELOW_ACCEPTABLE",
                        category="PARAMETER_RANGE",
                        severity="CRITICAL",
                        parameter=p_key,
                        observed_value=f"{val} {spec.unit}",
                        expected_bound=f">= {spec.acceptable_min} {spec.unit}",
                        standard_ref=spec.standard_citation,
                        message=(
                            f"{spec.display_name} ({val} {spec.unit}) falls below minimum freshwater limit "
                            f"({spec.acceptable_min} {spec.unit})."
                        ),
                    )
                )
            elif spec.permissible_max is not None and val > spec.permissible_max:
                has_range_issue = True
                findings.append(
                    ValidationFinding(
                        rule_code="PARAM_EXCEEDS_PERMISSIBLE",
                        category="PARAMETER_RANGE",
                        severity="CRITICAL",
                        parameter=p_key,
                        observed_value=f"{val} {spec.unit}",
                        expected_bound=f"<= {spec.permissible_max} {spec.unit}",
                        standard_ref=spec.standard_citation,
                        message=(
                            f"{spec.display_name} ({val} {spec.unit}) exceeds maximum permissible freshwater limit "
                            f"({spec.permissible_max} {spec.unit})."
                        ),
                    )
                )
            elif spec.acceptable_max is not None and val > spec.acceptable_max:
                has_range_issue = True
                findings.append(
                    ValidationFinding(
                        rule_code="PARAM_EXCEEDS_ACCEPTABLE",
                        category="PARAMETER_RANGE",
                        severity="WARNING",
                        parameter=p_key,
                        observed_value=f"{val} {spec.unit}",
                        expected_bound=f"<= {spec.acceptable_max} {spec.unit} (acceptable)",
                        standard_ref=spec.standard_citation,
                        message=(
                            f"{spec.display_name} ({val} {spec.unit}) exceeds acceptable freshwater limit "
                            f"({spec.acceptable_max} {spec.unit}), though within upper permissible cap ({spec.permissible_max} {spec.unit})."
                        ),
                    )
                )

        # Stage 5: Cross-Parameter Physicochemical Consistency Checks
        if "tds_mg_l" in params and "conductivity_us_cm" in params:
            ec = params["conductivity_us_cm"]
            tds = params["tds_mg_l"]
            if ec > 0:
                ratio = tds / ec
                if ratio < 0.50 or ratio > 0.90:
                    has_range_issue = True
                    findings.append(
                        ValidationFinding(
                            rule_code="CROSS_TDS_EC_RATIO_ANOMALY",
                            category="CROSS_PARAMETER",
                            severity="WARNING" if 0.40 <= ratio <= 1.10 else "CRITICAL",
                            parameter="tds_mg_l / conductivity_us_cm",
                            observed_value=f"TDS/EC = {ratio:.2f} (TDS={tds}, EC={ec})",
                            expected_bound="TDS/EC ratio in [0.50, 0.90]",
                            standard_ref="APHA Standard Methods 24th Ed. Section 1030-E",
                            message=(
                                f"Physicochemical inconsistency: TDS/EC ratio is {ratio:.2f} (expected 0.50–0.90). "
                                "Probable conductivity meter drift or lab data entry swap."
                            ),
                        )
                    )

        if "dissolved_oxygen_mg_l" in params and "bod_mg_l" in params:
            do_val = params["dissolved_oxygen_mg_l"]
            bod_val = params["bod_mg_l"]
            if do_val > 11.5 and bod_val > 12.0:
                has_range_issue = True
                findings.append(
                    ValidationFinding(
                        rule_code="CROSS_DO_BOD_CONFLICT",
                        category="CROSS_PARAMETER",
                        severity="WARNING",
                        parameter="dissolved_oxygen_mg_l & bod_mg_l",
                        observed_value=f"DO={do_val} mg/L, BOD={bod_val} mg/L",
                        expected_bound="High BOD (>12 mg/L) rarely co-occurs with DO >11.5 mg/L",
                        standard_ref="APHA 4500-O / 5210-B QA Check",
                        message="Unusual co-occurrence of very high DO and high BOD; verify DO probe membrane calibration.",
                    )
                )

        if not findings:
            final_status = SampleValidationState.VALIDATED.value
        elif has_mismatch_or_temporal:
            final_status = SampleValidationState.FLAGGED_MISMATCH.value
        else:
            final_status = SampleValidationState.FLAGGED_OUT_OF_RANGE.value

        return findings, final_status
