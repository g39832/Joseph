"""
tests/test_executive_phase4.py
-------------------------------
Tests for Executive System Phase 4:
AcademicIntelligence, KnowledgeVault, ContinuousLearningAgent,
CoursePreparation, LearningIngestion, and full integration.
"""

import json
import os
import sys
import tempfile
from datetime import date, timedelta, datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ------------------------------------------------------------------ #
# AcademicIntelligence Tests
# ------------------------------------------------------------------ #

def test_academic_intelligence_init():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        assert ai.get_status()["courses_registered"] == 0


def test_academic_intelligence_degree_profile():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        ai.set_degree_profile("Computer Engineering", "UofL")
        profile = ai.get_degree_profile()
        assert profile["degree"] == "Computer Engineering"
        assert profile["institution"] == "UofL"


def test_academic_intelligence_register_course():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        result = ai.register_course("data_structures", status="in_progress")
        assert result["name"] == "Data Structures"
        assert result["code"] == "CS 300"
        assert result["status"] == "in_progress"


def test_academic_intelligence_unknown_course():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        result = ai.register_course("nonexistent")
        assert "error" in result


def test_academic_intelligence_get_registered():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        ai.register_course("data_structures")
        ai.register_course("algorithms")
        courses = ai.get_registered_courses()
        assert len(courses) == 2


def test_academic_intelligence_filter_by_status():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        ai.register_course("data_structures", status="completed")
        ai.register_course("algorithms", status="planned")
        completed = ai.get_registered_courses(status="completed")
        assert len(completed) == 1
        assert completed[0]["key"] == "data_structures"


def test_academic_intelligence_course_overview():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        overview = ai.course_overview("data_structures")
        assert overview["name"] == "Data Structures"
        assert overview["code"] == "CS 300"
        assert len(overview["topics"]) > 0
        assert ai.course_overview("nonexistent").get("error")


def test_academic_intelligence_topic_map():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        ai.register_course("algorithms")
        tmap = ai.topic_map("algorithms")
        assert len(tmap) > 0
        assert tmap[0]["skill_level"] == 0
        assert ai.topic_map("nonexistent") == []


def test_academic_intelligence_missing_prerequisites():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        missing = ai.missing_prerequisites("operating_systems")
        assert len(missing) > 0  # needs data_structures and computer_architecture
        ai.register_course("data_structures", status="completed")
        ai.register_course("computer_architecture", status="completed")
        missing2 = ai.missing_prerequisites("operating_systems")
        assert len(missing2) == 0
        assert ai.missing_prerequisites("nonexistent") == ["Unknown course"]


def test_academic_intelligence_skill_level():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        ai.register_course("data_structures")
        assert ai.set_skill_level("linked_lists", 3) is True
        assert ai.set_skill_level("nonexistent", 3) is False
        overview = ai.course_overview("data_structures")
        linked_list_topic = next(t for t in overview["topics"] if t["id"] == "linked_lists")
        assert linked_list_topic["skill_level"] == 3


def test_academic_intelligence_add_topic():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        ai.register_course("data_structures")
        result = ai.add_topic("data_structures", "new_topic", "New Topic", ["c1", "c2"])
        assert result["name"] == "New Topic"
        assert ai.add_topic("nonexistent", "t", "T").get("error")


def test_academic_intelligence_curriculum_progress():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        progress = ai.get_curriculum_progress()
        assert progress["total_courses"] > 0
        assert progress["registered"] == 0
        ai.register_course("programming_fundamentals", status="completed")
        ai.register_course("data_structures", status="in_progress")
        progress = ai.get_curriculum_progress()
        assert progress["registered"] == 2
        assert progress["completed"] == 1


def test_academic_intelligence_persistence():
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai1 = AcademicIntelligence(data_dir=Path(tmpdir))
        ai1.set_degree_profile("CS", "UofL")
        ai1.register_course("algorithms", status="planned")
        ai1.set_skill_level("complexity_analysis", 2)
        ai2 = AcademicIntelligence(data_dir=Path(tmpdir))
        assert ai2.get_degree_profile()["degree"] == "CS"
        assert len(ai2.get_registered_courses()) == 1
        assert ai2.course_overview("algorithms")["topics"][0]["skill_level"] == 2


