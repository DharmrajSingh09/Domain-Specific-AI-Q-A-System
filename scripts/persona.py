"""
Interviewer Persona & Spoken Phrase Templates
=============================================
Fast, deterministic natural-sounding dialogue pools for live voice interviews.
Avoids immediate template repeats using a caller-owned `last_indices` dict.
Zero LLM calls required for conversational pacing.
"""

import random
from typing import Any, Optional


# ── Template Pools ───────────────────────────────────────────────────────────

GREETINGS = [
    "Hi, thanks for joining. Today we'll talk about {topic}. Let's get started.",
    "Hello and welcome! Today's interview focuses on {topic}. Whenever you're ready, let's begin.",
    "Hey there, glad you could make it. We'll be covering {topic} today. Let's dive right in.",
    "Hi! Thanks for hopping on. We've got a set of {topic} questions lined up for you. Let's get started.",
]

FIRST_QUESTION_LEADINS = [
    "Alright, let's start with your first question.",
    "Okay, here is our first question to get things rolling.",
    "Let's kick things off with this first one.",
]

EASY_LEADINS = [
    "Here's an easier one to warm up.",
    "Let's take a lighter question next.",
    "Here's a foundational question for you.",
    "Alright, moving into an approachable one next.",
]

MEDIUM_LEADINS = [
    "Alright, next question.",
    "Okay, let's move on to the next one.",
    "Great, here's another question for you.",
    "Moving right along, take a look at this one.",
]

HARD_LEADINS = [
    "Let's step it up a bit with a deeper one.",
    "Okay, here's a more challenging question next.",
    "Alright, let's dig a little deeper on this one.",
    "Here's a tougher one to test the details.",
]

THINKING_FILLERS = [
    "Hmm, okay.",
    "Got it.",
    "Alright, let me think about that.",
    "Okay, let's see.",
    "Mm-hmm, give me just a second.",
    "Right, let me review that.",
]

REPEAT_ACKS = [
    "Sure, let me repeat the question.",
    "Of course, here it is again.",
    "No problem, I'll say that one more time.",
    "Sure thing, listen closely.",
]

SKIP_ACKS = [
    "Got it, let's skip this one and move on.",
    "No problem at all, we'll move to the next question.",
    "Okay, passing on this one. Let's keep going.",
]

FIRST_TIMEOUT_PROMPTS = [
    "Take your time. Would you like me to repeat the question, give a hint, or move on?",
    "No rush. Should I repeat the question, share a quick hint, or skip ahead?",
    "Whenever you're ready. You can also say repeat, give me a hint, or skip.",
]

SECOND_TIMEOUT_SKIPS = [
    "No worries, let's skip this one and move forward.",
    "Alright, let's go ahead and skip this question so we keep moving.",
    "No problem, I'll mark this one skipped and we'll continue.",
]

EMPTY_STT_RETRIES = [
    "I didn't quite catch that. Could you say your answer again?",
    "Sorry, I couldn't hear a clear response. Mind trying that again?",
    "It sounded a bit faint on my end. Please go ahead and answer once more.",
]

POSITIVE_FEEDBACK_OPENERS = [
    "Nice, that's a solid answer.",
    "Great job, you explained that really well.",
    "Well done, you hit the main points clearly.",
    "Nice work, that's right on target.",
]

BALANCED_FEEDBACK_OPENERS = [
    "You've got the main idea",
    "You're on the right track",
    "Good start, you covered part of it",
]

SUPPORTIVE_FEEDBACK_OPENERS = [
    "Not quite.",
    "That's a little off track.",
    "Good try, though not quite there yet.",
]


# ── Selection Helper ─────────────────────────────────────────────────────────

