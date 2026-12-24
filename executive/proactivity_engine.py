import logging
import time
from datetime import datetime, date, timedelta
from typing import Optional, Callable

from configs.settings import settings

logger = logging.getLogger(__name__)


class ProactivityEngine:
    def __init__(self):
        self._interactions_today = 0
        self._last_action_time = 0.0
        # Phase 3: thresholds tunable from config (joseph_config.json → proactivity)
        self._daily_cap = int(getattr(settings, "PROACTIVITY_DAILY_CAP", 5))
        self._cooldown_seconds = int(getattr(settings, "PROACTIVITY_COOLDOWN_SECONDS", 3600))
        self._threshold = float(getattr(settings, "PROACTIVITY_THRESHOLD", 0.5))
        self._current_date = date.today()
        self._focus_mode = False
        self._college_mode_provider: Optional[Callable] = None
        self._goal_engine_provider: Optional[Callable] = None

    def register_college_mode(self, provider: Callable):
        self._college_mode_provider = provider

    def register_goal_engine(self, provider: Callable):
        self._goal_engine_provider = provider

    def set_focus_mode(self, enabled: bool):
        self._focus_mode = enabled

    def _check_date(self):
        if date.today() != self._current_date:
            self._interactions_today = 0
            self._current_date = date.today()

    def should_act(self, confidence: float, usefulness: float, urgency: float = 0.0, timing: float = 1.0) -> bool:
        self._check_date()
        if self._focus_mode:
            logger.debug("Proactivity suppressed: focus mode active")
            return False
        if self._interactions_today >= self._daily_cap:
            logger.debug("Proactivity suppressed: daily cap reached")
            return False
        elapsed = time.time() - self._last_action_time
        if elapsed < self._cooldown_seconds:
            logger.debug(f"Proactivity suppressed: cooldown ({int(elapsed)}s < {self._cooldown_seconds}s)")
            return False
        score = confidence * usefulness * timing * urgency
        return score >= self._threshold

    def record_action(self):
        self._check_date()
        self._interactions_today += 1
        self._last_action_time = time.time()

    def evaluate(self) -> list[dict]:
        opportunities = []
        college = self._college_mode_provider() if self._college_mode_provider else None
        goals_fn = self._goal_engine_provider() if self._goal_engine_provider else None
        now = date.today()

        if college:
            for c in college.get_all_courses():
                for e in c.exams:
                    d = e.days_until()
                    if d is None:
                        continue
                    if d <= 3:
                        rec = {
                            "type": "flashcard_task",
                            "reason": f"Exam '{e.name}' in {d} day(s) — generate flashcards",
                            "target_id": f"{c.name}:{e.name}",
                            "confidence": 0.9,
                            "urgency": 0.9 if d <= 2 else 0.7,
                            "usefulness": 0.9,
                            "timing": 1.0,
                        }
                        opportunities.append(rec)
                    elif d <= 5:
                        rec = {
                            "type": "study_guide",
                            "reason": f"Exam '{e.name}' in {d} day(s) — generate study guide",
                            "target_id": f"{c.name}:{e.name}",
                            "confidence": 0.8,
                            "urgency": 0.7,
                            "usefulness": 0.8,
                            "timing": 0.9,
                        }
                        opportunities.append(rec)
                    elif d <= 7:
                        rec = {
                            "type": "study_session",
                            "reason": f"Exam '{e.name}' in {d} day(s) — recommend study session",
                            "target_id": f"{c.name}:{e.name}",
                            "confidence": 0.7,
                            "urgency": 0.5,
                            "usefulness": 0.7,
                            "timing": 0.8,
                        }
                        opportunities.append(rec)

                for a in c.assignments:
                    if a.status == "submitted":
                        continue
                    d = a.days_until_due()
                    if d is None:
                        continue
                    if d <= 0:
                        rec = {
                            "type": "assignment_overdue",
                            "reason": f"Assignment '{a.name}' is overdue!",
                            "target_id": f"{c.name}:{a.name}",
                            "confidence": 0.95,
                            "urgency": 1.0,
                            "usefulness": 0.9,
                            "timing": 1.0,
                        }
                        opportunities.append(rec)
                    elif d <= 1:
                        rec = {
                            "type": "assignment_due_tomorrow",
                            "reason": f"Assignment '{a.name}' due tomorrow for {c.name}",
                            "target_id": f"{c.name}:{a.name}",
                            "confidence": 0.9,
                            "urgency": 0.95,
                            "usefulness": 0.9,
                            "timing": 1.0,
                        }
                        opportunities.append(rec)
                    elif d <= 2:
                        rec = {
                            "type": "assignment_due_soon",
                            "reason": f"Assignment '{a.name}' due in {d} day(s) for {c.name}",
                            "target_id": f"{c.name}:{a.name}",
                            "confidence": 0.8,
                            "urgency": 0.8,
                            "usefulness": 0.8,
                            "timing": 0.9,
                        }
                        opportunities.append(rec)

            stalled = college.get_stalled_courses()
            for c in stalled:
                opportunities.append({
                    "type": "stalled_course",
                    "reason": f"No recent activity in '{c.name}' — recommend review session",
                    "target_id": c.name,
                    "confidence": 0.6,
                    "urgency": 0.4,
                    "usefulness": 0.6,
                    "timing": 0.7,
                })

        if goals_fn:
            stalled_goals = goals_fn.get_stalled_goals()
            for g in stalled_goals:
                opportunities.append({
                    "type": "stalled_goal",
                    "reason": f"Goal '{g.title}' has no progress — check in",
                    "target_id": g.id,
                    "confidence": 0.6,
                    "urgency": 0.3,
                    "usefulness": 0.6,
                    "timing": 0.7,
                })
            overdue_goals = goals_fn.get_overdue_goals()
            for g in overdue_goals:
                opportunities.append({
                    "type": "overdue_goal",
                    "reason": f"Goal '{g.title}' is past deadline ({g.deadline})",
                    "target_id": g.id,
                    "confidence": 0.8,
                    "urgency": 0.7,
                    "usefulness": 0.7,
                    "timing": 0.9,
                })

        return opportunities

    def evaluate_and_filter(self) -> list[dict]:
        opportunities = self.evaluate()
        return [o for o in opportunities if self.should_act(
            confidence=o.get("confidence", 0.5),
            usefulness=o.get("usefulness", 0.5),
            urgency=o.get("urgency", 0.0),
            timing=o.get("timing", 1.0),
        )]

    def get_stats(self) -> dict:
        self._check_date()
        return {
            "interactions_today": self._interactions_today,
            "daily_cap": self._daily_cap,
            "focus_mode": self._focus_mode,
            "threshold": self._threshold,
            "cooldown_remaining": max(0, self._cooldown_seconds - (time.time() - self._last_action_time)),
        }
