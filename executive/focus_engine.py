import json
import logging
import uuid
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Optional

from executive.goal_engine import GoalEngine

logger = logging.getLogger(__name__)

DATA_DIR = Path("data")
FOCUS_FILE = DATA_DIR / "focus_sessions.json"
MIN_SESSION_MINUTES = 5


class FocusSession:
    def __init__(
        self,
        id: str,
        start_time: str,
        duration_minutes: int,
        goal_id: str = "",
        course: str = "",
        notes: str = "",
        completed: bool = True,
    ):
        self.id = id
        self.start_time = start_time
        self.duration_minutes = duration_minutes
        self.goal_id = goal_id
        self.course = course
        self.notes = notes
        self.completed = completed

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "start_time": self.start_time,
            "duration_minutes": self.duration_minutes,
            "goal_id": self.goal_id,
            "course": self.course,
            "notes": self.notes,
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "FocusSession":
        return cls(**data)


class FocusEngine:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = data_dir or DATA_DIR
        self._file = self._data_dir / "focus_sessions.json"
        self._sessions: list[FocusSession] = []
        self._current_session: Optional[dict] = None
        self._goal_engine: Optional[GoalEngine] = None
        self._timers: dict = {}
        self._ensure_data_dir()
        self._load()

    def wire_goal_engine(self, goal_engine: GoalEngine):
        self._goal_engine = goal_engine

    def _ensure_data_dir(self):
        self._data_dir.mkdir(parents=True, exist_ok=True)

    def _load(self):
        if self._file.exists():
            try:
                with open(self._file, "r") as f:
                    data = json.load(f)
                self._sessions = [FocusSession.from_dict(s) for s in data]
            except Exception as e:
                logger.error(f"Failed to load sessions: {e}")
                self._sessions = []

    def _save(self):
        try:
            with open(self._file, "w") as f:
                json.dump([s.to_dict() for s in self._sessions], f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save sessions: {e}")

    def start_session(self, duration_minutes: int = 25, goal_id: str = "", course: str = "", notes: str = "") -> dict:
        session_id = str(uuid.uuid4())[:8]
        self._current_session = {
            "id": session_id,
            "start_time": datetime.now().isoformat(),
            "duration_minutes": duration_minutes,
            "goal_id": goal_id,
            "course": course,
            "notes": notes,
            "completed": False,
        }
        logger.info(f"Focus session started [{session_id}] for {duration_minutes}min")
        return self._current_session

    def end_session(self) -> Optional[FocusSession]:
        if not self._current_session:
            return None
        start = datetime.fromisoformat(self._current_session["start_time"])
        elapsed = (datetime.now() - start).total_seconds() / 60
        duration = max(elapsed, self._current_session["duration_minutes"])
        session = FocusSession(
            id=self._current_session["id"],
            start_time=self._current_session["start_time"],
            duration_minutes=int(duration),
            goal_id=self._current_session.get("goal_id", ""),
            course=self._current_session.get("course", ""),
            notes=self._current_session.get("notes", ""),
            completed=True,
        )
        self._sessions.append(session)
        self._save()
        self._current_session = None
        if self._goal_engine and session.goal_id:
            progress_gain = min(0.1, duration / 300)
            goal = next((g for g in self._goal_engine._goals if g.id == session.goal_id), None)
            if goal:
                new_progress = min(1.0, goal.progress + progress_gain)
                self._goal_engine.update_progress(session.goal_id, new_progress)
                logger.info(f"Goal '{goal.title}' progress updated: {int(new_progress*100)}%")
        logger.info(f"Focus session ended: {duration:.0f}min")
        return session

    def get_active_session(self) -> Optional[dict]:
        return self._current_session

    def get_sessions_today(self) -> list[FocusSession]:
        today = date.today().isoformat()
        return [s for s in self._sessions if s.start_time.startswith(today) and s.completed]

    def get_sessions_this_week(self) -> list[FocusSession]:
        start = (date.today() - timedelta(days=date.today().weekday())).isoformat()
        return [s for s in self._sessions if s.start_time >= start and s.completed]

    def get_total_focus_time_today(self) -> int:
        return sum(s.duration_minutes for s in self.get_sessions_today())

    def get_total_focus_time_this_week(self) -> int:
        return sum(s.duration_minutes for s in self.get_sessions_this_week())

    def get_streak_days(self) -> int:
        streak = 0
        d = date.today()
        while True:
            day_sessions = [s for s in self._sessions if s.start_time.startswith(d.isoformat()) and s.completed]
            if day_sessions and sum(s.duration_minutes for s in day_sessions) >= MIN_SESSION_MINUTES:
                streak += 1
                d -= timedelta(days=1)
            else:
                break
        return streak

    def get_statistics(self) -> dict:
        today_minutes = self.get_total_focus_time_today()
        week_minutes = self.get_total_focus_time_this_week()
        streak = self.get_streak_days()
        total_minutes = sum(s.duration_minutes for s in self._sessions if s.completed)
        return {
            "today_minutes": today_minutes,
            "week_minutes": week_minutes,
            "streak_days": streak,
            "total_minutes": total_minutes,
            "total_sessions": len([s for s in self._sessions if s.completed]),
            "active_session": self._current_session is not None,
        }

    def get_status(self) -> dict:
        return self.get_statistics()
