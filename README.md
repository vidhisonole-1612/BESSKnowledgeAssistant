# StorIQ – BESS Intelligence Assistant

A GenAI research assistant that helps a cleantech lending team understand **Battery Energy Storage System (BESS)** projects: technology, policy, tenders, economics and risk.

It answers questions, analyses uploaded policy and tender documents, and drafts structured, lender-oriented research briefs, grounded only in a controlled set of documents.

> **Status:** working prototype (proof of concept), built with AI-assisted development as a follow-on to BESS sector research conducted during a summer internship with a cleantech fund. It is research and decision support, not credit, legal or investment advice.

---

## What it does

| Feature | Description |
|---|---|
| **Knowledge Assistant** | Chat interface for questions such as *"What are the major risks a lender should consider in a BESS project?"* |
| **Document Upload & Analysis** | Upload PDF, PowerPoint or Word files (policies, tenders, reports). One-click summaries, eligibility, funding structure and lender watch-points |
| **Lender-oriented insights** | Answers structured around project economics, bankability, credit risks and due-diligence gaps where relevant |
| **Research Brief Generator** | 10-section internal brief (executive summary → lender considerations → sources), exportable to Word |
| **Knowledge Base** | View, preview and remove indexed documents |

### Reliability rules built into every answer
- Answers only from retrieved passages; says **"not covered in the knowledge base"** instead of guessing
- **Flags conflicting figures** between documents rather than silently picking one
- Notes document dates and reminds users to verify current policy
- Optional **source references** (document and slide/page) to verify any answer

## How it works (RAG)

```
Upload document → extract text (per slide/page) → split into passages
              → embed and store in ChromaDB (local vector database)

Question → retrieve the most relevant passages → send to the LLM with
           strict grounding rules → answer (optionally with sources)
```

## Tech stack

| Layer | Tool |
|---|---|
| Interface | Streamlit |
| Vector database | ChromaDB (built-in local embedding model) |
| LLM | Open-source `gpt-oss-120b` via Groq free tier, with automatic fallback to `gpt-oss-20b`; provider is switchable (Groq / Gemini / Ollama) in one line |
| Document parsing | python-pptx, PyMuPDF, python-docx |
| Export | python-docx |

Running cost: **₹0** (free-tier LLM, everything else open source and local).

## Project structure

```
app.py                  # navigation + loads starter documents
knowledge/              # starter documents and manifest (type, date)
views/                  # Dashboard, Assistant, Upload, Briefs, Knowledge Base
src/config.py           # all settings (model, retrieval size, display)
src/document_loader.py  # reads PPTX / PDF / DOCX into labelled chunks
src/vector_store.py     # ChromaDB: add, search, list, delete
src/rag.py              # question → retrieve → answer
src/prompts.py          # grounding and lender-analysis rules
src/llm.py              # LLM calls, error handling, rate-limit fallback
src/brief_generator.py  # research briefs + Word export
src/stats.py            # dashboard counters
src/seed.py             # indexes knowledge/ on start-up
ingest.py               # add a document from the command line
```

## Run it locally

Requires **Python 3.12 or 3.13** (not 3.14+ yet, because a ChromaDB dependency lags behind).

```bash
python3.13 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then add your free Groq key from console.groq.com
streamlit run app.py
```

On start-up the app automatically indexes the starter documents in `knowledge/` (listed with their type and date in `knowledge/manifest.json`). Add more on the **Document Upload** page.

## Deploy (Streamlit Community Cloud, free)

1. Sign in at share.streamlit.io with GitHub and choose **Create app**.
2. Repository: this repo · Branch: `bess` · Main file: `app.py`.
3. **Advanced settings:** Python **3.13**, and under **Secrets** add `GROQ_API_KEY = "your_key"`.
4. Deploy. The first start takes a few minutes while the starter documents are indexed.

Note: hosted storage is temporary, so documents uploaded through the app are cleared when the app restarts. Starter documents in `knowledge/` reload automatically.

## Limitations

- Runs locally as a single-user app with no login
- Free-tier LLM rate limits (roughly 1–2 questions per minute)
- Documents are sent to a third-party LLM API; not suitable for confidential data without an enterprise agreement
- Cannot read text inside images or scanned PDFs (no OCR); Excel not supported
- Knowledge is only as current as the uploaded documents
- Not formally evaluated on a large question set

## Possible next steps

- Hosted deployment with authentication for team use
- Enterprise LLM with data-protection terms
- Evaluation set of real lender questions to measure accuracy
- **Agentic extension:** monitor government portals for new BESS tenders and policies, ingest them automatically and alert the team
