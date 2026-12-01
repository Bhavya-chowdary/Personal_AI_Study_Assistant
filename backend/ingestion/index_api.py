
from fastapi import APIRouter, HTTPException

from backend.ingestion.indexer import index_document

router = APIRouter()


@router.post("/{document_id}/index")
def index_pdf(document_id: int):

    try:

        result = index_document(document_id)

        return {
            "message": "Document indexed successfully",
            **result
        }

    except ValueError as error:

        message = str(error)

        status_code = 404 if message == "Document not found" else 422

        raise HTTPException(
            status_code=status_code,
            detail=message
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Document indexing failed. Check the backend logs."
        )
