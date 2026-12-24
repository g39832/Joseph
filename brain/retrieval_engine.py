import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


CONFIDENCE_HIGH = "high"
CONFIDENCE_MEDIUM = "medium"
CONFIDENCE_LOW = "low"


@dataclass
class RetrievalResult:
    content: str
    source: str
    source_id: str = ""
    relevance_score: float = 0.0
    confidence: str = CONFIDENCE_LOW
    last_updated: str = ""
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.last_updated:
            self.last_updated = datetime.now().isoformat()


PERSONAL_QUERY_PATTERNS = {
    "classes": ["what classes", "what courses", "my classes", "my courses", "what am i studying", "classes am i taking", "courses am i taking", "class schedule", "course schedule"],
    "operating_systems": ["operating systems", "os concepts"],
    "projects": ["what projects", "my projects", "what am i working on", "active projects", "project status"],
    "discussed": ["what did we discuss", "what did we talk about", "last week", "last conversation", "previous session", "what were we talking about"],
    "computer_architecture": ["computer architecture", "architecture concepts"],
    "weak_areas": ["weak areas", "struggle", "what am i bad at", "weaknesses", "areas to improve", "calculus weak"],
}


class RetrievalEngine:
    def __init__(
        self,
        memory=None,
        chroma_store=None,
        goal_engine=None,
        college_mode=None,
        knowledge_vault=None,
        knowledge_graph=None,
        research_workspace=None,
        notes_manager=None,
        project_awareness=None,
        study_guide_engine=None,
        workspace_recovery=None,
        material_ingestion=None,
        continuous_learning=None,
        study_agent=None,
    ):
        self._memory = memory
        self._chroma = chroma_store
        self._goal_engine = goal_engine
        self._college_mode = college_mode
        self._knowledge_vault = knowledge_vault
        self._knowledge_graph = knowledge_graph
        self._research_workspace = research_workspace
        self._notes = notes_manager
        self._project_awareness = project_awareness
        self._study_guide_engine = study_guide_engine
        self._workspace_recovery = workspace_recovery
        self._material_ingestion = material_ingestion
        self._continuous_learning = continuous_learning
        self._study_agent = study_agent

    def semantic_search(self, query: str, limit: int = 5) -> list[RetrievalResult]:
        if not self._chroma or not self._chroma.is_available:
            return []
        try:
            results = self._chroma.search(query, n_results=limit, min_relevance=0.25)
            return [
                RetrievalResult(
                    content=r["content"],
                    source="memory",
                    source_id=str(r.get("metadata", {}).get("memory_id", "")),
                    relevance_score=r["relevance"],
                    confidence=CONFIDENCE_HIGH if r["relevance"] > 0.75 else (CONFIDENCE_MEDIUM if r["relevance"] > 0.5 else CONFIDENCE_LOW),
                    last_updated=r.get("metadata", {}).get("timestamp", ""),
                    metadata=r.get("metadata", {}),
                )
                for r in results
            ]
        except Exception as e:
            logger.debug(f"Semantic search error: {e}")
            return []

    def _keyword_relevance(self, query: str, text: str) -> float:
        query_lower = query.lower()
        text_lower = text.lower()
        query_words = set(query_lower.split())
        text_words = set(text_lower.split())
        if not query_words or not text_words:
            return 0.0
        overlap = len(query_words & text_words)
        jaccard = overlap / len(query_words | text_words) if (query_words | text_words) else 0.0
        return min(1.0, jaccard * 1.5 + (0.3 if any(q in text_lower for q in query_lower.split()) else 0.0))

    def _search_memory(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._memory:
            try:
                search_results = self._memory.search(query)
                for r in search_results.get("semantic_results", []):
                    results.append(RetrievalResult(
                        content=r["content"],
                        source="memory",
                        relevance_score=r.get("relevance", 0.5),
                        confidence=CONFIDENCE_HIGH if r.get("relevance", 0) > 0.75 else CONFIDENCE_MEDIUM,
                        last_updated=r.get("metadata", {}).get("timestamp", ""),
                        metadata=r.get("metadata", {}),
                    ))
                for r in search_results.get("keyword_results", []):
                    score = self._keyword_relevance(query, r.get("content", ""))
                    results.append(RetrievalResult(
                        content=r.get("content", ""),
                        source="memory",
                        source_id=str(r.get("id", "")),
                        relevance_score=score,
                        confidence=CONFIDENCE_MEDIUM if score > 0.4 else CONFIDENCE_LOW,
                    ))
                facts = search_results.get("facts", {})
                for key, value in facts.items():
                    score = self._keyword_relevance(query, f"{key} {value}")
                    results.append(RetrievalResult(
                        content=f"{key}: {value}",
                        source="memory",
                        source_id=f"fact:{key}",
                        relevance_score=score,
                        confidence=CONFIDENCE_MEDIUM if score > 0.4 else CONFIDENCE_LOW,
                    ))
            except Exception as e:
                logger.debug(f"Memory search error: {e}")
        return results

    def _search_goals(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._goal_engine:
            try:
                goals = self._goal_engine.get_goals_for_recommendations()
                for g in goals:
                    title = g.get("title", "")
                    text = f"{title} ({g.get('progress_pct', 0)}% complete)"
                    score = self._keyword_relevance(query, title)
                    if score > 0.1:
                        results.append(RetrievalResult(
                            content=text,
                            source="goals",
                            source_id=str(g.get("id", "")),
                            relevance_score=score,
                            confidence=CONFIDENCE_MEDIUM if score > 0.4 else CONFIDENCE_LOW,
                            metadata=g,
                        ))
            except Exception as e:
                logger.debug(f"Goals search error: {e}")
        return results

    def _search_courses(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._college_mode:
            try:
                ctx = self._college_mode.get_academic_context()
                courses = ctx.get("all_courses", [])
                for c in courses:
                    name = c if isinstance(c, str) else c.get("name", "")
                    score = max(self._keyword_relevance(query, name), 0.15 if len(courses) <= 10 else 0.0)
                    if score > 0.1:
                        results.append(RetrievalResult(
                            content=f"Course: {name}",
                            source="courses",
                            relevance_score=score,
                            confidence=CONFIDENCE_MEDIUM if score > 0.4 else CONFIDENCE_LOW,
                        ))
                for a in ctx.get("upcoming_assignments", []):
                    text = f"Assignment: {a['name']} ({a['course']}) - {a['days_left']} days left"
                    score = self._keyword_relevance(query, text)
                    if score > 0.1:
                        results.append(RetrievalResult(
                            content=text,
                            source="assignments",
                            relevance_score=score,
                            confidence=CONFIDENCE_LOW,
                        ))
                for e in ctx.get("upcoming_exams", []):
                    text = f"Exam: {e['name']} ({e['course']}) - {e['days_left']} days left"
                    score = self._keyword_relevance(query, text)
                    if score > 0.1:
                        results.append(RetrievalResult(
                            content=text,
                            source="exams",
                            relevance_score=score,
                            confidence=CONFIDENCE_LOW,
                        ))
                for d in ctx.get("due_today", []):
                    text = f"Due Today: {d['name']} ({d['course']})"
                    score = self._keyword_relevance(query, text)
                    if score > 0.1:
                        results.append(RetrievalResult(
                            content=text,
                            source="assignments",
                            relevance_score=score,
                            confidence=CONFIDENCE_HIGH,
                        ))
            except Exception as e:
                logger.debug(f"Courses search error: {e}")
        return results

    def _search_projects(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._project_awareness:
            try:
                ctx = self._project_awareness.get_all_projects_summary()
                if ctx:
                    score = max(self._keyword_relevance(query, ctx), 0.15)
                    if score > 0.1:
                        results.append(RetrievalResult(
                            content=ctx,
                            source="projects",
                            relevance_score=score,
                            confidence=CONFIDENCE_MEDIUM if score > 0.4 else CONFIDENCE_LOW,
                        ))
            except Exception as e:
                logger.debug(f"Projects search error: {e}")
        return results

    def _search_research(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._research_workspace:
            try:
                entries = self._research_workspace.search(query)
                for entry in entries[:5]:
                    content = entry.get("content") or entry.get("notes") or entry.get("query", "")
                    score = self._keyword_relevance(query, content)
                    results.append(RetrievalResult(
                        content=content,
                        source="research",
                        source_id=str(entry.get("id", "")),
                        relevance_score=score,
                        confidence=CONFIDENCE_LOW,
                    ))
            except Exception as e:
                logger.debug(f"Research search error: {e}")
        return results

    def _search_knowledge_vault(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._knowledge_vault:
            try:
                entries = self._knowledge_vault.search(query)
                for entry in entries[:5]:
                    results.append(RetrievalResult(
                        content=entry.get("summary", entry.get("content", "")),
                        source="knowledge_vault",
                        source_id=entry.get("topic", ""),
                        relevance_score=entry.get("score", self._keyword_relevance(query, entry.get("summary", ""))),
                        confidence=CONFIDENCE_LOW,
                    ))
            except Exception as e:
                logger.debug(f"Knowledge vault search error: {e}")
        return results

    def _search_knowledge_graph(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._knowledge_graph:
            try:
                nodes = self._knowledge_graph.search_nodes(query)
                for node in nodes[:5]:
                    label = node.get("label", node.get("name", ""))
                    results.append(RetrievalResult(
                        content=f"Knowledge: {label} - {node.get('description', '')}",
                        source="knowledge_graph",
                        source_id=node.get("id", ""),
                        relevance_score=node.get("score", 0.5),
                        confidence=CONFIDENCE_MEDIUM,
                    ))
            except Exception as e:
                logger.debug(f"Knowledge graph search error: {e}")
        return results

    def _search_notes(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._notes:
            try:
                notes = self._notes.search_notes(query)
                for note in notes[:5]:
                    score = self._keyword_relevance(query, note.get("content", ""))
                    results.append(RetrievalResult(
                        content=note.get("content", ""),
                        source="notes",
                        source_id=str(note.get("id", "")),
                        relevance_score=score,
                        confidence=CONFIDENCE_LOW,
                    ))
            except Exception as e:
                logger.debug(f"Notes search error: {e}")
        return results

    def _search_study_guides(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._study_guide_engine:
            try:
                status = self._study_guide_engine.get_status()
                total = status.get("total_guides", 0)
                if total > 0:
                    score = self._keyword_relevance(query, "study guide")
                    if score > 0.1:
                        results.append(RetrievalResult(
                            content=f"Study guides available: {total} guides generated",
                            source="study_guides",
                            relevance_score=score,
                            confidence=CONFIDENCE_LOW,
                        ))
            except Exception as e:
                logger.debug(f"Study guides search error: {e}")
        return results

    def _search_workspace(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._workspace_recovery:
            try:
                status = self._workspace_recovery.get_status()
                total = status.get("total_snapshots", 0)
                if total > 0:
                    score = self._keyword_relevance(query, "workspace snapshot")
                    if score > 0.1:
                        results.append(RetrievalResult(
                            content=f"Workspace snapshots: {total} saved",
                            source="workspace",
                            relevance_score=score,
                            confidence=CONFIDENCE_LOW,
                        ))
            except Exception as e:
                logger.debug(f"Workspace search error: {e}")
        return results

    def _search_documents(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._material_ingestion:
            try:
                status = self._material_ingestion.get_status()
                total = status.get("total_documents", 0)
                if total > 0:
                    score = self._keyword_relevance(query, "document ingested")
                    if score > 0.1:
                        results.append(RetrievalResult(
                            content=f"Ingested documents: {total} documents ({status.get('courses_covered', 0)} courses)",
                            source="documents",
                            relevance_score=score,
                            confidence=CONFIDENCE_LOW,
                        ))
            except Exception as e:
                logger.debug(f"Documents search error: {e}")
        return results

    def _search_conversation_context(self, query: str) -> list[RetrievalResult]:
        results = []
        if self._memory:
            try:
                history = self._memory.get_conversation_history()
                recent = history[-10:] if len(history) > 10 else history
                for msg in recent:
                    content = msg.get("content", "")
                    score = self._keyword_relevance(query, content)
                    if score > 0.2:
                        results.append(RetrievalResult(
                            content=content[:300],
                            source="conversation",
                            relevance_score=score,
                            confidence=CONFIDENCE_MEDIUM if score > 0.4 else CONFIDENCE_LOW,
                        ))
            except Exception as e:
                logger.debug(f"Conversation search error: {e}")
        return results

    def search_all(self, query: str, limit: int = 10) -> list[RetrievalResult]:
        all_results = []
        all_results.extend(self.semantic_search(query, limit=5))
        all_results.extend(self._search_memory(query))
        all_results.extend(self._search_goals(query))
        all_results.extend(self._search_courses(query))
        all_results.extend(self._search_projects(query))
        all_results.extend(self._search_research(query))
        all_results.extend(self._search_knowledge_vault(query))
        all_results.extend(self._search_knowledge_graph(query))
        all_results.extend(self._search_notes(query))
        all_results.extend(self._search_study_guides(query))
        all_results.extend(self._search_workspace(query))
        all_results.extend(self._search_documents(query))
        all_results.extend(self._search_conversation_context(query))
        all_results.sort(key=lambda r: r.relevance_score, reverse=True)
        seen = set()
        unique = []
        for r in all_results:
            key = (r.source, r.content[:100])
            if key not in seen:
                seen.add(key)
                unique.append(r)
        return unique[:limit]

    def _detect_personal_query(self, query: str) -> Optional[str]:
        query_lower = query.lower().strip()
        if "what" in query_lower and "know" in query_lower:
            topic = query_lower.replace("what do i know about", "").replace("what have i learned about", "").strip().rstrip("?")
            if topic:
                specific = set(topic.split())
                skip = {"a", "an", "the", "about", "i", "do", "what", "have"}
                specific -= skip
                if not specific:
                    return None
                return f"knowledge:{topic}"
        for intent, patterns in PERSONAL_QUERY_PATTERNS.items():
            for pattern in patterns:
                if pattern in query_lower:
                    return intent
        return None

    def search_personal(self, query: str) -> list[RetrievalResult]:
        intent = self._detect_personal_query(query)
        if not intent:
            return self.search_all(query, limit=5)
        if intent == "classes":
            return self._search_courses("class course")
        if intent == "projects":
            return self._search_projects("project")
        if intent == "discussed":
            return self._search_conversation_context(query)
        if intent.startswith("knowledge:"):
            topic = intent.split(":", 1)[1]
            results = self.semantic_search(topic, limit=3)
            results.extend(self._search_knowledge_vault(topic))
            results.extend(self._search_knowledge_graph(topic))
            results.sort(key=lambda r: r.relevance_score, reverse=True)
            return results[:5]
        return self.search_all(query, limit=5)

    def retrieval_first_check(self, query: str) -> dict:
        results = self.search_all(query, limit=5)
        has_relevant = any(r.relevance_score > 0.35 for r in results)
        avg_relevance = sum(r.relevance_score for r in results) / max(len(results), 1)
        return {
            "has_relevant": has_relevant,
            "results": results,
            "result_count": len(results),
            "avg_relevance": round(avg_relevance, 3),
            "should_proceed": not has_relevant,
            "top_result": results[0] if results else None,
        }

    def format_results(self, results: list[RetrievalResult]) -> str:
        if not results:
            return "No results found."
        lines = []
        for i, r in enumerate(results, 1):
            confidence_icon = {"high": "!", "medium": "-", "low": "?"}.get(r.confidence, "?")
            pct = int(r.relevance_score * 100)
            lines.append(f"{i}. [{confidence_icon} {pct}%] ({r.source}) {r.content[:200]}")
        return "\n".join(lines)
