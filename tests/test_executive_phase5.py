"""
tests/test_executive_phase5.py
-------------------------------
Tests for Executive System Phase 5:
KnowledgeGraph, WebCurriculumIntelligence, BackgroundResearchScheduler,
LectureMaterialIngestion, and full integration.
"""

import json
import os
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ------------------------------------------------------------------ #
# KnowledgeGraph Tests
# ------------------------------------------------------------------ #

def test_knowledge_graph_init():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        status = kg.get_status()
        assert status["total_nodes"] > 0
        assert status["total_edges"] > 0


def test_knowledge_graph_add_node():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        node = kg.add_node("test_concept", "Test Concept", domain="testing")
        assert node["id"] == "test_concept"
        assert node["name"] == "Test Concept"
        assert node["skill_level"] == 0
        dup = kg.add_node("test_concept", "Duplicate")
        assert dup["id"] == "test_concept"


def test_knowledge_graph_remove_node():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        kg.add_node("to_remove", "To Remove")
        assert kg.remove_node("to_remove") is True
        assert kg.remove_node("nonexistent") is False
        assert kg.get_node("to_remove") is None


def test_knowledge_graph_add_edge():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        kg.add_node("a", "A")
        kg.add_node("b", "B")
        assert kg.add_edge("a", "b", "prerequisite") is True
        assert kg.add_edge("a", "b", "prerequisite") is True  # duplicate = no-op
        assert kg.add_edge("nonexistent", "b") is False


def test_knowledge_graph_remove_edge():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        kg.add_node("a", "A")
        kg.add_node("b", "B")
        kg.add_edge("a", "b")
        assert kg.remove_edge("a", "b") is True
        assert kg.remove_edge("a", "b") is False


def test_knowledge_graph_update_skill_level():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        assert kg.update_skill_level("variables", 3) is True
        assert kg.get_node("variables")["skill_level"] == 3
        assert kg.update_skill_level("variables", 10) is True  # clamped to 5
        assert kg.get_node("variables")["skill_level"] == 5
        assert kg.update_skill_level("nonexistent", 3) is False


def test_knowledge_graph_get_node():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        node = kg.get_node("variables")
        assert node is not None
        assert node["name"] == "Variables & Data Types"
        assert kg.get_node("nonexistent") is None


def test_knowledge_graph_get_prerequisites():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        prereqs = kg.get_prerequisites("sorting")
        assert len(prereqs) > 0
        prereq_ids = [p["id"] for p in prereqs]
        assert "arrays" in prereq_ids or "functions" in prereq_ids
        assert kg.get_prerequisites("nonexistent") == []


def test_knowledge_graph_get_dependents():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        deps = kg.get_dependents("arrays")
        assert len(deps) > 0
        assert kg.get_dependents("nonexistent") == []


def test_knowledge_graph_get_learning_path():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        path = kg.get_learning_path("dynamic_programming")
        assert len(path) >= 2
        assert path[-1]["id"] == "dynamic_programming"
        assert kg.get_learning_path("nonexistent") == []


def test_knowledge_graph_search_nodes():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        results = kg.search_nodes("sort")
        assert len(results) >= 1
        assert results[0]["name"].lower().find("sort") >= 0


def test_knowledge_graph_get_nodes_by_domain():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        nodes = kg.get_nodes_by_domain("mathematics")
        assert len(nodes) >= 5
        assert kg.get_nodes_by_domain("nonexistent") == []


def test_knowledge_graph_persistence():
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg1 = KnowledgeGraph(data_dir=Path(tmpdir))
        kg1.add_node("custom", "Custom Node")
        kg1.update_skill_level("variables", 4)
        kg2 = KnowledgeGraph(data_dir=Path(tmpdir))
        assert kg2.get_node("custom") is not None
        assert kg2.get_node("variables")["skill_level"] == 4


# ------------------------------------------------------------------ #
# WebCurriculumIntelligence Tests
# ------------------------------------------------------------------ #

def test_web_curriculum_init():
    from executive.knowledge.web_curriculum import WebCurriculumIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        wc = WebCurriculumIntelligence(data_dir=Path(tmpdir))
        assert wc.get_status()["courses_with_metadata"] > 0


def test_web_curriculum_get_metadata():
    from executive.knowledge.web_curriculum import WebCurriculumIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        wc = WebCurriculumIntelligence(data_dir=Path(tmpdir))
        meta = wc.get_course_metadata("data_structures")
        assert meta["learning_objectives"] is not None
        assert len(meta["learning_objectives"]) > 0
        assert meta["estimated_hours"] == 150
        assert "error" in wc.get_course_metadata("nonexistent")


