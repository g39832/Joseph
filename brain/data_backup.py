"""
brain/data_backup.py
--------------------
Automated data backup + integrity verification for JOSEPH.

Protects the irreplaceable accumulated intelligence:
  - memory.db, personality_learning.db, notes.db, chroma store,
    knowledge vault, knowledge graph, consolidated memory, config state

Features:
  - create_backup(): safe, consistent snapshot of the data/ directory
  - verify_integrity(): runs sqlite integrity_check on every .db file
  - restore_backup(timestamp): restore from a specific backup
  - cleanup_old(keep=N): prune old backups (keeps newest N)
  - pre_start_check(): verify integrity BEFORE the app starts; if a
    critical DB is corrupt, automatically restore from the last good
    backup
  - schedule_daily(): background thread that backs up daily + on boot

Design:
  - SQLite files are copied via the sqlite3 backup API so the copy is
    consistent even while other threads hold the DB open.
  - Everything is written under settings.DATA_DIR.parent / "backups"
    (i.e. project_root/backups/backup_YYYYMMDD_HHMMSS/).
"""

import logging
import shutil
import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from configs.settings import settings

logger = logging.getLogger(__name__)

# Files that must never be silently corrupted
CRITICAL_SQLITE = [
    "memory.db",
    "personality_learning.db",
    "notes.db",
    "focus_sessions.db",
]

# Whole subdirectories to snapshot
CRITICAL_DIRS = [
    "chroma",
    "knowledge_vault",
    "knowledge_graph",
]

# Individual extra files to snapshot if present
EXTRA_FILES = [
    "consolidated_memory.json",
    "conversation_graph.json",
    "activity_history.json",
    "continuity.json",
    "decision_history.json",
]


