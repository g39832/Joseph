"""
tests/test_executive_phase6.py
-------------------------------
Tests for Executive System Phase 6:
DecisionEngine, AutonomyScheduler, SelfImprovementEngine,
CognitiveRouter, and full integration into ExecutiveAgent.
"""

import json
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ------------------------------------------------------------------ #
# DecisionEngine Tests
# ------------------------------------------------------------------ #

def _sample_state(**overrides):
    state = {
        "goals": [],
        "courses": {
            "overdue_assignments": [{"name": "Late", "course": "CS 100"}],
            "due_today": [],
            "upcoming_assignments": [],
            "upcoming_exams": [],
        },
        "focus": {},
        "initiatives": {},
        "workspace": {"total_snapshots": 5},
        "academic": {},
        "continuous_learning": {"cycles_completed": 5},
        "knowledge_graph": {"total_nodes": 10, "average_skill_level": 3.0},
        "material_ingestion": {"total_documents": 5, "total_flashcards": 10},
    }
    state.update(overrides)
    return state


def test_decision_engine_init():
    from executive.cognitive_core.decision_engine import DecisionEngine
    de = DecisionEngine()
    assert de.get_status()["actions_pending"] == 0


def test_decision_engine_empty_state():
    from executive.cognitive_core.decision_engine import DecisionEngine
    de = DecisionEngine()
    state = _sample_state()
    actions = de.evaluate_state(state)
    assert isinstance(actions, list)


def test_decision_engine_overdue_deadline():
    from executive.cognitive_core.decision_engine import DecisionEngine
    de = DecisionEngine()
    state = _sample_state(courses={
        "overdue_assignments": [{"name": "HW1", "course": "CS 300"}],
        "due_today": [],
        "upcoming_assignments": [],
        "upcoming_exams": [],
    })
    actions = de.evaluate_state(state)
    assert len(actions) >= 1
    assert actions[0]["priority_score"] == 1.0
    assert actions[0]["action_type"] == "complete_assignment"
    assert "overdue" in actions[0]["reasoning"].lower()


def test_decision_engine_due_today():
    from executive.cognitive_core.decision_engine import DecisionEngine
    de = DecisionEngine()
    state = _sample_state(courses={
        "due_today": [{"name": "Lab Report", "course": "CS 450"}],
        "overdue_assignments": [],
        "upcoming_assignments": [],
        "upcoming_exams": [],
    })
    actions = de.evaluate_state(state)
    assert any(a["action_type"] == "complete_assignment" for a in actions)


def test_decision_engine_exam_urgent():
    from executive.cognitive_core.decision_engine import DecisionEngine
    de = DecisionEngine()
    state = _sample_state(courses={
        "due_today": [],
        "overdue_assignments": [],
        "upcoming_assignments": [],
        "upcoming_exams": [{"name": "Midterm", "course": "CS 300", "days_left": 2}],
    })
    actions = de.evaluate_state(state)
    urgent = [a for a in actions if a["action_type"] == "exam_prep_urgent"]
    assert len(urgent) >= 1
    assert urgent[0]["priority_score"] == 0.9


def test_decision_engine_exam_approaching():
    from executive.cognitive_core.decision_engine import DecisionEngine
    de = DecisionEngine()
    state = _sample_state(courses={
        "due_today": [],
        "overdue_assignments": [],
        "upcoming_assignments": [],
        "upcoming_exams": [{"name": "Final", "course": "CS 515", "days_left": 5}],
    })
    actions = de.evaluate_state(state)
    prep = [a for a in actions if a["action_type"] == "exam_prep"]
    assert len(prep) >= 1
    assert prep[0]["priority_score"] == 0.8


def test_decision_engine_stalled_goal():
    from executive.cognitive_core.decision_engine import DecisionEngine
    de = DecisionEngine()
    state = _sample_state(goals=[{"title": "Finish Project", "is_stalled": True, "progress_pct": 30, "id": "g1"}])
    actions = de.evaluate_state(state)
    stalled = [a for a in actions if a["action_type"] == "recover_goal"]
    assert len(stalled) >= 1
    assert "stalled" in stalled[0]["reasoning"].lower()


