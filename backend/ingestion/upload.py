
import hashlib
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from backend.core.config import settings
from backend.database.db import (
    get_connection,
    initialize_database
)

router = APIRouter()

MAX_FILE_SIZE = settings.MAX_FILE_SIZE_MB * 1024 * 1024


@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):

    # 1. Validate file extension
    if Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # 2. Read file contents
    content = await file.read(MAX_FILE_SIZE + 1)

    # 3. Validate file size
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"Maximum file size is {settings.MAX_FILE_SIZE_MB} MB"
        )

    # 4. Validate PDF signature
    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

    # 5. Generate SHA256 hash
    file_hash = hashlib.sha256(content).hexdigest()

    # 6. Initialize database
    initialize_database()

    # 7. Check for duplicate documents
    with get_connection() as connection:

        existing = connection.execute(
            "SELECT id, filename FROM documents WHERE file_hash = ?",
            (file_hash,)
        ).fetchone()

        if existing:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "This document has already been uploaded",
                    "document_id": existing["id"],
                    "filename": existing["filename"]
                }
            )

        # 8. Save PDF
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)

        file_path = upload_dir / f"{file_hash}.pdf"
        file_path.write_bytes(content)

        # 9. Save document metadata
        connection.execute(
            """
            INSERT INTO documents
            (filename, file_hash, file_path, file_size, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                file.filename,
                file_hash,
                str(file_path),
                len(content),
                "uploaded"
            )
        )

        connection.commit()

        document_id = connection.execute(
            "SELECT id FROM documents WHERE file_hash = ?",
            (file_hash,)
        ).fetchone()["id"]

    return {
        "message": "PDF uploaded successfully",
        "document_id": document_id,
        "filename": file.filename,
        "file_size_bytes": len(content),
        "status": "uploaded"
    }
