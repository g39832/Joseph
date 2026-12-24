import logging
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class OperatingMode(Enum):
    ASSISTANT = "assistant"
    EXECUTIVE = "executive"
    JARVIS = "jarvis"

    @classmethod
    def default(cls) -> "OperatingMode":
        return cls.JARVIS

    @classmethod
    def from_string(cls, value: str) -> "OperatingMode":
        for mode in cls:
            if mode.value == value.lower().strip():
                return mode
        return cls.default()


MODE_BEHAVIOR = {
    OperatingMode.ASSISTANT: {
        "proactive": False,
        "auto_task_creation": False,
        "observation_level": "passive",
        "max_notification_level": "suggestion",
        "autonomous_actions": False,
        "description": "Responds only when asked. No proactive suggestions.",
    },
    OperatingMode.EXECUTIVE: {
        "proactive": True,
        "auto_task_creation": True,
        "observation_level": "active",
        "max_notification_level": "important",
        "autonomous_actions": True,
        "description": "Full executive control. Proactive, autonomous, task-creating.",
    },
    OperatingMode.JARVIS: {
        "proactive": True,
        "auto_task_creation": False,
        "observation_level": "observant",
        "max_notification_level": "important",
        "autonomous_actions": False,
        "description": "Calm JARVIS-style assistant. Observes and suggests without interrupting.",
    },
}


class ModeManager:
    def __init__(self, initial_mode: Optional[OperatingMode] = None):
        self._mode = initial_mode or OperatingMode.default()
        self._previous_mode: Optional[OperatingMode] = None

    @property
    def mode(self) -> OperatingMode:
        return self._mode

    def set_mode(self, new_mode: OperatingMode) -> dict:
        self._previous_mode = self._mode
        self._mode = new_mode
        logger.info(f"Operating mode changed: {self._previous_mode.value} -> {new_mode.value}")
        return {
            "success": True,
            "previous_mode": self._previous_mode.value,
            "current_mode": self._mode.value,
            "behavior": MODE_BEHAVIOR[self._mode],
        }

    def get_behavior(self) -> dict:
        return MODE_BEHAVIOR.get(self._mode, MODE_BEHAVIOR[OperatingMode.JARVIS])

    def can_create_tasks(self) -> bool:
        return self.get_behavior()["auto_task_creation"]

    def is_proactive(self) -> bool:
        return self.get_behavior()["proactive"]

    def can_act_autonomously(self) -> bool:
        return self.get_behavior()["autonomous_actions"]

    def max_notification_level(self) -> str:
        return self.get_behavior()["max_notification_level"]

    def get_status(self) -> dict:
        return {
            "current_mode": self._mode.value,
            "previous_mode": self._previous_mode.value if self._previous_mode else None,
            "behavior": self.get_behavior(),
        }
