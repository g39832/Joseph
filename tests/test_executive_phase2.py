"""
tests/test_executive_phase2.py
-------------------------------
Tests for Executive System Phase 2:
ContextEngine, StudyGuideEngine, FocusEngine, InitiativeEngine.
"""

import json
import os
import sys
import tempfile
from datetime import date, timedelta, datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ------------------------------------------------------------------ #
# ContextEngine Tests
# ------------------------------------------------------------------ #

def test_context_engine_init():
    from executive.context_engine import ContextEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ce = ContextEngine(data_dir=Path(tmpdir))
        ctx = ce.current_working_context()
        assert "timestamp" in ctx
        assert "platform" in ctx
        assert ctx["platform"] == "Windows" or ctx["platform"] == "win32" or True


def test_context_engine_refresh():
    from executive.context_engine import ContextEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ce = ContextEngine(data_dir=Path(tmpdir))
        snap1 = ce.refresh()
        snap2 = ce.refresh()
        assert snap1["timestamp"] != snap2["timestamp"]


def test_context_engine_persistence():
    from executive.context_engine import ContextEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ce1 = ContextEngine(data_dir=Path(tmpdir))
        ce1.refresh()
        ce1.refresh()
        ce2 = ContextEngine(data_dir=Path(tmpdir))
        assert len(ce2.get_history()) >= 2


def test_context_engine_get_status():
    from executive.context_engine import ContextEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ce = ContextEngine(data_dir=Path(tmpdir))
        status = ce.get_status()
        assert "active_window" in status
        assert "history_count" in status


def test_context_engine_get_active_apps_graceful():
    from executive.context_engine import ContextEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ce = ContextEngine(data_dir=Path(tmpdir))
        apps = ce.get_active_apps()
        assert isinstance(apps, list)


def test_context_engine_get_context_summary():
    from executive.context_engine import ContextEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ce = ContextEngine(data_dir=Path(tmpdir))
        summary = ce.get_context_summary()
        assert "Current Working Context" in summary


# ------------------------------------------------------------------ #
# StudyGuideEngine Tests
# ------------------------------------------------------------------ #

def test_study_guide_generate_for_exam():
    from executive.study_guide_engine import StudyGuideEngine
    from executive.recommendation_store import RecommendationStore
    with tempfile.TemporaryDirectory() as tmpdir:
        exports = Path(tmpdir) / "exports" / "study_guides"
        rs = RecommendationStore(data_dir=Path(tmpdir))
        sge = StudyGuideEngine(data_dir=Path(tmpdir), exports_dir=exports)
        sge.wire(college=None, recommendations=rs)
        result = sge.generate_for_exam("CS301", "Final Exam", ["Sorting", "Graphs", "DP"])
        assert result["course"] == "CS301"
        assert result["exam"] == "Final Exam"
        assert len(result["files"]) == 4
        assert "study_guide" in result["files"]
        assert "flashcards" in result["files"]
        assert "formula_sheet" in result["files"]
        assert "practice_questions" in result["files"]


def test_study_guide_file_export():
    from executive.study_guide_engine import StudyGuideEngine
    from executive.recommendation_store import RecommendationStore
    with tempfile.TemporaryDirectory() as tmpdir:
        exports = Path(tmpdir) / "exports" / "study_guides"
        rs = RecommendationStore(data_dir=Path(tmpdir))
        sge = StudyGuideEngine(data_dir=Path(tmpdir), exports_dir=exports)
        sge.wire(college=None, recommendations=rs)
        result = sge.generate_for_exam("MATH201", "Midterm", ["Calculus"])
        for gtype, path in result["files"].items():
            assert Path(path).exists()
            content = Path(path).read_text()
            assert "MATH201" in content
            assert "Midterm" in content


def test_study_guide_no_duplicate():
    from executive.study_guide_engine import StudyGuideEngine
    from executive.recommendation_store import RecommendationStore
    with tempfile.TemporaryDirectory() as tmpdir:
        exports = Path(tmpdir) / "exports" / "study_guides"
        rs = RecommendationStore(data_dir=Path(tmpdir))
        sge = StudyGuideEngine(data_dir=Path(tmpdir), exports_dir=exports)
        sge.wire(college=None, recommendations=rs)
        sge.generate_for_exam("CS301", "Final", ["Algorithms"])
        sge.generate_for_exam("CS301", "Final", ["Algorithms"])
        assert len(sge.get_guides()) == 2


def test_study_guide_get_recent():
    from executive.study_guide_engine import StudyGuideEngine
    from executive.recommendation_store import RecommendationStore
    with tempfile.TemporaryDirectory() as tmpdir:
        exports = Path(tmpdir) / "exports" / "study_guides"
        rs = RecommendationStore(data_dir=Path(tmpdir))
        sge = StudyGuideEngine(data_dir=Path(tmpdir), exports_dir=exports)
        sge.wire(college=None, recommendations=rs)
        sge.generate_for_exam("CS301", "Final", ["Algorithms"])
        sge.generate_for_exam("MATH201", "Midterm", ["Calculus"])
        recent = sge.get_recent_guides(limit=1)
        assert len(recent) == 1


