"""
FastAPI Backend Server

Main entry point for the RAG demo with LangGraph + GrowthBook A/B testing.
Loads stock data on startup, exposes chat endpoint with A/B test strategy selection.
"""

import os
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from indexer import get_indexer
from rag_graph import create_rag_graph
import gb_config
from gb_config import get_rag_strategy, log_metric

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Global state
indexer = None
rag_graph = None


class HistoryMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    session_id: str
    history: list[HistoryMessage] = []


class FeedbackRequest(BaseModel):
    session_id: str
    message_id: str
    rating: str | None  # "up", "down", or null (retract)
    message_count: int = 0


class SourceInfo(BaseModel):
    ticker: str
    date: str
    close: float | None = None


class ChatResponse(BaseModel):
    response: str
    strategy: str
    sources: list[SourceInfo]
    retrieval_time_ms: float
    generation_time_ms: float
    total_time_ms: float


class HealthResponse(BaseModel):
    status: str
    message: str
    rag_ready: bool


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize RAG system on startup."""
    logger.info("Starting RAG backend server...")

    try:
        startup_start = time.time()

        csv_path = os.path.join(os.path.dirname(__file__), "top_companies_20y_daily_combined.csv")
        if not Path(csv_path).exists():
            raise FileNotFoundError(f"Stock data CSV not found at {csv_path}")

        logger.info(f"Loading and indexing data from {csv_path}...")
        global indexer, rag_graph

        indexer = get_indexer(csv_path)
        rag_graph = create_rag_graph(indexer.faiss_index, indexer.documents, indexer.df)

        # Initialize GrowthBook client
        await gb_config.initialize()

        startup_time = time.time() - startup_start
        logger.info(f"RAG system initialized in {startup_time:.2f}s")

        yield

        logger.info("Shutting down RAG backend server...")
        await gb_config.close()

    except Exception as e:
        logger.error(f"Error during startup: {e}")
        raise


app = FastAPI(
    title="RAG Demo with LangGraph + GrowthBook",
    description="Stock data RAG with A/B tested retrieval strategies",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="ok",
        message="RAG backend is running",
        rag_ready=indexer is not None and rag_graph is not None,
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat endpoint - uses GrowthBook to A/B test retrieval strategies."""
    total_start = time.time()

    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    if indexer is None or rag_graph is None:
        raise HTTPException(status_code=503, detail="RAG system not ready")

    try:
        # Get A/B test strategy from GrowthBook
        strategy = await get_rag_strategy(request.session_id)
        logger.info(f"Session {request.session_id[:8]}...: strategy='{strategy}'")

        # Build conversation history for context
        history = [
            {"role": m.role, "content": m.content}
            for m in request.history[-10:]  # last 10 turns max
        ]

        # Run the RAG pipeline
        result = rag_graph.run(request.message, strategy=strategy, history=history)

        # Extract sources
        sources = [
            SourceInfo(
                ticker=doc.metadata.get("ticker", "N/A"),
                date=doc.metadata.get("date", "N/A"),
                close=doc.metadata.get("close"),
            )
            for doc in result["retrieved_docs"]
        ]

        total_time_ms = (time.time() - total_start) * 1000

        # Track metrics via GrowthBook ingestion API
        await log_metric("query_completed", properties={
            "latency_ms": round(total_time_ms),
            "retrieval_ms": round(result["retrieval_time_ms"]),
            "generation_ms": round(result["generation_time_ms"]),
        }, attributes={"session_id": request.session_id})
        await log_metric("query_latency_ms", properties={"latency_ms": round(total_time_ms)}, attributes={"session_id": request.session_id})
        await log_metric("retrieval_time_ms", properties={"retrieval_ms": round(result["retrieval_time_ms"])}, attributes={"session_id": request.session_id})

        logger.info(
            f"Query processed in {total_time_ms:.0f}ms "
            f"(retrieval: {result['retrieval_time_ms']:.0f}ms, "
            f"generation: {result['generation_time_ms']:.0f}ms)"
        )

        return ChatResponse(
            response=result["response"],
            strategy=strategy,
            sources=sources,
            retrieval_time_ms=result["retrieval_time_ms"],
            generation_time_ms=result["generation_time_ms"],
            total_time_ms=total_time_ms,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing request: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/feedback")
async def submit_feedback(request: FeedbackRequest):
    """Record user feedback (thumbs up/down) and conversation depth."""
    strategy = await get_rag_strategy(request.session_id)

    # Send feedback event to GrowthBook ingestion API
    if request.rating == "up":
        await log_metric("response_feedback_up", properties={
            "message_count": request.message_count,
        }, attributes={"session_id": request.session_id})
    elif request.rating == "down":
        await log_metric("response_feedback_down", properties={
            "message_count": request.message_count,
        }, attributes={"session_id": request.session_id})
    await log_metric("conversation_depth", properties={"depth": request.message_count}, attributes={"session_id": request.session_id})

    logger.info(
        f"Feedback | session={request.session_id[:8]} | "
        f"strategy={strategy} | rating={request.rating} | "
        f"msg_count={request.message_count}"
    )

    return {"status": "ok"}


@app.get("/")
async def root():
    return {
        "name": "RAG Demo with LangGraph + GrowthBook",
        "version": "1.0.0",
        "docs": "/docs",
    }


if __name__ == "__main__":
    host = os.getenv("SERVER_HOST", "0.0.0.0")
    port = int(os.getenv("SERVER_PORT", "8000"))
    uvicorn.run("server:app", host=host, port=port, reload=False, log_level="info")
