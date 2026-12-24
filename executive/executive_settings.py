import logging
from dataclasses import dataclass
from typing import Optional

from executive.notification_manager import NotificationLevel

logger = logging.getLogger(__name__)


PROACTIVE_LEVELS = ["off", "low", "medium", "high"]
AUTONOMOUS_ACTION_LEVELS = ["off", "suggest_only", "auto_confirm", "full_autonomy"]


@dataclass
class ExecutiveSettings:
    proactive_level: str = "medium"
    notification_level: str = "important"
    autonomous_action_level: str = "suggest_only"

    def __post_init__(self):
        self._validate()

    def _validate(self):
        if self.proactive_level not in PROACTIVE_LEVELS:
            logger.warning(f"Invalid proactive_level '{self.proactive_level}', resetting to 'medium'")
            self.proactive_level = "medium"
        if self.autonomous_action_level not in AUTONOMOUS_ACTION_LEVELS:
            logger.warning(f"Invalid autonomous_action_level '{self.autonomous_action_level}', resetting to 'suggest_only'")
            self.autonomous_action_level = "suggest_only"
        valid_notification = {v.value for v in NotificationLevel}
        if self.notification_level not in valid_notification:
            logger.warning(f"Invalid notification_level '{self.notification_level}', resetting to 'important'")
            self.notification_level = "important"

    def to_dict(self) -> dict:
        return {
            "proactive_level": self.proactive_level,
            "notification_level": self.notification_level,
            "autonomous_action_level": self.autonomous_action_level,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ExecutiveSettings":
        return cls(
            proactive_level=data.get("proactive_level", "medium"),
            notification_level=data.get("notification_level", "important"),
            autonomous_action_level=data.get("autonomous_action_level", "suggest_only"),
        )
