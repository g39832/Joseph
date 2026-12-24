"""
executive/learning_ingestion.py
----------------------------------
Process PDFs, notes, lecture slides, and text files into Knowledge Vault.
Extracts text, summarizes, identifies key concepts, links to courses.
"""

import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class LearningIngestion:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "learning_ingestion.json"
        self._documents: list[dict] = []
        self._academic = None
        self._vault = None
        self._document_intel = None
        self._load()

    def wire(self, academic_intelligence=None, knowledge_vault=None,
             document_intelligence=None):
        self._academic = academic_intelligence
        self._vault = knowledge_vault
        self._document_intel = document_intelligence

    def _load(self):
        try:
            if self._file.exists():
                self._documents = json.loads(self._file.read_text(encoding="utf-8"))
        except Exception:
            self._documents = []

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps(self._documents, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Learning ingestion save failed: {e}")

    def ingest_file(self, file_path: str, course_key: str = "",
                    topic_id: str = "") -> dict:
        path = Path(file_path)
        if not path.exists():
            return {"error": f"File not found: {file_path}"}
        if not path.is_file():
            return {"error": f"Not a file: {file_path}"}

        text = self._extract_text(path)
        if not text:
            return {"error": "Could not extract text from file"}

        doc_id = f"li_{int(time.time())}"
        doc = {
            "id": doc_id,
            "file_path": file_path,
            "file_name": path.name,
            "course_key": course_key,
            "topic_id": topic_id,
            "extracted_at": datetime.now().isoformat(),
            "word_count": len(text.split()),
            "summary": self._generate_summary(text),
            "key_concepts": self._identify_concepts(text),
        }
        self._documents.append(doc)
        self._save()

        if self._vault and course_key and topic_id:
            category = self._categorize(course_key)
            self._vault.write_summary(category, course_key, topic_id, doc["summary"])
            self._vault.write_key_concepts(category, course_key, topic_id, doc["key_concepts"])
            flashcards = self._generate_flashcards(text)
            if flashcards:
                self._vault.write_flashcards(category, course_key, topic_id, flashcards)
            questions = self._generate_practice_questions(text)
            if questions:
                self._vault.write_practice_questions(category, course_key, topic_id, questions)

        return doc

    def _extract_text(self, path: Path) -> str:
        if self._document_intel:
            try:
                result = self._document_intel.analyze(str(path))
                return result.full_text or result.text_preview or ""
            except Exception as e:
                logger.debug(f"Document intelligence extraction failed: {e}")
        try:
            return path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            try:
                return path.read_text(encoding="latin-1")
            except Exception as e:
                logger.debug(f"Text extraction failed: {e}")
                return ""

    def _generate_summary(self, text: str) -> str:
        words = text.split()
        if not words:
            return ""
        preview = " ".join(words[:100])
        return preview + ("..." if len(words) > 100 else "")

    def _identify_concepts(self, text: str) -> list[str]:
        keywords = [
            "algorithm", "data structure", "complexity", "recursion",
            "pointer", "memory", "process", "thread", "synchronization",
            "cache", "pipeline", "boolean", "logic gate", "circuit",
            "database", "sql", "network", "protocol", "encryption",
            "probability", "calculus", "linear algebra", "graph",
            "tree", "sorting", "searching", "hash", "binary",
        ]
        text_lower = text.lower()
        found = set()
        for kw in keywords:
            if kw in text_lower:
                found.add(kw.title())
        return sorted(found)[:10]

    def _generate_flashcards(self, text: str) -> list[dict]:
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        cards = []
        for line in lines[:20]:
            if "?" in line:
                cards.append({"q": line[:100], "a": "Extract from material"})
            elif len(line) > 60 and len(line) < 200:
                parts = line.split(".", 1)
                if len(parts) == 2 and len(parts[0]) < 60:
                    cards.append({"q": parts[0].strip(), "a": parts[1].strip()[:100]})
        return cards

    def _generate_practice_questions(self, text: str) -> list[str]:
        questions = []
        for line in text.split("\n"):
            stripped = line.strip()
            if stripped.endswith("?") and len(stripped) < 200:
                questions.append(stripped)
        return questions[:5]

    def _categorize(self, course_key: str) -> str:
        math_courses = {"calculus_i", "calculus_ii", "linear_algebra",
                        "discrete_math", "probability_statistics"}
        ce_courses = {"digital_logic", "circuits", "computer_architecture",
                      "embedded_systems"}
        if course_key in math_courses:
            return "mathematics"
        if course_key in ce_courses:
            return "computer_engineering"
        return "computer_science"

    def get_documents(self) -> list[dict]:
        return self._documents

    def get_recent_documents(self, limit: int = 5) -> list[dict]:
        return self._documents[-limit:]

    def get_status(self) -> dict:
        return {
            "total_documents": len(self._documents),
            "wired": {
                "academic": self._academic is not None,
                "vault": self._vault is not None,
                "document_intel": self._document_intel is not None,
            },
        }
