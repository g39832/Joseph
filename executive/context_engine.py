import json
import logging
import os
import platform
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DATA_DIR = Path("data")
CONTEXT_FILE = DATA_DIR / "context_history.json"
MAX_HISTORY = 100


class ContextEngine:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = data_dir or DATA_DIR
        self._file = self._data_dir / "context_history.json"
        self._history: list[dict] = []
        self._current: dict = {}
        self._ensure_data_dir()
        self._load()
        self._last_app_scan = 0.0

    def _ensure_data_dir(self):
        self._data_dir.mkdir(parents=True, exist_ok=True)

    def _load(self):
        if self._file.exists():
            try:
                with open(self._file, "r") as f:
                    self._history = json.load(f)
            except Exception as e:
                logger.debug(f"Context history load failed: {e}")
                self._history = []

    def _save(self):
        try:
            with open(self._file, "w") as f:
                json.dump(self._history[-MAX_HISTORY:], f, indent=2)
        except Exception as e:
            logger.debug(f"Context history save failed: {e}")

    def _get_active_window_title(self) -> str:
        try:
            import pygetwindow as gw
            active = gw.getActiveWindow()
            if active:
                return active.title or ""
        except Exception:
            pass
        return ""

    def _get_vscode_workspace(self) -> Optional[str]:
        try:
            import pygetwindow as gw
            for w in gw.getWindowsWithTitle("Visual Studio Code"):
                title = w.title or ""
                if " - " in title:
                    parts = title.split(" - ")
                    if len(parts) >= 2:
                        project = parts[0].strip()
                        if project and project != "Visual Studio Code":
                            return project
        except Exception:
            pass
        return None

    def _get_recent_files(self) -> list[str]:
        recent = []
        try:
            recent_dir = Path.home() / "Recent"
            if recent_dir.exists():
                for item in sorted(recent_dir.iterdir(), key=os.path.getmtime, reverse=True)[:5]:
                    try:
                        recent.append(item.name)
                    except Exception:
                        pass
        except Exception:
            pass
        return recent

    def _get_clipboard_text(self) -> str:
        try:
            import pyperclip
            text = pyperclip.paste()
            if text and len(text) > 10:
                return text[:200]
        except Exception:
            pass
        return ""

    def _detect_project_context(self) -> dict:
        ctx = {"type": "unknown", "name": "", "path": ""}
        title = self._get_active_window_title()
        if not title:
            return ctx
        vscode = self._get_vscode_workspace()
        if vscode:
            ctx["type"] = "vscode"
            ctx["name"] = vscode
        elif " - " in title:
            parts = title.split(" - ")
            ctx["name"] = parts[0].strip()
            ctx["type"] = "application"
        else:
            ctx["name"] = title
        return ctx

    def refresh(self) -> dict:
        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "active_window": self._get_active_window_title(),
            "vscode_workspace": self._get_vscode_workspace(),
            "recent_files": self._get_recent_files(),
            "clipboard_snippet": self._get_clipboard_text(),
            "project": self._detect_project_context(),
            "platform": platform.system(),
        }
        self._current = snapshot
        self._history.append(snapshot)
        self._save()
        return snapshot

    def current_working_context(self) -> dict:
        if self._current:
            return self._current
        return self.refresh()

    def get_project_context(self) -> dict:
        ctx = self.current_working_context()
        return ctx.get("project", {"type": "unknown", "name": "", "path": ""})

    def get_context_summary(self) -> str:
        ctx = self.current_working_context()
        lines = ["## Current Working Context"]
        window = ctx.get("active_window", "")
        if window:
            lines.append(f"- Active window: {window}")
        vscode = ctx.get("vscode_workspace")
        if vscode:
            lines.append(f"- VS Code project: {vscode}")
        recent = ctx.get("recent_files", [])
        if recent:
            lines.append(f"- Recent files: {', '.join(recent[:3])}")
        proj = ctx.get("project", {})
        if proj.get("name"):
            lines.append(f"- Project: {proj['name']}")
        return "\n".join(lines)

    def get_active_apps(self) -> list[str]:
        apps = []
        try:
            import pygetwindow as gw
            for w in gw.getAllWindows():
                if w.title and w.visible:
                    title = w.title.strip()
                    if title and title not in apps:
                        apps.append(title)
        except Exception:
            pass
        return apps[:10]

    def get_history(self, limit: int = 10) -> list[dict]:
        return self._history[-limit:]

    def get_status(self) -> dict:
        ctx = self.current_working_context()
        return {
            "active_window": ctx.get("active_window", ""),
            "project": ctx.get("project", {}).get("name", ""),
            "history_count": len(self._history),
            "last_refresh": ctx.get("timestamp", ""),
        }
