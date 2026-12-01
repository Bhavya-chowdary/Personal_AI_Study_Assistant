
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.rag.retriever import search_documents

router = APIRouter()


class SearchRequest(BaseModel):

    question: str = Field(
        min_length=3,
        max_length=1000
    )

    top_k: int = Field(
        default=3,
        ge=1,
        le=10
    )

    document_id: int | None = Field(
        default=None,
        gt=0
    )


@router.post("/search")
def search(request: SearchRequest):

    try:

        results = search_documents(
            question=request.question,
            top_k=request.top_k,
            document_id=request.document_id
        )

        return {
            "question": request.question,
            "total_results": len(results),
            "results": results
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Search failed. Check the backend logs."
        )
