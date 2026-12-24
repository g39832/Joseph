import logging
from datetime import datetime
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class BriefingEngine:
    def __init__(self, goal_engine=None):
        self._goal_engine = goal_engine
        self._observers: list[Callable] = []
        self._college_mode_provider: Optional[Callable] = None
        self._study_agent_provider: Optional[Callable] = None
        self._initiative_provider: Optional[Callable] = None
        self._context_provider: Optional[Callable] = None
        self._focus_provider: Optional[Callable] = None

    def register_observer(self, observer: Callable):
        self._observers.append(observer)

    def register_college_mode(self, provider: Callable):
        self._college_mode_provider = provider

    def register_study_agent(self, provider: Callable):
        self._study_agent_provider = provider

    def register_initiative_engine(self, provider: Callable):
        self._initiative_provider = provider

    def register_context_engine(self, provider: Callable):
        self._context_provider = provider

    def register_focus_engine(self, provider: Callable):
        self._focus_provider = provider

    def gather_context(self) -> dict:
        context = {
            "time": datetime.now(),
            "goals": None,
            "items": [],
        }
        if self._goal_engine:
            context["goals"] = self._goal_engine.get_goal_summary()
            focus = self._goal_engine.get_daily_focus()
            if focus:
                context["items"].append({
                    "type": "goals",
                    "priority": "high",
                    "content": "Daily focus: " + ", ".join(g.title for g in focus),
                })

        initiative = self._initiative_provider() if self._initiative_provider else None
        if initiative:
            actions = initiative.recommend_next_actions()
            for a in actions[:3]:
                priority = "high" if a["urgency"] in ("critical", "high") else "medium"
                context["items"].append({
                    "type": "action",
                    "priority": priority,
                    "content": a["suggested_next"],
                })

        study = self._study_agent_provider() if self._study_agent_provider else None
        if study:
            study_items = study.get_briefing_items()
            context["items"].extend(study_items)

        college = self._college_mode_provider() if self._college_mode_provider else None
        if college:
            stalled = college.get_stalled_courses()
            if stalled:
                context["items"].append({
                    "type": "warning",
                    "priority": "medium",
                    "content": f"{len(stalled)} course(s) need attention: {', '.join(c.name for c in stalled)}",
                })

        focus = self._focus_provider() if self._focus_provider else None
        if focus:
            stats = focus.get_statistics()
            today_min = stats.get("today_minutes", 0)
            streak = stats.get("streak_days", 0)
            if today_min > 0:
                context["items"].append({
                    "type": "focus",
                    "priority": "low",
                    "content": f"Focus today: {today_min}min | Streak: {streak} day(s)",
                })

        if self._goal_engine:
            stalled = self._goal_engine.get_stalled_goals()
            if stalled:
                context["items"].append({
                    "type": "warning",
                    "priority": "medium",
                    "content": f"{len(stalled)} stalled goal(s): {', '.join(g.title for g in stalled)}",
                })
            overdue = self._goal_engine.get_overdue_goals()
            if overdue:
                context["items"].append({
                    "type": "warning",
                    "priority": "high",
                    "content": f"{len(overdue)} goal(s) past deadline",
                })

        for observer in self._observers:
            try:
                result = observer()
                if result:
                    context["items"].extend(result if isinstance(result, list) else [result])
            except Exception as e:
                logger.debug(f"Briefing observer error: {e}")

        return context

    def _time_greeting(self, hour: int) -> str:
        if 5 <= hour < 12:
            return "Good morning"
        elif 12 <= hour < 17:
            return "Good afternoon"
        elif 17 <= hour < 21:
            return "Good evening"
        return "Hey there"

    def generate(self) -> str:
        ctx = self.gather_context()
        now = ctx["time"]
        greeting = self._time_greeting(now.hour)

        lines = [
            f"{greeting}. It's {now.strftime('%A, %B %d')} at {now.strftime('%I:%M %p')}.",
            "",
        ]

        urgent = [i for i in ctx["items"] if i.get("priority") == "high"]
        normal = [i for i in ctx["items"] if i.get("priority") != "high"]

        if urgent:
            lines.append("Attention required:")
            for item in urgent:
                lines.append(f"  \u2022 {item['content']}")
            lines.append("")

        if ctx["goals"]:
            lines.append("Goals:")
            lines.append(f"  {ctx['goals']}")
            lines.append("")

        if normal:
            lines.append("Also on your radar:")
            for item in normal:
                lines.append(f"  \u2022 {item['content']}")

        lines.append("")
        lines.append("What shall we focus on first?")

        return "\n".join(lines)

    def get_quick_status(self) -> str:
        now = datetime.now()
        parts = [now.strftime("%H:%M")]
        if self._goal_engine:
            active = self._goal_engine.get_active_goals()
            stalled = self._goal_engine.get_stalled_goals()
            if stalled:
                parts.append(f"{len(stalled)} stalled")
            elif active:
                parts.append(f"{len(active)} goals")
        college = self._college_mode_provider() if self._college_mode_provider else None
        if college:
            due = college.get_assignment_due_today()
            if due:
                parts.append(f"{len(due)} due today")
        focus = self._focus_provider() if self._focus_provider else None
        if focus:
            stats = focus.get_statistics()
            if stats.get("today_minutes", 0) > 0:
                parts.append(f"{stats['today_minutes']}min focus")
        return " \u00b7 ".join(parts)
