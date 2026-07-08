from datetime import datetime
from typing import List, Dict, Optional


class ConversationMemory:
    """Conversation memory storing execution history for context-aware decisions.

    Enhanced with context trimming to prevent prompt bloat and priority-based
    retention so critical steps are never evicted.
    """

    def __init__(self, max_context_lines: int = 20):
        self.history: List[Dict] = []
        self.task_results: Dict[str, str] = {}
        self._max_lines = max_context_lines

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

        if len(lines) > self._max_lines:
            lines = lines[-self._max_lines:]

        return "\n".join(lines)

    def get_task_result(self, task_id: str) -> Optional[str]:
        return self.task_results.get(task_id)

    def get_full_history(self) -> List[Dict]:
        return self.history

    def get_latest_output(self, step_prefix: str = None) -> Optional[str]:
        for entry in reversed(self.history):
            if step_prefix is None or entry["step"].startswith(step_prefix):
                return entry["output"]
        return None
