"""
Phase 2 — Offline Indexing Pipeline
====================================
Reads markdown docs from Knowledge_Base/, chunks them with metadata,
embeds via a local HuggingFace model, and stores everything in ChromaDB.

Usage:
    python scripts/index_knowledge_base.py              # defaults
    python scripts/index_knowledge_base.py --reset      # wipe & rebuild the DB
"""

import os
import sys
import time
import argparse
from pathlib import Path

# Fix Windows console encoding for unicode characters
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction


# ── Configuration ────────────────────────────────────────────────────────────

# Project root (one level up from scripts/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_BASE_DIR = PROJECT_ROOT / "Knowledge_Base"
CHROMA_DB_DIR = PROJECT_ROOT / "chroma_db"

# Embedding model — runs locally, no API key needed
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"  # 384-dim, fast, good quality

# ChromaDB collection name
COLLECTION_NAME = "interview_knowledge_base"

# Chunking parameters
CHUNK_SIZE = 500          # target tokens (characters ≈ tokens × 4 for English)
CHUNK_OVERLAP = 75        # overlap tokens
# RecursiveCharacterTextSplitter works on characters, so convert:
CHAR_CHUNK_SIZE = CHUNK_SIZE * 4      # ~2000 characters
CHAR_CHUNK_OVERLAP = CHUNK_OVERLAP * 4  # ~300 characters

# ── Filename → Topic mapping ────────────────────────────────────────────────

FILE_TOPIC_MAP = {
    "databases_docs.md":            "Databases",
    "data_structures_docs.md":      "Data Structures",
    "dbms_docs.md":                 "DBMS",
    "ml_ai_docs.md":                "Machine Learning & AI",
    "nlp_docs.md":                  "Natural Language Processing (NLP)",
    "os_docs.md":                   "Operating Systems",
    "se_design_principles_docs.md": "Software Engineering & Design Patterns",
}

# Markdown headers to split on (level 1 and 2)
MARKDOWN_HEADERS_TO_SPLIT_ON = [
    ("#", "header_1"),
    ("##", "header_2"),
    ("###", "header_3"),
]


# ── Helper Functions ─────────────────────────────────────────────────────────

def load_and_chunk_document(filepath: Path, topic: str) -> list[dict]:
    """
    Read a markdown file, split it using a two-stage approach:
      1. MarkdownHeaderTextSplitter — splits on headers to preserve section context.
      2. RecursiveCharacterTextSplitter — further splits large sections into
         smaller chunks within the target size.

    Returns a list of dicts: {"text": str, "metadata": dict}
    """
    raw_text = filepath.read_text(encoding="utf-8")

    # Stage 1: Split on markdown headers
    md_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=MARKDOWN_HEADERS_TO_SPLIT_ON,
        strip_headers=False,  # keep headers in the chunk text for context
    )
    md_chunks = md_splitter.split_text(raw_text)

    # Stage 2: Further split large chunks with recursive character splitting
    char_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHAR_CHUNK_SIZE,
        chunk_overlap=CHAR_CHUNK_OVERLAP,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    final_chunks = []
    for i, md_chunk in enumerate(md_chunks):
        # md_chunk is a LangChain Document with .page_content and .metadata
        text = md_chunk.page_content
        header_metadata = md_chunk.metadata  # e.g. {"header_1": "...", "header_2": "..."}

        if len(text) > CHAR_CHUNK_SIZE:
            # Further split this section
            sub_chunks = char_splitter.split_text(text)
            for j, sub_text in enumerate(sub_chunks):
                final_chunks.append({
                    "text": sub_text,
                    "metadata": {
                        "topic": topic,
                        "source_file": filepath.name,
                        "chunk_index": f"{i}_{j}",
                        **header_metadata,
                    },
                })
        else:
            final_chunks.append({
                "text": text,
                "metadata": {
                    "topic": topic,
                    "source_file": filepath.name,
                    "chunk_index": str(i),
                    **header_metadata,
                },
            })

    return final_chunks


def process_all_documents() -> list[dict]:
    """Load and chunk all 7 knowledge-base documents."""
    all_chunks = []
    for filename, topic in FILE_TOPIC_MAP.items():
        filepath = KNOWLEDGE_BASE_DIR / filename
        if not filepath.exists():
            print(f"  ⚠ WARNING: {filepath} not found, skipping.")
            continue
        chunks = load_and_chunk_document(filepath, topic)
        print(f"  ✓ {filename:<40s} → {len(chunks):>3d} chunks  (topic: {topic})")
        all_chunks.extend(chunks)
    return all_chunks


