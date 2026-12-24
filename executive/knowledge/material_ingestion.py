"""
executive/knowledge/material_ingestion.py
-------------------------------------------
Lecture & Material Ingestion Pipeline.
Processes text content (lecture notes, PDF text, slides, GitHub repos,
course notes) and generates structured learning artifacts:
summaries, flashcards, concept maps. Stores into KnowledgeGraph.
"""

import hashlib
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def _normalize_text(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()


def _extract_key_concepts(text: str, max_concepts: int = 8) -> list[str]:
    text_lower = text.lower()
    candidates = re.findall(r'\b[A-Z][a-zA-Z]{2,}(?:\s+[A-Z][a-zA-Z]{2,}){0,3}\b', text)
    seen = set()
    concepts = []
    for c in candidates:
        c_lower = c.lower()
        if c_lower not in seen and len(c) > 3:
            seen.add(c_lower)
            concepts.append(c)
            if len(concepts) >= max_concepts:
                break
    return concepts


def _generate_questions(text: str, max_questions: int = 5) -> list[str]:
    questions = re.findall(r'([^.!?]*\?)', text)
    unique = list(dict.fromkeys(q.strip() for q in questions))
    return unique[:max_questions]


def _generate_flashcards(text: str, max_cards: int = 5) -> list[dict]:
    sentences = re.split(r'[.!?]+', text)
    cards = []
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        lower = sentence.lower()
        if any(word in lower for word in ["is", "are", "was", "were", "means", "refers to", "defined as"]):
            parts = re.split(r'\bis\b|\bare\b|\bwas\b|\bwere\b|\bmeans\b|\bis defined as\b', sentence, maxsplit=1)
            if len(parts) == 2:
                q = f"What is {parts[0].strip()}?"
                a = parts[1].strip()
                if len(q) > 10 and len(a) > 5:
                    cards.append({"q": q, "a": a})
                    if len(cards) >= max_cards:
                        break
    return cards


def _generate_study_sequence(concepts: list[str]) -> list[dict]:
    return [
        {"step": i + 1, "concept": c, "estimated_minutes": 15}
        for i, c in enumerate(concepts)
    ]


class LectureMaterialIngestion:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "material_ingestion.json"
        self._documents: list[dict] = []
        self._knowledge_graph = None
        self._knowledge_vault = None
        self._load()

    def wire(self, knowledge_graph=None, knowledge_vault=None):
        self._knowledge_graph = knowledge_graph
        self._knowledge_vault = knowledge_vault

    def _load(self):
        try:
            if self._file.exists():
                self._documents = json.loads(self._file.read_text(encoding="utf-8"))
        except Exception as e:
            logger.debug(f"Material ingestion load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps(self._documents, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Material ingestion save failed: {e}")

    def _content_hash(self, text: str) -> str:
        return hashlib.md5(text.encode("utf-8")).hexdigest()[:12]

    def ingest_text(self, text: str, source: str = "manual",
                    course_key: str = "", topic_id: str = "",
                    metadata: Optional[dict] = None) -> dict:
        text = _normalize_text(text)
        if len(text) < 20:
            return {"error": "Text too short (minimum 20 characters)"}

        doc_id = self._content_hash(text)
        for doc in self._documents:
            if doc.get("id") == doc_id:
                return {"duplicate": True, "existing_id": doc_id}

        concepts = _extract_key_concepts(text)
        flashcards = _generate_flashcards(text)
        questions = _generate_questions(text)
        study_sequence = _generate_study_sequence(concepts)

        document = {
            "id": doc_id,
            "source": source,
            "course_key": course_key,
            "topic_id": topic_id,
            "ingested_at": datetime.now().isoformat(),
            "word_count": len(text.split()),
            "text_preview": text[:500],
            "concepts": concepts,
            "flashcards": flashcards,
            "questions": questions,
            "study_sequence": study_sequence,
            "metadata": metadata or {},
        }
        self._documents.append(document)
        self._save()

        if self._knowledge_graph and topic_id:
            node = self._knowledge_graph.get_node(topic_id)
            if node:
                for concept in concepts:
                    cid = concept.lower().replace(" ", "_").replace("-", "_")
                    self._knowledge_graph.add_node(cid, concept, domain=course_key or "general")
                    self._knowledge_graph.add_edge(cid, topic_id, "related")

        if self._knowledge_vault and course_key and topic_id:
            vault_text = f"# {source}\n\n{text}\n"
            self._knowledge_vault.write_summary("computer_science", course_key, topic_id, vault_text)
            if concepts:
                self._knowledge_vault.write_key_concepts("computer_science", course_key, topic_id, concepts)
            if flashcards:
                self._knowledge_vault.write_flashcards("computer_science", course_key, topic_id, flashcards)
            if questions:
                self._knowledge_vault.write_practice_questions("computer_science", course_key, topic_id, questions)

        return {
            "id": doc_id,
            "word_count": len(text.split()),
            "concepts_found": len(concepts),
            "flashcards_generated": len(flashcards),
            "questions_extracted": len(questions),
        }

    def get_documents(self, course_key: str = "") -> list[dict]:
        if course_key:
            return [d for d in self._documents if d.get("course_key") == course_key]
        return list(self._documents)

    def get_recent_documents(self, limit: int = 10) -> list[dict]:
        sorted_docs = sorted(self._documents, key=lambda d: d.get("ingested_at", ""), reverse=True)
        return sorted_docs[:limit]

    def remove_document(self, doc_id: str) -> bool:
        before = len(self._documents)
        self._documents = [d for d in self._documents if d.get("id") != doc_id]
        if len(self._documents) < before:
            self._save()
            return True
        return False

    def get_status(self) -> dict:
        return {
            "total_documents": len(self._documents),
            "total_flashcards": sum(len(d.get("flashcards", [])) for d in self._documents),
            "total_concepts": sum(len(d.get("concepts", [])) for d in self._documents),
            "courses_covered": len({d.get("course_key", "") for d in self._documents if d.get("course_key")}),
            "knowledge_graph_wired": self._knowledge_graph is not None,
        }
