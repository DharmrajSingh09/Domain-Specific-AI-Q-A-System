"""
Voice Command Detector
======================
Deterministic keyword & trailing-clause matching run on transcripts BEFORE LLM scoring.
Supports:
  - "repeat" -> repeat the question
  - "skip"   -> mark question skipped and advance
  - "hint"   -> speak 1-2 expected concepts without scoring (works even after a partial attempt)
"""

import re
from typing import Optional


REPEAT_PHRASES = (
    "repeat the question",
    "repeat question",
    "repeat that",
    "say that again",
    "say it again",
    "say again",
    "could you repeat",
    "can you repeat",
    "please repeat",
    "what was the question",
    "pardon me",
    "come again",
)

REPEAT_SHORT_WORDS = ("repeat", "pardon")

SKIP_PHRASES = (
    "next question",
    "skip question",
    "skip the question",
    "skip this question",
    "skip this one",
    "skip this",
    "skip it",
    "move on",
    "move forward",
    "i dont know",
    "i don't know",
    "i do not know",
    "dont know",
    "don't know",
    "no idea",
    "pass on this",
)

SKIP_SHORT_WORDS = ("skip", "pass", "next")

HINT_PHRASES = (
    "give me a hint",
    "give me more hint",
    "give more hint",
    "give a hint",
    "more hint",
    "another hint",
    "one more hint",
    "can i get a hint",
    "can i have a hint",
    "could i get a hint",
    "can you give a hint",
    "can you give me a hint",
    "can you give more hint",
    "need a hint",
    "any hint",
    "give me a clue",
    "give a clue",
    "a quick hint",
    "nudge me",
)

HINT_SHORT_WORDS = ("hint", "hints", "clue", "clues")

# Regex patterns specifically for trailing clauses/sentences where the candidate
# begins an answer and then asks the interviewer for help at the end.
_TRAILING_HINT_RE = re.compile(
    r"\b(?:give|get|have|need|want|share|tell|ask(?:ing)?\s+for)\b.{0,28}\b(?:hints?|clues?|nudges?)\b"
    r"|\b(?:more|another|extra|some|one\s+more|quick|small|little)\s+(?:hints?|clues?)\b"
    r"|\b(?:hints?|clues?)\s+(?:please|on\s+this|for\s+this|about)\b",
    re.IGNORECASE,
)

_TRAILING_REPEAT_RE = re.compile(
    r"\b(?:repeat|re-?read)\b.{0,20}\b(?:question|it|that|this)\b"
    r"|\b(?:say|read)\s+(?:that|it|the\s+question)\s+again\b"
    r"|\bwhat\s+(?:was|is)\s+the\s+question\b",
    re.IGNORECASE,
)

_TRAILING_SKIP_RE = re.compile(
    r"\b(?:skip|pass\s+on)\s+(?:this|the\s+question|this\s+one|it)\b"
    r"|\b(?:let'?s\s+)?(?:move\s+on|next\s+question)\b"
    r"|\bi\s+(?:don'?t|do\s+not)\s+know\b$",
    re.IGNORECASE,
)

# Technical terms that happen to contain command words (avoid false positives)
_TECHNICAL_FALSE_POSITIVES = (
    "skip list",
    "skip lists",
    "pass by value",
    "pass by reference",
    "pass-by-value",
    "pass-by-reference",
    "high pass",
    "low pass",
    "forward pass",
    "backward pass",
)


def _normalize(text: str) -> str:
    lowered = (text or "").lower().strip()
    lowered = lowered.replace("’", "'")
    cleaned = re.sub(r"[^a-z0-9'\-\s]", " ", lowered)
    return re.sub(r"\s+", " ", cleaned).strip()


def _extract_trailing_clauses(raw_text: str) -> list[str]:
    """Split transcript into cleaned sentences/clauses, focusing on the tail."""
    parts = [p.strip() for p in re.split(r"[.?!;\n]+", raw_text or "") if p.strip()]
    clauses = [_normalize(p) for p in parts if _normalize(p)]
    if not clauses:
        return []
    # Return last 2 sentences plus the last 18 words as a combined tail window
    tail_clauses = clauses[-2:]
    full_norm = _normalize(raw_text)
    tail_words = " ".join(full_norm.split()[-18:])
    if tail_words and tail_words not in tail_clauses:
        tail_clauses.append(tail_words)
    return tail_clauses


def _has_technical_false_positive(clause: str) -> bool:
    return any(term in clause for term in _TECHNICAL_FALSE_POSITIVES)


def detect_voice_command(transcript: str) -> Optional[str]:
    """
    Detect conversational voice commands in a user transcript before scoring.

    Checks both short direct commands and trailing sentence requests (e.g. when a
    candidate starts answering and ends with "Can you give me a hint?").

    Returns:
        "repeat", "skip", "hint", or None (normal interview answer).
    """
    norm = _normalize(transcript)
    if not norm:
        return None

    tokens = norm.split()
    word_count = len(tokens)

    # 1. Explicit short-utterance command matching (guarded against full-answer hijacking)
    if not _has_technical_false_positive(norm):
        if word_count <= 15:
            if any(phrase in norm for phrase in REPEAT_PHRASES):
                return "repeat"
            if any(phrase in norm for phrase in HINT_PHRASES):
                return "hint"
            if any(phrase in norm for phrase in SKIP_PHRASES):
                return "skip"

        if word_count <= 5:
            token_set = set(tokens)
            if any(w in token_set for w in REPEAT_SHORT_WORDS):
                return "repeat"
            if any(w in token_set for w in HINT_SHORT_WORDS):
                return "hint"
            if any(w in token_set for w in SKIP_SHORT_WORDS):
                return "skip"

    # 2. Trailing sentence / clause detection (works even after a multi-sentence partial answer)
    for clause in _extract_trailing_clauses(transcript):
        if _has_technical_false_positive(clause):
            continue
        clause_words = len(clause.split())
        if clause_words <= 22:
            if _TRAILING_HINT_RE.search(clause) or any(p in clause for p in HINT_PHRASES):
                return "hint"
            if _TRAILING_REPEAT_RE.search(clause) or any(p in clause for p in REPEAT_PHRASES):
                return "repeat"
            if _TRAILING_SKIP_RE.search(clause):
                return "skip"
        if clause_words <= 5:
            clause_tokens = set(clause.split())
            if any(w in clause_tokens for w in HINT_SHORT_WORDS):
                return "hint"
            if any(w in clause_tokens for w in REPEAT_SHORT_WORDS):
                return "repeat"
            if any(w in clause_tokens for w in SKIP_SHORT_WORDS):
                return "skip"

    return None
