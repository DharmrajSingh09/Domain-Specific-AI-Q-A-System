# AI Interview Agent — Project Explanation

## 1. What Is This Project?

An **AI-powered technical interview agent** that uses a **Retrieval-Augmented Generation (RAG)** pipeline to conduct mock interviews across 7 computer science domains. The system asks technical questions, accepts answers through **text or voice**, and evaluates responses using AI — simulating a real interview experience.

### Domains Covered (7 Topics)

| # | Topic | Questions |
|---|-------|-----------|
| 1 | Databases | 50 |
| 2 | Data Structures | 50 |
| 3 | DBMS | 50 |
| 4 | Machine Learning & AI | 50 |
| 5 | Natural Language Processing (NLP) | 50 |
| 6 | Operating Systems | 50 |
| 7 | Software Engineering & Design Patterns | 50 |

**Total: 350 questions** across 3 difficulty levels (Easy, Medium, Hard).

---

## 2. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    OFFLINE INDEXING PIPELINE (Phase 2)          │
│                    (Run once to build knowledge base)           │
│                                                                 │
│  Knowledge_Base/*.md ──→ Chunking ──→ Embeddings ──→ ChromaDB  │
│  (7 markdown docs)     (two-stage)   (all-MiniLM)   (159 vecs) │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    INTERVIEW ENGINE (Phase 3)                   │
│                    (Interactive session)                         │
│                                                                 │
│  User selects ──→ Question Bank ──→ Ask Question ──→ User      │
│  topic &           filters by        displays to     answers    │
│  difficulty        topic+level       the user        (text/     │
│                                                       speech)   │
│                                                         │       │
│                                          ┌──────────────┘       │
│                                          ▼                      │
│                                   Speech-to-Text                │
│                                   (faster-whisper)              │
│                                          │                      │
│                                          ▼                      │
│                                   Session saved                 │
│                                   as JSON file                  │
│                                   (for Phase 4)                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    ANSWER EVALUATOR (Phase 4)                   │
│                    (UI-ready RAG + LLM Judge)                   │
│                                                                 │
│  Question + User Answer ──→ ChromaDB (topic filter) ──→ Top 3   │
│                                                        Chunks   │
│                                                           │     │
│  {score, feedback, missing_concepts} ◄── Ollama (qwen2.5:3b) ◄──┘
│        (Strict Pydantic JSON)            (temp=0.1, fallback)   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Project Folder Structure

```
AI_Interview_Agent/
├── working.md                      ← Development log & plan tracker
├── Explanation.md                  ← This file (project explanation)
├── requirements.txt                ← Python dependencies
├── app.py                          ← Phase 5: Streamlit web UI (entry point)
├── components/                     ← Custom Streamlit components
│   └── auto_recorder/
│       └── index.html              ← Browser Web Audio recorder (5s auto-silence stop)
│
├── Knowledge_Base/                 ← Domain documentation (7 markdown files)
│   ├── databases_docs.md
│   ├── data_structures_docs.md
│   ├── dbms_docs.md
│   ├── ml_ai_docs.md
│   ├── nlp_docs.md
│   ├── os_docs.md
│   └── se_design_principles_docs.md
│
├── Custom_Dataset/                 ← Question banks (7 JSON files, 350 questions)
│   ├── databases_questions.jsonl
│   ├── data_structures_questions.jsonl
│   ├── dbms_questions.jsonl
│   ├── ml_ai_questions.jsonl
│   ├── nlp_questions.jsonl
│   ├── os_questions.jsonl
│   └── se_design_principles_questions.jsonl
│
├── scripts/                        ← All pipeline code
│   ├── index_knowledge_base.py     ← Phase 2: Document → Chunks → Embeddings → ChromaDB
│   ├── inspect_vector_db.py        ← Utility: Browse & query the vector DB
│   ├── question_bank.py            ← Phase 3: Load & filter questions
│   ├── speech_to_text.py           ← Phase 3: Mic recording + Whisper transcription
│   ├── interview_engine.py         ← Phase 3: Interactive interview loop
│   └── evaluator.py                ← Phase 4: RAG + Ollama (qwen2.5:3b) answer evaluator
│
├── chroma_db/                      ← Persisted vector database (auto-generated)
└── sessions/                       ← Interview session recordings (auto-generated)
```

---

## 4. Phase 2: Offline Indexing Pipeline (Document Processing → Embeddings → Vector DB)

### 4.1 What It Does

This phase reads all 7 domain documentation files, splits them into small searchable chunks, converts each chunk into a numerical vector (embedding), and stores everything in a vector database. This only needs to run **once** — it builds the knowledge base that the AI uses during interviews.

### 4.2 The Data: Knowledge Base Documents

Each domain has a detailed markdown file with structured content. Example from `os_docs.md`:

```markdown
# Operating Systems Domain Knowledge Base

## 1. Process Synchronization, Race Conditions, and Critical Sections

### Race Conditions and the Critical Section Problem
A race condition occurs when two or more concurrent processes or threads
access and manipulate shared data simultaneously, and the final outcome
depends on the exact execution interleaving order...
```

These are **not** textbooks — they are **dense, concept-packed reference documents** designed specifically so the AI can retrieve precise information during interviews.

### 4.3 Core Code: Filename-to-Topic Mapping

Since we use a flat file structure (all docs in one folder), a dictionary maps each filename to its exact topic string. This ensures every chunk gets the correct metadata tag:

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

### 4.4 Core Code: Two-Stage Document Chunking

This is one of the most important parts of the project. We split documents in **two stages** to preserve context while keeping chunks small enough for accurate retrieval:

```python
def load_and_chunk_document(filepath, topic):
    raw_text = filepath.read_text(encoding="utf-8")

    # STAGE 1: Split on markdown headers (#, ##, ###)
    # This keeps each section/subsection together
    md_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[
            ("#",   "header_1"),
            ("##",  "header_2"),
            ("###", "header_3"),
        ],
        strip_headers=False,  # keep headers in chunk for context
    )
    md_chunks = md_splitter.split_text(raw_text)

    # STAGE 2: If any section is still too large (>2000 chars),
    # split it further using recursive character splitting
    char_splitter = RecursiveCharacterTextSplitter(
        chunk_size=2000,        # ~500 tokens
        chunk_overlap=300,      # ~75 token overlap
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    final_chunks = []
    for md_chunk in md_chunks:
        text = md_chunk.page_content

        if len(text) > 2000:
            sub_chunks = char_splitter.split_text(text)
            for sub_text in sub_chunks:
                final_chunks.append({
                    "text": sub_text,
                    "metadata": {
                        "topic": topic,            # ← critical for filtering
                        "source_file": filepath.name,
                        **md_chunk.metadata,       # header_1, header_2, etc.
                    },
                })
        else:
            final_chunks.append({
                "text": text,
                "metadata": {
                    "topic": topic,
                    "source_file": filepath.name,
                    **md_chunk.metadata,
                },
            })

    return final_chunks
```

**Why two stages?**
- **Stage 1 (Markdown Header Splitting):** Respects the document structure — doesn't cut a paragraph about "Deadlocks" in half or merge content from "Memory Management" with "Process Scheduling".
- **Stage 2 (Recursive Character Splitting):** Handles sections that are still too long, splitting at natural boundaries (paragraphs → sentences → words).

**Why metadata tagging is crucial:**
Without `"topic": "Operating Systems"` on each chunk, a query about "locks in OS" could accidentally retrieve chunks about "locks in DBMS" (database locks). The metadata tag allows **filtered retrieval**.

### 4.5 Core Code: Embedding + Vector DB Storage

After chunking, we convert each text chunk into a 384-dimensional vector and store it in ChromaDB:

```python
def build_vector_db(chunks, reset=False):
    # Load embedding model (runs locally, no API key needed)
    embedding_fn = SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2",   # 384-dim vectors
    )

    # Create persistent ChromaDB (saved to disk)
    client = chromadb.PersistentClient(path="chroma_db/")

    # Create collection with cosine similarity
    collection = client.get_or_create_collection(
        name="interview_knowledge_base",
        embedding_function=embedding_fn,
        metadata={"hnsw:space": "cosine"},
    )

    # Insert all chunks (ChromaDB auto-embeds the text)
    for batch_start in range(0, len(chunks), 100):
        batch_end = min(batch_start + 100, len(chunks))
        collection.add(
            ids=[f"chunk_{i:04d}" for i in range(batch_start, batch_end)],
            documents=[c["text"] for c in chunks[batch_start:batch_end]],
            metadatas=[c["metadata"] for c in chunks[batch_start:batch_end]],
        )

    return collection
```

**Key technical decisions:**
- **Model: `all-MiniLM-L6-v2`** — A lightweight sentence-transformer that runs entirely on CPU. No API keys, no internet needed after first download. Produces 384-dimensional vectors.
- **ChromaDB** — Chosen over FAISS because it natively supports **metadata filtering** (e.g., `where={"topic": "DBMS"}`), which is critical for our multi-topic setup.
- **Cosine similarity** — Measures the angle between vectors; standard for text similarity.

### 4.6 How Retrieval Works (with topic filtering)

When querying the vector DB, we filter by topic to prevent cross-domain contamination:

```python
# Example: Search for "deadlock" content, but ONLY in Operating Systems
results = collection.query(
    query_texts=["What is a deadlock?"],
    n_results=3,
    where={"topic": "Operating Systems"},   # ← metadata filter
)
```

This ensures a question about "locks in OS" (mutexes, semaphores) never accidentally pulls chunks about "locks in DBMS" (database row-level locking).

### 4.7 Pipeline Results

Running `python scripts/index_knowledge_base.py --reset` produced:

| Topic | Chunks |
|-------|--------|
| DBMS | 17 |
| Data Structures | 36 |
| Databases | 36 |
| Machine Learning & AI | 22 |
| Natural Language Processing (NLP) | 18 |
| Operating Systems | 19 |
| Software Engineering & Design Patterns | 11 |
| **Total** | **159** |

All 159 chunks are stored as 384-dim vectors in `chroma_db/` with full metadata.

---

## 5. Phase 3: Interview Engine & Speech-to-Text

### 5.1 What It Does

An interactive interview loop where:
1. User selects a **topic** (1 of 7) and **difficulty** (Easy / Medium / Hard)
2. The engine loads and shuffles questions from the question bank
3. Questions are presented one at a time
4. User answers via **typing** or **speaking into the microphone**
5. All Q&A records are saved as a JSON session file for later evaluation

### 5.2 The Data: Question Bank Format

Each topic has 50 questions stored in JSON with this structure:

```json
{
    "question": "What is a Race Condition in an Operating System?",
    "topic": "Operating Systems",
    "difficulty": "Easy",
    "reference_answer": "A race condition occurs when two or more concurrent
        processes access shared data simultaneously, and the outcome depends
        on the execution interleaving order.",
    "expected_concepts": [
        "concurrent access to shared data",
        "execution order dependency",
        "data inconsistency",
        "requires synchronization"
    ]
}
```

- **`reference_answer`**: The ideal answer (used for AI evaluation in Phase 4)
- **`expected_concepts`**: Key points the candidate should mention

### 5.3 Core Code: Question Loading & Filtering

```python
TOPIC_FILE_MAP = {
    "Databases":                                "databases_questions.jsonl",
    "Data Structures":                          "data_structures_questions.jsonl",
    "DBMS":                                     "dbms_questions.jsonl",
    "Machine Learning & AI":                    "ml_ai_questions.jsonl",
    "Natural Language Processing (NLP)":        "nlp_questions.jsonl",
    "Operating Systems":                        "os_questions.jsonl",
    "Software Engineering & Design Patterns":   "se_design_principles_questions.jsonl",
}

def get_questions(topic, difficulty=None, shuffle=True):
    """Load questions, filter by difficulty, optionally shuffle."""
    filepath = CUSTOM_DATASET_DIR / TOPIC_FILE_MAP[topic]
    with open(filepath, "r", encoding="utf-8") as f:
        questions = json.load(f)

    if difficulty:
        questions = [q for q in questions if q["difficulty"] == difficulty]

    if shuffle:
        random.shuffle(questions)

    return questions
```

### 5.4 Core Code: Speech-to-Text (Microphone → Text)

The speech module uses **faster-whisper** (an optimized version of OpenAI's Whisper) for local, offline speech recognition:

```python
from faster_whisper import WhisperModel

# Lazy-loaded singleton — model loads once, reused for all questions
_whisper_model = None

def _get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        _whisper_model = WhisperModel(
            "base",              # model size (tiny/base/small/medium/large)
            device="cpu",        # runs on CPU, no GPU needed
            compute_type="int8", # quantized for speed
        )
    return _whisper_model
```

**Recording audio from the microphone** with automatic silence detection:

```python
import sounddevice as sd
import numpy as np

def record_audio(max_duration=120, silence_threshold=0.01, silence_duration=5.0):
    """Record until silence detected or max duration reached."""
    stream = sd.InputStream(samplerate=16000, channels=1, dtype="float32")
    stream.start()

    audio_chunks = []
    silence_counter = 0.0

    while True:
        data, _ = stream.read(8000)       # read 0.5s chunks
        audio_chunks.append(data.copy())

        # Compute RMS (root mean square) to detect silence
        rms = np.sqrt(np.mean(data ** 2))
        if rms < silence_threshold:
            silence_counter += 0.5
            if silence_counter >= silence_duration:
                break   # auto-stop after 5s of silence
        else:
            silence_counter = 0.0

    stream.stop()
    return np.concatenate(audio_chunks, axis=0)
```

**Transcription** — converting the recorded audio to text:

```python
def transcribe_audio(audio):
    """Transcribe recorded audio using faster-whisper."""
    model = _get_whisper_model()

    # Save to temp WAV file
    audio_int16 = (audio * 32767).astype(np.int16)
    wav_write("temp.wav", 16000, audio_int16)

    # Transcribe
    segments, info = model.transcribe(
        "temp.wav",
        language="en",
        beam_size=5,
        vad_filter=True,    # Voice Activity Detection — skips silence
    )

    return " ".join(segment.text.strip() for segment in segments)
```

**Key technical decisions:**
- **faster-whisper** over OpenAI Whisper API — runs **entirely offline**, no API key, no internet, no cost.
- **16kHz mono audio** — standard for speech recognition (Whisper's native format).
- **Silence detection (RMS-based)** — automatically stops recording after 5 seconds of silence, so the user has time to pause and think without getting cut off prematurely.
- **VAD filter** — Voice Activity Detection removes non-speech segments before transcription.

### 5.5 Core Code: The Interview Loop

The main loop that ties everything together:

```python
def run_interview(topic, difficulty, num_questions, input_mode):
    """Run an interactive interview session."""
    questions = get_questions(topic, difficulty, shuffle=True)
    questions = questions[:num_questions]

    session_records = []

    for i, q in enumerate(questions, 1):
        # Display the question
        print(f"  Question {i}/{len(questions)}  [{q['difficulty']}]")
        print(f"  {q['question']}")

        # Get user's answer (text or speech)
        if input_mode == "speech":
            audio = record_audio(max_duration=120)
            user_answer = transcribe_audio(audio)
        else:
            user_answer = input("  > ")

        # Store the record for later evaluation
        session_records.append({
            "question": q["question"],
            "topic": q["topic"],
            "difficulty": q["difficulty"],
            "user_answer": user_answer,
            "reference_answer": q["reference_answer"],
            "expected_concepts": q["expected_concepts"],
        })

    return session_records
```

### 5.6 Core Code: Session Saving

After the interview, the session is saved as JSON for Phase 4 evaluation:

```python
# Save session as JSON
session_data = {
    "topic": "DBMS",
    "difficulty": "Medium",
    "input_mode": "text",
    "total_questions": 5,
    "records": session_records,   # list of Q&A dicts
}

with open("sessions/session_DBMS_20261027_143500.json", "w") as f:
    json.dump(session_data, f, indent=2)
```

This JSON file contains **everything** Phase 4 needs: the question, the user's answer, the reference answer, and the expected concepts — ready for AI-powered evaluation.

### 5.7 Input Mode Options

| Mode | How It Works |
|------|-------------|
| **Text** | User types answer, presses Enter twice to submit |
| **Speech** | Mic records → auto-stops on silence → Whisper transcribes → text |
| **Dual** | User chooses text or speech for each individual question |

If the microphone or Whisper model is unavailable, the system **gracefully falls back** to text-only mode.

---

## 6. Phase 4: Answer Evaluator (RAG + Local LLM Judge)

### 6.1 What It Does

`scripts/evaluator.py` is a **100% UI-compatible backend module** (zero `print()` or `input()` calls inside core functions). For any question and user answer, it:
1. Queries **ChromaDB** (filtered by `topic`) to retrieve the top 3 relevant RAG knowledge chunks.
2. Combines the **question**, **user's answer**, **reference answer**, **expected concepts**, and **RAG chunks** into a grading prompt.
3. Sends the prompt to a local **Ollama** LLM (`qwen2.5:3b`) with **strict Pydantic JSON schema enforcement**.
4. Returns a clean dictionary with exact keys: `score`, `feedback`, and `missing_concepts`.

### 6.2 Core Code: Strict Pydantic Output Schema

Using Pydantic's `.model_json_schema()` with Ollama's `format` parameter forces the 3B model to output valid JSON with no markdown wrappers:

```python
class EvaluationResult(BaseModel):
    score: float = Field(..., ge=0.0, le=10.0)
    feedback: str
    missing_concepts: list[str] = Field(default_factory=list)
```

### 6.3 Core Code: Topic-Filtered RAG Retrieval

Fetches top-k domain chunks from ChromaDB so grading is grounded in the Knowledge Base:

```python
def retrieve_rag_context(question_text: str, topic: str, n_results: int = 3) -> list[str]:
    collection = _get_chroma_collection()  # lazy-loaded ChromaDB singleton
    results = collection.query(
        query_texts=[question_text],
        n_results=n_results,
        where={"topic": topic},            # prevents cross-domain mix-ups
    )
    return results.get("documents", [[]])[0]
```

### 6.4 Core Code: Local LLM Judge & Fallback Handling

Calls Ollama (`qwen2.5:3b`) at `temperature: 0.1` and safely handles empty answers, connection errors, or malformed JSON so a UI never crashes:

```python
def evaluate_answer(question_data: dict, user_answer: str) -> dict:
    cleaned = (user_answer or "").strip()
    if not cleaned or cleaned == "[SKIPPED]":
        return _build_fallback_result(question_data, "No answer was provided.", score=0.0)

    rag_chunks = retrieve_rag_context(question_data["question"], question_data["topic"])
    prompt = build_evaluation_prompt(question_data, cleaned, rag_chunks)

    try:
        client = ollama.Client(host="http://localhost:11434")
        response = client.chat(
            model="qwen2.5:3b",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            format=EvaluationResult.model_json_schema(),
            options={"temperature": 0.1},
        )
        validated = EvaluationResult.model_validate(json.loads(response.message.content))
        return {
            "score": round(max(0.0, min(10.0, float(validated.score))), 2),
            "feedback": validated.feedback.strip(),
            "missing_concepts": [str(c).strip() for c in validated.missing_concepts],
        }
    except Exception as err:
        return _build_fallback_result(question_data, f"Evaluation fallback: {err}", score=0.0)
```

### 6.5 Sample Output

```json
{
  "score": 5.0,
  "feedback": "The candidate correctly identified that a deadlock happens when processes get stuck waiting on each other, but missed important details such as the four Coffman conditions. They also did not mention mutual exclusion and hold and wait.",
  "missing_concepts": [
    "mutual exclusion",
    "hold and wait"
  ]
}
```

It also includes `evaluate_session(session_records)` to batch-grade an entire saved session JSON from Phase 3 and compute `average_score`.

---

## 7. Phase 5: Streamlit Web UI

### 7.1 What It Does

`app.py` is a production-ready **Streamlit web application** that connects all backend modules into a single interactive browser-based interface. Instead of running the CLI-based `interview_engine.py`, users open a web page, configure their interview, answer questions by typing or speaking, and receive instant AI-powered evaluation feedback.

### 7.2 Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                     STREAMLIT WEB UI (Phase 5)                    │
│                     app.py — browser interface                    │
│                                                                    │
│  Sidebar                     Main Area                            │
│  ┌──────────────┐           ┌───────────────────────────────┐    │
│  │ Topic        │           │ Question Card + Progress Bar   │    │
│  │ Difficulty   │           │                               │    │
│  │ # Questions  │           │ Dual-Mode Input:              │    │
│  │ Start Button │           │   Text → st.text_area         │    │
│  └──────────────┘           │   Speech → st.audio_input     │    │
│                              │            ↓                  │    │
│                              │     transcribe_file()         │    │
│                              │            ↓                  │    │
│                              │     Editable text area        │    │
│                              │                               │    │
│                              │  Submit → evaluate_answer()   │    │
│                              │       ↓        ↓              │    │
│                              │  ChromaDB   Ollama (qwen2.5)  │    │
│                              │       ↓                       │    │
│                              │  Score + Feedback + Missing   │    │
│                              │  Concepts → Next Question     │    │
│                              │                               │    │
│                              │  Session Summary + Export      │    │
│                              └───────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────┘
```

### 7.3 Core Code: Session State Management

Streamlit reruns the entire script on every interaction. To prevent data loss, all interview progress is stored in `st.session_state`:

```python
_defaults = {
    "interview_active": False,       # True once interview starts
    "interview_completed": False,    # True after last question
    "questions": [],                 # Loaded question list
    "current_index": 0,              # Active question index
    "is_evaluated": False,           # True after evaluate_answer() returns
    "current_evaluation": None,      # Latest {score, feedback, missing_concepts}
    "transcribed_text": "",          # Current transcription for speech mode
    "last_audio_bytes": None,        # Guards against duplicate transcriptions
    "session_history": [],           # Full Q&A + evaluation records
    "selected_topic": "...",         # For export filenames
    "selected_difficulty": "...",    # For export filenames
}
```

### 7.4 Core Code: Browser Auto-Silence Speech Input (`components/auto_recorder`)

The speech mode uses a custom bidirectional Streamlit component (`components/auto_recorder/index.html`) built with the browser's Web Audio API so it works both on `localhost` and when deployed to a cloud server, while automatically stopping after 5 seconds of silence:

```python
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
    # Only transcribe if this is a NEW recording
    if rec_id != st.session_state.last_audio_bytes:
        audio_bytes = base64.b64decode(rec_result["wav_base64"])
        tmp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_file.write(audio_bytes)
        tmp_file.close()
        transcription = transcribe_file(tmp_file.name)
        st.session_state.transcribed_text = transcription
        st.session_state[f"speech_text_{idx}"] = transcription
        st.session_state.last_audio_bytes = rec_id
        os.remove(tmp_file.name)
```

**Key detail:** We check `WHISPER_AVAILABLE` (not `is_speech_available()`) because `is_speech_available()` checks the server's local microphone via `sounddevice`, whereas the custom component captures audio in the user's browser and sends 16 kHz mono `.wav` bytes to Python.

### 7.5 Core Code: Answer Submission & Evaluation

```python
if st.button("Submit Answer", type="primary"):
    answer_text = final_answer.strip()
    if not answer_text:
        st.warning("Please provide an answer or click Skip Question.")
    else:
        with st.spinner("Evaluating your answer with RAG + qwen2.5:3b..."):
            result = evaluate_answer(current_q, answer_text)
        # Store result, append to history, show feedback
        st.session_state.current_evaluation = result
        st.session_state.is_evaluated = True
```

### 7.6 UI Flow Summary

| State | What the User Sees |
|-------|-------------------|
| **Idle** | Welcome message + sidebar instructions |
| **Active (unanswered)** | Progress bar, question card, input mode toggle, text/speech area, Submit + Skip buttons |
| **Active (evaluated)** | Score metric, feedback, missing concepts, reference answer expander, Next/Finish button |
| **Completed** | Summary dashboard: avg score, answered/skipped counts, per-question expanders, Save + Download buttons |

---

## 8. Technology Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| Language | Python 3.10 | ML/NLP ecosystem |
| Web UI | Streamlit | Rapid interactive frontend, `st.audio_input` for browser mic |
| Text-to-Speech | `pyttsx3` | Offline question reader via Windows SAPI5 (no internet/API needed) |
| Document Splitting | LangChain Text Splitters | Markdown-aware chunking |
| Embeddings | `all-MiniLM-L6-v2` (sentence-transformers) | Fast, local, 384-dim, no API key |
| Vector Database | ChromaDB | Persistent, supports metadata filtering |
| Speech-to-Text | faster-whisper (Whisper `base`) | Local, offline, no API cost |
| Audio Recording | `st.audio_input` (browser) + sounddevice (CLI) | Browser mic for Streamlit, OS mic for CLI |
| Question Format | JSON (350 questions) | Structured, filterable by topic & difficulty |
| Answer Evaluation | Ollama (`qwen2.5:3b`) + Pydantic | Local LLM judge with strict JSON schema output |

---

## 9. How to Run

### Prerequisites
```bash
pip install -r requirements.txt
```

### Step 1: Build the Knowledge Base (one-time)
```bash
python scripts/index_knowledge_base.py --reset
```
This creates `chroma_db/` with 159 embedded chunks.

### Step 2: Launch the Streamlit Web UI
```bash
# Make sure Ollama is running with qwen2.5:3b loaded
streamlit run app.py
```
Opens a browser at `http://localhost:8501`. Select a topic, difficulty, and question count in the sidebar, then click **Start / Reset Interview**.

### Step 3: CLI Interview (alternative)
```bash
cd scripts

# Interactive mode (menus)
python interview_engine.py

# Or pre-configured
python interview_engine.py --topic "DBMS" --difficulty "Medium" --num-questions 5

# Text-only mode
python interview_engine.py --text-only
```

### Step 4: Test Answer Evaluation (requires Ollama running with `qwen2.5:3b`)
```bash
python scripts/evaluator.py
```

### Step 5: Inspect the Vector DB (optional)
```bash
python scripts/inspect_vector_db.py                                          # stats
python scripts/inspect_vector_db.py --topic "DBMS"                           # browse
python scripts/inspect_vector_db.py --query "What is a B+ tree?" --topic "DBMS"  # search
```

---

## 10. What's Next

All 5 core phases are complete. Potential future enhancements:
- **Deployment** — Containerize with Docker and deploy to a cloud platform.
- **Authentication** — Add user login to track progress across sessions.
- **Analytics Dashboard** — Visualize performance trends over time.
- **Additional Topics** — Expand the question bank beyond the current 7 domains.

