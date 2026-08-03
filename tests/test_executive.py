"""
tests/test_executive.py
-----------------------
Tests for the Executive System Phase 2:
CollegeMode, RecommendationStore, ProactivityEngine,
StudyAgent, BriefingEngine, GoalEngine integration.
"""

import json
import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ------------------------------------------------------------------ #
# CollegeMode Tests
# ------------------------------------------------------------------ #

def test_add_course():
    from executive.college_mode import CollegeMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301", professor="Dr. Smith", semester="F2025")
        assert len(cm.get_all_courses()) == 1
        assert cm.get_course("CS301") is not None


def test_add_assignment():
    from executive.college_mode import CollegeMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("MATH201")
        a = cm.add_assignment("MATH201", "HW4", due_date="2026-12-25")
        assert a is not None
        assert a.name == "HW4"


def test_assignment_due_date_calculations():
    from executive.college_mode import Assignment
    import datetime
    today = datetime.date.today()
    due_future = Assignment("HW1", due_date=(today + timedelta(days=2)).isoformat())
    assert due_future.is_due_soon(3) is True
    assert due_future.is_due_soon(1) is False
    assert due_future.is_overdue() is False
    assert due_future.days_until_due() == 2

    due_overdue = Assignment("HW2", due_date=(today - timedelta(days=1)).isoformat())
    assert due_overdue.is_overdue() is True

    due_today = Assignment("HW3", due_date=today.isoformat())
    assert due_today.is_due_today() is True
    assert due_today.is_due_soon(1) is True


def test_exam_date_calculations():
    from executive.college_mode import Exam
    import datetime
    today = datetime.date.today()
    upcoming = Exam("Midterm", date_str=(today + timedelta(days=5)).isoformat())
    assert upcoming.is_upcoming(7) is True
    assert upcoming.is_upcoming(3) is False
    assert upcoming.days_until() == 5

    past = Exam("Final", date_str=(today - timedelta(days=10)).isoformat())
    assert past.is_past() is True
    assert past.is_upcoming(30) is False


def test_update_assignment_score():
    from executive.college_mode import CollegeMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("PHYS101")
        cm.add_assignment("PHYS101", "Lab Report", due_date="2026-11-15")
        assert cm.update_assignment_score("PHYS101", "Lab Report", 88.0) is True
        course = cm.get_course("PHYS101")
        assert course.assignments[0].score == 88.0
        assert course.assignments[0].status == "submitted"


def test_add_exam_and_score():
    from executive.college_mode import CollegeMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        e = cm.add_exam("CS301", "Final", date_str="2026-12-20", weight=0.4, topics=["Sorting", "Graphs"])
        assert e is not None
        assert "Sorting" in e.topics
        assert cm.update_exam_score("CS301", "Final", 92.0) is True
        assert cm.get_course("CS301").exams[0].score == 92.0


def test_get_upcoming_assignments():
    from executive.college_mode import CollegeMode
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        today = datetime.date.today()
        cm.add_assignment("CS301", "Due in 3 days", due_date=(today + timedelta(days=3)).isoformat())
        cm.add_assignment("CS301", "Due in 10 days", due_date=(today + timedelta(days=10)).isoformat())
        upcoming = cm.get_upcoming_assignments(days=7)
        assert len(upcoming) == 1
        assert upcoming[0][1].name == "Due in 3 days"


def test_get_upcoming_exams():
    from executive.college_mode import CollegeMode
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        today = datetime.date.today()
        cm.add_exam("CS301", "Midterm", date_str=(today + timedelta(days=5)).isoformat())
        cm.add_exam("CS301", "Final", date_str=(today + timedelta(days=30)).isoformat())
        upcoming = cm.get_upcoming_exams(days=7)
        assert len(upcoming) == 1
        assert upcoming[0][1].name == "Midterm"


def test_add_notes():
    from executive.college_mode import CollegeMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        assert cm.add_note("CS301", "Lecture 1", "Intro to algorithms") is True
        assert cm.add_note("CS301", "Lecture 2", "Sorting") is True
        assert len(cm.get_course("CS301").notes) == 2


