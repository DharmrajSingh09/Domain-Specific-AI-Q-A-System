"""
Phase 5 — Live Conversational Interview Studio: Domain Specific AI Q&A System
===============================================================================
Hands-free voice interview room styled in a clean light-lavender studio theme.
Integrates:
  - scripts/question_bank.py   (untouched topic/difficulty dataset loader)
  - scripts/speech_to_text.py  (local faster-whisper STT)
  - scripts/evaluator.py       (untouched ChromaDB RAG + Ollama qwen2.5:3b judge)
  - scripts/persona.py         (deterministic natural dialogue & progressive hints)
  - scripts/voice_commands.py  (repeat / skip / hint command matcher)
  - scripts/tts.py             (Browser Web Speech API, Piper TTS, pyttsx3 + en-IN accent)
  - components/live_interviewer/index.html (Web Audio VAD + barge-in component)

Usage:
    streamlit run app.py
"""

import base64
import html
import json
import os
import sys
import tempfile
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import ollama
import streamlit as st
import streamlit.components.v1 as components

# ── Fix Windows console encoding ─────────────────────────────────────────────
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# ── Backend imports (untouched protected modules + conversation helpers) ─────
from scripts.evaluator import (
    OLLAMA_HOST,
    OLLAMA_MODEL,
    _get_chroma_collection,
    evaluate_answer,
    get_groq_api_key,
)
from scripts.persona import (
    build_closing_speech,
    build_empty_retry_phrase,
    build_greeting,
    build_hint_phrase,
    build_question_prompt,
    build_repeat_phrase,
    build_skip_phrase,
    build_spoken_feedback,
    build_timeout_prompt,
    get_filler_pool,
)
from scripts.question_bank import (
    VALID_TOPICS,
    get_question_count,
    get_questions,
)
from scripts.speech_to_text import (
    WHISPER_AVAILABLE,
    _get_whisper_model,
    transcribe_file,
)
from scripts.tts import (
    ACCENT_INDIA,
    TTS_ACCENTS,
    TTS_BACKENDS,
    BACKEND_BROWSER,
    get_backend_status,
    get_bcp47_lang,
    synthesize_speech,
)
from scripts.voice_commands import detect_voice_command


# ── Live Conversation Timing & VAD Constants (Configurable) ──────────────────
POST_SPEECH_SILENCE_SECONDS = 2.5     # Silence after user finishes speaking before auto-submit
INITIAL_SILENCE_TIMEOUT_SECONDS = 15.0  # Max silence before gentle prompt (or skip on 2nd timeout)
MAX_ANSWER_SECONDS = 120.0            # Hard cap per answer recording
SPEECH_RMS_THRESHOLD = 0.015          # VAD threshold while listening
BARGE_IN_RMS_THRESHOLD = 0.045        # Higher threshold during AI speech to resist echo
BARGE_IN_HOLD_MS = 280                # Sustained speech required to interrupt interviewer
SPEECH_GRACE_MS = 450                 # Startup acoustic guard after TTS starts


# ── Project Paths & Bidirectional Component ──────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent
SESSIONS_DIR = PROJECT_ROOT / "sessions"
SESSIONS_DIR.mkdir(exist_ok=True)

_live_interviewer = components.declare_component(
    "live_interviewer",
    path=str(PROJECT_ROOT / "components" / "live_interviewer"),
)


# ── Very Light Lavender Studio CSS ───────────────────────────────────────────
STUDIO_CSS = """
<style>
  /* Very light lavender canvas & sidebar polish */
  [data-testid="stAppViewContainer"] {
    background: linear-gradient(180deg, #F7F4FF 0%, #F2EDFF 100%);
    color: #1F1A38;
  }
  [data-testid="stSidebar"] {
    background: linear-gradient(180deg, #EFEAFF 0%, #E7DFFE 100%);
    border-right: 1px solid #D9CEFE;
  }
  [data-testid="stHeader"] {
    background: rgba(247, 244, 255, 0.85);
    backdrop-filter: blur(8px);
  }
  .block-container {
    padding-top: 1.5rem;
    padding-bottom: 2.5rem;
    max-width: 1220px;
  }

  /* Studio Header Banner */
  .studio-banner {
    background: linear-gradient(135deg, #FFFFFF 0%, #F4EFFF 100%);
    border: 1px solid #DDD3FE;
    border-radius: 18px;
    padding: 18px 24px;
    margin-bottom: 18px;
    box-shadow: 0 8px 24px rgba(109, 40, 217, 0.07);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
  }
  .studio-kicker {
    display: inline-block;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #6D28D9;
    background: #EDE9FE;
    padding: 3px 10px;
    border-radius: 999px;
    margin-bottom: 6px;
  }
  .studio-title {
    margin: 0;
    font-size: 1.65rem;
    font-weight: 800;
    color: #1F1A38;
    letter-spacing: -0.02em;
  }
  .studio-pills {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    align-items: center;
  }
  .studio-pill {
    background: #FFFFFF;
    border: 1px solid #DDD3FE;
    color: #4C1D95;
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 12.5px;
    font-weight: 600;
  }

  /* Lobby / Question / Evaluation Studio Cards */
  .lavender-card {
    background: #FFFFFF;
    border: 1px solid #DDD3FE;
    border-radius: 16px;
    padding: 20px 22px;
    box-shadow: 0 6px 20px rgba(109, 40, 217, 0.06);
    margin-bottom: 14px;
  }
  .question-card {
    background: linear-gradient(160deg, #FFFFFF 0%, #FAF8FF 100%);
    border: 1px solid #D8CEFE;
    border-left: 5px solid #7C3AED;
    border-radius: 16px;
    padding: 20px 22px;
    box-shadow: 0 8px 22px rgba(109, 40, 217, 0.07);
    margin-bottom: 14px;
  }
  .q-meta-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 10px;
    flex-wrap: wrap;
  }
  .q-tag {
    font-size: 12px;
    font-weight: 700;
    color: #6D28D9;
    background: #F1ECFF;
    padding: 4px 11px;
    border-radius: 999px;
  }
  .diff-badge {
    font-size: 12px;
    font-weight: 700;
    padding: 4px 12px;
    border-radius: 999px;
  }
  .diff-easy { background: #DCFCE7; color: #166534; }
  .diff-medium { background: #FEF3C7; color: #92400E; }
  .diff-hard { background: #FEE2E2; color: #991B1B; }
  .q-text {
    font-size: 1.24rem;
    font-weight: 700;
    line-height: 1.48;
    color: #1F1A38;
    margin: 0;
  }
  .hint-box {
    margin-top: 14px;
    padding: 11px 14px;
    border-radius: 12px;
    background: #F3EEFF;
    border: 1px solid #D8CEFE;
    color: #4C1D95;
    font-size: 13.5px;
    line-height: 1.45;
  }

  /* Evaluation Scoreboard */
  .eval-card {
    background: #FFFFFF;
    border: 1px solid #DDD3FE;
    border-radius: 16px;
    padding: 18px 20px;
    box-shadow: 0 6px 20px rgba(109, 40, 217, 0.06);
    margin-top: 10px;
  }
  .eval-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 12px;
  }
  .score-pill {
    font-size: 1.15rem;
    font-weight: 800;
    padding: 6px 14px;
    border-radius: 12px;
    background: #EDE9FE;
    color: #5B21B6;
  }
  .concept-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 8px;
  }
  .concept-chip {
    background: #FFF1F2;
    border: 1px solid #FECDD3;
    color: #9F1239;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
  }
  .concept-ok {
    background: #ECFDF5;
    border: 1px solid #A7F3D0;
    color: #065F46;
    padding: 8px 12px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 600;
  }

  /* Lobby Feature Cards */
  .feature-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
    margin-top: 14px;
  }
  .feature-box {
    background: #FFFFFF;
    border: 1px solid #DDD3FE;
    border-radius: 14px;
    padding: 16px 18px;
    box-shadow: 0 4px 14px rgba(109, 40, 217, 0.05);
  }
  .feature-box h4 {
    margin: 0 0 6px 0;
    color: #4C1D95;
    font-size: 15px;
  }
  .feature-box p {
    margin: 0;
    font-size: 13.5px;
    color: #4B426B;
    line-height: 1.5;
  }
  @media (max-width: 820px) {
    .feature-grid { grid-template-columns: 1fr; }
  }

  /* Soften Streamlit metrics & expanders */
  [data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #DDD3FE;
    padding: 14px 16px;
    border-radius: 14px;
    box-shadow: 0 4px 12px rgba(109, 40, 217, 0.05);
  }
  [data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid #DDD3FE !important;
    border-radius: 14px !important;
  }
</style>
"""


