"""Knowledge Base - see and manage every indexed document."""

import streamlit as st

from src import config, vector_store

st.header("Knowledge Base")
st.caption("Every document the assistant can draw on. Answers are grounded only in these files.")

docs = vector_store.list_documents()
if not docs:
    st.info("The knowledge base is empty. Add documents on the Document Upload page.")
    st.stop()

c1, c2 = st.columns(2)
c1.metric("Documents", len(docs))
c2.metric("Searchable passages", sum(d["chunks"] for d in docs))

for d in docs:
    with st.expander(f"📄 {d['source']}  ·  {d['doc_type']}  ·  dated {d['doc_date']}"):
        st.write(f"**Passages:** {d['chunks']}")

        # Preview a few passages so users can see what was extracted.
        sample = vector_store.get_collection().get(where={"source": d["source"]}, limit=3,
                                                    include=["documents", "metadatas"])
        for text, meta in zip(sample["documents"], sample["metadatas"]):
            st.caption(f"{meta['location']} {meta['page']}: {text[:300]}...")

        confirm = st.checkbox("I want to remove this document", key=f"c_{d['source']}")
        if st.button("Remove from knowledge base", key=f"d_{d['source']}", disabled=not confirm):
            vector_store.delete_document(d["source"])
            (config.UPLOAD_DIR / d["source"]).unlink(missing_ok=True)
            st.success(f"Removed {d['source']}.")
            st.rerun()