def test_remove_course():
    from executive.college_mode import CollegeMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        cm.add_course("MATH201")
        assert cm.remove_course("CS301") is True
        assert len(cm.get_all_courses()) == 1
        assert cm.remove_course("NONEXISTENT") is False


def test_persistence_across_instances():
    from executive.college_mode import CollegeMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm1 = CollegeMode(data_dir=Path(tmpdir))
        cm1.add_course("CS301", professor="Dr. Smith")
        cm1.add_assignment("CS301", "HW1", due_date="2026-10-01")

        cm2 = CollegeMode(data_dir=Path(tmpdir))
        assert len(cm2.get_all_courses()) == 1
        assert cm2.get_course("CS301").professor == "Dr. Smith"
        assert len(cm2.get_course("CS301").assignments) == 1


# ------------------------------------------------------------------ #
# RecommendationStore Tests
# ------------------------------------------------------------------ #

def test_recommendation_add():
    from executive.recommendation_store import RecommendationStore
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = RecommendationStore(data_dir=Path(tmpdir))
        rs.add("study_session", "Exam in 3 days", "CS301:Final", confidence=0.8)
        assert rs.get_pending_count() == 1


def test_recommendation_dedup():
    from executive.recommendation_store import RecommendationStore
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = RecommendationStore(data_dir=Path(tmpdir))
        rs.add("study_session", "Exam in 3 days", "CS301:Final", confidence=0.8)
        rs.add("study_session", "Exam in 3 days", "CS301:Final", confidence=0.9)
        assert rs.get_pending_count() == 1


def test_recommendation_mark_completed():
    from executive.recommendation_store import RecommendationStore
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = RecommendationStore(data_dir=Path(tmpdir))
        rs.add("study_session", "Exam in 3 days", "CS301:Final", confidence=0.8)
        rs.add("reminder", "Assignment due", "MATH:HW2", confidence=0.9)
        assert rs.get_pending_count() == 2
        assert rs.mark_completed(0) is True
        assert rs.get_pending_count() == 1


def test_recommendation_filter_by_type():
    from executive.recommendation_store import RecommendationStore
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = RecommendationStore(data_dir=Path(tmpdir))
        rs.add("study_session", "Exam in 3 days", "CS301:Final", confidence=0.8)
        rs.add("reminder", "Assignment due", "MATH:HW2", confidence=0.9)
        assert len(rs.get_active("study_session")) == 1
        assert len(rs.get_active("reminder")) == 1


def test_recommendation_clear_completed():
    from executive.recommendation_store import RecommendationStore
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = RecommendationStore(data_dir=Path(tmpdir))
        rs.add("study_session", "Exam soon", "CS301:Final", confidence=0.8)
        rs.add("reminder", "HW due", "MATH:HW2", confidence=0.9)
        rs.mark_completed(0)
        rs.clear_completed()
        assert rs.get_pending_count() == 1
        assert rs.get_active()[0]["type"] == "reminder"


# ------------------------------------------------------------------ #
# ProactivityEngine Academic Trigger Tests
# ------------------------------------------------------------------ #

def test_proactivity_exam_triggers():
    from executive.proactivity_engine import ProactivityEngine
    from executive.college_mode import CollegeMode
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        today = datetime.date.today()
        cm.add_exam("CS301", "Final", date_str=(today + timedelta(days=2)).isoformat())
        pe = ProactivityEngine()
        pe.register_college_mode(lambda: cm)
        opportunities = pe.evaluate()
        flashcard = [o for o in opportunities if o["type"] == "flashcard_task"]
        assert len(flashcard) >= 1, "Should trigger flashcard task for exam in 2 days"


def test_proactivity_exam_7day_triggers():
    from executive.proactivity_engine import ProactivityEngine
    from executive.college_mode import CollegeMode
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        today = datetime.date.today()
        cm.add_exam("CS301", "Midterm", date_str=(today + timedelta(days=6)).isoformat())
        pe = ProactivityEngine()
        pe.register_college_mode(lambda: cm)
        opportunities = pe.evaluate()
        study = [o for o in opportunities if o["type"] == "study_session"]
        assert len(study) >= 1, "Should trigger study session for exam in 6 days"


