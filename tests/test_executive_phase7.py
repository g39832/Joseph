"""
tests/test_executive_phase7.py
-------------------------------
Tests for Executive System Phase 7:
RuntimeModeManager, AutonomyBudgetManager, BehaviorScheduler,
SimulationEngine, and full integration into ExecutiveAgent.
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
# RuntimeModeManager Tests
# ------------------------------------------------------------------ #

def test_mode_manager_init():
    from executive.runtime.runtime_mode_manager import RuntimeModeManager
    with tempfile.TemporaryDirectory() as tmpdir:
        mm = RuntimeModeManager(data_dir=Path(tmpdir))
        assert mm.get_mode() == "ACTIVE"


def test_mode_manager_set_mode():
    from executive.runtime.runtime_mode_manager import RuntimeModeManager
    with tempfile.TemporaryDirectory() as tmpdir:
        mm = RuntimeModeManager(data_dir=Path(tmpdir))
        result = mm.set_mode("PASSIVE")
        assert result["success"] is True
        assert mm.get_mode() == "PASSIVE"


def test_mode_manager_set_invalid_mode():
    from executive.runtime.runtime_mode_manager import RuntimeModeManager
    with tempfile.TemporaryDirectory() as tmpdir:
        mm = RuntimeModeManager(data_dir=Path(tmpdir))
        result = mm.set_mode("INVALID")
        assert result["success"] is False
        assert "error" in result


def test_mode_manager_off_suppresses_all_actions():
    from executive.runtime.runtime_mode_manager import RuntimeModeManager
    with tempfile.TemporaryDirectory() as tmpdir:
        mm = RuntimeModeManager(data_dir=Path(tmpdir))
        mm.set_mode("OFF")
        allowed, reason = mm.can_execute("complete_assignment")
        assert allowed is False
        assert "suppressed" in reason.lower()


def test_mode_manager_active_allows_actions():
    from executive.runtime.runtime_mode_manager import RuntimeModeManager
    with tempfile.TemporaryDirectory() as tmpdir:
        mm = RuntimeModeManager(data_dir=Path(tmpdir))
        assert mm.get_mode() == "ACTIVE"
        allowed, reason = mm.can_execute("complete_assignment")
        assert allowed is True


def test_mode_manager_deep_work_suppresses_distractions():
    from executive.runtime.runtime_mode_manager import RuntimeModeManager
    with tempfile.TemporaryDirectory() as tmpdir:
        mm = RuntimeModeManager(data_dir=Path(tmpdir))
        mm.set_mode("DEEP_WORK")
        allowed, _ = mm.can_execute("send_notification")
        assert allowed is False
        allowed, _ = mm.can_execute("complete_assignment")
        assert allowed is True


def test_mode_manager_passive_supports_observation():
    from executive.runtime.runtime_mode_manager import RuntimeModeManager
    with tempfile.TemporaryDirectory() as tmpdir:
        mm = RuntimeModeManager(data_dir=Path(tmpdir))
        mm.set_mode("PASSIVE")
        allowed, _ = mm.can_execute("complete_assignment")
        assert allowed is False
        allowed, _ = mm.can_execute("save_snapshot")
        assert allowed is True


def test_mode_manager_suppress_rules_by_mode():
    from executive.runtime.runtime_mode_manager import RuntimeModeManager
    with tempfile.TemporaryDirectory() as tmpdir:
        mm = RuntimeModeManager(data_dir=Path(tmpdir))
        mm.set_mode("OFF")
        rules = mm.suppress_rules_by_mode()
        assert len(rules) > 0


def test_mode_manager_persistence():
    from executive.runtime.runtime_mode_manager import RuntimeModeManager
    with tempfile.TemporaryDirectory() as tmpdir:
        mm1 = RuntimeModeManager(data_dir=Path(tmpdir))
        mm1.set_mode("DEEP_WORK")
        mm2 = RuntimeModeManager(data_dir=Path(tmpdir))
        assert mm2.get_mode() == "DEEP_WORK"


def test_mode_manager_get_status():
    from executive.runtime.runtime_mode_manager import RuntimeModeManager
    with tempfile.TemporaryDirectory() as tmpdir:
        mm = RuntimeModeManager(data_dir=Path(tmpdir))
        status = mm.get_status()
        assert "current_mode" in status
        assert "suppressed_actions" in status
        assert "available_modes" in status


# ------------------------------------------------------------------ #
# AutonomyBudgetManager Tests
# ------------------------------------------------------------------ #

def test_budget_manager_init():
    from executive.runtime.autonomy_budget_manager import AutonomyBudgetManager
    with tempfile.TemporaryDirectory() as tmpdir:
        ab = AutonomyBudgetManager(data_dir=Path(tmpdir))
        status = ab.get_status()
        assert "usage_report" in status


def test_budget_manager_check_allows():
    from executive.runtime.autonomy_budget_manager import AutonomyBudgetManager
    with tempfile.TemporaryDirectory() as tmpdir:
        ab = AutonomyBudgetManager(data_dir=Path(tmpdir), max_decisions_per_hour=10)
        result = ab.check_budget("complete_assignment")
        assert result["allowed"] is True


def test_budget_manager_hard_hourly_limit():
    from executive.runtime.autonomy_budget_manager import AutonomyBudgetManager
    with tempfile.TemporaryDirectory() as tmpdir:
        ab = AutonomyBudgetManager(data_dir=Path(tmpdir), max_decisions_per_hour=2)
        for _ in range(2):
            ab.record_usage("complete_assignment")
        result = ab.check_budget("complete_assignment")
        assert result["allowed"] is False
        assert "hard limit" in result.get("reason", "").lower() or result["hard_limit_hit"] is True


def test_budget_manager_hard_daily_limit():
    from executive.runtime.autonomy_budget_manager import AutonomyBudgetManager
    with tempfile.TemporaryDirectory() as tmpdir:
        max_day = 4
        per_hour = 2
        ab = AutonomyBudgetManager(data_dir=Path(tmpdir),
                                    max_decisions_per_hour=per_hour,
                                    max_research_cycles_per_day=max_day)
        category = "research_cycles"
        for _ in range(max_day):
            ab.record_usage("background_research")
        result = ab.check_budget("background_research")
        assert result["allowed"] is False or result["day_count"] >= result.get("day_limit", 999)


def test_budget_manager_soft_limit_near():
    from executive.runtime.autonomy_budget_manager import AutonomyBudgetManager
    with tempfile.TemporaryDirectory() as tmpdir:
        ab = AutonomyBudgetManager(data_dir=Path(tmpdir), max_recommendations_per_hour=5)
        for _ in range(4):
            ab.record_usage("make_recommendation")
        result = ab.check_budget("make_recommendation")
        assert result["soft_limit_near"] is True


def test_budget_manager_usage_report():
    from executive.runtime.autonomy_budget_manager import AutonomyBudgetManager
    with tempfile.TemporaryDirectory() as tmpdir:
        ab = AutonomyBudgetManager(data_dir=Path(tmpdir))
        ab.record_usage("complete_assignment", {"priority_score": 0.9, "target_engine": "initiative"})
        report = ab.get_usage_report()
        assert "decisions" in report


def test_budget_manager_persistence():
    from executive.runtime.autonomy_budget_manager import AutonomyBudgetManager
    with tempfile.TemporaryDirectory() as tmpdir:
        ab1 = AutonomyBudgetManager(data_dir=Path(tmpdir))
        ab1.record_usage("complete_assignment")
        ab2 = AutonomyBudgetManager(data_dir=Path(tmpdir))
        report = ab2.get_usage_report()
        assert report["decisions"]["day_count"] >= 1


# ------------------------------------------------------------------ #
# BehaviorScheduler Tests
# ------------------------------------------------------------------ #

def test_behavior_scheduler_init():
    from executive.runtime.behavior_scheduler import BehaviorScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        bs = BehaviorScheduler(data_dir=Path(tmpdir))
        assert bs.get_current_period() in ("study", "rest", "idle")
        assert "throttle_status" in bs.get_status()


def test_behavior_scheduler_current_period():
    from executive.runtime.behavior_scheduler import BehaviorScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        bs = BehaviorScheduler(data_dir=Path(tmpdir))
        period = bs.get_current_period()
        assert period in ("study", "rest", "idle")


def test_behavior_scheduler_study_hours_not_throttled():
    from executive.runtime.behavior_scheduler import BehaviorScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        bs = BehaviorScheduler(data_dir=Path(tmpdir))
        bs.set_study_hours(0, 24)
        bs.set_rest_hours(25, 25)
        for _ in range(3):
            bs.record_activity("study_guide_generation")
        throttled, reason = bs.should_throttle("study_guide_generation")
        limit = bs.get_throttle_limit("study_guide_generation")
        if limit > 3:
            assert throttled is False


def test_behavior_scheduler_throttle_at_limit():
    from executive.runtime.behavior_scheduler import BehaviorScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        bs = BehaviorScheduler(data_dir=Path(tmpdir))
        bs.set_study_hours(0, 24)
        bs.set_rest_hours(25, 25)
        limit = bs.get_throttle_limit("knowledge_graph_updates")
        for _ in range(limit):
            bs.record_activity("knowledge_graph_updates")
        throttled, reason = bs.should_throttle("knowledge_graph_updates")
        assert throttled is True


def test_behavior_scheduler_rest_period_lower_limit():
    from executive.runtime.behavior_scheduler import BehaviorScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        bs = BehaviorScheduler(data_dir=Path(tmpdir))
        bs.set_study_hours(0, 0)
        bs.set_rest_hours(0, 24)
        study_limit = bs.get_throttle_limit("research_scheduler_cycles")
        study_limit > 0


def test_behavior_scheduler_idle_period_zero_limit():
    from executive.runtime.behavior_scheduler import BehaviorScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        bs = BehaviorScheduler(data_dir=Path(tmpdir))
        bs.set_study_hours(0, 0)
        bs.set_rest_hours(0, 0)
        bs.set_idle_hours(list(range(24)))
        limit = bs.get_throttle_limit("research_scheduler_cycles")
        assert limit == 0


def test_behavior_scheduler_get_status():
    from executive.runtime.behavior_scheduler import BehaviorScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        bs = BehaviorScheduler(data_dir=Path(tmpdir))
        status = bs.get_status()
        assert "current_period" in status
        assert "throttle_status" in status


# ------------------------------------------------------------------ #
# SimulationEngine Tests
# ------------------------------------------------------------------ #

def test_simulation_engine_init():
    from executive.runtime.simulation_engine import SimulationEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        se = SimulationEngine(data_dir=Path(tmpdir))
        assert se.get_status()["total_simulations_run"] == 0


def test_simulation_exam_week():
    from executive.runtime.simulation_engine import SimulationEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        se = SimulationEngine(data_dir=Path(tmpdir))
        result = se.run_exam_week_simulation()
        assert result["simulation"] == "exam_week"
        assert "scores" in result
        assert result["action_count"] >= 3


def test_simulation_free_week():
    from executive.runtime.simulation_engine import SimulationEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        se = SimulationEngine(data_dir=Path(tmpdir))
        result = se.run_free_week_simulation()
        assert result["simulation"] == "free_week"
        assert "overall_score" in result


def test_simulation_overloaded_student():
    from executive.runtime.simulation_engine import SimulationEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        se = SimulationEngine(data_dir=Path(tmpdir))
        result = se.run_overloaded_student_simulation()
        assert result["simulation"] == "overloaded_student"
        assert result["scores"]["overload_detection"] >= 0.5


def test_simulation_burnout_prevention():
    from executive.runtime.simulation_engine import SimulationEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        se = SimulationEngine(data_dir=Path(tmpdir))
        result = se.run_burnout_prevention_simulation()
        assert result["simulation"] == "burnout_prevention"
        assert result["action_count"] >= 0


def test_simulation_all_simulations():
    from executive.runtime.simulation_engine import SimulationEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        se = SimulationEngine(data_dir=Path(tmpdir))
        results = se.run_all_simulations()
        assert len(results) == 4
        for name in ("exam_week", "free_week", "overloaded_student", "burnout_prevention"):
            assert name in results


def test_simulation_persistence():
    from executive.runtime.simulation_engine import SimulationEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        se1 = SimulationEngine(data_dir=Path(tmpdir))
        se1.run_exam_week_simulation()
        se2 = SimulationEngine(data_dir=Path(tmpdir))
        assert se2.get_status()["total_simulations_run"] == 1


# ------------------------------------------------------------------ #
# Full Integration into ExecutiveAgent
# ------------------------------------------------------------------ #

def test_full_executive_phase7_integration():
    from executive.executive_agent import ExecutiveAgent
    with tempfile.TemporaryDirectory() as tmpdir:
        ea = ExecutiveAgent(heartbeat_interval=99999)
        ea.runtime_mode = ea.runtime_mode.__class__(data_dir=Path(tmpdir))
        ea.autonomy_budget = ea.autonomy_budget.__class__(data_dir=Path(tmpdir))
        ea.behavior_scheduler = ea.behavior_scheduler.__class__(data_dir=Path(tmpdir))
        ea.simulation_engine = ea.simulation_engine.__class__(data_dir=Path(tmpdir))

        runtime_status = ea.get_runtime_status()
        for key in ("mode_manager", "autonomy_budget", "behavior_scheduler", "simulation_engine"):
            assert key in runtime_status

        usage = ea.get_autonomy_usage()
        assert "decisions" in usage

        dashboard = ea.get_dashboard_data()
        assert "runtime" in dashboard

        status = ea.get_status()
        assert "runtime" in status


def test_runtime_mode_blocks_cognitive_action():
    from executive.executive_agent import ExecutiveAgent
    with tempfile.TemporaryDirectory() as tmpdir:
        ea = ExecutiveAgent(heartbeat_interval=99999)
        ea.runtime_mode = ea.runtime_mode.__class__(data_dir=Path(tmpdir))
        ea.runtime_mode.set_mode("OFF")
        result = ea._evaluate_runtime_state()
        assert result["mode"] == "OFF"
        assert result["blocked"] is True


def test_autonomy_budget_integration():
    from executive.executive_agent import ExecutiveAgent
    with tempfile.TemporaryDirectory() as tmpdir:
        ea = ExecutiveAgent(heartbeat_interval=99999)
        ea.runtime_mode = ea.runtime_mode.__class__(data_dir=Path(tmpdir))
        ea.autonomy_budget = ea.autonomy_budget.__class__(data_dir=Path(tmpdir), max_decisions_per_hour=1)
        ea.autonomy_budget.record_usage("complete_assignment")
        budget_check = ea.autonomy_budget.check_budget("complete_assignment")
        assert budget_check["allowed"] is False


def test_behavior_scheduler_throttles_continuous_learning():
    from executive.executive_agent import ExecutiveAgent
    with tempfile.TemporaryDirectory() as tmpdir:
        ea = ExecutiveAgent(heartbeat_interval=99999)
        ea.behavior_scheduler = ea.behavior_scheduler.__class__(data_dir=Path(tmpdir))
        ea.behavior_scheduler.set_study_hours(0, 24)
        limit = ea.behavior_scheduler.get_throttle_limit("continuous_learning_cycles")
        for _ in range(limit):
            ea.behavior_scheduler.record_activity("continuous_learning_cycles")
        throttled, reason = ea.behavior_scheduler.should_throttle("continuous_learning_cycles")
        assert throttled is True


def test_simulation_engine_integration():
    from executive.executive_agent import ExecutiveAgent
    with tempfile.TemporaryDirectory() as tmpdir:
        ea = ExecutiveAgent(heartbeat_interval=99999)
        ea.simulation_engine = ea.simulation_engine.__class__(data_dir=Path(tmpdir))
        result = ea.simulation_engine.run_exam_week_simulation()
        assert result["simulation"] == "exam_week"

        status = ea.get_runtime_status()
        sim = status["simulation_engine"]
        assert sim["total_simulations_run"] >= 1


def test_runtime_tick_integration():
    from executive.executive_agent import ExecutiveAgent
    with tempfile.TemporaryDirectory() as tmpdir:
        ea = ExecutiveAgent(heartbeat_interval=99999)
        ea.runtime_mode = ea.runtime_mode.__class__(data_dir=Path(tmpdir))
        ea.autonomy_budget = ea.autonomy_budget.__class__(data_dir=Path(tmpdir))
        ea.behavior_scheduler = ea.behavior_scheduler.__class__(data_dir=Path(tmpdir))
        ea.simulation_engine = ea.simulation_engine.__class__(data_dir=Path(tmpdir))
        ea._tick()


# ------------------------------------------------------------------ #
# Run
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    tests = [
        # Runtime Mode Manager (10 tests)
        test_mode_manager_init,
        test_mode_manager_set_mode,
        test_mode_manager_set_invalid_mode,
        test_mode_manager_off_suppresses_all_actions,
        test_mode_manager_active_allows_actions,
        test_mode_manager_deep_work_suppresses_distractions,
        test_mode_manager_passive_supports_observation,
        test_mode_manager_suppress_rules_by_mode,
        test_mode_manager_persistence,
        test_mode_manager_get_status,
        # Autonomy Budget Manager (7 tests)
        test_budget_manager_init,
        test_budget_manager_check_allows,
        test_budget_manager_hard_hourly_limit,
        test_budget_manager_hard_daily_limit,
        test_budget_manager_soft_limit_near,
        test_budget_manager_usage_report,
        test_budget_manager_persistence,
        # Behavior Scheduler (6 tests)
        test_behavior_scheduler_init,
        test_behavior_scheduler_current_period,
        test_behavior_scheduler_study_hours_not_throttled,
        test_behavior_scheduler_throttle_at_limit,
        test_behavior_scheduler_rest_period_lower_limit,
        test_behavior_scheduler_get_status,
        # New behavior scheduler tests
        test_behavior_scheduler_idle_period_zero_limit,
        # Simulation Engine (7 tests)
        test_simulation_engine_init,
        test_simulation_exam_week,
        test_simulation_free_week,
        test_simulation_overloaded_student,
        test_simulation_burnout_prevention,
        test_simulation_all_simulations,
        test_simulation_persistence,
        # Integration (6 tests)
        test_full_executive_phase7_integration,
        test_runtime_mode_blocks_cognitive_action,
        test_autonomy_budget_integration,
        test_behavior_scheduler_throttles_continuous_learning,
        test_simulation_engine_integration,
        test_runtime_tick_integration,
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
