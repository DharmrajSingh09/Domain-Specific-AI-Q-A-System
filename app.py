"""
Phase 5 — Streamlit Frontend: Domain Specific AI Q&A System
============================================================
Production-ready web UI for the AI Interview Agent.
Integrates question_bank, speech_to_text, and evaluator modules.

Usage:
    streamlit run app.py
"""

import base64
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False

try:
    import pythoncom
except ImportError:
    pythoncom = None
# ── Fix Windows console encoding ─────────────────────────────────────────────
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# ── Backend imports ──────────────────────────────────────────────────────────
from scripts.question_bank import (
    VALID_TOPICS,
    VALID_DIFFICULTIES,
    get_questions,
    get_question_count,
)
from scripts.speech_to_text import WHISPER_AVAILABLE, transcribe_file
from scripts.evaluator import evaluate_answer

# ── Project paths ────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent
SESSIONS_DIR = PROJECT_ROOT / "sessions"
SESSIONS_DIR.mkdir(exist_ok=True)

_auto_recorder = components.declare_component(
    "auto_recorder",
    path=str(PROJECT_ROOT / "components" / "auto_recorder"),
)


# ── Text-to-Speech Helper ────────────────────────────────────────────────────

def _synthesize_question_audio(text: str) -> tuple[bytes | None, str | None]:
    """Convert question text to WAV bytes using offline pyttsx3. Returns (bytes, error_msg)."""
    if not TTS_AVAILABLE or not text.strip():
        return None, None
    tmp_path = None
    com_initialized = False
    try:
        if pythoncom is not None:
            pythoncom.CoInitialize()
            com_initialized = True

        tmp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_path = tmp_file.name
        tmp_file.close()

        engine = pyttsx3.init()
        engine.save_to_file(text, tmp_path)
        engine.runAndWait()
        engine.stop()

        audio_bytes = Path(tmp_path).read_bytes()
        return (audio_bytes if audio_bytes else None), None
    except Exception as e:
        return None, str(e)
    finally:
        if com_initialized and pythoncom is not None:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


# ══════════════════════════════════════════════════════════════════════════════
# 1. PAGE CONFIGURATION & HEADER
# ══════════════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="Domain Specific AI Q&A System",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    "<h1 style='text-align: center;'>Domain Specific AI Q&A System</h1>",
    unsafe_allow_html=True,
)
st.divider()


# ══════════════════════════════════════════════════════════════════════════════
# 2. SESSION STATE INITIALIZATION
# ══════════════════════════════════════════════════════════════════════════════

_defaults = {
    "interview_active": False,
    "interview_completed": False,
    "questions": [],
    "current_index": 0,
    "is_evaluated": False,
    "current_evaluation": None,
    "transcribed_text": "",
    "last_audio_bytes": None,
    "last_spoken_index": -1,
    "question_audio_bytes": None,
    "question_audio_error": None,
    "session_history": [],
    "selected_topic": VALID_TOPICS[0],
    "selected_difficulty": "All",
}

for key, val in _defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val


# ══════════════════════════════════════════════════════════════════════════════
# 3. SIDEBAR — INTERVIEW SETUP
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

    # Map "All" → None for backend calls
    diff_for_backend = None if difficulty == "All" else difficulty

    # Dynamic max based on available questions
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
            st.session_state.questions = loaded[:num_questions]
        except Exception as e:
            st.error(f"Failed to load questions: {e}")
            st.stop()

        for k in list(st.session_state.keys()):
            if k.startswith(("speech_text_", "text_answer_", "audio_input_", "input_mode_")):
                del st.session_state[k]

        st.session_state.current_index = 0
        st.session_state.is_evaluated = False
        st.session_state.current_evaluation = None
        st.session_state.transcribed_text = ""
        st.session_state.last_audio_bytes = None
        st.session_state.last_spoken_index = -1
        st.session_state.question_audio_bytes = None
        st.session_state.question_audio_error = None
        st.session_state.session_history = []
        st.session_state.interview_active = True
        st.session_state.interview_completed = False
        st.session_state.selected_topic = topic
        st.session_state.selected_difficulty = difficulty
        st.rerun()

    st.divider()
    st.markdown(
        "**Tech Stack:** ChromaDB · Ollama (`qwen2.5:3b`) · faster-whisper"
    )
    if WHISPER_AVAILABLE:
        st.success("Speech-to-text: Available ✓")
    else:
        st.warning("Speech-to-text: Unavailable (faster-whisper not installed)")


# ══════════════════════════════════════════════════════════════════════════════
# 4. MAIN AREA — IDLE / WELCOME STATE
# ══════════════════════════════════════════════════════════════════════════════

if not st.session_state.interview_active and not st.session_state.interview_completed:
    st.markdown("### Welcome! 👋")
    st.info(
        "Select a **topic**, **difficulty**, and **number of questions** in the sidebar, "
        "then click **Start / Reset Interview** to begin."
    )
    st.markdown(
        "This system evaluates your answers using a RAG pipeline backed by "
        "ChromaDB and a local Ollama LLM (`qwen2.5:3b`). "
        "You can type your answers or speak them using your browser microphone."
    )
    st.stop()