def test_decision_engine_knowledge_gap():
    from executive.cognitive_core.decision_engine import DecisionEngine
    de = DecisionEngine()
    state = _sample_state(knowledge_graph={"total_nodes": 5, "average_skill_level": 1.0})
    actions = de.evaluate_state(state)
    gaps = [a for a in actions if a["action_type"] == "strengthen_foundations"]
    assert len(gaps) >= 1


def test_decision_engine_priority_ordering():
    from executive.cognitive_core.decision_engine import DecisionEngine
    de = DecisionEngine()
    state = _sample_state(
        courses={
            "overdue_assignments": [{"name": "Late HW", "course": "CS 300"}],
            "due_today": [{"name": "Quiz", "course": "CS 450"}],
            "upcoming_assignments": [],
            "upcoming_exams": [{"name": "Exam", "course": "CS 515", "days_left": 1}],
        },
        goals=[{"title": "Big Goal", "is_stalled": True, "progress_pct": 10, "id": "g1"}],
        knowledge_graph={"total_nodes": 3, "average_skill_level": 1.0},
    )
    actions = de.evaluate_state(state)
    assert len(actions) >= 3
    for i in range(len(actions) - 1):
        assert actions[i]["priority_score"] >= actions[i + 1]["priority_score"]


def test_decision_engine_get_top_action():
    from executive.cognitive_core.decision_engine import DecisionEngine
    de = DecisionEngine()
    state = _sample_state(courses={
        "overdue_assignments": [{"name": "Late", "course": "CS 100"}],
        "due_today": [],
        "upcoming_assignments": [],
        "upcoming_exams": [],
    })
    top = de.get_top_action(state)
    assert top is not None
    assert top["priority_score"] == 1.0


def test_decision_engine_no_actions():
    from executive.cognitive_core.decision_engine import DecisionEngine
    de = DecisionEngine()
    state = _sample_state(
        courses={
            "due_today": [],
            "overdue_assignments": [],
            "upcoming_assignments": [],
            "upcoming_exams": [],
        },
    )
    actions = de.evaluate_state(state)
    assert len(actions) == 0


# ------------------------------------------------------------------ #
# AutonomyScheduler Tests
# ------------------------------------------------------------------ #

def test_autonomy_scheduler_init():
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        as_ = AutonomyScheduler(data_dir=Path(tmpdir))
        assert as_.get_status()["total_actions_executed"] == 0


def test_autonomy_scheduler_should_execute():
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        as_ = AutonomyScheduler(data_dir=Path(tmpdir), cooldown_seconds=0)
        action = {"action_type": "test", "target_engine": "study", "target_id": "t1"}
        allowed, reason = as_.should_execute(action)
        assert allowed is True


def test_autonomy_scheduler_dedup():
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        as_ = AutonomyScheduler(data_dir=Path(tmpdir), cooldown_seconds=0)
        action = {"action_type": "test", "target_engine": "study", "target_id": "t1"}
        as_.record_execution(action)
        allowed, reason = as_.should_execute(action)
        assert allowed is False
        assert "Duplicate" in reason


def test_autonomy_scheduler_rate_limit():
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        as_ = AutonomyScheduler(data_dir=Path(tmpdir), max_actions_per_hour=2, cooldown_seconds=0)
        for i in range(2):
            as_.record_execution({"action_type": f"test{i}", "target_engine": "e", "target_id": str(i)})
        action = {"action_type": "new", "target_engine": "e", "target_id": "new"}
        allowed, reason = as_.should_execute(action)
        assert allowed is False
        assert "Rate limited" in reason


def test_autonomy_scheduler_cooldown():
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        as_ = AutonomyScheduler(data_dir=Path(tmpdir), cooldown_seconds=3600)
        as_.record_execution({"action_type": "test", "target_engine": "e", "target_id": "t1"})
        allowed, reason = as_.should_execute({"action_type": "new", "target_engine": "e", "target_id": "t2"})
        assert allowed is False
        assert "Cooldown" in reason


def test_autonomy_scheduler_suppress():
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        as_ = AutonomyScheduler(data_dir=Path(tmpdir), cooldown_seconds=0)
        action = {"action_type": "low_value", "target_engine": "e", "target_id": "x"}
        as_.suppress_action(action)
        allowed, reason = as_.should_execute(action)
        assert allowed is False
        assert "suppressed" in reason.lower()