# ------------------------------------------------------------------ #
# KnowledgeVault Tests
# ------------------------------------------------------------------ #

def test_knowledge_vault_init():
    from executive.knowledge_vault import KnowledgeVault
    with tempfile.TemporaryDirectory() as tmpdir:
        vault_dir = Path(tmpdir) / "kv"
        kv = KnowledgeVault(vault_dir=vault_dir)
        topics = kv.get_all_topics()
        assert len(topics) > 0


def test_knowledge_vault_write_read_summary():
    from executive.knowledge_vault import KnowledgeVault
    with tempfile.TemporaryDirectory() as tmpdir:
        vault_dir = Path(tmpdir) / "kv"
        kv = KnowledgeVault(vault_dir=vault_dir)
        kv.write_summary("computer_science", "data_structures", "linked_lists",
                         "# Linked Lists\nCustom content")
        content = kv.read_summary("computer_science", "data_structures", "linked_lists")
        assert "Linked Lists" in content
        assert "Custom content" in content


def test_knowledge_vault_key_concepts():
    from executive.knowledge_vault import KnowledgeVault
    with tempfile.TemporaryDirectory() as tmpdir:
        kv = KnowledgeVault(vault_dir=Path(tmpdir) / "kv")
        kv.write_key_concepts("cs", "ds", "trees", ["Binary trees", "BST"])
        path = Path(tmpdir) / "kv" / "cs" / "ds" / "trees" / "key_concepts.md"
        assert path.exists()
        content = path.read_text(encoding="utf-8")
        assert "Binary trees" in content


def test_knowledge_vault_flashcards():
    from executive.knowledge_vault import KnowledgeVault
    with tempfile.TemporaryDirectory() as tmpdir:
        kv = KnowledgeVault(vault_dir=Path(tmpdir) / "kv")
        kv.write_flashcards("cs", "ds", "arrays", [
            {"q": "What is an array?", "a": "Contiguous memory"},
        ])
        kv.write_flashcards("cs", "ds", "arrays", [
            {"q": "What is an array?", "a": "Contiguous memory"},  # dup
            {"q": "What is indexing?", "a": "O(1) access"},
        ])
        fpath = Path(tmpdir) / "kv" / "cs" / "ds" / "arrays" / "flashcards.json"
        cards = json.loads(fpath.read_text(encoding="utf-8"))
        assert len(cards) == 2  # no dup


def test_knowledge_vault_practice_questions():
    from executive.knowledge_vault import KnowledgeVault
    with tempfile.TemporaryDirectory() as tmpdir:
        kv = KnowledgeVault(vault_dir=Path(tmpdir) / "kv")
        kv.write_practice_questions("math", "calc", "limits",
                                    ["What is a limit?", "Evaluate lim x->0 sin(x)/x"])
        path = Path(tmpdir) / "kv" / "math" / "calc" / "limits" / "practice_questions.md"
        assert path.exists()


def test_knowledge_vault_common_mistakes():
    from executive.knowledge_vault import KnowledgeVault
    with tempfile.TemporaryDirectory() as tmpdir:
        kv = KnowledgeVault(vault_dir=Path(tmpdir) / "kv")
        kv.write_common_mistakes("cs", "os", "processes",
                                 ["Threads share address space"])
        path = Path(tmpdir) / "kv" / "cs" / "os" / "processes" / "common_mistakes.md"
        assert path.exists()


def test_knowledge_vault_search():
    from executive.knowledge_vault import KnowledgeVault
    with tempfile.TemporaryDirectory() as tmpdir:
        kv = KnowledgeVault(vault_dir=Path(tmpdir) / "kv")
        kv.write_summary("cs", "ds", "arrays", "Arrays are contiguous memory blocks")
        results = kv.search("contiguous")
        assert len(results) >= 1
        assert any("arrays" in r["topic"] for r in results)


