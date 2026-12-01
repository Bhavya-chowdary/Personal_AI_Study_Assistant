
import chromadb

from backend.vectorstore.embeddings import embedding_service
from backend.core.config import settings


client = chromadb.PersistentClient(
    path=settings.CHROMA_DIR
)


collection = client.get_or_create_collection(
    name="study_materials",
    metadata={"hnsw:space": "cosine"}
)


def store_chunks(document_id, filename, chunks):

    if not chunks:
        return 0

    # Remove previous vectors for this document
    document_filter = {
        "document_id": str(document_id)
    }

    existing = collection.get(
        where=document_filter
    )

    if existing["ids"]:
        collection.delete(
            ids=existing["ids"]
        )

    texts = [chunk["text"] for chunk in chunks]

    embeddings = embedding_service.generate_embeddings(texts)

    ids = [
        f"doc_{document_id}_page_{chunk['page_number']}_chunk_{chunk['chunk_index']}"
        for chunk in chunks
    ]

    metadatas = [
        {
            "document_id": str(document_id),
            "filename": filename,
            "page_number": chunk["page_number"],
            "chunk_index": chunk["chunk_index"]
        }
        for chunk in chunks
    ]

    collection.add(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(chunks)
