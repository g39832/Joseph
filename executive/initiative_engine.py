import json
import logging
import uuid
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Optional

from executive.goal_engine import GoalEngine
from executive.college_mode import CollegeMode
from executive.recommendation_store import RecommendationStore

logger = logging.getLogger(__name__)

DATA_DIR = Path("data")
INITIATIVES_FILE = DATA_DIR / "initiatives.json"


class InitiativeEngine:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = data_dir or DATA_DIR
        self._file = self._data_dir / "initiatives.json"
        self._tasks: list[dict] = []
        self._recovery_plans: list[dict] = []
        self._goal_engine: Optional[GoalEngine] = None
        self._college: Optional[CollegeMode] = None
        self._recommendations: Optional[RecommendationStore] = None
        self._ensure_data_dir()
        self._load()

    def wire(self, goal_engine: GoalEngine, college: CollegeMode, recommendations: RecommendationStore):
        self._goal_engine = goal_engine
        self._college = college
        self._recommendations = recommendations

    def _ensure_data_dir(self):
        self._data_dir.mkdir(parents=True, exist_ok=True)

    def _load(self):
        if self._file.exists():
            try:
                with open(self._file, "r") as f:
                    data = json.load(f)
                self._tasks = data.get("tasks", [])
                self._recovery_plans = data.get("recovery_plans", [])
            except Exception as e:
                logger.error(f"Failed to load initiatives: {e}")
                self._tasks = []
                self._recovery_plans = []

    def _save(self):
        try:
            with open(self._file, "w") as f:
                json.dump({"tasks": self._tasks, "recovery_plans": self._recovery_plans}, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save initiatives: {e}")

    def create_recurring_tasks(self) -> list[dict]:
        if not self._goal_engine:
            return []
        created = []
        for g in self._goal_engine.get_active_goals():
            if g.progress >= 1.0:
                continue
            existing = any(t["goal_id"] == g.id and not t["completed"] for t in self._tasks)
            if existing:
                continue
            task = {
                "id": str(uuid.uuid4())[:8],
                "goal_id": g.id,
                "title": f"Work on: {g.title}",
                "category": g.category,
                "priority": g.priority,
                "frequency": "daily",
                "created_at": datetime.now().isoformat(),
                "completed": False,
                "last_completed": None,
            }
            self._tasks.append(task)
            created.append(task)
            logger.info(f"Recurring task created for goal '{g.title}' [{task['id']}]")
        if created:
            self._save()
        return created

    def detect_stalled_and_recover(self) -> list[dict]:
        if not self._goal_engine:
            return []
        plans = []
        stalled = self._goal_engine.get_stalled_goals(days=3)
        for g in stalled:
            existing = any(p["goal_id"] == g.id and not p["completed"] for p in self._recovery_plans)
            if existing:
                continue
            plan = {
                "id": str(uuid.uuid4())[:8],
                "goal_id": g.id,
                "goal_title": g.title,
                "created_at": datetime.now().isoformat(),
                "completed": False,
                "steps": [
                    f"Review goal: {g.title}",
                    "Break into 3 smaller sub-tasks",
                    "Complete the first sub-task today",
                    "Log progress and adjust timeline",
                ],
            }
            self._recovery_plans.append(plan)
            plans.append(plan)
            if self._recommendations:
                self._recommendations.add(
                    rec_type="recovery_plan",
                    reason=f"Recovery plan created for stalled goal '{g.title}'",
                    target_id=g.id,
                    confidence=0.7,
                )
            logger.info(f"Recovery plan created for stalled goal '{g.title}'")
        if plans:
            self._save()
        return plans

    def recommend_next_actions(self) -> list[dict]:
        if not self._goal_engine:
            return []
        actions = []
        now = date.today()
        for g in self._goal_engine.get_active_goals():
            if g.progress >= 1.0:
                continue
            pct = int(g.progress * 100)
            deadline_str = ""
            urgency = "medium"
            if g.deadline:
                try:
                    deadline_date = date.fromisoformat(g.deadline)
                    days_left = (deadline_date - now).days
                    if days_left < 0:
                        urgency = "critical"
                        deadline_str = f" (overdue by {-days_left} days)"
                    elif days_left <= 3:
                        urgency = "high"
                        deadline_str = f" (due in {days_left} days)"
                    elif days_left <= 7:
                        urgency = "medium"
                        deadline_str = f" (due in {days_left} days)"
                    else:
                        urgency = "low"
                except (ValueError, TypeError):
                    pass
            actions.append({
                "goal_id": g.id,
                "title": g.title,
                "progress_pct": pct,
                "urgency": urgency,
                "deadline_info": deadline_str,
                "suggested_next": f"Spend 25 minutes on '{g.title}' — {100 - pct}% remaining",
            })
        if self._college:
            for c in self._college.get_all_courses():
                for a in c.assignments:
                    if a.status == "submitted":
                        continue
                    d = a.days_until_due()
                    if d is not None and 0 <= d <= 3:
                        actions.append({
                            "goal_id": "",
                            "title": f"Complete: {a.name} ({c.name})",
                            "progress_pct": 0,
                            "urgency": "high" if d <= 1 else "medium",
                            "deadline_info": f" due in {d} day(s)" if d else " overdue",
                            "suggested_next": f"Submit {a.name} for {c.name}",
                        })
        actions.sort(key=lambda x: {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(x["urgency"], 4))
        return actions

    def complete_task(self, task_id: str) -> bool:
        for t in self._tasks:
            if t["id"] == task_id:
                t["completed"] = True
                t["last_completed"] = datetime.now().isoformat()
                self._save()
                return True
        return False

    def get_pending_tasks(self) -> list[dict]:
        return sorted(
            [t for t in self._tasks if not t["completed"]],
            key=lambda t: (-t["priority"], t.get("created_at", "")),
        )

    def get_active_recovery_plans(self) -> list[dict]:
        return [p for p in self._recovery_plans if not p["completed"]]

    def get_tasks_summary(self) -> str:
        pending = self.get_pending_tasks()
        plans = self.get_active_recovery_plans()
        next_actions = self.recommend_next_actions()
        lines = ["## Daily Executive Plan"]
        if next_actions:
            lines.append("\n### Priority Actions")
            for action in next_actions[:5]:
                icon = "!" if action["urgency"] in ("critical", "high") else "-"
                lines.append(f"  {icon} {action['suggested_next']}{action['deadline_info']}")
        if pending:
            lines.append(f"\n### Recurring Tasks ({len(pending)} pending)")
            for t in pending[:5]:
                lines.append(f"  \u2022 {t['title']}")
        if plans:
            lines.append(f"\n### Recovery Plans ({len(plans)} active)")
            for p in plans[:3]:
                lines.append(f"  \u2022 {p['goal_title']}: Get back on track")
        return "\n".join(lines)

    def get_status(self) -> dict:
        return {
            "pending_tasks": len(self.get_pending_tasks()),
            "active_recovery_plans": len(self.get_active_recovery_plans()),
            "total_tasks_created": len(self._tasks),
        }
