
from backend.database.db import get_connection
from backend.ingestion.chunker import create_chunks
from backend.vectorstore.chroma_store import store_chunks


def index_document(document_id):

    # 1. Get document metadata
    with get_connection() as connection:

        document = connection.execute(
            """
            SELECT id, filename, status
            FROM documents
            WHERE id = ?
            """,
            (document_id,)
        ).fetchone()

        if not document:
            raise ValueError("Document not found")

        # 2. Get extracted page text
        pages = connection.execute(
            """
            SELECT page_number, page_text
            FROM document_pages
            WHERE document_id = ?
            ORDER BY page_number
            """,
            (document_id,)
        ).fetchall()

    if not pages:
        raise ValueError("No extracted pages found")

    extracted_pages = [
        {
            "page_number": page["page_number"],
            "page_text": page["page_text"]
        }
        for page in pages
    ]

    # 3. Generate chunks
    chunks = create_chunks(extracted_pages)

    if not chunks:
        raise ValueError("No text chunks generated")

    # 4. Generate embeddings and store in ChromaDB
    total_chunks = store_chunks(
        document_id=document_id,
        filename=document["filename"],
        chunks=chunks
    )

    # 5. Update document status
    with get_connection() as connection:

        connection.execute(
            """
            UPDATE documents
            SET status = 'indexed'
            WHERE id = ?
            """,
            (document_id,)
        )

        connection.commit()

    return {
        "document_id": document_id,
        "filename": document["filename"],
        "total_chunks": total_chunks,
        "status": "indexed"
    }
