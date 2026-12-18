"""
config.py - All settings for the BESS Intelligence Assistant in one place.

To change how the app behaves (which AI model, how many passages to retrieve,
whether to show sources), edit the values here. You should not need to touch
the other files for routine changes.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Read secret keys from the .env file in the project folder.
load_dotenv()

# ---------------------------------------------------------------------------
# Folders
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent      # the project folder
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"        # original documents live here
CHROMA_DIR = DATA_DIR / "chroma_db"      # the searchable knowledge base
BRIEFS_DIR = DATA_DIR / "briefs"         # saved research briefs
STATS_FILE = DATA_DIR / "app_stats.json" # dashboard counters
KNOWLEDGE_DIR = BASE_DIR / "knowledge"  # starter documents shipped with the app

for folder in (UPLOAD_DIR, CHROMA_DIR, BRIEFS_DIR):
    folder.mkdir(parents=True, exist_ok=True)



def get_secret(name: str):
    """Read a secret from the .env file (local) or Streamlit Cloud's Secrets (hosted)."""
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st
        return st.secrets.get(name)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# AI model (LLM) settings
# ---------------------------------------------------------------------------
# Switch provider by changing ONE line: "groq", "gemini" or "ollama".
LLM_PROVIDER = "groq"

PROVIDERS = {
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "api_key_env": "GROQ_API_KEY",
        "model": "openai/gpt-oss-120b",
        # Used automatically if the main model hits its free-tier limit.
        # Each Groq model has its own separate limit, so this doubles capacity.
        "fallback_model": "openai/gpt-oss-20b",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "api_key_env": "GEMINI_API_KEY",
        "model": "gemini-2.5-flash",
        "fallback_model": None,
    },
    "ollama": {  # runs on your own laptop, no key needed
        "base_url": "http://localhost:11434/v1",
        "api_key_env": None,
        "model": "llama3.1:8b",
        "fallback_model": None,
    },
}

TEMPERATURE = 0.2           # low = factual and consistent, high = creative
MAX_ANSWER_TOKENS = 2500    # upper limit on chat answer length
MAX_BRIEF_TOKENS = 3500     # upper limit on research brief length

# ---------------------------------------------------------------------------
# Knowledge base (RAG) settings
# ---------------------------------------------------------------------------
COLLECTION_NAME = "bess_knowledge"
TOP_K = 5                  # passages handed to the AI per chat question
BRIEF_TOP_K = 8            # passages used for a research brief
MAX_CHUNK_CHARS = 1800     # long pages are split into pieces of about this size
CHUNK_OVERLAP = 200        # characters repeated between pieces, so ideas are not cut in half
MIN_CHUNK_CHARS = 40       # ignore near-empty slides (title-only, blank)

DOC_TYPES = ["Research", "Policy", "Tender", "Regulation", "Market Report", "Other"]

# ---------------------------------------------------------------------------
# Display settings
# ---------------------------------------------------------------------------
# False = answers do NOT mention slide/page numbers.
# You can still switch sources on from the sidebar during a demo.
SHOW_SOURCES_DEFAULT = False
