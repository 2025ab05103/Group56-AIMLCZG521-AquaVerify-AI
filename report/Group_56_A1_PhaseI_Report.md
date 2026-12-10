# Assignment 1 — Phase I Technical Report (Group 56)
## AquaVerify AI: Context-Aware Freshwater Sampling and Laboratory-Result Validation Assistant

- **Course**: Conversational AI (`S1-26_AIMLCZG521`) — BITS Pilani WILP
- **Group Number**: Group 56 (Appendix A Restricted Topic)
- **Team Members (4 Registered Members)**:
  1. **MOHAN RAO D** (`2025AB05103` | `2025ab05103@wilp.bits-pilani.ac.in`) — *Group Coordinator* | SQLite WAL Relational Persistence, Status Schemas & Synthetic Seed Corpus (`src/database/`)
  2. **KRISHNAGOPAL RAJAGOPAL NAIR** (`2025AA05451` | `2025aa05451@wilp.bits-pilani.ac.in`) | 5-Stage Freshwater Reconciliation, Holding-Time & Physicochemical Validation Engine (`src/validation/`)
  3. **PRANJAY GUPTA** (`2025AA05052` | `2025aa05052@wilp.bits-pilani.ac.in`) | Hybrid TF-IDF NLU, Multi-Turn Dialogue State Tracker & Okapi BM25 Guideline Retriever (`src/nlu_dialogue/`)
  4. **KAPIL VERMA** (`2025AA05748` | `2025aa05748@wilp.bits-pilani.ac.in`) | FastAPI Orchestrator, Execution-Status Guardrails, Accessible Web Console, CLI & Test Suite (`src/api_ui/, tests/, scripts/`)
- **GitHub Repository URL (Tag `assignment-1`)**: `https://github.com/2025ab05103/Group56-AIMLCZG521-AquaVerify-AI`
- **Microsoft Stream Video URL**: `PENDING_MICROSOFT_STREAM_URL`

---

## Abstract
Freshwater quality monitoring networks rely on accurate linkage between field grab-sampling logs and laboratory physicochemical assay records. Manual reconciliation frequently misses swapped station identifiers, chronological collection-to-analysis inversions, expired APHA cold-chain holding windows, and cross-parameter calibration drift. **AquaVerify AI** is a reproducible, context-aware conversational AI assistant built in Python 3.11 using FastAPI, SQLite3 (WAL mode), a hybrid TF-IDF + regex NLU engine, multi-turn Dialogue State Tracking (DST), and local Okapi BM25 retrieval over BIS IS 10500:2012, CPCB, and APHA 24th Edition standards. Across 17 evaluated turns spanning 7 scenarios (5 functional use cases + 2 multi-turn negative/edge suites) and 12 automated `pytest` tests, AquaVerify AI achieves `100.0%` intent accuracy, `100.0%` execution-status contract fidelity (`SUCCESS`, `SIMULATED`, `FAILED`, `PENDING_APPROVAL`), and `55.59 ms` mean turn latency (`p95 = 52.04 ms` over 25 repeated runs).

---

## 1. Problem Definition, Boundaries, Objectives & Five Use Cases (Deliverable D1)
- **Real-World Problem**: Environmental laboratories and river-basin boards process hundreds of grab samples where field metadata and laboratory assay results arrive asynchronously. Transcription errors, depleted cold-chain ice packs (>48h transit), swapped TDS/Conductivity columns, or out-of-range pH/DO/Nitrate values can corrupt regulatory reporting if not caught prior to clearance.
- **Target Users**: Field hydrology sampling teams, water-quality laboratory analysts, and QA/QC compliance supervisors.
- **System Boundaries**: Operates strictly on authorized synthetic freshwater data; enforces BIS IS 10500:2012, CPCB Class A–C, and APHA 24th Ed. checks; prohibits automated bypass of human QA Supervisor approval (`PENDING_APPROVAL`); explicitly labels external CPCB-LIMS exports as `SIMULATED` in Phase I.
- **Measurable Objectives**: (1) 100% detection precision/recall on synthetic seed discrepancies; (2) zero re-prompting for slots already supplied in earlier turns; (3) sub-100 ms local CPU response latency on BITS Prayogshala without mandatory paid cloud keys.

