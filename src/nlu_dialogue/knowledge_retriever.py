"""
Member 3 Owned File: src/nlu_dialogue/knowledge_retriever.py
Author: PRANJAY GUPTA (Reg No: 2025AA05052 | Email: 2025aa05052@wilp.bits-pilani.ac.in)
Okapi BM25 Retriever over BIS IS 10500:2012, CPCB Surface Water Classes,
and APHA 24th Edition Freshwater QA/QC Standards.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Dict, List

from src.validation.standards import REGULATORY_GUIDELINE_CORPUS

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how",
    "in", "is", "it", "of", "on", "or", "the", "to", "what", "when", "why",
    "with", "explain", "tell", "me", "about", "rule", "standard", "limit",
}


def tokenize_bm25(text: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9_]+", text.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


class GuidelineBM25Retriever:
    """Zero-external-API Okapi BM25 retriever for freshwater validation guidelines."""

    def __init__(
        self,
        corpus: List[Dict[str, str]] | None = None,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> None:
        self.corpus = corpus if corpus is not None else REGULATORY_GUIDELINE_CORPUS
        self.k1 = k1
        self.b = b
        self.doc_tokens: List[List[str]] = []
        self.doc_freqs: Counter[str] = Counter()
        self.doc_lens: List[int] = []

        for doc in self.corpus:
            combined = f"{doc['title']} {doc['source']} {doc['content']}"
            toks = tokenize_bm25(combined)
            self.doc_tokens.append(toks)
            self.doc_lens.append(len(toks))
            for unique_tok in set(toks):
                self.doc_freqs[unique_tok] += 1

        self.num_docs = max(len(self.corpus), 1)
        self.avg_dl = sum(self.doc_lens) / self.num_docs if self.doc_lens else 1.0

    def retrieve(self, query: str, top_k: int = 2) -> List[Dict[str, Any]]:
        q_tokens = tokenize_bm25(query)
        if not q_tokens:
            return []

        scored: List[Dict[str, Any]] = []
        for idx, doc in enumerate(self.corpus):
            toks = self.doc_tokens[idx]
            tf_counter = Counter(toks)
            dl = self.doc_lens[idx]
            score = 0.0
            for qt in q_tokens:
                df = self.doc_freqs.get(qt, 0)
                if df == 0:
                    continue
                idf = math.log(1.0 + (self.num_docs - df + 0.5) / (df + 0.5))
                tf = tf_counter.get(qt, 0)
                if tf > 0:
                    denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self.avg_dl))
                    score += idf * ((tf * (self.k1 + 1.0)) / denom)
            if score > 0.0:
                scored.append(
                    {
                        "doc_id": doc["doc_id"],
                        "title": doc["title"],
                        "source": doc["source"],
                        "content": doc["content"],
                        "bm25_score": round(score, 4),
                    }
                )

        scored.sort(key=lambda item: item["bm25_score"], reverse=True)
        return scored[:top_k]

    def list_indexed_doc_ids(self) -> List[str]:
        """Returns ordered regulatory standard document IDs indexed by Okapi BM25."""
        return [doc["doc_id"] for doc in self.corpus]