# ── Thread-Safe Background Job Registry (Non-blocking STT / Eval / Warmup) ───
@st.cache_resource
def _get_job_registry() -> dict[str, dict[str, Any]]:
    """Shared process-level registry for background worker threads."""
    return {}


def _prewarm_models_async(job_id: str) -> None:
    """Pre-warm Whisper, ChromaDB embeddings, and LLM judge in background."""
    registry = _get_job_registry()
    job = registry.get(job_id)
    if job is None:
        return

    groq_key = get_groq_api_key()

    try:
        if groq_key:
            job["whisper_status"] = "ready (Groq Cloud)"
        elif WHISPER_AVAILABLE:
            job["whisper_status"] = "loading"
            _get_whisper_model()
            job["whisper_status"] = "ready"
        else:
            job["whisper_status"] = "unavailable"
    except Exception as exc:
        job["whisper_status"] = f"error: {exc}"

    try:
        job["chroma_status"] = "loading"
        _get_chroma_collection()
        job["chroma_status"] = "ready"
    except Exception as exc:
        job["chroma_status"] = f"error: {exc}"

    try:
        if groq_key:
            job["ollama_status"] = "ready (Groq Cloud)"
        else:
            job["ollama_status"] = "loading"
            client = ollama.Client(host=OLLAMA_HOST)
            client.generate(model=OLLAMA_MODEL, prompt="", keep_alive="10m")
            job["ollama_status"] = "ready"
    except Exception as exc:
        job["ollama_status"] = f"offline ({type(exc).__name__})"

    job["done"] = True


def _start_prewarm() -> str:
    """Spawn non-blocking pre-warm thread when starting an interview."""
    registry = _get_job_registry()
    job_id = f"warmup_{uuid.uuid4().hex[:8]}"
    registry[job_id] = {
        "done": False,
        "whisper_status": "pending",
        "chroma_status": "pending",
        "ollama_status": "pending",
    }
    t = threading.Thread(target=_prewarm_models_async, args=(job_id,), daemon=True)
    t.start()
    return job_id