# ══════════════════════════════════════════════════════════════════════════════
# 5–7. ACTIVE INTERVIEW
# ══════════════════════════════════════════════════════════════════════════════

if st.session_state.interview_active and not st.session_state.interview_completed:
    questions = st.session_state.questions
    idx = st.session_state.current_index
    total = len(questions)
    current_q = questions[idx]

    # ── 5. Progress Bar & Question Card ──────────────────────────────────────
    col_progress, col_badge = st.columns([4, 1])
    with col_progress:
        st.markdown(f"**Question {idx + 1} of {total}**")
    with col_badge:
        diff_label = current_q.get("difficulty", "Medium")
        badge_colors = {"Easy": "🟢", "Medium": "🟡", "Hard": "🔴"}
        st.markdown(f"{badge_colors.get(diff_label, '⚪')} **{diff_label}**")

    st.progress((idx + 1) / total)

    with st.container(border=True):
        st.subheader(current_q["question"])

    # Read question out loud once when it first appears (keep player mounted across reruns)
    if not st.session_state.is_evaluated:
        should_autoplay = st.session_state.last_spoken_index != idx
        if should_autoplay:
            audio_bytes, tts_err = _synthesize_question_audio(current_q["question"])
            st.session_state.question_audio_bytes = audio_bytes
            st.session_state.question_audio_error = tts_err
            st.session_state.last_spoken_index = idx

        if st.session_state.question_audio_bytes:
            st.audio(
                st.session_state.question_audio_bytes,
                format="audio/wav",
                autoplay=should_autoplay,
            )
        elif st.session_state.question_audio_error:
            st.warning(f"Question audio unavailable: {st.session_state.question_audio_error}")

    # ── 6. Dual-Mode Answer Input (before evaluation) ────────────────────────
    if not st.session_state.is_evaluated:
        input_mode = st.radio(
            "Choose Answer Input Mode",
            options=["Type Answer", "Speak Answer"],
            horizontal=True,
            key=f"input_mode_{idx}",
        )

        final_answer = ""

        if input_mode == "Type Answer":
            final_answer = st.text_area(
                "Your Answer",
                placeholder="Type your answer here...",
                height=180,
                key=f"text_answer_{idx}",
            )
        else:
            # Speech mode
            if not WHISPER_AVAILABLE:
                st.error(
                    "Speech-to-text is unavailable because `faster-whisper` is not installed. "
                    "Please switch to **Type Answer** mode."
                )
            else:
                rec_result = _auto_recorder(
                    silence_duration=5.0,
                    silence_threshold=0.015,
                    min_duration=3.0,
                    max_duration=120.0,
                    question_index=idx,
                    key=f"auto_recorder_{idx}",
                )

                if isinstance(rec_result, dict) and rec_result.get("wav_base64"):
                    rec_id = rec_result.get("id")
                    if rec_id != st.session_state.last_audio_bytes:
                        tmp_path = None
                        try:
                            with st.spinner("Transcribing your answer..."):
                                audio_bytes = base64.b64decode(rec_result["wav_base64"])
                                tmp_file = tempfile.NamedTemporaryFile(
                                    suffix=".wav", delete=False
                                )
                                tmp_path = tmp_file.name
                                tmp_file.write(audio_bytes)
                                tmp_file.close()
                                transcription = transcribe_file(tmp_path)
                                st.session_state.transcribed_text = transcription
                                st.session_state[f"speech_text_{idx}"] = transcription
                                st.session_state.last_audio_bytes = rec_id
                        except Exception as e:
                            st.error(f"Transcription failed: {e}")
                        finally:
                            if tmp_path and os.path.exists(tmp_path):
                                try:
                                    os.remove(tmp_path)
                                except OSError:
                                    pass

                speech_key = f"speech_text_{idx}"
                if speech_key not in st.session_state:
                    st.session_state[speech_key] = st.session_state.transcribed_text

                final_answer = st.text_area(
                    "Transcribed Answer (Editable)",
                    height=180,
                    key=speech_key,
                )

        # ── Action Buttons ───────────────────────────────────────────────────
        col_submit, col_skip = st.columns(2)

        with col_submit:
            if st.button("Submit Answer", type="primary", use_container_width=True):
                answer_text = final_answer.strip() if final_answer else ""
                if not answer_text:
                    st.warning(
                        "Please provide an answer before submitting, "
                        "or click **Skip Question**."
                    )
                else:
                    try:
                        with st.spinner(
                            "Evaluating your answer with RAG + qwen2.5:3b..."
                        ):
                            result = evaluate_answer(current_q, answer_text)
                    except Exception as e:
                        st.error(f"Evaluation failed: {e}")
                        result = {
                            "score": 0.0,
                            "feedback": f"Evaluation error: {e}",
                            "missing_concepts": current_q.get(
                                "expected_concepts", []
                            ),
                        }

                    st.session_state.current_evaluation = result
                    st.session_state.session_history.append(
                        {
                            "question": current_q["question"],
                            "topic": current_q.get("topic", ""),
                            "difficulty": current_q.get("difficulty", ""),
                            "reference_answer": current_q.get(
                                "reference_answer", ""
                            ),
                            "expected_concepts": current_q.get(
                                "expected_concepts", []
                            ),
                            "user_answer": answer_text,
                            "status": "answered",
                            "score": result["score"],
                            "feedback": result["feedback"],
                            "missing_concepts": result["missing_concepts"],
                        }
                    )
                    st.session_state.is_evaluated = True
                    st.rerun()

        with col_skip:
            if st.button(
                "Skip Question", type="secondary", use_container_width=True
            ):
                st.session_state.session_history.append(
                    {
                        "question": current_q["question"],
                        "topic": current_q.get("topic", ""),
                        "difficulty": current_q.get("difficulty", ""),
                        "reference_answer": current_q.get(
                            "reference_answer", ""
                        ),
                        "expected_concepts": current_q.get(
                            "expected_concepts", []
                        ),
                        "user_answer": "[SKIPPED]",
                        "status": "skipped",
                        "score": 0,
                        "feedback": "Question skipped by user.",
                        "missing_concepts": current_q.get(
                            "expected_concepts", []
                        ),
                    }
                )
                st.session_state.transcribed_text = ""
                st.session_state.last_audio_bytes = None

                if idx + 1 >= total:
                    st.session_state.interview_completed = True
                    st.session_state.interview_active = False
                else:
                    st.session_state.current_index = idx + 1

                st.rerun()

    # ── 7. Evaluation Feedback ───────────────────────────────────────────────
    else:
        eval_res = st.session_state.current_evaluation

        st.metric(label="Score", value=f"{eval_res['score']} / 10")

        if eval_res["score"] >= 7:
            st.success(eval_res["feedback"])
        else:
            st.info(eval_res["feedback"])

        missing = eval_res.get("missing_concepts", [])
        if missing:
            st.warning(
                "**Missing Concepts:**\n"
                + "\n".join(f"- {c}" for c in missing)
            )
        else:
            st.success("Great job! You covered all expected concepts.")

        with st.expander("View Reference Answer", expanded=False):
            st.markdown(current_q.get("reference_answer", "N/A"))

        is_last = idx + 1 >= total
        btn_label = "Finish Interview" if is_last else "Next Question"

        if st.button(btn_label, type="primary"):
            st.session_state.is_evaluated = False
            st.session_state.current_evaluation = None
            st.session_state.transcribed_text = ""
            st.session_state.last_audio_bytes = None

            if is_last:
                st.session_state.interview_completed = True
                st.session_state.interview_active = False
            else:
                st.session_state.current_index = idx + 1

            st.rerun()

    st.stop()


