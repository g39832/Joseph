"""
tests/test_executive_phase3.py
-------------------------------
Tests for Executive System Phase 3:
WorkspaceRecoveryEngine, SemesterPlanner, ResearchAssistant,
EngineeringCopilot, LifeAreaManager, CompanionMode, and integration.
"""

import json
import os
import sys
import tempfile
from datetime import date, timedelta, datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ------------------------------------------------------------------ #
# WorkspaceRecoveryEngine Tests
# ------------------------------------------------------------------ #

def test_workspace_recovery_init():
    from executive.workspace_recovery import WorkspaceRecoveryEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        wre = WorkspaceRecoveryEngine(data_dir=Path(tmpdir))
        assert wre.get_status()["total_snapshots"] == 0


def test_workspace_recovery_save_snapshot():
    from executive.workspace_recovery import WorkspaceRecoveryEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        wre = WorkspaceRecoveryEngine(data_dir=Path(tmpdir))
        snap = wre.save_snapshot(label="test")
        assert snap["label"] == "test"
        assert snap["id"].startswith("ws_")
        assert wre.get_status()["total_snapshots"] == 1


def test_workspace_recovery_get_snapshots():
    from executive.workspace_recovery import WorkspaceRecoveryEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        wre = WorkspaceRecoveryEngine(data_dir=Path(tmpdir))
        wre.save_snapshot("s1")
        wre.save_snapshot("s2")
        snaps = wre.get_snapshots()
        assert len(snaps) == 2
        assert snaps[0]["id"] != snaps[1]["id"]


def test_workspace_recovery_get_snapshot_by_id():
    from executive.workspace_recovery import WorkspaceRecoveryEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        wre = WorkspaceRecoveryEngine(data_dir=Path(tmpdir))
        wre.save_snapshot("s1")
        snap = wre.get_snapshots()[0]
        found = wre.get_snapshot(snap["id"])
        assert found is not None
        assert found["label"] == "s1"
        assert wre.get_snapshot("nonexistent") is None


def test_workspace_recovery_restore_nonexistent():
    from executive.workspace_recovery import WorkspaceRecoveryEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        wre = WorkspaceRecoveryEngine(data_dir=Path(tmpdir))
        result = wre.restore_snapshot("nonexistent")
        assert result["success"] is False


def test_workspace_recovery_latest():
    from executive.workspace_recovery import WorkspaceRecoveryEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        wre = WorkspaceRecoveryEngine(data_dir=Path(tmpdir))
        assert wre.get_latest_snapshot() is None
        wre.save_snapshot("latest_test")
        assert wre.get_latest_snapshot()["label"] == "latest_test"


def test_workspace_recovery_persistence():
    from executive.workspace_recovery import WorkspaceRecoveryEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        wre1 = WorkspaceRecoveryEngine(data_dir=Path(tmpdir))
        wre1.save_snapshot("persist")
        wre2 = WorkspaceRecoveryEngine(data_dir=Path(tmpdir))
        assert wre2.get_status()["total_snapshots"] == 1


def test_workspace_recovery_detect_current():
    from executive.workspace_recovery import WorkspaceRecoveryEngine
    with tempfile.TemporaryDirectory() as tmpdir:
        wre = WorkspaceRecoveryEngine(data_dir=Path(tmpdir))
        ws = wre.detect_current_workspace()
        assert "projects" in ws
        assert "files" in ws
        assert isinstance(ws["projects"], list)


# ------------------------------------------------------------------ #
# SemesterPlanner Tests
# ------------------------------------------------------------------ #

def test_semester_planner_init():
    from executive.semester_planner import SemesterPlanner
    with tempfile.TemporaryDirectory() as tmpdir:
        sp = SemesterPlanner(data_dir=Path(tmpdir))
        assert sp.get_status()["total_plans"] == 0


def test_semester_planner_generate_timeline_no_college():
    from executive.semester_planner import SemesterPlanner
    with tempfile.TemporaryDirectory() as tmpdir:
        sp = SemesterPlanner(data_dir=Path(tmpdir))
        result = sp.generate_timeline("test", date.today(), date.today() + timedelta(days=30))
        assert "error" in result


