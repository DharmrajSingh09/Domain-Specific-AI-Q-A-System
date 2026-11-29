"""
Phase 4 — Answer Evaluator (RAG + Local LLM Judge)
===================================================
100% UI-compatible backend module for evaluating user interview answers.
No print() or input() calls in core logic; all functions accept parameters
and return structured Python dictionaries.

Core flow:
  1. Query local ChromaDB (filtered by topic) for top-k RAG context chunks.
  2. Construct a grading prompt with question metadata + user answer + RAG chunks.
  3. Call local Ollama (qwen2.5:3b) with strict Pydantic JSON schema enforcement.
  4. Return a clean dict: {score, feedback, missing_concepts}.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any, Optional

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
import ollama
from pydantic import BaseModel, Field, ValidationError

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False


# ── Configuration ────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHROMA_DB_DIR = PROJECT_ROOT / "chroma_db"
COLLECTION_NAME = "interview_knowledge_base"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

OLLAMA_HOST = "http://localhost:11434"
OLLAMA_MODEL = "qwen2.5:3b"
GROQ_EVAL_MODEL = "qwen/qwen3.8-27b"
DEFAULT_TOP_K = 3


def get_groq_api_key() -> Optional[str]:
    """Retrieve Groq API key from environment or Streamlit secrets if available."""
    key = os.getenv("GROQ_API_KEY")
    if key and key.strip():
        return key.strip()
    try:
        import streamlit as st
        if hasattr(st, "secrets") and "GROQ_API_KEY" in st.secrets:
            k = st.secrets["GROQ_API_KEY"]
            if k and str(k).strip():
                return str(k).strip()
    except Exception:
        pass
    try:
        secrets_file = PROJECT_ROOT / ".streamlit" / "secrets.toml"
        if secrets_file.exists():
            for line in secrets_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("GROQ_API_KEY") and "=" in line:
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
    except Exception:
        pass
    return None


# ── Pydantic Schema for Strict JSON Output ───────────────────────────────────

class EvaluationResult(BaseModel):
    """Strict output schema enforced on the local LLM judge."""

    score: float = Field(
        ...,
        ge=0.0,
        le=10.0,
        description="Numerical score from 0 to 10 based on expected concepts covered and technical accuracy.",
    )
    feedback: str = Field(
        ...,
        description="Concise, constructive critique of what was correct and what was inaccurate or missing.",
    )
    missing_concepts: list[str] = Field(
        default_factory=list,
        description="Specific items from expected_concepts that the user failed to mention.",
    )


# ── Lazy-Loaded ChromaDB Collection ──────────────────────────────────────────

_chroma_collection = None


def _get_chroma_collection():
    """Lazily connect to the persisted ChromaDB collection (cached singleton)."""
    global _chroma_collection
    if _chroma_collection is None:
        embedding_fn = SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL_NAME,
        )
        client = chromadb.PersistentClient(path=str(CHROMA_DB_DIR))
        _chroma_collection = client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=embedding_fn,
        )
    return _chroma_collection


# ── 1. Dual Context Gathering (RAG Retrieval) ────────────────────────────────

def retrieve_rag_context(
    question_text: str,
    topic: str,
    n_results: int = DEFAULT_TOP_K,
) -> list[str]:
    """
    Query the local ChromaDB vector store filtered by topic metadata
    and return the top n_results relevant document chunks.
    """
    if not question_text or not topic:
        return []

    try:
        collection = _get_chroma_collection()
        results = collection.query(
            query_texts=[question_text],
            n_results=n_results,
            where={"topic": topic},
        )
        documents = results.get("documents", [[]])
        return documents[0] if documents else []
    except Exception:
        return []


# ── 2. Prompt Construction ───────────────────────────────────────────────────

SYSTEM_PROMPT = (
    "You are an expert technical interviewer and strict grading judge. "
    "Evaluate the candidate's answer objectively using ONLY the provided reference answer, "
    "expected concepts, and domain knowledge base context. "
    "Return ONLY valid JSON matching the requested schema."
)


def build_evaluation_prompt(
    question_data: dict[str, Any],
    user_answer: str,
    rag_chunks: list[str],
) -> str:
    """Construct the structured grading prompt for the LLM judge."""
    question = question_data.get("question", "")
    topic = question_data.get("topic", "General")
    difficulty = question_data.get("difficulty", "Medium")
    reference_answer = question_data.get("reference_answer", "")
    expected_concepts = question_data.get("expected_concepts", [])

    concepts_formatted = (
        "\n".join(f"- {concept}" for concept in expected_concepts)
        if expected_concepts
        else "- (None specified)"
    )

    rag_formatted = (
        "\n\n".join(f"[Chunk {idx + 1}]\n{chunk}" for idx, chunk in enumerate(rag_chunks))
        if rag_chunks
        else "(No additional RAG context retrieved)"
    )

    return f"""Evaluate the candidate's interview answer below.

