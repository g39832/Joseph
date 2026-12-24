"""
executive/companion_mode.py
-----------------------------
Background monitoring, context observation, passive assistance.
"""

import json
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class CompanionMode:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "companion_mode.json"
        self._observations: list[dict] = []
        self._context_engine = None
        self._proactivity_engine = None
        self._max_observations = 200
        self._load()

    def wire(self, context_engine=None, proactivity_engine=None):
        self._context_engine = context_engine
        self._proactivity_engine = proactivity_engine

    def _load(self):
        try:
            if self._file.exists():
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                self._observations = raw.get("observations", [])
        except Exception as e:
            logger.debug(f"Companion mode load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(
                json.dumps({"observations": self._observations[-self._max_observations:]}, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            logger.warning(f"Failed to save companion data: {e}")

    def observe(self) -> dict:
        observation = {
            "timestamp": datetime.now().isoformat(),
            "type": "context_snapshot",
            "data": {},
        }
        if self._context_engine:
            try:
                ctx = self._context_engine.current_working_context()
                observation["data"] = {
                    "active_window": ctx.get("active_window", ""),
                    "project": ctx.get("project", ""),
                    "recent_files": (ctx.get("recent_files") or [])[:3],
                    "active_apps": (ctx.get("active_apps") or [])[:3],
                }
            except Exception as e:
                observation["data"] = {"error": str(e)}
        self._observations.append(observation)
        if len(self._observations) > self._max_observations:
            self._observations = self._observations[-self._max_observations:]
        self._save()
        return observation

    def get_recent_observations(self, limit: int = 10) -> list[dict]:
        return self._observations[-limit:]

    def get_context_summary(self) -> str:
        if not self._observations:
            return "No observations yet."
        recent = self._observations[-5:]
        lines = ["## Companion Context Summary", ""]
        current_window = None
        active_projects = set()
        for obs in recent:
            data = obs.get("data", {})
            if data.get("active_window"):
                current_window = data["active_window"]
            if data.get("project"):
                active_projects.add(data["project"])
        if current_window:
            lines.append(f"**Active Window:** {current_window}")
        if active_projects:
            lines.append(f"**Projects:** {', '.join(active_projects)}")
        lines.append(f"**Observations collected:** {len(self._observations)}")
        return "\n".join(lines)

    def generate_passive_suggestions(self) -> list[dict]:
        suggestions = []
        if not self._context_engine:
            return suggestions
        try:
            ctx = self._context_engine.current_working_context()
            project = ctx.get("project", "")
            if project and not self._has_recent_suggestion("project_focus"):
                suggestions.append({
                    "type": "project_focus",
                    "reason": f"You're working in {project}",
                    "confidence": 0.4,
                    "suggestion": f"Would you like me to analyze {project} for tasks or notes?",
                })
            active_window = ctx.get("active_window", "").lower()
            if any(term in active_window for term in ("browser", "chrome", "edge", "firefox")):
                distractions = self._detect_browser_distraction()
                if distractions:
                    suggestions.extend(distractions)
        except Exception as e:
            logger.debug(f"Passive suggestion error: {e}")
        return suggestions

    def _has_recent_suggestion(self, suggestion_type: str) -> bool:
        cutoff = datetime.now() - timedelta(hours=2)
        for obs in reversed(self._observations):
            if obs.get("type") == suggestion_type:
                try:
                    obs_time = datetime.fromisoformat(obs["timestamp"])
                    if obs_time > cutoff:
                        return True
                except (ValueError, TypeError):
                    pass
        return False

    def _detect_browser_distraction(self) -> list[dict]:
        return [
            {
                "type": "browser_awareness",
                "reason": "Browser is active for an extended period",
                "confidence": 0.3,
                "suggestion": "Consider switching to a focused work session.",
            }
        ] if len(self._observations) > 3 else []

    def record_event(self, event_type: str, data: dict = None):
        self._observations.append({
            "timestamp": datetime.now().isoformat(),
            "type": event_type,
            "data": data or {},
        })
        if len(self._observations) > self._max_observations:
            self._observations = self._observations[-self._max_observations:]
        self._save()

    def get_status(self) -> dict:
        return {
            "total_observations": len(self._observations),
            "recent_events": [o["type"] for o in self._observations[-5:]],
            "context_wired": self._context_engine is not None,
        }
