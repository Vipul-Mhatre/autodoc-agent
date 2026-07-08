from pydantic import BaseModel
from typing import List, Dict, Optional


class AgentRequest(BaseModel):
    request: str


class AgentResponse(BaseModel):
    request_id: str
    original_request: str
    task_plan: List[Dict[str, str]]
    execution_summary: str
    document_path: str
    status: str
