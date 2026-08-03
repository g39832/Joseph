"""
executive/cognitive_core/self_improvement_engine.py
-----------------------------------------------------
Self-Improvement Engine — tracks system performance over time,
detects weak engines, underperforming strategies, and outputs
improvement recommendations (not code).
"""

import json
import logging
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class SelfImprovementEngine:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "self_improvement.json"
        self._metrics: dict = {
            "recommendations": {"accepted": 0, "declined": 0, "total": 0},
            "goals": {"completed": 0, "stalled": 0, "total": 0},
            "study_sessions": {"completed": 0, "planned": 0},
            "focus_sessions": {"completed": 0, "minutes_logged": 0},
            "cycles_run": 0,
            "improvement_log": [],
        }
        self._load()

    def _load(self):
        try:
            if self._file.exists():
                loaded = json.loads(self._file.read_text(encoding="utf-8"))
                for key in self._metrics:
                    if key in loaded:
                        self._metrics[key] = loaded[key]
        except Exception as e:
            logger.debug(f"Self-improvement load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps(self._metrics, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Self-improvement save failed: {e}")

    def record_recommendation_outcome(self, accepted: bool):
        self._metrics["recommendations"]["total"] += 1
        if accepted:
            self._metrics["recommendations"]["accepted"] += 1
        else:
            self._metrics["recommendations"]["declined"] += 1
        self._save()

    def record_goal_outcome(self, completed: bool):
        self._metrics["goals"]["total"] += 1
        if completed:
            self._metrics["goals"]["completed"] += 1
        else:
            self._metrics["goals"]["stalled"] += 1
        self._save()

    def record_study_session(self, completed: bool):
        self._metrics["study_sessions"]["planned"] += 1
        if completed:
            self._metrics["study_sessions"]["completed"] += 1
        self._save()

    def record_focus_session(self, minutes: int):
        self._metrics["focus_sessions"]["completed"] += 1
        self._metrics["focus_sessions"]["minutes_logged"] += minutes
        self._save()

    def record_cycle(self):
        self._metrics["cycles_run"] += 1
        self._save()

    def detect_weak_engines(self) -> list[dict]:
        issues = []
        rec = self._metrics["recommendations"]
        if rec["total"] >= 5:
            acceptance_rate = rec["accepted"] / rec["total"] if rec["total"] > 0 else 0
            if acceptance_rate < 0.3:
                issues.append({
                    "engine": "recommendation_store",
                    "severity": "medium",
                    "signal": f"Low acceptance rate: {acceptance_rate:.0%}",
                    "suggestion": "Review recommendation quality — consider lowering confidence threshold or refining triggers",
                })
        goals = self._metrics["goals"]
        if goals["total"] >= 3:
            stall_rate = goals["stalled"] / goals["total"] if goals["total"] > 0 else 0
            if stall_rate > 0.5:
                issues.append({
                    "engine": "initiative_engine",
                    "severity": "high",
                    "signal": f"High goal stall rate: {stall_rate:.0%}",
                    "suggestion": "Goals may be too ambitious — break into smaller milestones, add more frequent recovery checks",
                })
        study = self._metrics["study_sessions"]
        if study["planned"] >= 5:
            completion_rate = study["completed"] / study["planned"] if study["planned"] > 0 else 0
            if completion_rate < 0.4:
                issues.append({
                    "engine": "study",
                    "severity": "medium",
                    "signal": f"Low study session completion: {completion_rate:.0%}",
                    "suggestion": "Study sessions may be too long or poorly timed — consider shorter sessions or better scheduling",
                })
        return issues

    def get_improvement_recommendations(self) -> list[dict]:
        issues = self.detect_weak_engines()
        recommendations = []
        for issue in issues:
            recommendations.append({
                "type": "improvement",
                "target_engine": issue["engine"],
                "severity": issue["severity"],
                "reason": issue["signal"],
                "suggestion": issue["suggestion"],
                "generated_at": datetime.now().isoformat(),
            })
        if self._metrics["cycles_run"] == 0:
            recommendations.append({
                "type": "onboarding",
                "target_engine": "cognitive_core",
                "severity": "low",
                "reason": "No cognitive cycles have been run yet",
                "suggestion": "Run initial cognitive cycle to establish baseline metrics",
                "generated_at": datetime.now().isoformat(),
            })
        self._metrics["improvement_log"].extend(recommendations)
        self._save()
        return recommendations

    def get_status(self) -> dict:
        rec = self._metrics["recommendations"]
        acceptance_rate = rec["accepted"] / rec["total"] if rec["total"] > 0 else 0
        goals = self._metrics["goals"]
        stall_rate = goals["stalled"] / goals["total"] if goals["total"] > 0 else 0
        study = self._metrics["study_sessions"]
        study_completion = study["completed"] / study["planned"] if study["planned"] > 0 else 0
        return {
            "cycles_run": self._metrics["cycles_run"],
            "recommendation_acceptance_rate": round(acceptance_rate, 3),
            "goal_stall_rate": round(stall_rate, 3),
            "study_completion_rate": round(study_completion, 3),
            "focus_minutes_logged": self._metrics["focus_sessions"]["minutes_logged"],
            "improvements_generated": len(self._metrics["improvement_log"]),
            "weak_engines": len(self.detect_weak_engines()),
        }