def test_semester_planner_generate_timeline_with_college():
    from executive.semester_planner import SemesterPlanner
    from executive.college_mode import CollegeMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        cm.add_assignment("CS301", "HW1", due_date=(date.today() + timedelta(days=7)).isoformat())
        cm.add_exam("CS301", "Midterm", date_str=(date.today() + timedelta(days=30)).isoformat())
        sp = SemesterPlanner(data_dir=Path(tmpdir))
        sp.wire_college_mode(cm)
        t = sp.generate_timeline("Spring", date.today(), date.today() + timedelta(days=90))
        assert t["semester_name"] == "Spring"
        assert t["total_events"] >= 2


def test_semester_planner_forecast_workload():
    from executive.semester_planner import SemesterPlanner
    from executive.college_mode import CollegeMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        for i in range(5):
            cm.add_assignment("CS301", f"HW{i}", due_date=(date.today() + timedelta(days=i * 7)).isoformat())
        sp = SemesterPlanner(data_dir=Path(tmpdir))
        sp.wire_college_mode(cm)
        forecast = sp.forecast_workload("Spring", date.today(), date.today() + timedelta(days=90))
        assert len(forecast) >= 1
        assert "load" in forecast[0]
        assert "week" in forecast[0]


def test_semester_planner_weekly_plan():
    from executive.semester_planner import SemesterPlanner
    from executive.college_mode import CollegeMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        cm.add_assignment("CS301", "Weekly HW", due_date=(date.today() + timedelta(days=3)).isoformat())
        sp = SemesterPlanner(data_dir=Path(tmpdir))
        sp.wire_college_mode(cm)
        plan = sp.generate_weekly_plan("Spring", date.today())
        assert plan["semester_name"] == "Spring"
        assert len(plan["focus_areas"]) >= 1


def test_semester_planner_persistence():
    from executive.semester_planner import SemesterPlanner
    from executive.college_mode import CollegeMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CollegeMode(data_dir=Path(tmpdir))
        cm.add_course("CS301")
        cm.add_exam("CS301", "Final", date_str=(date.today() + timedelta(days=60)).isoformat())
        sp1 = SemesterPlanner(data_dir=Path(tmpdir))
        sp1.wire_college_mode(cm)
        sp1.generate_timeline("Spring", date.today(), date.today() + timedelta(days=90))
        sp2 = SemesterPlanner(data_dir=Path(tmpdir))
        assert len(sp2.get_plans()) == 1


# ------------------------------------------------------------------ #
# ResearchAssistant Tests
# ------------------------------------------------------------------ #

def test_research_assistant_init():
    from executive.research_assistant import ResearchAssistant
    with tempfile.TemporaryDirectory() as tmpdir:
        ra = ResearchAssistant(data_dir=Path(tmpdir))
        assert ra.get_status()["topics"] == 0


def test_research_assistant_add_topic():
    from executive.research_assistant import ResearchAssistant
    with tempfile.TemporaryDirectory() as tmpdir:
        ra = ResearchAssistant(data_dir=Path(tmpdir))
        t = ra.add_topic("Machine Learning", "ML fundamentals")
        assert t["name"] == "Machine Learning"
        assert len(ra.get_topics()) == 1


def test_research_assistant_remove_topic():
    from executive.research_assistant import ResearchAssistant
    with tempfile.TemporaryDirectory() as tmpdir:
        ra = ResearchAssistant(data_dir=Path(tmpdir))
        t = ra.add_topic("ML")
        assert ra.remove_topic(t["id"]) is True
        assert ra.remove_topic("nonexistent") is False
        assert len(ra.get_topics()) == 0


def test_research_assistant_store_paper():
    from executive.research_assistant import ResearchAssistant
    with tempfile.TemporaryDirectory() as tmpdir:
        ra = ResearchAssistant(data_dir=Path(tmpdir))
        p = ra.store_paper("Attention Is All You Need", "Vaswani et al.", "2017",
                           summary="Transformer architecture paper")
        assert p["title"] == "Attention Is All You Need"
        assert p["cit_key"] == "Vaswani2017"
        assert len(ra.get_papers()) == 1