| ID | Use Case Scenario | Example User Input | Expected Behavior & Disposition |
| :--- | :--- | :--- | :--- |
| **UC-1** | Valid Field-to-Lab Match & Clearance | `Validate sample FW-2026-0101` | Matches `STN-GANGA-01` & `2026-11-10T08:30:00Z`, verifies 3.75h holding time & 8 BIS parameters -> `VALIDATED` (`SUCCESS`). |
| **UC-2** | Out-of-Range Parameter Auto-Flagging | `Run validation and check range for FW-2026-0102` | Flags alkaline `pH=9.6`, hypoxic `DO=2.3`, `Turbidity=44 NTU`, `Nitrate=68.5 mg/L`, `BOD=19.5` -> `FLAGGED_OUT_OF_RANGE` (`SUCCESS`). |
| **UC-3** | Timestamp Inversion & Holding-Time Breach | `Match sample ID, collection time and lab result for FW-2026-0103` (and `0104`) | Detects station mismatch, chronological inversion (`11:45Z < 14:20Z`), and 99.5h unpreserved delay -> `FLAGGED_MISMATCH` (`SUCCESS`). |
| **UC-4** | Multi-Turn Lab Entry, Pronoun Escalation & LIMS Sync | Turn 1: `Log a new lab result for FW-2026-0105` -> Turn 2: `Analyzed on 2026-11-12 11:30. pH is 9.2...` -> Turn 3: `Escalate it... and sync to external LIMS` | Retains `FW-2026-0105` across turns without repetition, resolves `"it"`, queues Ticket #1 (`PENDING_APPROVAL`) & sandbox LIMS (`SIMULATED`). |
| **UC-5** | Batch Basin Audit & Cited Guideline Retrieval | `Run a batch validation audit for Cauvery Basin and explain BIS limit for Nitrate` | Audits all 3 Cauvery samples and retrieves ranked Okapi BM25 BIS IS 10500 / APHA citations (`SUCCESS`). |

---

## 2. Architecture, Data Flow & Technical Design (Deliverable D2)
![Figure 1: Modular Architecture](fig1_architecture.png)
![Figure 2: Conversational Workflow](fig2_pipeline.png)

---

## 3. Evaluation Metrics, Reproducibility & Experimental Results (Deliverables D3 & D4)
- **Runtime**: Python `3.11.3` on `Windows-10-10.0.26200-SP0`; `fastapi 0.166.0`, `pydantic 2.14.4`, `scikit-learn 1.9.1`, `sqlite3` (WAL), `pytest 9.2.0`.
- **Quantitative Results**: `12 / 12` automated `pytest` tests passed (`100%`); `100.0%` intent & execution-status contract accuracy (`17 / 17` turns); Mean turn latency `48.34 ms` (Repeated N=25 benchmark: Mean `55.59 ms`, p95 `52.04 ms`).

---

## 4. Individual Contribution Matrix & Signed Declaration (Deliverable D5)

