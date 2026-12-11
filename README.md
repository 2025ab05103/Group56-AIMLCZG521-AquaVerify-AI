# AquaVerify AI — Group 56 (AIMLCZG521 Phase I)

**Freshwater Sampling and Laboratory-Result Validation Assistant**  
*BITS Pilani WILP | Conversational AI (`S1-26_AIMLCZG521`) — Assignment 1, Phase I*

| Member | Name | Registration No. | BITS WILP Email | Owned Technical Module |
| :--- | :--- | :--- | :--- | :--- |
| **Member 1 (Coordinator)** | **MOHAN RAO D** | `2025AB05103` | `2025ab05103@wilp.bits-pilani.ac.in` | SQLite WAL Persistence, Status Schemas & Seed Corpus (`src/database/`, `src/config.py`) |
| **Member 2** | **KRISHNAGOPAL RAJAGOPAL NAIR** | `2025AA05451` | `2025aa05451@wilp.bits-pilani.ac.in` | 5-Stage Freshwater Validation Engine & BIS/APHA Standards (`src/validation/`) |
| **Member 3** | **PRANJAY GUPTA** | `2025AA05052` | `2025aa05052@wilp.bits-pilani.ac.in` | Hybrid TF-IDF NLU, Multi-Turn Dialogue State & Okapi BM25 Retriever (`src/nlu_dialogue/`) |
| **Member 4** | **KAPIL VERMA** | `2025AA05748` | `2025aa05748@wilp.bits-pilani.ac.in` | FastAPI Service, Accessible Web Console, CLI & Pytest Suite (`src/api_ui/`, `tests/`) |

---

## 1. Project Purpose & Domain Scope (Appendix A — Group 56)

Environmental water-quality monitoring programs routinely suffer from chain-of-custody mismatches between field grab-sampling logs and laboratory assay sheets—including swapped station identifiers, collection-to-analysis chronological inversions, expired APHA cold-chain holding times, physically impossible sensor typos, and unflagged exceedances of BIS IS 10500:2012 / CPCB freshwater standards.

**AquaVerify AI** is a context-aware, multi-turn conversational AI assistant built with **Python 3.11+, FastAPI, SQLite3 (WAL mode), Hybrid TF-IDF/Regex NLU, and Okapi BM25 Regulatory Retrieval**. It:
1. **Matches** field `sample_id`, `station_id`, and `collection_time` against incoming laboratory analysis records.
2. **Validates** chronological sequence, APHA 24th Ed. preserved/unpreserved holding-time windows, BIS IS 10500:2012 & CPCB Class A–C physicochemical ranges (`pH`, `Dissolved Oxygen`, `Turbidity`, `Nitrate`, `TDS`, `Electrical Conductivity`, `BOD5`, `Temperature`), and APHA 1030-E cross-parameter ion-balance ratios (`TDS/EC`).
3. **Maintains Multi-Turn Dialogue State**, retaining active sample/station context, merging partial slots across turns without re-asking previously supplied data, and resolving pronouns (`"it"`, `"that sample"`).
4. **Enforces Strict Execution-Status Transparency (Deliverable D4)** across every backend/tool action:
   - `SUCCESS`: Verified SQLite persistence or deterministic validation completed.
   - `SIMULATED`: Sandbox external CPCB-LIMS export explicitly flagged as simulation-only.
   - `FAILED`: Graceful rejection of orphan IDs, impossible sensor values, offline tools, or unauthorized overrides.
   - `PENDING_APPROVAL`: Quarantined record queued for human QA Supervisor sign-off.

---

## 2. Repository Structure & Team Ownership

