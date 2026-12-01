"""
rag.py - Ties everything together: question -> search -> AI answer.

RAG = Retrieval-Augmented Generation:
  1. Retrieval: find the most relevant passages in the knowledge base.
  2. Augmented: attach those passages to the question.
  3. Generation: the AI writes an answer using only those passages.
"""

from src import config, llm, prompts, vector_store


def answer_question(question: str, history: list[dict] | None = None,
                    show_sources: bool = config.SHOW_SOURCES_DEFAULT,
                    sources: list[str] | None = None) -> tuple[str, list[dict]]:
    """
    Returns (answer_text, retrieved_chunks).
    history = earlier chat turns, so follow-up questions like "and the risks?" make sense.
    sources = optionally limit the search to specific file names.
    """
    history = history or []

    # For short follow-ups, include the previous question so the search has context.
    search_query = question
    if history and len(question.split()) < 8:
        last_user = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
        search_query = f"{last_user} {question}"

    chunks = vector_store.search(search_query, k=config.TOP_K, sources=sources)

    # Keep the last 4 turns of plain conversation (without old extracts) to save tokens.
    recent = [{"role": m["role"], "content": m["content"]} for m in history[-4:]]
    messages = recent + [{"role": "user", "content": prompts.build_user_message(question, chunks)}]

    answer = llm.chat(prompts.build_system_prompt(show_sources), messages)
    return answer, chunks
