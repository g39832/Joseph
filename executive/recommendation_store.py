import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DATA_DIR = Path("data")
RECOMMENDATIONS_FILE = DATA_DIR / "recommendations.json"


class RecommendationStore:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = data_dir or DATA_DIR
        self._file = self._data_dir / "recommendations.json"
        self._recommendations: list[dict] = []
        self._ensure_data_dir()
        self._load()

    def _ensure_data_dir(self):
        self._data_dir.mkdir(parents=True, exist_ok=True)

    def _load(self):
        if self._file.exists():
            try:
                with open(self._file, "r") as f:
                    self._recommendations = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load recommendations: {e}")
                self._recommendations = []

    def _save(self):
        try:
            with open(self._file, "w") as f:
                json.dump(self._recommendations, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save recommendations: {e}")

    def _dedup_key(self, recommendation: dict) -> str:
        return f"{recommendation.get('type', '')}:{recommendation.get('reason', '')}:{recommendation.get('target_id', '')}"

    def add(self, rec_type: str, reason: str, target_id: str = "", confidence: float = 0.5, details: Optional[dict] = None) -> dict:
        entry = {
            "type": rec_type,
            "reason": reason,
            "target_id": target_id,
            "confidence": confidence,
            "created_at": datetime.now().isoformat(),
            "completed": False,
            "details": details or {},
        }
        key = self._dedup_key(entry)
        for existing in self._recommendations:
            if not existing.get("completed") and self._dedup_key(existing) == key:
                logger.debug(f"Duplicate recommendation skipped: {key}")
                return existing
        self._recommendations.append(entry)
        self._save()
        logger.info(f"Recommendation added: {rec_type} — {reason[:60]}")
        return entry

    def mark_completed(self, entry_index: int) -> bool:
        if 0 <= entry_index < len(self._recommendations):
            self._recommendations[entry_index]["completed"] = True
            self._save()
            return True
        return False

    def get_active(self, rec_type: Optional[str] = None) -> list[dict]:
        results = [r for r in self._recommendations if not r["completed"]]
        if rec_type:
            results = [r for r in results if r["type"] == rec_type]
        return sorted(results, key=lambda r: (-r["confidence"], r["created_at"] or ""))

    def get_pending_count(self) -> int:
        return len([r for r in self._recommendations if not r["completed"]])

    def clear_completed(self):
        self._recommendations = [r for r in self._recommendations if not r["completed"]]
        self._save()

    def get_summary(self) -> str:
        active = self.get_active()
        if not active:
            return "No pending recommendations."
        lines = ["## Active Recommendations"]
        for r in active:
            lines.append(f"- [{r['type']}] {r['reason'][:80]}")
        return "\n".join(lines)