def build_vector_db(chunks: list[dict], reset: bool = False):
    """
    Create/update the ChromaDB collection with embedded chunks.
    If reset=True, delete the existing collection first.
    """
    # Initialize embedding function (downloads model on first run)
    print(f"\n Loading embedding model: {EMBEDDING_MODEL_NAME} ...")
    embedding_fn = SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL_NAME,
    )

    # Initialize persistent ChromaDB client
    print(f" ChromaDB path: {CHROMA_DB_DIR}")
    client = chromadb.PersistentClient(path=str(CHROMA_DB_DIR))

    if reset:
        # Delete existing collection if it exists
        try:
            client.delete_collection(COLLECTION_NAME)
            print(f"🗑  Deleted existing collection '{COLLECTION_NAME}'.")
        except Exception:
            pass  # collection didn't exist

    # Create or get collection
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn,
        metadata={"hnsw:space": "cosine"},  # cosine similarity
    )

    existing_count = collection.count()
    if existing_count > 0 and not reset:
        print(f" Collection already has {existing_count} documents. Use --reset to rebuild.")
        print("   Skipping insertion to avoid duplicates.")
        return collection

    # Prepare data for batch insertion
    ids = []
    documents = []
    metadatas = []
    for i, chunk in enumerate(chunks):
        ids.append(f"chunk_{i:04d}")
        documents.append(chunk["text"])
        metadatas.append(chunk["metadata"])

    # Insert in batches (ChromaDB handles embedding automatically)
    BATCH_SIZE = 100
    total = len(documents)
    print(f"\n Embedding and inserting {total} chunks (batch size={BATCH_SIZE}) ...")

    for start in range(0, total, BATCH_SIZE):
        end = min(start + BATCH_SIZE, total)
        collection.add(
            ids=ids[start:end],
            documents=documents[start:end],
            metadatas=metadatas[start:end],
        )
        print(f"   Batch {start // BATCH_SIZE + 1}: inserted chunks {start}–{end - 1}")

    final_count = collection.count()
    print(f"\n ChromaDB collection '{COLLECTION_NAME}' now has {final_count} documents.")
    return collection


def verify_db(collection):
    """Run a quick sanity check query against the DB."""
    print("\n─── Verification: Sample Queries ───")

    test_queries = [
        ("What is a deadlock in operating systems?", "Operating Systems"),
        ("Explain normalization in DBMS", "DBMS"),
        ("What is gradient descent?", "Machine Learning & AI"),
    ]

    for query_text, expected_topic in test_queries:
        results = collection.query(
            query_texts=[query_text],
            n_results=3,
            where={"topic": expected_topic},
        )
        print(f"\n  Q: \"{query_text}\"")
        print(f"  Filter: topic=\"{expected_topic}\"")
        for j, (doc_id, doc_text, metadata) in enumerate(
            zip(results["ids"][0], results["documents"][0], results["metadatas"][0])
        ):
            preview = doc_text[:120].replace("\n", " ")
            print(f"    [{j+1}] {doc_id} | topic={metadata['topic']} | {preview}...")


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Phase 2: Index Knowledge Base into ChromaDB"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing collection and rebuild from scratch.",
    )
    args = parser.parse_args()

    print("=" * 65)
    print("  Phase 2: Document Processing, Embeddings & Vector DB")
    print("=" * 65)

    # Step 1: Load & Chunk
    print(f"\n Step 1: Loading and chunking documents from {KNOWLEDGE_BASE_DIR}\n")
    start_time = time.time()
    all_chunks = process_all_documents()
    chunk_time = time.time() - start_time
    print(f"\n   Total chunks: {len(all_chunks)}  ({chunk_time:.2f}s)")

    # Print topic distribution
    topic_counts = {}
    for chunk in all_chunks:
        t = chunk["metadata"]["topic"]
        topic_counts[t] = topic_counts.get(t, 0) + 1
    print("\n   Chunks per topic:")
    for topic, count in sorted(topic_counts.items()):
        print(f"     {topic:<45s} {count:>3d}")

    # Step 2 & 3: Embed & Store
    print(f"\n Steps 2–3: Embedding chunks and storing in ChromaDB ...")
    embed_start = time.time()
    collection = build_vector_db(all_chunks, reset=args.reset)
    embed_time = time.time() - embed_start
    print(f"   Embedding + storage time: {embed_time:.2f}s")

    # Step 4: Verify
    verify_db(collection)

    total_time = time.time() - start_time
    print(f"\n{'=' * 65}")
    print(f"   Phase 2 complete!  Total time: {total_time:.2f}s")
    print(f"   ChromaDB persisted at: {CHROMA_DB_DIR}")
    print(f"{'=' * 65}")


if __name__ == "__main__":
    main()
