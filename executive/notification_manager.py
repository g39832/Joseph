import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class NotificationLevel(Enum):
    SILENT = "silent"
    SUGGESTION = "suggestion"
    IMPORTANT = "important"
    CRITICAL = "critical"

    def _order_index(self) -> int:
        order = [NotificationLevel.SILENT, NotificationLevel.SUGGESTION, NotificationLevel.IMPORTANT, NotificationLevel.CRITICAL]
        return order.index(self)

    def __lt__(self, other):
        if self.__class__ is other.__class__:
            return self._order_index() < other._order_index()
        return NotImplemented

    def __le__(self, other):
        if self.__class__ is other.__class__:
            return self._order_index() <= other._order_index()
        return NotImplemented

    def __gt__(self, other):
        if self.__class__ is other.__class__:
            return self._order_index() > other._order_index()
        return NotImplemented

    def __ge__(self, other):
        if self.__class__ is other.__class__:
            return self._order_index() >= other._order_index()
        return NotImplemented


@dataclass
class Notification:
    level: NotificationLevel
    title: str
    message: str
    source: str = ""
    timestamp: str = ""
    dismissed: bool = False
    acknowledged: bool = False

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


class NotificationManager:
    def __init__(self, max_level: NotificationLevel = NotificationLevel.IMPORTANT):
        self._max_level = max_level
        self._notifications: list[Notification] = []

    @property
    def max_level(self) -> NotificationLevel:
        return self._max_level

    def set_max_level(self, level: NotificationLevel):
        self._max_level = level
        logger.info(f"Notification max level set to: {level.value}")

    def notify(self, level: NotificationLevel, title: str, message: str, source: str = "") -> Optional[Notification]:
        if level < self._max_level or level == NotificationLevel.SILENT:
            logger.debug(f"Notification suppressed (level={level.value}, max={self._max_level.value}): {title}")
            return None
        notification = Notification(
            level=level,
            title=title,
            message=message,
            source=source,
        )
        self._notifications.append(notification)
        log_level = logging.INFO if level >= NotificationLevel.IMPORTANT else logging.DEBUG
        logger.log(log_level, f"Notification [{level.value}]: {title}")
        return notification

    def may_interrupt(self, level: NotificationLevel) -> bool:
        return level >= NotificationLevel.IMPORTANT

    def get_pending(self, min_level: Optional[NotificationLevel] = None) -> list[Notification]:
        result = [n for n in self._notifications if not n.dismissed and not n.acknowledged]
        if min_level:
            result = [n for n in result if n.level >= min_level]
        return result

    def acknowledge(self, title: str) -> bool:
        for n in self._notifications:
            if n.title == title and not n.acknowledged:
                n.acknowledged = True
                return True
        return False

    def dismiss(self, title: str) -> bool:
        for n in self._notifications:
            if n.title == title and not n.dismissed:
                n.dismissed = True
                return True
        return False

    def get_status(self) -> dict:
        return {
            "max_level": self._max_level.value,
            "total": len(self._notifications),
            "pending": len(self.get_pending()),
            "interrupt_count": len([n for n in self._notifications if n.level >= NotificationLevel.IMPORTANT and not n.acknowledged]),
        }
