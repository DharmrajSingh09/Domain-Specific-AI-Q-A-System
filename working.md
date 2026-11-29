# AI Interview Agent — Working Log

## Project Overview

Building an AI-powered interview agent that uses a Retrieval-Augmented Generation (RAG) pipeline to ask and evaluate technical interview questions across 7 domains.

---

## Current Project Structure

```
AI_Interview_Agent/
├── README.md                           ← Project documentation & deployment quickstart
├── working.md                          ← This file (project log & plan)
├── Explanation.md                      ← Comprehensive project explanation & core code guide
├── requirements.txt                    ← Python dependencies for Phase 2+ (includes groq>=0.9.0)
├── packages.txt                        ← Debian system packages for Streamlit Cloud (PortAudio, ffmpeg)
├── .gitignore                          ← Git ignore configuration (secrets, cache, sessions)
├── app.py                              ← Phase 5 & 6: Live hands-free Streamlit web UI
├── components/                         ← Custom Streamlit UI components
│   ├── live_interviewer/index.html     ← Live voice room (TTS + AudioWorklet VAD + barge-in)
│   └── auto_recorder/index.html        ← Standalone 5s auto-silence recorder component
├── Custom_Dataset/                     ← JSON question banks (7 topics, 350 questions)
│   ├── databases_questions.jsonl
│   ├── data_structures_questions.jsonl
│   ├── dbms_questions.jsonl
│   ├── ml_ai_questions.jsonl
│   ├── nlp_questions.jsonl
│   ├── os_questions.jsonl
│   └── se_design_principles_questions.jsonl
├── Knowledge_Base/                     ← Domain documentation (7 markdown files)
│   ├── databases_docs.md
│   ├── data_structures_docs.md
│   ├── dbms_docs.md
│   ├── ml_ai_docs.md
│   ├── nlp_docs.md
│   ├── os_docs.md
│   └── se_design_principles_docs.md
├── scripts/                            ← Pipeline scripts
│   ├── __init__.py
│   ├── index_knowledge_base.py         ← Phase 2: Chunking + Embedding + ChromaDB
│   ├── inspect_vector_db.py            ← Utility: Query & browse the vector DB
│   ├── question_bank.py                ← Phase 3: Question loader & filter
│   ├── speech_to_text.py               ← Phase 3 & 6: Hybrid STT (Groq Whisper / faster-whisper)
│   ├── interview_engine.py             ← Phase 3: Main interactive CLI interview loop
│   ├── evaluator.py                    ← Phase 4 & 6: Hybrid RAG evaluator (Groq Qwen / Ollama)
│   ├── persona.py                      ← Phase 5: Deterministic phrasing & conversational feedback
│   ├── voice_commands.py               ← Phase 5: Voice command matching (hint / repeat / skip)
│   └── tts.py                          ← Phase 5: Multi-backend TTS (Browser / Piper / pyttsx3)
├── .streamlit/
│   ├── config.toml                     ← Theme and server options
│   └── secrets.toml                    ← Streamlit secrets (GROQ_API_KEY, ignored by git)
├── sessions/                           ← Interview session recordings (JSON, generated)
└── chroma_db/                          ← Persisted ChromaDB vector database (generated)
```

---

## Work Done So Far

###  Phase 1: Data Preparation (Completed)

- Created 7 domain documentation files in `Knowledge_Base/` (markdown format).
- Created 7 question-bank JSONL files in `Custom_Dataset/`.
- Each JSONL file contains questions tagged with a `"topic"` field.

###  Phase 2 Pre-check: Folder Structure Audit (Completed — 27 Oct 2026)

- **Verified** that all 7 Knowledge_Base docs exist and map correctly to the 7 topics in Custom_Dataset.
- **Decision Made:** Keep the **flat file structure** (no subfolders per topic). Instead, the filename → topic mapping will be handled **in code** during the chunking/indexing step.
- **Identified the exact topic strings** used in the JSONL files:

| File Name                        | Topic String (from JSONL)                    |
|----------------------------------|----------------------------------------------|
| `databases_docs.md`             | `Databases`                                  |
| `data_structures_docs.md`       | `Data Structures`                            |
| `dbms_docs.md`                  | `DBMS`                                       |
| `ml_ai_docs.md`                 | `Machine Learning & AI`                      |
| `nlp_docs.md`                   | `Natural Language Processing (NLP)`          |
| `os_docs.md`                    | `Operating Systems`                          |
| `se_design_principles_docs.md`  | `Software Engineering & Design Patterns`     |

###  Phase 2: Document Processing, Embeddings & Vector DB (Completed — 27 Oct 2026)

