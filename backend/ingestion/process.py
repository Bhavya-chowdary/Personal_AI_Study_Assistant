
from fastapi import APIRouter, HTTPException

from backend.database.db import (
    get_connection,
    initialize_database
)

from backend.ingestion.pdf_processor import extract_pdf_pages

router = APIRouter()


@router.post("/{document_id}/process")
def process_document(document_id: int):

    initialize_database()

    # 1. Find the uploaded document
    with get_connection() as connection:

        document = connection.execute(
            """
            SELECT id, filename, file_path, status
            FROM documents
            WHERE id = ?
            """,
            (document_id,)
        ).fetchone()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # 2. Extract text page by page
    try:
        extracted_pages = extract_pdf_pages(
            document["file_path"]
        )

    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    except Exception:
        raise HTTPException(
            status_code=422,
            detail="Unable to read this PDF"
        )

    # 3. Store extracted pages in SQLite
    with get_connection() as connection:

        connection.execute(
            "DELETE FROM document_pages WHERE document_id = ?",
            (document_id,)
        )

        connection.executemany(
            """
            INSERT INTO document_pages
            (document_id, page_number, page_text)
            VALUES (?, ?, ?)
            """,
            [
                (
                    document_id,
                    page["page_number"],
                    page["page_text"]
                )
                for page in extracted_pages
            ]
        )

        connection.execute(
            """
            UPDATE documents
            SET status = 'extracted'
            WHERE id = ?
            """,
            (document_id,)
        )

        connection.commit()

    # 4. Return processing summary
    return {
        "message": "PDF text extracted successfully",
        "document_id": document_id,
        "filename": document["filename"],
        "total_pages_extracted": len(extracted_pages),
        "status": "extracted"
    }
