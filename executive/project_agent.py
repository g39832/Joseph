from executive.base_agent import BaseAgent


class ProjectAgent(BaseAgent):
    def __init__(self):
        super().__init__("project")

    def get_agenda_items(self) -> list[dict]:
        self.ensure_initialized()
        return []
