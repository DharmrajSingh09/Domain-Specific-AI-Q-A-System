"""
Phase 3 — Interview Engine
============================
Interactive interview loop that:
  1. Lets the user choose a topic (1 of 7) and difficulty (Easy/Medium/Hard)
  2. Loads questions from the Custom_Dataset question bank
  3. Asks questions one by one
  4. Accepts answers via text (typed) OR speech (microphone → faster-whisper)
  5. Stores the Q&A session for downstream evaluation (Phase 4)

Usage:
    python scripts/interview_engine.py
    python scripts/interview_engine.py --topic "DBMS" --difficulty "Medium"
    python scripts/interview_engine.py --num-questions 5
"""

import sys
import time
import argparse
from datetime import datetime

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from question_bank import (
    VALID_TOPICS,
    VALID_DIFFICULTIES,
    get_questions,
    get_question_count,
    get_topic_summary,
)
from speech_to_text import is_speech_available, get_spoken_answer


# ── Display Helpers ──────────────────────────────────────────────────────────

def clear_line():
    print()


def print_header():
    print()
    print("=" * 65)
    print("       AI Interview Agent — Phase 3: Interview Engine")
    print("=" * 65)
    print()


def print_topic_menu():
    """Display the topic selection menu with question counts."""
    summary = get_topic_summary()

    print("  Available Topics:")
    print("  " + "-" * 60)
    for i, (topic, counts) in enumerate(summary.items(), 1):
        total = counts["Total"]
        easy = counts["Easy"]
        med = counts["Medium"]
        hard = counts["Hard"]
        print(f"    {i}. {topic:<42s}  ({easy}E / {med}M / {hard}H)")
    print("  " + "-" * 60)


def print_difficulty_menu(topic: str):
    """Display the difficulty selection menu."""
    print(f"\n  Difficulty levels for '{topic}':")
    for i, diff in enumerate(VALID_DIFFICULTIES, 1):
        count = get_question_count(topic, diff)
        print(f"    {i}. {diff:<10s}  ({count} questions)")
    print(f"    4. All         ({get_question_count(topic)} questions)")


# ── User Input ───────────────────────────────────────────────────────────────

def get_user_choice(prompt: str, valid_range: range) -> int:
    """Get a numeric choice from the user within a valid range."""
    while True:
        try:
            raw = input(f"\n  {prompt}: ").strip()
            if raw.lower() in ("q", "quit", "exit"):
                return -1
            choice = int(raw)
            if choice in valid_range:
                return choice
            print(f"  Please enter a number between {valid_range.start} and {valid_range.stop - 1}.")
        except ValueError:
            print(f"  Invalid input. Enter a number or 'q' to quit.")


def select_topic() -> str:
    """Interactive topic selection. Returns topic string or empty on quit."""
    print_topic_menu()
    choice = get_user_choice("Select topic (1-7, or 'q' to quit)", range(1, 8))
    if choice == -1:
        return ""
    return VALID_TOPICS[choice - 1]


def select_difficulty(topic: str) -> str:
    """Interactive difficulty selection. Returns difficulty string or None for all."""
    print_difficulty_menu(topic)
    choice = get_user_choice("Select difficulty (1-4)", range(1, 5))
    if choice == -1:
        return ""
    if choice == 4:
        return None  # all difficulties
    return VALID_DIFFICULTIES[choice - 1]


def select_num_questions(available: int) -> int:
    """Ask user how many questions they want."""
    print(f"\n  {available} questions available.")
    while True:
        try:
            raw = input(f"  How many questions? (1-{available}, or Enter for all): ").strip()
            if raw == "":
                return available
            if raw.lower() in ("q", "quit", "exit"):
                return -1
            n = int(raw)
            if 1 <= n <= available:
                return n
            print(f"  Please enter between 1 and {available}.")
        except ValueError:
            print("  Invalid input.")


def select_input_mode(speech_available: bool) -> str:
    """
    Ask the user to choose input mode for the session.

    Returns:
        "text" or "speech" or "dual" (choose per-question).
    """
    if not speech_available:
        print("\n Speech mode: NOT AVAILABLE (microphone or whisper not found)")
        print("  → Using text-only mode.\n")
        return "text"

    print("\n  Input mode:")
    print("    1. Text only     — type your answers")
    print("    2. Speech only   — speak your answers (mic + Whisper)")
    print("    3. Dual mode     — choose text or speech for each question")

    choice = get_user_choice("Select input mode (1-3)", range(1, 4))
    if choice == -1:
        return "text"
    return ["text", "speech", "dual"][choice - 1]


def get_answer(input_mode: str, question_num: int) -> str:
    """
    Get the user's answer in the chosen input mode.

    Returns:
        The answer text (typed or transcribed).
    """
    if input_mode == "dual":
        print(f"\n    [T] Type  |  [S] Speak  |  [skip] Skip question")
        mode_choice = input("    Your choice: ").strip().lower()
        if mode_choice in ("s", "speak"):
            input_mode = "speech"
        elif mode_choice in ("skip",):
            return "[SKIPPED]"
        else:
            input_mode = "text"

    if input_mode == "speech":
        answer = get_spoken_answer(max_duration=120)
        if not answer:
            print("    No speech detected. Please type your answer instead:")
            answer = input("    Answer: ").strip()
        return answer
    else:
        # Text mode
        print(f"\n    Type your answer (press Enter twice to finish, or type 'skip' to skip):")
        lines = []
        while True:
            line = input("    > ").rstrip()
            if line.lower() == "skip":
                return "[SKIPPED]"
            if line == "" and lines and lines[-1] == "":
                # Double-Enter = done
                lines.pop()  # remove the trailing blank
                break
            lines.append(line)
        return "\n".join(lines).strip()


