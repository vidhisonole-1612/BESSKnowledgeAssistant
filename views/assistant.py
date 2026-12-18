"""BESS Knowledge Assistant - chat with the knowledge base."""

import streamlit as st

from src import config, stats, vector_store
from src.llm import LLMError
from src.rag import answer_question

EXAMPLE_QUESTIONS = [
    "Why is LFP preferred over NMC in utility-scale BESS?",
    "What is the difference between MW and MWh?",
    "Explain the VGF scheme for BESS in India.",
    "What are the key revenue models for standalone BESS projects?",
    "What are the major risks a lender should consider when financing a BESS project?",
    "What are the main components of a BESS?",
]

docs = vector_store.list_documents()

with st.sidebar:
    st.metric("Documents in knowledge base", len(docs))
    scope = st.multiselect("Search within (leave empty = all documents)",
                           [d["source"] for d in docs])
    show_sources = st.toggle("Show source references", value=config.SHOW_SOURCES_DEFAULT,
                             help="Off: clean analyst-style answers. On: slide/page citations "
                                  "plus the passages the answer was based on.")
    if st.button("Clear chat"):
        st.session_state.messages = []
        st.rerun()

st.header("BESS Knowledge Assistant")

if not docs:
    st.warning("The knowledge base is empty. Add a document on the Document Upload page first.")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []   # the chat history for this browser session

clicked = None
if not st.session_state.messages:
    st.write("Try a question:")
    cols = st.columns(2)
    for i, q in enumerate(EXAMPLE_QUESTIONS):
        if cols[i % 2].button(q, key=f"ex{i}", width="stretch"):
            clicked = q

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

question = st.chat_input("Ask a question about BESS...") or clicked

if question:
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching the knowledge base and drafting an answer..."):
            try:
                answer, chunks = answer_question(question, history=st.session_state.messages,
                                                 show_sources=show_sources, sources=scope or None)
            except LLMError as e:
                st.error(str(e))
                st.stop()
        st.markdown(answer)
        if show_sources and chunks:
            with st.expander("Passages this answer was based on"):
                for c in chunks:
                    m = c["metadata"]
                    st.markdown(f"**{m['source']} · {m['location']} {m['page']}** "
                                f"(relevance {c['score']})")
                    st.caption(c["text"][:600] + ("..." if len(c["text"]) > 600 else ""))

    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.messages.append({"role": "assistant", "content": answer})
    stats.record_question()
