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

---

## Project Structure

```
AI_Interview_Agent/
├── README.md
├── Explanation.md                    # Detailed technical walkthrough & core code snippets
├── working.md                        # Development log & phase tracker
├── requirements.txt                  # Python dependencies
├── Custom_Dataset/                   # 7 JSON question banks (350 questions)
├── Knowledge_Base/                   # 7 domain Markdown reference docs
├── scripts/
│   ├── __init__.py
│   ├── index_knowledge_base.py       # Phase 2: Build ChromaDB vector store
│   ├── inspect_vector_db.py          # Utility: Stats, browse & search ChromaDB
│   ├── question_bank.py              # Phase 3: Load & filter questions
│   ├── speech_to_text.py             # Phase 3: Mic recording + faster-whisper STT
│   ├── interview_engine.py           # Phase 3: Interactive CLI interview loop
│   └── evaluator.py                  # Phase 4: RAG + Ollama answer evaluator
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

---

## Roadmap

- [x] **Phase 1:** Domain Knowledge Base & Question Banks
- [x] **Phase 2:** Document Chunking, Embeddings & ChromaDB Vector Store
- [x] **Phase 3:** Interactive Interview Engine & Speech-to-Text (`faster-whisper`)
- [x] **Phase 4:** RAG + Local LLM Answer Evaluator (`qwen2.5:3b` + Pydantic)
- [ ] **Phase 5:** Web UI Layer (Streamlit / Gradio / FastAPI)