def _run_turn_worker(
    job_id: str,
    wav_bytes: Optional[bytes],
    typed_answer: Optional[str],
    current_q: dict[str, Any],
    next_q: Optional[dict[str, Any]],
    next_index: int,
    hint_count: int,
    tts_backend: str,
    speech_rate: float,
    tts_accent: str,
    speak_score: bool,
    auto_advance: bool,
    last_indices_snapshot: dict[str, int],
) -> None:
    """
    Background worker for STT + voice command routing + RAG/Ollama evaluation + next TTS preload.
    Never accesses st.session_state directly; writes solely to the job dict.
    """
    registry = _get_job_registry()
    job = registry.get(job_id)
    if job is None:
        return

    tmp_path = None
    local_indices = dict(last_indices_snapshot)
    try:
        if wav_bytes is not None:
            groq_active = bool(get_groq_api_key())
            job["stage"] = "Transcribing speech via Groq Whisper..." if groq_active else "Transcribing your speech with faster-whisper..."
            tmp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            tmp_path = tmp_file.name
            tmp_file.write(wav_bytes)
            tmp_file.close()
            transcript = transcribe_file(tmp_path).strip()
        else:
            transcript = (typed_answer or "").strip()

        job["transcript"] = transcript

        if not transcript:
            retry_text = build_empty_retry_phrase(local_indices)
            job["outcome"] = "empty_retry"
            job["tts_payload"] = synthesize_speech(
                retry_text, backend=tts_backend, rate=speech_rate, accent=tts_accent
            )
            job["persona_indices"] = local_indices
            job["done"] = True
            return

        cmd = detect_voice_command(transcript)
        if cmd == "repeat":
            repeat_text = build_repeat_phrase(current_q["question"], local_indices)
            job["outcome"] = "repeat"
            job["tts_payload"] = synthesize_speech(
                repeat_text, backend=tts_backend, rate=speech_rate, accent=tts_accent
            )
            job["persona_indices"] = local_indices
            job["done"] = True
            return

        if cmd == "hint":
            hint_text = build_hint_phrase(
                current_q.get("expected_concepts", []),
                local_indices,
                hint_count=hint_count,
            )
            job["outcome"] = "hint"
            job["hint_text"] = hint_text
            job["tts_payload"] = synthesize_speech(
                hint_text, backend=tts_backend, rate=speech_rate, accent=tts_accent
            )
            job["persona_indices"] = local_indices
            job["done"] = True
            return

        if cmd == "skip":
            skip_ack = build_skip_phrase(local_indices)
            job["outcome"] = "skip"
            job["skip_ack"] = skip_ack
            if next_q is not None:
                next_prompt = build_question_prompt(
                    next_q["question"],
                    next_q.get("difficulty", "Medium"),
                    next_index,
                    local_indices,
                )
                combined = f"{skip_ack} {next_prompt}"
                job["next_tts_payload"] = synthesize_speech(
                    combined, backend=tts_backend, rate=speech_rate, accent=tts_accent
                )
            else:
                job["tts_payload"] = synthesize_speech(
                    skip_ack, backend=tts_backend, rate=speech_rate, accent=tts_accent
                )
            job["persona_indices"] = local_indices
            job["done"] = True
            return

        # Normal answer -> evaluate via evaluator.py (ChromaDB RAG + Groq/Ollama)
        groq_active = bool(get_groq_api_key())
        job["stage"] = "Evaluating answer with ChromaDB RAG + Groq AI Judge..." if groq_active else "Evaluating answer with ChromaDB RAG + qwen2.5:3b..."
        eval_result = evaluate_answer(current_q, transcript)
        spoken_fb = build_spoken_feedback(
            eval_result,
            speak_score=speak_score,
            last_indices=local_indices,
        )

        fb_tts = synthesize_speech(
            spoken_fb, backend=tts_backend, rate=speech_rate, accent=tts_accent
        )
        next_tts = None
        if auto_advance and next_q is not None:
            next_prompt = build_question_prompt(
                next_q["question"],
                next_q.get("difficulty", "Medium"),
                next_index,
                local_indices,
            )
            next_tts = synthesize_speech(
                next_prompt, backend=tts_backend, rate=speech_rate, accent=tts_accent
            )

        job["outcome"] = "evaluated"
        job["evaluation"] = eval_result
        job["tts_payload"] = fb_tts
        job["next_tts_payload"] = next_tts
        job["persona_indices"] = local_indices
        job["done"] = True

    except Exception as exc:
        job["outcome"] = "error"
        job["error"] = str(exc)
        job["done"] = True
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


# ── State & Utterance Helpers ────────────────────────────────────────────────

def _next_utterance_id(prefix: str) -> str:
    st.session_state.utterance_seq += 1
    return f"{prefix}_{st.session_state.utterance_seq}"