def test_autonomy_scheduler_recent_actions():
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        as_ = AutonomyScheduler(data_dir=Path(tmpdir), cooldown_seconds=0)
        for i in range(3):
            as_.record_execution({"action_type": f"a{i}", "target_engine": "e", "target_id": str(i)})
        recent = as_.get_recent_actions(2)
        assert len(recent) == 2


def test_autonomy_scheduler_persistence():
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        as1 = AutonomyScheduler(data_dir=Path(tmpdir), cooldown_seconds=0)
        as1.record_execution({"action_type": "test", "target_engine": "e", "target_id": "t1"})
        as2 = AutonomyScheduler(data_dir=Path(tmpdir), cooldown_seconds=0)
        assert as2.get_status()["total_actions_executed"] == 1


def test_autonomy_scheduler_no_infinite_loop():
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        as_ = AutonomyScheduler(data_dir=Path(tmpdir), cooldown_seconds=0)
        for i in range(20):
            action = {"action_type": f"loop_test_{i}", "target_engine": "e", "target_id": str(i)}
            allowed, _ = as_.should_execute(action)
            if allowed:
                as_.record_execution(action)
        assert as_.get_status()["total_actions_executed"] <= as_._max_per_hour + 10


# ------------------------------------------------------------------ #
# SelfImprovementEngine Tests
# ------------------------------------------------------------------ #

def test_self_improvement_init():
    from executive.cognitive_core.self_improvement_engine import SelfImprovementEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        si = SelfImprovementEngine(data_dir=Path(tmpdir))
        assert si.get_status()["cycles_run"] == 0


def test_self_improvement_record_recommendation():
    from executive.cognitive_core.self_improvement_engine import SelfImprovementEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        si = SelfImprovementEngine(data_dir=Path(tmpdir))
        si.record_recommendation_outcome(True)
        si.record_recommendation_outcome(False)
        status = si.get_status()
        assert status["recommendation_acceptance_rate"] == 0.5


def test_self_improvement_record_goal():
    from executive.cognitive_core.self_improvement_engine import SelfImprovementEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        si = SelfImprovementEngine(data_dir=Path(tmpdir))
        si.record_goal_outcome(True)
        si.record_goal_outcome(False)
        status = si.get_status()
        assert status["goal_stall_rate"] == 0.5


def test_self_improvement_detect_weak_engines_low_acceptance():
    from executive.cognitive_core.self_improvement_engine import SelfImprovementEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        si = SelfImprovementEngine(data_dir=Path(tmpdir))
        for _ in range(10):
            si.record_recommendation_outcome(False)
        issues = si.detect_weak_engines()
        assert any(i["engine"] == "recommendation_store" for i in issues)


def test_self_improvement_detect_high_stall_rate():
    from executive.cognitive_core.self_improvement_engine import SelfImprovementEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        si = SelfImprovementEngine(data_dir=Path(tmpdir))
        for _ in range(4):
            si.record_goal_outcome(False)
        si.record_goal_outcome(True)
        issues = si.detect_weak_engines()
        assert any(i["engine"] == "initiative_engine" for i in issues)


def test_self_improvement_improvement_recommendations():
    from executive.cognitive_core.self_improvement_engine import SelfImprovementEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        si = SelfImprovementEngine(data_dir=Path(tmpdir))
        recs = si.get_improvement_recommendations()
        assert len(recs) >= 1
        assert recs[0]["type"] == "onboarding"


def test_self_improvement_persistence():
    from executive.cognitive_core.self_improvement_engine import SelfImprovementEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        si1 = SelfImprovementEngine(data_dir=Path(tmpdir))
        si1.record_cycle()
        si1.record_recommendation_outcome(True)
        si2 = SelfImprovementEngine(data_dir=Path(tmpdir))
        assert si2.get_status()["cycles_run"] == 1


# ------------------------------------------------------------------ #
# CognitiveRouter Tests
# ------------------------------------------------------------------ #

def test_cognitive_router_init():
    from executive.cognitive_core.cognitive_router import CognitiveRouter
    cr = CognitiveRouter()
    assert cr.get_status()["wired"] is False


def test_cognitive_router_not_wired():
    from executive.cognitive_core.cognitive_router import CognitiveRouter
    cr = CognitiveRouter()
    result = cr.route({})
    assert "error" in result


