from langchain_ollama import ChatOllama

from app.config import CHAT_MODEL, OLLAMA_BASE_URL, TOP_K, VECTORSTORE_DIR
from app.services.embedding_service import load_index


def _build_prompt(context: str, question: str) -> str:
    return (
        "You are a senior software engineer. "
        "Answer only from the provided code context. "
        "If information is missing, say you cannot find it in the uploaded code.\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {question}\n"
        "Answer:"
    )


def ask_project(project_id: str, question: str, top_k: int = TOP_K) -> dict:
    persist_dir = VECTORSTORE_DIR / project_id
    if not persist_dir.exists():
        raise FileNotFoundError(f"No index found for project '{project_id}'")

    vectorstore = load_index(persist_dir)
    docs = vectorstore.similarity_search(question, k=top_k)

    if not docs:
        return {"answer": "I could not find relevant code context for this question.", "sources": []}

    context_parts = []
    sources = []
    for doc in docs:
        source = doc.metadata.get("source", "unknown")
        snippet = doc.page_content[:350]
        context_parts.append(f"File: {source}\n{doc.page_content}")
        sources.append({"path": source, "snippet": snippet})

    llm = ChatOllama(model=CHAT_MODEL, base_url=OLLAMA_BASE_URL, temperature=0.1)
    prompt = _build_prompt("\n\n".join(context_parts), question)
    result = llm.invoke(prompt)

    answer_text = getattr(result, "content", str(result))
    return {"answer": answer_text, "sources": sources}

