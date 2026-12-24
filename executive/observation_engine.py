import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)


OBSERVATION_CATEGORIES = [
    "study_inactivity",
    "workload_spike",
    "forgotten_project",
    "knowledge_gap",
    "overdue_maintenance",
]


@dataclass
class Observation:
    category: str
    title: str
    detail: str
    confidence: float = 0.0
    urgency: float = 0.0
    timestamp: str = ""
    dismissed: bool = False

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


class ObservationEngine:
    def __init__(self):
        self._observations: list[Observation] = []
        self._last_scan: Optional[datetime] = None

    def scan(self, context: dict) -> list[Observation]:
        new_observations = []
        new_observations.extend(self._check_study_inactivity(context))
        new_observations.extend(self._check_workload_spikes(context))
        new_observations.extend(self._check_forgotten_projects(context))
        new_observations.extend(self._check_knowledge_gaps(context))
        new_observations.extend(self._check_overdue_maintenance(context))
        self._last_scan = datetime.now()
        if new_observations:
            self._observations.extend(new_observations)
            logger.info(f"ObservationEngine: {len(new_observations)} new observations")
        return new_observations

    def _check_study_inactivity(self, context: dict) -> list[Observation]:
        results = []
        focus = context.get("focus", {})
        today_minutes = focus.get("today_minutes", 0)
        streak_days = focus.get("streak_days", 0)
        if streak_days == 0 and today_minutes == 0:
            results.append(Observation(
                category="study_inactivity",
                title="No study activity detected",
                detail="You haven't logged any focus time today. A short session could help maintain momentum.",
                confidence=0.7,
                urgency=0.3,
            ))
        return results

    def _check_workload_spikes(self, context: dict) -> list[Observation]:
        results = []
        courses = context.get("courses", {})
        upcoming = courses.get("upcoming_assignments", [])
        due_soon = [a for a in upcoming if isinstance(a.get("days_left"), int) and a["days_left"] <= 3]
        if len(due_soon) >= 3:
            results.append(Observation(
                category="workload_spike",
                title="Approaching workload spike",
                detail=f"You have {len(due_soon)} assignments due in the next 3 days. Consider prioritizing your time.",
                confidence=0.85,
                urgency=0.7,
            ))
        return results

    def _check_forgotten_projects(self, context: dict) -> list[Observation]:
        results = []
        goals = context.get("goals", [])
        stalled = [g for g in goals if g.get("is_stalled")]
        if stalled:
            titles = [g["title"] for g in stalled[:3]]
            results.append(Observation(
                category="forgotten_project",
                title="Stalled projects detected",
                detail=f"The following goals appear stalled: {', '.join(titles)}. A quick check-in might help.",
                confidence=0.75,
                urgency=0.4,
            ))
        return results

    def _check_knowledge_gaps(self, context: dict) -> list[Observation]:
        results = []
        academic = context.get("academic", {})
        if academic:
            results.append(Observation(
                category="knowledge_gap",
                title="Knowledge review opportunity",
                detail="Reviewing recent study materials could help identify areas needing reinforcement.",
                confidence=0.5,
                urgency=0.2,
            ))
        return results

    def _check_overdue_maintenance(self, context: dict) -> list[Observation]:
        results = []
        workspace = context.get("workspace", {})
        total = workspace.get("total_snapshots", 0)
        if total > 50:
            results.append(Observation(
                category="overdue_maintenance",
                title="Workspace snapshot cleanup recommended",
                detail=f"You have {total} workspace snapshots. Consider archiving old ones to save space.",
                confidence=0.6,
                urgency=0.2,
            ))
        return results

    def get_pending_observations(self) -> list[Observation]:
        return [o for o in self._observations if not o.dismissed]

    def dismiss_observation(self, title: str) -> bool:
        for o in self._observations:
            if o.title == title and not o.dismissed:
                o.dismissed = True
                return True
        return False

    def dismiss_all(self):
        for o in self._observations:
            o.dismissed = True

    def get_status(self) -> dict:
        return {
            "total_observations": len(self._observations),
            "pending": len(self.get_pending_observations()),
            "last_scan": self._last_scan.isoformat() if self._last_scan else None,
        }
