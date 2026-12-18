"""
stats.py - Simple counters for the Dashboard, saved in data/app_stats.json
so they survive restarting the app.
"""

import json
from datetime import datetime

from src import config


def _load() -> dict:
    try:
        return json.loads(config.STATS_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {"questions_asked": 0, "uploads": [], "briefs": []}


def _save(data: dict) -> None:
    config.STATS_FILE.write_text(json.dumps(data, indent=2))


def _now() -> str:
    return datetime.now().strftime("%d %b %Y, %H:%M")


def record_question() -> None:
    data = _load()
    data["questions_asked"] = data.get("questions_asked", 0) + 1
    _save(data)


def record_upload(file_name: str, doc_type: str) -> None:
    data = _load()
    uploads = [u for u in data.get("uploads", []) if u["file"] != file_name]
    uploads.insert(0, {"file": file_name, "type": doc_type, "when": _now()})
    data["uploads"] = uploads[:20]
    _save(data)


def record_brief(title: str, file_name: str) -> None:
    data = _load()
    data.setdefault("briefs", []).insert(0, {"title": title, "file": file_name, "when": _now()})
    data["briefs"] = data["briefs"][:20]
    _save(data)


def get_stats() -> dict:
    return _load()
