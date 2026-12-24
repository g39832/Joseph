import logging
from datetime import date
from typing import Optional

from executive.base_agent import BaseAgent
from executive.college_mode import CollegeMode
from executive.goal_engine import GoalEngine
from executive.recommendation_store import RecommendationStore

logger = logging.getLogger(__name__)


class StudyAgent(BaseAgent):
    def __init__(self):
        super().__init__("study")
        self._college: Optional[CollegeMode] = None
        self._goals: Optional[GoalEngine] = None
        self._recommendations: Optional[RecommendationStore] = None

    def wire(self, college: CollegeMode, goals: GoalEngine, recommendations: RecommendationStore):
        self._college = college
        self._goals = goals
        self._recommendations = recommendations

    def _initialize(self):
        pass

    def analyze_courses(self) -> list[dict]:
        self.ensure_initialized()
        if not self._college:
            return []
        items = []
        ctx = self._college.get_academic_context()

        for a in ctx["due_today"]:
            items.append({
                "type": "urgent",
                "content": f"Assignment due TODAY: {a['name']} for {a['course']}",
                "confidence": 0.95,
                "usefulness": 0.9,
                "urgency": 1.0,
            })
            if self._recommendations:
                self._recommendations.add(
                    rec_type="alert",
                    reason=f"Assignment '{a['name']}' is due today for {a['course']}",
                    target_id=f"{a['course']}:{a['name']}",
                    confidence=0.95,
                )

        for a in ctx["upcoming_assignments"]:
            dl = a.get("days_left", 99)
            if dl <= 2:
                urgency = 0.9 if dl <= 1 else 0.7
                items.append({
                    "type": "deadline",
                    "content": f"Assignment '{a['name']}' for {a['course']} due in {dl} day(s)",
                    "confidence": 0.85,
                    "usefulness": 0.8,
                    "urgency": urgency,
                })
                if self._recommendations and dl <= 1:
                    self._recommendations.add(
                        rec_type="reminder",
                        reason=f"'{a['name']}' due in {dl} day(s) for {a['course']}",
                        target_id=f"{a['course']}:{a['name']}",
                        confidence=0.85,
                    )

        for e in ctx["upcoming_exams"]:
            dl = e.get("days_left", 99)
            if dl <= 7:
                items.append({
                    "type": "exam_approaching",
                    "content": f"Exam '{e['name']}' for {e['course']} in {dl} day(s)",
                    "confidence": 0.8,
                    "usefulness": 0.8,
                    "urgency": 0.6 + max(0, (7 - dl) / 10),
                })

        for assignment in ctx["overdue_assignments"]:
            items.append({
                "type": "overdue",
                "content": f"OVERDUE: '{assignment['name']}' for {assignment['course']} was due {assignment['due_date']}",
                "confidence": 0.95,
                "usefulness": 0.85,
                "urgency": 1.0,
            })

        return items

    def analyze_goals(self) -> list[dict]:
        if not self._goals:
            return []
        items = []
        for g in self._goals.get_goals_for_recommendations():
            if g["is_stalled"]:
                items.append({
                    "type": "stalled_goal",
                    "content": f"Goal '{g['title']}' has not progressed",
                    "confidence": 0.6,
                    "usefulness": 0.6,
                    "urgency": 0.3,
                })
            if g["deadline"]:
                try:
                    deadline_date = date.fromisoformat(g["deadline"])
                    days_left = (deadline_date - date.today()).days
                    if 0 <= days_left <= 3:
                        items.append({
                            "type": "goal_deadline",
                            "content": f"Goal '{g['title']}' due in {days_left} day(s) ({g['progress_pct']}% complete)",
                            "confidence": 0.8,
                            "usefulness": 0.7,
                            "urgency": 0.7 + max(0, (3 - days_left) / 10),
                        })
                except (ValueError, TypeError):
                    pass
        return items

    def get_agenda_items(self) -> list[dict]:
        self.ensure_initialized()
        return self.analyze_courses() + self.analyze_goals()

    def generate_study_recommendations(self) -> list[dict]:
        self.ensure_initialized()
        if not self._college or not self._recommendations:
            return []
        ctx = self._college.get_academic_context()
        now = date.today()

        for c in self._college.get_all_courses():
            for e in c.exams:
                d = e.days_until()
                if d is None:
                    continue
                if 3 < d <= 7:
                    self._recommendations.add(
                        rec_type="study_session",
                        reason=f"Exam '{e.name}' for {c.name} in {d} day(s) — schedule a study session",
                        target_id=f"{c.name}:{e.name}",
                        confidence=0.7,
                    )
                elif 1 < d <= 3:
                    self._recommendations.add(
                        rec_type="study_guide",
                        reason=f"Exam '{e.name}' for {c.name} in {d} day(s) — create study guide",
                        target_id=f"{c.name}:{e.name}",
                        confidence=0.8,
                    )
                elif d <= 1 and d >= 0:
                    self._recommendations.add(
                        rec_type="flashcard_task",
                        reason=f"Exam '{e.name}' for {c.name} TOMORROW — generate flashcards",
                        target_id=f"{c.name}:{e.name}",
                        confidence=0.9,
                    )

            for a in c.assignments:
                if a.status == "submitted":
                    continue
                d = a.days_until_due()
                if d is None:
                    continue
                if 0 < d <= 2:
                    self._recommendations.add(
                        rec_type="assignment_reminder",
                        reason=f"'{a.name}' for {c.name} due in {d} day(s)",
                        target_id=f"{c.name}:{a.name}",
                        confidence=0.85,
                    )

        return self._recommendations.get_active()

    def get_briefing_items(self) -> list[dict]:
        items = []
        if not self._college:
            return items
        ctx = self._college.get_academic_context()

        for a in ctx["due_today"]:
            items.append({
                "type": "urgent",
                "priority": "high",
                "content": f"Assignment due TODAY: {a['name']} for {a['course']}",
            })
        for a in ctx["overdue_assignments"]:
            items.append({
                "type": "overdue",
                "priority": "high",
                "content": f"OVERDUE: '{a['name']}' for {a['course']}",
            })
        for a in ctx["upcoming_assignments"]:
            dl = a.get("days_left", 99)
            if dl <= 2:
                items.append({
                    "type": "deadline",
                    "priority": "high",
                    "content": f"{a['name']} for {a['course']} due in {dl} day(s)",
                })
            else:
                items.append({
                    "type": "upcoming",
                    "priority": "medium",
                    "content": f"{a['name']} for {a['course']} due in {dl} day(s)",
                })
        for e in ctx["upcoming_exams"]:
            dl = e.get("days_left", 99)
            priority = "high" if dl <= 3 else "medium"
            items.append({
                "type": "exam",
                "priority": priority,
                "content": f"{e['name']} for {e['course']} in {dl} day(s)",
            })

        return items
