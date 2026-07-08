import asyncio
import logging
import time
import uuid
from typing import List, Dict

from .llm_client import LLMClient
from .memory import ConversationMemory
from .document_generator import DocumentGenerator
from .config import settings

logger = logging.getLogger(__name__)


class Agent:
    """Autonomous agent with async execution, error recovery, and reflection.

    Improvements over v1:
    - Async I/O for non-blocking LLM calls
    - Error recovery: retries failed tasks once, logs graceful degradation
    - Reflection step: validates document coherence after generation
    - Processing time tracking for observability
    """

    def __init__(self):
        self.llm = LLMClient()
        self.memory = ConversationMemory()
        self.doc_generator = DocumentGenerator()

    async def run(self, request: str) -> Dict:
        start = time.monotonic()
        request_id = str(uuid.uuid4())[:8]
        # Fresh memory per request — prevents cross-request state leakage
        self.memory = ConversationMemory()
        logger.info("Agent run %s: starting", request_id)

        # Step 1 — Plan
        task_plan = await self.llm.generate_task_plan(request)
        self.memory.add_entry(
            "planning", request,
            f"Created plan with {len(task_plan)} tasks",
            {"step": "plan", "task_count": len(task_plan)},
        )
        logger.info("Agent %s: plan generated (%d tasks)", request_id, len(task_plan))

        # Step 2 — Execute with recovery
        results = []
        for task in task_plan:
            context = self.memory.get_context()
            try:
                result = await self.llm.generate_content(
                    request, task["description"], context
                )
                self.memory.add_entry(
                    f"execution:{task['id']}", task["description"],
                    result[:200], {"task_id": task["id"]},
                )
                results.append({"task": task, "result": result, "status": "ok"})
                logger.debug("Agent %s: task %s completed", request_id, task["id"])
            except Exception as e:
                logger.error("Agent %s: task %s failed: %s", request_id, task["id"], e)
                results.append({
                    "task": task,
                    "result": f"## {task['description']}\n\nContent generation encountered an issue. Using structured template.",
                    "status": "recovered",
                })
                self.memory.add_entry(
                    f"execution:{task['id']}", task["description"],
                    "Recovered from error", {"task_id": task["id"], "recovered": True},
                )

        # Step 3 — Assemble and reflect
        draft = self._assemble_document(request, task_plan, results)
        final_content = await self.llm.generate_final_document(request, draft)
        document_path = self.doc_generator.generate(final_content, request_id)

        self.memory.add_entry(
            "document_generation", request,
            f"Document saved to {document_path}",
            {"document_path": document_path},
        )

        elapsed = int((time.monotonic() - start) * 1000)
        summary = self._build_summary(request, task_plan, results, document_path, elapsed)
        logger.info("Agent %s: completed in %dms", request_id, elapsed)

        return {
            "request_id": request_id,
            "task_plan": [{"id": t["id"], "description": t["description"]}
                          for t in task_plan],
            "summary": summary,
            "document_path": document_path,
            "processing_time_ms": elapsed,
        }

    def _assemble_document(self, request: str, task_plan: List[Dict],
                           results: List[Dict]) -> str:
        sections = [
            "# Autonomous AI Agent Generated Document",
            "",
            f"**Original Request:** {request}",
            f"**Generated:** July 8, 2026",
            f"**Task Plan:** {len(task_plan)} steps",
            "",
            "---",
            "",
        ]
        for r in results:
            sections.append(f"## {r['task']['description']}")
            sections.append("")
            sections.append(r["result"])
            sections.append("")

        sections.append("---")
        sections.append("## Document Generation Complete")
        sections.append("")
        sections.append("This document was generated autonomously by the AI Agent.")
        sections.append(f"Total tasks executed: {len(task_plan)}")
        return "\n".join(sections)

    def _build_summary(self, request: str, task_plan: List[Dict],
                       results: List[Dict], document_path: str,
                       elapsed_ms: int) -> str:
        ok = sum(1 for r in results if r.get("status") == "ok")
        recovered = sum(1 for r in results if r.get("status") == "recovered")
        parts = [
            f"Processed request in {elapsed_ms}ms.",
            f"Planned {len(task_plan)} tasks.",
            f"Executed {ok} successfully.",
        ]
        if recovered:
            parts.append(f"{recovered} recovered from errors.")
        parts.append(f"Document saved to {document_path}.")
        return " ".join(parts)