def test_proactivity_assignment_urgency():
    from executive.proactivity_engine import ProactivityEngine
    from executive.college_mode import CollegeMode
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        today = datetime.date.today()
        cm.add_assignment("CS301", "HW5", due_date=(today + timedelta(days=1)).isoformat())
        pe = ProactivityEngine()
        pe.register_college_mode(lambda: cm)
        opportunities = pe.evaluate()
        urgent = [o for o in opportunities if o["type"] == "assignment_due_tomorrow"]
        assert len(urgent) >= 1


def test_proactivity_should_act_gating():
    from executive.proactivity_engine import ProactivityEngine
    pe = ProactivityEngine()
    assert pe.should_act(confidence=0.9, usefulness=0.9, urgency=0.9, timing=1.0) is True
    assert pe.should_act(confidence=0.1, usefulness=0.1, urgency=0.1, timing=0.1) is False


# ------------------------------------------------------------------ #
# GoalEngine Tests
# ------------------------------------------------------------------ #

def test_goal_engine_crud():
    from executive.goal_engine import GoalEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ge = GoalEngine(data_dir=Path(tmpdir))
        g = ge.add_goal("Pass CS301", category="academic", priority=5, deadline="2026-12-20")
        assert g.id is not None
        assert len(ge.get_active_goals()) == 1
        assert ge.update_progress(g.id, 0.5) is True
        assert ge.get_active_goals()[0].progress == 0.5
        assert ge.complete_goal(g.id) is True
        assert len(ge.get_active_goals()) == 0


def test_goal_engine_get_goals_for_recommendations():
    from executive.goal_engine import GoalEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ge = GoalEngine(data_dir=Path(tmpdir))
        ge.add_goal("Study for Final", category="academic", priority=5)
        goals = ge.get_goals_for_recommendations()
        assert len(goals) == 1
        assert goals[0]["title"] == "Study for Final"
        assert goals[0]["is_stalled"] is True


# ------------------------------------------------------------------ #
# StudyAgent Tests
# ------------------------------------------------------------------ #

def test_study_agent_analyze_courses():
    from executive.study_agent import StudyAgent
    from executive.college_mode import CollegeMode
    from executive.goal_engine import GoalEngine
    from executive.recommendation_store import RecommendationStore
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        today = datetime.date.today()
        cm.add_assignment("CS301", "HW5", due_date=(today + timedelta(days=1)).isoformat())
        cm.add_exam("CS301", "Final", date_str=(today + timedelta(days=3)).isoformat())

        ge = GoalEngine(data_dir=Path(tmpdir))
        rs = RecommendationStore(data_dir=Path(tmpdir))

        sa = StudyAgent()
        sa.wire(college=cm, goals=ge, recommendations=rs)
        items = sa.analyze_courses()
        assert len(items) >= 1
        types = [i["type"] for i in items]
        assert "deadline" in types or "exam_approaching" in types


def test_study_agent_generates_recommendations():
    from executive.study_agent import StudyAgent
    from executive.college_mode import CollegeMode
    from executive.goal_engine import GoalEngine
    from executive.recommendation_store import RecommendationStore
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        today = datetime.date.today()
        cm.add_exam("CS301", "Final", date_str=(today + timedelta(days=4)).isoformat())

        ge = GoalEngine(data_dir=Path(tmpdir))
        rs = RecommendationStore(data_dir=Path(tmpdir))

        sa = StudyAgent()
        sa.wire(college=cm, goals=ge, recommendations=rs)
        recs = sa.generate_study_recommendations()
        assert len(recs) >= 1
        assert any(r["type"] == "study_session" for r in recs), "Exam 4 days out should trigger study session"


def test_study_agent_triggers_study_guide():
    from executive.study_agent import StudyAgent
    from executive.college_mode import CollegeMode
    from executive.goal_engine import GoalEngine
    from executive.recommendation_store import RecommendationStore
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        today = datetime.date.today()
        cm.add_exam("CS301", "Midterm", date_str=(today + timedelta(days=2)).isoformat())

        ge = GoalEngine(data_dir=Path(tmpdir))
        rs = RecommendationStore(data_dir=Path(tmpdir))

        sa = StudyAgent()
        sa.wire(college=cm, goals=ge, recommendations=rs)
        recs = sa.generate_study_recommendations()
        assert any(r["type"] == "study_guide" for r in recs), "Exam 2 days out should trigger study guide"