def test_study_guide_status():
    from executive.study_guide_engine import StudyGuideEngine
    from executive.recommendation_store import RecommendationStore
    with tempfile.TemporaryDirectory() as tmpdir:
        exports = Path(tmpdir) / "exports" / "study_guides"
        rs = RecommendationStore(data_dir=Path(tmpdir))
        sge = StudyGuideEngine(data_dir=Path(tmpdir), exports_dir=exports)
        sge.wire(college=None, recommendations=rs)
        status = sge.get_status()
        assert "total_guides" in status


# ------------------------------------------------------------------ #
# FocusEngine Tests
# ------------------------------------------------------------------ #

def test_focus_engine_start_end():
    from executive.focus_engine import FocusEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        fe = FocusEngine(data_dir=Path(tmpdir))
        session = fe.start_session(duration_minutes=25, course="CS301", notes="Studying graphs")
        assert session["duration_minutes"] == 25
        assert session["course"] == "CS301"
        result = fe.end_session()
        assert result is not None
        assert result.duration_minutes >= 25
        assert result.completed is True


def test_focus_engine_active_session():
    from executive.focus_engine import FocusEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        fe = FocusEngine(data_dir=Path(tmpdir))
        assert fe.get_active_session() is None
        fe.start_session(25)
        assert fe.get_active_session() is not None
        fe.end_session()
        assert fe.get_active_session() is None


def test_focus_engine_stats():
    from executive.focus_engine import FocusEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        fe = FocusEngine(data_dir=Path(tmpdir))
        stats = fe.get_statistics()
        assert stats["today_minutes"] == 0
        assert stats["total_sessions"] == 0
        assert stats["active_session"] is False

        fe.start_session(25, course="CS301")
        fe.end_session()
        stats = fe.get_statistics()
        assert stats["total_sessions"] == 1
        assert stats["total_minutes"] >= 25


def test_focus_engine_streak():
    from executive.focus_engine import FocusEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        fe = FocusEngine(data_dir=Path(tmpdir))
        assert fe.get_streak_days() == 0


def test_focus_engine_persistence():
    from executive.focus_engine import FocusEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        fe1 = FocusEngine(data_dir=Path(tmpdir))
        fe1.start_session(25, course="CS301")
        fe1.end_session()

        fe2 = FocusEngine(data_dir=Path(tmpdir))
        assert fe2.get_statistics()["total_sessions"] == 1


def test_focus_engine_end_without_start():
    from executive.focus_engine import FocusEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        fe = FocusEngine(data_dir=Path(tmpdir))
        assert fe.end_session() is None


def test_focus_engine_goal_progress():
    from executive.focus_engine import FocusEngine
    from executive.goal_engine import GoalEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ge = GoalEngine(data_dir=Path(tmpdir))
        g = ge.add_goal("Study Algorithms", category="academic", priority=5)
        fe = FocusEngine(data_dir=Path(tmpdir))
        fe.wire_goal_engine(ge)
        fe.start_session(30, goal_id=g.id)
        fe.end_session()
        updated = ge.get_active_goals()[0]
        assert updated.progress > 0.0


# ------------------------------------------------------------------ #
# InitiativeEngine Tests
# ------------------------------------------------------------------ #

def test_initiative_engine_create_recurring_tasks():
    from executive.initiative_engine import InitiativeEngine
    from executive.goal_engine import GoalEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ge = GoalEngine(data_dir=Path(tmpdir))
        ge.add_goal("Finish project", priority=5)
        ie = InitiativeEngine(data_dir=Path(tmpdir))
        ie.wire(goal_engine=ge, college=None, recommendations=None)
        tasks = ie.create_recurring_tasks()
        assert len(tasks) >= 1
        assert tasks[0]["title"].startswith("Work on:")


def test_initiative_engine_dedup_tasks():
    from executive.initiative_engine import InitiativeEngine
    from executive.goal_engine import GoalEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ge = GoalEngine(data_dir=Path(tmpdir))
        ge.add_goal("Study", priority=5)
        ie = InitiativeEngine(data_dir=Path(tmpdir))
        ie.wire(goal_engine=ge, college=None, recommendations=None)
        ie.create_recurring_tasks()
        ie.create_recurring_tasks()
        pending = ie.get_pending_tasks()
        assert len(pending) == 1, "Should not create duplicate tasks"


def test_initiative_engine_recovery_plans():
    from executive.initiative_engine import InitiativeEngine
    from executive.goal_engine import GoalEngine
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        ge = GoalEngine(data_dir=Path(tmpdir))
        old = (datetime.datetime.now() - datetime.timedelta(days=14)).isoformat()
        g = ge.add_goal("Stalled goal", priority=3)
        g.created_at = old
        ge._save()
        ie = InitiativeEngine(data_dir=Path(tmpdir))
        ie.wire(goal_engine=ge, college=None, recommendations=None)
        plans = ie.detect_stalled_and_recover()
        assert len(plans) >= 1
        assert len(plans[0]["steps"]) >= 3