def test_cognitive_router_wire_and_route():
    from executive.cognitive_core.cognitive_router import CognitiveRouter
    from executive.cognitive_core.decision_engine import DecisionEngine
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    from executive.cognitive_core.self_improvement_engine import SelfImprovementEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        de = DecisionEngine()
        as_ = AutonomyScheduler(data_dir=Path(tmpdir), cooldown_seconds=0)
        si = SelfImprovementEngine(data_dir=Path(tmpdir))
        cr = CognitiveRouter()
        cr.wire(decision_engine=de, autonomy_scheduler=as_, self_improvement=si)
        assert cr.get_status()["wired"] is True
        state = {
            "goals": [],
            "courses": {
                "overdue_assignments": [{"name": "Late", "course": "CS 100"}],
                "due_today": [],
                "upcoming_assignments": [],
                "upcoming_exams": [],
            },
            "focus": {},
            "initiatives": {},
            "workspace": {"total_snapshots": 1},
            "academic": {},
            "continuous_learning": {},
            "knowledge_graph": {"total_nodes": 3, "average_skill_level": 3.0},
            "material_ingestion": {"total_documents": 0, "total_flashcards": 0},
        }
        result = cr.route(state)
        assert result["executed"] is True
        assert result["decided_action"] is not None


def test_cognitive_router_suppresses_duplicates():
    from executive.cognitive_core.cognitive_router import CognitiveRouter
    from executive.cognitive_core.decision_engine import DecisionEngine
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    from executive.cognitive_core.self_improvement_engine import SelfImprovementEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        de = DecisionEngine()
        as_ = AutonomyScheduler(data_dir=Path(tmpdir), cooldown_seconds=0)
        si = SelfImprovementEngine(data_dir=Path(tmpdir))
        cr = CognitiveRouter()
        cr.wire(decision_engine=de, autonomy_scheduler=as_, self_improvement=si)
        state = {
            "goals": [],
            "courses": {
                "overdue_assignments": [{"name": "Late", "course": "CS 100"}],
                "due_today": [],
                "upcoming_assignments": [],
                "upcoming_exams": [],
            },
            "focus": {},
            "initiatives": {},
            "workspace": {"total_snapshots": 5},
            "academic": {},
            "continuous_learning": {"cycles_completed": 5},
            "knowledge_graph": {"total_nodes": 10, "average_skill_level": 3.0},
            "material_ingestion": {"total_documents": 5, "total_flashcards": 10},
        }
        result1 = cr.route(state)
        assert result1["executed"] is True
        result2 = cr.route(state)
        assert result2["executed"] is False


def test_cognitive_router_record_outcome():
    from executive.cognitive_core.cognitive_router import CognitiveRouter
    from executive.cognitive_core.decision_engine import DecisionEngine
    from executive.cognitive_core.autonomy_scheduler import AutonomyScheduler
    from executive.cognitive_core.self_improvement_engine import SelfImprovementEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        de = DecisionEngine()
        as_ = AutonomyScheduler(data_dir=Path(tmpdir), cooldown_seconds=0)
        si = SelfImprovementEngine(data_dir=Path(tmpdir))
        cr = CognitiveRouter()
        cr.wire(decision_engine=de, autonomy_scheduler=as_, self_improvement=si)
        cr.record_outcome("recommendation", True)
        cr.record_outcome("recommendation", False)
        assert si.get_status()["recommendation_acceptance_rate"] == 0.5


# ------------------------------------------------------------------ #
# Full Integration into ExecutiveAgent
# ------------------------------------------------------------------ #