def test_web_curriculum_add_notes():
    from executive.knowledge.web_curriculum import WebCurriculumIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        wc = WebCurriculumIntelligence(data_dir=Path(tmpdir))
        assert wc.add_course_notes("algorithms", "Focus on dynamic programming") is True
        assert wc.add_course_notes("nonexistent", "nope") is False
        meta = wc.get_course_metadata("algorithms")
        assert "dynamic programming" in meta["notes"]


def test_web_curriculum_curriculum_summary():
    from executive.knowledge.web_curriculum import WebCurriculumIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        wc = WebCurriculumIntelligence(data_dir=Path(tmpdir))
        summary = wc.get_curriculum_summary()
        assert "cs" in summary
        assert "ce" in summary
        assert summary["cs"]["total_hours"] > 0


def test_web_curriculum_topic_recommendations():
    from executive.knowledge.web_curriculum import WebCurriculumIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        wc = WebCurriculumIntelligence(data_dir=Path(tmpdir))
        recs = wc.get_topic_recommendations("data_structures")
        assert len(recs) > 0
        assert recs[0]["topic"] is not None
        assert recs[0]["weight"] > 0
        assert wc.get_topic_recommendations("nonexistent") == []


def test_web_curriculum_wire():
    from executive.knowledge.web_curriculum import WebCurriculumIntelligence
    from executive.academic_intelligence import AcademicIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        ai = AcademicIntelligence(data_dir=Path(tmpdir))
        wc = WebCurriculumIntelligence(data_dir=Path(tmpdir))
        wc.wire(academic_intelligence=ai)
        assert wc.get_status()["academic_wired"] is True


def test_web_curriculum_persistence():
    from executive.knowledge.web_curriculum import WebCurriculumIntelligence
    with tempfile.TemporaryDirectory() as tmpdir:
        wc1 = WebCurriculumIntelligence(data_dir=Path(tmpdir))
        wc1.add_course_notes("operating_systems", "Focus on memory management")
        wc2 = WebCurriculumIntelligence(data_dir=Path(tmpdir))
        meta = wc2.get_course_metadata("operating_systems")
        assert "memory management" in meta["notes"]


# ------------------------------------------------------------------ #
# BackgroundResearchScheduler Tests
# ------------------------------------------------------------------ #

def test_research_scheduler_init():
    from executive.knowledge.research_scheduler import BackgroundResearchScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = BackgroundResearchScheduler(data_dir=Path(tmpdir))
        assert rs.get_status()["cycle_count"] == 0
        assert rs.get_status()["callbacks_registered"] == 0


def test_research_scheduler_should_run():
    from executive.knowledge.research_scheduler import BackgroundResearchScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = BackgroundResearchScheduler(data_dir=Path(tmpdir), min_interval_seconds=0)
        assert rs.should_run() is True


def test_research_scheduler_register_callback():
    from executive.knowledge.research_scheduler import BackgroundResearchScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = BackgroundResearchScheduler(data_dir=Path(tmpdir))
        def my_callback():
            return "done"
        rs.register_callback(my_callback)
        assert rs.get_status()["callbacks_registered"] == 1
        rs.unregister_callback(my_callback)
        assert rs.get_status()["callbacks_registered"] == 0


def test_research_scheduler_run_cycle():
    from executive.knowledge.research_scheduler import BackgroundResearchScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = BackgroundResearchScheduler(data_dir=Path(tmpdir), min_interval_seconds=0)
        results = []
        def cb1():
            results.append("cb1 done")
            return "ok"
        rs.register_callback(cb1)
        result = rs.run_cycle()
        assert result["executed"] is True
        assert len(results) == 1


def test_research_scheduler_rate_limit():
    from executive.knowledge.research_scheduler import BackgroundResearchScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = BackgroundResearchScheduler(data_dir=Path(tmpdir), min_interval_seconds=3600)
        rs.run_cycle()
        result = rs.run_cycle()
        assert result["executed"] is False
        assert "Rate limited" in result.get("reason", "")


def test_research_scheduler_callback_error():
    from executive.knowledge.research_scheduler import BackgroundResearchScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = BackgroundResearchScheduler(data_dir=Path(tmpdir), min_interval_seconds=0)
        def failing_cb():
            raise ValueError("test error")
        rs.register_callback(failing_cb)
        result = rs.run_cycle()
        assert result["executed"] is True
        assert result["results"][0]["success"] is False


