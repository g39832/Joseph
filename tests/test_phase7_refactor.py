"""
tests/test_phase7_refactor.py
-------------------------------
Tests for Phase 7: JARVIS Experience Refactor.

Covers:
  - Operating mode switching (Assistant, Executive, JARVIS)
  - Observation engine generation and filtering
  - Notification levels and interruption filtering
  - Task suppression logic
  - Dashboard consolidation (4 tabs)
  - Executive settings validation
  - Integration with ExecutiveAgent
"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ------------------------------------------------------------------ #
# OperatingMode Tests
# ------------------------------------------------------------------ #

def test_operating_mode_default_is_jarvis():
    from executive.operating_modes import OperatingMode
    assert OperatingMode.default() == OperatingMode.JARVIS


def test_operating_mode_from_string():
    from executive.operating_modes import OperatingMode
    assert OperatingMode.from_string("assistant") == OperatingMode.ASSISTANT
    assert OperatingMode.from_string("EXECUTIVE") == OperatingMode.EXECUTIVE
    assert OperatingMode.from_string("Jarvis") == OperatingMode.JARVIS
    assert OperatingMode.from_string("invalid") == OperatingMode.JARVIS


def test_operating_mode_behavior():
    from executive.operating_modes import MODE_BEHAVIOR, OperatingMode
    assistant_b = MODE_BEHAVIOR[OperatingMode.ASSISTANT]
    assert assistant_b["proactive"] is False
    assert assistant_b["auto_task_creation"] is False
    assert assistant_b["autonomous_actions"] is False

    executive_b = MODE_BEHAVIOR[OperatingMode.EXECUTIVE]
    assert executive_b["proactive"] is True
    assert executive_b["auto_task_creation"] is True
    assert executive_b["autonomous_actions"] is True

    jarvis_b = MODE_BEHAVIOR[OperatingMode.JARVIS]
    assert jarvis_b["proactive"] is True
    assert jarvis_b["auto_task_creation"] is False
    assert jarvis_b["autonomous_actions"] is False


def test_mode_manager_init_default():
    from executive.operating_modes import ModeManager
    mm = ModeManager()
    assert mm.mode.value == "jarvis"


def test_mode_manager_set_mode():
    from executive.operating_modes import ModeManager, OperatingMode
    mm = ModeManager()
    result = mm.set_mode(OperatingMode.ASSISTANT)
    assert result["success"] is True
    assert result["current_mode"] == "assistant"
    assert mm.mode == OperatingMode.ASSISTANT


def test_mode_manager_can_create_tasks():
    from executive.operating_modes import ModeManager, OperatingMode
    mm = ModeManager(OperatingMode.JARVIS)
    assert mm.can_create_tasks() is False
    mm.set_mode(OperatingMode.EXECUTIVE)
    assert mm.can_create_tasks() is True
    mm.set_mode(OperatingMode.ASSISTANT)
    assert mm.can_create_tasks() is False


def test_mode_manager_is_proactive():
    from executive.operating_modes import ModeManager, OperatingMode
    mm = ModeManager(OperatingMode.ASSISTANT)
    assert mm.is_proactive() is False
    mm.set_mode(OperatingMode.JARVIS)
    assert mm.is_proactive() is True


def test_mode_manager_get_status():
    from executive.operating_modes import ModeManager, OperatingMode
    mm = ModeManager(OperatingMode.JARVIS)
    status = mm.get_status()
    assert status["current_mode"] == "jarvis"
    assert "behavior" in status


# ------------------------------------------------------------------ #
# ObservationEngine Tests
# ------------------------------------------------------------------ #

def test_observation_engine_init():
    from executive.observation_engine import ObservationEngine
    engine = ObservationEngine()
    assert engine.get_status()["total_observations"] == 0


def test_observation_engine_study_inactivity():
    from executive.observation_engine import ObservationEngine
    engine = ObservationEngine()
    context = {
        "focus": {"today_minutes": 0, "streak_days": 0},
    }
    obs = engine.scan(context)
    study_obs = [o for o in obs if o.category == "study_inactivity"]
    assert len(study_obs) >= 1


def test_observation_engine_workload_spike():
    from executive.observation_engine import ObservationEngine
    engine = ObservationEngine()
    context = {
        "courses": {
            "upcoming_assignments": [
                {"name": "A1", "course": "CS", "days_left": 1},
                {"name": "A2", "course": "CS", "days_left": 2},
                {"name": "A3", "course": "MATH", "days_left": 3},
            ],
        },
    }
    obs = engine.scan(context)
    spike_obs = [o for o in obs if o.category == "workload_spike"]
    assert len(spike_obs) >= 1


def test_observation_engine_forgotten_projects():
    from executive.observation_engine import ObservationEngine
    engine = ObservationEngine()
    context = {
        "goals": [
            {"title": "Stalled Goal", "is_stalled": True, "progress_pct": 10},
        ],
    }
    obs = engine.scan(context)
    forgotten = [o for o in obs if o.category == "forgotten_project"]
    assert len(forgotten) >= 1


def test_observation_dismiss():
    from executive.observation_engine import ObservationEngine
    engine = ObservationEngine()
    context = {
        "focus": {"today_minutes": 0, "streak_days": 0},
    }
    engine.scan(context)
    assert len(engine.get_pending_observations()) >= 1
    obs = engine.get_pending_observations()[0]
    assert engine.dismiss_observation(obs.title) is True
    assert len(engine.get_pending_observations()) == 0


# ------------------------------------------------------------------ #
# NotificationManager Tests
# ------------------------------------------------------------------ #

def test_notification_manager_init():
    from executive.notification_manager import NotificationManager, NotificationLevel
    nm = NotificationManager()
    assert nm.max_level == NotificationLevel.IMPORTANT


def test_notification_level_silent_suppressed():
    from executive.notification_manager import NotificationManager, NotificationLevel
    nm = NotificationManager(max_level=NotificationLevel.IMPORTANT)
    result = nm.notify(NotificationLevel.SILENT, "test", "test message")
    assert result is None


def test_notification_level_suggestion_suppressed():
    from executive.notification_manager import NotificationManager, NotificationLevel
    nm = NotificationManager(max_level=NotificationLevel.IMPORTANT)
    result = nm.notify(NotificationLevel.SUGGESTION, "test", "test message")
    assert result is None


def test_notification_level_important_passes():
    from executive.notification_manager import NotificationManager, NotificationLevel
    nm = NotificationManager(max_level=NotificationLevel.IMPORTANT)
    result = nm.notify(NotificationLevel.IMPORTANT, "test", "test message")
    assert result is not None
    assert result.level == NotificationLevel.IMPORTANT


def test_notification_level_critical_passes():
    from executive.notification_manager import NotificationManager, NotificationLevel
    nm = NotificationManager(max_level=NotificationLevel.SUGGESTION)
    result = nm.notify(NotificationLevel.CRITICAL, "test", "test message")
    assert result is not None
    assert result.level == NotificationLevel.CRITICAL


def test_notification_may_interrupt():
    from executive.notification_manager import NotificationManager, NotificationLevel
    nm = NotificationManager()
    assert nm.may_interrupt(NotificationLevel.SILENT) is False
    assert nm.may_interrupt(NotificationLevel.SUGGESTION) is False
    assert nm.may_interrupt(NotificationLevel.IMPORTANT) is True
    assert nm.may_interrupt(NotificationLevel.CRITICAL) is True


def test_notification_acknowledge():
    from executive.notification_manager import NotificationManager, NotificationLevel
    nm = NotificationManager(max_level=NotificationLevel.SILENT)
    nm.notify(NotificationLevel.IMPORTANT, "Test Title", "message")
    assert nm.acknowledge("Test Title") is True
    assert len(nm.get_pending()) == 0


def test_notification_dismiss():
    from executive.notification_manager import NotificationManager, NotificationLevel
    nm = NotificationManager(max_level=NotificationLevel.SILENT)
    nm.notify(NotificationLevel.IMPORTANT, "Dismiss Me", "message")
    assert nm.dismiss("Dismiss Me") is True


def test_notification_get_pending_with_min_level():
    from executive.notification_manager import NotificationManager, NotificationLevel
    nm = NotificationManager(max_level=NotificationLevel.SILENT)
    nm.notify(NotificationLevel.IMPORTANT, "Imp", "msg")
    nm.notify(NotificationLevel.CRITICAL, "Crit", "msg")
    pending = nm.get_pending(min_level=NotificationLevel.CRITICAL)
    assert len(pending) == 1
    assert pending[0].title == "Crit"


def test_notification_level_ordering():
    from executive.notification_manager import NotificationLevel
    assert NotificationLevel.CRITICAL >= NotificationLevel.IMPORTANT
    assert NotificationLevel.IMPORTANT >= NotificationLevel.SUGGESTION
    assert NotificationLevel.SUGGESTION >= NotificationLevel.SILENT
    assert not (NotificationLevel.SILENT >= NotificationLevel.IMPORTANT)


# ------------------------------------------------------------------ #
# ExecutiveSettings Tests
# ------------------------------------------------------------------ #

def test_executive_settings_default():
    from executive.executive_settings import ExecutiveSettings
    s = ExecutiveSettings()
    assert s.proactive_level == "medium"
    assert s.notification_level == "important"
    assert s.autonomous_action_level == "suggest_only"


def test_executive_settings_to_dict():
    from executive.executive_settings import ExecutiveSettings
    s = ExecutiveSettings()
    d = s.to_dict()
    assert d["proactive_level"] == "medium"
    assert d["notification_level"] == "important"


def test_executive_settings_from_dict():
    from executive.executive_settings import ExecutiveSettings
    s = ExecutiveSettings.from_dict({
        "proactive_level": "high",
        "notification_level": "critical",
        "autonomous_action_level": "full_autonomy",
    })
    assert s.proactive_level == "high"
    assert s.notification_level == "critical"
    assert s.autonomous_action_level == "full_autonomy"


def test_executive_settings_invalid_fallback():
    from executive.executive_settings import ExecutiveSettings
    s = ExecutiveSettings(proactive_level="invalid", notification_level="bad", autonomous_action_level="nope")
    assert s.proactive_level == "medium"
    assert s.notification_level == "important"
    assert s.autonomous_action_level == "suggest_only"


# ------------------------------------------------------------------ #
# Task Suppression Logic Tests
# ------------------------------------------------------------------ #

def test_should_create_task_user_requested():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    assert ea._should_create_task(confidence=0.0, urgency=0.0, user_requested=True) is True


def test_should_create_task_jarvis_default_suppressed():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    result = ea._should_create_task(confidence=0.5, urgency=0.3)
    assert result is False


def test_should_create_task_high_urgency_passes():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    result = ea._should_create_task(confidence=0.5, urgency=0.9)
    assert result is True


def test_should_create_task_high_confidence_passes():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    result = ea._should_create_task(confidence=0.95, urgency=0.0)
    assert result is True


def test_should_create_task_executive_always_true():
    from executive.executive_agent import ExecutiveAgent
    from executive.operating_modes import OperatingMode
    ea = ExecutiveAgent(heartbeat_interval=99999)
    ea._mode_manager.set_mode(OperatingMode.EXECUTIVE)
    result = ea._should_create_task(confidence=0.1, urgency=0.0)
    assert result is True


# ------------------------------------------------------------------ #
# Integration Tests
# ------------------------------------------------------------------ #

def test_executive_agent_mode_switching():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    assert ea.get_operating_mode() == "jarvis"
    result = ea.set_mode("executive")
    assert result["success"] is True
    assert ea.get_operating_mode() == "executive"


def test_executive_agent_invalid_mode():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    result = ea.set_mode("invalid")
    assert result["success"] is True
    assert ea.get_operating_mode() == "jarvis"


def test_executive_agent_observation_scan():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    obs = ea.scan_observations()
    assert isinstance(obs, list)


def test_executive_agent_notification():
    from executive.executive_agent import ExecutiveAgent
    from executive.notification_manager import NotificationLevel
    ea = ExecutiveAgent(heartbeat_interval=99999)
    notification = ea._filter_notification(NotificationLevel.IMPORTANT, "Test", "Test message")
    assert notification is not None
    assert notification.title == "Test"

    suppressed = ea._filter_notification(NotificationLevel.SUGGESTION, "Suppressed", "Should be suppressed")
    assert suppressed is None


def test_executive_agent_dashboard_has_new_fields():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    data = ea.get_dashboard_data()
    assert "operating_mode" in data
    assert "observations" in data
    assert "notifications" in data
    assert "settings" in data


def test_executive_agent_status_has_new_fields():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    status = ea.get_status()
    assert "operating_mode" in status
    assert "observations" in status
    assert "notifications" in status
    assert "settings" in status


def test_executive_agent_mode_properties():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    assert ea.mode_manager is not None
    assert ea.observation_engine is not None
    assert ea.notification_manager is not None
    assert ea.executive_settings is not None


# ------------------------------------------------------------------ #
# Dashboard Tests
# ------------------------------------------------------------------ #

def test_dashboard_home_tab_content():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    data = ea.get_dashboard_data()
    assert "focus" in data
    assert "goals" in data
    assert "courses" in data
    assert "operating_mode" in data


def test_dashboard_learning_tab_data():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    data = ea.get_dashboard_data()
    assert "study_guides" in data
    assert "continuous_learning" in data
    assert "knowledge_graph" in data


def test_dashboard_projects_tab_data():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    data = ea.get_dashboard_data()
    assert "goals" in data
    assert "initiatives" in data
    assert "engineering" in data


def test_dashboard_system_tab_data():
    from executive.executive_agent import ExecutiveAgent
    ea = ExecutiveAgent(heartbeat_interval=99999)
    data = ea.get_dashboard_data()
    assert "runtime" in data
    assert "operating_mode" in data
    assert "settings" in data
    assert "observations" in data
    assert "notifications" in data


# ------------------------------------------------------------------ #
# Run
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    tests = [
        # OperatingMode (10 tests)
        test_operating_mode_default_is_jarvis,
        test_operating_mode_from_string,
        test_operating_mode_behavior,
        test_mode_manager_init_default,
        test_mode_manager_set_mode,
        test_mode_manager_can_create_tasks,
        test_mode_manager_is_proactive,
        test_mode_manager_get_status,

        # ObservationEngine (5 tests)
        test_observation_engine_init,
        test_observation_engine_study_inactivity,
        test_observation_engine_workload_spike,
        test_observation_engine_forgotten_projects,
        test_observation_dismiss,

        # NotificationManager (10 tests)
        test_notification_manager_init,
        test_notification_level_silent_suppressed,
        test_notification_level_suggestion_suppressed,
        test_notification_level_important_passes,
        test_notification_level_critical_passes,
        test_notification_may_interrupt,
        test_notification_acknowledge,
        test_notification_dismiss,
        test_notification_get_pending_with_min_level,
        test_notification_level_ordering,

        # ExecutiveSettings (4 tests)
        test_executive_settings_default,
        test_executive_settings_to_dict,
        test_executive_settings_from_dict,
        test_executive_settings_invalid_fallback,

        # Task Suppression (5 tests)
        test_should_create_task_user_requested,
        test_should_create_task_jarvis_default_suppressed,
        test_should_create_task_high_urgency_passes,
        test_should_create_task_high_confidence_passes,
        test_should_create_task_executive_always_true,

        # Integration (8 tests)
        test_executive_agent_mode_switching,
        test_executive_agent_invalid_mode,
        test_executive_agent_observation_scan,
        test_executive_agent_notification,
        test_executive_agent_dashboard_has_new_fields,
        test_executive_agent_status_has_new_fields,
        test_executive_agent_mode_properties,

        # Dashboard (4 tests)
        test_dashboard_home_tab_content,
        test_dashboard_learning_tab_data,
        test_dashboard_projects_tab_data,
        test_dashboard_system_tab_data,
    ]
    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            passed += 1
            print(f"PASS {test.__name__}")
        except Exception as e:
            failed += 1
            import traceback
            print(f"FAIL {test.__name__}: {e}")
            traceback.print_exc()
    print(f"\nResults: {passed} passed, {failed} failed")
    raise SystemExit(0 if failed == 0 else 1)
