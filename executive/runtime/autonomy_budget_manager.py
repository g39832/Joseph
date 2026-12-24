import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class AutonomyBudgetManager:
    def __init__(self, data_dir: Optional[Path] = None,
                 max_decisions_per_hour: int = 10,
                 max_recommendations_per_hour: int = 5,
                 max_research_cycles_per_day: int = 6,
                 max_background_actions_per_hour: int = 4):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "autonomy_budget.json"

        self._limits = {
            "decisions": {"per_hour": max_decisions_per_hour, "per_day": max_decisions_per_hour * 16, "soft_multiplier": 0.8},
            "recommendations": {"per_hour": max_recommendations_per_hour, "per_day": max_recommendations_per_hour * 16, "soft_multiplier": 0.8},
            "research_cycles": {"per_hour": max_research_cycles_per_day // 16 + 1, "per_day": max_research_cycles_per_day, "soft_multiplier": 0.8},
            "background_actions": {"per_hour": max_background_actions_per_hour, "per_day": max_background_actions_per_hour * 16, "soft_multiplier": 0.8},
        }

        self._usage_log: list[dict] = []
        self._load()

    def _load(self):
        try:
            if self._file.exists():
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                self._usage_log = raw.get("usage_log", [])
        except Exception as e:
            logger.debug(f"Autonomy budget load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps({
                "usage_log": self._usage_log[-500:],
            }, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Autonomy budget save failed: {e}")

    def _category_for(self, action_type: str) -> str:
        academic = {"complete_assignment", "exam_prep", "exam_prep_urgent", "generate_study_guide", "strengthen_foundations"}
        recommendation = {"make_recommendation", "send_notification"}
        research = {"background_research", "run_research_cycle", "ingest_material"}
        background = {"save_snapshot", "analyze_project", "generate_briefing", "start_focus_session", "recover_goal"}
        if action_type in academic:
            return "decisions"
        if action_type in recommendation:
            return "recommendations"
        if action_type in research:
            return "research_cycles"
        if action_type in background:
            return "background_actions"
        return "decisions"

    def _count_recent(self, category: str, window_seconds: int) -> int:
        now = time.time()
        cutoff = now - window_seconds
        return sum(1 for e in self._usage_log
                   if e.get("category") == category and e.get("timestamp", 0) > cutoff)

    def check_budget(self, action_type: str) -> dict:
        category = self._category_for(action_type)
        limits = self._limits.get(category)
        if not limits:
            return {"allowed": True}

        hour_count = self._count_recent(category, 3600)
        day_count = self._count_recent(category, 86400)

        soft_hour = int(limits["per_hour"] * limits["soft_multiplier"])
        hard_hour = limits["per_hour"]
        hard_day = limits["per_day"]

        if day_count >= hard_day:
            return {
                "allowed": False,
                "category": category,
                "reason": f"Daily hard limit reached for {category}: {day_count}/{hard_day}",
                "hour_count": hour_count,
                "day_count": day_count,
                "hard_limit_hit": True,
            }

        if hour_count >= hard_hour:
            return {
                "allowed": False,
                "category": category,
                "reason": f"Hourly hard limit reached for {category}: {hour_count}/{hard_hour}",
                "hour_count": hour_count,
                "day_count": day_count,
                "hard_limit_hit": True,
            }

        near_soft = hour_count >= soft_hour
        return {
            "allowed": True,
            "category": category,
            "hour_count": hour_count,
            "day_count": day_count,
            "soft_limit_near": near_soft,
            "hard_limit_hit": False,
        }

    def record_usage(self, action_type: str, action: Optional[dict] = None):
        category = self._category_for(action_type)
        now = time.time()
        self._usage_log.append({
            "action_type": action_type,
            "category": category,
            "timestamp": now,
            "datetime": datetime.now().isoformat(),
            "priority_score": action.get("priority_score", 0) if action else 0,
            "target_engine": action.get("target_engine", "") if action else "",
        })
        self._prune_old()
        self._save()

    def _prune_old(self):
        now = time.time()
        cutoff = now - 86400
        self._usage_log = [e for e in self._usage_log if e.get("timestamp", 0) > cutoff]

    def get_usage_report(self) -> dict:
        report = {}
        for category, limits in self._limits.items():
            hour_count = self._count_recent(category, 3600)
            day_count = self._count_recent(category, 86400)
            report[category] = {
                "hour_count": hour_count,
                "hour_limit": limits["per_hour"],
                "day_count": day_count,
                "day_limit": limits["per_day"],
                "soft_limit": int(limits["per_hour"] * limits["soft_multiplier"]),
                "near_soft": hour_count >= int(limits["per_hour"] * limits["soft_multiplier"]),
                "at_hard_hourly": hour_count >= limits["per_hour"],
                "at_hard_daily": day_count >= limits["per_day"],
            }
        return report

    def get_status(self) -> dict:
        return {
            "usage_report": self.get_usage_report(),
            "total_actions_tracked": sum(
                self._count_recent(cat, 86400) for cat in self._limits
            ),
            "any_hard_limit_hit": any(
                self._count_recent(cat, 3600) >= self._limits[cat]["per_hour"]
                or self._count_recent(cat, 86400) >= self._limits[cat]["per_day"]
                for cat in self._limits
            ),
        }