**Files created:**
- `requirements.txt` — Python dependencies
- `scripts/__init__.py` — Package init
- `scripts/index_knowledge_base.py` — Main indexing pipeline
- `scripts/inspect_vector_db.py` — Utility to query/browse the vector DB

**Pipeline execution results:**
- **Embedding model:** `all-MiniLM-L6-v2` (384-dim, runs locally, no API key)
- **Chunking method:** Two-stage (MarkdownHeaderTextSplitter → RecursiveCharacterTextSplitter)
- **Chunk size:** ~500 tokens (~2000 chars) with ~75 token overlap (~300 chars)
- **Total chunks generated:** 159
- **Chunks per topic:**

| Topic                                     | Chunks |
|-------------------------------------------|--------|
| DBMS                                      | 17     |
| Data Structures                           | 36     |
| Databases                                 | 36     |
| Machine Learning & AI                     | 22     |
| Natural Language Processing (NLP)         | 18     |
| Operating Systems                         | 19     |
| Software Engineering & Design Patterns    | 11     |

- **Vector DB:** ChromaDB (persistent, cosine similarity)
- **Collection name:** `interview_knowledge_base`
- **DB location:** `chroma_db/`
- **Total execution time:** ~20 seconds

**Verification queries passed:**
1. "What is a deadlock in operating systems?" → correctly returned OS chunks about Coffman conditions
2. "Explain normalization in DBMS" → correctly returned DBMS chunks about normal forms
3. "What is gradient descent?" → correctly returned ML & AI chunks about optimization

### Phase 3: Interview Engine & Speech-to-Text (Completed — 27 Oct 2026)

**Files created:**
- `scripts/question_bank.py` — Loads questions from JSONL, filters by topic & difficulty
- `scripts/speech_to_text.py` — Microphone recording + faster-whisper transcription
- `scripts/interview_engine.py` — Interactive interview loop with dual-mode input

**Dependencies added:**
- `faster-whisper` — Local Whisper-based speech-to-text (model: `base`, runs on CPU)
- `sounddevice` — Cross-platform microphone recording
- `scipy` — WAV file I/O for audio processing

**Features implemented:**
- **Topic selection:** User picks 1 of 7 topics via interactive menu
- **Difficulty filter:** Easy / Medium / Hard / All, with question counts displayed
- **Question count:** User picks how many questions to answer
- **Dual-mode input:**
  - **Text mode:** Multi-line typed answers (double-Enter to finish)
  - **Speech mode:** Mic recording → faster-whisper transcription → text
  - **Dual mode:** Choose text or speech per question
- **Auto-stop recording:** Detects 5 seconds of silence and stops (customizable)
- **Graceful fallback:** If mic/whisper unavailable, falls back to text-only
- **Session saving:** Q&A records saved as JSON in `sessions/` for Phase 4 evaluation
- **Skip support:** User can skip questions
- **Early exit:** User can end session anytime

**Question bank stats (350 total):**

| Topic                                     | Easy | Medium | Hard | Total |
|-------------------------------------------|------|--------|------|-------|
| Databases                                 | 15   | 21     | 14   | 50    |
| Data Structures                           | 16   | 22     | 12   | 50    |
| DBMS                                      | 14   | 22     | 14   | 50    |
| Machine Learning & AI                     | 17   | 26     | 7    | 50    |
| Natural Language Processing (NLP)         | 14   | 25     | 11   | 50    |
| Operating Systems                         | 23   | 23     | 4    | 50    |
| Software Engineering & Design Patterns    | 22   | 21     | 7    | 50    |

### ✅ Phase 4: Answer Evaluator — RAG + Local LLM Judge (Completed — 27 Nov 2026)

**File created:**
- `scripts/evaluator.py` — 100% UI-compatible backend module (zero `print()` / `input()` in core logic)

**Dependencies added:**
- `ollama>=0.6.0` — Python client for local Ollama server (`http://localhost:11434`)
- `pydantic>=2.9.0` — Strict JSON schema enforcement (`EvaluationResult.model_json_schema()`)

**Key features implemented:**
- **Dual Context Gathering:** Queries ChromaDB (`chroma_db/`) filtered by `where={"topic": topic}` to fetch top-k (default 3) relevant RAG chunks.
- **Local LLM Judge:** Uses `qwen2.5:3b` via Ollama with `temperature: 0.1` and Pydantic schema `format` parameter so output is always strict JSON.
- **Structured Output Keys:** Returns `score` (0–10), `feedback`, and `missing_concepts` (no follow-up questions; engine advances directly to next question).
- **Graceful Fallback:** Handles empty/skipped answers, ChromaDB errors, Ollama connection failures, and malformed JSON without crashing.
- **Batch Helper:** Includes `evaluate_session()` for grading saved Phase 3 session records.