### Question Metadata
- Topic: {topic}
- Difficulty: {difficulty}
- Question: {question}

### Reference Answer
{reference_answer}

### Expected Concepts
{concepts_formatted}

### Retrieved Domain Knowledge Context (RAG)
{rag_formatted}

### Candidate's Answer
{user_answer}

### Grading Instructions
1. `score` (0 to 10): Grade based on how many `expected_concepts` were accurately covered and technical correctness against the reference answer and RAG context. Give 0 for completely wrong, irrelevant, or empty answers.
2. `feedback`: Provide concise, constructive feedback highlighting what was right and what was inaccurate or missing.
3. `missing_concepts`: List the exact items from Expected Concepts that the candidate failed to cover or explained incorrectly. Return `[]` if all concepts were covered.

Return strictly valid JSON containing ONLY `score`, `feedback`, and `missing_concepts` matching the required schema.
"""


# ── 3. Fallback Builder ──────────────────────────────────────────────────────

def _build_fallback_result(
    question_data: dict[str, Any],
    reason: str,
    score: float = 0.0,
) -> dict[str, Any]:
    """Return a valid evaluation dictionary when evaluation cannot complete normally."""
    expected_concepts = list(question_data.get("expected_concepts", []))

    return {
        "score": float(score),
        "feedback": reason,
        "missing_concepts": expected_concepts,
    }


# ── 4. Main Evaluation Entry Point ───────────────────────────────────────────

def evaluate_answer(
    question_data: dict[str, Any],
    user_answer: str,
    n_rag_chunks: int = DEFAULT_TOP_K,
    model_name: str = OLLAMA_MODEL,
    ollama_host: str = OLLAMA_HOST,
) -> dict[str, Any]:
    """
    Evaluate a user's answer using ChromaDB RAG context and local Ollama LLM.

    Args:
        question_data: Dict with 'question', 'topic', 'difficulty',
                       'reference_answer', and 'expected_concepts'.
        user_answer: The user's typed or transcribed answer string.
        n_rag_chunks: Number of top RAG chunks to retrieve (default 3).
        model_name: Ollama model name (default 'qwen2.5:3b').
        ollama_host: Local Ollama server URL.

    Returns:
        Dict with exact keys:
          - "score": float (0.0 to 10.0)
          - "feedback": str
          - "missing_concepts": list[str]
    """
    cleaned_answer = (user_answer or "").strip()

    # Handle skipped or empty answers without wasting an LLM call
    if not cleaned_answer or cleaned_answer == "[SKIPPED]":
        return _build_fallback_result(
            question_data=question_data,
            reason="No answer was provided (question was skipped or empty).",
            score=0.0,
        )

    # Step 1: Dual Context Gathering (Topic-filtered RAG chunks)
    question_text = question_data.get("question", "")
    topic = question_data.get("topic", "")
    rag_chunks = retrieve_rag_context(
        question_text=question_text,
        topic=topic,
        n_results=n_rag_chunks,
    )

    # Step 2: Build prompt
    prompt = build_evaluation_prompt(
        question_data=question_data,
        user_answer=cleaned_answer,
        rag_chunks=rag_chunks,
    )

    # Step 3: Check for Groq API key (Cloud / High-performance mode)
    groq_key = get_groq_api_key()
    if groq_key and GROQ_AVAILABLE:
        try:
            client = Groq(api_key=groq_key)
            response = client.chat.completions.create(
                model=GROQ_EVAL_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            f"{SYSTEM_PROMPT} "
                            "Output must be strictly valid JSON matching keys: "
                            "'score' (float 0.0 to 10.0), 'feedback' (string), and 'missing_concepts' (list of strings)."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                response_format={"type": "json_object"},
            )
            raw_content = (response.choices[0].message.content or "").strip()
            if "```json" in raw_content:
                raw_content = raw_content.split("```json")[1].split("```")[0].strip()
            elif "```" in raw_content:
                raw_content = raw_content.split("```")[1].split("```")[0].strip()

            parsed_dict = json.loads(raw_content)
            validated = EvaluationResult.model_validate(parsed_dict)

            return {
                "score": round(max(0.0, min(10.0, float(validated.score))), 2),
                "feedback": validated.feedback.strip(),
                "missing_concepts": [str(c).strip() for c in validated.missing_concepts],
            }
        except Exception as groq_err:
            print(f"[evaluator] Groq evaluation error ({groq_err}), attempting Ollama fallback...")

    # Step 4: Call local Ollama with strict Pydantic JSON schema enforcement (Offline / Local mode)
    try:
        client = ollama.Client(host=ollama_host)
        response = client.chat(
            model=model_name,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            format=EvaluationResult.model_json_schema(),
            options={"temperature": 0.1},
        )

        raw_content = response.message.content
        parsed_dict = json.loads(raw_content)
        validated = EvaluationResult.model_validate(parsed_dict)

        return {
            "score": round(max(0.0, min(10.0, float(validated.score))), 2),
            "feedback": validated.feedback.strip(),
            "missing_concepts": [str(c).strip() for c in validated.missing_concepts],
        }

    except (json.JSONDecodeError, ValidationError) as parse_err:
        return _build_fallback_result(
            question_data=question_data,
            reason=f"Evaluation fallback: LLM returned malformed output ({type(parse_err).__name__}).",
            score=0.0,
        )
    except Exception as conn_err:
        return _build_fallback_result(
            question_data=question_data,
            reason=f"Evaluation fallback: Could not complete LLM evaluation ({type(conn_err).__name__}: {conn_err}).",
            score=0.0,
        )


def evaluate_session(
    session_records: list[dict[str, Any]],
    n_rag_chunks: int = DEFAULT_TOP_K,
    model_name: str = OLLAMA_MODEL,
    ollama_host: str = OLLAMA_HOST,
) -> dict[str, Any]:
    """
    Evaluate an entire interview session (list of Q&A records from Phase 3).
    Useful for batch-grading saved sessions in the UI or CLI.

    Returns:
        Dict with 'average_score', 'total_questions', and 'results' list.
    """
    results = []
    total_score = 0.0

    for record in session_records:
        evaluation = evaluate_answer(
            question_data=record,
            user_answer=record.get("user_answer", ""),
            n_rag_chunks=n_rag_chunks,
            model_name=model_name,
            ollama_host=ollama_host,
        )
        results.append({
            "question_num": record.get("question_num"),
            "question": record.get("question"),
            "topic": record.get("topic"),
            "difficulty": record.get("difficulty"),
            "user_answer": record.get("user_answer"),
            "evaluation": evaluation,
        })
        total_score += evaluation["score"]

    avg_score = round(total_score / len(results), 2) if results else 0.0
    return {
        "total_questions": len(results),
        "average_score": avg_score,
        "results": results,
    }


# ── Self-Test ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    sample_question = {
        "question": "What is a Deadlock in Operating Systems, and what are the four Coffman conditions required for it to occur?",
        "topic": "Operating Systems",
        "difficulty": "Medium",
        "reference_answer": (
            "A deadlock is a state where a set of processes are permanently blocked because each process "
            "holds a resource and waits for another resource held by another process in the set. "
            "The four Coffman conditions are: Mutual Exclusion, Hold and Wait, No Preemption, and Circular Wait."
        ),
        "expected_concepts": [
            "mutual exclusion",
            "hold and wait",
            "no preemption",
            "circular wait",
            "permanent blocking / resource cycle",
        ],
    }

    sample_user_answer = (
        "A deadlock happens when two or more processes get stuck waiting on each other forever "
        "because each holds a resource the other needs. To happen, you need mutual exclusion, "
        "hold and wait, and circular wait."
    )

    print("=" * 65)
    print("  Phase 4: Answer Evaluator — Self Test")
    print("=" * 65)
    print(f"\n  Topic:    {sample_question['topic']}")
    print(f"  Question: {sample_question['question']}")
    print(f"  Answer:   {sample_user_answer}\n")

    rag_chunks = retrieve_rag_context(sample_question["question"], sample_question["topic"])
    print(f"  Retrieved {len(rag_chunks)} RAG chunk(s) from ChromaDB.")
    print("  Calling Ollama (qwen2.5:3b)...\n")

    result = evaluate_answer(sample_question, sample_user_answer)
    assert set(result.keys()) == {"score", "feedback", "missing_concepts"}, (
        f"Unexpected keys: {set(result.keys())}"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
