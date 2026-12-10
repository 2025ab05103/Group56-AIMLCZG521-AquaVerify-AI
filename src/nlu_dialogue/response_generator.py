"""
Member 3 Owned File: src/nlu_dialogue/response_generator.py
Author: PRANJAY GUPTA (Reg No: 2025AA05052 | Email: 2025aa05052@wilp.bits-pilani.ac.in)
Grounded Conversational Response Generator with Mandatory Execution-Status Transparency.
Strictly enforces Deliverable D4 requirement:
  "All tool or backend actions must clearly distinguish successful execution,
   simulated execution, failed execution, and pending approval. The chatbot must
   not report success unless the operation has actually succeeded or is explicitly
   identified as a simulation."
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import httpx

from src.config import Settings
from src.database.schemas import ActionExecutionStatus, ActionOutcome
from src.validation.standards import FRESHWATER_PARAMETER_SPECS


STATUS_LABELS: Dict[ActionExecutionStatus, str] = {
    ActionExecutionStatus.SUCCESS: "[EXECUTION STATUS: SUCCESS — Verified Backend Operation]",
    ActionExecutionStatus.SIMULATED: "[EXECUTION STATUS: SIMULATED — Sandbox Simulation Only; No External Production Write]",
    ActionExecutionStatus.FAILED: "[EXECUTION STATUS: FAILED — Operation Not Completed]",
    ActionExecutionStatus.PENDING_APPROVAL: "[EXECUTION STATUS: PENDING_APPROVAL — Queued for Human QA Supervisor Sign-Off]",
}


class GroundedResponseGenerator:
    """Formats deterministic grounded outputs and optionally polishes prose via OpenAI-compatible API."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def format_outcomes(
        self,
        outcomes: List[ActionOutcome],
        retrieved_docs: Optional[List[Dict[str, Any]]] = None,
        context_note: Optional[str] = None,
    ) -> str:
        sections: List[str] = []
        if context_note:
            sections.append(f"Context Used: {context_note}")

        for outcome in outcomes:
            header = STATUS_LABELS[outcome.execution_status]
            lines = [header, f"Action `{outcome.action_name}`: {outcome.summary}"]

            if outcome.action_name == "validate_sample" and outcome.execution_status == ActionExecutionStatus.SUCCESS:
                d = outcome.data
                lines.append(
                    f"  - Matched Record: Sample `{d.get('sample_id')}` | Station `{d.get('station_id')}` "
                    f"({d.get('station_name')})"
                )
                lines.append(
                    f"  - Timestamps: Collected `{d.get('collection_time')}` -> Analyzed `{d.get('analysis_time')}`"
                )
                lines.append(f"  - Disposition: **{d.get('validation_status')}**")
                if outcome.findings:
                    lines.append("  - Validation Findings:")
                    for idx, f in enumerate(outcome.findings, start=1):
                        lines.append(
                            f"    {idx}. [{f.severity}] `{f.rule_code}` ({f.category}): {f.message} "
                            f"[Observed: {f.observed_value} | Expected: {f.expected_bound} | Ref: {f.standard_ref}]"
                        )
                else:
                    params = d.get("parameters", {})
                    formatted_params = ", ".join(
                        f"{FRESHWATER_PARAMETER_SPECS[k].display_name if k in FRESHWATER_PARAMETER_SPECS else k}={v}"
                        for k, v in params.items()
                    )
                    lines.append(f"  - Verified Parameters: {formatted_params}")

            elif outcome.action_name == "batch_audit" and outcome.execution_status == ActionExecutionStatus.SUCCESS:
                d = outcome.data
                if d.get("validated_samples"):
                    lines.append(f"  - Compliant (VALIDATED): {', '.join(d['validated_samples'])}")
                if d.get("flagged_samples"):
                    lines.append("  - Flagged for Review:")
                    for item in d["flagged_samples"]:
                        lines.append(
                            f"    * `{item['sample_id']}` ({item['station_id']}) -> **{item['status']}** "
                            f"({item['finding_count']} issue(s): {item['top_issue']})"
                        )
                if d.get("pending_lab_samples"):
                    lines.append(f"  - Awaiting Lab Result Entry: {', '.join(d['pending_lab_samples'])}")

            elif outcome.execution_status == ActionExecutionStatus.FAILED and outcome.error_code:
                lines.append(f"  - Diagnostic Code: `{outcome.error_code}` (No state mutation was committed.)")

            elif outcome.execution_status == ActionExecutionStatus.PENDING_APPROVAL:
                d = outcome.data
                lines.append(
                    f"  - Escalation Details: Ticket `#{d.get('review_id')}` | Sample `{d.get('sample_id')}` | "
                    f"Reason: {d.get('reason')}"
                )

            elif outcome.execution_status == ActionExecutionStatus.SIMULATED:
                d = outcome.data
                lines.append(
                    f"  - Simulation Payload Preview: Target `{d.get('target_endpoint', 'CPCB-LIMS-Sandbox')}`, "
                    f"Sample `{d.get('sample_id')}`, Mode=`SIMULATED`."
                )

            sections.append("\n".join(lines))

        if retrieved_docs:
            cite_lines = ["Regulatory & Method References (BM25 Retrieved):"]
            for doc in retrieved_docs:
                cite_lines.append(
                    f"  - **{doc['title']}** (*{doc['source']}*, score={doc['bm25_score']}): {doc['content']}"
                )
            sections.append("\n".join(cite_lines))

        base_response = "\n\n".join(sections)

        if (
            self.settings.llm_provider == "openai_compatible"
            and self.settings.llm_api_key
            and self.settings.llm_api_key != "PLACEHOLDER_DO_NOT_COMMIT_REAL_KEY"
        ):
            polished = self._try_llm_polish(base_response)
            if polished:
                return polished

        return base_response

    def _try_llm_polish(self, grounded_text: str) -> Optional[str]:
        """Optional OpenAI-compatible LLM enhancer; preserves exact status headers if reachable."""
        try:
            url = f"{self.settings.llm_api_base.rstrip('/')}/chat/completions"
            payload = {
                "model": self.settings.llm_model_id,
                "temperature": self.settings.llm_temperature,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are AquaVerify AI. Keep every [EXECUTION STATUS: ...] tag, sample ID, "
                            "timestamp, numeric reading, and citation verbatim. Do not claim success if status "
                            "is FAILED, SIMULATED, or PENDING_APPROVAL."
                        ),
                    },
                    {"role": "user", "content": grounded_text},
                ],
            }
            headers = {"Authorization": f"Bearer {self.settings.llm_api_key}"}
            resp = httpx.post(url, json=payload, headers=headers, timeout=6.0)
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"].strip()
                if "[EXECUTION STATUS:" in content:
                    return content
        except Exception:
            return None
        return None
