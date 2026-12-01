from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health_check():

    return {
        "status": "healthy",
        "application": "AI StudyMate",
        "message": "Application is running successfully"
    }
