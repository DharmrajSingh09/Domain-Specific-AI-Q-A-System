"""
Question Bank Loader
=====================
Loads questions from Custom_Dataset/*.jsonl files and filters by topic & difficulty.
"""

import json
import random
from pathlib import Path
from typing import Optional


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CUSTOM_DATASET_DIR = PROJECT_ROOT / "Custom_Dataset"

# Maps topic display names to their JSONL filenames
TOPIC_FILE_MAP = {
    "Databases":                                "databases_questions.jsonl",
    "Data Structures":                          "data_structures_questions.jsonl",
    "DBMS":                                     "dbms_questions.jsonl",
    "Machine Learning & AI":                    "ml_ai_questions.jsonl",
    "Natural Language Processing (NLP)":        "nlp_questions.jsonl",
    "Operating Systems":                        "os_questions.jsonl",
    "Software Engineering & Design Patterns":   "se_design_principles_questions.jsonl",
}

VALID_TOPICS = list(TOPIC_FILE_MAP.keys())
VALID_DIFFICULTIES = ["Easy", "Medium", "Hard"]


def load_questions(topic: str) -> list[dict]:
    """
    Load all questions for a given topic from the corresponding JSONL file.

    Args:
        topic: One of the 7 valid topic strings (e.g., "DBMS", "Operating Systems").

    Returns:
        List of question dicts, each with keys:
        - question, topic, difficulty, reference_answer, expected_concepts
    """
    if topic not in TOPIC_FILE_MAP:
        raise ValueError(
            f"Unknown topic '{topic}'. Valid topics: {VALID_TOPICS}"
        )

    filepath = CUSTOM_DATASET_DIR / TOPIC_FILE_MAP[topic]
    if not filepath.exists():
        raise FileNotFoundError(f"Question file not found: {filepath}")

    with open(filepath, "r", encoding="utf-8") as f:
        questions = json.load(f)

    return questions


def filter_questions(
    questions: list[dict],
    difficulty: Optional[str] = None,
) -> list[dict]:
    """
    Filter questions by difficulty level.

    Args:
        questions: List of question dicts.
        difficulty: "Easy", "Medium", or "Hard". None returns all.

    Returns:
        Filtered list of question dicts.
    """
    if difficulty is None:
        return questions

    if difficulty not in VALID_DIFFICULTIES:
        raise ValueError(
            f"Unknown difficulty '{difficulty}'. Valid: {VALID_DIFFICULTIES}"
        )

    return [q for q in questions if q.get("difficulty") == difficulty]


def get_questions(
    topic: str,
    difficulty: Optional[str] = None,
    shuffle: bool = True,
) -> list[dict]:
    """
    Load and filter questions for a topic + difficulty, optionally shuffled.

    Args:
        topic: One of the 7 valid topic strings.
        difficulty: "Easy", "Medium", or "Hard". None for all difficulties.
        shuffle: Whether to randomize question order.

    Returns:
        List of question dicts matching the criteria.
    """
    questions = load_questions(topic)
    questions = filter_questions(questions, difficulty)

    if shuffle:
        random.shuffle(questions)

    return questions


def get_question_count(topic: str, difficulty: Optional[str] = None) -> int:
    """Get the number of available questions for a topic + difficulty."""
    questions = load_questions(topic)
    filtered = filter_questions(questions, difficulty)
    return len(filtered)


def get_topic_summary() -> dict:
    """
    Returns a summary of available questions per topic per difficulty.

    Returns:
        Dict like: {"DBMS": {"Easy": 14, "Medium": 22, "Hard": 14, "Total": 50}, ...}
    """
    summary = {}
    for topic in VALID_TOPICS:
        questions = load_questions(topic)
        counts = {}
        for diff in VALID_DIFFICULTIES:
            counts[diff] = len(filter_questions(questions, diff))
        counts["Total"] = len(questions)
        summary[topic] = counts
    return summary


# ── Quick self-test ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    print("=" * 70)
    print("  Question Bank Summary")
    print("=" * 70)

    summary = get_topic_summary()
    print(f"\n  {'Topic':<45s} {'Easy':>5s} {'Med':>5s} {'Hard':>5s} {'Total':>6s}")
    print("  " + "-" * 68)
    for topic, counts in summary.items():
        print(
            f"  {topic:<45s} {counts['Easy']:>5d} {counts['Medium']:>5d} "
            f"{counts['Hard']:>5d} {counts['Total']:>6d}"
        )

    # Sample question
    print("\n\n  Sample question (OS / Medium):")
    qs = get_questions("Operating Systems", "Medium")
    if qs:
        q = qs[0]
        print(f"    Q: {q['question']}")
        print(f"    Difficulty: {q['difficulty']}")
        print(f"    Expected concepts: {q['expected_concepts']}")

