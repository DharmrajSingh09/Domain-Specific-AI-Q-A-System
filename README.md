# Domain-Specific AI Q&A & Interview Agent

An offline-capable, **RAG-powered technical interview agent** built with Python, ChromaDB, `faster-whisper`, and local Ollama (`qwen2.5:3b`). It conducts mock interviews across 7 computer science domains, supports both **text and speech** input, and evaluates answers against domain documentation and expected concepts.

---

## Domains Covered (350 Questions Total)

| Topic | Easy | Medium | Hard | Total |
|---|---:|---:|---:|---:|
| Databases | 15 | 21 | 14 | 50 |
| Data Structures | 16 | 22 | 12 | 50 |
| DBMS | 14 | 22 | 14 | 50 |
| Machine Learning & AI | 17 | 26 | 7 | 50 |
| Natural Language Processing (NLP) | 14 | 25 | 11 | 50 |
| Operating Systems | 23 | 23 | 4 | 50 |
| Software Engineering & Design Patterns | 22 | 21 | 7 | 50 |

---

## Architecture Overview

1. **Phase 1 — Domain Knowledge & Question Bank**
   - 7 structured Markdown knowledge docs in `Knowledge_Base/`
   - 7 topic-specific question banks (350 questions with `reference_answer` and `expected_concepts`) in `Custom_Dataset/`
2. **Phase 2 — Offline Indexing Pipeline (`scripts/index_knowledge_base.py`)**
   - Two-stage chunking (`MarkdownHeaderTextSplitter` → `RecursiveCharacterTextSplitter`)
   - Local embeddings via `all-MiniLM-L6-v2`
   - Persisted in **ChromaDB** (`chroma_db/`) with `topic` metadata filtering (159 chunks)
3. **Phase 3 — Interview Engine & Speech-to-Text (`scripts/interview_engine.py`)**
   - Interactive topic, difficulty, question count, and input mode selection
   - Dual-mode answering: typed multi-line text or microphone recording (`sounddevice`) transcribed locally with `faster-whisper` (5s silence auto-stop)
   - Saves Q&A sessions to `sessions/` as JSON
4. **Phase 4 — Answer Evaluator (`scripts/evaluator.py`)**
   - 100% UI-compatible backend module (no `print()` / `input()` in core logic)
   - Retrieves top-k topic-filtered RAG chunks from ChromaDB
   - Grades answers via local **Ollama** (`qwen2.5:3b`, `temperature=0.1`) with strict **Pydantic** JSON schema enforcement returning `score`, `feedback`, and `missing_concepts`
5. **Phase 5 — Live Hands-Free Voice Interview Room (`app.py` + `components/live_interviewer/`)**
   - Full conversational state machine: `GREETING → ASKING → LISTENING → THINKING → FEEDBACK → (next ASKING) ... → CLOSING`
   - Automatic browser mic opening (`AudioWorklet` with `ScriptProcessorNode` fallback → 16 kHz mono PCM `.wav`), 2.5s post-speech silence auto-submit, 15s initial-silence timeout check-in, and speaker-echo-resistant **barge-in**
   - Non-blocking background threads for `faster-whisper` STT, voice-command matching (`scripts/voice_commands.py`), RAG/Ollama evaluation, and pre-warming Whisper + ChromaDB + Ollama
   - Instant conversational fillers + natural template persona (`scripts/persona.py`) and selectable TTS backends (`scripts/tts.py`: Browser Web Speech API default, optional offline Piper TTS, `pyttsx3` fallback)

---

## Project Structure

```
AI_Interview_Agent/
├── README.md
├── Explanation.md                    # Detailed technical walkthrough & core code snippets
├── working.md                        # Development log & phase tracker
├── requirements.txt                  # Python dependencies
├── app.py                            # Phase 5: Live hands-free Streamlit UI
├── components/
│   ├── live_interviewer/index.html   # Bidirectional live voice room (TTS + AudioWorklet VAD + barge-in)
│   └── auto_recorder/index.html      # Legacy standalone 5s auto-silence recorder component
├── Custom_Dataset/                   # 7 JSON question banks (350 questions)
├── Knowledge_Base/                   # 7 domain Markdown reference docs
├── scripts/
│   ├── __init__.py
│   ├── index_knowledge_base.py       # Phase 2: Build ChromaDB vector store
│   ├── inspect_vector_db.py          # Utility: Stats, browse & search ChromaDB
│   ├── question_bank.py              # Phase 3: Load & filter questions
│   ├── speech_to_text.py             # Phase 3: Mic recording + faster-whisper STT
│   ├── interview_engine.py           # Phase 3: Interactive CLI interview loop
│   ├── evaluator.py                  # Phase 4: RAG + Ollama answer evaluator
│   ├── persona.py                    # Phase 5: Deterministic interviewer phrasing & feedback templates
│   ├── voice_commands.py             # Phase 5: Pre-scoring voice command detection
│   └── tts.py                        # Phase 5: TTS backend abstraction (Browser / Piper / pyttsx3)
├── chroma_db/                        # Persisted ChromaDB vector database (generated)
└── sessions/                         # Saved interview session JSONs (generated)
```

