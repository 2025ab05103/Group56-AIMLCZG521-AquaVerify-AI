"""
Member 3 Owned Unit Tests: tests/test_member3_nlu_dialogue.py
Author: PRANJAY GUPTA (Reg No: 2025AA05052 | Email: 2025aa05052@wilp.bits-pilani.ac.in)
Direct unit tests for HybridNLUEngine, Okapi BM25 GuidelineBM25Retriever, and multi-turn coreference.
"""

from src.nlu_dialogue.knowledge_retriever import GuidelineBM25Retriever
from src.nlu_dialogue.nlu_engine import HybridNLUEngine


def test_hybrid_nlu_parameter_and_timestamp_extraction() -> None:
    nlu = HybridNLUEngine()
    parsed = nlu.parse(
        "Submit lab result for FW-2026-0105 analyzed on 2026-11-12 11:30 pH is 9.2 DO 3.4 mg/L Nitrate 54"
    )
    assert parsed.intent == "submit_lab_result"
    assert parsed.entities["sample_id"] == "FW-2026-0105"
    assert parsed.entities["parameters"]["ph"] == 9.2
    assert parsed.entities["parameters"]["nitrate_mg_l"] == 54.0


def test_coreference_and_out_of_domain_detection() -> None:
    nlu = HybridNLUEngine()
    coref = nlu.parse("Escalate it to the QA supervisor due to alkaline runoff")
    assert coref.intent == "flag_for_review"
    assert coref.has_coreference is True

    ood = nlu.parse("Recommend a movie ticket for tonight")
    assert ood.intent == "out_of_domain"


def test_bm25_retriever_index_and_nitrate_citation() -> None:
    retriever = GuidelineBM25Retriever()
    doc_ids = retriever.list_indexed_doc_ids()
    assert "BIS-10500-NITRATE" in doc_ids

    hits = retriever.retrieve("BIS IS 10500 maximum limit for nitrate in freshwater", top_k=2)
    assert len(hits) >= 1
    assert hits[0]["doc_id"] == "BIS-10500-NITRATE"