def pick_phrase(
    category: str,
    pool: list[str],
    last_indices: Optional[dict[str, int]] = None,
    **format_kwargs: Any,
) -> str:
    """Pick a random phrase from `pool`, avoiding an immediate repeat for `category`."""
    if not pool:
        return ""
    if len(pool) == 1:
        return pool[0].format(**format_kwargs)

    last_idx = last_indices.get(category, -1) if last_indices is not None else -1
    candidates = [i for i in range(len(pool)) if i != last_idx]
    chosen = random.choice(candidates)
    if last_indices is not None:
        last_indices[category] = chosen
    return pool[chosen].format(**format_kwargs)


def _format_score_spoken(score: float) -> str:
    """Format a score nicely for spoken output (e.g. 7 instead of 7.0, 6.5 stays 6.5)."""
    rounded = round(float(score), 1)
    if abs(rounded - round(rounded)) < 1e-6:
        return str(int(round(rounded)))
    return f"{rounded:.1f}"


def _join_concepts(concepts: list[str]) -> str:
    """Join 1 or 2 concepts in natural English."""
    cleaned = [str(c).strip() for c in concepts if str(c).strip()][:2]
    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return cleaned[0]
    return f"{cleaned[0]} and {cleaned[1]}"


# ── High-Level Dialogue Builders ─────────────────────────────────────────────

def get_filler_pool() -> list[str]:
    """Return the pool of short conversational thinking fillers."""
    return list(THINKING_FILLERS)


def build_greeting(topic: str, last_indices: Optional[dict[str, int]] = None) -> str:
    """Build a short natural opening greeting using the selected topic."""
    return pick_phrase("greeting", GREETINGS, last_indices, topic=topic)


def build_question_prompt(
    question_text: str,
    difficulty: str,
    index: int,
    last_indices: Optional[dict[str, int]] = None,
) -> str:
    """Build a spoken question prompt with a natural conversational lead-in."""
    if index == 0:
        leadin = pick_phrase("first_leadin", FIRST_QUESTION_LEADINS, last_indices)
    elif difficulty == "Easy":
        leadin = pick_phrase("easy_leadin", EASY_LEADINS, last_indices)
    elif difficulty == "Hard":
        leadin = pick_phrase("hard_leadin", HARD_LEADINS, last_indices)
    else:
        leadin = pick_phrase("med_leadin", MEDIUM_LEADINS, last_indices)
    return f"{leadin} {question_text.strip()}"


def build_repeat_phrase(
    question_text: str,
    last_indices: Optional[dict[str, int]] = None,
) -> str:
    """Acknowledge repeat request and re-read the question."""
    ack = pick_phrase("repeat", REPEAT_ACKS, last_indices)
    return f"{ack} {question_text.strip()}"


def build_skip_phrase(last_indices: Optional[dict[str, int]] = None) -> str:
    """Acknowledge skipping the current question."""
    return pick_phrase("skip", SKIP_ACKS, last_indices)


def build_hint_phrase(
    expected_concepts: list[str],
    last_indices: Optional[dict[str, int]] = None,
    hint_count: int = 0,
) -> str:
    """
    Speak 1-2 expected concepts as a gentle nudge.
    If the candidate asks for another hint (`hint_count > 0`), shifts to the next
    unused concept slice when available so progressive hints stay helpful.
    """
    all_concepts = [str(c).strip() for c in (expected_concepts or []) if str(c).strip()]
    if not all_concepts:
        return "Give it your best shot by breaking down how the concept works step by step."

    start = (hint_count * 2) % len(all_concepts)
    concepts = all_concepts[start : start + 2]
    if not concepts:
        concepts = all_concepts[:2]

    joined = _join_concepts(concepts)
    templates = [
        f"Sure, here's a small hint: think about {joined}. Whenever you're ready, go ahead.",
        f"Here's a nudge: try focusing on {joined}. What are your thoughts?",
        f"Think along the lines of {joined}. Take another shot when you're ready.",
    ]
    return pick_phrase("hint", templates, last_indices)