| Member | Name, Reg No. & Email | Technical Contribution | Video Timestamp | Demonstrated Component | Repository Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Member 1** *(Coord.)* | MOHAN RAO D<br>`2025AB05103`<br>`2025ab05103@wilp.bits-pilani.ac.in` | SQLite WAL Relational Persistence, Status Schemas & Synthetic Seed Corpus | `00:00 - 04:15` | Initializes WAL-mode SQLite schema, seeds 4 Indian basin stations & 7 synthetic samples, demonstrates duplicate/orphan integrity checks and ActionExecutionStatus audit ledger. | `src/database/schemas.py, src/database/db_manager.py, src/database/seed_data.py, src/config.py, tests/test_member1_database.py` (Commit: `365669d`) |
| **Member 2** | KRISHNAGOPAL RAJAGOPAL NAIR<br>`2025AA05451`<br>`2025aa05451@wilp.bits-pilani.ac.in` | 5-Stage Freshwater Reconciliation, Holding-Time & Physicochemical Validation Engine | `04:15 - 08:30` | Executes validate_sample & batch_validate across UC-1 (FW-2026-0101 valid), UC-2 (FW-2026-0102 BIS IS 10500 breaches), UC-3 (FW-2026-0103 chronological inversion & FW-2026-0104 >48h holding-time breach), and TDS/EC ion-balance check (FW-2026-0106). | `src/validation/standards.py, src/validation/reconciler.py, tests/test_member2_validation.py` (Commit: `PENDING_COMMIT_M2`) |
| **Member 3** | PRANJAY GUPTA<br>`2025AA05052`<br>`2025aa05052@wilp.bits-pilani.ac.in` | Hybrid TF-IDF NLU, Multi-Turn Dialogue State Tracker & Okapi BM25 Guideline Retriever | `08:30 - 12:45` | Demonstrates TF-IDF + regex hybrid intent classification, 3-turn contextual slot filling & pronoun coreference ('it' in UC-4 on FW-2026-0105), BM25 BIS/APHA citation retrieval (UC-5), and grounded response formatting. | `src/nlu_dialogue/nlu_engine.py, src/nlu_dialogue/knowledge_retriever.py, src/nlu_dialogue/dialogue_manager.py, src/nlu_dialogue/response_generator.py, tests/test_member3_nlu_dialogue.py` (Commit: `PENDING_COMMIT_M3`) |
| **Member 4** | KAPIL VERMA<br>`2025AA05748`<br>`2025aa05748@wilp.bits-pilani.ac.in` | FastAPI Orchestrator, Execution-Status Guardrails, Accessible Web Console, CLI & Test Suite | `12:45 - 17:00` | Starts FastAPI server & interactive web console + CLI, executes negative/edge tests (NEG-1 orphan ID & impossible pH 19.5, NEG-2 LIMS outage & unauthorized release block), runs pytest -v (12/12 pass) and 25-run benchmark script. | `src/api_ui/app.py, src/api_ui/routes.py, src/api_ui/cli_client.py, src/api_ui/static/*, tests/test_phase1_scenarios.py, tests/test_member4_api_ui.py, scripts/generate_evidence.py` (Commit: `PENDING_COMMIT_M4`) |

### Individual Contribution Declaration
We declare that the identified contributions are accurate, code and evaluation evidence are authentic, AI assistance is disclosed, and every member can explain and reproduce their own work.

| Member | Registration No. | Owned Source Files / Tasks | Commit IDs / Evidence | Signature / Date |
| :--- | :--- | :--- | :--- | :--- |
| 1. MOHAN RAO D | `2025AB05103` | `src/database/schemas.py, src/database/db_manager.py, src/database/seed_data.py, src/config.py, tests/test_member1_database.py` | `365669d` | MOHAN RAO D / 10-Dec-2026 |
| 2. KRISHNAGOPAL RAJAGOPAL NAIR | `2025AA05451` | `src/validation/standards.py, src/validation/reconciler.py, tests/test_member2_validation.py` | `PENDING_COMMIT_M2` | KRISHNAGOPAL RAJAGOPAL NAIR / 10-Dec-2026 |
| 3. PRANJAY GUPTA | `2025AA05052` | `src/nlu_dialogue/nlu_engine.py, src/nlu_dialogue/knowledge_retriever.py, src/nlu_dialogue/dialogue_manager.py, src/nlu_dialogue/response_generator.py, tests/test_member3_nlu_dialogue.py` | `PENDING_COMMIT_M3` | PRANJAY GUPTA / 10-Dec-2026 |
| 4. KAPIL VERMA | `2025AA05748` | `src/api_ui/app.py, src/api_ui/routes.py, src/api_ui/cli_client.py, src/api_ui/static/*, tests/test_phase1_scenarios.py, tests/test_member4_api_ui.py, scripts/generate_evidence.py` | `PENDING_COMMIT_M4` | KAPIL VERMA / 10-Dec-2026 |