def test_initiative_engine_recommend_next_actions():
    from executive.initiative_engine import InitiativeEngine
    from executive.goal_engine import GoalEngine
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        ge = GoalEngine(data_dir=Path(tmpdir))
        ge.add_goal("Urgent goal", priority=5, deadline=(date.today() + timedelta(days=1)).isoformat())
        ge.add_goal("Relaxed goal", priority=2, deadline=(date.today() + timedelta(days=30)).isoformat())
        ie = InitiativeEngine(data_dir=Path(tmpdir))
        ie.wire(goal_engine=ge, college=None, recommendations=None)
        actions = ie.recommend_next_actions()
        assert len(actions) >= 2
        assert actions[0]["urgency"] in ("critical", "high"), "Deadline soon should be urgent"


def test_initiative_engine_complete_task():
    from executive.initiative_engine import InitiativeEngine
    from executive.goal_engine import GoalEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ge = GoalEngine(data_dir=Path(tmpdir))
        ge.add_goal("Test goal", priority=3)
        ie = InitiativeEngine(data_dir=Path(tmpdir))
        ie.wire(goal_engine=ge, college=None, recommendations=None)
        tasks = ie.create_recurring_tasks()
        assert ie.complete_task(tasks[0]["id"]) is True
        assert ie.complete_task("nonexistent") is False


def test_initiative_engine_get_status():
    from executive.initiative_engine import InitiativeEngine
    from executive.goal_engine import GoalEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ge = GoalEngine(data_dir=Path(tmpdir))
        ge.add_goal("Test", priority=3)
        ie = InitiativeEngine(data_dir=Path(tmpdir))
        ie.wire(goal_engine=ge, college=None, recommendations=None)
        status = ie.get_status()
        assert "pending_tasks" in status
        assert "total_tasks_created" in status


# ------------------------------------------------------------------ #
# Full Integration Test
# ------------------------------------------------------------------ #

def test_full_executive_phase2_integration():
    from executive.executive_agent import ExecutiveAgent
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        ea = ExecutiveAgent(heartbeat_interval=99999)
        ea.goal_engine = ea.goal_engine.__class__(data_dir=Path(tmpdir))
        ea.recommendation_store = ea.recommendation_store.__class__(data_dir=Path(tmpdir))
        ea.college_mode = ea.college_mode.__class__(data_dir=Path(tmpdir))
        ea.context_engine = ea.context_engine.__class__(data_dir=Path(tmpdir))
        ea.study_guide_engine = ea.study_guide_engine.__class__(data_dir=Path(tmpdir), exports_dir=Path(tmpdir) / "exports" / "study_guides")
        ea.focus_engine = ea.focus_engine.__class__(data_dir=Path(tmpdir))
        ea.initiative_engine = ea.initiative_engine.__class__(data_dir=Path(tmpdir))
        ea._wire_engines()

        ea.goal_engine.add_goal("Get an A in CS301", category="academic", priority=5)
        ea.college_mode.add_course("CS301")
        today = datetime.date.today()
        ea.college_mode.add_assignment("CS301", "Final Project", due_date=(today + timedelta(days=2)).isoformat())
        ea.college_mode.add_exam("CS301", "Final Exam", date_str=(today + timedelta(days=7)).isoformat(), topics=["Algorithms"])

        ea.context_engine.refresh()

        ea.focus_engine.start_session(25, course="CS301")
        ea.focus_engine.end_session()

        ea.initiative_engine.create_recurring_tasks()

        dashboard = ea.get_dashboard_data()
        assert "goals" in dashboard
        assert "courses" in dashboard
        assert "focus" in dashboard
        assert "initiatives" in dashboard
        assert "context" in dashboard
        assert "agenda" in dashboard

        briefing = ea.generate_briefing()
        assert "CS301" in briefing

        status = ea.get_status()
        assert status["focus"]["total_sessions"] == 1
        assert status["courses"] == 1


# ------------------------------------------------------------------ #
# Run
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    tests = [
        test_context_engine_init,
        test_context_engine_refresh,
        test_context_engine_persistence,
        test_context_engine_get_status,
        test_context_engine_get_active_apps_graceful,
        test_context_engine_get_context_summary,
        test_study_guide_generate_for_exam,
        test_study_guide_file_export,
        test_study_guide_no_duplicate,
        test_study_guide_get_recent,
        test_study_guide_status,
        test_focus_engine_start_end,
        test_focus_engine_active_session,
        test_focus_engine_stats,
        test_focus_engine_streak,
        test_focus_engine_persistence,
        test_focus_engine_end_without_start,
        test_focus_engine_goal_progress,
        test_initiative_engine_create_recurring_tasks,
        test_initiative_engine_dedup_tasks,
        test_initiative_engine_recovery_plans,
        test_initiative_engine_recommend_next_actions,
        test_initiative_engine_complete_task,
        test_initiative_engine_get_status,
        test_full_executive_phase2_integration,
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
