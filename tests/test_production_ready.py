"""
tests/test_production_ready.py
------------------------------
Tests for the production-hardening + accuracy + effectiveness upgrade:

  Phase 1 — data backups, integrity checks, /health endpoint
  Phase 2 — self-correction, personality-learning wiring, model routing,
            clarify-instead-of-hallucinate
  Phase 3 — personal profile, proactivity tuning

Runs without Ollama / hardware — everything is mocked or uses temp dirs.
"""

import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# ------------------------------------------------------------------ #
# Phase 1: DataBackup
# ------------------------------------------------------------------ #


@pytest.fixture()
def backup_env(tmp_path):
    """A temp data dir + backup dir with a known sqlite DB inside."""
    data_dir = tmp_path / "data"
    backup_dir = tmp_path / "backups"
    data_dir.mkdir()

    # Create a sqlite DB with a row
    db = data_dir / "memory.db"
    conn = sqlite3.connect(str(db))
    conn.execute("CREATE TABLE facts (id INTEGER PRIMARY KEY, content TEXT)")
    conn.execute("INSERT INTO facts (content) VALUES (?)", ("test fact",))
    conn.commit()
    conn.close()

    # Some extra state files
    (data_dir / "consolidated_memory.json").write_text(
        json.dumps({"memories": ["m1"]}), encoding="utf-8"
    )

    from brain.data_backup import DataBackup

    backup = DataBackup(backup_dir=backup_dir, data_dir=data_dir)
    return backup, data_dir, backup_dir


def test_create_backup(backup_env):
    backup, data_dir, backup_dir = backup_env
    path = backup.create_backup(label="test")
    assert path is not None
    assert path.exists()
    assert (path / "memory.db").exists()
    assert (path / "consolidated_memory.json").exists()
    assert backup.get_status()["last_backup"] == path.name


def test_verify_integrity_healthy(backup_env):
    backup, data_dir, backup_dir = backup_env
    assert backup.verify_integrity() == []


def test_verify_integrity_detects_corruption(backup_env):
    backup, data_dir, backup_dir = backup_env
    # Corrupt the DB file
    db = data_dir / "memory.db"
    with open(db, "r+b") as f:
        f.seek(100)
        f.write(b"\x00\x00\x00\x00\x00\x00\x00\x00")
    problems = backup.verify_integrity()
    assert any("memory.db" in p for p in problems)


def test_restore_from_backup(backup_env):
    backup, data_dir, backup_dir = backup_env
    backup.create_backup(label="before")
    # Mutate the live DB after backup
    conn = sqlite3.connect(str(data_dir / "memory.db"))
    conn.execute("DELETE FROM facts")
    conn.commit()
    conn.close()

    backups = backup.list_backups()
    assert len(backups) == 1
    result = backup.restore_backup(backups[0].name)
    assert result["status"] == "restored"

    conn = sqlite3.connect(str(data_dir / "memory.db"))
    row = conn.execute("SELECT content FROM facts").fetchone()
    conn.close()
    assert row[0] == "test fact"


def test_cleanup_old_keeps_newest(backup_env):
    backup, data_dir, backup_dir = backup_env
    for _ in range(4):
        backup.create_backup(label="fill")
    assert len(backup.list_backups()) == 4
    deleted = backup.cleanup_old(keep=2)
    assert len(deleted) == 2
    assert len(backup.list_backups()) == 2


def test_pre_start_check_restores_corrupt_db(backup_env):
    backup, data_dir, backup_dir = backup_env
    backup.create_backup(label="good")  # good snapshot first

    # Corrupt the live DB
    db = data_dir / "memory.db"
    with open(db, "r+b") as f:
        f.seek(50)
        f.write(b"\xff" * 64)

    report = backup.pre_start_check()
    assert report["status"] == "degraded"
    assert "memory.db" in report["restored"]

    # DB should be healthy again
    conn = sqlite3.connect(str(db))
    row = conn.execute("PRAGMA integrity_check").fetchone()
    conn.close()
    assert row[0] == "ok"


# ------------------------------------------------------------------ #
# Phase 1: /health endpoint
# ------------------------------------------------------------------ #

from fastapi.testclient import TestClient  # noqa: E402