# ══════════════════════════════════════════════════════════════════════════════
# 8. SESSION SUMMARY (after interview_completed == True)
# ══════════════════════════════════════════════════════════════════════════════

if st.session_state.interview_completed:
    history = st.session_state.session_history

    st.markdown("## Session Summary")
    st.divider()

    # ── Aggregate metrics ────────────────────────────────────────────────────
    answered = [r for r in history if r["status"] == "answered"]
    skipped = [r for r in history if r["status"] == "skipped"]
    total_answered = len(answered)
    total_skipped = len(skipped)
    avg_score = (
        round(sum(r["score"] for r in answered) / total_answered, 2)
        if total_answered
        else 0.0
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Average Score", f"{avg_score} / 10")
    col2.metric("Answered", str(total_answered))
    col3.metric("Skipped", str(total_skipped))

    st.divider()

    # ── Per-question breakdown ───────────────────────────────────────────────
    for i, record in enumerate(history, 1):
        status_icon = "✅" if record["status"] == "answered" else "⏭️"
        with st.expander(
            f"{status_icon} Q{i}: {record['question'][:80]}... "
            f"— Score: {record['score']}/10"
        ):
            st.markdown(f"**Topic:** {record['topic']}  |  "
                        f"**Difficulty:** {record['difficulty']}  |  "
                        f"**Status:** {record['status'].capitalize()}")
            st.markdown(f"**Your Answer:** {record['user_answer']}")
            st.markdown(f"**Feedback:** {record['feedback']}")
            if record.get("missing_concepts"):
                st.markdown(
                    "**Missing Concepts:** "
                    + ", ".join(record["missing_concepts"])
                )
            st.markdown(f"**Reference Answer:** {record['reference_answer']}")

    st.divider()

    # ── Save & Export ────────────────────────────────────────────────────────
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
        if st.button("Save Session to File", use_container_width=True):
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
