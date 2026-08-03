import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


MODE_OFF = "OFF"
MODE_PASSIVE = "PASSIVE"
MODE_ACTIVE = "ACTIVE"
MODE_DEEP_WORK = "DEEP_WORK"
MODE_AUTONOMOUS = "AUTONOMOUS"

MODE_ORDER = {
    MODE_OFF: 0,
    MODE_PASSIVE: 1,
    MODE_ACTIVE: 2,
    MODE_DEEP_WORK: 3,
    MODE_AUTONOMOUS: 4,
}

SUPPRESSED_ACTIONS_BY_MODE = {
    MODE_OFF: [
        "complete_assignment", "exam_prep", "exam_prep_urgent",
        "recover_goal", "strengthen_foundations", "generate_study_guide",
        "background_research", "ingest_material", "send_notification",
        "make_recommendation", "save_snapshot", "generate_briefing",
        "analyze_project", "run_research_cycle", "start_focus_session",
    ],
    MODE_PASSIVE: [
        "send_notification", "make_recommendation",
        "complete_assignment", "recover_goal",
    ],
    MODE_DEEP_WORK: [
        "send_notification", "make_recommendation",
        "background_research", "analyze_project",
    ],
    MODE_ACTIVE: [],
    MODE_AUTONOMOUS: [],
}


ACTION_CATEGORIES = {
    "complete_assignment": "academic",
    "exam_prep": "academic",
    "exam_prep_urgent": "academic",
    "recover_goal": "initiative",
    "strengthen_foundations": "learning",
    "generate_study_guide": "learning",
    "background_research": "background",
    "ingest_material": "background",
    "send_notification": "communication",
    "make_recommendation": "proactivity",
    "save_snapshot": "workspace",
    "generate_briefing": "briefing",
    "analyze_project": "engineering",
    "run_research_cycle": "background",
    "start_focus_session": "focus",
}


class RuntimeModeManager:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "runtime_mode.json"
        self._current_mode: str = MODE_ACTIVE
        self._mode_history: list[dict] = []
        self._mode_entered_at: Optional[str] = None
        self._load()

    def _load(self):
        try:
            if self._file.exists():
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                self._current_mode = raw.get("current_mode", MODE_ACTIVE)
                self._mode_history = raw.get("mode_history", [])
                self._mode_entered_at = raw.get("mode_entered_at")
        except Exception as e:
            logger.debug(f"Runtime mode load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps({
                "current_mode": self._current_mode,
                "mode_history": self._mode_history[-100:],
                "mode_entered_at": self._mode_entered_at,
            }, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Runtime mode save failed: {e}")

    def set_mode(self, mode: str) -> dict:
        mode_upper = mode.upper()
        if mode_upper not in MODE_ORDER:
            return {"success": False, "error": f"Unknown mode: {mode}. Valid: {list(MODE_ORDER.keys())}"}

        previous = self._current_mode
        if mode_upper == previous:
            return {"success": True, "mode": mode_upper, "note": "already in this mode"}

        now = datetime.now().isoformat()
        self._mode_history.append({
            "from": previous,
            "to": mode_upper,
            "timestamp": now,
        })
        self._current_mode = mode_upper
        self._mode_entered_at = now
        self._save()
        logger.info(f"Runtime mode: {previous} -> {mode_upper}")
        return {"success": True, "previous_mode": previous, "mode": mode_upper}

    def get_mode(self) -> str:
        return self._current_mode

    def can_execute(self, action_type: str) -> tuple[bool, str]:
        suppressed = SUPPRESSED_ACTIONS_BY_MODE.get(self._current_mode, [])
        if action_type in suppressed:
            return False, f"Action '{action_type}' is suppressed in {self._current_mode} mode"
        return True, ""

    def suppress_rules_by_mode(self) -> list[str]:
        return list(SUPPRESSED_ACTIONS_BY_MODE.get(self._current_mode, []))

    def get_mode_hierarchy_rank(self) -> int:
        return MODE_ORDER.get(self._current_mode, 0)

    def get_status(self) -> dict:
        return {
            "current_mode": self._current_mode,
            "mode_entered_at": self._mode_entered_at or "never",
            "mode_rank": self.get_mode_hierarchy_rank(),
            "suppressed_actions": self.suppress_rules_by_mode(),
            "mode_changes": len(self._mode_history),
            "available_modes": list(MODE_ORDER.keys()),
        }