def build_timeout_prompt(
    is_second_timeout: bool,
    last_indices: Optional[dict[str, int]] = None,
) -> str:
    """Build prompt after 15s initial silence (1st prompt vs 2nd skip)."""
    if is_second_timeout:
        return pick_phrase("timeout_2", SECOND_TIMEOUT_SKIPS, last_indices)
    return pick_phrase("timeout_1", FIRST_TIMEOUT_PROMPTS, last_indices)


def build_empty_retry_phrase(last_indices: Optional[dict[str, int]] = None) -> str:
    """Ask candidate to repeat when audio had no recognizable speech."""
    return pick_phrase("empty_retry", EMPTY_STT_RETRIES, last_indices)


def build_spoken_feedback(
    evaluation: dict[str, Any],
    speak_score: bool = False,
    last_indices: Optional[dict[str, int]] = None,
) -> str:
    """
    Build short, natural spoken feedback (max 2-3 sentences) from evaluation output.
    Speaks at most the first 1-2 missing_concepts, never the full reference answer.
    """
    score = float(evaluation.get("score", 0.0))
    missing = [str(c).strip() for c in evaluation.get("missing_concepts", []) if str(c).strip()]

    sentences: list[str] = []
    if speak_score:
        sentences.append(f"I'd rate that {_format_score_spoken(score)} out of 10.")

    if score >= 7.0:
        opener = pick_phrase("fb_pos", POSITIVE_FEEDBACK_OPENERS, last_indices)
        sentences.append(opener)
        if missing:
            sentences.append(f"You could also briefly mention {missing[0]}.")
    elif score >= 4.0:
        opener = pick_phrase("fb_bal", BALANCED_FEEDBACK_OPENERS, last_indices)
        top_missing = _join_concepts(missing[:2])
        if top_missing:
            sentences.append(f"{opener}, but you missed {top_missing}.")
        else:
            sentences.append(f"{opener}, though adding a bit more technical depth would make it stronger.")
    else:
        opener = pick_phrase("fb_sup", SUPPORTIVE_FEEDBACK_OPENERS, last_indices)
        top_missing = _join_concepts(missing[:2])
        sentences.append(opener)
        if top_missing:
            sentences.append(f"The key idea to cover here is {top_missing}.")
        else:
            sentences.append("Take a quick look at the reference notes on screen before we continue.")

    return " ".join(sentences)


def build_closing_speech(
    avg_score: float,
    answered: int,
    total: int,
    last_indices: Optional[dict[str, int]] = None,
) -> str:
    """Speak a short wrap-up with average score in plain language."""
    if answered == 0:
        templates = [
            "Thanks for joining today. Since no questions were answered this round, let's pull up the summary screen so you can review them.",
            "That wraps up our session. We didn't record any answers this time, so here is your summary to review.",
        ]
        return pick_phrase("closing_zero", templates, last_indices)

    avg_spoken = _format_score_spoken(avg_score)
    if avg_score >= 7.0:
        templates = [
            f"Nice work today! Overall you did well, averaging about {avg_spoken} out of 10 across {answered} answered questions. Here's your full summary.",
            f"Thanks for a great session. You averaged about {avg_spoken} out of 10, which is a strong performance. Let's look at your summary.",
        ]
        return pick_phrase("closing_high", templates, last_indices)
    if avg_score >= 4.0:
        templates = [
            f"Thanks for walking through these with me. Overall you had a solid effort, averaging about {avg_spoken} out of 10. Check out the summary for concepts to brush up on.",
            f"Good effort today. You averaged about {avg_spoken} out of 10 across {answered} questions. Let's review the breakdown on screen.",
        ]
        return pick_phrase("closing_mid", templates, last_indices)

    templates = [
        f"Thanks for sticking with it today. You averaged about {avg_spoken} out of 10, and the summary below highlights the key concepts to review next.",
        f"That wraps up our questions. Your average came out to about {avg_spoken} out of 10. Take a look at the reference answers on screen to strengthen those topics.",
    ]
    return pick_phrase("closing_low", templates, last_indices)
