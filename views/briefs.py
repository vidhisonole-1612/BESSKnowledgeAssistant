"""Research Briefs - generate structured, lender-oriented briefs and download them."""

import streamlit as st

from src import config, stats, vector_store
from src.brief_generator import brief_to_docx, generate_brief, save_brief
from src.llm import LLMError

st.header("Research Briefs")
st.caption("Generate a structured internal brief: executive summary, implications, risks, "
           "lender considerations and due-diligence questions.")

docs = vector_store.list_documents()
if not docs:
    st.warning("Add a document on the Document Upload page first.")
    st.stop()

mode = st.radio("Base the brief on", ["A research topic (all documents)", "A specific document"],
                horizontal=True)

if mode.startswith("A research topic"):
    topic = st.text_input("Topic", value="Viability Gap Funding (VGF) for BESS in India")
    sources = None
else:
    doc = st.selectbox("Document", [d["source"] for d in docs])
    focus = st.text_input("Focus (optional)", placeholder="e.g. implications for a project lender")
    topic = f"Analysis of the document '{doc}'" + (f", focusing on {focus}" if focus else "")
    sources = [doc]

if st.button("Generate brief", type="primary") and topic.strip():
    with st.spinner("Drafting the brief (this can take 20-40 seconds)..."):
        try:
            brief, chunks = generate_brief(topic.strip(), sources=sources)
        except LLMError as e:
            st.error(str(e))
            st.stop()
    title = f"Research Brief: {topic.strip()}"
    docx_bytes = brief_to_docx(title, brief)
    file_name = save_brief(title, docx_bytes)
    stats.record_brief(title, file_name)
    st.session_state.last_brief = {"title": title, "text": brief, "docx": docx_bytes, "file": file_name}

if "last_brief" in st.session_state:
    b = st.session_state.last_brief
    st.divider()
    st.download_button("⬇️ Download as Word (.docx)", data=b["docx"], file_name=b["file"],
                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    st.markdown(f"# {b['title']}")
    st.markdown(b["text"])

# ---------------------------------------------------------------------------
# Previously generated briefs
# ---------------------------------------------------------------------------
saved = stats.get_stats().get("briefs", [])
if saved:
    st.divider()
    st.subheader("Previous briefs")
    for i, b in enumerate(saved[:10]):
        path = config.BRIEFS_DIR / b["file"]
        c1, c2 = st.columns([4, 1])
        c1.markdown(f"📝 **{b['title']}**  \n<small>{b['when']}</small>", unsafe_allow_html=True)
        if path.exists():
            c2.download_button("Download", data=path.read_bytes(), file_name=b["file"], key=f"dl{i}")
