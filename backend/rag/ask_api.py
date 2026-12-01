
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.rag.chain import generate_rag_answer

router = APIRouter()


class AskRequest(BaseModel):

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


@router.post("/ask")
def ask_question(request: AskRequest):

    try:

        result = generate_rag_answer(
            question=request.question,
            top_k=request.top_k,
            document_id=request.document_id
        )

        return {
            "question": request.question,
            "answer": result["answer"],
            "sources": result["sources"]
        }

    except ValueError as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Unable to generate an answer. Check backend logs."
        )
