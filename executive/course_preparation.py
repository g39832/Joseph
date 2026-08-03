"""
executive/course_preparation.py
----------------------------------
Generate prerequisite checklists, study sequences, and exam prep guides.
"""

import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

COURSE_PREP_TEMPLATES = {
    "computer_architecture": {
        "prerequisites": ["Digital Logic (CE 210)", "Programming Fundamentals (CS 180)"],
        "key_topics": [
            "Instruction set architectures (ISA)",
            "CPU pipelining and hazards",
            "Memory hierarchy and cache design",
            "ALU and datapath design",
            "Parallel processing fundamentals",
        ],
        "difficulty_areas": [
            "Pipeline hazards (structural, data, control)",
            "Cache coherence protocols",
            "Branch prediction algorithms",
        ],
        "study_sequence": [
            "Week 1-2: Number systems, ISA basics, MIPS/LegV8",
            "Week 3-4: Single-cycle datapath and control",
            "Week 5-6: Pipelining and hazards",
            "Week 7-8: Memory hierarchy and caches",
            "Week 9-10: Virtual memory and TLB",
            "Week 11-12: Parallel architectures",
        ],
        "practice_categories": [
            "Datapath timing calculations",
            "Pipeline hazard detection and forwarding",
            "Cache mapping and performance",
            "Assembly programming",
        ],
        "exam_prep": "Focus on pipeline diagrams, cache calculations, and ISA design. "
                     "Practice writing assembly for simple loops and function calls. "
                     "Understand Amdahl's Law for speedup calculations.",
    },
    "data_structures": {
        "prerequisites": ["Programming Fundamentals (CS 180)"],
        "key_topics": [
            "Linked lists and pointer manipulation",
            "Stacks, queues, and their applications",
            "Binary trees, BSTs, and heaps",
            "Hash tables and collision resolution",
            "Graph representations and traversals",
        ],
        "difficulty_areas": [
            "Recursive tree algorithms",
            "Balancing AVL trees",
            "Graph algorithm complexity",
        ],
        "study_sequence": [
            "Week 1-2: Review pointers, dynamic memory, recursion",
            "Week 3-4: Linked lists and stacks/queues",
            "Week 5-6: Trees and binary search trees",
            "Week 7-8: Heaps and priority queues",
            "Week 9-10: Hash tables",
            "Week 11-12: Graphs and graph algorithms",
        ],
        "practice_categories": [
            "Implement data structures from scratch",
            "Tree traversals (inorder, preorder, postorder)",
            "Hash table collision resolution",
            "Graph BFS/DFS",
        ],
        "exam_prep": "Be able to implement any data structure from memory. "
                     "Understand time/space complexity tradeoffs. "
                     "Practice tracing recursive tree algorithms on paper.",
    },
    "operating_systems": {
        "prerequisites": ["Data Structures (CS 300)", "Computer Architecture (CS/CE 250)"],
        "key_topics": [
            "Process management and scheduling",
            "Memory management and virtual memory",
            "File systems and storage",
            "Synchronization and concurrency",
            "I/O management",
        ],
        "difficulty_areas": [
            "Concurrency and deadlock prevention",
            "Page replacement algorithms",
            "File system implementation",
        ],
        "study_sequence": [
            "Week 1-2: OS overview, system calls, processes",
            "Week 3-4: CPU scheduling algorithms",
            "Week 5-6: Synchronization and deadlocks",
            "Week 7-8: Memory management and paging",
            "Week 9-10: Virtual memory and TLB",
            "Week 11-12: File systems and I/O",
        ],
        "practice_categories": [
            "Scheduling algorithm calculations",
            "Page replacement algorithm traces",
            "Producer-consumer with semaphores",
            "Deadlock detection algorithms",
        ],
        "exam_prep": "Understand the tradeoffs between scheduling algorithms. "
                     "Be able to trace page replacement algorithms step by step. "
                     "Know the four necessary conditions for deadlock.",
    },
    "algorithms": {
        "prerequisites": ["Data Structures (CS 300)", "Discrete Mathematics (MATH 215)"],
        "key_topics": [
            "Asymptotic analysis and Big-O",
            "Divide and conquer algorithms",
            "Dynamic programming",
            "Greedy algorithms",
            "Graph algorithms (MST, shortest path)",
            "NP-completeness and reductions",
        ],
        "difficulty_areas": [
            "Dynamic programming recurrence formulation",
            "Amortized analysis",
            "NP-complete reductions",
        ],
        "study_sequence": [
            "Week 1-2: Review complexity analysis, recurrences",
            "Week 3-4: Divide and conquer (mergesort, quicksort, closest pair)",
            "Week 5-6: Dynamic programming (knapsack, LCS, matrix chain)",
            "Week 7-8: Greedy (Huffman, MST, scheduling)",
            "Week 9-10: Graph algorithms (Dijkstra, Bellman-Ford, Floyd-Warshall)",
            "Week 11-12: NP-completeness and approximation algorithms",
        ],
        "practice_categories": [
            "Recurrence relation solving",
            "DP table construction",
            "Graph algorithm execution traces",
            "Complexity class classification",
        ],
        "exam_prep": "Practice formulating DP recurrences from problem descriptions. "
                     "Know when to use DP vs greedy. "
                     "Be able to prove NP-completeness via reduction.",
    },
}


class CoursePreparation:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._prep_file = self._data_dir / "course_preparations.json"
        self._generated = {}
        self._academic = None
        self._load()

    def wire(self, academic_intelligence=None):
        self._academic = academic_intelligence

    def _load(self):
        try:
            if self._prep_file.exists():
                self._generated = json.loads(self._prep_file.read_text(encoding="utf-8"))
        except Exception:
            self._generated = {}

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._prep_file.write_text(json.dumps(self._generated, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Course prep save failed: {e}")

    def prepare_course(self, course_key: str) -> dict:
        template = COURSE_PREP_TEMPLATES.get(course_key, {})
        result = {
            "course_key": course_key,
            "generated_at": __import__("datetime").datetime.now().isoformat(),
            "has_template": bool(template),
        }
        if template:
            result.update({
                "prerequisites": template["prerequisites"],
                "key_topics": template["key_topics"],
                "difficulty_areas": template["difficulty_areas"],
                "study_sequence": template["study_sequence"],
                "practice_categories": template["practice_categories"],
                "exam_prep": template["exam_prep"],
            })
        else:
            result.update(self._generate_generic(course_key))
        self._generated[course_key] = result
        self._save()
        return result

    def _generate_generic(self, course_key: str) -> dict:
        return {
            "prerequisites": self._get_prereqs(course_key),
            "key_topics": ["Topic 1", "Topic 2", "Topic 3"],
            "difficulty_areas": ["Review course syllabus for specifics"],
            "study_sequence": ["Week 1-4: Foundational material", "Week 5-8: Core topics", "Week 9-12: Advanced topics"],
            "practice_categories": ["Review past assignments"],
            "exam_prep": "Review all lecture notes, homework, and practice problems.",
        }

    def _get_prereqs(self, course_key: str) -> list[str]:
        if self._academic:
            return self._academic.missing_prerequisites(course_key)
        return []

    def get_preparation(self, course_key: str) -> Optional[dict]:
        return self._generated.get(course_key)

    def generate_if_needed(self, course_key: str) -> Optional[dict]:
        if course_key not in self._generated:
            return self.prepare_course(course_key)
        return self._generated[course_key]

    def get_status(self) -> dict:
        return {
            "preparations_generated": len(self._generated),
            "courses": list(self._generated.keys()),
            "wired": self._academic is not None,
        }