# ── Interview Session ────────────────────────────────────────────────────────

def run_interview(
    topic: str,
    difficulty: str = None,
    num_questions: int = None,
    input_mode: str = "text",
) -> list[dict]:
    """
    Run the interview session.

    Args:
        topic: The selected topic string.
        difficulty: "Easy"/"Medium"/"Hard" or None for all.
        num_questions: Number of questions to ask, or None for all.
        input_mode: "text", "speech", or "dual".

    Returns:
        List of session records:
        [{"question": ..., "topic": ..., "difficulty": ..., "user_answer": ...,
          "reference_answer": ..., "expected_concepts": ..., "timestamp": ...}, ...]
    """
    questions = get_questions(topic, difficulty, shuffle=True)

    if num_questions and num_questions < len(questions):
        questions = questions[:num_questions]

    total = len(questions)
    diff_label = difficulty if difficulty else "All"

    print()
    print("=" * 65)
    print(f"  Interview Session")
    print(f"  Topic: {topic}  |  Difficulty: {diff_label}  |  Questions: {total}")
    print(f"  Input Mode: {input_mode}")
    print("=" * 65)

    session_records = []
    start_time = time.time()

    for i, q in enumerate(questions, 1):
        print(f"\n{'─' * 65}")
        print(f"  Question {i}/{total}  [{q['difficulty']}]")
        print(f"{'─' * 65}")
        print(f"\n {q['question']}")

        # Get user's answer
        user_answer = get_answer(input_mode, i)

        if user_answer == "[SKIPPED]":
            print(f"\n  ⏭  Question skipped.")
        else:
            print(f"\n  ✓ Answer recorded ({len(user_answer)} chars).")

        # Store session record
        record = {
            "question_num": i,
            "question": q["question"],
            "topic": q["topic"],
            "difficulty": q["difficulty"],
            "user_answer": user_answer,
            "reference_answer": q["reference_answer"],
            "expected_concepts": q["expected_concepts"],
            "timestamp": datetime.now().isoformat(),
            "input_mode": input_mode,
        }
        session_records.append(record)

        # Ask to continue
        if i < total:
            cont = input("\n  Press Enter to continue (or 'q' to end session): ").strip()
            if cont.lower() in ("q", "quit", "exit"):
                print(f"\n  Session ended early after {i} questions.")
                break

    elapsed = time.time() - start_time
    answered = sum(1 for r in session_records if r["user_answer"] != "[SKIPPED]")
    skipped = len(session_records) - answered

    print(f"\n{'=' * 65}")
    print(f"  Session Complete!")
    print(f"  Questions: {len(session_records)}  |  Answered: {answered}  |  Skipped: {skipped}")
    print(f"  Duration: {elapsed:.0f}s")
    print(f"{'=' * 65}")

    return session_records


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Phase 3: AI Interview Engine"
    )
    parser.add_argument("--topic", type=str, help="Pre-select topic (skip menu)")
    parser.add_argument("--difficulty", type=str, help="Pre-select difficulty (Easy/Medium/Hard)")
    parser.add_argument("--num-questions", type=int, help="Number of questions to ask")
    parser.add_argument("--text-only", action="store_true", help="Force text-only mode (no speech)")
    args = parser.parse_args()

    print_header()

    # Check speech availability
    speech_available = False if args.text_only else is_speech_available()

    # Topic selection
    if args.topic:
        if args.topic not in VALID_TOPICS:
            print(f"  Invalid topic: '{args.topic}'")
            print(f"  Valid topics: {VALID_TOPICS}")
            sys.exit(1)
        topic = args.topic
        print(f"  Topic: {topic}")
    else:
        topic = select_topic()
        if not topic:
            print("\n  Goodbye!")
            return

    # Difficulty selection
    if args.difficulty:
        if args.difficulty not in VALID_DIFFICULTIES:
            print(f"  Invalid difficulty: '{args.difficulty}'")
            sys.exit(1)
        difficulty = args.difficulty
        print(f"  Difficulty: {difficulty}")
    else:
        difficulty = select_difficulty(topic)
        if difficulty == "":
            print("\n  Goodbye!")
            return

    # Number of questions
    available = get_question_count(topic, difficulty)
    if available == 0:
        print(f"\n  No questions found for {topic} / {difficulty}.")
        return

    if args.num_questions:
        num_questions = min(args.num_questions, available)
    else:
        num_questions = select_num_questions(available)
        if num_questions == -1:
            print("\n  Goodbye!")
            return

    # Input mode selection
    if args.text_only:
        input_mode = "text"
    else:
        input_mode = select_input_mode(speech_available)

    # Run the interview
    session = run_interview(
        topic=topic,
        difficulty=difficulty,
        num_questions=num_questions,
        input_mode=input_mode,
    )

    # Save session for Phase 4 evaluation
    if session:
        import json
        from pathlib import Path

        sessions_dir = Path(__file__).resolve().parent.parent / "sessions"
        sessions_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_topic = topic.replace(" ", "_").replace("&", "and")
        session_file = sessions_dir / f"session_{safe_topic}_{timestamp}.json"

        with open(session_file, "w", encoding="utf-8") as f:
            json.dump({
                "topic": topic,
                "difficulty": difficulty,
                "input_mode": input_mode,
                "total_questions": len(session),
                "session_start": session[0]["timestamp"] if session else None,
                "session_end": session[-1]["timestamp"] if session else None,
                "records": session,
            }, f, indent=2, ensure_ascii=False)

        print(f"\n Session saved: {session_file}")
        print(f" (Ready for Phase 4: Answer Evaluation)")


if __name__ == "__main__":
    main()

