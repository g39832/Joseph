from executive.base_agent import BaseAgent


class ResearchAgent(BaseAgent):
    def __init__(self):
        super().__init__("research")

    def get_agenda_items(self) -> list[dict]:
        self.ensure_initialized()
        return []