**Self-test verified (`python scripts/evaluator.py`):**
- Retrieved 3 Operating Systems RAG chunks from ChromaDB.
- Graded sample deadlock answer via `qwen2.5:3b` and returned valid 3-key JSON (`score: 5.0`, `feedback`, and `missing_concepts`).

---

## Phase 2 Plan: Document Processing, Embeddings & Vector DB (COMPLETED)

> **Goal:** Build the knowledge base by processing documents → chunking → embedding → storing in a vector database. This pipeline runs **once** (or whenever docs are updated).

### Step 1: Filename-to-Topic Mapping (in code) 

Since we are using a flat file structure, a Python dictionary maps each markdown filename to its exact topic string:

```python
FILE_TOPIC_MAP = {
    "databases_docs.md":            "Databases",
    "data_structures_docs.md":      "Data Structures",
    "dbms_docs.md":                 "DBMS",
    "ml_ai_docs.md":                "Machine Learning & AI",
    "nlp_docs.md":                  "Natural Language Processing (NLP)",
    "os_docs.md":                   "Operating Systems",
    "se_design_principles_docs.md": "Software Engineering & Design Patterns",
}
```

### Step 2: Document Processing (Chunking + Metadata Tagging) 

- **Two-stage splitting approach:**
  1. `MarkdownHeaderTextSplitter` — splits on `#`, `##`, `###` headers to preserve section context
  2. `RecursiveCharacterTextSplitter` — further splits large sections (>2000 chars) with separators: `\n\n`, `\n`, `. `, ` `
- **Chunk size:** ~500 tokens (~2000 characters)
- **Chunk overlap:** ~75 tokens (~300 characters)
- **Metadata attached to every chunk:**
  ```json
  {
    "topic": "Operating Systems",
    "source_file": "os_docs.md",
    "chunk_index": "0",
    "header_1": "...",
    "header_2": "...",
    "header_3": "..."
  }
  ```

### Step 3: Embeddings 

- **Model:** `all-MiniLM-L6-v2` (384-dim, runs locally via sentence-transformers, no API key needed)
- Integrated via ChromaDB's `SentenceTransformerEmbeddingFunction`

### Step 4: Vector DB Storage 

- **Database:** ChromaDB (PersistentClient)
- **Collection:** `interview_knowledge_base`
- **Similarity metric:** Cosine
- **Supports metadata filtering:** `where={"topic": "DBMS"}`
- **Persisted at:** `chroma_db/`

### How to Re-run

```bash
# Rebuild from scratch (deletes and recreates collection)
python scripts/index_knowledge_base.py --reset

# Inspect the DB
python scripts/inspect_vector_db.py                              # show stats
python scripts/inspect_vector_db.py --topic "DBMS"               # browse topic
python scripts/inspect_vector_db.py --query "What is a B+ tree?" --topic "DBMS"  # search
```

### Expected Output After Phase 2 

```
AI_Interview_Agent/
├── working.md
├── requirements.txt
├── Custom_Dataset/
├── Knowledge_Base/
├── chroma_db/              ← Persisted vector database (generated)
└── scripts/
    ├── __init__.py
    ├── index_knowledge_base.py   ← The indexing script
    └── inspect_vector_db.py      ← DB inspection utility
```

### ✅ Phase 5: Streamlit Web UI (Completed — 27 Nov 2026)

**File created:**
- `app.py` — Production-ready Streamlit frontend at the project root

**Dependency added:**
- `streamlit>=1.39.0` in `requirements.txt`
- `pyttsx3>=2.90` in `requirements.txt` (offline Text-to-Speech via Windows SAPI5)

**Features implemented:**
- **Sidebar Interview Setup:** Topic dropdown (`VALID_TOPICS`), difficulty selector (`All` / `Easy` / `Medium` / `Hard`), dynamic question count slider (adjusts max based on available questions), Start / Reset button.
- **Session State Management:** 12+ `st.session_state` variables to prevent data loss on Streamlit reruns (questions, current index, evaluation state, transcription cache, TTS audio cache, session history, etc.).
- **One-Time Question Reader (TTS):** Uses offline `pyttsx3` (with `pythoncom.CoInitialize()` for Streamlit worker threads) to synthesize the question into `.wav` bytes once per question and play it via `st.audio(..., autoplay=True)` while keeping the player mounted across reruns.
- **Progress Tracking:** Progress bar + question counter with colored difficulty badges (🟢 Easy, 🟡 Medium, 🔴 Hard).
- **Dual-Mode Answer Input:**
  - **Type Answer:** `st.text_area` for typed answers.
  - **Speak Answer:** Custom browser Web Audio API component (`components/auto_recorder/index.html`) → records from the user's browser mic (works both locally and when deployed), detects 5 seconds of continuous silence automatically (no manual stop required), encodes 16 kHz mono `.wav` → temp `.wav` file → `transcribe_file()` → editable text area (updates `st.session_state[f"speech_text_{idx}"]` directly so transcribed text displays immediately). Only re-transcribes when a new recording ID arrives (`last_audio_bytes` guard).
  - Checks `WHISPER_AVAILABLE` (not `is_speech_available()`) to gate speech mode correctly in Streamlit.