def test_full_executive_phase6_integration():
    from executive.executive_agent import ExecutiveAgent
    with tempfile.TemporaryDirectory() as tmpdir:
        ea = ExecutiveAgent(heartbeat_interval=99999)
        ea.goal_engine = ea.goal_engine.__class__(data_dir=Path(tmpdir))
        ea.recommendation_store = ea.recommendation_store.__class__(data_dir=Path(tmpdir))
        ea.college_mode = ea.college_mode.__class__(data_dir=Path(tmpdir))
        ea.context_engine = ea.context_engine.__class__(data_dir=Path(tmpdir))
        ea.study_guide_engine = ea.study_guide_engine.__class__(data_dir=Path(tmpdir), exports_dir=Path(tmpdir) / "exports")
        ea.focus_engine = ea.focus_engine.__class__(data_dir=Path(tmpdir))
        ea.initiative_engine = ea.initiative_engine.__class__(data_dir=Path(tmpdir))
        ea.workspace_recovery = ea.workspace_recovery.__class__(data_dir=Path(tmpdir))
        ea.semester_planner = ea.semester_planner.__class__(data_dir=Path(tmpdir))
        ea.research_assistant = ea.research_assistant.__class__(data_dir=Path(tmpdir))
        ea.engineering_copilot = ea.engineering_copilot.__class__(data_dir=Path(tmpdir))
        ea.life_areas = ea.life_areas.__class__(data_dir=Path(tmpdir))
        ea.companion_mode = ea.companion_mode.__class__(data_dir=Path(tmpdir))
        ea.academic_intelligence = ea.academic_intelligence.__class__(data_dir=Path(tmpdir))
        ea.knowledge_vault = ea.knowledge_vault.__class__(vault_dir=Path(tmpdir) / "kv")
        ea.continuous_learning = ea.continuous_learning.__class__(data_dir=Path(tmpdir))
        ea.course_preparation = ea.course_preparation.__class__(data_dir=Path(tmpdir))
        ea.learning_ingestion = ea.learning_ingestion.__class__(data_dir=Path(tmpdir))
        ea.knowledge_graph = ea.knowledge_graph.__class__(data_dir=Path(tmpdir))
        ea.web_curriculum = ea.web_curriculum.__class__(data_dir=Path(tmpdir))
        ea.research_scheduler = ea.research_scheduler.__class__(data_dir=Path(tmpdir), min_interval_seconds=0)
        ea.material_ingestion = ea.material_ingestion.__class__(data_dir=Path(tmpdir))
        ea.decision_engine = ea.decision_engine.__class__()
        ea.autonomy_scheduler = ea.autonomy_scheduler.__class__(data_dir=Path(tmpdir), cooldown_seconds=0)
        ea.self_improvement = ea.self_improvement.__class__(data_dir=Path(tmpdir))
        ea.cognitive_router = ea.cognitive_router.__class__()
        ea._wire_engines()

        cognitive_status = ea.get_cognitive_status()
        for key in ("decision_engine", "autonomy_scheduler", "self_improvement", "cognitive_router"):
            assert key in cognitive_status

        dashboard = ea.get_dashboard_data()
        assert "cognitive_core" in dashboard

        status = ea.get_status()
        assert "cognitive_core" in status

        system_state = ea._build_cognitive_state()
        assert "goals" in system_state
        assert "courses" in system_state
        assert "knowledge_graph" in system_state

        routing = ea.cognitive_router.route(system_state)
        assert routing is not None


# ------------------------------------------------------------------ #
# Run
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    tests = [
        # Decision Engine (10 tests)
        test_decision_engine_init,
        test_decision_engine_empty_state,
        test_decision_engine_overdue_deadline,
        test_decision_engine_due_today,
        test_decision_engine_exam_urgent,
        test_decision_engine_exam_approaching,
        test_decision_engine_stalled_goal,
        test_decision_engine_knowledge_gap,
        test_decision_engine_priority_ordering,
        test_decision_engine_get_top_action,
        test_decision_engine_no_actions,
        # Autonomy Scheduler (10 tests)
        test_autonomy_scheduler_init,
        test_autonomy_scheduler_should_execute,
        test_autonomy_scheduler_dedup,
        test_autonomy_scheduler_rate_limit,
        test_autonomy_scheduler_cooldown,
        test_autonomy_scheduler_suppress,
        test_autonomy_scheduler_recent_actions,
        test_autonomy_scheduler_persistence,
        test_autonomy_scheduler_no_infinite_loop,
        # Self-Improvement (7 tests)
        test_self_improvement_init,
        test_self_improvement_record_recommendation,
        test_self_improvement_record_goal,
        test_self_improvement_detect_weak_engines_low_acceptance,
        test_self_improvement_detect_high_stall_rate,
        test_self_improvement_improvement_recommendations,
        test_self_improvement_persistence,
        # Cognitive Router (6 tests)
        test_cognitive_router_init,
        test_cognitive_router_not_wired,
        test_cognitive_router_wire_and_route,
        test_cognitive_router_suppresses_duplicates,
        test_cognitive_router_record_outcome,
        # Integration (1 test)
        test_full_executive_phase6_integration,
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