def test_knowledge_vault_statistics():
    from executive.knowledge_vault import KnowledgeVault
    with tempfile.TemporaryDirectory() as tmpdir:
        kv = KnowledgeVault(vault_dir=Path(tmpdir) / "kv")
        stats = kv.get_statistics()
        assert stats["total_topics"] > 0
        assert stats["categories"] > 0


# ------------------------------------------------------------------ #
# ContinuousLearningAgent Tests
# ------------------------------------------------------------------ #

def test_continuous_learning_init():
    from executive.continuous_learning_agent import ContinuousLearningAgent
    with tempfile.TemporaryDirectory() as tmpdir:
        cl = ContinuousLearningAgent(data_dir=Path(tmpdir))
        assert cl.get_status()["cycles_completed"] == 0


def test_continuous_learning_should_run():
    from executive.continuous_learning_agent import ContinuousLearningAgent
    with tempfile.TemporaryDirectory() as tmpdir:
        cl = ContinuousLearningAgent(data_dir=Path(tmpdir))
        assert cl.should_run() is True


def test_continuous_learning_run_no_wire():
    from executive.continuous_learning_agent import ContinuousLearningAgent
    with tempfile.TemporaryDirectory() as tmpdir:
        cl = ContinuousLearningAgent(data_dir=Path(tmpdir))
        result = cl.run_cycle()
        assert "error" in result


def test_continuous_learning_run_cycle():
    from executive.continuous_learning_agent import ContinuousLearningAgent
    from executive.academic_intelligence import AcademicIntelligence
    from executive.knowledge_vault import KnowledgeVault
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        ai.register_course("data_structures", status="in_progress")
        kv = KnowledgeVault(vault_dir=Path(tmpdir) / "kv")
        cl = ContinuousLearningAgent(data_dir=Path(tmpdir))
        cl.wire(academic_intelligence=ai, knowledge_vault=kv)
        result = cl.run_cycle()
        assert result["topics_generated"] > 0
        assert cl.get_status()["cycles_completed"] == 1


def test_continuous_learning_persistence():
    from executive.continuous_learning_agent import ContinuousLearningAgent
    from executive.academic_intelligence import AcademicIntelligence
    from executive.knowledge_vault import KnowledgeVault
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        ai.register_course("data_structures")
        kv = KnowledgeVault(vault_dir=Path(tmpdir) / "kv")
        cl1 = ContinuousLearningAgent(data_dir=Path(tmpdir))
        cl1.wire(academic_intelligence=ai, knowledge_vault=kv)
        cl1.run_cycle()
        cl2 = ContinuousLearningAgent(data_dir=Path(tmpdir))
        assert cl2.get_status()["cycles_completed"] == 1


# ------------------------------------------------------------------ #
# CoursePreparation Tests
# ------------------------------------------------------------------ #

def test_course_preparation_init():
    from executive.course_preparation import CoursePreparation
    with tempfile.TemporaryDirectory() as tmpdir:
        cp = CoursePreparation(data_dir=Path(tmpdir))
        assert cp.get_status()["preparations_generated"] == 0


def test_course_preparation_known_course():
    from executive.course_preparation import CoursePreparation
    with tempfile.TemporaryDirectory() as tmpdir:
        cp = CoursePreparation(data_dir=Path(tmpdir))
        result = cp.prepare_course("computer_architecture")
        assert result["has_template"] is True
        assert "prerequisites" in result
        assert "key_topics" in result
        assert "study_sequence" in result
        assert len(result["key_topics"]) > 0


def test_course_preparation_unknown_course():
    from executive.course_preparation import CoursePreparation
    with tempfile.TemporaryDirectory() as tmpdir:
        cp = CoursePreparation(data_dir=Path(tmpdir))
        result = cp.prepare_course("unknown_course_xyz")
        assert result["has_template"] is False
        assert "key_topics" in result