- **Submit & Skip Buttons:** Submit validates non-empty answer, calls `evaluate_answer()` with spinner, appends to session history. Skip appends a `[SKIPPED]` record with `score: 0`.
- **Instant Evaluation Feedback:** `st.metric` for score, conditional `st.success`/`st.info` for feedback, `st.warning` for missing concepts, `st.expander` for reference answer, Next/Finish button.
- **Session Summary Dashboard:** 3 aggregate metrics (average score, answered, skipped), per-question expanders with full details, Save to `sessions/` button + `st.download_button` for JSON export.
- **Error Handling:** All backend calls wrapped in `try/except` with `st.error()` — UI never crashes even if Ollama is down or Whisper fails.

---

### ✅ Phase 6: Streamlit Community Cloud Deployment & Hybrid Groq Engine (Completed — 29 Nov 2026)

**Files updated/created:**
- `packages.txt` — Added Debian system dependencies: `portaudio19-dev`, `libportaudio2`, `libgomp1`, and `ffmpeg`.
- `requirements.txt` — Added `groq>=0.9.0`.
- `.gitignore` — Protects `.streamlit/secrets.toml`, Python caches, and temporary sessions.
- `.streamlit/secrets.toml` — Local Streamlit secrets configuration for `GROQ_API_KEY`.
- `scripts/evaluator.py` — Upgraded with hybrid Groq Cloud `qwen/qwen3.8-27b` evaluation + local Ollama fallback.
- `scripts/speech_to_text.py` — Upgraded with hybrid Groq Cloud `whisper-large-v3-turbo` transcription + local faster-whisper fallback + guarded `(ImportError, OSError, Exception)` import.
- `app.py` — Updated async warmup indicators, status badges, and turn-stage notifications to reflect Groq Cloud.

**Key achievements:**
- **Zero-GPU Cloud Hosting:** Replaced the need for heavy server-side GPU/Ollama instances on Streamlit Cloud by delegating LLM scoring and speech-to-text to Groq Cloud APIs.
- **Sub-2-Second Turnaround:** Speech transcription completes in ~0.5s and full RAG answer grading completes in ~1.5s.
- **Offline Self-Sufficiency Preserved:** When `GROQ_API_KEY` is not provided, the system automatically falls back to local Ollama (`qwen2.5:3b`) and `faster-whisper`.
- **PortAudio Container Fix:** Guarded sounddevice imports against missing sound hardware and provided Debian PortAudio packages to prevent container boot failures.

---

## Upcoming Phases (TODO)

- All 6 phases completed. Future enhancements: user authentication, multi-round technical coding rounds, analytics dashboard.

---

## Phase 3 Plan: Interview Engine & Speech-to-Text (COMPLETED)

> **Goal:** Build an interactive interview loop where the user selects a topic & difficulty, the engine asks questions from the question bank, and the user can answer via typing or speaking.

### Architecture

```
Custom_Dataset/*.jsonl → question_bank.py → interview_engine.py ← speech_to_text.py
                              ↓                    ↓                    ↑
                     filter by topic         ask question         mic + whisper
                     & difficulty            get answer              ↓
                                                ↓              transcribed text
                                         sessions/*.json
                                      (saved for Phase 4)
```

### How to Run

```bash
# Interactive mode (menus for topic, difficulty, etc.)
cd scripts
python interview_engine.py

# Pre-configured mode
python interview_engine.py --topic "DBMS" --difficulty "Medium" --num-questions 5

# Force text-only (skip speech detection)
python interview_engine.py --text-only

# Test question bank
python question_bank.py

# Test speech-to-text
python speech_to_text.py
```

### Session Output Format

Sessions are saved to `sessions/session_{topic}_{timestamp}.json`:

```json
{
  "topic": "DBMS",
  "difficulty": "Medium",
  "input_mode": "text",
  "total_questions": 5,
  "records": [
    {
      "question_num": 1,
      "question": "What is normalization?",
      "topic": "DBMS",
      "difficulty": "Medium",
      "user_answer": "Normalization reduces redundancy...",
      "reference_answer": "...",
      "expected_concepts": ["reduces redundancy", "normal forms"],
      "timestamp": "2026-10-27T14:35:00",
      "input_mode": "text"
    }
  ]
}
```

