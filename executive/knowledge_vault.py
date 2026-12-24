"""
executive/knowledge_vault.py
-------------------------------
File-based structured knowledge storage under data/knowledge_vault/.
Each topic has summary.md, key_concepts.md, flashcards.json, etc.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

VAULT_TOPICS = {
    "computer_science": {
        "data_structures": ["linked_lists", "stacks_queues", "trees", "graphs", "hash_tables"],
        "algorithms": ["sorting", "searching", "dynamic_programming", "graph_algorithms"],
        "operating_systems": ["processes", "memory_management", "file_systems", "scheduling"],
        "programming_fundamentals": ["variables", "control_flow", "functions", "oop"],
    },
    "computer_engineering": {
        "digital_logic": ["boolean_algebra", "logic_gates", "sequential_circuits"],
        "computer_architecture": ["instruction_sets", "pipelines", "memory_hierarchy"],
        "embedded_systems": ["microcontrollers", "interrupts", "io_interfacing"],
    },
    "mathematics": {
        "calculus": ["limits", "derivatives", "integrals", "series"],
        "discrete_math": ["logic", "set_theory", "combinatorics", "graph_theory"],
        "linear_algebra": ["vectors", "matrices", "eigenvalues"],
    },
}


class KnowledgeVault:
    def __init__(self, vault_dir: Optional[Path] = None):
        self._vault_dir = Path(vault_dir) if vault_dir else Path("data") / "knowledge_vault"
        self._ensure_structure()

    def _ensure_structure(self):
        for category, subjects in VAULT_TOPICS.items():
            for subject, topics in subjects.items():
                for topic in topics:
                    topic_dir = self._vault_dir / category / subject / topic
                    topic_dir.mkdir(parents=True, exist_ok=True)
                    for fname in ("summary.md", "key_concepts.md",
                                  "flashcards.json", "practice_questions.md",
                                  "common_mistakes.md"):
                        fpath = topic_dir / fname
                        if not fpath.exists():
                            fpath.write_text(_get_default_content(fname, topic),
                                             encoding="utf-8")

    def topic_path(self, category: str, subject: str, topic: str) -> Path:
        return self._vault_dir / category / subject / topic

    def write_summary(self, category: str, subject: str, topic: str,
                      content: str):
        path = self.topic_path(category, subject, topic) / "summary.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def read_summary(self, category: str, subject: str, topic: str) -> str:
        path = self.topic_path(category, subject, topic) / "summary.md"
        if path.exists():
            return path.read_text(encoding="utf-8")
        return ""

    def write_key_concepts(self, category: str, subject: str, topic: str,
                           concepts: list[str]):
        path = self.topic_path(category, subject, topic) / "key_concepts.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        text = "\n".join(f"- {c}" for c in concepts)
        path.write_text(f"# Key Concepts: {topic}\n\n{text}\n", encoding="utf-8")

    def write_flashcards(self, category: str, subject: str, topic: str,
                         cards: list[dict]):
        path = self.topic_path(category, subject, topic) / "flashcards.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        existing = []
        if path.exists():
            try:
                existing = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                pass
        seen = {(c.get("q", ""), c.get("a", "")) for c in existing}
        for card in cards:
            key = (card.get("q", ""), card.get("a", ""))
            if key not in seen:
                existing.append(card)
                seen.add(key)
        path.write_text(json.dumps(existing, indent=2), encoding="utf-8")

    def write_practice_questions(self, category: str, subject: str, topic: str,
                                 questions: list[str]):
        path = self.topic_path(category, subject, topic) / "practice_questions.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        text = "\n\n".join(f"**Q{i+1}:** {q}" for i, q in enumerate(questions))
        path.write_text(f"# Practice Questions: {topic}\n\n{text}\n", encoding="utf-8")

    def write_common_mistakes(self, category: str, subject: str, topic: str,
                              mistakes: list[str]):
        path = self.topic_path(category, subject, topic) / "common_mistakes.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        text = "\n".join(f"- {m}" for m in mistakes)
        path.write_text(f"# Common Mistakes: {topic}\n\n{text}\n", encoding="utf-8")

    def get_all_topics(self) -> list[dict]:
        topics = []
        for category in sorted(self._vault_dir.iterdir()):
            if not category.is_dir():
                continue
            for subject in sorted(category.iterdir()):
                if not subject.is_dir():
                    continue
                for topic in sorted(subject.iterdir()):
                    if not topic.is_dir():
                        continue
                    topics.append({
                        "category": category.name,
                        "subject": subject.name,
                        "topic": topic.name,
                        "has_summary": (topic / "summary.md").exists(),
                        "flashcard_count": self._flashcard_count(topic),
                    })
        return topics

    def search(self, query: str) -> list[dict]:
        query = query.lower()
        results = []
        for topic_info in self.get_all_topics():
            summary = self.read_summary(
                topic_info["category"], topic_info["subject"], topic_info["topic"],
            )
            if query in summary.lower() or query in topic_info["topic"].lower():
                results.append(topic_info)
        return results

    def _flashcard_count(self, topic_dir: Path) -> int:
        fpath = topic_dir / "flashcards.json"
        if fpath.exists():
            try:
                return len(json.loads(fpath.read_text(encoding="utf-8")))
            except Exception:
                pass
        return 0

    def get_statistics(self) -> dict:
        topics = self.get_all_topics()
        total_flashcards = sum(t.get("flashcard_count", 0) for t in topics)
        return {
            "total_topics": len(topics),
            "total_flashcards": total_flashcards,
            "categories": len({t["category"] for t in topics}),
        }


def _get_default_content(fname: str, topic: str) -> str:
    name = topic.replace("_", " ").title()
    defaults = {
        "summary.md": f"# {name}\n\nStructured notes for {name}.\n",
        "key_concepts.md": f"# Key Concepts: {name}\n\n- Core concept 1\n- Core concept 2\n",
        "flashcards.json": "[]",
        "practice_questions.md": f"# Practice Questions: {name}\n\n1. Question 1?\n2. Question 2?\n",
        "common_mistakes.md": f"# Common Mistakes: {name}\n\n- Mistake 1\n- Mistake 2\n",
    }
    return defaults.get(fname, "")
