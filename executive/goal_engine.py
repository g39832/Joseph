import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DATA_DIR = Path("data")
GOALS_FILE = DATA_DIR / "goals.json"


class Goal:
    def __init__(
        self,
        id: str,
        title: str,
        description: str = "",
        category: str = "general",
        priority: int = 3,
        status: str = "active",
        progress: float = 0.0,
        created_at: Optional[str] = None,
        deadline: Optional[str] = None,
        parent_id: Optional[str] = None,
        tags: Optional[list] = None,
    ):
        self.id = id
        self.title = title
        self.description = description
        self.category = category
        self.priority = priority
        self.status = status
        self.progress = progress
        self.created_at = created_at or datetime.now().isoformat()
        self.deadline = deadline
        self.parent_id = parent_id
        self.tags = tags or []

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority,
            "status": self.status,
            "progress": self.progress,
            "created_at": self.created_at,
            "deadline": self.deadline,
            "parent_id": self.parent_id,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Goal":
        return cls(**data)


class GoalEngine:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = data_dir or DATA_DIR
        self._goals_file = self._data_dir / "goals.json"
        self._goals: list[Goal] = []
        self._ensure_data_dir()
        self._load()

    def _ensure_data_dir(self):
        self._data_dir.mkdir(parents=True, exist_ok=True)

    def _load(self):
        if self._goals_file.exists():
            try:
                with open(self._goals_file, "r") as f:
                    data = json.load(f)
                self._goals = [Goal.from_dict(g) for g in data]
            except Exception as e:
                logger.error(f"Failed to load goals: {e}")
                self._goals = []

    def _save(self):
        try:
            with open(self._goals_file, "w") as f:
                json.dump([g.to_dict() for g in self._goals], f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save goals: {e}")

    def add_goal(
        self,
        title: str,
        description: str = "",
        category: str = "general",
        priority: int = 3,
        deadline: Optional[str] = None,
        parent_id: Optional[str] = None,
        tags: Optional[list] = None,
    ) -> Goal:
        import uuid
        goal = Goal(
            id=str(uuid.uuid4())[:8],
            title=title,
            description=description,
            category=category,
            priority=priority,
            deadline=deadline,
            parent_id=parent_id,
            tags=tags,
        )
        self._goals.append(goal)
        self._save()
        logger.info(f"Goal added: {goal.title} [{goal.id}]")
        return goal

    def update_progress(self, goal_id: str, progress: float):
        for goal in self._goals:
            if goal.id == goal_id:
                goal.progress = max(0.0, min(1.0, progress))
                if goal.progress >= 1.0:
                    goal.status = "completed"
                self._save()
                return True
        return False

    def complete_goal(self, goal_id: str):
        return self.update_progress(goal_id, 1.0)

    def archive_goal(self, goal_id: str):
        for goal in self._goals:
            if goal.id == goal_id:
                goal.status = "archived"
                self._save()
                return True
        return False

    def get_active_goals(self, category: Optional[str] = None) -> list[Goal]:
        goals = [g for g in self._goals if g.status == "active"]
        if category:
            goals = [g for g in goals if g.category == category]
        return sorted(goals, key=lambda g: (-g.priority, g.deadline or ""))

    def get_overdue_goals(self) -> list[Goal]:
        now = datetime.now().isoformat()
        return [
            g for g in self._goals
            if g.status == "active" and g.deadline and g.deadline < now
        ]

    def get_stalled_goals(self, days: int = 7) -> list[Goal]:
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        return [
            g for g in self._goals
            if g.status == "active" and g.created_at < cutoff and g.progress == 0.0
        ]

    def get_goal_summary(self) -> str:
        active = self.get_active_goals()
        if not active:
            return "No active goals."
        lines = ["## Active Goals"]
        for g in active:
            pct = int(g.progress * 100)
            deadline = f" (due: {g.deadline})" if g.deadline else ""
            lines.append(f"- [{pct}%] {g.title}{deadline}")
        overdue = self.get_overdue_goals()
        if overdue:
            lines.append(f"\n⚠ {len(overdue)} goal(s) overdue!")
        return "\n".join(lines)

    def get_daily_focus(self, max_items: int = 3) -> list[Goal]:
        active = self.get_active_goals()
        active.sort(key=lambda g: (-g.priority, g.deadline or ""))
        return active[:max_items]

    def get_goals_for_recommendations(self) -> list[dict]:
        items = []
        for g in self.get_active_goals():
            pct = int(g.progress * 100)
            items.append({
                "goal_id": g.id,
                "title": g.title,
                "category": g.category,
                "priority": g.priority,
                "progress_pct": pct,
                "deadline": g.deadline,
                "is_stalled": g.progress == 0.0,
            })
        return items
