"""
executive/continuous_learning_agent.py
----------------------------------------
Scheduled knowledge builder that generates structured summaries
for registered courses using built-in curated knowledge sources.
NO uncontrolled web crawling.
"""

import json
import logging
from datetime import datetime, date
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

BUILT_IN_KNOWLEDGE = {
    "variables": {
        "summary": "Variables store data in memory with a specific type and scope. Declaration allocates space, assignment sets a value. Scope determines visibility (local, global, block). Lifetime spans from creation to destruction.",
        "concepts": ["Type systems: static vs dynamic", "Scope rules: lexical vs dynamic", "Memory layout: stack vs heap", "Mutability and immutability"],
        "formulas": [],
        "problems": ["Write a function that swaps two variables without a temporary variable", "Explain the difference between pass-by-value and pass-by-reference"],
        "misconceptions": ["Variables in Python are references, not boxes", "Global variables are not always bad, but should be minimized"],
    },
    "linked_lists": {
        "summary": "A linked list is a linear data structure where elements (nodes) are connected via pointers. Singly linked lists have next pointers; doubly linked lists also have prev pointers. Operations include insert, delete, search, and traverse.",
        "concepts": ["Pointer manipulation", "Dummy head technique", "Two-pointer technique", "Reversal algorithms"],
        "formulas": ["Reverse: O(n) time, O(1) space", "Detect cycle: Floyd's algorithm O(n)"],
        "problems": ["Reverse a linked list iteratively and recursively", "Detect and remove a cycle", "Find the middle element in one pass"],
        "misconceptions": ["Linked list access is O(n), not O(1)", "Deleting a node requires updating the previous node's pointer"],
    },
    "processes": {
        "summary": "A process is an instance of a running program with its own address space. The OS manages processes through the Process Control Block (PCB). States include new, ready, running, waiting, terminated. Context switching saves/restores state.",
        "concepts": ["PCB contents: registers, program counter, memory limits", "Context switch overhead", "fork() creates a child process", "IPC mechanisms: pipes, shared memory, message queues"],
        "formulas": [],
        "problems": ["Explain what happens during a context switch", "Implement a simple producer-consumer with pipes"],
        "misconceptions": ["Threads share address space, processes do not", "fork() returns twice: 0 in child, PID in parent"],
    },
    "boolean_algebra": {
        "summary": "Boolean algebra deals with binary variables and logical operations. Basic gates: AND, OR, NOT. Universal gates: NAND, NOR. De Morgan's laws relate AND/OR with negation. Karnaugh maps simplify expressions.",
        "concepts": ["Truth tables", "De Morgan's laws: (A·B)' = A'+B'", "SOP and POS forms", "K-map minimization"],
        "formulas": ["A + A'B = A + B", "A(A + B) = A", "De Morgan: (AB)' = A' + B'"],
        "problems": ["Simplify F = A'BC + AB'C + ABC' + ABC using K-map", "Prove De Morgan's law using truth tables"],
        "misconceptions": ["NAND is universal but not associative", "K-maps wrap around edges"],
    },
}


class ContinuousLearningAgent:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "continuous_learning.json"
        self._state = {
            "last_cycle": None,
            "cycles_completed": 0,
            "summaries_generated": 0,
        }
        self._academic = None
        self._vault = None
        self._load()

    def wire(self, academic_intelligence=None, knowledge_vault=None):
        self._academic = academic_intelligence
        self._vault = knowledge_vault

    def _load(self):
        try:
            if self._file.exists():
                self._state = json.loads(self._file.read_text(encoding="utf-8"))
        except Exception:
            self._state = {"last_cycle": None, "cycles_completed": 0, "summaries_generated": 0}

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps(self._state, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Continuous learning save failed: {e}")

    def run_cycle(self) -> dict:
        if not self._academic or not self._vault:
            return {"error": "Academic intelligence and vault must be wired"}

        courses = self._academic.get_registered_courses()
        if not courses:
            return {"error": "No registered courses"}

        results = []
        for course in courses:
            course_key = course.get("key", "")
            topics = course.get("topics", [])
            for topic_id in topics:
                knowledge = BUILT_IN_KNOWLEDGE.get(topic_id)
                if not knowledge:
                    continue
                category = self._categorize_topic(topic_id)
                subject = course_key
                vault_topics = self._vault.get_all_topics()
                vault_topic_ids = {t["topic"] for t in vault_topics}
                if topic_id not in vault_topic_ids:
                    continue

                self._vault.write_summary(category, subject, topic_id, knowledge["summary"])
                self._vault.write_key_concepts(category, subject, topic_id, knowledge["concepts"])
                if knowledge["formulas"]:
                    formulas = [f"**Formula:** {f}" for f in knowledge["formulas"]]
                    self._vault.write_practice_questions(category, subject, topic_id, knowledge["problems"] + formulas)
                else:
                    self._vault.write_practice_questions(category, subject, topic_id, knowledge["problems"])
                self._vault.write_common_mistakes(category, subject, topic_id, knowledge["misconceptions"])

                self._academic.set_skill_level(topic_id, 1)
                results.append({
                    "course": course_key,
                    "topic": topic_id,
                    "status": "generated",
                })

        self._state["last_cycle"] = datetime.now().isoformat()
        self._state["cycles_completed"] += 1
        self._state["summaries_generated"] += len(results)
        self._save()
        return {
            "topics_generated": len(results),
            "total_cycles": self._state["cycles_completed"],
            "results": results,
        }

    def _categorize_topic(self, topic_id: str) -> str:
        if topic_id in ("limits", "derivatives", "integrals", "series"):
            return "mathematics"
        if topic_id in ("logic", "set_theory", "combinatorics", "graph_theory"):
            return "mathematics"
        return "computer_science"

    def should_run(self) -> bool:
        if not self._state.get("last_cycle"):
            return True
        try:
            last = datetime.fromisoformat(self._state["last_cycle"])
            return (datetime.now() - last).days >= 1
        except (ValueError, TypeError):
            return True

    def get_status(self) -> dict:
        return {
            "last_cycle": self._state.get("last_cycle"),
            "cycles_completed": self._state.get("cycles_completed", 0),
            "summaries_generated": self._state.get("summaries_generated", 0),
            "should_run": self.should_run(),
            "wired": self._academic is not None and self._vault is not None,
        }
