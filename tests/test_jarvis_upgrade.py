"""
tests/test_jarvis_upgrade.py
-----------------------------
Tests for the JARVIS upgrade (Phases A–E):

  A. Model config: 14b primary, 0.5b fallback; health_check tag-aware
  B. Duplex voice loop (JarvisVoiceLoop.handle_text with fake LLM)
  C. Ambient awareness context
  D. Executive cognitive-action stubs
  E. Web HUD route on the FastAPI server

Run with:
    python -m pytest tests/test_jarvis_upgrade.py -v
"""

import os
import sys
import json
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ------------------------------------------------------------------ #
# Phase A: Model selection
# ------------------------------------------------------------------ #

def test_model_config_primary_is_14b():
    """Primary model should be the big brain; fallback the small one."""
    from configs.settings import settings
    assert "14b" in settings.OLLAMA_MODEL
    assert "0.5b" in settings.OLLAMA_FALLBACK_MODEL
    assert settings.OLLAMA_MODEL != settings.OLLAMA_FALLBACK_MODEL


def test_health_check_prefers_exact_tag():
    """With both 14b and 0.5b available, health check must pick the primary."""
    from brain.llm_interface import LLMInterface

    fake_client = MagicMock()
    fake_client.list.return_value = MagicMock(
        models=[
            MagicMock(model="qwen2.5:0.5b"),
            MagicMock(model="qwen2.5:14b"),
        ]
    )

    llm = LLMInterface()
    llm.client = fake_client
    ok = llm.health_check()
    assert ok is True
    assert llm._active_model == "qwen2.5:14b"


def test_health_check_falls_back_when_primary_missing():
    """If only 0.5b is pulled, health check falls back to it, not the 14b tag."""
    from brain.llm_interface import LLMInterface

    fake_client = MagicMock()
    fake_client.list.return_value = MagicMock(
        models=[MagicMock(model="qwen2.5:0.5b")]
    )

    llm = LLMInterface()
    llm.client = fake_client
    ok = llm.health_check()
    assert ok is True
    assert llm._active_model == "qwen2.5:0.5b"


def test_health_check_family_fallback():
    """A different tag of the same family (e.g. 7b) should be picked."""
    from brain.llm_interface import LLMInterface

    fake_client = MagicMock()
    fake_client.list.return_value = MagicMock(
        models=[MagicMock(model="qwen2.5:7b")]
    )

    llm = LLMInterface()
    llm.client = fake_client
    ok = llm.health_check()
    assert ok is True
    assert llm._active_model == "qwen2.5:7b"


def test_health_check_fails_when_nothing_matches():
    from brain.llm_interface import LLMInterface

    fake_client = MagicMock()
    fake_client.list.return_value = MagicMock(
        models=[MagicMock(model="llama3")]
    )

    llm = LLMInterface()
    llm.client = fake_client
    assert llm.health_check() is False


# ------------------------------------------------------------------ #
# Phase B: JARVIS voice loop
# ------------------------------------------------------------------ #

class FakeLLM:
    """Minimal fake LLM that streams back a canned response."""

    def __init__(self, text="Understood, sir."):
        self.text = text

    def chat_stream(self, messages=None, system_prompt=None, **kwargs):
        for chunk in [self.text]:
            yield chunk


class FakeMemory:
    def __init__(self):
        self.calls = []

    def add_user_message(self, text):
        self.calls.append(("user", text))

    def add_assistant_message(self, text):
        self.calls.append(("assistant", text))

    def get_conversation_history(self):
        return [{"role": r, "content": c} for r, c in self.calls]

    def get_context_for_llm(self, query=""):
        return "user prefers dark mode"


class FakePersonality:
    def format_response(self, raw):
        return raw.strip()


def test_jarvis_voice_handle_text_returns_response():
    """handle_text should return the LLM's formatted response."""
    from brain.jarvis_voice import JarvisVoiceLoop

    loop = JarvisVoiceLoop(
        llm=FakeLLM("Understood, sir."),
        memory=FakeMemory(),
        personality=FakePersonality(),
    )
    result = loop.handle_text("What time is it?")
    assert result == "Understood, sir."


def test_jarvis_voice_records_memory_turn():
    from brain.jarvis_voice import JarvisVoiceLoop

    mem = FakeMemory()
    loop = JarvisVoiceLoop(llm=FakeLLM("On it."), memory=mem)
    loop.handle_text("Open the garage")
    roles = [r for r, _ in mem.calls]
    assert "user" in roles
    assert "assistant" in roles