def test_health_endpoint_returns_checks():
    from api import server

    # Reset state so no external deps
    server._state["llm"] = None
    server._state["jarvis_voice"] = None
    server._state["backup"] = None

    client = TestClient(server.app)
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("ok", "degraded", "critical")
    assert isinstance(data["checks"], list)
    names = {c["name"] for c in data["checks"]}
    assert {"ollama", "memory_db", "disk", "voice", "backup"} <= names


def test_backup_endpoints_return_503_without_backup():
    from api import server

    server._state["backup"] = None
    client = TestClient(server.app)
    assert client.get("/backups").status_code == 503
    assert client.post("/backup").status_code == 503


def test_backup_endpoints_with_backup(backup_env):
    from api import server

    backup, _, _ = backup_env
    server._state["backup"] = backup
    client = TestClient(server.app)

    resp = client.post("/backup")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    resp = client.get("/backups")
    assert resp.status_code == 200
    assert resp.json()["count"] >= 1


def test_dashboard_data_includes_backup_and_routing():
    from api import server

    server._state["backup"] = None
    server._state["multi_model_router"] = None
    client = TestClient(server.app)
    resp = client.get("/dashboard/data")
    assert resp.status_code == 200
    data = resp.json()
    assert "backup" in data
    assert "routing" in data


# ------------------------------------------------------------------ #
# Phase 2: SelfCorrection
# ------------------------------------------------------------------ #


class _FakeLLM:
    """Minimal LLM stub for self-correction tests."""

    def __init__(self, score=4, corrected=""):
        self._score = score
        self._corrected = corrected

    def generate(self, prompt, temperature=None, max_tokens=None):
        return json.dumps({"score": self._score, "issue": "test"})

    def chat(self, messages=None, system_prompt=None):
        return self._corrected


def test_self_correction_skips_short_questions():
    from brain.self_correction import SelfCorrection

    corrector = SelfCorrection(llm=_FakeLLM(), enabled=True)
    assert not corrector.should_check("hi", "hello there!")


def test_self_correction_detects_refusal():
    from brain.self_correction import SelfCorrection

    corrector = SelfCorrection(llm=_FakeLLM(), enabled=True)
    assert corrector.should_check(
        "explain how quantum computing works in detail please",
        "I'm sorry, but I can't help with that.",
    )


def test_self_correction_retries_on_low_score():
    from brain.self_correction import SelfCorrection

    corrector = SelfCorrection(
        llm=_FakeLLM(score=3, corrected="A complete detailed answer with lots of words."),
        enabled=True,
    )
    result = corrector.check_and_correct(
        "explain how quantum computing works in detail please",
        "I'm sorry, but I can't help with that.",
        messages=[{"role": "user", "content": "explain how quantum computing works"}],
    )
    assert result == "A complete detailed answer with lots of words."
    assert corrector.corrections_made == 1


def test_self_correction_keeps_good_response():
    from brain.self_correction import SelfCorrection

    corrector = SelfCorrection(llm=_FakeLLM(score=9), enabled=True)
    good = "Here is a thorough explanation covering all the key concepts in detail."
    assert corrector.check_and_correct("explain X please", good) == good


# ------------------------------------------------------------------ #
# Phase 2: Orchestrator accuracy wiring
# ------------------------------------------------------------------ #


def test_orchestrator_prompt_enrichment_includes_honesty_rule():
    from brain.orchestrator import AssistantRouter

    router = AssistantRouter(llm=None, memory=None)

    class _NoRetrieval:
        def retrieval_first_check(self, query):
            return {"has_relevant": False, "avg_relevance": 0.0, "result_count": 0}

    router._retrieval_engine = _NoRetrieval()
    enrichment = router.get_prompt_enrichment("what is the capital of France")
    assert "Honesty Rule" in enrichment


def test_orchestrator_prompt_enrichment_skips_non_factual():
    from brain.orchestrator import AssistantRouter

    router = AssistantRouter(llm=None, memory=None)
    enrichment = router.get_prompt_enrichment("hello there, how are you doing today")
    # No honesty rule for casual greeting (not factual)
    assert "Honesty Rule" not in enrichment


def test_orchestrator_post_process_applies_correction():
    from brain.orchestrator import AssistantRouter

    router = AssistantRouter(llm=_FakeLLM(score=3, corrected="Corrected full answer here." * 4), memory=None)
    result = router.post_process_response(
        "explain the difference between TCP and UDP in detail",
        "I don't have access to that information.",
        messages=[{"role": "user", "content": "explain TCP vs UDP"}],
    )
    assert "Corrected" in result


