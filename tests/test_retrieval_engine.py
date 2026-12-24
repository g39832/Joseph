import sys
import os
import pytest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from brain.retrieval_engine import RetrievalEngine, RetrievalResult, CONFIDENCE_HIGH, CONFIDENCE_MEDIUM, CONFIDENCE_LOW
from brain.retrieval_metrics import RetrievalMetrics


class TestRetrievalResult:
    def test_defaults(self):
        r = RetrievalResult(content="hello", source="memory")
        assert r.content == "hello"
        assert r.source == "memory"
        assert r.confidence == CONFIDENCE_LOW
        assert r.last_updated is not None

    def test_preserves_values(self):
        r = RetrievalResult(content="test", source="goals", source_id="g1", relevance_score=0.9, confidence=CONFIDENCE_HIGH, last_updated="2025-01-01")
        assert r.content == "test"
        assert r.source == "goals"
        assert r.source_id == "g1"
        assert r.relevance_score == 0.9
        assert r.confidence == CONFIDENCE_HIGH

    def test_different_confidence_levels(self):
        h = RetrievalResult(content="x", source="s", confidence=CONFIDENCE_HIGH)
        m = RetrievalResult(content="x", source="s", confidence=CONFIDENCE_MEDIUM)
        l = RetrievalResult(content="x", source="s", confidence=CONFIDENCE_LOW)
        assert h.confidence == "high"
        assert m.confidence == "medium"
        assert l.confidence == "low"


class TestRetrievalEngine:
    @pytest.fixture
    def mock_memory(self):
        m = MagicMock()
        m.search.return_value = {
            "semantic_results": [
                {"content": "Operating systems concepts", "relevance": 0.85, "metadata": {"timestamp": "2025-01-01", "memory_id": "m1"}},
                {"content": "Process scheduling", "relevance": 0.65, "metadata": {"timestamp": "2025-01-02", "memory_id": "m2"}},
            ],
            "keyword_results": [
                {"content": "Linux kernel modules", "id": "k1"},
            ],
            "facts": {"favorite_language": "Python", "current_project": "Joseph"},
        }
        return m

    @pytest.fixture
    def mock_college_mode(self):
        c = MagicMock()
        c.get_academic_context.return_value = {
            "all_courses": ["CS 301 Operating Systems", "CS 201 Data Structures"],
            "upcoming_assignments": [
                {"name": "Homework 5", "course": "CS 301", "days_left": 3},
            ],
            "upcoming_exams": [
                {"name": "Midterm", "course": "CS 301", "days_left": 14},
            ],
            "due_today": [],
        }
        return c

    def test_empty_engine(self):
        engine = RetrievalEngine()
        results = engine.search_all("test")
        assert results == []

    def test_semantic_search_with_chroma(self, mock_memory):
        chroma = MagicMock()
        chroma.is_available = True
        chroma.search.return_value = [
            {"content": "semantic result 1", "relevance": 0.9, "metadata": {"memory_id": "1", "timestamp": "2025-01-01"}},
        ]
        engine = RetrievalEngine(chroma_store=chroma)
        results = engine.semantic_search("test")
        assert len(results) == 1
        assert results[0].content == "semantic result 1"
        assert results[0].confidence == CONFIDENCE_HIGH

    def test_semantic_search_unavailable(self):
        chroma = MagicMock()
        chroma.is_available = False
        engine = RetrievalEngine(chroma_store=chroma)
        results = engine.semantic_search("test")
        assert results == []

    def test_search_memory(self, mock_memory):
        engine = RetrievalEngine(memory=mock_memory)
        engine._search_memory("operating systems")
        mock_memory.search.assert_called_once_with("operating systems")

    def test_search_courses(self, mock_college_mode):
        engine = RetrievalEngine(college_mode=mock_college_mode)
        results = engine.search_all("what classes am I taking")
        assert any("CS 301" in r.content for r in results)
        assert any("CS 201" in r.content for r in results)

    def test_search_all_limit(self, mock_memory):
        engine = RetrievalEngine(memory=mock_memory)
        results = engine.search_all("test", limit=2)
        assert len(results) <= 2

    def test_search_all_ordering(self, mock_memory):
        engine = RetrievalEngine(memory=mock_memory)
        results = engine.search_all("operating systems")
        if len(results) >= 2:
            assert results[0].relevance_score >= results[1].relevance_score

    def test_search_all_deduplicates(self):
        memory = MagicMock()
        memory.search.return_value = {
            "semantic_results": [
                {"content": "same content here A", "relevance": 0.8, "metadata": {}},
                {"content": "same content here A", "relevance": 0.7, "metadata": {}},
            ],
            "keyword_results": [],
            "facts": {},
        }
        engine = RetrievalEngine(memory=memory)
        results = engine.search_all("test")
        content_counts = {}
        for r in results:
            content_counts[r.content[:100]] = content_counts.get(r.content[:100], 0) + 1
        assert all(v == 1 for v in content_counts.values())

    def test_search_personal_intent_classes(self, mock_college_mode):
        engine = RetrievalEngine(college_mode=mock_college_mode)
        results = engine.search_personal("what classes am I taking")
        assert len(results) > 0
        assert any("CS 301" in r.content for r in results)

    def test_search_personal_intent_projects(self):
        project = MagicMock()
        project.get_all_projects_summary.return_value = "Working on Joseph AI assistant"
        engine = RetrievalEngine(project_awareness=project)
        results = engine.search_personal("what projects")
        assert len(results) > 0

    def test_search_personal_knowledge_query(self):
        chroma = MagicMock()
        chroma.is_available = True
        chroma.search.return_value = []
        engine = RetrievalEngine(chroma_store=chroma)
        results = engine.search_personal("what do I know about operating systems")
        assert isinstance(results, list)

    def test_retrieval_first_check_found(self, mock_memory):
        engine = RetrievalEngine(memory=mock_memory)
        result = engine.retrieval_first_check("operating systems concepts")
        assert result["has_relevant"] is True
        assert result["result_count"] > 0
        assert result["should_proceed"] is False

    def test_retrieval_first_check_not_found(self):
        memory = MagicMock()
        memory.search.return_value = {"semantic_results": [], "keyword_results": [], "facts": {}}
        engine = RetrievalEngine(memory=memory)
        result = engine.retrieval_first_check("quantum physics")
        assert result["has_relevant"] is False
        assert result["should_proceed"] is True

    def test_retrieval_first_check_empty(self):
        engine = RetrievalEngine()
        result = engine.retrieval_first_check("anything")
        assert result["has_relevant"] is False
        assert result["should_proceed"] is True
        assert result["result_count"] == 0

    def test_format_results_empty(self):
        engine = RetrievalEngine()
        assert engine.format_results([]) == "No results found."

    def test_format_results_populated(self):
        results = [
            RetrievalResult(content="result one", source="memory", relevance_score=0.9, confidence=CONFIDENCE_HIGH),
            RetrievalResult(content="result two", source="goals", relevance_score=0.4, confidence=CONFIDENCE_LOW),
        ]
        engine = RetrievalEngine()
        formatted = engine.format_results(results)
        assert "result one" in formatted
        assert "result two" in formatted
        assert "memory" in formatted
        assert "goals" in formatted

    def test_keyword_relevance(self):
        engine = RetrievalEngine()
        score = engine._keyword_relevance("operating systems", "I learned about operating systems")
        assert score > 0.3
        score2 = engine._keyword_relevance("quantum physics", "The weather is nice")
        assert score2 < 0.2

    def test_search_goals(self):
        goal = MagicMock()
        goal.get_goals_for_recommendations.return_value = [
            {"id": "g1", "title": "Complete OS project", "progress_pct": 50},
            {"id": "g2", "title": "Study data structures", "progress_pct": 30},
        ]
        engine = RetrievalEngine(goal_engine=goal)
        results = engine._search_goals("OS project")
        assert len(results) == 1

    def test_detect_personal_query(self):
        engine = RetrievalEngine()
        assert engine._detect_personal_query("what classes am I taking") == "classes"
        assert engine._detect_personal_query("what projects do I have") == "projects"
        assert engine._detect_personal_query("what did we discuss last") == "discussed"
        assert engine._detect_personal_query("what do I know about calculus") == "knowledge:calculus"

    def test_detect_personal_unknown(self):
        engine = RetrievalEngine()
        assert engine._detect_personal_query("hello how are you") is None


