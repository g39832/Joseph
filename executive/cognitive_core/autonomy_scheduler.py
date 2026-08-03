"""
executive/cognitive_core/autonomy_scheduler.py
-----------------------------------------------
Autonomy Scheduler — controls WHEN the system acts.
Enforces throttling, deduplication, loop prevention,
max actions per hour, and idle-time boosting.
"""

import hashlib
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class AutonomyScheduler:
    def __init__(self, data_dir: Optional[Path] = None,
                 max_actions_per_hour: int = 8,
                 cooldown_seconds: int = 300):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "autonomy_scheduler.json"
        self._max_per_hour = max_actions_per_hour
        self._cooldown = cooldown_seconds
        self._action_log: list[dict] = []
        self._action_hashes: set[str] = set()
        self._suppressed_hashes: set[str] = set()
        self._load()

    def _load(self):
        try:
            if self._file.exists():
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                self._action_log = raw.get("action_log", [])
                self._action_hashes = set(raw.get("action_hashes", []))
                self._suppressed_hashes = set(raw.get("suppressed_hashes", []))
        except Exception as e:
            logger.debug(f"Autonomy scheduler load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps({
                "action_log": self._action_log[-200:],
                "action_hashes": list(self._action_hashes),
                "suppressed_hashes": list(self._suppressed_hashes),
            }, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Autonomy scheduler save failed: {e}")

    def _action_hash(self, action: dict) -> str:
        key = f"{action.get('action_type', '')}:{action.get('target_id', '')}:{action.get('target_engine', '')}"
        return hashlib.md5(key.encode()).hexdigest()[:16]

    def should_execute(self, action: dict) -> tuple[bool, str]:
        ahash = self._action_hash(action)
        if ahash in self._suppressed_hashes:
            return False, "Permanently suppressed (low-value)"

        if ahash in self._action_hashes:
            return False, "Duplicate action — already scheduled"

        now = time.time()
        one_hour_ago = now - 3600
        recent = [a for a in self._action_log
                  if a.get("timestamp", 0) > one_hour_ago]
        if len(recent) >= self._max_per_hour:
            return False, f"Rate limited: {len(recent)} actions in last hour (max {self._max_per_hour})"

        if self._action_log:
            last_time = self._action_log[-1].get("timestamp", 0)
            if now - last_time < self._cooldown:
                remaining = int(self._cooldown - (now - last_time))
                return False, f"Cooldown active: {remaining}s remaining"

        return True, ""

    def record_execution(self, action: dict):
        ahash = self._action_hash(action)
        self._action_hashes.add(ahash)
        self._action_log.append({
            "hash": ahash,
            "action_type": action.get("action_type", ""),
            "target_engine": action.get("target_engine", ""),
            "priority_score": action.get("priority_score", 0),
            "timestamp": time.time(),
            "executed_at": datetime.now().isoformat(),
        })
        self._prune_old_hashes()
        self._save()

    def suppress_action(self, action: dict):
        ahash = self._action_hash(action)
        self._suppressed_hashes.add(ahash)
        self._action_hashes.discard(ahash)
        self._save()

    def _prune_old_hashes(self):
        now = time.time()
        cutoff = now - 86400
        self._action_log = [a for a in self._action_log
                            if a.get("timestamp", 0) > cutoff]
        recent_hashes = {a["hash"] for a in self._action_log}
        self._action_hashes = self._action_hashes & recent_hashes

    def get_recent_actions(self, limit: int = 10) -> list[dict]:
        return list(reversed(self._action_log[-limit:]))

    def get_status(self) -> dict:
        now = time.time()
        one_hour_ago = now - 3600
        recent_count = sum(1 for a in self._action_log
                           if a.get("timestamp", 0) > one_hour_ago)
        last_action = self._action_log[-1] if self._action_log else None
        cooldown_remaining = 0
        if last_action:
            elapsed = now - last_action.get("timestamp", 0)
            cooldown_remaining = max(0, self._cooldown - elapsed)
        return {
            "total_actions_executed": len(self._action_log),
            "actions_last_hour": recent_count,
            "max_per_hour": self._max_per_hour,
            "cooldown_remaining_seconds": int(cooldown_remaining),
            "suppressed_actions": len(self._suppressed_hashes),
            "last_action_type": last_action.get("action_type", "") if last_action else "none",
            "rate_limited": recent_count >= self._max_per_hour,
        }
