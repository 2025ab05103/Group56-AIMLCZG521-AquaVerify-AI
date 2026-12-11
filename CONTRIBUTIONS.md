# Group 56 — Individual Technical Contribution Matrix & Declaration

**Course**: Conversational AI (`S1-26_AIMLCZG521`) — BITS Pilani WILP  
**Assessment**: Assignment 1 — Phase I: Conversational AI System Design and Core Implementation  
**Group ID**: Group 56  
**Project Title**: AquaVerify AI — Context-Aware Freshwater Sampling and Laboratory-Result Validation Assistant  
**GitHub Repository (`assignment-1`)**: [https://github.com/2025ab05103/Group56-AIMLCZG521-AquaVerify-AI](https://github.com/2025ab05103/Group56-AIMLCZG521-AquaVerify-AI)  
**Microsoft Stream Video URL**: [https://wilpbitspilaniacin0-my.sharepoint.com/:v:/g/personal/2025ab05103_wilp_bits-pilani_ac_in/IQBbOC32FnS5QrhDf8026iEvAXVdGDEpH9usjhrWvzwE7Zc?e=uMXpQh](https://wilpbitspilaniacin0-my.sharepoint.com/:v:/g/personal/2025ab05103_wilp_bits-pilani_ac_in/IQBbOC32FnS5QrhDf8026iEvAXVdGDEpH9usjhrWvzwE7Zc?e=uMXpQh)  

---

## 1. Four-Member Module Ownership & Video Demonstration Matrix (Deliverable D5)

| Member | Name, Registration No. & Email | Technical Contribution (Owned Module) | Video Timestamp | Demonstrated Component (Live Execution) | Repository Evidence (Owned Files, Classes & Commit) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Member 1** *(Coordinator)* | **MOHAN RAO D**<br>`2025AB05103`<br>`2025ab05103@wilp.bits-pilani.ac.in` | **SQLite WAL Relational Persistence, Status Schemas & Synthetic Seed Corpus** (`src/database/`) | `00:00 -10:26` | Initializes WAL-mode SQLite schema, seeds 4 Indian basin stations & 7 synthetic samples, demonstrates duplicate/orphan integrity checks and ActionExecutionStatus audit ledger. | `src/database/schemas.py, src/database/db_manager.py, src/database/seed_data.py, src/config.py, tests/test_member1_database.py`<br>Key symbols: `ActionExecutionStatus, FieldSampleRecord, LabResultRecord, ActionOutcome, DatabaseManager, seed_initial_database`<br>Commit: `59c384d` |
| **Member 2** | **KRISHNAGOPAL RAJAGOPAL NAIR**<br>`2025AA05451`<br>`2025aa05451@wilp.bits-pilani.ac.in` | **5-Stage Freshwater Reconciliation, Holding-Time & Physicochemical Validation Engine** (`src/validation/`) | `10:27 -19:35` | Executes validate_sample & batch_validate across UC-1 (FW-2026-0101 valid), UC-2 (FW-2026-0102 BIS IS 10500 breaches), UC-3 (FW-2026-0103 chronological inversion & FW-2026-0104 >48h holding-time breach), and TDS/EC ion-balance check (FW-2026-0106). | `src/validation/standards.py, src/validation/reconciler.py, tests/test_member2_validation.py`<br>Key symbols: `ParameterSpec, FRESHWATER_PARAMETER_SPECS, REGULATORY_GUIDELINE_CORPUS, FreshwaterValidationEngine (evaluate_pair, validate_sample, batch_validate)`<br>Commit: `7008bd9` |
| **Member 3** | **PRANJAY GUPTA**<br>`2025AA05052`<br>`2025aa05052@wilp.bits-pilani.ac.in` | **Hybrid TF-IDF NLU, Multi-Turn Dialogue State Tracker & Okapi BM25 Guideline Retriever** (`src/nlu_dialogue/`) | `21:00 -29:30` | Demonstrates TF-IDF + regex hybrid intent classification, 3-turn contextual slot filling & pronoun coreference ('it' in UC-4 on FW-2026-0105), BM25 BIS/APHA citation retrieval (UC-5), and grounded response formatting. | `src/nlu_dialogue/nlu_engine.py, src/nlu_dialogue/knowledge_retriever.py, src/nlu_dialogue/dialogue_manager.py, src/nlu_dialogue/response_generator.py, tests/test_member3_nlu_dialogue.py`<br>Key symbols: `HybridNLUEngine, GuidelineBM25Retriever, ConversationalDialogueManager, GroundedResponseGenerator`<br>Commit: `6109b2d` |
| **Member 4** | **KAPIL VERMA**<br>`2025AA05748`<br>`2025aa05748@wilp.bits-pilani.ac.in` | **FastAPI Orchestrator, Execution-Status Guardrails, Accessible Web Console, CLI & Test Suite** (`src/api_ui/, tests/, scripts/`) | `29:30 -31:09` | Starts FastAPI server & interactive web console + CLI, executes negative/edge tests (NEG-1 orphan ID & impossible pH 19.5, NEG-2 LIMS outage & unauthorized release block), runs pytest -v (12/12 pass) and 25-run benchmark script. | `src/api_ui/app.py, src/api_ui/routes.py, src/api_ui/cli_client.py, src/api_ui/static/*, tests/test_phase1_scenarios.py, tests/test_member4_api_ui.py, scripts/generate_evidence.py`<br>Key symbols: `create_app, conversational_turn (/api/v1/chat), run_interactive_cli, Web Validation Console, 12 automated pytest scenarios`<br>Commit: `59c384d` |

---

## 2. Individual Technical Challenges & Engineering Resolutions

1. **MOHAN RAO D (`2025AB05103`) — SQLite WAL Relational Persistence, Status Schemas & Synthetic Seed Corpus**:
   - *Challenge*: Preventing orphan laboratory records and silent state corruption during concurrent multi-turn chat requests and negative fault tests while preserving an immutable audit trail.
   - *Resolution*: Enabled PRAGMA foreign_keys = ON and PRAGMA journal_mode = WAL inside a transactional context manager (DatabaseManager.connection), rolling back failed transactions automatically while recording explicit SUCCESS, SIMULATED, FAILED, and PENDING_APPROVAL entries in action_audit_log.
2. **KRISHNAGOPAL RAJAGOPAL NAIR (`2025AA05451`) — 5-Stage Freshwater Reconciliation, Holding-Time & Physicochemical Validation Engine**:
   - *Challenge*: Single-parameter range checks missed subtle laboratory data-entry swaps (such as swapped TDS and Electrical Conductivity columns) and cold-chain transit delays where chemical concentrations degraded prior to assay.
   - *Resolution*: Designed a 5-stage deterministic validation pipeline combining UTC-normalized timestamp arithmetic (catching chronological inversions and APHA Table 1060:I preserved vs. unpreserved holding-time limits) with APHA 1030-E cross-parameter consistency rules (TDS / EC ratio within [0.50, 0.90]).
3. **PRANJAY GUPTA (`2025AA05052`) — Hybrid TF-IDF NLU, Multi-Turn Dialogue State Tracker & Okapi BM25 Guideline Retriever**:
   - *Challenge*: Pure TF-IDF bag-of-words classification struggled on short slot-continuation replies (e.g., 'Analyzed on 2026-11-12 11:30. pH is 9.2') and compound utterances ('Escalate it to QA supervisor and sync to external LIMS').
   - *Resolution*: Implemented pending_intent slot-merging in ConversationalDialogueManager, regex-based anaphora detection ('it', 'that sample') bound to active_sample_id, secondary-intent detection in HybridNLUEngine, and physical-plausibility pre-validation preserving valid context slots across recovery turns.
4. **KAPIL VERMA (`2025AA05748`) — FastAPI Orchestrator, Execution-Status Guardrails, Accessible Web Console, CLI & Test Suite**:
   - *Challenge*: Ensuring strict compliance with Deliverable D4's transparency rule—never reporting a simulated external LIMS push or pending supervisor escalation as an unconditional 'success' across REST JSON, CLI, and Web UI surfaces.
   - *Resolution*: Standardized a typed ActionExecutionStatus contract rendered as explicit text-and-badge headers (SUCCESS, SIMULATED, FAILED, PENDING_APPROVAL, CLARIFICATION_REQUIRED) across API, CLI, and Web UI, verified via 12 automated pytest scenarios.

---

## 3. Academic Integrity & AI Assistance Disclosure

In compliance with BITS Pilani WILP course rules for `S1-26_AIMLCZG521`:
- **Authorized/Synthetic Data Only**: All stations (`STN-GANGA-01`, `STN-YAMUNA-02`, `STN-CAUVERY-03`, `STN-CHILIKA-04`), sample IDs (`FW-2026-0101` to `FW-2026-0108`), and laboratory measurements are synthetic records modeled after public BIS IS 10500:2012, CPCB Surface Water Criteria, and APHA Standard Methods (24th Ed.) specifications. Zero real credentials or PII are included.
- **AI Assistance Disclosure**: AI coding/documentation assistance (Google Gemini / Antigravity IDE assistant) was used for scaffolding boilerplate FastAPI schemas, CSS responsive table styling patterns, and formatting documentation templates. All domain validation algorithms, SQLite schema constraints, NLU training exemplars, multi-turn state transitions, and automated test assertions were reviewed, executed, and verified by Group 56 members.

---

## 4. Individual Contribution Declaration

We declare that the identified contributions are accurate, code and evaluation evidence are authentic, AI assistance is disclosed, and every member can explain and reproduce their own work.

| Member | Registration No. | Owned Source Files / Tasks | Commit IDs / Evidence | Signature / Date |
| :--- | :--- | :--- | :--- | :--- |
| 1. MOHAN RAO D | `2025AB05103` | `src/database/schemas.py, src/database/db_manager.py, src/database/seed_data.py, src/config.py, tests/test_member1_database.py` | `59c384d` | MOHAN RAO D / 11-Dec-2026 |
| 2. KRISHNAGOPAL RAJAGOPAL NAIR | `2025AA05451` | `src/validation/standards.py, src/validation/reconciler.py, tests/test_member2_validation.py` | `7008bd9` | KRISHNAGOPAL RAJAGOPAL NAIR / 11-Dec-2026 |
| 3. PRANJAY GUPTA | `2025AA05052` | `src/nlu_dialogue/nlu_engine.py, src/nlu_dialogue/knowledge_retriever.py, src/nlu_dialogue/dialogue_manager.py, src/nlu_dialogue/response_generator.py, tests/test_member3_nlu_dialogue.py` | `6109b2d` | PRANJAY GUPTA / 11-Dec-2026 |
| 4. KAPIL VERMA | `2025AA05748` | `src/api_ui/app.py, src/api_ui/routes.py, src/api_ui/cli_client.py, src/api_ui/static/*, tests/test_phase1_scenarios.py, tests/test_member4_api_ui.py, scripts/generate_evidence.py` | `59c384d` | KAPIL VERMA / 11-Dec-2026 |
