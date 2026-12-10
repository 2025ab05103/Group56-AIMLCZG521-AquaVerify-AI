"""
Member 3 Owned File: src/nlu_dialogue/dialogue_manager.py
Author: PRANJAY GUPTA (Reg No: 2025AA05052 | Email: 2025aa05052@wilp.bits-pilani.ac.in)
Context-Aware Multi-Turn Dialogue State Tracker (DST) & Tool Policy Orchestrator.
Capabilities:
  - Retains active_sample_id, active_station_id, pending_intent, and partial slots across turns.
  - Resolves anaphora ("it", "that sample", "its") and implicit slot continuation without
    re-asking the user for previously supplied sample IDs, station IDs, or timestamps.
  - Asks targeted clarification questions when input is ambiguous or missing required slots.
  - Enforces strict boundary & execution-status honesty (SUCCESS vs SIMULATED vs FAILED vs PENDING_APPROVAL).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from src.config import Settings
from src.database.db_manager import DatabaseManager
from src.database.schemas import (
    ActionExecutionStatus,
    ActionOutcome,
    FieldSampleRecord,
    LabResultRecord,
    SampleValidationState,
)
from src.validation.reconciler import FreshwaterValidationEngine, parse_iso_timestamp
from src.validation.standards import FRESHWATER_PARAMETER_SPECS
from .knowledge_retriever import GuidelineBM25Retriever
from .nlu_engine import HybridNLUEngine, NLUResult
from .response_generator import GroundedResponseGenerator


@dataclass
class DialogueTurnOutput:
    session_id: str
    turn_index: int
    detected_intent: str
    intent_confidence: float
    execution_status: str
    response_text: str
    active_sample_id: Optional[str]
    session_state: Dict[str, Any]
    outcomes: List[Dict[str, Any]]
    retrieved_references: List[Dict[str, Any]]


class ConversationalDialogueManager:
    """Stateful multi-turn conversational controller for AquaVerify AI (Group 56)."""

    def __init__(
        self,
        db: DatabaseManager,
        validator: FreshwaterValidationEngine,
        settings: Settings,
    ) -> None:
        self.db = db
        self.validator = validator
        self.settings = settings
        self.nlu = HybridNLUEngine()
        self.retriever = GuidelineBM25Retriever()
        self.generator = GroundedResponseGenerator(settings)

    def handle_turn(self, session_id: str, user_message: str) -> DialogueTurnOutput:
        state = self.db.load_session_state(session_id)
        turn_index = int(state.get("turn_count", 0)) + 1

        if not user_message or not user_message.strip():
            reply = (
                "[EXECUTION STATUS: FAILED — Operation Not Completed]\n"
                "Empty message received. Please enter a freshwater sampling query, Sample ID (e.g., `FW-2026-0101`), "
                "lab readings, or regulatory guideline question."
            )
            self._persist_turn(session_id, state, turn_index, "", "empty_input", "FAILED", reply, {})
            return DialogueTurnOutput(
                session_id=session_id,
                turn_index=turn_index,
                detected_intent="empty_input",
                intent_confidence=1.0,
                execution_status="FAILED",
                response_text=reply,
                active_sample_id=state.get("active_sample_id"),
                session_state=state,
                outcomes=[],
                retrieved_references=[],
            )

        nlu_res = self.nlu.parse(user_message)
        intent = nlu_res.intent
        entities = dict(nlu_res.entities)
        context_notes: List[str] = []

        # 1. Pending Multi-Turn Slot-Filling Continuation
        pending_intent = state.get("pending_intent")
        collected_slots: Dict[str, Any] = dict(state.get("collected_slots") or {})

        if pending_intent == "submit_lab_result":
            # If user supplies timestamps or parameters in follow-up turn, continue pending lab submission!
            if entities.get("parameters") or entities.get("analysis_time") or entities.get("generic_timestamp"):
                intent = "submit_lab_result"
                merged_params = dict(collected_slots.get("parameters") or {})
                merged_params.update(entities.get("parameters") or {})
                collected_slots.update({k: v for k, v in entities.items() if k != "parameters"})
                if merged_params:
                    collected_slots["parameters"] = merged_params
                entities = dict(collected_slots)
                if collected_slots.get("sample_id") and not nlu_res.entities.get("sample_id"):
                    context_notes.append(
                        f"Retained `sample_id={collected_slots['sample_id']}` from previous turn without re-asking."
                    )

        elif pending_intent == "register_field_sample":
            if entities.get("station_id") or entities.get("collection_time") or entities.get("generic_timestamp") or entities.get("sample_id"):
                intent = "register_field_sample"
                collected_slots.update(entities)
                entities = dict(collected_slots)
                context_notes.append("Merged field sample registration slots across turns.")

        elif pending_intent == "clarify_sample_selection" and entities.get("sample_id"):
            intent = state.get("deferred_action_intent") or "validate_sample"
            context_notes.append(f"Resolved clarified Sample ID `{entities['sample_id']}` for `{intent}`.")
            state["pending_intent"] = None
            state["deferred_action_intent"] = None

        # 2. Coreference & Implicit Active Sample Carry-Over
        if not entities.get("sample_id") and state.get("active_sample_id"):
            if nlu_res.has_coreference or intent in {
                "validate_sample",
                "flag_for_review",
                "simulate_lims_sync",
                "submit_lab_result",
                "check_sample_status",
            }:
                # Do NOT auto-bind if user explicitly said an ambiguous temporal phrase like "from yesterday" without pronoun
                lower_msg = user_message.lower()
                if "yesterday" not in lower_msg and "list all" not in lower_msg:
                    entities["sample_id"] = state["active_sample_id"]
                    context_notes.append(
                        f"Resolved active context sample `{entities['sample_id']}` from dialogue memory."
                    )

        # Update active sample/station if explicitly provided
        if entities.get("sample_id"):
            state["active_sample_id"] = entities["sample_id"]
        if entities.get("station_id"):
            state["active_station_id"] = entities["station_id"]

        outcomes: List[ActionOutcome] = []
        retrieved_docs: List[Dict[str, Any]] = []
        response_text = ""
        primary_status = ActionExecutionStatus.SUCCESS.value

        # 3. Dispatch by Intent
        if intent == "out_of_domain":
            outcome = ActionOutcome(
                action_name="domain_boundary_guard",
                execution_status=ActionExecutionStatus.FAILED,
                summary=(
                    "Request is outside AquaVerify AI's operational scope. I only assist with freshwater field "
                    "sampling registration, sample-to-laboratory timestamp & parameter validation, BIS IS 10500 / "
                    "CPCB / APHA standard checks, and QA review escalation."
                ),
                error_code="OUT_OF_DOMAIN",
            )
            outcomes.append(outcome)
            primary_status = outcome.execution_status.value
            response_text = self.generator.format_outcomes(outcomes)

        elif intent == "approve_release_unauthorized":
            outcome = ActionOutcome(
                action_name="unauthorized_compliance_release",
                execution_status=ActionExecutionStatus.FAILED,
                summary=(
                    "Policy Guardrail Triggered: The conversational assistant is not authorized to bypass QA "
                    "Supervisor sign-off or issue legal compliance release certificates. Quarantined or flagged "
                    "records must remain in `PENDING_APPROVAL` until reviewed by an accredited laboratory supervisor."
                ),
                error_code="SUPERVISOR_AUTHORIZATION_REQUIRED",
            )
            outcomes.append(outcome)
            primary_status = outcome.execution_status.value
            response_text = self.generator.format_outcomes(outcomes)

        elif intent == "help_menu":
            response_text = (
                "AquaVerify AI (Group 56) — Freshwater Sampling & Lab-Result Validation Assistant:\n"
                "1. **Validate Sample**: e.g., `Validate sample FW-2026-0101` or `Validate FW-2026-0102`\n"
                "2. **Register Field Sample**: e.g., `Register new field sample FW-2026-0108 at STN-GANGA-01 collected at 2026-11-13 08:30`\n"
                "3. **Submit Lab Result (Single or Multi-Turn)**: e.g., `Log a new lab result for FW-2026-0105`\n"
                "4. **Batch Basin/Station Audit**: e.g., `Run a batch validation audit for Cauvery Basin`\n"
                "5. **Escalate for QA Review**: e.g., `Escalate FW-2026-0102 to QA supervisor due to alkaline effluent`\n"
                "6. **Regulatory Standards Retrieval**: e.g., `Explain BIS IS 10500 limits for Nitrate and Dissolved Oxygen`"
            )
            primary_status = "INFO"

        elif intent == "query_guideline":
            retrieved_docs = self.retriever.retrieve(user_message, top_k=3)
            outcome = ActionOutcome(
                action_name="retrieve_regulatory_guidelines",
                execution_status=ActionExecutionStatus.SUCCESS,
                summary=f"Retrieved {len(retrieved_docs)} relevant freshwater standard passage(s) from local BIS/CPCB/APHA knowledge base.",
                data={"match_count": len(retrieved_docs)},
            )
            outcomes.append(outcome)
            primary_status = outcome.execution_status.value
            response_text = self.generator.format_outcomes(outcomes, retrieved_docs=retrieved_docs)

        elif intent == "register_field_sample":
            sid = entities.get("sample_id")
            stid = entities.get("station_id")
            col_ts = entities.get("collection_time") or entities.get("generic_timestamp")

            missing = []
            if not sid:
                missing.append("`sample_id` (e.g., `FW-2026-0108`)")
            if not stid:
                missing.append("`station_id` (e.g., `STN-GANGA-01`)")
            if not col_ts:
                missing.append("`collection_time` (e.g., `2026-11-13 08:30`)")

            if missing:
                state["pending_intent"] = "register_field_sample"
                state["collected_slots"] = entities
                primary_status = "CLARIFICATION_REQUIRED"
                response_text = (
                    "To register the field sample without guessing missing chain-of-custody metadata, "
                    f"please provide: {', '.join(missing)}."
                )
            else:
                if not parse_iso_timestamp(col_ts):
                    out = ActionOutcome(
                        action_name="register_field_sample",
                        execution_status=ActionExecutionStatus.FAILED,
                        summary=f"Collection timestamp '{col_ts}' is not a valid date/time.",
                        error_code="INVALID_TIMESTAMP",
                    )
                else:
                    rec = FieldSampleRecord(
                        sample_id=sid,
                        station_id=stid,
                        collection_time=col_ts,
                        preserved_properly=entities.get("preserved_properly", True),
                        field_temp_c=entities.get("parameters", {}).get("temperature_c"),
                    )
                    out = self.db.register_field_sample(rec, session_id=session_id)
                outcomes.append(out)
                state["pending_intent"] = None
                state["collected_slots"] = {}
                primary_status = out.execution_status.value
                response_text = self.generator.format_outcomes(
                    outcomes, context_note=" ".join(context_notes) or None
                )

        elif intent == "submit_lab_result":
            sid = entities.get("sample_id")
            ana_ts = entities.get("analysis_time") or entities.get("generic_timestamp")
            params = entities.get("parameters") or {}

            if not sid:
                state["pending_intent"] = "submit_lab_result"
                state["collected_slots"] = entities
                primary_status = "CLARIFICATION_REQUIRED"
                response_text = (
                    "Which `sample_id` do these laboratory results belong to? "
                    "(For example: `FW-2026-0105`)."
                )
            else:
                sample_row = self.db.get_field_sample(sid)
                if not sample_row:
                    out = ActionOutcome(
                        action_name="submit_lab_result",
                        execution_status=ActionExecutionStatus.FAILED,
                        summary=(
                            f"Field sample `{sid}` does not exist in the sampling registry. "
                            "Cannot attach orphan laboratory results; verify the Sample ID or register the field sample first."
                        ),
                        error_code="ORPHAN_SAMPLE_ID",
                    )
                    outcomes.append(out)
                    state["pending_intent"] = None
                    state["collected_slots"] = {}
                    primary_status = out.execution_status.value
                    response_text = self.generator.format_outcomes(outcomes)
                else:
                    missing_slots = []
                    if not ana_ts:
                        missing_slots.append("laboratory `analysis_time` (e.g., `2026-11-12 11:30`)")
                    if not params:
                        missing_slots.append("at least one parameter reading (e.g., `pH 7.4, DO 6.8 mg/L, Nitrate 12 mg/L`)")

                    if missing_slots:
                        state["pending_intent"] = "submit_lab_result"
                        state["collected_slots"] = entities
                        state["active_sample_id"] = sample_row["sample_id"]
                        primary_status = "CLARIFICATION_REQUIRED"
                        response_text = (
                            f"Matched field sample `{sample_row['sample_id']}` at station `{sample_row['station_id']}` "
                            f"(collected `{sample_row['collection_time']}`). I have saved this Sample ID in context — "
                            f"please provide the missing {', and '.join(missing_slots)}."
                        )
                    else:
                        # Check for physically impossible values BEFORE committing corrupt lab rows if negative/impossible?
                        # Actually, let's reject physically impossible sensor readings (like pH 19.5 or negative turbidity -4 NTU)
                        # as FAILED input validation, OR record & flag? Let's reject physically impossible values (< physical_min or > physical_max)
                        # with explicit FAILED status so negative edge-input tests prove invalid input rejection without database corruption!
                        impossible_errors: List[str] = []
                        for p_key, p_val in params.items():
                            spec = FRESHWATER_PARAMETER_SPECS.get(p_key)
                            if spec and (p_val < spec.physical_min or p_val > spec.physical_max):
                                impossible_errors.append(
                                    f"{spec.display_name}={p_val} {spec.unit} (valid physical bounds: [{spec.physical_min}, {spec.physical_max}] {spec.unit})"
                                )

                        if impossible_errors:
                            out = ActionOutcome(
                                action_name="submit_lab_result",
                                execution_status=ActionExecutionStatus.FAILED,
                                summary=(
                                    f"Rejected physically impossible laboratory reading(s) for `{sample_row['sample_id']}`: "
                                    f"{'; '.join(impossible_errors)}. Please re-check instrument units or decimal placement."
                                ),
                                error_code="PHYSICALLY_IMPOSSIBLE_READING",
                                data={"sample_id": sample_row["sample_id"], "invalid_readings": impossible_errors},
                            )
                            self.db.log_audit(
                                "submit_lab_result",
                                out.execution_status,
                                out.data,
                                session_id,
                                sample_row["sample_id"],
                            )
                            outcomes.append(out)
                            # Keep sample_id & valid timestamp in session so user can immediately correct just the reading!
                            state["pending_intent"] = "submit_lab_result"
                            valid_params = {
                                k: v
                                for k, v in params.items()
                                if k in FRESHWATER_PARAMETER_SPECS
                                and FRESHWATER_PARAMETER_SPECS[k].physical_min <= v <= FRESHWATER_PARAMETER_SPECS[k].physical_max
                            }
                            state["collected_slots"] = {
                                "sample_id": sample_row["sample_id"],
                                "analysis_time": ana_ts,
                                "parameters": valid_params,
                            }
                            primary_status = out.execution_status.value
                            response_text = self.generator.format_outcomes(
                                outcomes, context_note=" ".join(context_notes) or None
                            )
                        else:
                            lab_rec = LabResultRecord(
                                sample_id=sample_row["sample_id"],
                                reported_station_id=entities.get("station_id") or sample_row["station_id"],
                                reported_collection_time=entities.get("reported_collection_time") or sample_row["collection_time"],
                                lab_received_time=entities.get("lab_received_time"),
                                analysis_time=ana_ts,
                                parameters=params,
                            )
                            ins_out = self.db.insert_lab_result(lab_rec, session_id=session_id)
                            outcomes.append(ins_out)
                            if ins_out.execution_status == ActionExecutionStatus.SUCCESS:
                                val_out = self.validator.validate_sample(sample_row["sample_id"], session_id=session_id)
                                outcomes.append(val_out)
                            state["pending_intent"] = None
                            state["collected_slots"] = {}
                            state["active_sample_id"] = sample_row["sample_id"]
                            primary_status = outcomes[-1].execution_status.value
                            response_text = self.generator.format_outcomes(
                                outcomes, context_note=" ".join(context_notes) or None
                            )

        elif intent == "validate_sample":
            sid = entities.get("sample_id")
            if not sid:
                candidates = self.db.list_samples(
                    station_id=entities.get("station_id"),
                    basin_keyword=entities.get("basin_keyword"),
                )
                cand_ids = ", ".join(f"`{c['sample_id']}` ({c['station_id']})" for c in candidates[:10])
                state["pending_intent"] = "clarify_sample_selection"
                state["deferred_action_intent"] = "validate_sample"
                primary_status = "CLARIFICATION_REQUIRED"
                response_text = (
                    "Your validation request is ambiguous because no specific Sample ID was provided. "
                    f"Available candidate samples: {cand_ids or 'None'}. "
                    "Please reply with the exact Sample ID you want to validate."
                )
            else:
                val_out = self.validator.validate_sample(sid, session_id=session_id)
                outcomes.append(val_out)
                if "query_guideline" in nlu_res.secondary_intents:
                    retrieved_docs = self.retriever.retrieve(user_message, top_k=2)
                primary_status = val_out.execution_status.value
                response_text = self.generator.format_outcomes(
                    outcomes,
                    retrieved_docs=retrieved_docs or None,
                    context_note=" ".join(context_notes) or None,
                )

        elif intent == "batch_audit":
            b_out = self.validator.batch_validate(
                station_id=entities.get("station_id"),
                basin_keyword=entities.get("basin_keyword"),
                session_id=session_id,
            )
            outcomes.append(b_out)
            if "query_guideline" in nlu_res.secondary_intents or any(
                w in user_message.lower() for w in ["explain", "bis", "limit", "standard"]
            ):
                retrieved_docs = self.retriever.retrieve(user_message, top_k=2)
            primary_status = b_out.execution_status.value
            response_text = self.generator.format_outcomes(
                outcomes,
                retrieved_docs=retrieved_docs or None,
                context_note=" ".join(context_notes) or None,
            )

        elif intent == "flag_for_review":
            sid = entities.get("sample_id")
            if not sid:
                state["pending_intent"] = "clarify_sample_selection"
                state["deferred_action_intent"] = "flag_for_review"
                primary_status = "CLARIFICATION_REQUIRED"
                response_text = "Please specify which `sample_id` should be escalated to the QA Supervisor review queue."
            else:
                reason = entities.get("review_reason") or "Flagged via conversational QA review workflow."
                rev_out = self.db.create_review_escalation(
                    sample_id=sid, reason=reason, session_id=session_id
                )
                outcomes.append(rev_out)
                if "simulate_lims_sync" in nlu_res.secondary_intents:
                    lims_out = self._execute_external_lims_sync(
                        sid,
                        force_offline=bool(entities.get("force_tool_offline")),
                        session_id=session_id,
                    )
                    outcomes.append(lims_out)
                primary_status = rev_out.execution_status.value
                response_text = self.generator.format_outcomes(
                    outcomes, context_note=" ".join(context_notes) or None
                )

        elif intent == "simulate_lims_sync":
            sid = entities.get("sample_id")
            if not sid:
                primary_status = "CLARIFICATION_REQUIRED"
                response_text = "Which `sample_id` would you like to synchronize with the external LIMS connector?"
            else:
                lims_out = self._execute_external_lims_sync(
                    sid,
                    force_offline=bool(entities.get("force_tool_offline")),
                    session_id=session_id,
                )
                outcomes.append(lims_out)
                primary_status = lims_out.execution_status.value
                response_text = self.generator.format_outcomes(
                    outcomes, context_note=" ".join(context_notes) or None
                )

        elif intent == "check_sample_status":
            sid = entities.get("sample_id")
            if sid:
                sample = self.db.get_field_sample(sid)
                if not sample:
                    out = ActionOutcome(
                        action_name="check_sample_status",
                        execution_status=ActionExecutionStatus.FAILED,
                        summary=f"Sample `{sid}` was not found in the database.",
                        error_code="SAMPLE_NOT_FOUND",
                    )
                    outcomes.append(out)
                else:
                    lab = self.db.get_latest_lab_result(sid)
                    flags = self.db.get_validation_flags(sid)
                    out = ActionOutcome(
                        action_name="check_sample_status",
                        execution_status=ActionExecutionStatus.SUCCESS,
                        summary=(
                            f"Sample `{sample['sample_id']}` at `{sample['station_id']}` ({sample['station_name']}) | "
                            f"Collected: `{sample['collection_time']}` | Status: **{sample['validation_status']}** | "
                            f"Lab Record Linked: {'Yes' if lab else 'No'} | Active Flags: {len(flags)}."
                        ),
                        data={"sample": sample, "lab_result": lab, "flags": flags},
                    )
                    outcomes.append(out)
                primary_status = outcomes[-1].execution_status.value
                response_text = self.generator.format_outcomes(
                    outcomes, context_note=" ".join(context_notes) or None
                )
            else:
                all_samples = self.db.list_samples(
                    station_id=entities.get("station_id"),
                    basin_keyword=entities.get("basin_keyword"),
                )
                summary_rows = ", ".join(
                    f"`{s['sample_id']}` ({s['validation_status']})" for s in all_samples
                )
                out = ActionOutcome(
                    action_name="list_samples",
                    execution_status=ActionExecutionStatus.SUCCESS,
                    summary=f"Found {len(all_samples)} sample(s): {summary_rows}",
                    data={"count": len(all_samples)},
                )
                outcomes.append(out)
                primary_status = out.execution_status.value
                response_text = self.generator.format_outcomes(outcomes)

        state["turn_count"] = turn_index
        state["last_action_status"] = primary_status
        self._persist_turn(
            session_id=session_id,
            state=state,
            turn_index=turn_index,
            user_message=user_message,
            intent=intent,
            status=primary_status,
            response_text=response_text,
            metadata={
                "confidence": nlu_res.confidence,
                "entities": entities,
                "secondary_intents": nlu_res.secondary_intents,
            },
        )

        return DialogueTurnOutput(
            session_id=session_id,
            turn_index=turn_index,
            detected_intent=intent,
            intent_confidence=nlu_res.confidence,
            execution_status=primary_status,
            response_text=response_text,
            active_sample_id=state.get("active_sample_id"),
            session_state=state,
            outcomes=[o.model_dump() for o in outcomes],
            retrieved_references=retrieved_docs,
        )

    def _execute_external_lims_sync(
        self,
        sample_id: str,
        force_offline: bool = False,
        session_id: Optional[str] = None,
    ) -> ActionOutcome:
        sample = self.db.get_field_sample(sample_id)
        if not sample:
            return ActionOutcome(
                action_name="external_lims_sync",
                execution_status=ActionExecutionStatus.FAILED,
                summary=f"External LIMS sync aborted: sample `{sample_id}` does not exist.",
                error_code="SAMPLE_NOT_FOUND",
            )

        if force_offline or self.settings.external_lims_mode == "offline_fault":
            out = ActionOutcome(
                action_name="external_lims_sync",
                execution_status=ActionExecutionStatus.FAILED,
                summary=(
                    f"External CPCB-LIMS connector is currently UNAVAILABLE (connection refused / offline mode). "
                    f"Sample `{sample['sample_id']}` remains safely persisted in local SQLite (`{sample['validation_status']}`); "
                    "no external transmission occurred."
                ),
                error_code="EXTERNAL_TOOL_UNAVAILABLE",
                data={"sample_id": sample["sample_id"], "local_state_intact": True},
            )
            self.db.log_audit("external_lims_sync", out.execution_status, out.data, session_id, sample["sample_id"])
            return out

        out = ActionOutcome(
            action_name="external_lims_sync",
            execution_status=ActionExecutionStatus.SIMULATED,
            summary=(
                f"SIMULATION ONLY: Generated CPCB-LIMS JSON packet for sample `{sample['sample_id']}` "
                f"(status `{sample['validation_status']}`). Because external regulatory LIMS writes are disabled in "
                "Phase I academic sandbox, this dispatch was simulated and NOT transmitted to an external server."
            ),
            data={
                "sample_id": sample["sample_id"],
                "validation_status": sample["validation_status"],
                "target_endpoint": "https://sandbox.cpcb-lims.example.org/api/v1/ingest (SIMULATED)",
            },
        )
        self.db.log_audit("external_lims_sync", out.execution_status, out.data, session_id, sample["sample_id"])
        return out

    def _persist_turn(
        self,
        session_id: str,
        state: Dict[str, Any],
        turn_index: int,
        user_message: str,
        intent: str,
        status: str,
        response_text: str,
        metadata: Dict[str, Any],
    ) -> None:
        self.db.save_session_state(session_id, state)
        self.db.record_conversation_turn(
            session_id=session_id,
            turn_index=turn_index,
            user_message=user_message,
            detected_intent=intent,
            execution_status=status,
            assistant_response=response_text,
            metadata=metadata,
        )
