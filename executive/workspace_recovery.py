"""
executive/workspace_recovery.py
--------------------------------
Save and restore active projects, files, applications, and work sessions.
"""

import json
import logging
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class WorkspaceSnapshot:
    def __init__(self, snapshot_id: str, label: str, projects: list, files: list,
                 applications: list, browser_tabs: list, created_at: str):
        self.id = snapshot_id
        self.label = label
        self.projects = projects
        self.files = files
        self.applications = applications
        self.browser_tabs = browser_tabs
        self.created_at = created_at

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "label": self.label,
            "projects": self.projects,
            "files": self.files,
            "applications": self.applications,
            "browser_tabs": self.browser_tabs,
            "created_at": self.created_at,
        }

    @staticmethod
    def from_dict(data: dict) -> "WorkspaceSnapshot":
        return WorkspaceSnapshot(
            snapshot_id=data["id"],
            label=data.get("label", ""),
            projects=data.get("projects", []),
            files=data.get("files", []),
            applications=data.get("applications", []),
            browser_tabs=data.get("browser_tabs", []),
            created_at=data.get("created_at", ""),
        )


class WorkspaceRecoveryEngine:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._snapshots_file = self._data_dir / "workspace_snapshots.json"
        self._snapshots: list[WorkspaceSnapshot] = []
        self._context_engine = None
        self._load()

    def wire_context_engine(self, context_engine):
        self._context_engine = context_engine

    def _load(self):
        try:
            if self._snapshots_file.exists():
                raw = json.loads(self._snapshots_file.read_text(encoding="utf-8"))
                self._snapshots = [WorkspaceSnapshot.from_dict(s) for s in raw]
        except Exception as e:
            logger.debug(f"Workspace snapshots load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._snapshots_file.write_text(
                json.dumps([s.to_dict() for s in self._snapshots], indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            logger.warning(f"Failed to save workspace snapshots: {e}")

    def detect_current_workspace(self) -> dict:
        projects = []
        files = []
        applications = []
        browser_tabs = []

        if self._context_engine:
            ctx = self._context_engine.current_working_context()
            if ctx.get("project"):
                projects.append(ctx["project"])
            files = [
                f for f in (ctx.get("recent_files") or [])
                if Path(f).exists()
            ][:10]
            applications = (ctx.get("active_apps") or [])[:10]

        return {
            "projects": projects,
            "files": files,
            "applications": applications,
            "browser_tabs": browser_tabs,
        }

    def save_snapshot(self, label: str = "") -> dict:
        workspace = self.detect_current_workspace()
        self._snap_id_counter = getattr(self, "_snap_id_counter", 0) + 1
        snapshot_id = f"ws_{int(time.time())}_{self._snap_id_counter}"
        snapshot = WorkspaceSnapshot(
            snapshot_id=snapshot_id,
            label=label or f"Snapshot {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            projects=workspace["projects"],
            files=workspace["files"],
            applications=workspace["applications"],
            browser_tabs=workspace["browser_tabs"],
            created_at=datetime.now().isoformat(),
        )
        self._snapshots.append(snapshot)
        if len(self._snapshots) > 50:
            self._snapshots = self._snapshots[-50:]
        self._save()
        return snapshot.to_dict()

    def get_snapshots(self, limit: int = 10) -> list[dict]:
        return [s.to_dict() for s in self._snapshots[-limit:]]

    def get_snapshot(self, snapshot_id: str) -> Optional[dict]:
        for s in self._snapshots:
            if s.id == snapshot_id:
                return s.to_dict()
        return None

    def restore_snapshot(self, snapshot_id: str) -> dict:
        snapshot = self.get_snapshot(snapshot_id)
        if not snapshot:
            return {"success": False, "error": "Snapshot not found"}
        restored = {"projects": [], "files": [], "applications": []}
        for filepath in snapshot.get("files", []):
            p = Path(filepath)
            if p.exists():
                try:
                    subprocess.Popen(["start", "", str(p)], shell=True)
                    restored["files"].append(filepath)
                except Exception as e:
                    logger.debug(f"Could not open {filepath}: {e}")
        return {
            "success": True,
            "snapshot_id": snapshot_id,
            "restored": restored,
        }

    def get_latest_snapshot(self) -> Optional[dict]:
        if not self._snapshots:
            return None
        return self._snapshots[-1].to_dict()

    def get_status(self) -> dict:
        return {
            "total_snapshots": len(self._snapshots),
            "latest": self.get_latest_snapshot(),
            "has_context_engine": self._context_engine is not None,
        }
