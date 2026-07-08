from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
import os
import uvicorn

from app.models import AgentRequest, AgentResponse
from app.agent import Agent

app = FastAPI(
    title="Autonomous AI Agent API",
    description="An autonomous AI agent that plans and executes tasks to generate professional business documents.",
    version="1.0.0"
)

agent = Agent()


@app.post("/agent", response_model=AgentResponse)
async def handle_agent_request(req: AgentRequest):
    """Accept a natural language request, plan tasks, execute them, and return a Word document."""
    try:
        result = agent.run(req.request)
        return AgentResponse(
            request_id=result["request_id"],
            original_request=req.request,
            task_plan=result["task_plan"],
            execution_summary=result["summary"],
            document_path=result["document_path"],
            status="success"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed: {str(e)}"
        )


@app.get("/download/{filename}")
async def download_document(filename: str):
    """Download a generated Word document."""
    filepath = os.path.join("output", filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Document not found")
    return FileResponse(
        filepath,
        media_type=(
            "application/vnd.openxmlformats-officedocument"
            ".wordprocessingml.document"
        ),
        filename=filename
    )


@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": "2026-07-08"}


@app.get("/")
async def root():
    return {
        "message": "Autonomous AI Agent API",
        "endpoints": {
            "POST /agent": "Submit a natural language request for the agent",
            "GET /download/{filename}": "Download a generated document",
            "GET /health": "Health check"
        }
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
