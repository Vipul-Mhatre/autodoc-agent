from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from datetime import datetime


class TaskItem(BaseModel):
    id: str
    description: str
    status: str = "pending"


class AgentRequest(BaseModel):
    request: str = Field(..., min_length=1, max_length=5000,
                         description="Natural language request for document generation")


class AgentResponse(BaseModel):
    request_id: str
    original_request: str
    task_plan: List[Dict[str, str]]
    execution_summary: str
    document_path: str
    status: str
    processing_time_ms: Optional[int] = None
    cached: bool = False


class ErrorResponse(BaseModel):
    detail: str
    request_id: Optional[str] = None
    guardrail_hit: bool = False
