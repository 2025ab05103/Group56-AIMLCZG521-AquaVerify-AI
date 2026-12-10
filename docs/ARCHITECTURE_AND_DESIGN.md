# AquaVerify AI (Group 56) — System Architecture & Technical Design (Deliverable D2)

## 1. High-Level System Architecture

```mermaid
flowchart TD
    User["Field Sampler / Lab Analyst / QA Coordinator"] --> WebUI["Accessible Web Console (HTML/CSS/JS)"]
    User --> CLI["Interactive Terminal CLI (cli_client.py)"]
    User --> REST["REST API Consumer / Swagger (/docs)"]

    WebUI --> FastAPI["FastAPI Service Router - KAPIL VERMA (2025AA05748) (src/api_ui/routes.py)"]
    CLI --> DM["Conversational Dialogue Manager (src/nlu_dialogue/dialogue_manager.py)"]
    REST --> FastAPI
    FastAPI --> DM

    subgraph NLU_Layer["Conversational AI & Retrieval Layer — PRANJAY GUPTA (2025AA05052)"]
        DM --> NLU["Hybrid NLU Engine: TF-IDF Cosine + Regex Entity Extractor"]
        DM --> DST["Multi-Turn Dialogue State Tracker (Slot Carry-Over & Coreference)"]
        DM --> BM25["Okapi BM25 Standard Retriever (BIS IS 10500 / CPCB / APHA)"]
        DM --> Gen["Grounded Response Generator + Optional OpenAI-Compat LLM Polish"]
    end

    subgraph Domain_Layer["Freshwater Reconciliation & Validation Layer — KRISHNAGOPAL RAJAGOPAL NAIR (2025AA05451)"]
        DM --> Val["5-Stage Freshwater Validation Engine (src/validation/reconciler.py)"]
        Val --> Rules["Standards & Thresholds Spec (src/validation/standards.py)"]
    end

    subgraph Data_Layer["Persistence & Chain-of-Custody Layer — MOHAN RAO D (2025AB05103, Coordinator)"]
        DM --> DB["SQLite3 Repository Manager (src/database/db_manager.py)"]
        Val --> DB
        DB --> SQLite[("aquaverify_group56.db\n8 Relational Tables (WAL Mode)")]
    end

    DM --> ExtLIMS["External CPCB-LIMS Sandbox Adapter\n(Explicit SIMULATED / Offline FAILED Guard)"]
```

---

## 2. User-to-Response Conversational Pipeline

1. **Input Preprocessing & Normalization (`HybridNLUEngine.parse`)**:
   - Whitespace normalization, case-folded token analysis, regex extraction of `sample_id` (`FW-YYYY-NNNN`), `station_id` (`STN-NAME-NN`), basin keywords, role-attributed ISO-8601 timestamps (`collection_time`, `lab_received_time`, `analysis_time`), 8 physicochemical parameters with units/signs, anaphoric pronouns (`it`, `that sample`, `its`), and review reasons.
2. **Hybrid Intent Scoring**:
   - Computes sublinear TF-IDF `(1, 2)` n-gram cosine similarity against 53 labeled domain exemplars across 10 intents, fused with deterministic structural rule boosts and out-of-domain threshold gating (`confidence < 0.42` without domain terms -> `out_of_domain`). Also detects compound secondary intents (`simulate_lims_sync`, `query_guideline`).
3. **Multi-Turn Dialogue State Tracking (`ConversationalDialogueManager.handle_turn`)**:
   - Loads `conversation_sessions` JSON state (`active_sample_id`, `active_station_id`, `pending_intent`, `collected_slots`, `turn_count`).
   - Merges partial slots across turns without re-asking previously supplied entities.
   - Resolves pronouns (`"it"`) to `active_sample_id`, or triggers `CLARIFICATION_REQUIRED` with candidate IDs when requests are genuinely ambiguous.
4. **Domain Validation & Backend Execution**:
   - Executes 5-stage deterministic validation (`evaluate_pair`):
     - *Stage 1*: Sample ID & Station ID chain-of-custody match.
     - *Stage 2*: Collection timestamp match (`<= 5 min` tolerance) & chronological ordering (`collection_time <= lab_received_time <= analysis_time`).
     - *Stage 3*: Cold-chain preservation & APHA Table 1060:I maximum holding-time check (e.g., BOD5 `<= 48h` preserved / `<= 24h` unpreserved; Nitrate `<= 96h` preserved / `<= 48h` unpreserved).
     - *Stage 4*: Instrument physical bounds + BIS IS 10500:2012 / CPCB acceptable & permissible range verification.
     - *Stage 5*: APHA 1030-E cross-parameter ion-balance consistency (`TDS / EC` in `[0.50, 0.90]`) and `DO / BOD` conflict check.
5. **Grounded Response Generation & Status Transparency (`GroundedResponseGenerator`)**:
   - Prepends mandatory `[EXECUTION STATUS: SUCCESS | SIMULATED | FAILED | PENDING_APPROVAL]` headers to every action output, embeds BM25-retrieved regulatory citations, persists turn history & audit logs in SQLite, and returns structured JSON.

---

## 3. Technology Selection & Trade-Off Matrix

| Architectural Component | Chosen Technology | Alternatives Considered | Justification & Engineering Trade-Offs |
| :--- | :--- | :--- | :--- |
| **API & Web Service** | **FastAPI + Uvicorn + Pydantic v2** | Flask, Streamlit | Native async/OpenAPI `/docs`, strict Pydantic schema validation, and clean separation between REST API and static web UI/CLI; slightly more boilerplate than Streamlit but superior API testability (`TestClient`). |
| **NLU & Intent Routing** | **Hybrid TF-IDF Cosine (`scikit-learn`) + Regex Entity Rules** | Cloud LLM-only router, Heavy BERT fine-tune | Sub-5 ms deterministic latency on CPU VMs (BITS Prayogshala), zero API key dependency, 100% reproducible results, and exact numeric extraction; less flexible on highly idiomatic slang than a 70B LLM (mitigated via optional `.env` LLM adapter). |
| **Knowledge Retrieval** | **Local Okapi BM25 (`k1=1.5, b=0.75`)** | ChromaDB + dense embeddings | Exact lexical sensitivity to regulatory codes (`IS 10500`, `45 mg/L`, `1030-E`, `BOD5`), zero GPU/model-download overhead in Phase I; Phase II will extend to hybrid dense+BM25 document RAG over full multi-page PDFs. |
| **Persistence & State** | **SQLite3 (WAL mode, Foreign Keys)** | PostgreSQL, Flat JSON files | Zero-daemon single-file deployment ideal for reproducible grading, while providing full ACID transactions, relational foreign keys, and multi-session state persistence that flat JSON lacks. |

---

## 4. Planned Phase II Extension (For Faculty Approval)

Aligned with Appendix A (Group 56), Phase II will extend this identical repository (`tag: assignment-2`) with:
1. **Multi-Document Regulatory & SOP RAG**: Chunked ingestion and hybrid BM25 + dense vector retrieval over full BIS IS 10500, CPCB Basin Manuals, and Lab SOP PDFs with inline paragraph-level citations.
2. **Spatiotemporal Basin Trend Dashboard**: Multi-week parameter time-series visualization, seasonal anomaly drift detection, and station-level exceedance heatmaps.
3. **Automated Compliance Report Drafting & Role-Based Approval Workflow**: Grounded regulatory summary report generation with cited source passages and authenticated QA Supervisor sign-off transitions (`PENDING_APPROVAL -> APPROVED / REJECTED`).
