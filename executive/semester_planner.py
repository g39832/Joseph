"""
executive/semester_planner.py
-------------------------------
Import courses, generate timelines, forecast workload, produce weekly plans.
"""

import json
import logging
from collections import defaultdict
from datetime import date, timedelta, datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class SemesterPlanner:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._plans_file = self._data_dir / "semester_plans.json"
        self._plans: list[dict] = []
        self._college = None
        self._load()

    def wire_college_mode(self, college):
        self._college = college

    def _load(self):
        try:
            if self._plans_file.exists():
                self._plans = json.loads(self._plans_file.read_text(encoding="utf-8"))
        except Exception as e:
            logger.debug(f"Semester plans load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._plans_file.write_text(
                json.dumps(self._plans, indent=2), encoding="utf-8",
            )
        except Exception as e:
            logger.warning(f"Failed to save semester plans: {e}")

    def generate_timeline(self, semester_name: str,
                          start_date: date, end_date: date) -> dict:
        if not self._college:
            return {"error": "College mode not wired"}
        courses = self._college.get_all_courses()
        events = []
        for course in courses:
            cname = course.name
            for assignment in course.assignments:
                try:
                    d = date.fromisoformat(assignment.due_date)
                    events.append({
                        "type": "assignment",
                        "course": cname,
                        "title": assignment.name,
                        "date": assignment.due_date,
                        "weight": 0,
                    })
                except (ValueError, TypeError):
                    pass
            for exam in course.exams:
                try:
                    d = exam.exam_date
                    if d:
                        events.append({
                            "type": "exam",
                            "course": cname,
                            "title": exam.name,
                            "date": exam.date_str,
                            "topics": exam.topics or [],
                        })
                except (ValueError, TypeError):
                    pass
                except (ValueError, TypeError):
                    pass
        events.sort(key=lambda e: e["date"])
        timeline = {
            "semester_name": semester_name,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "total_events": len(events),
            "events": events,
            "generated_at": datetime.now().isoformat(),
        }
        self._plans.append(timeline)
        if len(self._plans) > 20:
            self._plans = self._plans[-20:]
        self._save()
        return timeline

    def forecast_workload(self, semester_name: str,
                          start_date: date, end_date: date) -> list[dict]:
        if not self._college:
            return []
        courses = self._college.get_all_courses()
        weekly_events = defaultdict(list)
        for course in courses:
            for assignment in course.assignments:
                try:
                    d = date.fromisoformat(assignment.due_date)
                    week = d.isocalendar()[1]
                    weekly_events[week].append({
                        "course": course.name,
                        "title": assignment.name,
                        "type": "assignment",
                        "date": assignment.due_date,
                        "weight": 0,
                    })
                except (ValueError, TypeError):
                    pass
            for exam in course.exams:
                try:
                    d = exam.exam_date
                    if d:
                        week = d.isocalendar()[1]
                        weekly_events[week].append({
                            "course": course.name,
                            "title": exam.name,
                            "type": "exam",
                            "date": exam.date_str,
                        })
                except (ValueError, TypeError):
                    pass
        forecast = []
        for week_num in sorted(weekly_events.keys()):
            events = weekly_events[week_num]
            load = "low"
            if len(events) >= 5:
                load = "critical"
            elif len(events) >= 3:
                load = "high"
            elif len(events) >= 2:
                load = "medium"
            forecast.append({
                "week": week_num,
                "event_count": len(events),
                "load": load,
                "events": events,
            })
        return forecast

    def generate_weekly_plan(self, semester_name: str,
                             week_start: date) -> dict:
        if not self._college:
            return {"error": "College mode not wired"}
        week_end = week_start + timedelta(days=6)
        courses = self._college.get_all_courses()
        items = []
        for course in courses:
            for assignment in course.assignments:
                try:
                    d = date.fromisoformat(assignment.due_date)
                    if week_start <= d <= week_end:
                        items.append({
                            "type": "assignment",
                            "course": course.name,
                            "title": assignment.name,
                            "due": assignment.due_date,
                        })
                except (ValueError, TypeError):
                    pass
            for exam in course.exams:
                try:
                    d = exam.exam_date
                    if d and week_start <= d <= week_end:
                        items.append({
                            "type": "exam",
                            "course": course.name,
                            "title": exam.name,
                            "date": exam.date_str,
                        })
                except (ValueError, TypeError):
                    pass
        focus_areas = []
        for item in items:
            if item["type"] == "exam":
                focus_areas.append(f"Study for {item['course']} {item['title']}")
            elif item["type"] == "assignment":
                focus_areas.append(f"Complete {item['title']} for {item['course']}")
        plan = {
            "semester_name": semester_name,
            "week_start": week_start.isoformat(),
            "week_end": week_end.isoformat(),
            "items": items,
            "focus_areas": focus_areas,
            "generated_at": datetime.now().isoformat(),
        }
        return plan

    def get_plans(self) -> list[dict]:
        return self._plans

    def get_recent_forecast(self, semester_name: str) -> list[dict]:
        for p in reversed(self._plans):
            if p.get("semester_name") == semester_name:
                return self.forecast_workload(
                    semester_name,
                    date.fromisoformat(p["start_date"]),
                    date.fromisoformat(p["end_date"]),
                )
        return []

    def get_status(self) -> dict:
        return {
            "total_plans": len(self._plans),
            "wired": self._college is not None,
        }