def test_research_assistant_papers_by_topic():
    from executive.research_assistant import ResearchAssistant
    with tempfile.TemporaryDirectory() as tmpdir:
        ra = ResearchAssistant(data_dir=Path(tmpdir))
        t = ra.add_topic("NLP")
        ra.store_paper("Paper 1", topic_id=t["id"])
        ra.store_paper("Paper 2", topic_id=t["id"])
        ra.store_paper("Paper 3")
        assert len(ra.get_papers(topic_id=t["id"])) == 2


def test_research_assistant_citations():
    from executive.research_assistant import ResearchAssistant
    with tempfile.TemporaryDirectory() as tmpdir:
        ra = ResearchAssistant(data_dir=Path(tmpdir))
        ra.store_paper("Paper A", "Smith, J.", "2020", url="https://example.com")
        ra.store_paper("Paper B", "Doe, Jane", "2021")
        cits = ra.generate_citations(style="apa")
        assert len(cits) == 2
        assert "Smith" in cits[0]
        assert "2020" in cits[0]
        cits_mla = ra.generate_citations(style="mla")
        assert len(cits_mla) == 2


def test_research_assistant_literature_review():
    from executive.research_assistant import ResearchAssistant
    with tempfile.TemporaryDirectory() as tmpdir:
        ra = ResearchAssistant(data_dir=Path(tmpdir))
        t = ra.add_topic("AI")
        ra.store_paper("Paper 1", "Author A", "2020", summary="First paper", topic_id=t["id"])
        review = ra.generate_literature_review(topic_id=t["id"])
        assert "Literature Review: AI" in review
        assert "Paper 1" in review
        assert "Author A" in review

        empty_review = ra.generate_literature_review(topic_id="nonexistent")
        assert "No papers available" in empty_review


def test_research_assistant_generate_notes():
    from executive.research_assistant import ResearchAssistant
    with tempfile.TemporaryDirectory() as tmpdir:
        ra = ResearchAssistant(data_dir=Path(tmpdir))
        p = ra.store_paper("Test Paper", summary="Important research")
        notes = ra.generate_notes(p["id"])
        assert "Test Paper" in notes
        assert "Important research" in notes
        assert ra.generate_notes("nonexistent") == "Paper not found."


def test_research_assistant_persistence():
    from executive.research_assistant import ResearchAssistant
    with tempfile.TemporaryDirectory() as tmpdir:
        ra1 = ResearchAssistant(data_dir=Path(tmpdir))
        ra1.add_topic("Physics")
        ra1.store_paper("Paper 1", topic_id=ra1.get_topics()[0]["id"])
        ra2 = ResearchAssistant(data_dir=Path(tmpdir))
        assert ra2.get_status()["topics"] == 1
        assert ra2.get_status()["papers"] == 1


# ------------------------------------------------------------------ #
# EngineeringCopilot Tests
# ------------------------------------------------------------------ #

def test_engineering_copilot_init():
    from executive.engineering_copilot import EngineeringCopilot
    with tempfile.TemporaryDirectory() as tmpdir:
        ec = EngineeringCopilot(data_dir=Path(tmpdir))
        assert ec.get_status()["total_reports"] == 0


def test_engineering_copilot_analyze_nonexistent():
    from executive.engineering_copilot import EngineeringCopilot
    with tempfile.TemporaryDirectory() as tmpdir:
        ec = EngineeringCopilot(data_dir=Path(tmpdir))
        result = ec.analyze_project("C:\\nonexistent_path_xyz")
        assert "error" in result


def test_engineering_copilot_analyze_project():
    from executive.engineering_copilot import EngineeringCopilot
    with tempfile.TemporaryDirectory() as tmpdir:
        proj = Path(tmpdir) / "my_project"
        proj.mkdir()
        (proj / "main.py").write_text(
            "import os\n\ndef hello():\n    print('hello')\n"
        )
        (proj / "utils.py").write_text(
            "def util_func():\n    pass\n" * 100
        )
        ec = EngineeringCopilot(data_dir=Path(tmpdir))
        report = ec.analyze_project(str(proj))
        assert report["project_name"] == "my_project"
        assert report["file_count"] == 2
        assert ".py" in report["languages"]