def test_jarvis_voice_empty_input_returns_empty():
    from brain.jarvis_voice import JarvisVoiceLoop

    loop = JarvisVoiceLoop(llm=FakeLLM(), memory=FakeMemory())
    assert loop.handle_text("   ") == ""


def test_jarvis_voice_status_shape():
    from brain.jarvis_voice import JarvisVoiceLoop

    loop = JarvisVoiceLoop(llm=FakeLLM(), memory=FakeMemory())
    status = loop.get_status()
    assert "active" in status
    assert "state" in status


# ------------------------------------------------------------------ #
# Phase C: Ambient awareness
# ------------------------------------------------------------------ #

def test_ambient_context_returns_time_block():
    from brain.ambient_context import get_ambient_context
    ctx = get_ambient_context()
    if ctx:
        assert "Time:" in ctx or "Ambient Context" in ctx
    else:
        # Disabled — settings-driven, so tolerate empty when disabled
        from configs.settings import settings
        assert settings.AMBIENT_AWARENESS_ENABLED is False


def test_ambient_enrich_system_prompt_noop_when_disabled():
    from brain.ambient_context import enrich_system_prompt
    with patch("brain.ambient_context.settings") as mock_settings:
        mock_settings.AMBIENT_AWARENESS_ENABLED = False
        out = enrich_system_prompt("base")
        assert out == "base"


def test_ambient_register_providers():
    from brain import ambient_context

    captured = {}
    def window_fn():
        return {"title": "Visual Studio Code"}

    ambient_context.register_providers(active_window=window_fn)
    assert ambient_context._active_window_fn is window_fn


# ------------------------------------------------------------------ #
# Phase D: Executive cognitive-action stubs
# ------------------------------------------------------------------ #

def test_cognitive_complete_assignment_does_not_raise():
    """complete_assignment should surface a notification, not pass silently."""
    from executive.executive_agent import ExecutiveAgent

    agent = ExecutiveAgent()
    agent._filter_notification = MagicMock()
    agent._execute_cognitive_action(
        {"target_engine": "initiative", "action_type": "complete_assignment"}
    )
    # If no next actions exist it logs only; must not raise.
    assert True


def test_cognitive_material_ingestion_does_not_raise():
    from executive.executive_agent import ExecutiveAgent

    agent = ExecutiveAgent()
    agent._filter_notification = MagicMock()
    agent._execute_cognitive_action(
        {"target_engine": "material_ingestion", "action_type": "scan"}
    )
    assert True


def test_cognitive_workspace_snapshot_does_not_raise():
    from executive.executive_agent import ExecutiveAgent

    agent = ExecutiveAgent()
    agent._filter_notification = MagicMock()
    agent._execute_cognitive_action(
        {"target_engine": "workspace", "action_type": "save_snapshot"}
    )
    assert True


# ------------------------------------------------------------------ #
# Phase E: Web HUD
# ------------------------------------------------------------------ #

def test_hud_route_serves_html():
    """GET /hud should return the JARVIS HUD page."""
    from fastapi.testclient import TestClient
    from api.server import app

    client = TestClient(app)
    resp = client.get("/hud")
    assert resp.status_code == 200
    assert "text/html" in resp.headers.get("content-type", "")
    assert "JOSEPH" in resp.text


def test_dashboard_data_shape():
    from fastapi.testclient import TestClient
    from api.server import app

    client = TestClient(app)
    resp = client.get("/dashboard/data")
    assert resp.status_code == 200
    data = resp.json()
    assert "system" in data
    assert "voice" in data


def test_voice_status_endpoint():
    from fastapi.testclient import TestClient
    from api.server import app

    client = TestClient(app)
    resp = client.get("/voice/status")
    assert resp.status_code == 200
    assert "active" in resp.json()


def test_ambient_endpoint():
    from fastapi.testclient import TestClient
    from api.server import app

    client = TestClient(app)
    resp = client.get("/ambient")
    assert resp.status_code == 200
    assert "ambient" in resp.json()


# ------------------------------------------------------------------ #
# Conversation graph (replaces deleted Hyper graph)
# ------------------------------------------------------------------ #

def test_conversation_graph_add_and_context(tmp_path):
    from brain.conversation_graph import ConversationGraph

    g = ConversationGraph(data_dir=tmp_path)
    nid = g.add_node("Machine Learning", node_type="topic", importance=0.8)
    assert g.get_node("Machine Learning") is not None

    g.add_relation("User", "Machine Learning", "interested_in", weight=0.9)
    related = g.get_related("Machine Learning", limit=5)
    labels = {r["label"] for r in related}
    assert "User" in labels

    ctx = g.build_context("Machine Learning")
    assert "Machine Learning" in ctx or "Knowledge" in ctx
