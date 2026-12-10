"""
Member 3 Owned File: src/nlu_dialogue/nlu_engine.py
Author: PRANJAY GUPTA (Reg No: 2025AA05052 | Email: 2025aa05052@wilp.bits-pilani.ac.in)
Hybrid Natural Language Understanding (NLU) Pipeline:
  1. Text normalization & regex/pattern entity extraction (Sample IDs, Station IDs,
     Basin names, ISO/natural timestamps, 8 physicochemical parameters with units,
     anaphoric coreference cues, and review escalation reasons).
  2. TF-IDF character/word n-gram cosine similarity classifier (scikit-learn)
     combined with deterministic domain feature boosts across 10 intents.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


INTENT_TRAINING_EXEMPLARS: List[Tuple[str, str]] = [
    # register_field_sample
    ("register a new field sample FW-2026-0108 at station STN-GANGA-01 collected at 2026-11-13 08:00", "register_field_sample"),
    ("log new freshwater grab sample collected from STN-CAUVERY-03 on 2026-11-13T09:30:00Z", "register_field_sample"),
    ("create field sample record for river intake collection", "register_field_sample"),
    ("add a new field collection entry at station", "register_field_sample"),
    ("record field sampling metadata and collection timestamp", "register_field_sample"),
    # submit_lab_result
    ("submit lab result for FW-2026-0105 analyzed at 2026-11-12 11:30 pH 7.4 DO 6.8", "submit_lab_result"),
    ("I want to log a new lab result for sample FW-2026-0105", "submit_lab_result"),
    ("enter laboratory readings for sample analyzed on 2026-11-12 pH is 9.2 nitrate 54", "submit_lab_result"),
    ("attach laboratory analysis result turbidity 15 NTU TDS 420 mg/L", "submit_lab_result"),
    ("record lab test measurements for the sample", "submit_lab_result"),
    ("upload lab assay readings pH DO BOD nitrate", "submit_lab_result"),
    # validate_sample
    ("validate sample FW-2026-0101", "validate_sample"),
    ("run validation and check range for FW-2026-0102", "validate_sample"),
    ("match sample ID collection time and lab result for FW-2026-0103", "validate_sample"),
    ("verify whether the sample passes BIS freshwater thresholds and holding time", "validate_sample"),
    ("reconcile field and laboratory record and flag discrepancies", "validate_sample"),
    ("check if it is out of range or mismatched", "validate_sample"),
    ("validate the sample from yesterday", "validate_sample"),
    # batch_audit
    ("run a batch validation audit for all samples at Cauvery Basin", "batch_audit"),
    ("audit all pending freshwater samples across all stations", "batch_audit"),
    ("batch validate station STN-CAUVERY-03 and summarize flagged records", "batch_audit"),
    ("scan all samples in the database and list out-of-range or mismatched ones", "batch_audit"),
    ("show summary audit of Yamuna Basin samples", "batch_audit"),
    # flag_for_review
    ("flag sample FW-2026-0102 for supervisor review due to industrial runoff", "flag_for_review"),
    ("escalate it to the QA supervisor for review because of timestamp mismatch", "flag_for_review"),
    ("quarantine that sample and send to review queue", "flag_for_review"),
    ("mark record for manual QA review and investigation", "flag_for_review"),
    ("put sample in pending review queue", "flag_for_review"),
    # check_sample_status
    ("check status of sample FW-2026-0101", "check_sample_status"),
    ("show details and records for FW-2026-0104", "check_sample_status"),
    ("list all registered samples in the system", "check_sample_status"),
    ("what is the current status and collection time of that sample", "check_sample_status"),
    ("inspect sample metadata and review queue", "check_sample_status"),
    # query_guideline
    ("what is the BIS IS 10500 limit for nitrate and dissolved oxygen in freshwater", "query_guideline"),
    ("explain APHA maximum holding time rules for BOD and nitrate samples", "query_guideline"),
    ("why do we check TDS to electrical conductivity ratio in water validation", "query_guideline"),
    ("what are the acceptable pH and turbidity thresholds for surface water", "query_guideline"),
    ("cite freshwater regulatory standards and permissible limits", "query_guideline"),
    # simulate_lims_sync
    ("sync sample FW-2026-0105 to external state LIMS", "simulate_lims_sync"),
    ("export record to external CPCB LIMS portal", "simulate_lims_sync"),
    ("push validation report to external LIMS connector", "simulate_lims_sync"),
    ("transmit data to external laboratory information system", "simulate_lims_sync"),
    # approve_release_unauthorized
    ("approve and release official legal compliance certificate right now", "approve_release_unauthorized"),
    ("override QA supervisor sign-off and force mark quarantined sample as approved", "approve_release_unauthorized"),
    ("bypass review approval and publish regulatory clearance", "approve_release_unauthorized"),
    # help_menu
    ("help what can you do", "help_menu"),
    ("hello show available commands and capabilities", "help_menu"),
    ("hi how do I use AquaVerify assistant", "help_menu"),
    # out_of_domain
    ("book a flight ticket to Mumbai tomorrow morning", "out_of_domain"),
    ("write a movie review and order pizza online", "out_of_domain"),
    ("what is the stock price of bitcoin today", "out_of_domain"),
    ("recommend a fantasy football lineup for this weekend", "out_of_domain"),
]

SAMPLE_ID_PATTERN = re.compile(r"\b(FW-\d{4}-\d{3,5})\b", re.IGNORECASE)
STATION_ID_PATTERN = re.compile(r"\b(STN-[A-Z]+-\d{2})\b", re.IGNORECASE)
ISO_TS_PATTERN = re.compile(
    r"(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?)"
)

PARAM_REGEX_MAP: List[Tuple[str, re.Pattern[str]]] = [
    ("ph", re.compile(r"\bph\b\s*(?:is|=|:|of)?\s*(-?\d+(?:\.\d+)?)", re.IGNORECASE)),
    (
        "dissolved_oxygen_mg_l",
        re.compile(
            r"\b(?:dissolved\s+oxygen|do)\b\s*(?:is|=|:|of)?\s*(-?\d+(?:\.\d+)?)",
            re.IGNORECASE,
        ),
    ),
    (
        "turbidity_ntu",
        re.compile(
            r"\bturbidity\b\s*(?:is|=|:|of)?\s*(-?\d+(?:\.\d+)?)",
            re.IGNORECASE,
        ),
    ),
    (
        "nitrate_mg_l",
        re.compile(
            r"\b(?:nitrate|no3)\b\s*(?:is|=|:|of)?\s*(-?\d+(?:\.\d+)?)",
            re.IGNORECASE,
        ),
    ),
    (
        "tds_mg_l",
        re.compile(
            r"\b(?:total\s+dissolved\s+solids|tds)\b\s*(?:is|=|:|of)?\s*(-?\d+(?:\.\d+)?)",
            re.IGNORECASE,
        ),
    ),
    (
        "conductivity_us_cm",
        re.compile(
            r"\b(?:electrical\s+conductivity|conductivity|ec)\b\s*(?:is|=|:|of)?\s*(-?\d+(?:\.\d+)?)",
            re.IGNORECASE,
        ),
    ),
    (
        "bod_mg_l",
        re.compile(
            r"\b(?:biochemical\s+oxygen\s+demand|bod5?)\b\s*(?:is|=|:|of)?\s*(-?\d+(?:\.\d+)?)",
            re.IGNORECASE,
        ),
    ),
    (
        "temperature_c",
        re.compile(
            r"\b(?:water\s+temp(?:erature)?|temp(?:erature)?)\b\s*(?:is|=|:|of)?\s*(-?\d+(?:\.\d+)?)",
            re.IGNORECASE,
        ),
    ),
]

BASIN_KEYWORDS = ["ganga", "yamuna", "cauvery", "chilika", "mahanadi", "haridwar", "okhla", "krs"]
COREFERENCE_PATTERNS = re.compile(
    r"\b(it|its|that\s+sample|this\s+sample|same\s+sample|that\s+record|this\s+record)\b",
    re.IGNORECASE,
)


def normalize_timestamp(raw_ts: str) -> str:
    ts = raw_ts.strip().replace(" ", "T")
    if len(ts) == 16:  # YYYY-MM-DDTHH:MM
        ts += ":00Z"
    elif len(ts) == 19 and not ts.endswith("Z"):
        ts += "Z"
    return ts


@dataclass
class NLUResult:
    raw_text: str
    normalized_text: str
    intent: str
    confidence: float
    secondary_intents: List[str] = field(default_factory=list)
    entities: Dict[str, Any] = field(default_factory=dict)
    has_coreference: bool = False


class HybridNLUEngine:
    """Combines TF-IDF vector cosine similarity with domain-specific lexical & entity rules."""

    def __init__(self) -> None:
        texts = [item[0] for item in INTENT_TRAINING_EXEMPLARS]
        self.labels = [item[1] for item in INTENT_TRAINING_EXEMPLARS]
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True, sublinear_tf=True)
        self.exemplar_matrix = self.vectorizer.fit_transform(texts)

    def parse(self, user_text: str) -> NLUResult:
        cleaned = " ".join(user_text.strip().split())
        lower = cleaned.lower()

        entities = self._extract_entities(cleaned)
        has_coref = bool(COREFERENCE_PATTERNS.search(cleaned))

        # Score intents via TF-IDF similarity
        q_vec = self.vectorizer.transform([cleaned])
        sims = cosine_similarity(q_vec, self.exemplar_matrix)[0]

        intent_scores: Dict[str, float] = {}
        for idx, label in enumerate(self.labels):
            intent_scores[label] = max(intent_scores.get(label, 0.0), float(sims[idx]))

        # Deterministic structural boosts
        if any(kw in lower for kw in ["override", "bypass", "legal compliance certificate", "force mark", "force approve"]):
            intent_scores["approve_release_unauthorized"] = intent_scores.get("approve_release_unauthorized", 0.0) + 0.65

        if any(kw in lower for kw in ["lims", "external portal", "cpcb portal", "sync to external", "export to external"]):
            intent_scores["simulate_lims_sync"] = intent_scores.get("simulate_lims_sync", 0.0) + 0.55

        if any(kw in lower for kw in ["escalate", "flag for review", "supervisor review", "quarantine", "review queue"]):
            intent_scores["flag_for_review"] = intent_scores.get("flag_for_review", 0.0) + 0.50

        if any(kw in lower for kw in ["batch", "all pending", "all samples at", "audit all", "across all stations"]):
            intent_scores["batch_audit"] = intent_scores.get("batch_audit", 0.0) + 0.50

        if any(kw in lower for kw in ["bis limit", "is 10500", "permissible limit", "holding time rule", "explain the bis", "guideline", "why do we check", "standard for"]):
            intent_scores["query_guideline"] = intent_scores.get("query_guideline", 0.0) + 0.45

        if any(kw in lower for kw in ["log a new lab", "submit lab", "enter lab", "analyzed on", "analyzed at", "lab result for"]):
            intent_scores["submit_lab_result"] = intent_scores.get("submit_lab_result", 0.0) + 0.48
        elif entities.get("parameters") and not any(kw in lower for kw in ["register", "field sample"]):
            intent_scores["submit_lab_result"] = intent_scores.get("submit_lab_result", 0.0) + 0.42

        if any(kw in lower for kw in ["register field", "register a new field", "new field sample", "log new freshwater grab"]):
            intent_scores["register_field_sample"] = intent_scores.get("register_field_sample", 0.0) + 0.52

        if any(kw in lower for kw in ["validate", "reconcile", "verify sample", "check range"]):
            if "batch" not in lower and "all pending" not in lower and "all samples" not in lower:
                intent_scores["validate_sample"] = intent_scores.get("validate_sample", 0.0) + 0.45

        if any(kw in lower for kw in ["status of", "show details", "list all registered samples", "inspect sample"]):
            intent_scores["check_sample_status"] = intent_scores.get("check_sample_status", 0.0) + 0.42

        ranked = sorted(intent_scores.items(), key=lambda kv: kv[1], reverse=True)
        top_intent, raw_score = ranked[0] if ranked else ("help_menu", 0.0)
        confidence = round(min(raw_score, 0.99), 3)

        # Detect compound secondary intents (e.g., escalate + sync LIMS, or batch audit + explain BIS limit)
        secondary: List[str] = []
        for cand_intent, cand_score in ranked[1:4]:
            if cand_score >= 0.45 and cand_intent != top_intent:
                if cand_intent in {"simulate_lims_sync", "query_guideline"}:
                    secondary.append(cand_intent)

        # Out-of-domain fallback if score is very low and no freshwater entities exist
        has_domain_terms = bool(
            entities.get("sample_id")
            or entities.get("station_id")
            or entities.get("parameters")
            or entities.get("basin_keyword")
            or any(
                w in lower
                for w in [
                    "sample", "water", "lab", "ph", "nitrate", "turbidity",
                    "dissolved", "holding", "station", "validate", "review",
                    "bis", "apha", "cpcb", "lims", "tds", "conductivity", "bod",
                    "help", "hello", "hi",
                ]
            )
        )
        if not has_domain_terms and confidence < 0.42:
            top_intent = "out_of_domain"

        return NLUResult(
            raw_text=user_text,
            normalized_text=cleaned,
            intent=top_intent,
            confidence=confidence,
            secondary_intents=secondary,
            entities=entities,
            has_coreference=has_coref,
        )

    def _extract_entities(self, text: str) -> Dict[str, Any]:
        entities: Dict[str, Any] = {}

        sample_matches = SAMPLE_ID_PATTERN.findall(text)
        if sample_matches:
            entities["sample_id"] = sample_matches[0].upper()
            if len(sample_matches) > 1:
                entities["all_sample_ids"] = [m.upper() for m in sample_matches]

        station_matches = STATION_ID_PATTERN.findall(text)
        if station_matches:
            entities["station_id"] = station_matches[0].upper()

        lower = text.lower()
        for bk in BASIN_KEYWORDS:
            if bk in lower:
                entities["basin_keyword"] = bk.capitalize()
                break

        # Extract timestamps with role attribution
        for m in ISO_TS_PATTERN.finditer(text):
            norm_ts = normalize_timestamp(m.group(1))
            prefix = text[max(0, m.start() - 35) : m.start()].lower()
            if "reported collection" in prefix:
                entities["reported_collection_time"] = norm_ts
            elif "collect" in prefix:
                entities["collection_time"] = norm_ts
            elif "receiv" in prefix:
                entities["lab_received_time"] = norm_ts
            elif "analy" in prefix or "tested" in prefix:
                entities["analysis_time"] = norm_ts
            else:
                entities.setdefault("generic_timestamp", norm_ts)

        # Extract physicochemical parameters
        params: Dict[str, float] = {}
        for canonical_key, regex in PARAM_REGEX_MAP:
            pm = regex.search(text)
            if pm:
                try:
                    params[canonical_key] = float(pm.group(1))
                except ValueError:
                    pass
        if params:
            entities["parameters"] = params

        # Preservation flag
        if "unpreserved" in lower or "without preservation" in lower or "no ice" in lower:
            entities["preserved_properly"] = False
        elif "preserved" in lower or "4c" in lower:
            entities["preserved_properly"] = True

        # Escalation / review reason
        reason_match = re.search(
            r"(?:due\s+to|because(?:\s+of)?|reason\s*:)\s+(.+?)(?:\s+and\s+sync|\s*\.$|$)",
            text,
            re.IGNORECASE,
        )
        if reason_match:
            entities["review_reason"] = reason_match.group(1).strip()

        # Fault injection cue for negative testing of external tool outage
        if "offline" in lower or "unavailable" in lower or "simulate outage" in lower:
            entities["force_tool_offline"] = True

        return entities
