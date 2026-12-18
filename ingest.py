"""
ingest.py - Adds a document to the knowledge base from the Terminal.

Usage (from the project folder, with the virtual environment active):
    python ingest.py "data/uploads/BESS_need_with_notes.pptx"
    python ingest.py "data/uploads/some_policy.pdf" --type Policy --date 2025-06

(From Day 2 you can also upload files from inside the app.)
"""

import argparse
import sys
from pathlib import Path

from src import vector_store


def main():
    parser = argparse.ArgumentParser(description="Add a document to the BESS knowledge base.")
    parser.add_argument("file", help="Path to a .pptx, .pdf or .docx file")
    parser.add_argument("--type", default="Research",
                        choices=["Research", "Policy", "Tender", "Regulation", "Market Report", "Other"])
    parser.add_argument("--date", default="", help="Document date, e.g. 2026-05")
    args = parser.parse_args()

    path = Path(args.file)
    if not path.exists():
        sys.exit(f"File not found: {path}\nCheck the name and that it is inside data/uploads.")

    print(f"Reading {path.name} ... (the first run also downloads a small search model, ~80 MB)")
    count = vector_store.add_document(path, doc_type=args.type, doc_date=args.date)
    print(f"Done. Added {count} chunks from {path.name}.")
    print("\nDocuments now in the knowledge base:")
    for d in vector_store.list_documents():
        print(f"  - {d['source']}  ({d['doc_type']}, {d['doc_date']}, {d['chunks']} chunks)")


if __name__ == "__main__":
    main()
