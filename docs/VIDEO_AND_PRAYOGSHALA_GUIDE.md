# BITS Prayogshala Setup, Git Workflow & Microsoft Stream Video Guide (Group 56)

## 1. Running & Capturing Screenshots on BITS Prayogshala

Log into your **BITS Prayogshala** virtual lab environment, open a terminal, and run:

```bash
# 1. Clone your Group 56 repository and checkout Phase I
git clone <YOUR_GITHUB_REPO_URL>
cd <YOUR_REPO_FOLDER>

# 2. Create virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate          # On Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt

# 3. Copy safe environment configuration
cp .env.example .env               # On Windows PowerShell: Copy-Item .env.example .env

# 4. Run automated test suite (12 tests) & generate verified transcripts/metrics
pytest -v
python scripts/generate_evidence.py

# 5. Start the FastAPI server & Web Console
python run.py --host 127.0.0.1 --port 8000
```

**Verification Screenshots to Capture on BITS Prayogshala for Report Verification**:
1. Terminal showing `uname -a` / BITS Prayogshala hostname alongside `pytest -v` passing `12 passed`.
2. Terminal running `python run.py --cli` executing a multi-turn conversation (`UC-4`).
3. Browser inside BITS Prayogshala showing `http://127.0.0.1:8000` (AquaVerify AI Web Console with `VALIDATED`, `FLAGGED_OUT_OF_RANGE`, `PENDING_APPROVAL`, and `SIMULATED` badges) and `http://127.0.0.1:8000/docs` (FastAPI Swagger UI).

---

## 2. Creating Authentic Member Commits & `assignment-1` Git Tag

Each of the 4 group members should commit and push their owned module from their own GitHub account so `git log` matches `CONTRIBUTIONS.md` and the video walkthrough:

```bash
git init
git branch -M main

# Member 1 commits Database, Seed Corpus & Project Configuration
git add .gitignore .env.example requirements.txt src/__init__.py src/config.py src/database/
git commit -m "feat(database): implement SQLite WAL repository, status schemas, and synthetic freshwater seed corpus"

# Member 2 commits 5-Stage Freshwater Validation Engine & BIS/APHA Standards
git add src/validation/
git commit -m "feat(validation): add 5-stage sample-to-lab timestamp, holding-time, and BIS IS 10500 reconciler"

# Member 3 commits Hybrid NLU, Multi-Turn Dialogue Manager & BM25 Retriever
git add src/nlu_dialogue/
git commit -m "feat(nlu-dialogue): implement hybrid TF-IDF NLU, multi-turn slot tracker, coreference, and BM25 retriever"

# Member 4 commits FastAPI Service, Web Console, CLI, Pytest Suite & Documentation
git add src/api_ui/ run.py tests/ scripts/ evidence/ docs/ report/ README.md CONTRIBUTIONS.md STREAM_LINK.txt
git commit -m "feat(api-ui): add FastAPI endpoints, accessible web console, CLI client, and Phase I test suite"

# Tag Phase I snapshot as required by submission guidelines
git tag -a assignment-1 -m "Group 56 Phase I Core Implementation Snapshot"
git push -u origin main --tags
```

---

## 3. Microsoft Stream 16-Minute Video Walkthrough Script (Group 56 Roster)

- **`00:00–04:15` — Member 1 (Coordinator): MOHAN RAO D (`2025AB05103` | `2025ab05103@wilp.bits-pilani.ac.in`)**:
  - State full name, registration number (`2025AB05103`), Group 56 project title (*AquaVerify AI*), problem statement, and repository layout.
  - Walk through `src/database/schemas.py` (`ActionExecutionStatus`), `src/database/db_manager.py` (8 SQLite tables, WAL mode, foreign keys), and `src/database/seed_data.py`.
  - Run a live terminal/API inspection of `aquaverify_group56.db` (`/api/v1/health` and `/api/v1/samples`) and explain the transaction rollback & audit logging challenge.
- **`04:15–08:30` — Member 2: KRISHNAGOPAL RAJAGOPAL NAIR (`2025AA05451` | `2025aa05451@wilp.bits-pilani.ac.in`)**:
  - State full name and registration number (`2025AA05451`), then walk through `src/validation/standards.py` (BIS IS 10500:2012, CPCB, APHA Table 1060:I holding times) and `src/validation/reconciler.py` (`evaluate_pair` 5-stage checks).
  - Live-execute **UC-1** (`FW-2026-0101` -> `VALIDATED`), **UC-2** (`FW-2026-0102` -> `FLAGGED_OUT_OF_RANGE`), and **UC-3** (`FW-2026-0103` chronological inversion + `FW-2026-0104` 99.5h holding-time violation + `FW-2026-0106` TDS/EC anomaly).
  - Explain the TDS/EC cross-parameter ion-balance challenge and resolution.
- **`08:30–12:45` — Member 3: PRANJAY GUPTA (`2025AA05052` | `2025aa05052@wilp.bits-pilani.ac.in`)**:
  - State full name and registration number (`2025AA05052`), then walk through `src/nlu_dialogue/nlu_engine.py`, `knowledge_retriever.py` (Okapi BM25), `dialogue_manager.py`, and `response_generator.py`.
  - Live-execute **UC-4** (3-turn stateful lab submission on `FW-2026-0105` without repeating Sample ID, followed by pronoun `"it"` escalation -> `PENDING_APPROVAL` + external LIMS -> `SIMULATED`) and **UC-5** (Cauvery Basin batch audit + BM25 BIS Nitrate guideline citation).
  - Explain the multi-turn slot-merging & coreference resolution challenge.
- **`12:45–17:00` — Member 4: KAPIL VERMA (`2025AA05748` | `2025aa05748@wilp.bits-pilani.ac.in`)**:
  - State full name and registration number (`2025AA05748`), then walk through `src/api_ui/app.py`, `routes.py`, `cli_client.py`, `static/`, and `tests/test_phase1_scenarios.py`.
  - Live-execute **Negative Tests** (`FW-9999-0000` orphan sample `FAILED`, physically impossible `pH 19.5` rejection & recovery, external LIMS offline `FAILED`, and unauthorized supervisor bypass block).
  - Run `pytest -v` (`12 passed`) and `python scripts/generate_evidence.py` live on screen, summarize limitations and Phase II roadmap.