def test_research_scheduler_start_stop():
    from executive.knowledge.research_scheduler import BackgroundResearchScheduler
    import time
    with tempfile.TemporaryDirectory() as tmpdir:
        rs = BackgroundResearchScheduler(data_dir=Path(tmpdir), min_interval_seconds=0)
        assert rs.get_status()["running"] is False
        rs.start_background(interval_seconds=1)
        assert rs.get_status()["running"] is True
        time.sleep(0.1)
        rs.stop_background()
        assert rs.get_status()["running"] is False


def test_research_scheduler_persistence():
    from executive.knowledge.research_scheduler import BackgroundResearchScheduler
    with tempfile.TemporaryDirectory() as tmpdir:
        rs1 = BackgroundResearchScheduler(data_dir=Path(tmpdir), min_interval_seconds=0)
        rs1.run_cycle()
        rs2 = BackgroundResearchScheduler(data_dir=Path(tmpdir), min_interval_seconds=0)
        assert rs2.get_status()["cycle_count"] == 1


# ------------------------------------------------------------------ #
# LectureMaterialIngestion Tests
# ------------------------------------------------------------------ #

def test_material_ingestion_init():
    from executive.knowledge.material_ingestion import LectureMaterialIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        mi = LectureMaterialIngestion(data_dir=Path(tmpdir))
        assert mi.get_status()["total_documents"] == 0


def test_material_ingestion_text_too_short():
    from executive.knowledge.material_ingestion import LectureMaterialIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        mi = LectureMaterialIngestion(data_dir=Path(tmpdir))
        result = mi.ingest_text("short")
        assert "error" in result


def test_material_ingestion_basic_text():
    from executive.knowledge.material_ingestion import LectureMaterialIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        mi = LectureMaterialIngestion(data_dir=Path(tmpdir))
        text = "Linked lists are a linear data structure where elements are stored in nodes. " \
               "Each node contains data and a pointer to the next node. " \
               "What is the time complexity of inserting at the head of a linked list? " \
               "What is a linked list used for? " \
               "Singly linked lists have one pointer per node. " \
               "Doubly linked lists have two pointers per node."
        result = mi.ingest_text(text, source="lecture", course_key="data_structures", topic_id="linked_lists")
        assert "error" not in result
        assert result["word_count"] > 0
        assert result["concepts_found"] > 0


def test_material_ingestion_duplicate_detection():
    from executive.knowledge.material_ingestion import LectureMaterialIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        mi = LectureMaterialIngestion(data_dir=Path(tmpdir))
        text = "This is unique text about binary search trees."
        result1 = mi.ingest_text(text, source="notes")
        result2 = mi.ingest_text(text, source="notes")
        assert "duplicate" in result2
        assert result2["existing_id"] == result1["id"]


def test_material_ingestion_get_documents():
    from executive.knowledge.material_ingestion import LectureMaterialIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        mi = LectureMaterialIngestion(data_dir=Path(tmpdir))
        assert len(mi.get_documents()) == 0
        mi.ingest_text("A linked list is a linear data structure.", source="test")
        assert len(mi.get_documents()) == 1


def test_material_ingestion_filter_by_course():
    from executive.knowledge.material_ingestion import LectureMaterialIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        mi = LectureMaterialIngestion(data_dir=Path(tmpdir))
        mi.ingest_text("Text about algorithms.", source="test", course_key="algorithms")
        mi.ingest_text("Text about data structures.", source="test", course_key="data_structures")
        assert len(mi.get_documents(course_key="algorithms")) == 1
        assert len(mi.get_documents()) == 2


def test_material_ingestion_remove_document():
    from executive.knowledge.material_ingestion import LectureMaterialIngestion
    with tempfile.TemporaryDirectory() as tmpdir:
        mi = LectureMaterialIngestion(data_dir=Path(tmpdir))
        result = mi.ingest_text("This is a sufficiently long text that will be stored and then removed from the system.", source="test")
        assert mi.remove_document(result["id"]) is True
        assert mi.remove_document("nonexistent") is False
        assert len(mi.get_documents()) == 0


def test_material_ingestion_recent_documents():
    from executive.knowledge.material_ingestion import LectureMaterialIngestion
    import time
    with tempfile.TemporaryDirectory() as tmpdir:
        mi = LectureMaterialIngestion(data_dir=Path(tmpdir))
        for i in range(5):
            mi.ingest_text(f"This is document number {i} with enough text to pass the minimum length check.", source="test")
            time.sleep(0.05)
        recent = mi.get_recent_documents(3)
        assert len(recent) == 3


