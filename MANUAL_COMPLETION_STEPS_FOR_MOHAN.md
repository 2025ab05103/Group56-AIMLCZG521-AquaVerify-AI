# Group 56 — Single Master Manual Deployment & Submission Guide
**Prepared For**: **MOHAN RAO D** (`2025AB05103` | `2025ab05103@wilp.bits-pilani.ac.in`) — *Group 56 Coordinator*  
**Course**: Conversational AI (`S1-26_AIMLCZG521`) — Assignment 1, Phase I  
**Project**: *AquaVerify AI — Freshwater Sampling and Laboratory-Result Validation Assistant*

---

## What Is Already Completed & Pre-Filled Across the Project
All four Group 56 members' names, BITS Registration Numbers, and WILP email addresses are now embedded across every source module docstring, `/api/v1/health` JSON, the Web UI footer, CLI banner, `README.md`, `CONTRIBUTIONS.md`, `STREAM_LINK.txt`, `docs/`, and `report/Group_56_A1_PhaseI_Report.pdf`:
1. **Member 1 (Coordinator)**: **MOHAN RAO D** (`2025AB05103` | `2025ab05103@wilp.bits-pilani.ac.in`) — `src/database/`, `src/config.py`
2. **Member 2**: **KRISHNAGOPAL RAJAGOPAL NAIR** (`2025AA05451` | `2025aa05451@wilp.bits-pilani.ac.in`) — `src/validation/`
3. **Member 3**: **PRANJAY GUPTA** (`2025AA05052` | `2025aa05052@wilp.bits-pilani.ac.in`) — `src/nlu_dialogue/`
4. **Member 4**: **KAPIL VERMA** (`2025AA05748` | `2025aa05748@wilp.bits-pilani.ac.in`) — `src/api_ui/`, `tests/`, `scripts/`

Follow the **6 sequential manual steps** below today to finalize your GitHub repo, BITS Prayogshala screenshots, Microsoft Stream video, final PDF rebuild, and Taxila LMS upload.

---

## Step 1: Local Sanity Check on Your Machine (~2 Minutes)

Open **Windows PowerShell** in `c:\Work Area\MTech\Sem3\Conversational AI\Assignment 1` and run:

```powershell
# 1. Run all 12 automated functional, multi-turn & negative tests
.\.venv\Scripts\python.exe -m pytest -v

# 2. Launch the FastAPI server & Web UI
.\.venv\Scripts\python.exe run.py --host 127.0.0.1 --port 8000
```
- Open **http://127.0.0.1:8000** in your browser, click a couple of Quick Scenario chips (`UC-1`, `UC-2`, `UC-4a/b/c`), verify the Group 56 4-member footer at the bottom, then press `Ctrl+C` in PowerShell to stop the server.

---

## Step 2: Create GitHub Repository & Record Authentic Member Commits (~15 Minutes)

> **Important Rubric Rule**: Do **not** fake or spoof other members' git identities. Push the initial repository from your account, invite the other 3 members as collaborators on GitHub, and have each teammate push at least one real verification/documentation/test commit on their owned module from their own GitHub login.

1. Go to **https://github.com/new** and create a repository (e.g., `Group56-AIMLCZG521-AquaVerify-AI`). Keep it **Public** (or grant faculty access if Private, per course announcement) and **do not** add an auto-generated README/gitignore on GitHub.
2. In your local PowerShell folder, initialize Git under your own identity (**MOHAN RAO D**) and push:
   ```powershell
   git init
   git branch -M main
   git config user.name "MOHAN RAO D"
   git config user.email "2025ab05103@wilp.bits-pilani.ac.in"

   git add .
   git commit -m "feat(phase1): initialize Group 56 AquaVerify AI core architecture and SQLite persistence (2025AB05103)"
   git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/Group56-AIMLCZG521-AquaVerify-AI.git
   git push -u origin main
   ```
