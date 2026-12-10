"""
Member 4 Owned File: src/api_ui/cli_client.py
Author: KAPIL VERMA (Reg No: 2025AA05748 | Email: 2025aa05748@wilp.bits-pilani.ac.in)
Interactive Command-Line Conversational Client for AquaVerify AI (Group 56).
Allows running multi-turn conversations directly in terminal (e.g., BITS Prayogshala SSH/terminal)
either in-process or against a running FastAPI HTTP server.
"""

from __future__ import annotations

import argparse
import sys
import uuid

from src.config import get_settings
from src.database.db_manager import DatabaseManager
from src.database.seed_data import seed_initial_database
from src.nlu_dialogue.dialogue_manager import ConversationalDialogueManager
from src.validation.reconciler import FreshwaterValidationEngine


def run_interactive_cli(session_id: str) -> None:
    settings = get_settings()
    db = DatabaseManager(settings.database_path)
    if settings.auto_seed_db:
        seed_initial_database(db, force_reset=False)
    validator = FreshwaterValidationEngine(db)
    dm = ConversationalDialogueManager(db=db, validator=validator, settings=settings)

    print("=" * 78)
    print(" AquaVerify AI — Group 56 | Freshwater Sampling & Lab Validation Assistant")
    print(" Team: MOHAN RAO D (2025AB05103) | KRISHNAGOPAL R. NAIR (2025AA05451)")
    print("       PRANJAY GUPTA (2025AA05052) | KAPIL VERMA (2025AA05748)")
    print(f" Session ID : {session_id}")
    print(f" Database   : {settings.database_path}")
    print(" Type 'help' for commands, 'reset' for new session, or 'exit' to quit.")
    print("=" * 78)

    current_session = session_id
    while True:
        try:
            user_input = input("\nYou > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting AquaVerify CLI. Goodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit", "q"}:
            print("Exiting AquaVerify CLI. Goodbye!")
            break
        if user_input.lower() == "reset":
            current_session = f"cli-{uuid.uuid4().hex[:8]}"
            print(f"[Session reset -> {current_session}]")
            continue

        turn = dm.handle_turn(session_id=current_session, user_message=user_input)
        print(
            f"\nAquaVerify [Turn #{turn.turn_index} | Intent: {turn.detected_intent} "
            f"({turn.intent_confidence:.2f}) | Active Sample: {turn.active_sample_id or 'None'}] >"
        )
        print(turn.response_text)


def main() -> None:
    parser = argparse.ArgumentParser(description="AquaVerify AI Group 56 Interactive CLI")
    parser.add_argument(
        "--session",
        default=f"cli-{uuid.uuid4().hex[:8]}",
        help="Conversation session identifier for multi-turn state persistence",
    )
    args = parser.parse_args()
    run_interactive_cli(args.session)


if __name__ == "__main__":
    sys.exit(main() or 0)
