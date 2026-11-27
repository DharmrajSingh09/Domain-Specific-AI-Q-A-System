"""
Utility: Inspect the ChromaDB Vector Database
===============================================
View collection stats, browse chunks by topic, or run ad-hoc queries.

Usage:
    python scripts/inspect_vector_db.py                       # show stats
    python scripts/inspect_vector_db.py --topic "DBMS"        # list chunks for a topic
    python scripts/inspect_vector_db.py --query "What is a B+ tree?" --topic "DBMS"
"""

import argparse
import sys
from pathlib import Path

# Fix Windows console encoding for unicode characters
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHROMA_DB_DIR = PROJECT_ROOT / "chroma_db"
COLLECTION_NAME = "interview_knowledge_base"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"


def get_collection():
    """Connect to the persisted ChromaDB and return the collection."""
    embedding_fn = SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL_NAME,
    )
    client = chromadb.PersistentClient(path=str(CHROMA_DB_DIR))
    return client.get_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn,
    )


def show_stats(collection):
    """Print overall collection statistics."""
    count = collection.count()
    print(f"\n Collection: {COLLECTION_NAME}")
    print(f"   Total documents: {count}")

    # Get all metadata to compute topic distribution
    all_data = collection.get(include=["metadatas"])
    topic_counts = {}
    for meta in all_data["metadatas"]:
        t = meta.get("topic", "unknown")
        topic_counts[t] = topic_counts.get(t, 0) + 1

    print(f"\n   Chunks per topic:")
    for topic, cnt in sorted(topic_counts.items()):
        print(f"     {topic:<45s} {cnt:>3d}")


def browse_topic(collection, topic: str, limit: int = 5):
    """Show sample chunks for a specific topic."""
    results = collection.get(
        where={"topic": topic},
        include=["documents", "metadatas"],
        limit=limit,
    )
    print(f"\n Topic: {topic}  (showing up to {limit} chunks)\n")
    for i, (doc_id, text, meta) in enumerate(
        zip(results["ids"], results["documents"], results["metadatas"])
    ):
        preview = text[:200].replace("\n", " ")
        print(f"  [{i+1}] ID: {doc_id}")
        print(f"      Metadata: {meta}")
        print(f"      Preview:  {preview}...")
        print()


def run_query(collection, query_text: str, topic: str = None, n_results: int = 5):
    """Run a similarity search against the collection."""
    kwargs = {
        "query_texts": [query_text],
        "n_results": n_results,
        "include": ["documents", "metadatas", "distances"],
    }
    if topic:
        kwargs["where"] = {"topic": topic}

    results = collection.query(**kwargs)

    filter_str = f" (filtered to topic={topic})" if topic else ""
    print(f"\n🔍 Query: \"{query_text}\"{filter_str}")
    print(f"   Top {n_results} results:\n")

    for i, (doc_id, text, meta, dist) in enumerate(
        zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        )
    ):
        preview = text[:200].replace("\n", " ")
        print(f"  [{i+1}] ID: {doc_id}  |  distance: {dist:.4f}")
        print(f"      Topic: {meta['topic']}  |  Source: {meta.get('source_file', '?')}")
        print(f"      Preview: {preview}...")
        print()


def main():
    parser = argparse.ArgumentParser(description="Inspect ChromaDB Vector Database")
    parser.add_argument("--topic", type=str, help="Filter/browse by topic")
    parser.add_argument("--query", type=str, help="Run a similarity search query")
    parser.add_argument("--n", type=int, default=5, help="Number of results (default: 5)")
    args = parser.parse_args()

    collection = get_collection()

    if args.query:
        run_query(collection, args.query, topic=args.topic, n_results=args.n)
    elif args.topic:
        browse_topic(collection, args.topic, limit=args.n)
    else:
        show_stats(collection)


if __name__ == "__main__":
    main()
