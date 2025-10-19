from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import Dict, Any
import logging
from contextlib import asynccontextmanager

from app.database import get_db, create_tables
from app.schemas import QueryRequest, QueryResponse
from app.unified_advisor import UnifiedPhoneAdvisor
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Samsung Phone Advisor API...")
    
    try:
        create_tables()
        logger.info("Database tables created/verified")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
    
    yield
    
    logger.info("Shutting down Samsung Phone Advisor API...")

app = FastAPI(
    title="Samsung Phone Advisor API",
    description="Smart assistant for Samsung smartphone recommendations using RAG and Multi-Agent systems",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_unified_advisor(db: Session = Depends(get_db)) -> UnifiedPhoneAdvisor:
    return UnifiedPhoneAdvisor(db)

@app.post("/ask", response_model=QueryResponse)
async def ask_question(
    request: QueryRequest,
    advisor: UnifiedPhoneAdvisor = Depends(get_unified_advisor)
):
    try:
        logger.info(f"Received query: {request.question}")
        
        result = advisor.process_query(request.question)
        
        return QueryResponse(
            answer=result.get('answer', '')
        )
        
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "Samsung Phone Advisor API is running"
    }

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return {"error": exc.detail, "detail": f"HTTP {exc.status_code}"}

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return {
        "error": "Internal server error",
        "detail": "An unexpected error occurred while processing your request"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG
    )