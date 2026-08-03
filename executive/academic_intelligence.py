"""
executive/academic_intelligence.py
-----------------------------------
Structured degree profile for Computer Science / Computer Engineering.
Maps courses → topics → concepts with skill tracking and prerequisites.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

UOF_CS_CURRICULUM = {
    "programming_fundamentals": {
        "name": "Programming Fundamentals",
        "code": "CS 180",
        "semester": 1,
        "prerequisites": [],
        "topics": ["variables", "control_flow", "functions", "arrays", "pointers", "basic_io"],
    },
    "data_structures": {
        "name": "Data Structures",
        "code": "CS 300",
        "semester": 2,
        "prerequisites": ["programming_fundamentals"],
        "topics": ["linked_lists", "stacks_queues", "trees", "graphs", "hash_tables", "sorting"],
    },
    "algorithms": {
        "name": "Algorithms",
        "code": "CS 515",
        "semester": 4,
        "prerequisites": ["data_structures", "discrete_math"],
        "topics": ["complexity_analysis", "divide_conquer", "dynamic_programming", "greedy", "graph_algorithms", "np_completeness"],
    },
    "operating_systems": {
        "name": "Operating Systems",
        "code": "CS 450",
        "semester": 5,
        "prerequisites": ["data_structures", "computer_architecture"],
        "topics": ["processes", "memory_management", "file_systems", "scheduling", "synchronization", "virtualization"],
    },
    "computer_architecture": {
        "name": "Computer Architecture",
        "code": "CS/CE 250",
        "semester": 3,
        "prerequisites": ["programming_fundamentals", "digital_logic"],
        "topics": ["instruction_sets", "pipelines", "memory_hierarchy", "cache", "alu_design", "parallel_architectures"],
    },
    "digital_logic": {
        "name": "Digital Logic",
        "code": "CE 210",
        "semester": 2,
        "prerequisites": [],
        "topics": ["boolean_algebra", "logic_gates", "combinational_circuits", "sequential_circuits", "fsm", "vhdl"],
    },
    "circuits": {
        "name": "Circuits",
        "code": "CE 220",
        "semester": 2,
        "prerequisites": ["calculus_i"],
        "topics": ["ohms_law", "kirchhoff", "thevenin", "op_amps", "rlc_circuits", "frequency_response"],
    },
    "computer_networks": {
        "name": "Computer Networks",
        "code": "CS 475",
        "semester": 5,
        "prerequisites": ["operating_systems"],
        "topics": ["osi_model", "tcp_ip", "routing", "transport_layer", "application_layer", "security"],
    },
    "database_systems": {
        "name": "Database Systems",
        "code": "CS 410",
        "semester": 4,
        "prerequisites": ["data_structures"],
        "topics": ["relational_model", "sql", "normalization", "indexing", "transactions", "nosql"],
    },
    "software_engineering": {
        "name": "Software Engineering",
        "code": "CS 330",
        "semester": 3,
        "prerequisites": ["programming_fundamentals"],
        "topics": ["requirements", "design_patterns", "testing", "agile", "uml", "ci_cd"],
    },
    "programming_languages": {
        "name": "Programming Languages",
        "code": "CS 461",
        "semester": 5,
        "prerequisites": ["data_structures"],
        "topics": ["syntax_semantics", "type_systems", "scope", "functional_programming", "parsing", "compiler_basics"],
    },
    "computer_security": {
        "name": "Computer Security",
        "code": "CS 480",
        "semester": 6,
        "prerequisites": ["operating_systems", "computer_networks"],
        "topics": ["cryptography", "authentication", "network_security", "web_security", "malware", "ethics"],
    },
    "embedded_systems": {
        "name": "Embedded Systems",
        "code": "CE 350",
        "semester": 4,
        "prerequisites": ["digital_logic", "computer_architecture"],
        "topics": ["microcontrollers", "interrupts", "timers", "io_interfacing", "rtos", "firmware"],
    },
    "discrete_math": {
        "name": "Discrete Mathematics",
        "code": "MATH 215",
        "semester": 1,
        "prerequisites": [],
        "topics": ["logic", "set_theory", "combinatorics", "graph_theory", "number_theory", "proof_techniques"],
    },
    "calculus_i": {
        "name": "Calculus I",
        "code": "MATH 205",
        "semester": 1,
        "prerequisites": [],
        "topics": ["limits", "derivatives", "integrals", "fundamental_theorem", "applications"],
    },
    "calculus_ii": {
        "name": "Calculus II",
        "code": "MATH 206",
        "semester": 2,
        "prerequisites": ["calculus_i"],
        "topics": ["integration_techniques", "series", "parametric_equations", "polar_coordinates"],
    },
    "linear_algebra": {
        "name": "Linear Algebra",
        "code": "MATH 335",
        "semester": 3,
        "prerequisites": ["calculus_i"],
        "topics": ["vectors", "matrices", "linear_systems", "eigenvalues", "vector_spaces", "orthogonality"],
    },
    "probability_statistics": {
        "name": "Probability & Statistics",
        "code": "MATH 365",
        "semester": 4,
        "prerequisites": ["calculus_ii"],
        "topics": ["probability", "distributions", "hypothesis_testing", "regression", "bayesian"],
    },
    "senior_project": {
        "name": "Senior Project",
        "code": "CS 590",
        "semester": 8,
        "prerequisites": ["software_engineering"],
        "topics": ["project_planning", "requirements_analysis", "implementation", "testing", "presentation"],
    },
}

TOPIC_CONCEPTS = {
    "variables": ["declaration", "scope", "lifetime", "data_types", "type_casting"],
    "control_flow": ["conditionals", "loops", "switch", "short_circuit_evaluation"],
    "functions": ["parameters", "return_values", "recursion", "overloading", "call_stack"],
    "linked_lists": ["singly_linked", "doubly_linked", "circular", "operations"],
    "stacks_queues": ["lifo", "fifo", "array_implementation", "linked_implementation"],
    "trees": ["binary_trees", "bst", "tree_traversals", "heaps", "balanced_trees"],
    "graphs": ["directed", "undirected", "adjacency_matrix", "adjacency_list", "dfs", "bfs"],
    "hash_tables": ["hash_functions", "collision_resolution", "chaining", "open_addressing"],
    "complexity_analysis": ["big_o", "omega", "theta", "amortized_analysis", "master_theorem"],
    "dynamic_programming": ["memoization", "tabulation", "optimal_substructure", "overlapping_subproblems"],
    "processes": ["process_states", "pcb", "context_switch", "fork", "ipc"],
    "memory_management": ["paging", "segmentation", "virtual_memory", "tlb", "page_replacement"],
    "boolean_algebra": ["gates", "truth_tables", "karnaugh_maps", "de_morgan"],
    "logic_gates": ["and", "or", "not", "nand", "nor", "xor", "xno"],
    "sql": ["select", "joins", "subqueries", "aggregation", "indexes"],
    "cryptography": ["symmetric", "asymmetric", "aes", "rsa", "hash_functions", "digital_signatures"],
}


class AcademicIntelligence:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "academic_intelligence.json"
        self._profile = {}
        self._topics: dict[str, dict] = {}
        self._concepts: dict[str, dict] = {}
        self._load()

    def _load(self):
        try:
            if self._file.exists():
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                self._profile = raw.get("profile", {})
                self._topics = raw.get("topics", {})
                self._concepts = raw.get("concepts", {})
        except Exception as e:
            logger.debug(f"Academic intelligence load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps({
                "profile": self._profile,
                "topics": self._topics,
                "concepts": self._concepts,
            }, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Academic intelligence save failed: {e}")

    def set_degree_profile(self, degree: str = "Computer Science",
                           institution: str = "University of Louisville",
                           concentration: str = ""):
        self._profile = {
            "degree": degree,
            "institution": institution,
            "concentration": concentration,
            "set_at": datetime.now().isoformat(),
        }
        self._save()

    def get_degree_profile(self) -> dict:
        if not self._profile:
            return {"degree": "Computer Science", "institution": "University of Louisville"}
        return self._profile

    def register_course(self, course_key: str, status: str = "planned",
                        semester: int = 1) -> dict:
        if course_key not in UOF_CS_CURRICULUM:
            return {"error": f"Unknown course: {course_key}"}
        course = dict(UOF_CS_CURRICULUM[course_key])
        course["status"] = status
        course["registered_at"] = datetime.now().isoformat()
        self._topics[course_key] = course
        for topic_id in course.get("topics", []):
            if topic_id not in self._concepts:
                self._concepts[topic_id] = {
                    "id": topic_id,
                    "name": topic_id.replace("_", " ").title(),
                    "concepts": TOPIC_CONCEPTS.get(topic_id, []),
                    "skill_level": 0,
                    "last_reviewed": None,
                }
        self._save()
        return course

    def get_registered_courses(self, status: str = "") -> list[dict]:
        courses = []
        for key, course in self._topics.items():
            c = dict(course)
            c["key"] = key
            if not status or c.get("status") == status:
                courses.append(c)
        return courses

    def add_topic(self, course_key: str, topic_id: str,
                  topic_name: str = "", concepts: list[str] = None) -> dict:
        if course_key not in self._topics:
            return {"error": f"Course {course_key} not registered"}
        topic = {
            "id": topic_id,
            "name": topic_name or topic_id.replace("_", " ").title(),
            "concepts": concepts or [],
            "skill_level": 0,
            "last_reviewed": None,
        }
        self._concepts[topic_id] = topic
        course_topics = self._topics[course_key].get("topics", [])
        if topic_id not in course_topics:
            course_topics.append(topic_id)
        self._save()
        return topic

    def set_skill_level(self, topic_id: str, level: int):
        level = max(0, min(5, level))
        if topic_id in self._concepts:
            self._concepts[topic_id]["skill_level"] = level
            self._concepts[topic_id]["last_reviewed"] = datetime.now().isoformat()
            self._save()
            return True
        return False

    def course_overview(self, course_key: str) -> dict:
        if course_key not in UOF_CS_CURRICULUM:
            return {"error": f"Unknown course: {course_key}"}
        course = UOF_CS_CURRICULUM[course_key]
        registered = self._topics.get(course_key, {})
        topics_data = []
        for t in course.get("topics", []):
            concept = self._concepts.get(t, {})
            topics_data.append({
                "id": t,
                "name": concept.get("name", t.replace("_", " ").title()),
                "skill_level": concept.get("skill_level", 0),
                "concepts": concept.get("concepts", []),
            })
        return {
            "key": course_key,
            "name": course["name"],
            "code": course["code"],
            "semester": course["semester"],
            "prerequisites": [UOF_CS_CURRICULUM[p]["name"] for p in course["prerequisites"]],
            "status": registered.get("status", "planned"),
            "topics": topics_data,
        }

    def topic_map(self, course_key: str) -> list[dict]:
        if course_key not in UOF_CS_CURRICULUM:
            return []
        course = UOF_CS_CURRICULUM[course_key]
        result = []
        for t in course.get("topics", []):
            concept = self._concepts.get(t, {})
            result.append({
                "topic": t,
                "name": concept.get("name", t.replace("_", " ").title()),
                "skill_level": concept.get("skill_level", 0),
                "concepts": concept.get("concepts", []),
            })
        return result

    def missing_prerequisites(self, course_key: str) -> list[str]:
        if course_key not in UOF_CS_CURRICULUM:
            return ["Unknown course"]
        course = UOF_CS_CURRICULUM[course_key]
        missing = []
        for prereq_key in course.get("prerequisites", []):
            prereq = self._topics.get(prereq_key, {})
            if prereq.get("status") not in ("completed", "in_progress"):
                prereq_info = UOF_CS_CURRICULUM.get(prereq_key, {})
                missing.append(prereq_info.get("name", prereq_key))
        return missing

    def get_curriculum_progress(self) -> dict:
        total = len(UOF_CS_CURRICULUM)
        registered = len(self._topics)
        completed = sum(1 for c in self._topics.values() if c.get("status") == "completed")
        in_progress = sum(1 for c in self._topics.values() if c.get("status") == "in_progress")
        return {
            "total_courses": total,
            "registered": registered,
            "completed": completed,
            "in_progress": in_progress,
            "planned": registered - completed - in_progress,
            "degree": self._profile.get("degree", "Computer Science"),
        }

    def get_status(self) -> dict:
        return {
            "profile": self.get_degree_profile(),
            "curriculum": self.get_curriculum_progress(),
            "courses_registered": len(self._topics),
            "topics_tracked": len(self._concepts),
        }
