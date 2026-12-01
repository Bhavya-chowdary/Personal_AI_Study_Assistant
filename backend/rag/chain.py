
from backend.rag.graph import run_rag_graph


def generate_rag_answer(
    question: str,
    top_k: int = 3,
    document_id: int | None = None
):

    return run_rag_graph(
        question=question,
        top_k=top_k,
        document_id=document_id
    )
