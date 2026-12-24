import json
import logging
import time
from datetime import datetime, time as dtime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


HOUR_CLASSIFICATIONS = {
    "study": list(range(8, 22)),
    "rest": [22, 23, 0, 1, 2, 3, 4, 5, 6, 7],
    "idle": [],
}


class BehaviorScheduler:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "behavior_schedule.json"
        self._config = {
            "study_hours": {"start": 8, "end": 22},
            "rest_hours": {"start": 22, "end": 8},
            "idle_hours": [],
            "throttle_settings": {
                "knowledge_graph_updates": {"max_per_hour_study": 6, "max_per_hour_rest": 2, "max_per_hour_idle": 1},
                "research_scheduler_cycles": {"max_per_hour_study": 4, "max_per_hour_rest": 1, "max_per_hour_idle": 0},
                "study_guide_generation": {"max_per_hour_study": 3, "max_per_hour_rest": 1, "max_per_hour_idle": 0},
                "continuous_learning_cycles": {"max_per_hour_study": 3, "max_per_hour_rest": 1, "max_per_hour_idle": 0},
            },
        }
        self._usage_log: list[dict] = []
        self._load()

    def _load(self):
        try:
            if self._file.exists():
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                stored = raw.get("config", {})
                if stored:
                    self._config.update(stored)
                self._usage_log = raw.get("usage_log", [])
        except Exception as e:
            logger.debug(f"Behavior schedule load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps({
                "config": self._config,
                "usage_log": self._usage_log[-500:],
            }, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Behavior schedule save failed: {e}")

    def get_current_period(self) -> str:
        now = datetime.now()
        current_hour = now.hour
        study_start = self._config["study_hours"]["start"]
        study_end = self._config["study_hours"]["end"]
        idle_hours = self._config.get("idle_hours", [])

        if current_hour in idle_hours:
            return "idle"
        if study_start <= current_hour < study_end:
            return "study"
        return "rest"

    def get_throttle_limit(self, engine_type: str) -> int:
        period = self.get_current_period()
        settings = self._config.get("throttle_settings", {}).get(engine_type, {})
        return settings.get(f"max_per_hour_{period}", 999)

    def _count_usage_last_hour(self, engine_type: str) -> int:
        now = time.time()
        cutoff = now - 3600
        return sum(1 for e in self._usage_log
                   if e.get("engine_type") == engine_type and e.get("timestamp", 0) > cutoff)

    def should_throttle(self, engine_type: str) -> tuple[bool, str]:
        limit = self.get_throttle_limit(engine_type)
        used = self._count_usage_last_hour(engine_type)
        if used >= limit:
            period = self.get_current_period()
            return True, f"Throttled: {engine_type} used {used}/{limit} times this hour in {period} period"
        return False, ""

    def record_activity(self, engine_type: str, metadata: Optional[dict] = None):
        self._usage_log.append({
            "engine_type": engine_type,
            "period": self.get_current_period(),
            "timestamp": time.time(),
            "datetime": datetime.now().isoformat(),
            "metadata": metadata or {},
        })
        self._save()

    def set_study_hours(self, start: int, end: int):
        self._config["study_hours"] = {"start": start, "end": end}
        self._save()

    def set_rest_hours(self, start: int, end: int):
        self._config["rest_hours"] = {"start": start, "end": end}
        self._save()

    def set_idle_hours(self, hours: list[int]):
        self._config["idle_hours"] = hours
        self._save()

    def get_status(self) -> dict:
        period = self.get_current_period()
        throttle_status = {}
        for engine_type in self._config.get("throttle_settings", {}):
            limit = self.get_throttle_limit(engine_type)
            used = self._count_usage_last_hour(engine_type)
            throttle_status[engine_type] = {
                "limit_per_hour": limit,
                "used_this_hour": used,
                "throttled": used >= limit,
            }
        return {
            "current_period": period,
            "study_hours": self._config.get("study_hours", {}),
            "rest_hours": self._config.get("rest_hours", {}),
            "idle_hours": self._config.get("idle_hours", []),
            "throttle_status": throttle_status,
            "total_activities_logged": len(self._usage_log),
        }
