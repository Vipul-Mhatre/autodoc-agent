import os
import uuid
from typing import List, Dict
from .llm_client import LLMClient
from .memory import ConversationMemory
from .document_generator import DocumentGenerator


class Agent:
    """Autonomous agent that plans, executes, and produces business documents."""

    def __init__(self):
        self.llm = LLMClient()
        self.memory = ConversationMemory()
        self.doc_generator = DocumentGenerator()

    def run(self, request: str) -> Dict:
        request_id = str(uuid.uuid4())[:8]

        # Step 1: Generate task plan from request
        task_plan = self.llm.generate_task_plan(request)
        self.memory.add_entry(
            "planning", request,
            f"Created plan with {len(task_plan)} tasks: {[t['description'] for t in task_plan]}",
            {"step": "plan", "task_count": len(task_plan)}
        )

        # Step 2: Execute each task with context from memory
        results = []
        for task in task_plan:
            context = self.memory.get_context()
            result = self.llm.generate_content(request, task["description"], context)
            self.memory.add_entry(
                f"execution:{task['id']}",
                task["description"],
                result[:200],
                {"task_id": task["id"]}
            )
            results.append({"task": task, "result": result})

        # Step 3: Generate the document
        doc_content = self._assemble_document(request, task_plan, results)
        document_path = self.doc_generator.generate(doc_content, request_id)
        self.memory.add_entry(
            "document_generation", request,
            f"Document saved to {document_path}",
            {"document_path": document_path}
        )

        # Step 4: Create execution summary
        summary = self._build_summary(request, task_plan, results, document_path)

        return {
            "request_id": request_id,
            "task_plan": [{"id": t["id"], "description": t["description"]}
                          for t in task_plan],
            "summary": summary,
            "document_path": document_path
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
            ""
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
                       results: List[Dict], document_path: str) -> str:
        completed = sum(1 for r in results if r.get("result"))
        return (
            f"Successfully processed request. "
            f"Generated {len(task_plan)} task plan. "
            f"Executed {completed}/{len(task_plan)} tasks. "
            f"Document saved to {document_path}."
        )