def test_engineering_copilot_detect_technical_debt():
    from executive.engineering_copilot import EngineeringCopilot
    with tempfile.TemporaryDirectory() as tmpdir:
        proj = Path(tmpdir) / "debt_project"
        proj.mkdir()
        (proj / "messy.py").write_text(
            "# TODO: fix this later\n" +
            "# FIXME: urgent bug\n" +
            "def long_function():\n" +
            "    pass\n" * 85
        )
        ec = EngineeringCopilot(data_dir=Path(tmpdir))
        debt = ec.detect_technical_debt(str(proj))
        types = {d["type"] for d in debt}
        assert "todo" in types
        assert "long_function" in types


def test_engineering_copilot_suggest_refactoring():
    from executive.engineering_copilot import EngineeringCopilot
    with tempfile.TemporaryDirectory() as tmpdir:
        ec = EngineeringCopilot(data_dir=Path(tmpdir))
        debt = [
            {"type": "long_file", "severity": "medium"},
            {"type": "long_function", "severity": "medium"},
            {"type": "todo", "severity": "low"},
            {"type": "todo", "severity": "low"},
            {"type": "todo", "severity": "low"},
            {"type": "todo", "severity": "low"},
            {"type": "todo", "severity": "low"},
        ]
        suggestions = ec.suggest_refactoring("/fake/path", debt)
        types = {s["type"] for s in suggestions}
        assert "split_files" in types
        assert "extract_methods" in types
        assert "resolve_todos" in types


def test_engineering_copilot_persistence():
    from executive.engineering_copilot import EngineeringCopilot
    with tempfile.TemporaryDirectory() as tmpdir:
        ec1 = EngineeringCopilot(data_dir=Path(tmpdir))
        proj = Path(tmpdir) / "p"
        proj.mkdir()
        (proj / "a.py").write_text("x = 1\n")
        ec1.analyze_project(str(proj))
        ec2 = EngineeringCopilot(data_dir=Path(tmpdir))
        assert ec2.get_status()["total_reports"] == 1


def test_engineering_copilot_latest_report():
    from executive.engineering_copilot import EngineeringCopilot
    with tempfile.TemporaryDirectory() as tmpdir:
        ec = EngineeringCopilot(data_dir=Path(tmpdir))
        assert ec.get_latest_report() is None
        proj = Path(tmpdir) / "p"
        proj.mkdir()
        (proj / "a.py").write_text("x = 1\n")
        ec.analyze_project(str(proj))
        assert ec.get_latest_report() is not None


# ------------------------------------------------------------------ #
# LifeAreaManager Tests
# ------------------------------------------------------------------ #

def test_life_area_manager_init_defaults():
    from executive.life_areas import LifeAreaManager
    with tempfile.TemporaryDirectory() as tmpdir:
        la = LifeAreaManager(data_dir=Path(tmpdir))
        areas = la.get_areas()
        names = [a["name"] for a in areas]
        assert "Education" in names
        assert "Career" in names
        assert "Health" in names
        assert len(areas) == 6


def test_life_area_add_remove():
    from executive.life_areas import LifeAreaManager
    with tempfile.TemporaryDirectory() as tmpdir:
        la = LifeAreaManager(data_dir=Path(tmpdir))
        a = la.add_area("Hobbies")
        assert la.get_area(a["id"])["name"] == "Hobbies"
        assert la.remove_area(a["id"]) is True
        assert la.remove_area("nonexistent") is False


def test_life_area_get_by_name():
    from executive.life_areas import LifeAreaManager
    with tempfile.TemporaryDirectory() as tmpdir:
        la = LifeAreaManager(data_dir=Path(tmpdir))
        assert la.get_area_by_name("education")["name"] == "Education"
        assert la.get_area_by_name("Nonexistent") is None


def test_life_area_associations():
    from executive.life_areas import LifeAreaManager
    with tempfile.TemporaryDirectory() as tmpdir:
        la = LifeAreaManager(data_dir=Path(tmpdir))
        edu = la.get_area_by_name("Education")
        assert la.associate_goal(edu["id"], "goal_1") is True
        assert la.associate_goal(edu["id"], "goal_1") is True  # dedup is fine
        assert la.associate_task(edu["id"], "task_1") is True
        assert la.associate_recommendation(edu["id"], "rec_1") is True
        assert la.associate_goal("nonexistent", "g") is False
        updated = la.get_area(edu["id"])
        assert "goal_1" in updated["goal_ids"]
        assert "task_1" in updated["task_ids"]


