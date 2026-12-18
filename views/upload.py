"""Document Upload - add files to the knowledge base and ask questions about them."""

from datetime import date

import streamlit as st

from src import config, stats, vector_store
from src.llm import LLMError
from src.rag import answer_question

st.header("Document Upload")
st.caption("Add government guidelines, tenders, regulations or research reports. "
           "Each file is read, split into passages and added to the searchable knowledge base.")

# ---------------------------------------------------------------------------
# 1. Upload
# ---------------------------------------------------------------------------
with st.form("upload_form", clear_on_submit=True):
    files = st.file_uploader("Choose PDF, PowerPoint or Word files",
                             type=["pdf", "pptx", "docx"], accept_multiple_files=True)
    c1, c2 = st.columns(2)
    doc_type = c1.selectbox("Document type", config.DOC_TYPES, index=1)
    doc_date = c2.text_input("Document date (e.g. 2025-06)",
                             help="Used to tell older policies from newer ones.",
                             placeholder=date.today().strftime("%Y-%m"))
    submitted = st.form_submit_button("Process documents", type="primary")

if submitted and files:
    for f in files:
        status = st.status(f"Processing {f.name}...", expanded=False)
        try:
            path = config.UPLOAD_DIR / f.name
            path.write_bytes(f.getbuffer())
            count = vector_store.add_document(path, doc_type=doc_type, doc_date=doc_date.strip())
            stats.record_upload(f.name, doc_type)
            status.update(label=f"✅ {f.name}: added {count} passages", state="complete")
        except Exception as e:  # show any problem without crashing the page
            status.update(label=f"❌ {f.name}: {e}", state="error")
elif submitted:
    st.warning("Please choose at least one file first.")

# ---------------------------------------------------------------------------
# 2. Uploaded documents
# ---------------------------------------------------------------------------
st.subheader("Documents in the knowledge base")
docs = vector_store.list_documents()
if not docs:
    st.info("No documents yet.")
    st.stop()

st.dataframe(
    [{"Document": d["source"], "Type": d["doc_type"], "Date": d["doc_date"],
      "Passages": d["chunks"], "Status": "✅ Indexed"} for d in docs],
    width="stretch", hide_index=True,
)

# ---------------------------------------------------------------------------
# 3. Ask about one document
# ---------------------------------------------------------------------------
st.subheader("Analyse a document")
target = st.selectbox("Document", [d["source"] for d in docs])

quick = {
    "Summarise": "Summarise this document.",
    "Eligibility": "What are the eligibility conditions?",
    "Funding structure": "What is the funding structure?",
    "Implementation conditions": "What are the important implementation conditions?",
    "Financial implications": "What are the financial implications?",
    "Lender watch-points": "What should a lender pay attention to in this document?",
}
cols = st.columns(len(quick))
clicked = None
for col, (label, q) in zip(cols, quick.items()):
    if col.button(label, width="stretch"):
        clicked = q

typed = st.text_input("Or ask your own question about this document")
ask = st.button("Ask")
question = clicked or (typed if ask and typed else None)

if question:
    st.markdown(f"**Q: {question}**")
    with st.spinner(f"Reading {target}..."):
        try:
            answer, _ = answer_question(f"{question} (Answer about the document {target}.)",
                                        sources=[target])
            stats.record_question()
            st.markdown(answer)
        except LLMError as e:
            st.error(str(e))
