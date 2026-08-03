from executive.base_agent import BaseAgent


class AutomationAgent(BaseAgent):
    def __init__(self):
        super().__init__("automation")

    def get_agenda_items(self) -> list[dict]:
        self.ensure_initialized()
        return []
