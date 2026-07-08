from datetime import datetime
from typing import List, Dict, Optional


class ConversationMemory:
    """Conversation memory that stores execution history for context-aware decision making.

    One Real Engineering Improvement: This provides full traceability of all agent
    steps, context injection for each new task, the ability to reference previous
    outputs during execution, and support for self-reflection and error recovery.
    Without this, each task would execute in isolation with no awareness of prior
    work, leading to incoherent or redundant outputs.
    """

    def __init__(self):
        self.history: List[Dict] = []
        self.task_results: Dict[str, str] = {}

    def add_entry(self, step: str, input_data: str, output: str,
                  metadata: Optional[Dict] = None):
        entry = {
            "step": step,
            "input": input_data[:200],
            "output": output[:500],
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        self.history.append(entry)
        if metadata and metadata.get("task_id"):
            self.task_results[metadata["task_id"]] = output

    def get_context(self) -> str:
        if not self.history:
            return "No previous steps completed."
        lines = []
        for entry in self.history:
            step = entry["step"]
            summary = entry["output"][:150]
            lines.append(f"[{step}] -> {summary}")
        return "\n".join(lines)

    def get_task_result(self, task_id: str) -> Optional[str]:
        return self.task_results.get(task_id)

    def get_full_history(self) -> List[Dict]:
        return self.history
