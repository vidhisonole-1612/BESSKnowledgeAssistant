"""Dashboard - overview of the knowledge base and recent activity."""

import streamlit as st

from src import stats, vector_store

st.title("BESS Intelligence Assistant")
st.caption("An AI research analyst for Battery Energy Storage System (BESS) financing: "
           "ask questions, analyse policies and tenders, and generate lender-oriented briefs.")

docs = vector_store.list_documents()
data = stats.get_stats()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Documents indexed", len(docs))
c2.metric("Searchable passages", sum(d["chunks"] for d in docs))
c3.metric("Questions answered", data.get("questions_asked", 0))
c4.metric("Research briefs", len(data.get("briefs", [])))

st.divider()
left, right = st.columns(2)

with left:
    st.subheader("Documents in the knowledge base")
    if docs:
        for d in docs[:8]:
            st.markdown(f"📄 **{d['source']}**  \n"
                        f"<small>{d['doc_type']} · dated {d['doc_date']} · {d['chunks']} passages</small>",
                        unsafe_allow_html=True)
    else:
        st.info("No documents yet. Start with Document Upload.")

with right:
    st.subheader("Recent research briefs")
    briefs = data.get("briefs", [])
    if briefs:
        for b in briefs[:6]:
            st.markdown(f"📝 **{b['title']}**  \n<small>{b['when']}</small>", unsafe_allow_html=True)
    else:
        st.info("No briefs generated yet.")

st.divider()
st.subheader("Get started")
a, b, c = st.columns(3)
with a:
    st.page_link("views/assistant.py", label="Ask a BESS question", icon="💬")
with b:
    st.page_link("views/upload.py", label="Upload a policy or tender", icon="📤")
with c:
    st.page_link("views/briefs.py", label="Generate a research brief", icon="📝")