def test_life_area_balance_report():
    from executive.life_areas import LifeAreaManager
    with tempfile.TemporaryDirectory() as tmpdir:
        la = LifeAreaManager(data_dir=Path(tmpdir))
        edu = la.get_area_by_name("Education")
        car = la.get_area_by_name("Career")
        la.associate_goal(edu["id"], "g1")
        la.associate_goal(edu["id"], "g2")
        la.associate_goal(edu["id"], "g3")
        la.associate_goal(car["id"], "g4")
        report = la.get_balance_report()
        assert report["total_goals"] == 4
        assert report["most_focused"] == "Education"
        neglected = set(report["neglected_areas"])
        assert "Health" in neglected
        assert "Finances" in neglected


def test_life_area_suggest_area():
    from executive.life_areas import LifeAreaManager
    with tempfile.TemporaryDirectory() as tmpdir:
        la = LifeAreaManager(data_dir=Path(tmpdir))
        assert la.suggest_area_for_goal("Study for exam") == "Education"
        assert la.suggest_area_for_goal("Build a mobile app") == "Projects"
        assert la.suggest_area_for_goal("Go to the gym") == "Health"
        assert la.suggest_area_for_goal("Save for retirement") == "Finances"
        assert la.suggest_area_for_goal("Random unknown thing") == "Projects"


def test_life_area_persistence():
    from executive.life_areas import LifeAreaManager
    with tempfile.TemporaryDirectory() as tmpdir:
        la1 = LifeAreaManager(data_dir=Path(tmpdir))
        a = la1.add_area("Custom")
        la1.associate_goal(a["id"], "g1")
        la2 = LifeAreaManager(data_dir=Path(tmpdir))
        assert len(la2.get_areas()) == 7  # 6 default + 1 custom
        assert la2.get_area(a["id"]) is not None


# ------------------------------------------------------------------ #
# CompanionMode Tests
# ------------------------------------------------------------------ #

def test_companion_mode_init():
    from executive.companion_mode import CompanionMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CompanionMode(data_dir=Path(tmpdir))
        assert cm.get_status()["total_observations"] == 0


def test_companion_mode_observe():
    from executive.companion_mode import CompanionMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CompanionMode(data_dir=Path(tmpdir))
        obs = cm.observe()
        assert obs["type"] == "context_snapshot"
        assert cm.get_status()["total_observations"] == 1


def test_companion_mode_get_recent():
    from executive.companion_mode import CompanionMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CompanionMode(data_dir=Path(tmpdir))
        assert len(cm.get_recent_observations()) == 0
        cm.observe()
        cm.observe()
        assert len(cm.get_recent_observations(limit=1)) == 1
        assert len(cm.get_recent_observations()) == 2


def test_companion_mode_record_event():
    from executive.companion_mode import CompanionMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CompanionMode(data_dir=Path(tmpdir))
        cm.record_event("test_event", {"key": "value"})
        assert cm.get_status()["total_observations"] == 1
        recent = cm.get_recent_observations()
        assert recent[0]["type"] == "test_event"


def test_companion_mode_context_summary():
    from executive.companion_mode import CompanionMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CompanionMode(data_dir=Path(tmpdir))
        summary = cm.get_context_summary()
        assert "No observations yet" in summary
        cm.observe()
        summary = cm.get_context_summary()
        assert "Companion Context Summary" in summary


def test_companion_mode_passive_suggestions():
    from executive.companion_mode import CompanionMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm = CompanionMode(data_dir=Path(tmpdir))
        suggestions = cm.generate_passive_suggestions()
        assert isinstance(suggestions, list)


def test_companion_mode_persistence():
    from executive.companion_mode import CompanionMode
    with tempfile.TemporaryDirectory() as tmpdir:
        cm1 = CompanionMode(data_dir=Path(tmpdir))
        cm1.observe()
        cm1.record_event("custom")
        cm2 = CompanionMode(data_dir=Path(tmpdir))
        assert cm2.get_status()["total_observations"] == 2


# ------------------------------------------------------------------ #
# Full Integration Test
# ------------------------------------------------------------------ #

