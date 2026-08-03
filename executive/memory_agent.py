from executive.base_agent import BaseAgent


class MemoryAgent(BaseAgent):
    def __init__(self):
        super().__init__("memory")
        self._memory_manager = None

    def _initialize(self):
        from memory.memory_manager import MemoryManager
        self._memory_manager = MemoryManager()

    def get_agenda_items(self) -> list[dict]:
        self.ensure_initialized()
        items = []
        if self._memory_manager:
            try:
                status = self._memory_manager.get_status()
                items.append({
                    "type": "info",
                    "content": f"Memory: {status.get('short_term_messages', 0)} recent, {status.get('long_term_facts', 0)} facts",
                })
            except Exception:
                pass
        return items