def test_course_preparation_get_preparation():
    from executive.course_preparation import CoursePreparation
    with tempfile.TemporaryDirectory() as tmpdir:
        cp = CoursePreparation(data_dir=Path(tmpdir))
        assert cp.get_preparation("algorithms") is None
        cp.prepare_course("algorithms")
        assert cp.get_preparation("algorithms") is not None


def test_course_preparation_generate_if_needed():
    from executive.course_preparation import CoursePreparation
    with tempfile.TemporaryDirectory() as tmpdir:
        cp = CoursePreparation(data_dir=Path(tmpdir))
        result = cp.generate_if_needed("data_structures")
        assert result is not None
        result2 = cp.generate_if_needed("data_structures")
        assert result2["course_key"] == "data_structures"


def test_course_preparation_persistence():
    from executive.course_preparation import CoursePreparation
    with tempfile.TemporaryDirectory() as tmpdir:
        cp1 = CoursePreparation(data_dir=Path(tmpdir))
        cp1.prepare_course("operating_systems")
        cp2 = CoursePreparation(data_dir=Path(tmpdir))
        assert cp2.get_preparation("operating_systems") is not None


# ------------------------------------------------------------------ #
# LearningIngestion Tests
# ------------------------------------------------------------------ #

def test_learning_ingestion_init():
    from executive.learning_ingestion import LearningIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        li = LearningIngestion(data_dir=Path(tmpdir))
        assert li.get_status()["total_documents"] == 0


def test_learning_ingestion_file_not_found():
    from executive.learning_ingestion import LearningIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        li = LearningIngestion(data_dir=Path(tmpdir))
        result = li.ingest_file("C:\\nonexistent_file_xyz")
        assert "error" in result


def test_learning_ingestion_text_file():
    from executive.learning_ingestion import LearningIngestion
    from executive.academic_intelligence import AcademicIntelligence
    from executive.knowledge_vault import KnowledgeVault
    with tempfile.TemporaryDirectory() as tmpdir:
        fpath = Path(tmpdir) / "notes.txt"
        fpath.write_text("This is a study note about algorithms. "
                         "We discuss sorting algorithms like quicksort and mergesort. "
                         "Complexity analysis is crucial. What is Big-O notation?")
        li = LearningIngestion(data_dir=Path(tmpdir))
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        kv = KnowledgeVault(vault_dir=Path(tmpdir) / "kv")
        li.wire(academic_intelligence=ai, knowledge_vault=kv)
        result = li.ingest_file(str(fpath), course_key="algorithms", topic_id="sorting")
        assert "error" not in result
        assert result["word_count"] > 0
        assert "summary" in result
        assert "key_concepts" in result


def test_learning_ingestion_get_documents():
    from executive.learning_ingestion import LearningIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        fpath = Path(tmpdir) / "doc.txt"
        fpath.write_text("Test document content.")
        li = LearningIngestion(data_dir=Path(tmpdir))
        assert len(li.get_documents()) == 0
        li.ingest_file(str(fpath))
        assert len(li.get_documents()) == 1


def test_learning_ingestion_persistence():
    from executive.learning_ingestion import LearningIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        fpath = Path(tmpdir) / "doc.txt"
        fpath.write_text("Persistent document content.")
        li1 = LearningIngestion(data_dir=Path(tmpdir))
        li1.ingest_file(str(fpath))
        li2 = LearningIngestion(data_dir=Path(tmpdir))
        assert li2.get_status()["total_documents"] == 1


def test_learning_ingestion_multiple_files():
    from executive.learning_ingestion import LearningIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        li = LearningIngestion(data_dir=Path(tmpdir))
        for i in range(3):
            fpath = Path(tmpdir) / f"doc{i}.txt"
            fpath.write_text(f"Document {i} content.")
            li.ingest_file(str(fpath))
        assert len(li.get_recent_documents(2)) == 2
        assert len(li.get_documents()) == 3


