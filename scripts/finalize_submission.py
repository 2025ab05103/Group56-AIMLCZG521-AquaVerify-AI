"""
One-Command Submission Finalizer for Group 56 Coordinator (MOHAN RAO D — 2025AB05103).
Reads `submission_metadata.json`, auto-fills Git commit SHAs per member module if a `.git`
repository is present, synchronizes `CONTRIBUTIONS.md` and `STREAM_LINK.txt`, and rebuilds
`report/Group_56_A1_PhaseI_Report.md` + `report/Group_56_A1_PhaseI_Report.pdf` (including
any BITS Prayogshala screenshots placed in `report/prayogshala_screenshots/`).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.build_report_pdf import build_reports

METADATA_FILE = PROJECT_ROOT / "submission_metadata.json"


def try_autofill_git_commits(meta: Dict[str, Any]) -> bool:
    git_dir = PROJECT_ROOT / ".git"
    if not git_dir.exists():
        return False

    updated = False
    for m in meta["members"]:
        found_sha = ""
        # Match commit authored specifically by this member's WILP email, name, or reg_no in commit msg
        for query_args in (
            ["git", "log", "-n", "1", "--format=%h", f"--author={m['email']}"],
            ["git", "log", "-n", "1", "--format=%h", f"--author={m['name']}"],
            ["git", "log", "-n", "1", "--format=%h", f"--grep={m['reg_no']}"],
        ):
            try:
                res = subprocess.run(
                    query_args,
                    cwd=str(PROJECT_ROOT),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                sha = res.stdout.strip()
                if sha:
                    found_sha = sha
                    break
            except Exception:
                pass

        if found_sha and m.get("commit_id") != found_sha:
            m["commit_id"] = found_sha
            updated = True
    return updated


def sync_contributions_md(meta: Dict[str, Any]) -> None:
    members: List[Dict[str, Any]] = meta["members"]

    matrix_rows = []
    challenge_blocks = []
    decl_rows = []

    for m in members:
        coord = " *(Coordinator)*" if m["is_coordinator"] else ""
        matrix_rows.append(
            f"| **Member {m['member_no']}**{coord} | **{m['name']}**<br>`{m['reg_no']}`<br>`{m['email']}` | "
            f"**{m['module_title']}** (`{m['owned_package']}`) | `{m['video_timestamp']}` | "
            f"{m['demonstrated_execution']} | `{m['owned_files']}`<br>Key symbols: `{m['key_components']}`<br>Commit: `{m['commit_id']}` |"
        )
        challenge_blocks.append(
            f"{m['member_no']}. **{m['name']} (`{m['reg_no']}`) — {m['module_title']}**:\n"
            f"   - *Challenge*: {m['challenge']}\n"
            f"   - *Resolution*: {m['resolution']}"
        )
        decl_rows.append(
            f"| {m['member_no']}. {m['name']} | `{m['reg_no']}` | `{m['owned_files']}` | `{m['commit_id']}` | {m['name']} / {meta['declaration_date']} |"
        )

    content = f"""# Group 56 — Individual Technical Contribution Matrix & Declaration

**Course**: {meta['course_name']} (`{meta['course_code']}`) — BITS Pilani WILP  
**Assessment**: Assignment 1 — Phase I: Conversational AI System Design and Core Implementation  
**Group ID**: {meta['group_id']}  
**Project Title**: {meta['project_title']}  
**GitHub Repository (`{meta['repository_tag']}`)**: [{meta['github_repo_url']}]({meta['github_repo_url']})  
**Microsoft Stream Video URL**: [{meta['stream_video_url']}]({meta['stream_video_url']})  

---

## 1. Four-Member Module Ownership & Video Demonstration Matrix (Deliverable D5)

| Member | Name, Registration No. & Email | Technical Contribution (Owned Module) | Video Timestamp | Demonstrated Component (Live Execution) | Repository Evidence (Owned Files, Classes & Commit) |
| :--- | :--- | :--- | :--- | :--- | :--- |
{chr(10).join(matrix_rows)}

---

## 2. Individual Technical Challenges & Engineering Resolutions

{chr(10).join(challenge_blocks)}

---

## 3. Academic Integrity & AI Assistance Disclosure

In compliance with BITS Pilani WILP course rules for `{meta['course_code']}`:
- **Authorized/Synthetic Data Only**: All stations (`STN-GANGA-01`, `STN-YAMUNA-02`, `STN-CAUVERY-03`, `STN-CHILIKA-04`), sample IDs (`FW-2026-0101` to `FW-2026-0108`), and laboratory measurements are synthetic records modeled after public BIS IS 10500:2012, CPCB Surface Water Criteria, and APHA Standard Methods (24th Ed.) specifications. Zero real credentials or PII are included.
- **AI Assistance Disclosure**: AI coding/documentation assistance (Google Gemini / Antigravity IDE assistant) was used for scaffolding boilerplate FastAPI schemas, CSS responsive table styling patterns, and formatting documentation templates. All domain validation algorithms, SQLite schema constraints, NLU training exemplars, multi-turn state transitions, and automated test assertions were reviewed, executed, and verified by Group 56 members.

---

## 4. Individual Contribution Declaration

We declare that the identified contributions are accurate, code and evaluation evidence are authentic, AI assistance is disclosed, and every member can explain and reproduce their own work.

| Member | Registration No. | Owned Source Files / Tasks | Commit IDs / Evidence | Signature / Date |
| :--- | :--- | :--- | :--- | :--- |
{chr(10).join(decl_rows)}
"""
    (PROJECT_ROOT / "CONTRIBUTIONS.md").write_text(content, encoding="utf-8")


def sync_stream_link_txt(meta: Dict[str, Any]) -> None:
    roster_lines = "\n".join(
        f"  {m['member_no']}. {m['name']} ({m['reg_no']} | {m['email']})"
        + (" [Coordinator]" if m["is_coordinator"] else "")
        + f" — Video Segment: {m['video_timestamp']}"
        for m in meta["members"]
    )
    txt = f"""BITS Pilani WILP | Conversational AI ({meta['course_code']})
Group 56 — Assignment 1 (Phase I) Microsoft Stream & GitHub Submission Links
============================================================================

Project Title : {meta['project_title']}
Coordinator   : MOHAN RAO D (2025AB05103 | 2025ab05103@wilp.bits-pilani.ac.in)

Microsoft Stream Video URL (Institutional BITS Pilani Access Enabled):
{meta['stream_video_url']}

GitHub Repository URL (Tagged `{meta['repository_tag']}`):
{meta['github_repo_url']}

Registered Group 56 Members & Video Demonstration Segments:
{roster_lines}
"""
    (PROJECT_ROOT / "STREAM_LINK.txt").write_text(txt, encoding="utf-8")


def main() -> None:
    meta = json.loads(METADATA_FILE.read_text(encoding="utf-8"))
    if try_autofill_git_commits(meta):
        METADATA_FILE.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        print("Auto-filled Git commit SHAs into submission_metadata.json.")

    sync_contributions_md(meta)
    sync_stream_link_txt(meta)
    build_reports()

    # Clean up any leftover scratch PDFs once viewer lock is released
    for extra_pdf in (
        PROJECT_ROOT / "CONTRIBUTIONS.pdf",
        PROJECT_ROOT / "report" / "Group_56_A1_PhaseI_Report_UPDATED.pdf",
    ):
        if extra_pdf.exists():
            try:
                extra_pdf.unlink()
            except PermissionError:
                pass

    print("Synchronized CONTRIBUTIONS.md, STREAM_LINK.txt, and report/Group_56_A1_PhaseI_Report.pdf.")


if __name__ == "__main__":
    main()
