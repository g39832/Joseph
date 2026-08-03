import logging

logger = logging.getLogger(__name__)


class BaseAgent:
    def __init__(self, name: str):
        self._name = name
        self._initialized = False

    @property
    def name(self) -> str:
        return self._name

    @property
    def is_initialized(self) -> bool:
        return self._initialized

    def ensure_initialized(self):
        if not self._initialized:
            self._initialize()
            self._initialized = True

    def _initialize(self):
        pass

    def status(self) -> dict:
        return {"name": self._name, "initialized": self._initialized}

    def get_agenda_items(self) -> list[dict]:
        return []