class TestRetrievalMetrics:
    @pytest.fixture
    def metrics(self, tmp_path):
        m = RetrievalMetrics(metrics_dir=str(tmp_path / "metrics"))
        yield m

    def test_initial_state(self, metrics):
        summary = metrics.get_summary()
        assert summary["total_queries"] == 0
        assert summary["hit_rate_pct"] == 0.0

    def test_log_semantic_hit(self, metrics):
        metrics.log_query("semantic", True, 3, 0.75, 0.05, source="memory")
        summary = metrics.get_summary()
        assert summary["total_queries"] == 1
        assert summary["semantic_queries"] == 1
        assert summary["hits"] == 1
        assert summary["misses"] == 0

    def test_log_keyword_miss(self, metrics):
        metrics.log_query("keyword", False, 0, 0.0, 0.02, source="goals")
        summary = metrics.get_summary()
        assert summary["keyword_queries"] == 1
        assert summary["misses"] == 1

    def test_log_multiple(self, metrics):
        for i in range(5):
            metrics.log_query("semantic", True, 2, 0.6, 0.03, source="memory")
        summary = metrics.get_summary()
        assert summary["total_queries"] == 5
        assert summary["hits"] == 5
        assert summary["hit_rate_pct"] == 100.0

    def test_top_sources(self, metrics):
        metrics.log_query("semantic", True, 1, 0.5, 0.01, source="memory")
        metrics.log_query("semantic", True, 1, 0.5, 0.01, source="memory")
        metrics.log_query("semantic", True, 1, 0.5, 0.01, source="goals")
        summary = metrics.get_summary()
        top = summary["top_sources"]
        assert ("memory", 2) in top

    def test_persistence(self, tmp_path):
        m1 = RetrievalMetrics(metrics_dir=str(tmp_path / "metrics"))
        m1.log_query("semantic", True, 1, 0.5, 0.01, source="memory")
        m2 = RetrievalMetrics(metrics_dir=str(tmp_path / "metrics"))
        assert m2.get_summary()["total_queries"] == 1

    def test_log_with_query_text(self, metrics):
        metrics.log_query("personal", True, 2, 0.6, 0.04, query_text="what classes am I taking")
        log = metrics.get_query_log()
        assert len(log) == 1
        assert log[0]["text"] == "what classes am I taking"

    def test_query_log_limit(self, metrics):
        for i in range(250):
            metrics.log_query("semantic", True, 1, 0.5, 0.01, query_text=f"query {i}")
        log = metrics.get_query_log()
        assert len(log) <= 200
