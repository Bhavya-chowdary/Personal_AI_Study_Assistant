
from pathlib import Path
import sqlite3

from fastapi import APIRouter, HTTPException

from backend.vectorstore.chroma_store import collection

router = APIRouter()

DB_PATH = Path("storage/studymate.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@router.get("")
def list_documents():
    """Return all uploaded documents."""

    try:
        with get_db_connection() as conn:
            rows = conn.execute("""
                SELECT
                    d.id,
                    d.filename,
                    d.file_size,
                    d.status,
                    d.uploaded_at,
                    COUNT(p.id) AS page_count
                FROM documents d
                LEFT JOIN document_pages p
                    ON d.id = p.document_id
                GROUP BY d.id
                ORDER BY d.uploaded_at DESC
            """).fetchall()

        return {
            "total": len(rows),
            "documents": [dict(row) for row in rows]
        }

    except sqlite3.Error as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}")
def get_document(document_id: int):
    """Return details for one document."""

    with get_db_connection() as conn:
        row = conn.execute("""
            SELECT
                d.id,
                d.filename,
                d.file_size,
                d.status,
                d.uploaded_at,
                d.file_path,
                COUNT(p.id) AS page_count
            FROM documents d
            LEFT JOIN document_pages p
                ON d.id = p.document_id
            WHERE d.id = ?
            GROUP BY d.id
        """, (document_id,)).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Document not found")

    document = dict(row)
    file_path = document.pop("file_path")

    try:
        result = collection.get(
            where={"document_id": str(document_id)},
            include=[]
        )
        document["chunk_count"] = len(result.get("ids", []))
    except Exception:
        document["chunk_count"] = None

    document["file_exists"] = (
        Path(file_path).exists() if file_path else False
    )

    return document


@router.delete("/{document_id}")
def delete_document(document_id: int):
    """Delete document vectors, extracted pages, metadata and PDF."""

    with get_db_connection() as conn:
        row = conn.execute("""
            SELECT file_path
            FROM documents
            WHERE id = ?
        """, (document_id,)).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = row["file_path"]

    # Remove vectors from ChromaDB first.
    try:
        collection.delete(
            where={"document_id": str(document_id)}
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Could not delete document vectors: {str(e)}"
        )

    # Remove extracted pages and document metadata.
    try:
        with get_db_connection() as conn:
            conn.execute(
                "DELETE FROM document_pages WHERE document_id = ?",
                (document_id,)
            )
            conn.execute(
                "DELETE FROM documents WHERE id = ?",
                (document_id,)
            )
            conn.commit()

    except sqlite3.Error as e:
        raise HTTPException(
            status_code=500,
            detail=f"Database deletion failed: {str(e)}"
        )

    # Remove the original PDF from disk.
    if file_path:
        try:
            Path(file_path).unlink(missing_ok=True)
        except OSError as e:
            return {
                "message": "Document records and vectors deleted, but PDF cleanup failed.",
                "document_id": document_id,
                "cleanup_error": str(e)
            }

    return {
        "message": "Document deleted successfully",
        "document_id": document_id
    }