# ------------------------------------------------------------------ #
# Phase 2: PersonalityLearning wiring
# ------------------------------------------------------------------ #


def test_personality_learning_style_modifier(tmp_path):
    from brain.personality_learning import PersonalityLearning

    # Point at a temp DB by monkeypatching the module path
    import brain.personality_learning as pl

    orig = pl.DB_PATH
    pl.DB_PATH = tmp_path / "personality_test.db"
    try:
        learning = PersonalityLearning()
        learning.record_interaction(
            "explain how functions work in python",
            "Here is a detailed multi-line answer about python functions that is long.",
            rating=1,
        )
        prefs = learning.get_preferences()
        assert "response_length" in prefs or "response_format" in prefs
    finally:
        pl.DB_PATH = orig


# ------------------------------------------------------------------ #
# Phase 2: MultiModelRouter (discovery + routing)
# ------------------------------------------------------------------ #


class _FakeOllamaClient:
    def list(self):
        class _M:
            def __init__(self, model):
                self.model = model

        return type("Resp", (), {"models": [
            _M("qwen2.5:14b"),
            _M("qwen2.5:0.5b"),
            _M("qwen2.5-coder:14b"),
            _M("llama3.1:latest"),
        ]})


class _FakeMMRLLM:
    def __init__(self):
        self.client = _FakeOllamaClient()
        self._active_model = "qwen2.5:14b"

    def chat(self, messages=None, system_prompt=None):
        return "ok"

    def chat_stream(self, messages=None, system_prompt=None):
        yield "ok"


def test_multi_model_discovery_matches_installed_tags():
    from brain.multi_model import MultiModelRouter

    router = MultiModelRouter(llm_interface=_FakeMMRLLM())
    # Must pick tags that are actually installed — not phantom qwen2.5:3b
    assert router._active_fast == "qwen2.5:0.5b"
    assert router._active_smart == "qwen2.5:14b"
    assert router._active_code == "qwen2.5-coder:14b"


def test_multi_model_classify_tiers():
    from brain.multi_model import MultiModelRouter

    router = MultiModelRouter(llm_interface=_FakeMMRLLM())
    assert router.classify_request("hello") == "fast"
    assert router.classify_request("what is the weather?") == "fast"
    assert router.classify_request("write a python function to sort a list") == "code"
    assert router.classify_request(
        "explain the tradeoffs of distributed systems architecture"
    ) == "smart"


def test_multi_model_chat_uses_smart_for_complex():
    from brain.multi_model import MultiModelRouter

    llm = _FakeMMRLLM()
    router = MultiModelRouter(llm_interface=llm)
    router.chat([{"role": "user", "content": "explain quantum entanglement in detail"}], "explain quantum entanglement in detail")
    assert llm._active_model == "qwen2.5:14b"


# ------------------------------------------------------------------ #
# Phase 3: Personal profile + proactivity tuning
# ------------------------------------------------------------------ #


def test_personal_profile_returns_string():
    from brain.personal_profile import build_personal_profile

    profile = build_personal_profile(memory=None, executive=None, force_refresh=True)
    assert isinstance(profile, str)


def test_proactivity_engine_uses_settings_threshold():
    from executive.proactivity_engine import ProactivityEngine

    engine = ProactivityEngine()
    assert engine._threshold >= 0.0
    # High-cap engine should act on high-value opportunities
    assert engine.should_act(confidence=1.0, usefulness=1.0, urgency=1.0, timing=1.0)


# ------------------------------------------------------------------ #
# Phase 1: config / requirements sanity
# ------------------------------------------------------------------ #


def test_requirements_contains_pyttsx3():
    req = Path(__file__).resolve().parent.parent / "requirements.txt"
    assert "pyttsx3" in req.read_text(encoding="utf-8", errors="ignore")


def test_settings_backup_flags_exist():
    from configs.settings import settings

    assert hasattr(settings, "BACKUP_ENABLED")
    assert hasattr(settings, "SELF_CORRECTION_ENABLED")
    assert hasattr(settings, "CLARIFY_WHEN_UNSURE")
    assert hasattr(settings, "PROACTIVITY_DAILY_CAP")
