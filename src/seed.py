"""
seed.py - Loads the starter documents in the knowledge/ folder into the
knowledge base, using the type and date listed in knowledge/manifest.json.

Hosted servers (such as Streamlit Community Cloud) start with an empty
knowledge base each time they restart, so the app calls this on start-up.
Documents that are already indexed are skipped, so it is quick after the
first run.
"""

import json

from src import config, vector_store


def load_seed_documents() -> list[str]:
    manifest_path = config.KNOWLEDGE_DIR / "manifest.json"
    if not manifest_path.exists():
        return []
    manifest = json.loads(manifest_path.read_text())
    already_indexed = {d["source"] for d in vector_store.list_documents()}

    added = []
    for entry in manifest:
        path = config.KNOWLEDGE_DIR / entry["file"]
        if entry["file"] in already_indexed or not path.exists():
            continue
        vector_store.add_document(path, doc_type=entry.get("type", "Research"),
                                  doc_date=entry.get("date", ""))
        added.append(entry["file"])
    return added
