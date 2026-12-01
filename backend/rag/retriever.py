
import re

from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder

from backend.vectorstore.chroma_store import collection
from backend.vectorstore.embeddings import embedding_service


# Load reranking model once
_reranker = None


def get_reranker():

    global _reranker

    if _reranker is None:
        _reranker = CrossEncoder(
            "cross-encoder/ms-marco-MiniLM-L-6-v2"
        )

    return _reranker


def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())


def search_documents(
    question: str,
    top_k: int = 3,
    document_id: int | None = None
):

    if collection.count() == 0:
        return []

    where_filter = None

    if document_id is not None:
        where_filter = {
            "document_id": str(document_id)
        }

    # 1. Get candidate chunks for keyword search
    all_chunks = collection.get(
        where=where_filter,
        include=["documents", "metadatas"]
    )

    if not all_chunks["documents"]:
        return []

    documents = all_chunks["documents"]
    metadatas = all_chunks["metadatas"]
    ids = all_chunks["ids"]

    # 2. BM25 keyword search
    tokenized_corpus = [tokenize(text) for text in documents]

    bm25 = BM25Okapi(tokenized_corpus)

    keyword_scores = bm25.get_scores(tokenize(question))

    keyword_ranking = sorted(
        range(len(keyword_scores)),
        key=lambda i: keyword_scores[i],
        reverse=True
    )

    # 3. Semantic search
    question_embedding = embedding_service.generate_embeddings(
        [question]
    )[0]

    semantic_results = collection.query(
        query_embeddings=[question_embedding],
        n_results=min(top_k * 5, len(documents)),
        where=where_filter,
        include=["documents", "metadatas", "distances"]
    )

    # 4. Combine rankings using RRF
    rrf_scores = {}
    candidates = {}

    def add_candidate(chunk_id, text, metadata, rank):

        rrf_scores[chunk_id] = (
            rrf_scores.get(chunk_id, 0) + 1 / (60 + rank)
        )

        candidates[chunk_id] = {
            "id": chunk_id,
            "text": text,
            **metadata
        }

    for rank, index in enumerate(keyword_ranking[:top_k * 5], start=1):

        add_candidate(
            ids[index],
            documents[index],
            metadatas[index],
            rank
        )

    for rank, chunk_id in enumerate(
        semantic_results["ids"][0], start=1
    ):

        index = ids.index(chunk_id)

        add_candidate(
            chunk_id,
            documents[index],
            metadatas[index],
            rank
        )

    ranked_ids = sorted(
        rrf_scores,
        key=lambda chunk_id: rrf_scores[chunk_id],
        reverse=True
    )

    # 5. Keep the best candidates for reranking
    candidate_ids = ranked_ids[:top_k * 5]

    reranker = get_reranker()

    pairs = [
        (question, candidates[chunk_id]["text"])
        for chunk_id in candidate_ids
    ]

    rerank_scores = reranker.predict(pairs)

    reranked = sorted(
        zip(candidate_ids, rerank_scores),
        key=lambda item: float(item[1]),
        reverse=True
    )

    # 6. Return final top-k results
    results = []

    for chunk_id, score in reranked[:top_k]:

        chunk = candidates[chunk_id]

        results.append({
            "text": chunk["text"],
            "document_id": chunk["document_id"],
            "filename": chunk["filename"],
            "page_number": chunk["page_number"],
            "chunk_index": chunk["chunk_index"],
            "rerank_score": float(score)
        })

    return results