def test_study_agent_triggers_flashcard():
    from executive.study_agent import StudyAgent
    from executive.college_mode import CollegeMode
    from executive.goal_engine import GoalEngine
    from executive.recommendation_store import RecommendationStore
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        today = datetime.date.today()
        cm.add_exam("CS301", "Final", date_str=(today + timedelta(days=1)).isoformat())

        ge = GoalEngine(data_dir=Path(tmpdir))
        rs = RecommendationStore(data_dir=Path(tmpdir))

        sa = StudyAgent()
        sa.wire(college=cm, goals=ge, recommendations=rs)
        recs = sa.generate_study_recommendations()
        assert any(r["type"] == "flashcard_task" for r in recs), "Exam 1 day out should trigger flashcard task"


# ------------------------------------------------------------------ #
# BriefingEngine Tests
# ------------------------------------------------------------------ #

def test_briefing_generation():
    from executive.briefing_engine import BriefingEngine
    from executive.goal_engine import GoalEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ge = GoalEngine(data_dir=Path(tmpdir))
        ge.add_goal("Finish project", priority=5, deadline="2026-12-15")
        be = BriefingEngine(goal_engine=ge)
        briefing = be.generate()
        assert "Finish project" in briefing
        assert "What shall we focus on first?" in briefing


def test_briefing_quick_status():
    from executive.briefing_engine import BriefingEngine
    from executive.goal_engine import GoalEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        ge = GoalEngine(data_dir=Path(tmpdir))
        ge.add_goal("Study")
        be = BriefingEngine(goal_engine=ge)
        status = be.get_quick_status()
        assert "goals" in status or "stalled" in status


# ------------------------------------------------------------------ #
# Full Integration Test
# ------------------------------------------------------------------ #

def test_full_executive_integration():
    from executive.executive_agent import ExecutiveAgent
    import datetime
    with tempfile.TemporaryDirectory() as tmpdir:
        ea = ExecutiveAgent(heartbeat_interval=99999)
        ea.goal_engine = ea.goal_engine.__class__(data_dir=Path(tmpdir))
        ea.recommendation_store = ea.recommendation_store.__class__(data_dir=Path(tmpdir))
        ea.college_mode = ea.college_mode.__class__(data_dir=Path(tmpdir))
        ea._wire_engines()

        ea.college_mode.add_course("CS301")
        today = datetime.date.today()
        ea.college_mode.add_assignment("CS301", "Final Project", due_date=(today + timedelta(days=2)).isoformat())
        ea.college_mode.add_exam("CS301", "Final Exam", date_str=(today + timedelta(days=5)).isoformat())
        ea.goal_engine.add_goal("Get an A in CS301", category="academic", priority=5)

        briefing = ea.generate_briefing()
        assert "CS301" in briefing
        assert "Final Project" in briefing or "Final Exam" in briefing or "Get an A" in briefing

        status = ea.get_status()
        assert status["courses"] == 1
        assert status["recommendations_pending"] >= 0


# ------------------------------------------------------------------ #
# Run
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    tests = [
        test_add_course,
        test_add_assignment,
        test_assignment_due_date_calculations,
        test_exam_date_calculations,
        test_update_assignment_score,
        test_add_exam_and_score,
        test_get_upcoming_assignments,
        test_get_upcoming_exams,
        test_add_notes,
        test_remove_course,
        test_persistence_across_instances,
        test_recommendation_add,
        test_recommendation_dedup,
        test_recommendation_mark_completed,
        test_recommendation_filter_by_type,
        test_recommendation_clear_completed,
        test_proactivity_exam_triggers,
        test_proactivity_exam_7day_triggers,
        test_proactivity_assignment_urgency,
        test_proactivity_should_act_gating,
        test_goal_engine_crud,
        test_goal_engine_get_goals_for_recommendations,
        test_study_agent_analyze_courses,
        test_study_agent_generates_recommendations,
        test_briefing_generation,
        test_briefing_quick_status,
        test_full_executive_integration,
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
            print(f"FAIL {test.__name__}: {e}")
    print(f"\nResults: {passed} passed, {failed} failed")
    raise SystemExit(0 if failed == 0 else 1)
