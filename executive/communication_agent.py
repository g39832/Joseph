from executive.base_agent import BaseAgent


class CommunicationAgent(BaseAgent):
    def __init__(self):
        super().__init__("communication")

    def get_agenda_items(self) -> list[dict]:
        self.ensure_initialized()
        return []
