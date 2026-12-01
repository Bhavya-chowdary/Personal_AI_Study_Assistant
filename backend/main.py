
from fastapi import FastAPI

from backend.core.config import settings
from backend.api.health import router as health_router
from backend.api.chat import router as chat_router
from backend.ingestion.upload import router as upload_router
from backend.ingestion.process import router as process_router
from backend.ingestion.index_api import router as index_router
from backend.ingestion.document_api import router as document_router
from backend.rag.search_api import router as search_router
from backend.rag.ask_api import router as ask_router


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered academic knowledge assistant"
)


# Health
app.include_router(
    health_router,
    prefix=settings.API_PREFIX,
    tags=["Health"]
)

# Document upload
app.include_router(
    upload_router,
    prefix=settings.API_PREFIX + "/documents",
    tags=["Documents"]
)

# Document processing
app.include_router(
    process_router,
    prefix=settings.API_PREFIX + "/documents",
    tags=["Documents"]
)

# Document indexing
app.include_router(
    index_router,
    prefix=settings.API_PREFIX + "/documents",
    tags=["Documents"]
)

# Document management: list, details, delete
app.include_router(
    document_router,
    prefix=settings.API_PREFIX + "/documents",
    tags=["Documents"]
)

# Search
app.include_router(
    search_router,
    prefix=settings.API_PREFIX,
    tags=["Semantic Search"]
)

# Persistent chat history
app.include_router(
    chat_router,
    prefix=settings.API_PREFIX,
    tags=["Chat History"]
)

# RAG question answering
app.include_router(
    ask_router,
    prefix=settings.API_PREFIX,
    tags=["RAG Question Answering"]
)


@app.get("/")
def root():
    return {
        "message": "Welcome to AI StudyMate",
        "version": settings.APP_VERSION
    }
