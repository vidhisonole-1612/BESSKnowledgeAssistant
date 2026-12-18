"""
app.py - Entry point of the BESS Intelligence Assistant.

Run it from the Terminal with:
    streamlit run app.py

This file only sets up the page navigation. Each screen lives in its own
file inside the views/ folder.
"""

import streamlit as st

from src import seed

st.set_page_config(page_title="BESS Intelligence Assistant", page_icon="🔋", layout="wide")


@st.cache_resource(show_spinner="Loading the knowledge base (the first start takes about a minute)...")
def load_starter_documents():
    """Index the documents in knowledge/ once per app start (needed on hosted servers,
    which start with an empty knowledge base)."""
    return seed.load_seed_documents()


load_starter_documents()

pages = [
    st.Page("views/dashboard.py", title="Dashboard", icon="📊", default=True),
    st.Page("views/assistant.py", title="BESS Knowledge Assistant", icon="💬"),
    st.Page("views/upload.py", title="Document Upload", icon="📤"),
    st.Page("views/briefs.py", title="Research Briefs", icon="📝"),
    st.Page("views/knowledge_base.py", title="Knowledge Base", icon="📚"),
]

with st.sidebar:
    st.markdown("### 🔋 BESS Intelligence")
    st.caption("Research and decision support for cleantech lending")

nav = st.navigation(pages)

with st.sidebar:
    st.divider()
    st.caption("AI-generated research support. Not credit, legal or investment advice. "
               "Verify current policy before relying on it.")

nav.run()
