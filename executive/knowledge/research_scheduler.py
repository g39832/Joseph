"""
executive/knowledge/research_scheduler.py
-------------------------------------------
Background Research Scheduler: runs research callbacks during idle time,
rate-limited and non-blocking. Ensures no interference with main execution.
"""

import logging
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class BackgroundResearchScheduler:
    def __init__(self, data_dir: Optional[Path] = None,
                 min_interval_seconds: int = 60,
                 max_cycles_per_hour: int = 10):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "research_scheduler.json"
        self._min_interval = min_interval_seconds
        self._max_per_hour = max_cycles_per_hour
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._callbacks: list[Callable] = []
        self._last_run: Optional[str] = None
        self._cycle_count = 0
        self._cycle_timestamps: list[float] = []
        self._load()

    def _load(self):
        try:
            if self._file.exists():
                import json
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                self._last_run = raw.get("last_run")
                self._cycle_count = raw.get("cycle_count", 0)
        except Exception as e:
            logger.debug(f"Research scheduler load skipped: {e}")

    def _save(self):
        try:
            import json
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps({
                "last_run": self._last_run,
                "cycle_count": self._cycle_count,
            }, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Research scheduler save failed: {e}")

    def register_callback(self, callback: Callable):
        self._callbacks.append(callback)

    def unregister_callback(self, callback: Callable):
        self._callbacks = [c for c in self._callbacks if c != callback]

    def should_run(self) -> bool:
        if self._last_run:
            last = datetime.fromisoformat(self._last_run)
            if (datetime.now() - last).total_seconds() < self._min_interval:
                return False
        now = time.time()
        one_hour_ago = now - 3600
        recent = [t for t in self._cycle_timestamps if t > one_hour_ago]
        if len(recent) >= self._max_per_hour:
            return False
        return True

    def run_cycle(self) -> dict:
        if not self.should_run():
            return {"executed": False, "reason": "Rate limited"}
        results = []
        for callback in self._callbacks:
            try:
                result = callback()
                results.append({"callback": callback.__name__, "success": True, "result": str(result)[:200]})
            except Exception as e:
                logger.debug(f"Research callback '{callback.__name__}' failed: {e}")
                results.append({"callback": callback.__name__, "success": False, "error": str(e)})
        self._last_run = datetime.now().isoformat()
        self._cycle_count += 1
        self._cycle_timestamps.append(time.time())
        self._save()
        return {"executed": True, "cycle": self._cycle_count, "results": results}

    def start_background(self, interval_seconds: int = 300):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, args=(interval_seconds,),
                                        daemon=True, name="research-scheduler")
        self._thread.start()
        logger.info("Background research scheduler started")

    def stop_background(self):
        self._running = False
        logger.info("Background research scheduler stopped")

    def _loop(self, interval: int):
        while self._running:
            try:
                if self.should_run():
                    self.run_cycle()
            except Exception as e:
                logger.debug(f"Research scheduler cycle error: {e}")
            time.sleep(interval)

    def get_status(self) -> dict:
        return {
            "running": self._running,
            "cycle_count": self._cycle_count,
            "callbacks_registered": len(self._callbacks),
            "last_run": self._last_run or "never",
            "rate_limited": not self.should_run(),
        }
