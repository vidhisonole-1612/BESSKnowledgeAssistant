"""
vector_store.py - The searchable knowledge base, powered by ChromaDB.

ChromaDB turns every chunk into an "embedding" (a list of numbers that
captures its meaning) using a small free model that runs on your laptop.
When you ask a question, it finds the chunks whose meaning is closest.
Everything is saved in data/chroma_db, so you only index a document once.
"""

from pathlib import Path

import chromadb

from src import config
from src.document_loader import load_document

_client = None


def get_collection():
    """Open (or create) the knowledge base. Reuses one connection."""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    return _client.get_or_create_collection(
        name=config.COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def add_document(path: Path, doc_type: str = "Research", doc_date: str = "") -> int:
    """Read a file, split it, and add it to the knowledge base. Returns chunk count."""
    path = Path(path)
    chunks = load_document(path, doc_type=doc_type, doc_date=doc_date)
    if not chunks:
        raise ValueError(
            f"No readable text found in {path.name}. "
            "If it is a scanned PDF, it needs OCR, which Version 1 does not support."
        )

    collection = get_collection()
    delete_document(path.name)  # re-uploading the same file replaces the old copy

    collection.add(
        ids=[f"{path.name}::{i}" for i in range(len(chunks))],
        documents=[c["text"] for c in chunks],
        metadatas=[c["metadata"] for c in chunks],
    )
    return len(chunks)


def search(query: str, k: int = config.TOP_K, sources: list[str] | None = None) -> list[dict]:
    """Return the k chunks most relevant to the query (optionally only from some files)."""
    collection = get_collection()
    if collection.count() == 0:
        return []

    where = None
    if sources:
        where = {"source": sources[0]} if len(sources) == 1 else {"source": {"$in": sources}}

    result = collection.query(
        query_texts=[query],
        n_results=min(k, collection.count()),
        where=where,
    )
    hits = []
    for text, meta, dist in zip(result["documents"][0], result["metadatas"][0], result["distances"][0]):
        hits.append({"text": text, "metadata": meta, "score": round(1 - dist, 3)})
    return hits


def list_documents() -> list[dict]:
    """One row per indexed file, with its type, date and number of chunks."""
    collection = get_collection()
    if collection.count() == 0:
        return []
    metas = collection.get(include=["metadatas"])["metadatas"]
    docs = {}
    for m in metas:
        d = docs.setdefault(m["source"], {
            "source": m["source"], "doc_type": m.get("doc_type", ""),
            "doc_date": m.get("doc_date", ""), "chunks": 0,
        })
        d["chunks"] += 1
    return sorted(docs.values(), key=lambda d: d["source"])


def delete_document(source: str) -> None:
    """Remove every chunk that came from the given file name."""
    get_collection().delete(where={"source": source})