---

## Prerequisites & Installation

### 1. Python Dependencies
Requires **Python 3.10+**. From the `AI_Interview_Agent` root directory:

```powershell
pip install -r requirements.txt
```

### 2. Local Ollama Setup (Required for Phase 4 Evaluator)
Install [Ollama](https://ollama.com/) and pull the `qwen2.5:3b` model:

```powershell
ollama pull qwen2.5:3b
```

Verify Ollama is running:

```powershell
Invoke-RestMethod -Uri "http://localhost:11434/api/tags"
```

---

## Commands to Run the Project

Run all commands from the `AI_Interview_Agent` root directory (unless noted).

### Phase 2: Build & Inspect the Vector Database
Build (or rebuild from scratch) the ChromaDB knowledge base:

```powershell
python scripts/index_knowledge_base.py --reset
```

Inspect stats, browse a topic, or test a filtered RAG query:

```powershell
python scripts/inspect_vector_db.py
python scripts/inspect_vector_db.py --topic "DBMS"
python scripts/inspect_vector_db.py --query "What is a B+ tree?" --topic "DBMS"
```

### Phase 3: Run the Interview Engine
Navigate to `scripts/` and launch the interview loop:

```powershell
cd scripts

# Full interactive mode (menus for topic, difficulty, count, and text/speech/dual mode)
python interview_engine.py

# Pre-configured session
python interview_engine.py --topic "Operating Systems" --difficulty "Easy" --num-questions 3

# Force text-only mode (skips microphone check)
python interview_engine.py --text-only
```

Test individual Phase 3 modules:

```powershell
# View question bank summary and sample question
python question_bank.py

# Test microphone detection and faster-whisper transcription
python speech_to_text.py
```

### Phase 4: Run & Test the Answer Evaluator
From the `AI_Interview_Agent` root directory (with Ollama running):

```powershell
# Run built-in self-test (ChromaDB RAG retrieval + qwen2.5:3b grading)
python scripts/evaluator.py
```

Grade an answer from a saved session JSON:

```powershell
python -c "import json; from scripts.evaluator import evaluate_answer; data = json.load(open('sessions/session_DBMS_20261027_212348.json', encoding='utf-8')); rec = data['records'][0]; print(json.dumps(evaluate_answer(rec, rec['user_answer']), indent=2))"
```

### Phase 5: Run the Live Hands-Free Web UI (Recommended)
From the `AI_Interview_Agent` root directory (with Ollama running and `qwen2.5:3b` pulled):

```powershell
streamlit run app.py
```

Open the local URL shown in the terminal (default `http://localhost:8501`), choose your **Topic**, **Difficulty**, and **Number of Questions** in the sidebar, and click **Start / Reset Interview**. Grant browser microphone permission once when prompted; the rest of the interview runs hands-free.

#### Optional: Offline Piper Neural TTS Setup
By default, the **Browser Web Speech API** runs with zero server overhead. To use **Piper TTS (Offline Neural)**:
1. Install Piper: `pip install piper-tts`
2. Download a Piper `.onnx` + `.onnx.json` English voice model (e.g., `en_US-lessac-medium.onnx`) into `models/piper/` (or set the `PIPER_MODEL_PATH` environment variable).
3. Select **Piper TTS (Offline Neural)** under **Live Voice Settings** in the sidebar. If missing, it falls back gracefully to the Browser Web Speech API.

---

## Voice Commands (Hands-Free)

Spoken phrases are checked deterministically in [`scripts/voice_commands.py`](scripts/voice_commands.py) **before** calling Ollama:

| Command Examples | Action |
|---|---|
| `"repeat the question"`, `"say that again"`, `"repeat"`, `"what was the question"` | Re-speaks the current question and re-opens the microphone (no scoring) |
| `"give me a hint"`, `"hint"`, `"need a hint"`, `"give a clue"` | Speaks the first 1–2 `expected_concepts` as a gentle nudge and re-opens the mic (no scoring penalty) |
| `"skip"`, `"next question"`, `"move on"`, `"I don't know"`, `"pass"` | Marks the question `skipped` (`score=0`) in `session_history` and advances |

---

## Configurable Timing & VAD Constants

Defined at the top of [`app.py`](app.py):

| Constant | Default | Purpose |
|---|---:|---|
| `POST_SPEECH_SILENCE_SECONDS` | `2.5` | Seconds of continuous silence after you stop speaking before auto-submitting |
| `INITIAL_SILENCE_TIMEOUT_SECONDS` | `15.0` | Seconds of initial silence before check-in prompt (2nd timeout auto-skips) |
| `MAX_ANSWER_SECONDS` | `120.0` | Maximum duration cap for a single spoken answer |
| `SPEECH_RMS_THRESHOLD` | `0.015` | Microphone RMS threshold for detecting active speech while listening |
| `BARGE_IN_RMS_THRESHOLD` | `0.045` | Higher RMS threshold while interviewer speaks (resists speaker echo) |
| `BARGE_IN_HOLD_MS` | `280` | Sustained speech duration (ms) required to trigger barge-in |
| `SPEECH_GRACE_MS` | `450` | Initial grace window (ms) after TTS starts before checking barge-in |

Sidebar runtime controls:
- **Voice Backend (TTS):** `Browser Web Speech API` (default) / `Piper TTS (Offline Neural)` / `pyttsx3 (System SAPI5)`
- **Speaking Rate:** `0.75` – `1.40` (default `1.0`)
- **Auto-advance:** ON by default (toggle OFF to reveal manual **Next Question** button)
- **Speak score:** OFF by default (toggle ON to hear numeric score aloud during feedback)
- **Type Answer (Fallback):** Toggle for typing answers without a microphone (auto-enabled if mic permission is denied)

---

## Manual Verification Checklist

- [ ] **Normal answer:** Start interview → listen to greeting and Q1 → wait for mic to turn green (`LISTENING`) → speak answer → pause ~2.5s → verify immediate filler plays (< 1.5s), full score/feedback/missing concepts render on screen, short 2–3 sentence feedback is spoken (without numeric score when `Speak score` is OFF), and Q2 starts automatically (`Auto-advance` ON).
- [ ] **Barge-in:** While interviewer is reading a question aloud (`SPEAKING`), start speaking firmly → verify TTS stops immediately, orb switches to `LISTENING`, opening words are preserved, and your full answer is transcribed and scored.
- [ ] **`"Repeat the question"`:** When mic is listening, say `"repeat the question"` → verify Ollama is bypassed, interviewer acknowledges and re-reads the same question, and mic re-opens.
- [ ] **`"Give me a hint"`:** Say `"give me a hint"` → verify interviewer speaks the first 1–2 `expected_concepts`, displays the hint banner without scoring, and mic re-opens for your answer.
- [ ] **`"Skip"`:** Say `"skip"` or `"I don't know"` → verify question is recorded as `"status": "skipped"` (`score: 0`) and interviewer moves directly to the next question.
- [ ] **Silence timeout (15s):** Remain silent for 15 seconds → verify interviewer prompts *"Take your time..."* and listens again; remain silent another 15 seconds → verify question is marked skipped and moves on.
- [ ] **Mic permission denied fallback:** Block microphone permission in browser site settings (or test with a blocked origin) → verify clear warning banner appears, **Type Answer (Fallback)** enables automatically, and typed submission + scoring works cleanly.
- [ ] **Pause / Resume & End Interview:** Click **Pause Interview** mid-question → verify audio/mic stops; click **Resume Interview** → verify conversation resumes; test **End Interview**.
- [ ] **Full 5-question end-to-end run + export:** Complete 5 questions → verify closing wrap-up speaks plain-language average score → verify Session Summary screen metrics and per-question expanders → click **Save Session to File** (`sessions/session_*.json`) and **Download Session JSON** and confirm schema matches existing exports.

---

## Roadmap

- [x] **Phase 1:** Domain Knowledge Base & Question Banks
- [x] **Phase 2:** Document Chunking, Embeddings & ChromaDB Vector Store
- [x] **Phase 3:** Interactive Interview Engine & Speech-to-Text (`faster-whisper`)
- [x] **Phase 4:** RAG + Local LLM Answer Evaluator (`qwen2.5:3b` + Pydantic)
- [x] **Phase 5:** Live Hands-Free Voice Interview Room (`app.py`, `components/live_interviewer/`, `persona.py`, `voice_commands.py`, `tts.py`)
