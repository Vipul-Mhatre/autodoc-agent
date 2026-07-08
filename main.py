import logging
import os
import time
from collections import defaultdict
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.agent import Agent
from app.config import settings
from app.guardrails import Guardrails
from app.models import AgentRequest, AgentResponse, ErrorResponse

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------
class RateLimiter:
    """Simple in-memory token-bucket rate limiter per IP."""

    def __init__(self, rpm: int = None):
        self.rpm = rpm or settings.rate_limit_per_minute
        self._buckets: dict = defaultdict(lambda: {"tokens": self.rpm, "reset": time.monotonic() + 60})

    def check(self, client_ip: str) -> bool:
        now = time.monotonic()
        b = self._buckets[client_ip]
        if now > b["reset"]:
            b["tokens"] = self.rpm
            b["reset"] = now + 60
        if b["tokens"] <= 0:
            return False
        b["tokens"] -= 1
        return True


_rate_limiter = RateLimiter()


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        client = request.client.host if request.client else "unknown"
        if not _rate_limiter.check(client):
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Try again later.",
                         "guardrail_hit": True},
            )
        return await call_next(request)


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
agent = Agent()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Agent API starting (Groq=%s, model=%s, rpm=%d)",
                bool(settings.groq_api_key), settings.groq_model,
                settings.rate_limit_per_minute)
    yield
    logger.info("Agent API shutting down")


app = FastAPI(
    title="Autonomous AI Agent API",
    description="Optimized autonomous agent that plans, executes, and generates professional Word documents.",
    version="2.0.0",
    lifespan=lifespan,
)
app.add_middleware(RateLimitMiddleware)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.post("/agent", response_model=AgentResponse,
          responses={400: {"model": ErrorResponse}, 429: {"model": ErrorResponse}})
async def handle_agent_request(req: AgentRequest):
    """Submit a natural language request. The agent plans tasks, executes them,
    and returns a generated Word document."""
    # Guardrails
    valid, msg = Guardrails.validate_request(req.request)
    if not valid:
        raise HTTPException(status_code=400,
                            detail=ErrorResponse(detail=msg, guardrail_hit=True).model_dump())

    result = await agent.run(Guardrails.sanitize(req.request))
    return AgentResponse(
        request_id=result["request_id"],
        original_request=req.request,
        task_plan=result["task_plan"],
        execution_summary=result["summary"],
        document_path=result["document_path"],
        status="success",
        processing_time_ms=result["processing_time_ms"],
    )


@app.get("/download/{filename}")
async def download_document(filename: str):
    """Download a generated Word document."""
    filepath = os.path.join(settings.output_dir, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Document not found")
    return FileResponse(
        filepath,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=filename,
    )


@app.get("/health")
async def health_check():
    return {"status": "healthy", "groq_connected": bool(settings.groq_api_key)}


@app.get("/")
async def root():
    return {
        "message": "Autonomous AI Agent API v2",
        "endpoints": {
            "POST /agent": "Submit a request for document generation",
            "GET /download/{filename}": "Download a generated .docx",
            "GET /health": "Health check",
        },
        "config": {
            "groq": bool(settings.groq_api_key),
            "model": settings.groq_model,
            "rate_limit_rpm": settings.rate_limit_per_minute,
        },
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