def _make_utterance(
    prefix: str,
    text: str,
    expect_listen: bool,
    kind: str,
    tts_payload: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Create an utterance dict for _live_interviewer using configured TTS backend + accent."""
    if tts_payload is None:
        tts_payload = synthesize_speech(
            text,
            backend=st.session_state.tts_backend,
            rate=st.session_state.speech_rate,
            accent=st.session_state.tts_accent,
        )
    if tts_payload.get("fallback_note"):
        st.session_state.tts_notice = tts_payload["fallback_note"]
    return {
        "id": _next_utterance_id(prefix),
        "text": tts_payload.get("text") or text,
        "audio_b64": tts_payload.get("audio_b64"),
        "audio_mime": tts_payload.get("mime_type"),
        "expect_listen": expect_listen,
        "kind": kind,
    }


def _append_skip_record(q: dict[str, Any]) -> None:
    """Append the standard skip record (exact schema compatibility)."""
    st.session_state.session_history.append(
        {
            "question": q["question"],
            "topic": q.get("topic", ""),
            "difficulty": q.get("difficulty", ""),
            "reference_answer": q.get("reference_answer", ""),
            "expected_concepts": q.get("expected_concepts", []),
            "user_answer": "[SKIPPED]",
            "status": "skipped",
            "score": 0,
            "feedback": "Question skipped by user.",
            "missing_concepts": q.get("expected_concepts", []),
        }
    )


def _enter_closing_or_complete() -> None:
    """Compute average score and enter CLOSING phase to speak wrap-up before summary."""
    history = st.session_state.session_history
    answered = [r for r in history if r["status"] == "answered"]
    total_answered = len(answered)
    avg_score = (
        round(sum(r["score"] for r in answered) / total_answered, 2)
        if total_answered
        else 0.0
    )

    closing_text = build_closing_speech(
        avg_score=avg_score,
        answered=total_answered,
        total=len(history),
        last_indices=st.session_state.persona_last_indices,
    )
    st.session_state.live_phase = "CLOSING"
    st.session_state.is_evaluated = False
    st.session_state.current_evaluation = None
    st.session_state.current_utterance = _make_utterance(
        "close",
        closing_text,
        expect_listen=False,
        kind="closing",
    )


def _advance_to_next_question(preloaded_tts: Optional[dict[str, Any]] = None) -> None:
    """Move to the next question or trigger CLOSING when all questions are finished."""
    questions = st.session_state.questions
    next_idx = st.session_state.current_index + 1
    st.session_state.is_evaluated = False
    st.session_state.current_evaluation = None
    st.session_state.current_transcript = ""
    st.session_state.question_timeout_count = 0
    st.session_state.hint_count = 0
    st.session_state.active_hint_text = None

    if next_idx >= len(questions):
        _enter_closing_or_complete()
        return

    st.session_state.current_index = next_idx
    q = questions[next_idx]
    st.session_state.live_phase = "ASKING"

    if preloaded_tts is not None:
        st.session_state.current_utterance = _make_utterance(
            f"ask_{next_idx}",
            preloaded_tts.get("text") or q["question"],
            expect_listen=True,
            kind="asking",
            tts_payload=preloaded_tts,
        )
    else:
        prompt_text = build_question_prompt(
            q["question"],
            q.get("difficulty", "Medium"),
            next_idx,
            st.session_state.persona_last_indices,
        )
        st.session_state.current_utterance = _make_utterance(
            f"ask_{next_idx}",
            prompt_text,
            expect_listen=True,
            kind="asking",
        )


def _apply_worker_result(job: dict[str, Any]) -> None:
    """Apply finished background worker output onto st.session_state (main thread only)."""
    questions = st.session_state.questions
    idx = st.session_state.current_index
    current_q = questions[idx]

    if job.get("persona_indices"):
        st.session_state.persona_last_indices.update(job["persona_indices"])

    transcript = job.get("transcript", "")
    if transcript:
        st.session_state.current_transcript = transcript

    outcome = job.get("outcome")

    if outcome == "empty_retry":
        st.session_state.live_phase = "ASKING"
        st.session_state.current_utterance = _make_utterance(
            f"retry_{idx}",
            job["tts_payload"]["text"],
            expect_listen=True,
            kind="asking",
            tts_payload=job["tts_payload"],
        )
        return

    if outcome == "repeat":
        st.session_state.live_phase = "ASKING"
        st.session_state.current_utterance = _make_utterance(
            f"repeat_{idx}",
            job["tts_payload"]["text"],
            expect_listen=True,
            kind="asking",
            tts_payload=job["tts_payload"],
        )
        return

    if outcome == "hint":
        st.session_state.hint_count += 1
        st.session_state.active_hint_text = job.get("hint_text")
        st.session_state.live_phase = "ASKING"
        st.session_state.current_utterance = _make_utterance(
            f"hint_{idx}",
            job["tts_payload"]["text"],
            expect_listen=True,
            kind="hint",
            tts_payload=job["tts_payload"],
        )
        return

    if outcome == "skip":
        _append_skip_record(current_q)
        next_tts = job.get("next_tts_payload")
        _advance_to_next_question(preloaded_tts=next_tts)
        return

    if outcome == "error":
        err_msg = job.get("error", "Unknown error")
        st.session_state.worker_error = f"Turn processing failed: {err_msg}"
        fallback_eval = {
            "score": 0.0,
            "feedback": f"Evaluation fallback: {err_msg}",
            "missing_concepts": current_q.get("expected_concepts", []),
        }
        st.session_state.current_evaluation = fallback_eval
        st.session_state.session_history.append(
            {
                "question": current_q["question"],
                "topic": current_q.get("topic", ""),
                "difficulty": current_q.get("difficulty", ""),
                "reference_answer": current_q.get("reference_answer", ""),
                "expected_concepts": current_q.get("expected_concepts", []),
                "user_answer": transcript or "[ERROR]",
                "status": "answered",
                "score": fallback_eval["score"],
                "feedback": fallback_eval["feedback"],
                "missing_concepts": fallback_eval["missing_concepts"],
            }
        )
        st.session_state.is_evaluated = True
        st.session_state.live_phase = "FEEDBACK"
        st.session_state.current_utterance = _make_utterance(
            f"fb_{idx}",
            "Sorry, I hit a snag evaluating that answer. You can review the details on screen.",
            expect_listen=False,
            kind="feedback",
        )
        return

    eval_res = job["evaluation"]
    st.session_state.current_evaluation = eval_res
    st.session_state.session_history.append(
        {
            "question": current_q["question"],
            "topic": current_q.get("topic", ""),
            "difficulty": current_q.get("difficulty", ""),
            "reference_answer": current_q.get("reference_answer", ""),
            "expected_concepts": current_q.get("expected_concepts", []),
            "user_answer": transcript,
            "status": "answered",
            "score": eval_res["score"],
            "feedback": eval_res["feedback"],
            "missing_concepts": eval_res["missing_concepts"],
        }
    )
    st.session_state.is_evaluated = True
    st.session_state.live_phase = "FEEDBACK"
    st.session_state.next_utterance_preload = job.get("next_tts_payload")
    st.session_state.current_utterance = _make_utterance(
        f"fb_{idx}",
        job["tts_payload"]["text"],
        expect_listen=False,
        kind="feedback",
        tts_payload=job["tts_payload"],
    )


def _launch_turn_worker(
    wav_bytes: Optional[bytes] = None,
    typed_answer: Optional[str] = None,
) -> None:
    """Start a background worker thread for STT + voice command check + evaluation."""
    questions = st.session_state.questions
    idx = st.session_state.current_index
    current_q = questions[idx]
    next_q = questions[idx + 1] if (idx + 1) < len(questions) else None

    job_id = f"turn_{idx}_{uuid.uuid4().hex[:8]}"
    registry = _get_job_registry()
    registry[job_id] = {
        "done": False,
        "stage": "Checking response..." if typed_answer is not None else "Transcribing your speech with faster-whisper...",
    }

    st.session_state.active_job_id = job_id
    st.session_state.live_phase = "THINKING"
    st.session_state.worker_error = None

    thread = threading.Thread(
        target=_run_turn_worker,
        args=(
            job_id,
            wav_bytes,
            typed_answer,
            current_q,
            next_q,
            idx + 1,
            st.session_state.hint_count,
            st.session_state.tts_backend,
            st.session_state.speech_rate,
            st.session_state.tts_accent,
            st.session_state.speak_score,
            st.session_state.auto_advance,
            dict(st.session_state.persona_last_indices),
        ),
        daemon=True,
    )
    thread.start()


# ══════════════════════════════════════════════════════════════════════════════
# 1. PAGE CONFIGURATION, THEME CSS & STUDIO HEADER
# ══════════════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="Domain Specific AI Q&A System",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(STUDIO_CSS, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# 2. SESSION STATE INITIALIZATION
# ══════════════════════════════════════════════════════════════════════════════

_defaults: dict[str, Any] = {
    "session_id": "",
    "interview_active": False,
    "interview_completed": False,
    "interview_paused": False,
    "live_phase": "IDLE",
    "questions": [],
    "current_index": 0,
    "is_evaluated": False,
    "current_evaluation": None,
    "current_transcript": "",
    "session_history": [],
    "selected_topic": VALID_TOPICS[0],
    "selected_difficulty": "All",
    "last_event_id": None,
    "utterance_seq": 0,
    "current_utterance": None,
    "next_utterance_preload": None,
    "question_timeout_count": 0,
    "hint_count": 0,
    "active_hint_text": None,
    "persona_last_indices": {},
    "mic_permission_error": None,
    "use_text_fallback": False,
    "active_job_id": None,
    "warmup_job_id": None,
    "worker_error": None,
    "tts_backend": BACKEND_BROWSER,
    "tts_accent": ACCENT_INDIA,
    "speech_rate": 1.0,
    "speak_score": False,
    "auto_advance": True,
    "tts_notice": None,
}

for key, val in _defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val


# ══════════════════════════════════════════════════════════════════════════════
# 3. SIDEBAR — INTERVIEW SETUP & LIVE VOICE SETTINGS
# ══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.header("Interview Setup")

    topic = st.selectbox(
        "Select Topic",
        options=VALID_TOPICS,
        key="sidebar_topic",
    )

    difficulty = st.selectbox(
        "Select Difficulty",
        options=["All", "Easy", "Medium", "Hard"],
        index=0,
        key="sidebar_difficulty",
    )

    diff_for_backend = None if difficulty == "All" else difficulty
    available_count = get_question_count(topic, diff_for_backend)
    max_q = max(available_count, 1)

    num_questions = st.slider(
        "Number of Questions",
        min_value=1,
        max_value=max_q,
        value=min(5, max_q),
        step=1,
        key="sidebar_count",
    )
    st.caption(f"Available questions: **{available_count}**")

    if st.button("Start / Reset Interview", type="primary", use_container_width=True):
        try:
            loaded = get_questions(topic, diff_for_backend, shuffle=True)
            chosen_questions = loaded[:num_questions]
        except Exception as e:
            st.error(f"Failed to load questions: {e}")
            st.stop()

        for k in list(st.session_state.keys()):
            if k.startswith(("typed_fallback_", "live_interviewer_")):
                del st.session_state[k]

        st.session_state.session_id = uuid.uuid4().hex[:8]
        st.session_state.questions = chosen_questions
        st.session_state.current_index = 0
        st.session_state.is_evaluated = False
        st.session_state.current_evaluation = None
        st.session_state.current_transcript = ""
        st.session_state.session_history = []
        st.session_state.interview_active = True
        st.session_state.interview_completed = False
        st.session_state.interview_paused = False
        st.session_state.selected_topic = topic
        st.session_state.selected_difficulty = difficulty
        st.session_state.last_event_id = None
        st.session_state.question_timeout_count = 0
        st.session_state.hint_count = 0
        st.session_state.active_hint_text = None
        st.session_state.mic_permission_error = None
        st.session_state.active_job_id = None
        st.session_state.worker_error = None
        st.session_state.tts_notice = None
        st.session_state.persona_last_indices = {}

        st.session_state.warmup_job_id = _start_prewarm()

        greeting_text = build_greeting(topic, st.session_state.persona_last_indices)
        first_q = chosen_questions[0]
        first_q_prompt = build_question_prompt(
            first_q["question"],
            first_q.get("difficulty", "Medium"),
            0,
            st.session_state.persona_last_indices,
        )

        st.session_state.live_phase = "GREETING"
        st.session_state.current_utterance = _make_utterance(
            "greet",
            greeting_text,
            expect_listen=False,
            kind="greeting",
        )
        st.session_state.next_utterance_preload = synthesize_speech(
            first_q_prompt,
            backend=st.session_state.tts_backend,
            rate=st.session_state.speech_rate,
            accent=st.session_state.tts_accent,
        )
        st.rerun()

    st.divider()
    st.subheader("Live Voice Settings")

    selected_accent = st.selectbox(
        "Interviewer Accent",
        options=TTS_ACCENTS,
        index=TTS_ACCENTS.index(st.session_state.tts_accent)
        if st.session_state.tts_accent in TTS_ACCENTS
        else 0,
        key="sidebar_tts_accent",
    )
    st.session_state.tts_accent = selected_accent

    backend_status = get_backend_status(accent=selected_accent)
    selected_backend = st.selectbox(
        "Voice Backend (TTS)",
        options=TTS_BACKENDS,
        index=TTS_BACKENDS.index(st.session_state.tts_backend)
        if st.session_state.tts_backend in TTS_BACKENDS
        else 0,
        key="sidebar_tts_backend",
    )
    st.session_state.tts_backend = selected_backend
    status_info = backend_status.get(selected_backend, {})
    if status_info.get("available"):
        st.caption(f"✓ {status_info.get('reason', 'Ready')}")
    else:
        st.caption(f"⚠ {status_info.get('reason', 'Unavailable')} (auto-fallback active)")

    st.session_state.speech_rate = st.slider(
        "Speaking Rate",
        min_value=0.75,
        max_value=1.40,
        value=float(st.session_state.speech_rate),
        step=0.05,
        key="sidebar_speech_rate",
    )

    st.session_state.auto_advance = st.toggle(
        "Auto-advance",
        value=bool(st.session_state.auto_advance),
        help="Automatically advance to the next question after spoken feedback finishes.",
        key="sidebar_auto_advance",
    )

    st.session_state.speak_score = st.toggle(
        "Speak score",
        value=bool(st.session_state.speak_score),
        help="Speak the numeric score aloud during feedback (default OFF).",
        key="sidebar_speak_score",
    )

    fallback_toggle = st.toggle(
        "Type Answer (Fallback)",
        value=bool(st.session_state.use_text_fallback),
        help="Use typed answers instead of browser microphone.",
        key="sidebar_text_fallback",
    )
    st.session_state.use_text_fallback = fallback_toggle

    st.divider()
    groq_active = bool(get_groq_api_key())
    tech_stack = "ChromaDB · Groq Cloud (`qwen3.8-27b` + Whisper Turbo)" if groq_active else "ChromaDB · Ollama (`qwen2.5:3b`) · faster-whisper"
    st.markdown(f"**Tech Stack:** {tech_stack}")
    if groq_active or WHISPER_AVAILABLE:
        st.success("Speech-to-text: Available ✓")
    else:
        st.warning("Speech-to-text: Unavailable")


# ── Top Studio Header Banner ─────────────────────────────────────────────────
if st.session_state.interview_active:
    q_pill = (
        f"Question {st.session_state.current_index + 1} / {len(st.session_state.questions)}"
        if st.session_state.live_phase not in ("GREETING", "CLOSING")
        else st.session_state.live_phase.title()
    )
    pills_html = (
        f"<span class='studio-pill'>📌 {html.escape(st.session_state.selected_topic)}</span>"
        f"<span class='studio-pill'>🎯 {html.escape(st.session_state.selected_difficulty)}</span>"
        f"<span class='studio-pill'>📊 {html.escape(q_pill)}</span>"
        f"<span class='studio-pill'>🗣️ {html.escape(get_bcp47_lang(st.session_state.tts_accent))}</span>"
    )
    kicker_text = "LIVE VOICE INTERVIEW STUDIO"
elif st.session_state.interview_completed:
    pills_html = (
        f"<span class='studio-pill'>📌 {html.escape(st.session_state.selected_topic)}</span>"
        f"<span class='studio-pill'>✅ Completed</span>"
    )
    kicker_text = "INTERVIEW PERFORMANCE REPORT"
else:
    pills_html = (
        f"<span class='studio-pill'>📌 {html.escape(topic)}</span>"
        f"<span class='studio-pill'>🎯 {html.escape(difficulty)} · {num_questions} Qs</span>"
        f"<span class='studio-pill'>🗣️ {html.escape(get_bcp47_lang(selected_accent))}</span>"
    )
    kicker_text = "AI TECHNICAL INTERVIEW STUDIO"

st.markdown(
    f"""
    <div class="studio-banner">
      <div>
        <div class="studio-kicker">{kicker_text}</div>
        <h1 class="studio-title">Domain Specific AI Q&amp;A System</h1>
      </div>
      <div class="studio-pills">{pills_html}</div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ══════════════════════════════════════════════════════════════════════════════
# 4. MAIN AREA — INTERVIEW LOBBY (IDLE / WELCOME STATE)
# ══════════════════════════════════════════════════════════════════════════════

if not st.session_state.interview_active and not st.session_state.interview_completed:
    st.markdown(
        f"""
        <div class="lavender-card">
          <h3 style="margin:0 0 8px 0; color:#2E1065;">Welcome to Your Live Voice Interview Room 👋</h3>
          <p style="margin:0; font-size:15px; color:#4B426B; line-height:1.55;">
            Configure your <b>Topic</b>, <b>Difficulty</b>, <b>Accent</b>, and <b>Number of Questions</b> in the sidebar,
            then click <b>Start / Reset Interview</b> once — the interviewer will greet you, ask questions aloud,
            listen automatically, and evaluate your answers in real time.
          </p>
        </div>
        <div class="feature-grid">
          <div class="feature-box">
            <h4>🎙️ Hands-Free Turn Taking</h4>
            <p>Your browser mic opens automatically after each question and submits after a <b>2.5s</b> pause. Speak anytime while the interviewer talks to interrupt naturally.</p>
          </div>
          <div class="feature-box">
            <h4>💡 Smart Voice Commands</h4>
            <p>Even mid-answer, ask <i>"Can you give me a hint?"</i>, <i>"Repeat the question"</i>, or <i>"Skip"</i> before scoring runs.</p>
          </div>
          <div class="feature-box">
            <h4>🧠 Local RAG + LLM Judge</h4>
            <p>Every answer is transcribed offline via <b>faster-whisper</b> and graded against <b>ChromaDB</b> domain docs using local <b>Ollama (qwen2.5:3b)</b>.</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()


# ══════════════════════════════════════════════════════════════════════════════
# 5. ACTIVE INTERVIEW STUDIO (TWO-PANEL ROOM)
# ══════════════════════════════════════════════════════════════════════════════

if st.session_state.interview_active and not st.session_state.interview_completed:
    questions = st.session_state.questions
    idx = st.session_state.current_index
    total = len(questions)
    current_q = questions[idx]

    # Top progress bar + room action buttons
    col_prog, col_pause, col_end = st.columns([4.6, 1.2, 1.2])
    with col_prog:
        progress_val = 1.0 if st.session_state.live_phase == "CLOSING" else ((idx + 1) / total)
        st.progress(progress_val)
    with col_pause:
        if st.session_state.interview_paused:
            if st.button("▶ Resume Interview", use_container_width=True):
                st.session_state.interview_paused = False
                if st.session_state.is_evaluated:
                    st.session_state.live_phase = "FEEDBACK"
                    fb_text = build_spoken_feedback(
                        st.session_state.current_evaluation,
                        speak_score=st.session_state.speak_score,
                        last_indices=st.session_state.persona_last_indices,
                    )
                    st.session_state.current_utterance = _make_utterance(
                        f"resume_fb_{idx}",
                        fb_text,
                        expect_listen=False,
                        kind="feedback",
                    )
                else:
                    st.session_state.live_phase = "ASKING"
                    st.session_state.current_utterance = _make_utterance(
                        f"resume_ask_{idx}",
                        build_repeat_phrase(current_q["question"], st.session_state.persona_last_indices),
                        expect_listen=True,
                        kind="asking",
                    )
                st.rerun()
        else:
            if st.button("⏸ Pause Interview", use_container_width=True):
                st.session_state.interview_paused = True
                st.rerun()
    with col_end:
        if st.button("⏹ End Interview", use_container_width=True):
            st.session_state.interview_paused = False
            st.session_state.active_job_id = None
            st.session_state.live_phase = "ENDED"
            st.session_state.interview_completed = True
            st.session_state.interview_active = False
            st.rerun()

    # Warmup / status notices
    warmup_id = st.session_state.warmup_job_id
    if warmup_id:
        wjob = _get_job_registry().get(warmup_id)
        if wjob and not wjob.get("done"):
            st.caption(
                f"Initializing models — Whisper: `{wjob.get('whisper_status')}` · "
                f"ChromaDB: `{wjob.get('chroma_status')}` · LLM Judge: `{wjob.get('ollama_status')}`"
            )

    if st.session_state.tts_notice:
        st.info(st.session_state.tts_notice)
    if st.session_state.mic_permission_error:
        st.warning(
            f"**Microphone unavailable:** {st.session_state.mic_permission_error}. "
            "**Type Answer (Fallback)** has been enabled on the right panel."
        )
    if st.session_state.worker_error:
        st.error(st.session_state.worker_error)

    # ── Two-Panel Studio Stage ───────────────────────────────────────────────
    col_stage, col_desk = st.columns([1.1, 1.0], gap="large")

    with col_stage:
        active_phase = "PAUSED" if st.session_state.interview_paused else st.session_state.live_phase
        utt = st.session_state.current_utterance or {}
        mic_enabled_now = (
            WHISPER_AVAILABLE
            and not st.session_state.use_text_fallback
            and not st.session_state.mic_permission_error
        )

        comp_stage = ""
        if active_phase == "THINKING" and st.session_state.active_job_id:
            active_job = _get_job_registry().get(st.session_state.active_job_id) or {}
            comp_stage = active_job.get("stage", "Transcribing and evaluating...")

        comp_event = _live_interviewer(
            session_id=st.session_state.session_id,
            phase=active_phase,
            utterance_id=utt.get("id", ""),
            utterance_text=utt.get("text", ""),
            utterance_audio_b64=utt.get("audio_b64"),
            utterance_audio_mime=utt.get("audio_mime"),
            expect_listen_after=bool(utt.get("expect_listen", False)),
            barge_in_enabled=True,
            speech_rate=float(st.session_state.speech_rate),
            speech_lang=get_bcp47_lang(st.session_state.tts_accent),
            post_speech_silence=POST_SPEECH_SILENCE_SECONDS,
            initial_silence_timeout=INITIAL_SILENCE_TIMEOUT_SECONDS,
            max_answer_seconds=MAX_ANSWER_SECONDS,
            speech_rms_threshold=SPEECH_RMS_THRESHOLD,
            barge_in_rms_threshold=BARGE_IN_RMS_THRESHOLD,
            barge_in_hold_ms=BARGE_IN_HOLD_MS,
            speech_grace_ms=SPEECH_GRACE_MS,
            question_index=idx,
            filler_pool=get_filler_pool(),
            server_transcript=st.session_state.current_transcript,
            mic_enabled=mic_enabled_now,
            thinking_detail=comp_stage,
            key="live_interviewer_room",
        )

    with col_desk:
        if st.session_state.live_phase == "GREETING":
            st.markdown(
                """
                <div class="question-card">
                  <div class="q-meta-row">
                    <span class="q-tag">Opening Greeting</span>
                  </div>
                  <p class="q-text">Settling in — your first question will appear right after the greeting.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        elif st.session_state.live_phase == "CLOSING":
            st.markdown(
                """
                <div class="question-card">
                  <div class="q-meta-row">
                    <span class="q-tag">Session Wrap-Up</span>
                  </div>
                  <p class="q-text">Wrapping up your interview feedback and preparing your performance summary...</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Show Summary Now", type="primary"):
                st.session_state.live_phase = "ENDED"
                st.session_state.interview_completed = True
                st.session_state.interview_active = False
                st.rerun()
        else:
            diff_label = current_q.get("difficulty", "Medium")
            diff_cls = f"diff-{diff_label.lower()}" if diff_label in ("Easy", "Medium", "Hard") else "diff-medium"
            hint_block = (
                f"<div class='hint-box'>💡 <b>Hint ({st.session_state.hint_count}):</b> {html.escape(st.session_state.active_hint_text)}</div>"
                if st.session_state.active_hint_text
                else ""
            )
            st.markdown(
                f"""
                <div class="question-card">
                  <div class="q-meta-row">
                    <span class="q-tag">Question {idx + 1} of {total} · {html.escape(current_q.get('topic', ''))}</span>
                    <span class="diff-badge {diff_cls}">{html.escape(diff_label)}</span>
                  </div>
                  <p class="q-text">{html.escape(current_q['question'])}</p>
                  {hint_block}
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Non-blocking background poller during THINKING
        if st.session_state.live_phase == "THINKING" and st.session_state.active_job_id:

            @st.fragment(run_every=0.35)
            def _poll_turn_job() -> None:
                job_id = st.session_state.active_job_id
                if not job_id:
                    return
                registry = _get_job_registry()
                job = registry.get(job_id)
                if job is None:
                    return
                if not job.get("done"):
                    st.info(f"⏳ {job.get('stage', 'Processing...')}")
                    return
                registry.pop(job_id, None)
                st.session_state.active_job_id = None
                _apply_worker_result(job)
                st.rerun(scope="app")

            _poll_turn_job()

        # Typed Answer Fallback (when mic denied or fallback toggled ON)
        if (
            (st.session_state.use_text_fallback or not WHISPER_AVAILABLE)
            and st.session_state.live_phase == "ASKING"
            and not st.session_state.is_evaluated
            and not st.session_state.interview_paused
        ):
            typed_val = st.text_area(
                "Type Your Answer (Fallback Mode)",
                placeholder="Type your answer here, or type 'repeat', 'give me a hint', or 'skip'...",
                height=155,
                key=f"typed_fallback_{idx}",
            )
            col_sub, col_hint, col_sk = st.columns(3)
            with col_sub:
                if st.button("Submit Answer", type="primary", use_container_width=True):
                    cleaned = (typed_val or "").strip()
                    if not cleaned:
                        st.warning("Please type an answer before submitting, or click **Skip**.")
                    else:
                        _launch_turn_worker(typed_answer=cleaned)
                        st.rerun()
            with col_hint:
                if st.button("Give Hint", use_container_width=True):
                    hint_txt = build_hint_phrase(
                        current_q.get("expected_concepts", []),
                        st.session_state.persona_last_indices,
                        hint_count=st.session_state.hint_count,
                    )
                    st.session_state.hint_count += 1
                    st.session_state.active_hint_text = hint_txt
                    st.session_state.current_utterance = _make_utterance(
                        f"hint_btn_{idx}",
                        hint_txt,
                        expect_listen=True,
                        kind="hint",
                    )
                    st.rerun()
            with col_sk:
                if st.button("Skip", type="secondary", use_container_width=True):
                    _append_skip_record(current_q)
                    _advance_to_next_question()
                    st.rerun()

        # Evaluation Card (FEEDBACK phase)
        if st.session_state.is_evaluated and st.session_state.current_evaluation:
            eval_res = st.session_state.current_evaluation
            missing = eval_res.get("missing_concepts", [])
            chips_html = (
                "<div class='concept-chips'>"
                + "".join(f"<span class='concept-chip'>{html.escape(str(c))}</span>" for c in missing)
                + "</div>"
                if missing
                else "<div class='concept-ok'>✓ Covered all expected concepts!</div>"
            )
            st.markdown(
                f"""
                <div class="eval-card">
                  <div class="eval-header">
                    <span style="font-weight:700; color:#4C1D95;">Answer Evaluation</span>
                    <span class="score-pill">{eval_res['score']} / 10</span>
                  </div>
                  <p style="margin:0 0 10px 0; font-size:14px; color:#2E264D; line-height:1.55;">
                    {html.escape(eval_res['feedback'])}
                  </p>
                  <div style="font-size:12px; font-weight:700; color:#6B5E99; text-transform:uppercase; letter-spacing:0.04em;">
                    Missing Concepts
                  </div>
                  {chips_html}
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.expander("View Reference Answer", expanded=False):
                st.markdown(current_q.get("reference_answer", "N/A"))

            is_last = idx + 1 >= total
            next_label = "Finish Interview" if is_last else "Next Question"

            if not st.session_state.auto_advance or st.session_state.use_text_fallback:
                if st.button(next_label, type="primary", use_container_width=True):
                    preloaded = st.session_state.next_utterance_preload
                    st.session_state.next_utterance_preload = None
                    _advance_to_next_question(preloaded_tts=preloaded)
                    st.rerun()

    # ── Handle Incoming Events From JS State Machine (Duplicate Guarded) ─────
    if isinstance(comp_event, dict) and not st.session_state.interview_paused:
        ev_id = comp_event.get("event_id")
        ev_type = comp_event.get("event")

        if ev_id and ev_id != st.session_state.last_event_id:
            st.session_state.last_event_id = ev_id

            if ev_type == "mic_error":
                st.session_state.mic_permission_error = comp_event.get(
                    "error", "Microphone access was denied."
                )
                st.session_state.use_text_fallback = True
                st.rerun()

            elif ev_type == "utterance_done":
                done_phase = comp_event.get("phase")
                if done_phase == "GREETING" and st.session_state.live_phase == "GREETING":
                    st.session_state.live_phase = "ASKING"
                    preloaded_q1 = st.session_state.next_utterance_preload
                    st.session_state.next_utterance_preload = None
                    if preloaded_q1 is not None:
                        st.session_state.current_utterance = _make_utterance(
                            "ask_0",
                            preloaded_q1.get("text") or current_q["question"],
                            expect_listen=True,
                            kind="asking",
                            tts_payload=preloaded_q1,
                        )
                    else:
                        prompt_text = build_question_prompt(
                            current_q["question"],
                            current_q.get("difficulty", "Medium"),
                            0,
                            st.session_state.persona_last_indices,
                        )
                        st.session_state.current_utterance = _make_utterance(
                            "ask_0",
                            prompt_text,
                            expect_listen=True,
                            kind="asking",
                        )
                    st.rerun()

                elif done_phase == "FEEDBACK" and st.session_state.live_phase == "FEEDBACK":
                    if st.session_state.auto_advance:
                        preloaded = st.session_state.next_utterance_preload
                        st.session_state.next_utterance_preload = None
                        _advance_to_next_question(preloaded_tts=preloaded)
                        st.rerun()

                elif done_phase == "CLOSING" and st.session_state.live_phase == "CLOSING":
                    st.session_state.live_phase = "ENDED"
                    st.session_state.interview_completed = True
                    st.session_state.interview_active = False
                    st.rerun()

            elif ev_type == "silence_timeout" and st.session_state.live_phase == "ASKING":
                if st.session_state.question_timeout_count == 0:
                    st.session_state.question_timeout_count = 1
                    prompt = build_timeout_prompt(
                        is_second_timeout=False,
                        last_indices=st.session_state.persona_last_indices,
                    )
                    st.session_state.current_utterance = _make_utterance(
                        f"timeout1_{idx}",
                        prompt,
                        expect_listen=True,
                        kind="timeout",
                    )
                    st.rerun()
                else:
                    skip_prompt = build_timeout_prompt(
                        is_second_timeout=True,
                        last_indices=st.session_state.persona_last_indices,
                    )
                    _append_skip_record(current_q)
                    next_idx = idx + 1
                    if next_idx >= total:
                        _enter_closing_or_complete()
                    else:
                        next_q = questions[next_idx]
                        next_prompt = build_question_prompt(
                            next_q["question"],
                            next_q.get("difficulty", "Medium"),
                            next_idx,
                            st.session_state.persona_last_indices,
                        )
                        combined = f"{skip_prompt} {next_prompt}"
                        pre_tts = synthesize_speech(
                            combined,
                            backend=st.session_state.tts_backend,
                            rate=st.session_state.speech_rate,
                            accent=st.session_state.tts_accent,
                        )
                        _advance_to_next_question(preloaded_tts=pre_tts)
                    st.rerun()

            elif ev_type == "answer_audio" and not st.session_state.is_evaluated:
                wav_b64 = comp_event.get("wav_base64")
                if wav_b64:
                    wav_bytes = base64.b64decode(wav_b64)
                    _launch_turn_worker(wav_bytes=wav_bytes)
                    st.rerun()

    st.stop()


# ══════════════════════════════════════════════════════════════════════════════
# 6. SESSION SUMMARY & JSON EXPORT (Preserved Format + Lavender Polish)
# ══════════════════════════════════════════════════════════════════════════════

if st.session_state.interview_completed:
    history = st.session_state.session_history

    answered = [r for r in history if r["status"] == "answered"]
    skipped = [r for r in history if r["status"] == "skipped"]
    total_answered = len(answered)
    total_skipped = len(skipped)
    avg_score = (
        round(sum(r["score"] for r in answered) / total_answered, 2)
        if total_answered
        else 0.0
    )

    standing = "Strong" if avg_score >= 7.0 else ("Solid" if avg_score >= 4.0 else "Needs Review")
    if total_answered == 0:
        standing = "No Answers"

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Average Score", f"{avg_score} / 10")
    col2.metric("Answered", str(total_answered))
    col3.metric("Skipped", str(total_skipped))
    col4.metric("Standing", standing)

    st.markdown("<br>", unsafe_allow_html=True)

    for i, record in enumerate(history, 1):
        status_icon = "✅" if record["status"] == "answered" else "⏭️"
        with st.expander(
            f"{status_icon} Q{i}: {record['question'][:85]}... "
            f"— Score: {record['score']}/10"
        ):
            st.markdown(
                f"**Topic:** {record['topic']}  |  "
                f"**Difficulty:** {record['difficulty']}  |  "
                f"**Status:** {record['status'].capitalize()}"
            )
            st.markdown(f"**Your Answer:** {record['user_answer']}")
            st.markdown(f"**Feedback:** {record['feedback']}")
            if record.get("missing_concepts"):
                st.markdown(
                    "**Missing Concepts:** "
                    + ", ".join(record["missing_concepts"])
                )
            st.markdown(f"**Reference Answer:** {record['reference_answer']}")

    st.divider()

    session_data = {
        "topic": st.session_state.selected_topic,
        "difficulty": st.session_state.selected_difficulty,
        "total_questions": len(history),
        "answered": total_answered,
        "skipped": total_skipped,
        "average_score": avg_score,
        "session_start": datetime.now().isoformat(),
        "records": history,
    }
    session_json = json.dumps(session_data, indent=2, ensure_ascii=False)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_topic = st.session_state.selected_topic.replace(" ", "_").replace("&", "and")
    filename = f"session_{safe_topic}_{timestamp}.json"

    col_save, col_download = st.columns(2)

    with col_save:
        if st.button("Save Session to File", type="primary", use_container_width=True):
            save_path = SESSIONS_DIR / filename
            save_path.write_text(session_json, encoding="utf-8")
            st.success(f"Session saved to `sessions/{filename}`")

    with col_download:
        st.download_button(
            label="Download Session JSON",
            data=session_json,
            file_name=filename,
            mime="application/json",
            use_container_width=True,
        )