# ------------------------------------------------------------------ #
# Full Integration Test
# ------------------------------------------------------------------ #

def test_full_executive_phase4_integration():
    from executive.executive_agent import ExecutiveAgent
    import datetime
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
        ea._wire_engines()

        ea.academic_intelligence.set_degree_profile()
        ea.academic_intelligence.register_course("programming_fundamentals", status="completed")
        ea.academic_intelligence.register_course("data_structures", status="in_progress")
        ea.academic_intelligence.register_course("discrete_math", status="completed")
        ea.academic_intelligence.register_course("algorithms", status="planned")
        ea.academic_intelligence.set_skill_level("linked_lists", 3)

        ea.course_preparation.prepare_course("data_structures")

        fpath = Path(tmpdir) / "lecture_notes.txt"
        fpath.write_text("This lecture covers linked list operations including "
                         "insertion, deletion, and traversal. What is the time "
                         "complexity of inserting at the head of a linked list? "
                         "Answer: O(1). The key insight is pointer manipulation.")
        ea.learning_ingestion.ingest_file(str(fpath), course_key="data_structures",
                                          topic_id="linked_lists")

        overview = ea.academic_intelligence.course_overview("data_structures")
        assert overview["name"] == "Data Structures"
        assert overview["status"] == "in_progress"
        linked_list = next(t for t in overview["topics"] if t["id"] == "linked_lists")
        assert linked_list["skill_level"] == 3

        missing = ea.academic_intelligence.missing_prerequisites("algorithms")
        assert len(missing) == 0  # prereqs satisfied

        status = ea.get_status()
        for key in ("academic", "continuous_learning", "course_preparation",
                    "learning_ingestion", "knowledge_vault"):
            assert key in status, f"Missing status key: {key}"

        dashboard = ea.get_dashboard_data()
        for key in ("academic", "continuous_learning", "course_preparation",
                    "learning_ingestion"):
            assert key in dashboard, f"Missing dashboard key: {key}"

        assert status["academic"]["courses_registered"] == 4
        assert status["course_preparation"]["preparations_generated"] == 1
        assert status["learning_ingestion"]["total_documents"] == 1


# ------------------------------------------------------------------ #
# Run
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    tests = [
        # Academic Intelligence
        test_academic_intelligence_init,
        test_academic_intelligence_degree_profile,
        test_academic_intelligence_register_course,
        test_academic_intelligence_unknown_course,
        test_academic_intelligence_get_registered,
        test_academic_intelligence_filter_by_status,
        test_academic_intelligence_course_overview,
        test_academic_intelligence_topic_map,
        test_academic_intelligence_missing_prerequisites,
        test_academic_intelligence_skill_level,
        test_academic_intelligence_add_topic,
        test_academic_intelligence_curriculum_progress,
        test_academic_intelligence_persistence,
        # Knowledge Vault
        test_knowledge_vault_init,
        test_knowledge_vault_write_read_summary,
        test_knowledge_vault_key_concepts,
        test_knowledge_vault_flashcards,
        test_knowledge_vault_practice_questions,
        test_knowledge_vault_common_mistakes,
        test_knowledge_vault_search,
        test_knowledge_vault_statistics,
        # Continuous Learning
        test_continuous_learning_init,
        test_continuous_learning_should_run,
        test_continuous_learning_run_no_wire,
        test_continuous_learning_run_cycle,
        test_continuous_learning_persistence,
        # Course Preparation
        test_course_preparation_init,
        test_course_preparation_known_course,
        test_course_preparation_unknown_course,
        test_course_preparation_get_preparation,
        test_course_preparation_generate_if_needed,
        test_course_preparation_persistence,
        # Learning Ingestion
        test_learning_ingestion_init,
        test_learning_ingestion_file_not_found,
        test_learning_ingestion_text_file,
        test_learning_ingestion_get_documents,
        test_learning_ingestion_persistence,
        test_learning_ingestion_multiple_files,
        # Integration
        test_full_executive_phase4_integration,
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