class DataBackup:
    """Safe, integrity-checked snapshots of JOSEPH's data directory."""

    def __init__(self, backup_dir: Optional[Path] = None, data_dir: Optional[Path] = None):
        self.data_dir = Path(data_dir) if data_dir else settings.DATA_DIR
        self.backup_dir = Path(backup_dir) if backup_dir else settings.BASE_DIR / "backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._last_backup: Optional[str] = None
        self._last_backup_ok: Optional[bool] = None

    # ------------------------------------------------------------------ #
    # Backup creation
    # ------------------------------------------------------------------ #

    def create_backup(self, label: str = "auto") -> Optional[Path]:
        """
        Create a consistent snapshot of the data directory.

        Returns the backup path, or None on failure.
        """
        with self._lock:
            # Microseconds guarantee unique names even for rapid successive backups,
            # keeping list_backups() ordering deterministic.
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            dest = self.backup_dir / f"backup_{stamp}"
            try:
                dest.mkdir(parents=True, exist_ok=False)
            except FileExistsError:
                dest = self.backup_dir / f"backup_{stamp}_{int(time.time()) % 1000000}"
                dest.mkdir(parents=True, exist_ok=True)

            copied = 0
            failed = []

            # 1) SQLite databases — use backup API for consistency
            for name in CRITICAL_SQLITE:
                src = self.data_dir / name
                if src.exists():
                    try:
                        self._backup_sqlite(src, dest / name)
                        copied += 1
                    except Exception as e:
                        failed.append(f"{name}: {e}")

            # 2) Critical directories
            for dirname in CRITICAL_DIRS:
                src = self.data_dir / dirname
                if src.exists():
                    try:
                        shutil.copytree(src, dest / dirname, dirs_exist_ok=True)
                        copied += 1
                    except Exception as e:
                        failed.append(f"{dirname}: {e}")

            # 3) Extra JSON state files
            for fname in EXTRA_FILES:
                src = self.data_dir / fname
                if src.exists():
                    try:
                        shutil.copy2(src, dest / fname)
                        copied += 1
                    except Exception as e:
                        failed.append(f"{fname}: {e}")

            # 4) Any other .db files we haven't listed (forward-compat)
            for src in self.data_dir.glob("*.db"):
                if src.name not in CRITICAL_SQLITE:
                    try:
                        self._backup_sqlite(src, dest / src.name)
                        copied += 1
                    except Exception as e:
                        failed.append(f"{src.name}: {e}")

            # Write a manifest
            manifest = {
                "created_at": datetime.now().isoformat(),
                "label": label,
                "files_copied": copied,
                "failed": failed,
            }
            (dest / "MANIFEST.json").write_text(
                __import__("json").dumps(manifest, indent=2), encoding="utf-8"
            )

            if failed:
                logger.warning(f"Backup {dest.name} had {len(failed)} failures: {failed}")

            # Verify the backup we just made
            problems = self.verify_backup(dest)
            self._last_backup = dest.name
            self._last_backup_ok = not problems
            if problems:
                logger.warning(f"Backup verification found {len(problems)} issue(s): {problems}")

            logger.info(f"Data backup created: {dest.name} ({copied} items)")
            return dest

    def _backup_sqlite(self, src: Path, dst: Path) -> None:
        """Copy a sqlite database safely via the backup API."""
        src_conn = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
        try:
            dst_conn = sqlite3.connect(str(dst))
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
        finally:
            src_conn.close()

    # ------------------------------------------------------------------ #
    # Integrity verification
    # ------------------------------------------------------------------ #

    def verify_integrity(self) -> list[str]:
        """
        Run sqlite integrity_check on all live .db files.

        Returns a list of problem descriptions (empty = all healthy).
        """
        problems = []
        for src in self.data_dir.glob("*.db"):
            try:
                conn = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
                try:
                    row = conn.execute("PRAGMA integrity_check").fetchone()
                    if not row or row[0] != "ok":
                        problems.append(f"{src.name}: integrity_check = {row[0] if row else 'no result'}")
                finally:
                    conn.close()
            except Exception as e:
                problems.append(f"{src.name}: cannot open ({e})")
        return problems

    def verify_backup(self, backup_path: Path) -> list[str]:
        """Verify every sqlite DB inside a backup snapshot."""
        problems = []
        if not backup_path.exists():
            return [f"backup missing: {backup_path.name}"]
        for db in backup_path.rglob("*.db"):
            try:
                conn = sqlite3.connect(str(db))
                try:
                    row = conn.execute("PRAGMA integrity_check").fetchone()
                    if not row or row[0] != "ok":
                        problems.append(f"{db.name}: {row[0] if row else 'no result'}")
                finally:
                    conn.close()
            except Exception as e:
                problems.append(f"{db.name}: {e}")
        return problems

    # ------------------------------------------------------------------ #
    # Pre-start check + auto-restore
    # ------------------------------------------------------------------ #

    def pre_start_check(self) -> dict:
        """
        Run BEFORE the app starts. Verifies live DB integrity and, if a
        critical DB is corrupt, restores it from the newest good backup.

        Returns a report dict.
        """
        problems = self.verify_integrity()
        report = {"problems": problems, "restored": []}

        if not problems:
            report["status"] = "ok"
            logger.info("Data integrity check passed — all databases healthy.")
            return report

        report["status"] = "degraded"
        logger.warning(f"Data integrity issues found: {problems}")

        # Try to restore each corrupt critical DB from the newest good backup
        backups = self.list_backups()
        for name in CRITICAL_SQLITE:
            live = self.data_dir / name
            if not live.exists():
                continue
            try:
                conn = sqlite3.connect(f"file:{live}?mode=ro", uri=True)
                try:
                    row = conn.execute("PRAGMA integrity_check").fetchone()
                    corrupt = not row or row[0] != "ok"
                finally:
                    conn.close()
            except Exception:
                corrupt = True

            if not corrupt:
                continue

            restored = self._restore_latest_good(name, backups)
            if restored:
                report["restored"].append(name)
                logger.warning(f"Restored {name} from {restored}")

        return report

    def _restore_latest_good(self, filename: str, backups: list[Path]) -> Optional[str]:
        """Restore filename from the newest backup that contains a valid copy."""
        for backup in backups:  # already sorted newest-first
            src = backup / filename
            if not src.exists():
                continue
            # Verify the backup's copy before restoring
            try:
                conn = sqlite3.connect(str(src))
                try:
                    row = conn.execute("PRAGMA integrity_check").fetchone()
                    ok = row and row[0] == "ok"
                finally:
                    conn.close()
            except Exception:
                ok = False
            if not ok:
                continue
            # Move the corrupt live file aside, then copy the good one back
            corrupt_path = self.data_dir / f"{filename}.corrupt_{int(time.time())}"
            live = self.data_dir / filename
            try:
                if live.exists():
                    live.replace(corrupt_path)
                shutil.copy2(src, live)
                return backup.name
            except Exception as e:
                logger.error(f"Restore failed for {filename}: {e}")
        return None

    # ------------------------------------------------------------------ #
    # Restore (manual)
    # ------------------------------------------------------------------ #

    def restore_backup(self, timestamp_or_name: str) -> dict:
        """
        Restore the data directory from a specific backup.

        Accepts either a full name (backup_20260701_120000) or a partial
        timestamp (20260701_120000). Returns a report.
        """
        backup = self._find_backup(timestamp_or_name)
        if not backup:
            return {"status": "not_found", "query": timestamp_or_name}

        # Verify before restoring
        problems = self.verify_backup(backup)
        if problems:
            return {"status": "corrupt", "backup": backup.name, "problems": problems}

        # Move current data aside (into a .pre_restore folder), then copy back
        moved = []
        for item in backup.iterdir():
            target = self.data_dir / item.name
            if item.name == "MANIFEST.json":
                continue
            if target.exists():
                archive = self.data_dir / f".pre_restore_{backup.name}"
                archive.mkdir(exist_ok=True)
                try:
                    shutil.move(str(target), str(archive / item.name))
                    moved.append(item.name)
                except Exception as e:
                    logger.warning(f"Could not archive {item.name}: {e}")
            try:
                if item.is_dir():
                    shutil.copytree(item, target, dirs_exist_ok=True)
                else:
                    shutil.copy2(item, target)
            except Exception as e:
                return {"status": "error", "backup": backup.name, "error": str(e)}

        return {"status": "restored", "backup": backup.name, "moved_aside": moved}

    # ------------------------------------------------------------------ #
    # Listing / cleanup
    # ------------------------------------------------------------------ #

    def list_backups(self) -> list[Path]:
        """Return backup directories sorted newest-first."""
        if not self.backup_dir.exists():
            return []
        backups = [p for p in self.backup_dir.iterdir() if p.is_dir() and p.name.startswith("backup_")]
        backups.sort(key=lambda p: p.name, reverse=True)
        return backups

    def cleanup_old(self, keep: int = 5) -> list[str]:
        """Delete old backups, keeping the newest `keep`. Returns deleted names."""
        backups = self.list_backups()
        deleted = []
        for backup in backups[keep:]:
            try:
                shutil.rmtree(backup)
                deleted.append(backup.name)
            except Exception as e:
                logger.warning(f"Could not delete old backup {backup.name}: {e}")
        if deleted:
            logger.info(f"Cleaned up {len(deleted)} old backup(s): {deleted}")
        return deleted

    def _find_backup(self, query: str) -> Optional[Path]:
        for backup in self.list_backups():
            if query in backup.name:
                return backup
        return None

    # ------------------------------------------------------------------ #
    # Scheduled backups
    # ------------------------------------------------------------------ #

    def start_scheduler(self, interval_hours: float = 24.0, keep: int = 5) -> None:
        """Start a background thread that backs up on boot and then daily."""
        if getattr(self, "_scheduler_thread", None) and self._scheduler_thread.is_alive():
            return

        def _loop():
            # Back up once on startup, then on the interval
            try:
                self.create_backup(label="boot")
                self.cleanup_old(keep=keep)
            except Exception as e:
                logger.warning(f"Boot backup failed: {e}")
            while not self._stop.wait(interval_hours * 3600):
                try:
                    self.create_backup(label="scheduled")
                    self.cleanup_old(keep=keep)
                except Exception as e:
                    logger.warning(f"Scheduled backup failed: {e}")

        self._scheduler_thread = threading.Thread(
            target=_loop, daemon=True, name="data-backup-scheduler"
        )
        self._scheduler_thread.start()
        logger.info(f"Backup scheduler started (every {interval_hours}h, keeping {keep})")

    def stop_scheduler(self) -> None:
        self._stop.set()

    def get_status(self) -> dict:
        return {
            "last_backup": self._last_backup,
            "last_backup_ok": self._last_backup_ok,
            "backup_count": len(self.list_backups()),
            "backup_dir": str(self.backup_dir),
        }


# Module-level singleton
data_backup = DataBackup()