3. In GitHub -> **Settings -> Collaborators**, invite your 3 teammates so each pulls the repo and pushes a real commit on their module:
   - **Krishnagopal (`2025AA05451`)**: touches/verifies `src/validation/` -> commits & pushes (`feat(validation): verify BIS IS 10500 and APHA holding-time thresholds (2025AA05451)`).
   - **Pranjay (`2025AA05052`)**: touches/verifies `src/nlu_dialogue/` -> commits & pushes (`feat(nlu-dialogue): verify multi-turn slot carry-over and BM25 citations (2025AA05052)`).
   - **Kapil (`2025AA05748`)**: touches/verifies `src/api_ui/` or `tests/` -> commits & pushes (`test(api-ui): verify FastAPI guardrails and 12 Phase I pytest scenarios (2025AA05748)`).
4. Once teammates push, pull their commits locally:
   ```powershell
   git pull origin main
   ```

---

## Step 3: Run & Capture 3 Screenshots on BITS Prayogshala (~15 Minutes)

Page 1 of the assignment requires: *"Use BITS Prayogshala for development and testing. Add screenshots in reports for verification."*

1. Log in to **BITS Prayogshala** (`https://prayogshala.bits-pilani.ac.in`) and launch your Python/Linux or Windows lab VM.
2. Open a terminal inside BITS Prayogshala and execute:
   ```bash
   git clone https://github.com/<YOUR_GITHUB_USERNAME>/Group56-AIMLCZG521-AquaVerify-AI.git
   cd Group56-AIMLCZG521-AquaVerify-AI
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   cp .env.example .env

   pytest -v
   python scripts/generate_evidence.py
   python run.py --host 127.0.0.1 --port 8000
   ```
3. Capture **3 screenshots** showing the BITS Prayogshala window frame/hostname:
   - `01_prayogshala_pytest.png`: Terminal showing `pytest -v` with **`12 passed`**.
   - `02_prayogshala_webui.png`: Browser inside Prayogshala at `http://127.0.0.1:8000` after clicking `UC-2`, `UC-4a`, `UC-4b`, `UC-4c` (showing `SUCCESS`, `PENDING_APPROVAL`, and `SIMULATED` badges + the 4-member footer).
   - `03_prayogshala_swagger_or_cli.png`: Browser at `http://127.0.0.1:8000/docs` (or terminal running `python run.py --cli`).
4. Save those `.png` files into this folder on your PC:
   ```text
   c:\Work Area\MTech\Sem3\Conversational AI\Assignment 1\report\prayogshala_screenshots\
   ```
   *(Our PDF generator automatically detects every `.png`/`.jpg` in that folder and embeds + captions them inside `Group_56_A1_PhaseI_Report.pdf`!)*

---

## Step 4: Record & Upload the 12–20 Minute Microsoft Stream Video (~35 Minutes)

Start a Microsoft Teams meeting with all 4 members (screen-sharing + voice + camera/ID intro) and hit **Record** (target total length: **15–17 minutes**):

1. **`00:00 – 04:15` | MOHAN RAO D (`2025AB05103`)**:
   - Introduce Group 56, project scope (*AquaVerify AI*), repository structure, and `src/database/schemas.py`, `db_manager.py`, `seed_data.py`.
   - Show `/api/v1/health` & SQLite tables (`WAL` mode, foreign keys, `action_audit_log`), and explain your transaction rollback & audit integrity challenge/resolution.
2. **`04:15 – 08:30` | KRISHNAGOPAL RAJAGOPAL NAIR (`2025AA05451`)**:
   - Walk through `src/validation/standards.py` & `reconciler.py` (5-stage validation).
   - Live-run **UC-1** (`FW-2026-0101` valid pass), **UC-2** (`FW-2026-0102` out-of-range pH/DO/Nitrate/Turbidity), and **UC-3** (`FW-2026-0103` chronological inversion + `FW-2026-0104` 99.5h holding breach + `FW-2026-0106` TDS/EC drift). Explain the cross-parameter TDS/EC challenge.
