"""
executive/knowledge/web_curriculum.py
---------------------------------------
Web Curriculum Intelligence Engine.
Maps degree requirements, course syllabi, prerequisites, and topic structures
for UofL CS and CE programs. Reuses the UOF_CS_CURRICULUM data from
AcademicIntelligence and extends it with richer metadata.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


COURSE_METADATA = {
    "programming_fundamentals": {
        "learning_objectives": [
            "Write and debug C++ programs using variables, loops, and functions",
            "Understand memory layout and pointer arithmetic",
            "Implement simple algorithms using arrays and control flow",
        ],
        "estimated_hours": 120,
        "difficulty": "beginner",
        "topics_detail": {
            "variables": {"weight": 15, "concepts": ["declaration", "scope", "type_system"]},
            "control_flow": {"weight": 20, "concepts": ["conditionals", "loops", "short_circuit"]},
            "functions": {"weight": 25, "concepts": ["parameters", "recursion", "call_stack"]},
            "arrays": {"weight": 20, "concepts": ["indexing", "memory_layout", "multidimensional"]},
            "pointers": {"weight": 20, "concepts": ["pointer_arithmetic", "dynamic_memory", "references"]},
        },
    },
    "data_structures": {
        "learning_objectives": [
            "Implement fundamental data structures from scratch",
            "Analyze time/space complexity of operations",
            "Choose appropriate data structures for problems",
        ],
        "estimated_hours": 150,
        "difficulty": "intermediate",
        "topics_detail": {
            "linked_lists": {"weight": 15, "concepts": ["singly", "doubly", "circular", "sentinel"]},
            "stacks_queues": {"weight": 15, "concepts": ["lifo", "fifo", "array_impl", "linked_impl"]},
            "trees": {"weight": 25, "concepts": ["bst", "traversals", "heaps", "avl"]},
            "graphs": {"weight": 20, "concepts": ["adjacency", "dfs", "bfs", "topological"]},
            "hash_tables": {"weight": 15, "concepts": ["hashing", "collision", "load_factor"]},
            "sorting": {"weight": 10, "concepts": ["comparison_sort", "linear_sort", "stability"]},
        },
    },
    "algorithms": {
        "learning_objectives": [
            "Design and analyze efficient algorithms",
            "Apply algorithmic paradigms to novel problems",
            "Prove correctness and complexity bounds",
        ],
        "estimated_hours": 150,
        "difficulty": "advanced",
        "topics_detail": {
            "complexity_analysis": {"weight": 15, "concepts": ["big_o", "master_theorem", "amortized"]},
            "divide_conquer": {"weight": 20, "concepts": ["recurrence", "merge_sort", "quickselect"]},
            "dynamic_programming": {"weight": 25, "concepts": ["memoization", "tabulation", "knapsack"]},
            "greedy": {"weight": 15, "concepts": ["matroid", "interval", "huffman"]},
            "graph_algorithms": {"weight": 15, "concepts": ["dijkstra", "kruskal", "topological"]},
            "np_completeness": {"weight": 10, "concepts": ["reduction", "sat", "cook_levin"]},
        },
    },
    "operating_systems": {
        "learning_objectives": [
            "Understand OS internals: processes, memory, file systems",
            "Implement synchronization primitives",
            "Analyze scheduling and memory management algorithms",
        ],
        "estimated_hours": 135,
        "difficulty": "advanced",
    },
    "computer_architecture": {
        "learning_objectives": [
            "Design pipelined processor components",
            "Understand memory hierarchy and caching",
            "Analyze performance using Amdahl's law",
        ],
        "estimated_hours": 135,
        "difficulty": "intermediate",
    },
    "digital_logic": {
        "learning_objectives": [
            "Design combinational and sequential circuits",
            "Use VHDL for hardware description",
            "Implement finite state machines",
        ],
        "estimated_hours": 120,
        "difficulty": "intermediate",
    },
    "circuits": {
        "learning_objectives": [
            "Apply Ohm's and Kirchhoff's laws",
            "Analyze RLC circuits in time/frequency domain",
            "Design op-amp circuits",
        ],
        "estimated_hours": 120,
        "difficulty": "intermediate",
    },
    "computer_networks": {
        "learning_objectives": [
            "Understand TCP/IP protocol stack",
            "Implement routing algorithms",
            "Analyze network security threats",
        ],
        "estimated_hours": 120,
        "difficulty": "intermediate",
    },
    "database_systems": {
        "learning_objectives": [
            "Design normalized relational schemas",
            "Write complex SQL queries",
            "Understand transaction isolation and recovery",
        ],
        "estimated_hours": 120,
        "difficulty": "intermediate",
    },
    "software_engineering": {
        "learning_objectives": [
            "Apply software design patterns",
            "Use agile development methodologies",
            "Implement CI/CD pipelines",
        ],
        "estimated_hours": 120,
        "difficulty": "intermediate",
    },
    "programming_languages": {
        "learning_objectives": [
            "Compare type systems and language paradigms",
            "Implement a simple parser and interpreter",
            "Understand scope, closures, and evaluation strategies",
        ],
        "estimated_hours": 120,
        "difficulty": "advanced",
    },
    "computer_security": {
        "learning_objectives": [
            "Implement cryptographic primitives",
            "Identify common web vulnerabilities",
            "Design secure authentication systems",
        ],
        "estimated_hours": 120,
        "difficulty": "advanced",
    },
    "embedded_systems": {
        "learning_objectives": [
            "Program microcontrollers in C/assembly",
            "Design interrupt-driven I/O systems",
            "Implement real-time scheduling",
        ],
        "estimated_hours": 135,
        "difficulty": "advanced",
    },
    "discrete_math": {
        "learning_objectives": [
            "Apply proof techniques: induction, contradiction",
            "Solve combinatorics and graph theory problems",
            "Understand Boolean algebra and logic",
        ],
        "estimated_hours": 120,
        "difficulty": "intermediate",
    },
    "calculus_i": {
        "learning_objectives": [
            "Compute limits, derivatives, and integrals",
            "Apply calculus to optimization problems",
            "Understand the Fundamental Theorem of Calculus",
        ],
        "estimated_hours": 120,
        "difficulty": "intermediate",
    },
    "calculus_ii": {
        "learning_objectives": [
            "Master integration techniques",
            "Analyze convergence of series",
            "Work with parametric/polar equations",
        ],
        "estimated_hours": 120,
        "difficulty": "intermediate",
    },
    "linear_algebra": {
        "learning_objectives": [
            "Solve systems of linear equations",
            "Compute eigenvalues and eigenvectors",
            "Apply linear transformations",
        ],
        "estimated_hours": 120,
        "difficulty": "intermediate",
    },
    "probability_statistics": {
        "learning_objectives": [
            "Apply probability distributions to real problems",
            "Perform hypothesis testing and regression",
            "Understand Bayesian inference",
        ],
        "estimated_hours": 120,
        "difficulty": "intermediate",
    },
}


class WebCurriculumIntelligence:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "web_curriculum.json"
        self._metadata: dict = {}
        self._academic = None
        self._load()

    def wire(self, academic_intelligence=None):
        self._academic = academic_intelligence

    def _load(self):
        try:
            if self._file.exists():
                self._metadata = json.loads(self._file.read_text(encoding="utf-8"))
        except Exception as e:
            logger.debug(f"Web curriculum load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps(self._metadata, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Web curriculum save failed: {e}")

    def get_course_metadata(self, course_key: str) -> dict:
        if course_key in COURSE_METADATA:
            base = dict(COURSE_METADATA[course_key])
            stored = self._metadata.get(course_key, {})
            base["notes"] = stored.get("notes", "")
            return base
        return {"error": f"Unknown course: {course_key}"}

    def add_course_notes(self, course_key: str, notes: str) -> bool:
        if course_key not in COURSE_METADATA:
            return False
        if course_key not in self._metadata:
            self._metadata[course_key] = {}
        self._metadata[course_key]["notes"] = notes
        self._metadata[course_key]["updated_at"] = datetime.now().isoformat()
        self._save()
        return True

    def get_curriculum_summary(self) -> dict:
        programs = {"cs": [], "ce": []}
        for ckey, cinfo in COURSE_METADATA.items():
            semester = 1
            if self._academic:
                from executive.academic_intelligence import UOF_CS_CURRICULUM
                data = UOF_CS_CURRICULUM.get(ckey, {})
                semester = data.get("semester", 1)
            programs["cs"].append({
                "key": ckey,
                "semester": semester,
                "difficulty": cinfo.get("difficulty", "intermediate"),
                "hours": cinfo.get("estimated_hours", 120),
            })
            programs["ce"].append({
                "key": ckey,
                "semester": semester,
                "difficulty": cinfo.get("difficulty", "intermediate"),
                "hours": cinfo.get("estimated_hours", 120),
            })
        for prog in programs.values():
            prog.sort(key=lambda x: x["semester"])
        total_hours_cs = sum(c["hours"] for c in programs["cs"])
        total_hours_ce = sum(c["hours"] for c in programs["ce"])
        return {
            "cs": {"courses": programs["cs"], "total_hours": total_hours_cs},
            "ce": {"courses": programs["ce"], "total_hours": total_hours_ce},
        }

    def get_topic_recommendations(self, course_key: str) -> list[dict]:
        if course_key not in COURSE_METADATA:
            return []
        meta = COURSE_METADATA[course_key]
        detail = meta.get("topics_detail", {})
        return [
            {"topic": tid, "weight": info["weight"], "concepts": info.get("concepts", [])}
            for tid, info in detail.items()
        ]

    def get_status(self) -> dict:
        return {
            "courses_with_metadata": len(COURSE_METADATA),
            "courses_with_notes": len(self._metadata),
            "academic_wired": self._academic is not None,
        }