def test_material_ingestion_integration_with_knowledge_graph():
    from executive.knowledge.material_ingestion import LectureMaterialIngestion
    from executive.knowledge.knowledge_graph import KnowledgeGraph
    with tempfile.TemporaryDirectory() as tmpdir:
        kg = KnowledgeGraph(data_dir=Path(tmpdir))
        mi = LectureMaterialIngestion(data_dir=Path(tmpdir))
        mi.wire(knowledge_graph=kg)
        text = "What is a binary tree? A binary tree is a tree data structure " \
               "in which each node has at most two children. " \
               "Binary Search Trees are a type of binary tree. " \
               "What is tree traversal?"
        mi.ingest_text(text, source="lecture", course_key="data_structures", topic_id="trees")
        node = kg.get_node("trees")
        assert node is not None


# ------------------------------------------------------------------ #
# Full Integration Test
# ------------------------------------------------------------------ #

def test_full_executive_phase5_integration():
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
        ea.research_scheduler = ea.research_scheduler.__class__(
            data_dir=Path(tmpdir), min_interval_seconds=0)
        ea.material_ingestion = ea.material_ingestion.__class__(data_dir=Path(tmpdir))
        ea._wire_engines()

        status = ea.get_status()
        for key in ("knowledge_graph", "web_curriculum", "research_scheduler", "material_ingestion"):
            assert key in status, f"Missing status key: {key}"

        dashboard = ea.get_dashboard_data()
        for key in ("knowledge_graph", "web_curriculum", "research_scheduler", "material_ingestion"):
            assert key in dashboard, f"Missing dashboard key: {key}"

        ea.knowledge_graph.add_node("custom_test", "Custom Test")
        ea.knowledge_graph.add_node("dep_test", "Dependent Test")
        ea.knowledge_graph.add_edge("custom_test", "dep_test", "prerequisite")
        ea.knowledge_graph.update_skill_level("custom_test", 3)
        assert ea.knowledge_graph.get_node("custom_test")["skill_level"] == 3
        prereqs = ea.knowledge_graph.get_prerequisites("dep_test")
        assert any(p["id"] == "custom_test" for p in prereqs)

        ea.web_curriculum.add_course_notes("algorithms", "Custom notes")
        assert "Custom notes" in ea.web_curriculum.get_course_metadata("algorithms")["notes"]

        text = "Pointers are variables that store memory addresses. " \
               "They are fundamental to C and C++ programming. " \
               "What is a null pointer? Pointer arithmetic allows iteration over arrays."
        ea.material_ingestion.ingest_text(
            text, source="notes", course_key="programming_fundamentals", topic_id="pointers")
        assert ea.material_ingestion.get_status()["total_documents"] == 1

        assert status["knowledge_graph"]["total_nodes"] > 0
        assert status["web_curriculum"]["courses_with_metadata"] > 0


# ------------------------------------------------------------------ #
# Run
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    tests = [
        # Knowledge Graph (13 tests)
        test_knowledge_graph_init,
        test_knowledge_graph_add_node,
        test_knowledge_graph_remove_node,
        test_knowledge_graph_add_edge,
        test_knowledge_graph_remove_edge,
        test_knowledge_graph_update_skill_level,
        test_knowledge_graph_get_node,
        test_knowledge_graph_get_prerequisites,
        test_knowledge_graph_get_dependents,
        test_knowledge_graph_get_learning_path,
        test_knowledge_graph_search_nodes,
        test_knowledge_graph_get_nodes_by_domain,
        test_knowledge_graph_persistence,
        # Web Curriculum (7 tests)
        test_web_curriculum_init,
        test_web_curriculum_get_metadata,
        test_web_curriculum_add_notes,
        test_web_curriculum_curriculum_summary,
        test_web_curriculum_topic_recommendations,
        test_web_curriculum_wire,
        test_web_curriculum_persistence,
        # Research Scheduler (8 tests)
        test_research_scheduler_init,
        test_research_scheduler_should_run,
        test_research_scheduler_register_callback,
        test_research_scheduler_run_cycle,
        test_research_scheduler_rate_limit,
        test_research_scheduler_callback_error,
        test_research_scheduler_start_stop,
        test_research_scheduler_persistence,
        # Material Ingestion (9 tests)
        test_material_ingestion_init,
        test_material_ingestion_text_too_short,
        test_material_ingestion_basic_text,
        test_material_ingestion_duplicate_detection,
        test_material_ingestion_get_documents,
        test_material_ingestion_filter_by_course,
        test_material_ingestion_remove_document,
        test_material_ingestion_recent_documents,
        test_material_ingestion_integration_with_knowledge_graph,
        # Integration (1 test)
        test_full_executive_phase5_integration,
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
