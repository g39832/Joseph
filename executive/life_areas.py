"""
executive/life_areas.py
-------------------------
Manage Education, Career, Projects, Health, Finances, Relationships categories.
Associate goals, tasks, and recommendations with life areas.
"""

import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_AREAS = [
    "Education", "Career", "Projects", "Health", "Finances", "Relationships",
]


class LifeAreaManager:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "life_areas.json"
        self._areas: list[dict] = []
        self._goal_engine = None
        self._id_counter = 0
        self._load()

    def _next_id(self) -> str:
        self._id_counter += 1
        return f"la_{self._id_counter}"

    def wire_goal_engine(self, goal_engine):
        self._goal_engine = goal_engine

    def _load(self):
        try:
            if self._file.exists():
                self._areas = json.loads(self._file.read_text(encoding="utf-8"))
                for area in self._areas:
                    aid = area.get("id", "")
                    if aid.startswith("la_"):
                        try:
                            num = int(aid.split("_")[1])
                            if num > self._id_counter:
                                self._id_counter = num
                        except (IndexError, ValueError):
                            pass
        except Exception as e:
            logger.debug(f"Life areas load skipped: {e}")
        if not self._areas:
            for name in DEFAULT_AREAS:
                self._areas.append({
                    "id": self._next_id(),
                    "name": name,
                    "goal_ids": [],
                    "task_ids": [],
                    "recommendation_ids": [],
                    "notes": "",
                    "created_at": datetime.now().isoformat(),
                })
            self._save()

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(
                json.dumps(self._areas, indent=2), encoding="utf-8",
            )
        except Exception as e:
            logger.warning(f"Failed to save life areas: {e}")

    def add_area(self, name: str, notes: str = "") -> dict:
        area = {
            "id": self._next_id(),
            "name": name,
            "goal_ids": [],
            "task_ids": [],
            "recommendation_ids": [],
            "notes": notes,
            "created_at": datetime.now().isoformat(),
        }
        self._areas.append(area)
        self._save()
        return area

    def remove_area(self, area_id: str) -> bool:
        before = len(self._areas)
        self._areas = [a for a in self._areas if a["id"] != area_id]
        if len(self._areas) < before:
            self._save()
            return True
        return False

    def get_areas(self) -> list[dict]:
        return self._areas

    def get_area(self, area_id: str) -> Optional[dict]:
        for a in self._areas:
            if a["id"] == area_id:
                return a
        return None

    def get_area_by_name(self, name: str) -> Optional[dict]:
        for a in self._areas:
            if a["name"].lower() == name.lower():
                return a
        return None

    def associate_goal(self, area_id: str, goal_id: str) -> bool:
        area = self.get_area(area_id)
        if not area:
            return False
        if goal_id not in area["goal_ids"]:
            area["goal_ids"].append(goal_id)
            self._save()
        return True

    def associate_task(self, area_id: str, task_id: str) -> bool:
        area = self.get_area(area_id)
        if not area:
            return False
        if task_id not in area["task_ids"]:
            area["task_ids"].append(task_id)
            self._save()
        return True

    def associate_recommendation(self, area_id: str, rec_id: str) -> bool:
        area = self.get_area(area_id)
        if not area:
            return False
        if rec_id not in area["recommendation_ids"]:
            area["recommendation_ids"].append(rec_id)
            self._save()
        return True

    def get_balance_report(self) -> dict:
        goal_counts = {}
        for a in self._areas:
            goal_counts[a["name"]] = len(a["goal_ids"])
        max_goals = max(goal_counts.values()) if goal_counts else 1
        imbalance_score = 0
        for count in goal_counts.values():
            if max_goals > 0:
                imbalance_score += abs(count - max_goals)
        total_goals = sum(goal_counts.values())
        return {
            "goal_distribution": goal_counts,
            "total_goals": total_goals,
            "areas_count": len(self._areas),
            "imbalance_score": imbalance_score,
            "most_focused": max(goal_counts, key=goal_counts.get) if goal_counts else None,
            "neglected_areas": [
                name for name, count in goal_counts.items()
                if count == 0
            ],
        }

    def suggest_area_for_goal(self, goal_title: str) -> str:
        title_lower = goal_title.lower()
        keywords = {
            "Education": ["study", "course", "exam", "class", "learn", "assignment", "homework", "lecture", "grade", "semester", "academic", "degree", "certification"],
            "Career": ["job", "interview", "resume", "portfolio", "networking", "promotion", "career", "salary", "work", "professional", "skill", "salary"],
            "Projects": ["project", "build", "develop", "create", "launch", "app", "software", "feature", "code", "deploy", "github", "repository"],
            "Health": ["health", "exercise", "workout", "diet", "sleep", "meditate", "doctor", "therapy", "fitness", "nutrition", "wellness", "gym"],
            "Finances": ["finance", "budget", "save", "invest", "debt", "money", "tax", "income", "expense", "bank", "loan", "crypto", "stock"],
            "Relationships": ["family", "friend", "partner", "social", "date", "relationship", "call", "meet", "connect", "community", "volunteer"],
        }
        scores = {}
        for area, words in keywords.items():
            scores[area] = sum(1 for w in words if w in title_lower)
        if max(scores.values()) > 0:
            return max(scores, key=scores.get)
        return "Projects"

    def get_status(self) -> dict:
        return {
            "areas": len(self._areas),
            "balance_report": self.get_balance_report(),
        }