3. **`08:30 – 12:45` | PRANJAY GUPTA (`2025AA05052`)**:
   - Walk through `src/nlu_dialogue/nlu_engine.py`, `knowledge_retriever.py` (Okapi BM25), `dialogue_manager.py`, and `response_generator.py`.
   - Live-run **UC-4** (3-turn stateful lab entry on `FW-2026-0105` without repeating Sample ID + `"it"` pronoun escalation -> `PENDING_APPROVAL` + `SIMULATED` LIMS) and **UC-5** (Cauvery batch audit + BM25 BIS Nitrate citation). Explain multi-turn slot-merging & coreference resolution.
4. **`12:45 – 17:00` | KAPIL VERMA (`2025AA05748`)**:
   - Walk through `src/api_ui/app.py`, `routes.py`, `cli_client.py`, `static/`, and `tests/test_phase1_scenarios.py`.
   - Live-run **Negative Tests** (`FW-9999-0000` orphan sample `FAILED`, impossible `pH 19.5` rejection & recovery, offline LIMS `FAILED`, unauthorized supervisor bypass `FAILED`) and run `pytest -v` (`12 passed`) live on screen.

**Upload & Permissions**:
- Ensure the recording is uploaded to **Microsoft Stream (on SharePoint / BITS Pilani O365)**.
- Click **Share -> Link settings -> "People in BITS Pilani"** (View access) -> **Apply** -> Copy the Share URL.
- Ask one teammate (`2025aa05451`, `2025aa05052`, or `2025aa05748`) to open the Stream link in their BITS browser to confirm playback works without access requests!

---

## Step 5: Edit ONE File (`submission_metadata.json`) & Run One Finalizer Command (~3 Minutes)

1. Open `submission_metadata.json` in your editor and update:
   - `"github_repo_url"`: paste your real GitHub repository URL.
   - `"stream_video_url"`: paste your verified Microsoft Stream share URL.
   - `"video_timestamp"` for each of the 4 members: adjust `[mm:ss - mm:ss]` to match the actual timestamps in your recorded video.
   - *(Leave `"commit_id"` or paste specific commit hashes — the finalizer script auto-fills each member's latest module commit SHA from `git log` if `"commit_id"` still starts with `PENDING_`!)*
2. Run the single finalizer command:
   ```powershell
   .\.venv\Scripts\python.exe scripts\finalize_submission.py
   ```
   This single command automatically updates:
   - `CONTRIBUTIONS.md`
   - `STREAM_LINK.txt`
   - `report/Group_56_A1_PhaseI_Report.md`
   - `report/Group_56_A1_PhaseI_Report.pdf` *(including your BITS Prayogshala screenshots from `report/prayogshala_screenshots/`!)*
3. Open `report\Group_56_A1_PhaseI_Report.pdf` and visually verify the cover page links, Prayogshala screenshots, video timestamps, and commit SHAs.

---

## Step 6: Tag `assignment-1` on GitHub & Submit on Taxila Portal (~5 Minutes)

1. Commit the finalized report & metadata, create the mandatory **`assignment-1`** Git tag, and push both commits and tags:
   ```powershell
   git add submission_metadata.json CONTRIBUTIONS.md STREAM_LINK.txt report/
   git commit -m "docs(release): finalize Group 56 Phase I report, Prayogshala screenshots, and Stream link"
   git tag -a assignment-1 -m "Group 56 Phase I Core Implementation Submission Snapshot"
   git push origin main --tags
   ```
2. Log in to the **BITS Taxila LMS Portal** and submit before the deadline:
   - Upload PDF Technical Report: **`report/Group_56_A1_PhaseI_Report.pdf`** (already named in required `Group_[ID]_A1_PhaseI_Report.pdf` format).
   - Provide your **GitHub Repository URL** (verifying tag `assignment-1` is visible under Releases/Tags on GitHub) and **Microsoft Stream URL**.
   - Fill any Taxila Phase I project-approval form fields using Section 1 & Section 5 of `Group_56_A1_PhaseI_Report.md` (Project Title, 4 Members, Problem Statement, 5 Use Cases, Architecture Summary, and Planned Phase II Extension).
