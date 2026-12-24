"""
brain/personal_profile.py
-------------------------
Personal profile consolidation — Phase 3 of the effectiveness upgrade.

Aggregates what JOSEPH knows about the user into a compact, cached
profile block injected into the system prompt every turn:

  - Learned response preferences (personality_learning.db)
  - Most-engaged topics
  - Highest-confidence long-term facts (memory manager)
  - Active goals & deadlines (executive goal engine)
  - Peak activity hours

Design:
  - Heavy DB reads are cached for a short TTL so the hot path stays cheap
  - Degrades gracefully — returns "" if any subsystem is unavailable
"""

import logging
import time
from typing import Optional

logger = logging.getLogger(__name__)

# Cache the profile block for 5 minutes to keep the hot path cheap
_PROFILE_TTL = 300
_cache = {"ts": 0.0, "profile": ""}


def build_personal_profile(memory=None, executive=None, force_refresh: bool = False) -> str:
    """
    Build (or return cached) profile text for system-prompt injection.

    Args:
        memory: MemoryManager instance (facts + preferences).
        executive: ExecutiveAgent instance (goals).
        force_refresh: bypass the cache.

    Returns:
        A markdown block string, or "" when there's nothing meaningful.
    """
    now = time.time()
    if not force_refresh and _cache["profile"] and (now - _cache["ts"]) < _PROFILE_TTL:
        return _cache["profile"]

    parts = []

    # 1) Learned preferences + engaged topics from PersonalityLearning
    try:
        from brain.personality_learning import personality_learning
        style = personality_learning.get_style_modifier()
        if style:
            parts.append(f"- Style: {style}")
        topics = personality_learning.get_top_topics(limit=3)
        if topics:
            topic_names = [t["topic"] for t in topics if t.get("count", 0) > 1]
            if topic_names:
                parts.append(f"- Engaged topics: {', '.join(topic_names)}")
        peak = personality_learning.get_preferences().get("peak_hour", {}).get("value")
        if peak:
            parts.append(f"- Most active around hour {peak}")
    except Exception as e:
        logger.debug(f"Profile: personality learning unavailable ({e})")

    # 2) Highest-confidence facts from memory
    if memory:
        try:
            facts = memory.long_term.get_all_facts()
            if isinstance(facts, dict) and facts:
                top = list(facts.items())[:6]
                parts.append("- Key facts: " + "; ".join(
                    f"{k}: {str(v)[:60]}" for k, v in top
                ))
            elif isinstance(facts, list) and facts:
                preview = [str(f)[:80] for f in facts[:6]]
                parts.append("- Key facts: " + " | ".join(preview))
        except Exception as e:
            logger.debug(f"Profile: memory facts unavailable ({e})")

    # 3) Active goals & deadlines from the executive
    if executive:
        try:
            goals = executive.goal_engine.get_goals_for_recommendations()
            active = [g for g in goals if not g.get("completed")][:4]
            if active:
                goal_texts = []
                for g in active:
                    title = g.get("title", "")
                    pct = g.get("progress_pct", 0)
                    deadline = g.get("deadline") or g.get("due_date")
                    suffix = f" (due {deadline[:10]})" if deadline else ""
                    goal_texts.append(f"{title} [{pct}%]{suffix}")
                parts.append("- Active goals: " + "; ".join(goal_texts))
        except Exception as e:
            logger.debug(f"Profile: executive goals unavailable ({e})")

    profile = ""
    if parts:
        profile = "## User Profile (learned)\n" + "\n".join(parts)

    _cache["ts"] = now
    _cache["profile"] = profile
    return profile
