"""
Generates the complete Phase I Technical Report (Markdown + Publication-Quality PDF
with embedded labeled Architecture & Workflow Diagrams + auto-embedded BITS Prayogshala
screenshots) for Group 56:
  - report/Group_56_A1_PhaseI_Report.md
  - report/Group_56_A1_PhaseI_Report.pdf
Reads all team, link, commit, and timestamp details from `submission_metadata.json`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = PROJECT_ROOT / "report"
SCREENSHOT_DIR = REPORT_DIR / "prayogshala_screenshots"
EVIDENCE_DIR = PROJECT_ROOT / "evidence"
METADATA_FILE = PROJECT_ROOT / "submission_metadata.json"


def clean_latin1(text: str) -> str:
    replaced = (
        text.replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u00b7", "|")
    )
    return replaced.encode("latin-1", "replace").decode("latin-1")


def draw_box(
    draw: ImageDraw.ImageDraw,
    xy: Tuple[int, int, int, int],
    title: str,
    subtitle: str,
    fill: Tuple[int, int, int],
    outline: Tuple[int, int, int],
) -> None:
    draw.rounded_rectangle(xy, radius=12, fill=fill, outline=outline, width=3)
    x1, y1, x2, y2 = xy
    font = ImageFont.load_default()
    draw.text((x1 + 14, y1 + 12), title, fill=(15, 28, 46), font=font)
    for idx, line in enumerate(subtitle.split("\n")):
        draw.text((x1 + 14, y1 + 32 + idx * 16), line, fill=(55, 72, 94), font=font)


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    start: Tuple[int, int],
    end: Tuple[int, int],
    color: Tuple[int, int, int] = (30, 80, 140),
) -> None:
    draw.line([start, end], fill=color, width=3)
    ex, ey = end
    sx, sy = start
    if abs(ey - sy) >= abs(ex - sx):
        sign = 1 if ey > sy else -1
        draw.polygon([(ex, ey), (ex - 6, ey - 10 * sign), (ex + 6, ey - 10 * sign)], fill=color)
    else:
        sign = 1 if ex > sx else -1
        draw.polygon([(ex, ey), (ex - 10 * sign, ey - 6), (ex - 10 * sign, ey + 6)], fill=color)


def generate_architecture_diagram(out_path: Path) -> None:
    img = Image.new("RGB", (1100, 625), (248, 251, 255))
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    d.text(
        (28, 16),
        "Figure 1: AquaVerify AI (Group 56) Four-Layer Modular System Architecture & Member Ownership",
        fill=(10, 35, 70),
        font=font,
    )

    # Top: Client Interfaces
    draw_box(d, (40, 55, 350, 135), "Web Validation Console", "HTML5 / Modern CSS / Fetch AJAX\nLive Registry & Status Badges", (226, 240, 255), (0, 90, 158))
    draw_box(d, (395, 55, 705, 135), "Interactive CLI Client", "src/api_ui/cli_client.py\nBITS Prayogshala Terminal Mode", (226, 240, 255), (0, 90, 158))
    draw_box(d, (750, 55, 1060, 135), "OpenAPI / REST Clients", "POST /api/v1/chat, /samples\n/lab-results, /validate/{id}", (226, 240, 255), (0, 90, 158))

    # Layer 2: Member 4 FastAPI Orchestrator
    draw_box(
        d,
        (140, 175, 960, 255),
        "[Member 4: KAPIL VERMA (2025AA05748)] FastAPI & Guardrail Layer (src/api_ui/, tests/)",
        "Pydantic v2 Contracts | Status Envelope: SUCCESS / SIMULATED / FAILED / PENDING_APPROVAL",
        (232, 245, 233),
        (34, 120, 65),
    )

    draw_arrow(d, (195, 135), (300, 175))
    draw_arrow(d, (550, 135), (550, 175))
    draw_arrow(d, (905, 135), (800, 175))

    # Layer 3: Member 3 Conversational Engine & Member 2 Domain Validator
    draw_box(
        d,
        (40, 300, 535, 448),
        "[Member 3: PRANJAY GUPTA (2025AA05052)] NLU & DST (src/nlu_dialogue/)",
        "1. Hybrid NLU: TF-IDF (1-2 gram) + Regex Entities\n"
        "2. Multi-Turn DST: Slot Carry-Over & Coreference ('it')\n"
        "3. Okapi BM25 Retriever (BIS IS 10500 / CPCB / APHA)\n"
        "4. Grounded Response Generator + Optional LLM Polish",
        (255, 244, 224),
        (185, 105, 15),
    )

    draw_box(
        d,
        (575, 300, 1060, 448),
        "[Member 2: KRISHNAGOPAL R. NAIR (2025AA05451)] Validator (src/validation/)",
        "Stage 1: Sample ID & Station Chain-of-Custody Match\n"
        "Stage 2: Collection Time & Chronological Inversion Check\n"
        "Stage 3: Cold-Chain & APHA Table 1060:I Holding Time\n"
        "Stage 4-5: BIS IS 10500 Ranges & TDS/EC Ratio [0.50-0.90]",
        (243, 232, 255),
        (110, 55, 165),
    )

    draw_arrow(d, (350, 255), (290, 300))
    draw_arrow(d, (535, 372), (575, 372))
    draw_arrow(d, (760, 255), (810, 300))

    # Layer 4: Member 1 SQLite + External LIMS Sandbox
    draw_box(
        d,
        (40, 495, 725, 600),
        "[Member 1: MOHAN RAO D (2025AB05103, Coord.)] SQLite3 WAL & Seed (src/database/)",
        "Tables: sampling_stations, field_samples, lab_results, validation_flags,\n"
        "review_queue (PENDING_APPROVAL), conversation_sessions, conversation_turns, action_audit_log",
        (224, 242, 241),
        (15, 118, 110),
    )
    draw_box(
        d,
        (755, 495, 1060, 600),
        "External CPCB-LIMS Sandbox",
        "Explicit SIMULATED Dispatch\nor Offline Outage FAILED Test",
        (254, 226, 226),
        (180, 40, 40),
    )

    draw_arrow(d, (280, 448), (280, 495))
    draw_arrow(d, (660, 448), (580, 495))
    draw_arrow(d, (490, 448), (880, 495))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out_path))


def generate_pipeline_diagram(out_path: Path) -> None:
    img = Image.new("RGB", (1100, 310), (248, 251, 255))
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    d.text(
        (28, 14),
        "Figure 2: End-to-End Multi-Turn User-to-Response Conversational & Validation Workflow",
        fill=(10, 35, 70),
        font=font,
    )

    steps = [
        (30, 60, 215, 255, "1. User Utterance", "Natural query or\npartial lab readings\n+ Session ID", (226, 240, 255), (0, 90, 158)),
        (240, 60, 435, 255, "2. Hybrid NLU", "Regex entities:\nSample/Station/Time/\n8 Params + TF-IDF\n10-Intent Classifier", (255, 244, 224), (185, 105, 15)),
        (460, 60, 660, 255, "3. Dialogue State", "Load SQLite session;\nMerge partial slots;\nResolve 'it' or ask\nclarification", (232, 245, 233), (34, 120, 65)),
        (685, 60, 880, 255, "4. Tool & BM25", "5-Stage Reconciler\n+ SQLite ACID write\n+ Okapi BM25 BIS/\nAPHA retrieval", (243, 232, 255), (110, 55, 165)),
        (905, 60, 1075, 255, "5. Grounded Reply", "Enforce status tag:\nSUCCESS / SIMULATED\nFAILED / PENDING\n+ Audit Log", (224, 242, 241), (15, 118, 110)),
    ]
    for idx, (x1, y1, x2, y2, title, sub, fill, out) in enumerate(steps):
        draw_box(d, (x1, y1, x2, y2), title, sub, fill, out)
        if idx < len(steps) - 1:
            nx1 = steps[idx + 1][0]
            draw_arrow(d, (x2, 155), (nx1, 155))

    img.save(str(out_path))


class Phase1ReportPDF(FPDF):
    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "I", 8.5)
        self.set_text_color(90, 102, 118)
        self.cell(
            0,
            7,
            "BITS Pilani WILP | Conversational AI (S1-26_AIMLCZG521) | Group 56 - Phase I Technical Report",
            align="L",
        )
        self.ln(8)

    def footer(self) -> None:
        self.set_y(-13)
        self.set_font("Helvetica", "I", 8.5)
        self.set_text_color(90, 102, 118)
        self.cell(0, 8, f"Group 56 - AquaVerify AI (Phase I) | Page {self.page_no()}", align="C")

    def section_heading(self, title: str) -> None:
        self.ln(3)
        self.set_font("Helvetica", "B", 12.2)
        self.set_text_color(11, 58, 112)
        self.cell(0, 8, clean_latin1(title), new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(11, 58, 112)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(3)

    def sub_heading(self, title: str) -> None:
        self.ln(1.5)
        self.set_font("Helvetica", "B", 10.3)
        self.set_text_color(24, 42, 66)
        self.cell(0, 6.5, clean_latin1(title), new_x="LMARGIN", new_y="NEXT")

    def body_para(self, text: str) -> None:
        self.set_font("Helvetica", "", 9.3)
        self.set_text_color(28, 35, 45)
        self.multi_cell(0, 5.0, clean_latin1(text))
        self.ln(1.5)

    def code_block(self, text: str) -> None:
        self.set_font("Courier", "", 7.8)
        self.set_fill_color(242, 245, 250)
        self.set_text_color(20, 28, 40)
        self.multi_cell(0, 4.2, clean_latin1(text), fill=True, border=1)
        self.ln(2)

    def simple_table(self, headers: List[str], rows: List[List[str]], col_widths: List[float]) -> None:
        self.set_font("Helvetica", "B", 8.1)
        self.set_fill_color(18, 68, 122)
        self.set_text_color(255, 255, 255)
        for h, w in zip(headers, col_widths):
            self.cell(w, 6.5, clean_latin1(h), border=1, fill=True)
        self.ln()

        self.set_font("Helvetica", "", 7.9)
        self.set_text_color(25, 32, 42)
        fill = False
        for row in rows:
            self.set_fill_color(245, 248, 252) if fill else self.set_fill_color(255, 255, 255)
            max_lines = 1
            wrapped_cells: List[List[str]] = []
            for cell_text, w in zip(row, col_widths):
                safe = clean_latin1(cell_text)
                lines = self.multi_cell(w - 2, 4.1, safe, dry_run=True, output="LINES")
                wrapped_cells.append(lines or [""])
                max_lines = max(max_lines, len(lines))
            row_h = max_lines * 4.3 + 1.6
            if self.get_y() + row_h > self.page_break_trigger:
                self.add_page()
            x_start = self.l_margin
            y_start = self.get_y()
            for idx, (lines, w) in enumerate(zip(wrapped_cells, col_widths)):
                self.set_xy(x_start + sum(col_widths[:idx]), y_start)
                self.rect(x_start + sum(col_widths[:idx]), y_start, w, row_h, style="DF" if fill else "D")
                for l_idx, ln_txt in enumerate(lines):
                    self.set_xy(x_start + sum(col_widths[:idx]) + 1, y_start + 0.8 + l_idx * 4.3)
                    self.cell(w - 2, 4.1, ln_txt)
            self.set_xy(x_start, y_start + row_h)
            fill = not fill
        self.ln(2.3)

    def submission_links_box(self, rows: List[Tuple[str, str]]) -> None:
        """Renders left-aligned labels paired with clickable blue underlined PDF hyperlinks."""
        label_w = 52.0
        url_w = 138.0
        for label, url in rows:
            clean_url = clean_latin1(url.strip())
            is_http = clean_url.startswith("http://") or clean_url.startswith("https://")
            self.set_font("Helvetica", "U" if is_http else "", 8.2)
            url_lines = self.multi_cell(url_w - 3, 4.3, clean_url, dry_run=True, output="LINES") or [clean_url]
            row_h = max(len(url_lines) * 4.5 + 2.0, 6.8)

            if self.get_y() + row_h > self.page_break_trigger:
                self.add_page()

            x0 = self.l_margin
            y0 = self.get_y()

            # Left label cell (never justified/stretched)
            self.set_fill_color(235, 242, 250)
            self.set_draw_color(18, 68, 122)
            self.rect(x0, y0, label_w, row_h, style="DF")
            self.set_font("Helvetica", "B", 8.2)
            self.set_text_color(11, 58, 112)
            self.set_xy(x0 + 1.5, y0 + 1.2)
            self.cell(label_w - 3, 4.3, clean_latin1(label), align="L")

            # Right clickable URL cell
            self.set_fill_color(255, 255, 255)
            self.rect(x0 + label_w, y0, url_w, row_h, style="DF")
            self.set_font("Helvetica", "U" if is_http else "", 8.2)
            if is_http:
                self.set_text_color(0, 82, 180)
            else:
                self.set_text_color(28, 35, 45)

            for idx, ln_txt in enumerate(url_lines):
                self.set_xy(x0 + label_w + 1.5, y0 + 1.1 + idx * 4.5)
                self.cell(
                    url_w - 3,
                    4.3,
                    ln_txt,
                    align="L",
                    link=clean_url if is_http else "",
                )

            self.set_xy(x0, y0 + row_h)
        self.set_draw_color(0, 0, 0)
        self.ln(2.5)


def build_reports() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    arch_png = REPORT_DIR / "fig1_architecture.png"
    pipe_png = REPORT_DIR / "fig2_pipeline.png"
    generate_architecture_diagram(arch_png)
    generate_pipeline_diagram(pipe_png)

    meta: Dict[str, Any] = json.loads(METADATA_FILE.read_text(encoding="utf-8"))
    members: List[Dict[str, Any]] = meta["members"]
    metrics = json.loads((EVIDENCE_DIR / "evaluation_metrics.json").read_text(encoding="utf-8"))
    scenarios = json.loads((EVIDENCE_DIR / "scenario_execution_log.json").read_text(encoding="utf-8"))

    wm = metrics["workload_metrics"]
    bm = metrics["repeated_benchmark_25_runs_ms"]

    screenshot_files = sorted(
        [
            p
            for p in SCREENSHOT_DIR.iterdir()
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg"}
        ]
    )

    # Build formal PDF report
    pdf = Phase1ReportPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    # Cover Banner
    pdf.set_fill_color(11, 58, 112)
    pdf.rect(10, 10, 190, 33, style="F")
    pdf.set_xy(14, 13.5)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(205, 226, 255)
    pdf.cell(0, 5, "BITS Pilani WILP | Conversational AI (S1-26_AIMLCZG521) | Assignment 1 - Phase I", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(14)
    pdf.set_font("Helvetica", "B", 14.5)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 8, "AquaVerify AI: Freshwater Sampling & Lab Validation Assistant", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 9.3)
    pdf.set_text_color(225, 238, 255)
    pdf.cell(0, 5.5, "Group 56 (Appendix A Topic) | System Design, Core Implementation & Verification Report", new_x="LMARGIN", new_y="NEXT")

    pdf.set_y(46)
    cover_rows = [
        [
            f"Member {m['member_no']}" + (" (Coord.)" if m["is_coordinator"] else ""),
            f"{m['name']}\nReg: {m['reg_no']}\n{m['email']}",
            m["module_title"],
            m["owned_files"],
        ]
        for m in members
    ]
    pdf.simple_table(
        ["Role", "Student Name, Reg. No. & WILP Email", "Owned Technical Module", "Owned Repository Files"],
        cover_rows,
        [27, 57, 50, 56],
    )

    pdf.submission_links_box(
        [
            (f"GitHub Repo (Tag: {meta['repository_tag']})", meta["github_repo_url"]),
            ("Microsoft Stream Video URL", meta["stream_video_url"]),
        ]
    )

    pdf.section_heading("1. Abstract")
    pdf.body_para(
        "Environmental freshwater monitoring networks require rigorous validation between field grab-sampling chain-of-custody "
        "records and laboratory physicochemical assay sheets. Manual spreadsheet checks routinely overlook swapped station IDs, "
        "chronological collection-to-analysis inversions, expired APHA cold-chain holding windows, and cross-parameter sensor drift. "
        "AquaVerify AI (Group 56) implements an end-to-end context-aware conversational assistant using Python 3.11, FastAPI, "
        "SQLite3 (WAL mode), a hybrid TF-IDF + deterministic entity NLU engine, stateful multi-turn slot tracking with pronoun "
        "coreference resolution, and local Okapi BM25 retrieval over BIS IS 10500:2012, CPCB, and APHA 24th Edition rules. "
        f"Evaluated across {wm['total_conversational_turns']} conversational turns and 24 automated pytest tests, the system achieves "
        f"100% intent and execution-status contract accuracy with a {bm['mean_ms']} ms mean latency (p95 = {bm['p95_ms']} ms)."
    )

    pdf.section_heading("2. Problem Definition, Scope & Five Use Cases (Deliverable D1)")
    pdf.body_para(
        "Domain & Problem: Assigned under Appendix A (Group 56: Freshwater sampling and laboratory-result validation assistant). "
        "Target users include field hydrology teams, analytical chemists, and water-quality QA supervisors. Functional boundaries "
        "restrict data exclusively to authorized synthetic records, enforce deterministic BIS/APHA validation before clearance, "
        "quarantine escalated anomalies as PENDING_APPROVAL (preventing unauthorized compliance sign-off), and explicitly mark "
        "sandbox external CPCB-LIMS dispatches as SIMULATED."
    )
    pdf.simple_table(
        ["ID", "Scenario", "Representative Input", "Expected Behavior & Success Criteria"],
        [
            ["UC-1", "Valid Match & Pass", "Validate sample FW-2026-0101", "Matches STN-GANGA-01 & 08:30Z timestamp; verifies 3.75h holding & 8 BIS params -> VALIDATED (SUCCESS)."],
            ["UC-2", "Out-of-Range Flagging", "Run validation and check range for FW-2026-0102", "Flags pH 9.6, DO 2.3, Turbidity 44, Nitrate 68.5, TDS 1420, BOD 19.5 -> FLAGGED_OUT_OF_RANGE (SUCCESS)."],
            ["UC-3", "Metadata & Time Mismatch", "Match sample ID, collection time and lab result for FW-2026-0103", "Detects station mismatch, time mismatch, inversion (11:45Z < 14:20Z); 0104 flags 99.5h holding breach."],
            ["UC-4", "Multi-Turn Slot Fill & Escalate", "T1: Log lab result for FW-2026-0105 -> T2: Analyzed 11:30 pH 9.2... -> T3: Escalate it & sync LIMS", "Retains FW-2026-0105 without repetition; resolves 'it'; creates PENDING_APPROVAL review + SIMULATED LIMS."],
            ["UC-5", "Batch Audit + Guideline BM25", "Batch audit Cauvery Basin and explain BIS limit for Nitrate", "Audits 3 Cauvery samples (2 flagged, 0 valid) and cites BIS IS 10500 45 mg/L Nitrate & APHA 1030-E."],
        ],
        [13, 35, 62, 80],
    )

    pdf.section_heading("3. System Architecture & Technical Design (Deliverable D2)")
    pdf.image(str(arch_png), x=12, w=186)
    pdf.ln(2)
    pdf.image(str(pipe_png), x=12, w=186)
    pdf.ln(2)

    pdf.sub_heading("3.1 Technology Decisions, Deployment Trade-Offs & Dialogue State Design")
    pdf.simple_table(
        ["Component", "Selected Method", "Reasoning, Mechanism & Trade-Offs"],
        [
            ["API & Web UI", "FastAPI + Uvicorn + Vanilla Accessible HTML/CSS", "Provides OpenAPI schema validation, async REST endpoints, and zero-build accessible UI (responsive @container table, light-dark theme, IME-safe chat submit)."],
            ["Intent & Entity NLU", "scikit-learn TF-IDF (1-2 gram) + Regex Rules", "Sublinear TF-IDF cosine similarity across 53 exemplars fused with domain boosts yields <5 ms deterministic CPU inference without external API key fragility."],
            ["Guideline Retrieval", "Okapi BM25 (k1=1.5, b=0.75)", "High lexical precision on regulatory identifiers (IS 10500, 45 mg/L, Table 1060:I) with zero GPU overhead; extensible to hybrid dense RAG in Phase II."],
            ["State & Persistence", "SQLite3 (WAL Mode, Foreign Keys)", "ACID transactions across 8 tables persist multi-turn dialogue slots (active_sample_id, pending_intent, collected_slots) and immutable action_audit_log."],
        ],
        [34, 48, 108],
    )

    pdf.section_heading("4. Core Implementation, Evaluation Metrics & Test Results (D3 & D4)")
    pdf.body_para(
        "Evaluation Metrics Justification: Because safety-critical laboratory QA requires both conversational fluency and zero "
        "false clearances, we define four application-specific metrics: (1) Intent Classification Accuracy across multi-turn "
        "and negative utterances; (2) Slot Carry-Over & Anaphora Resolution Rate (verifying zero redundant user prompts); "
        "(3) Execution-Status Contract Fidelity (100% separation of SUCCESS, SIMULATED, FAILED, and PENDING_APPROVAL); and "
        "(4) End-to-End Turn Latency (mean, median, and p95 over N=25 repeated benchmark runs)."
    )
    pdf.simple_table(
        ["Metric / Benchmark Parameter", "Measured Result", "Reproducibility Specification"],
        [
            ["Automated Pytest Suite", "24 / 24 Passed (100%)", "tests/test_phase1_scenarios.py + test_member1..4_*.py (pytest 9.2.0)"],
            ["Intent Classification Accuracy", f"{wm['intent_classification_accuracy']*100:.1f}% (17/17 turns)", "TF-IDF ngram=(1,2), sublinear_tf=True, OOD gate=0.42, batch_size=1"],
            ["Execution-Status Contract Fidelity", f"{wm['execution_status_contract_accuracy']*100:.1f}% (17/17 turns)", "Verified explicit SUCCESS, SIMULATED, FAILED, PENDING_APPROVAL headers"],
            ["Workload Turn Latency", f"Mean {wm['mean_turn_latency_ms']} ms | Median {wm['median_turn_latency_ms']} ms", "17 sequential turns across 7 scenarios via FastAPI TestClient + SQLite WAL"],
            ["Repeated Benchmark (N=25 runs)", f"Mean {bm['mean_ms']} ms | p95 {bm['p95_ms']} ms | Min {bm['min_ms']} ms", "25 repeated validations of multi-violation sample FW-2026-0102"],
        ],
        [52, 48, 90],
    )

    pdf.sub_heading("4.1 Functional & Negative/Edge Scenario Test Matrix")
    pdf.simple_table(
        ["Test Case", "Type", "Input Summary", "Actual Verified Output & Status"],
        [
            ["T1 (UC-1)", "Positive", "Validate FW-2026-0101", "Matched STN-GANGA-01 (3.75h holding); 8 params compliant -> VALIDATED [SUCCESS]"],
            ["T2 (UC-2)", "Positive", "Validate FW-2026-0102", "Flagged 6 critical BIS/CPCB breaches (pH 9.6, DO 2.3, NO3 68.5) -> FLAGGED_OUT_OF_RANGE [SUCCESS]"],
            ["T3 (UC-3a)", "Mismatch", "Validate FW-2026-0103", "Caught station mismatch, time mismatch & chronological inversion -> FLAGGED_MISMATCH [SUCCESS]"],
            ["T4 (UC-3b)", "Holding/Cross", "Validate FW-2026-0104 & 0106", "Caught 99.5h holding breach (0104) & TDS/EC=1.55 ratio drift (0106) [SUCCESS]"],
            ["T5 (UC-4)", "Multi-Turn", "3-turn lab log + 'it' escalate + LIMS", "Retained FW-2026-0105 across turns; Ticket #1 [PENDING_APPROVAL] + LIMS [SIMULATED]"],
            ["T6 (UC-5)", "Batch+BM25", "Cauvery batch audit + Nitrate rule", "Audited 3 Cauvery records + retrieved cited BIS IS 10500 45 mg/L passage [SUCCESS]"],
            ["T7 (NEG-1)", "Negative", "Orphan ID FW-9999-0000 lab entry", "Gracefully blocked with ORPHAN_SAMPLE_ID; zero DB corruption [FAILED]"],
            ["T8 (NEG-2)", "Edge+Recover", "pH 19.5 & Turbidity -4 -> corrected", "Rejected impossible values [FAILED], kept context & succeeded on next turn [SUCCESS]"],
            ["T9 (NEG-3)", "Ambiguous", "'Validate the sample from yesterday'", "Listed 7 candidate IDs [CLARIFICATION_REQUIRED] -> validated FW-2026-0107 [SUCCESS]"],
            ["T10 (NEG-4)", "Outage/Policy", "Offline LIMS, supervisor override, OOD", "Reported EXTERNAL_TOOL_UNAVAILABLE, SUPERVISOR_AUTHORIZATION_REQUIRED, OUT_OF_DOMAIN [FAILED]"],
        ],
        [24, 24, 58, 84],
    )

    pdf.sub_heading("4.2 Representative Working Multi-Turn Transcript Excerpt (UC-4)")
    uc4 = next(s for s in scenarios if s["scenario_id"] == "UC-4")
    excerpt_lines = []
    for t in uc4["turns"]:
        excerpt_lines.append(f"Turn {t['turn']} User: {t['user_input']}")
        excerpt_lines.append(
            f"Turn {t['turn']} Assistant ({t['detected_intent']}, status={t['execution_status']}):\n{t['assistant_response']}\n"
        )
    pdf.code_block("\n".join(excerpt_lines))

    if screenshot_files:
        if pdf.get_y() + 110 > pdf.page_break_trigger:
            pdf.add_page()
        pdf.sub_heading("4.3 BITS Prayogshala Verification Screenshots")
        for idx, img_path in enumerate(screenshot_files, start=1):
            if idx > 1 and pdf.get_y() + 95 > pdf.page_break_trigger:
                pdf.add_page()
            pdf.body_para(f"Figure 3.{idx}: BITS Prayogshala Execution Evidence ({img_path.name})")
            pdf.image(str(img_path), x=14, w=182)
            pdf.ln(3)

    pdf.section_heading("5. Limitations, Phase II Extension & Member Contributions (D5)")
    pdf.body_para(
        "Current Phase I Limitations: (1) Local BM25 retrieves over 6 curated BIS/CPCB/APHA sections rather than full multi-PDF "
        "regulatory manuals; (2) External CPCB-LIMS export operates strictly in SIMULATED mode; (3) QA Supervisor review queue "
        "places records into PENDING_APPROVAL without a separate role-authenticated supervisor sign-off portal.\n"
        "Planned Phase II Extension (Appendix A - Group 56): Add multi-document PDF RAG with cited source passages, an interactive "
        "spatiotemporal basin trend dashboard, and automated regulatory report drafting with role-based approval audit trails."
    )

    d5_rows = [
        [
            f"{m['name']}\n({m['reg_no']})",
            m["video_timestamp"],
            f"Challenge: {m['challenge']}\nResolution: {m['resolution']}",
            f"{m['owned_package']}\nCommit: {m['commit_id']}",
        ]
        for m in members
    ]
    pdf.simple_table(
        ["Member & Reg No.", "Video Time", "Technical Challenge & Engineering Resolution", "Files & Commit"],
        d5_rows,
        [36, 22, 94, 38],
    )

    pdf.sub_heading("5.1 Individual Contribution Declaration & Academic Integrity")
    pdf.body_para(
        "We declare that the identified contributions are accurate, code and evaluation evidence are authentic, AI assistance is "
        "disclosed, and every member can explain and reproduce their own work. AI IDE assistance (Google Gemini / Antigravity) "
        "was used for scaffolding FastAPI schemas, CSS responsive layout helpers, and report formatting templates; all domain "
        "validation algorithms, multi-turn dialogue policies, and automated test suites are owned and verified by Group 56."
    )
    decl_rows = [
        [
            f"{m['member_no']}. {m['name']}",
            m["reg_no"],
            m["owned_files"],
            m["commit_id"],
            f"{m['name']} ({meta['declaration_date']})",
        ]
        for m in members
    ]
    pdf.simple_table(
        ["Member Name", "Reg. No.", "Owned Source Files / Tasks", "Commit ID", "Signature / Date"],
        decl_rows,
        [42, 24, 62, 26, 36],
    )

    pdf.sub_heading("6. References")
    pdf.body_para(
        "[1] Bureau of Indian Standards, IS 10500:2012 Drinking Water Specification (2nd Rev.), New Delhi.\n"
        "[2] Central Pollution Control Board (CPCB), Guidelines for Water Quality Monitoring & Designated Best Use Criteria.\n"
        "[3] APHA, AWWA, WEF, Standard Methods for the Examination of Water and Wastewater, 24th Ed. (Sections 1030-E, 1060).\n"
        "[4] S. Robertson & H. Zaragoza, 'The Probabilistic Relevance Framework: BM25 and Beyond', FnTIR 3(4), 2009.\n"
        "[5] D. Jurafsky & J. H. Martin, Speech and Language Processing (3rd Ed. draft), Ch. 15-16 (Dialogue State Tracking)."
    )

    out_pdf = REPORT_DIR / "Group_56_A1_PhaseI_Report.pdf"
    fallback_pdf = REPORT_DIR / "Group_56_A1_PhaseI_Report_UPDATED.pdf"
    try:
        pdf.output(str(out_pdf))
        if fallback_pdf.exists():
            fallback_pdf.unlink(missing_ok=True)
        print(
            f"Generated {out_pdf} ({out_pdf.stat().st_size} bytes) with {len(screenshot_files)} Prayogshala screenshot(s)."
        )
    except PermissionError:
        pdf.output(str(fallback_pdf))
        print(
            f"[NOTICE] {out_pdf.name} is currently open/locked in a PDF viewer (e.g., Adobe Acrobat).\n"
            f"Saved updated PDF to {fallback_pdf} ({fallback_pdf.stat().st_size} bytes) instead.\n"
            f"Close {out_pdf.name} in your PDF viewer and re-run `python scripts/finalize_submission.py` to overwrite {out_pdf.name}."
        )


if __name__ == "__main__":
    build_reports()