def test_full_executive_phase3_integration():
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
        ea.workspace_recovery = ea.workspace_recovery.__class__(data_dir=Path(tmpdir))
        ea.semester_planner = ea.semester_planner.__class__(data_dir=Path(tmpdir))
        ea.research_assistant = ea.research_assistant.__class__(data_dir=Path(tmpdir))
        ea.engineering_copilot = ea.engineering_copilot.__class__(data_dir=Path(tmpdir))
        ea.life_areas = ea.life_areas.__class__(data_dir=Path(tmpdir))
        ea.companion_mode = ea.companion_mode.__class__(data_dir=Path(tmpdir))
        ea._wire_engines()

        ea.goal_engine.add_goal("Get an A", category="academic", priority=5)
        ea.college_mode.add_course("CS301")
        today = datetime.date.today()
        ea.college_mode.add_assignment("CS301", "Project", due_date=(today + timedelta(days=7)).isoformat())
        ea.college_mode.add_exam("CS301", "Final", date_str=(today + timedelta(days=30)).isoformat(), topics=["ML"])

        ea.workspace_recovery.save_snapshot("test")
        ea.semester_planner.wire_college_mode(ea.college_mode)
        ea.semester_planner.generate_timeline("Spring", today, today + timedelta(days=90))
        ea.research_assistant.add_topic("AI")
        ea.life_areas.associate_goal(
            ea.life_areas.get_area_by_name("Education")["id"],
            ea.goal_engine.get_active_goals()[0].id,
        )
        ea.companion_mode.observe()

        proj = Path(tmpdir) / "testproj"
        proj.mkdir()
        (proj / "main.py").write_text("x = 1\n")
        ea.engineering_copilot.analyze_project(str(proj))

        dashboard = ea.get_dashboard_data()
        for key in ("workspace", "semester", "research", "engineering", "life_areas", "companion"):
            assert key in dashboard, f"Missing dashboard key: {key}"

        status = ea.get_status()
        for key in ("workspace", "semester", "research_assistant", "engineering", "life_areas", "companion"):
            assert key in status, f"Missing status key: {key}"

        assert status["workspace"]["total_snapshots"] >= 1
        assert status["research_assistant"]["papers"] >= 0
        assert status["engineering"]["total_reports"] >= 1

        agenda = ea.generate_daily_agenda()
        assert "Workspace snapshots" in agenda
        assert "Education" in agenda or "Neglected" in agenda


# ------------------------------------------------------------------ #
# Run
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    tests = [
        # Workspace Recovery
        test_workspace_recovery_init,
        test_workspace_recovery_save_snapshot,
        test_workspace_recovery_get_snapshots,
        test_workspace_recovery_get_snapshot_by_id,
        test_workspace_recovery_restore_nonexistent,
        test_workspace_recovery_latest,
        test_workspace_recovery_persistence,
        test_workspace_recovery_detect_current,
        # Semester Planner
        test_semester_planner_init,
        test_semester_planner_generate_timeline_no_college,
        test_semester_planner_generate_timeline_with_college,
        test_semester_planner_forecast_workload,
        test_semester_planner_weekly_plan,
        test_semester_planner_persistence,
        # Research Assistant
        test_research_assistant_init,
        test_research_assistant_add_topic,
        test_research_assistant_remove_topic,
        test_research_assistant_store_paper,
        test_research_assistant_papers_by_topic,
        test_research_assistant_citations,
        test_research_assistant_literature_review,
        test_research_assistant_generate_notes,
        test_research_assistant_persistence,
        # Engineering Copilot
        test_engineering_copilot_init,
        test_engineering_copilot_analyze_nonexistent,
        test_engineering_copilot_analyze_project,
        test_engineering_copilot_detect_technical_debt,
        test_engineering_copilot_suggest_refactoring,
        test_engineering_copilot_persistence,
        test_engineering_copilot_latest_report,
        # Life Area Manager
        test_life_area_manager_init_defaults,
        test_life_area_add_remove,
        test_life_area_get_by_name,
        test_life_area_associations,
        test_life_area_balance_report,
        test_life_area_suggest_area,
        test_life_area_persistence,
        # Companion Mode
        test_companion_mode_init,
        test_companion_mode_observe,
        test_companion_mode_get_recent,
        test_companion_mode_record_event,
        test_companion_mode_context_summary,
        test_companion_mode_passive_suggestions,
        test_companion_mode_persistence,
        # Integration
        test_full_executive_phase3_integration,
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