```text
.
├── run.py                                  # Unified launcher (FastAPI Web/REST server or --cli)
├── requirements.txt                        # Reproducible Python dependencies
├── .env.example                            # Safe placeholder environment variables (no secrets)
├── submission_metadata.json                # Centralized submission metadata (team, URLs & commit SHAs)
├── CONTRIBUTIONS.md                        # 4-member ownership matrix, challenges & signed declaration
├── STREAM_LINK.txt                         # Microsoft Stream & GitHub tag submission links
├── src/
│   ├── config.py                           # Environment settings loader [MOHAN RAO D - 2025AB05103]
│   ├── database/                           # [MOHAN RAO D - 2025AB05103] SQLite WAL repository & seed data
│   │   ├── schemas.py
│   │   ├── db_manager.py
│   │   └── seed_data.py
│   ├── validation/                         # [KRISHNAGOPAL R. NAIR - 2025AA05451] 5-stage reconciler & BIS/APHA specs
│   │   ├── standards.py
│   │   └── reconciler.py
│   ├── nlu_dialogue/                       # [PRANJAY GUPTA - 2025AA05052] Hybrid NLU, Multi-Turn DST & BM25
│   │   ├── nlu_engine.py
│   │   ├── knowledge_retriever.py
│   │   ├── dialogue_manager.py
│   │   └── response_generator.py
│   └── api_ui/                             # [KAPIL VERMA - 2025AA05748] FastAPI endpoints, Web UI & CLI
│       ├── app.py
│       ├── routes.py
│       ├── cli_client.py
│       └── static/ (index.html, styles.css, app.js)
├── tests/                                  # 24 automated pytest tests (12 end-to-end + 12 member unit tests)
│   ├── test_phase1_scenarios.py
│   ├── test_member1_database.py
│   ├── test_member2_validation.py
│   ├── test_member3_nlu_dialogue.py
│   └── test_member4_api_ui.py
├── scripts/
│   ├── generate_evidence.py                # Reproducible transcript & latency/accuracy benchmark generator
│   ├── build_report_pdf.py                 # Builds report/Group_56_A1_PhaseI_Report.pdf
│   └── finalize_submission.py              # Synchronizes metadata, declarations & final PDF report
├── evidence/                               # Verified transcripts, 24-test pytest log & benchmark JSON
├── docs/
│   └── ARCHITECTURE_AND_DESIGN.md          # Annotated architecture diagrams, pipeline & design decisions
└── report/
    ├── Group_56_A1_PhaseI_Report.pdf       # Official Phase I Technical Report PDF
    ├── fig1_architecture.png               # Annotated 4-layer architecture diagram
    ├── fig2_pipeline.png                   # End-to-end conversational workflow diagram
    └── prayogshala_screenshots/            # BITS Prayogshala verification screenshots
```

---

## 3. Prerequisites & Reproducible Setup

- **Python**: `3.11+` (tested on Python `3.11.3` Windows & Linux / BITS Prayogshala)
- **External API Keys Required**: **None** (`LLM_PROVIDER="offline"` runs 100% locally and deterministically out-of-the-box; optional OpenAI/Ollama endpoint configurable via `.env`).

### Step-by-Step Installation

**Windows (PowerShell)**:
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

**Linux / macOS / BITS Prayogshala (Bash)**:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

---

## 4. Running the Application

### Option A: Start FastAPI Backend + Interactive Web Console (Recommended)
```bash
python run.py --host 127.0.0.1 --port 8000
```
- **Web Conversational Console & Live Registry**: Open http://127.0.0.1:8000
- **Interactive OpenAPI / Swagger Docs**: Open http://127.0.0.1:8000/docs
- **Health & Telemetry JSON**: Open http://127.0.0.1:8000/api/v1/health

### Option B: Run Interactive Multi-Turn Terminal CLI
```bash
python run.py --cli
```

### Option C: Call the Conversational REST API Directly (`curl`)
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "demo-01", "message": "Validate sample FW-2026-0102"}'
```

---

## 5. Running Automated Tests & Reproducing Evaluation Evidence

```bash
# Run all 24 functional, multi-turn, negative, API, and member module unit tests
pytest -v

# Regenerate all working transcripts and 25-run latency/accuracy benchmarks in evidence/
python scripts/generate_evidence.py

# Sync submission_metadata.json -> CONTRIBUTIONS.md, STREAM_LINK.txt & Group_56_A1_PhaseI_Report.pdf
python scripts/finalize_submission.py
```

---

## 6. Expected Input / Output Summary

- **Inputs**: Natural-language utterances (`"Validate sample FW-2026-0101"`, `"Log a new lab result for FW-2026-0105"`, `"Analyzed on 2026-11-12 11:30. pH is 9.2, DO is 3.4 mg/L, Nitrate is 54 mg/L"`, `"Escalate it to QA supervisor due to industrial runoff and sync to external LIMS"`) or structured JSON via REST endpoints.
- **Outputs**: Grounded responses carrying explicit `[EXECUTION STATUS: SUCCESS | SIMULATED | FAILED | PENDING_APPROVAL]` headers, matched timestamps, rule-coded discrepancy findings with BIS IS 10500 / CPCB / APHA citations, and persistent SQLite audit logs.

---

## 7. Known Phase I Limitations & Planned Phase II Extensions

- **Current Phase I Limitations**:
  1. Guideline retrieval operates over a curated in-repo corpus of BIS IS 10500:2012, CPCB, and APHA 24th Ed. rules using lexical Okapi BM25 rather than full multi-PDF dense+sparse hybrid indexing.
  2. External state/CPCB LIMS synchronization runs in an explicit `SIMULATED` sandbox mode (`EXTERNAL_LIMS_MODE=simulated`) to prevent unapproved external network writes.
  3. Human QA Supervisor sign-off queues records in `PENDING_APPROVAL`; role-authenticated supervisor approval UI is scheduled for Phase II.
- **Planned Phase II Extension (Appendix A — Group 56)**:
  - Multi-document regulatory & SOP PDF RAG with inline passage citations, spatiotemporal basin trend analytics dashboard, and automated compliance report drafting with role-based supervisor sign-off.
