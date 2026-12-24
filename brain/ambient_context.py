"""
brain/ambient_context.py
------------------------
Ambient awareness context — Phase C of the JARVIS upgrade.

Gathers lightweight, permission-free signals about the user's current
environment and formats them into a compact, LLM-friendly context block:

  - Time of day / day of week
  - Active window + application
  - Recent clipboard snippet
  - Focus session stats (if available)
  - Weather (if configured)

All sources are best-effort: anything that fails or is unavailable is
silently skipped, so this module never raises and never blocks a turn.

Usage:
    from brain.ambient_context import get_ambient_context
    ctx = get_ambient_context()
    system_prompt += "\n\n" + ctx
"""

import logging
from datetime import datetime
from typing import Callable, Optional

from configs.settings import settings

logger = logging.getLogger(__name__)

# Optional injected providers (set once at startup by main.py / ui)
_active_window_fn: Optional[Callable[[], dict]] = None
_clipboard_fn: Optional[Callable[[], str]] = None
_weather_fn: Optional[Callable[[], dict]] = None
_focus_fn: Optional[Callable[[], dict]] = None


def register_providers(
    active_window: Optional[Callable[[], dict]] = None,
    clipboard: Optional[Callable[[], str]] = None,
    weather: Optional[Callable[[], dict]] = None,
    focus: Optional[Callable[[], dict]] = None,
) -> None:
    """Register optional ambient providers (called from app startup)."""
    global _active_window_fn, _clipboard_fn, _weather_fn, _focus_fn
    if active_window:
        _active_window_fn = active_window
    if clipboard:
        _clipboard_fn = clipboard
    if weather:
        _weather_fn = weather
    if focus:
        _focus_fn = focus


def _time_block() -> str:
    now = datetime.now()
    hour = now.hour
    if 5 <= hour < 12:
        part = "morning"
    elif 12 <= hour < 17:
        part = "afternoon"
    elif 17 <= hour < 21:
        part = "evening"
    else:
        part = "night"
    return f"Time: {now.strftime('%A %H:%M')} ({part})"


def _active_window_block() -> str:
    try:
        # Only use injected providers (never construct services on hot paths).
        if not _active_window_fn:
            return ""
        info = _active_window_fn()
        if info and info.get("title"):
            return f"Active window: {info['title'][:80]}"
    except Exception as e:
        logger.debug(f"Active window context unavailable: {e}")
    return ""


def _clipboard_block(max_len: int = 60) -> str:
    try:
        snippet = ""
        if _clipboard_fn:
            snippet = _clipboard_fn()
        else:
            from brain.clipboard_monitor import clipboard_monitor
            item = clipboard_monitor.get_last()
            snippet = item.content if item else ""
        if snippet and len(snippet.strip()) >= 3:
            preview = snippet.strip().replace("\n", " ")[:max_len]
            return f"Clipboard: {preview}"
    except Exception as e:
        logger.debug(f"Clipboard context unavailable: {e}")
    return ""


def _focus_block() -> str:
    try:
        # Only use injected providers — never construct heavy engines here
        # (the standalone API polls /dashboard/data every few seconds).
        if not _focus_fn:
            return ""
        stats = _focus_fn()
        today = stats.get("today_minutes", 0) if isinstance(stats, dict) else 0
        streak = stats.get("streak_days", 0) if isinstance(stats, dict) else 0
        if today or streak:
            return f"Focus today: {today} min | streak {streak} days"
    except Exception as e:
        logger.debug(f"Focus context unavailable: {e}")
    return ""


def _weather_block() -> str:
    try:
        # Only use injected providers (never construct services on hot paths).
        if not _weather_fn:
            return ""
        w = _weather_fn()
        if isinstance(w, dict) and (w.get("description") or w.get("temperature") is not None):
            temp = w.get("temperature")
            desc = w.get("description", "")
            return f"Weather: {temp}°C {desc}".strip()
    except Exception as e:
        logger.debug(f"Weather context unavailable: {e}")
    return ""


def get_ambient_context(max_chars: Optional[int] = None) -> str:
    """
    Return a compact ambient-awareness context block.

    Safe to call on every turn; never raises.
    """
    if not settings.AMBIENT_AWARENESS_ENABLED:
        return ""

    limit = max_chars or settings.AMBIENT_MAX_CONTEXT_CHARS
    blocks = [
        _time_block(),
        _active_window_block(),
        _clipboard_block(),
        _focus_block(),
        _weather_block(),
    ]
    blocks = [b for b in blocks if b]
    if not blocks:
        return ""
    text = " | ".join(blocks)
    return f"## Ambient Context\n{text[:limit]}"


def enrich_system_prompt(system_prompt: str) -> str:
    """Append ambient context to an existing system prompt (no-op if unavailable)."""
    ambient = get_ambient_context()
    if not ambient:
        return system_prompt
    return f"{system_prompt}\n\n{ambient}"
