"""
executive/knowledge/knowledge_graph.py
---------------------------------------
Concept knowledge graph: nodes = concepts, edges = prereqs/dependencies.
Persists to data/knowledge_graph/ and supports queries for learning paths.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


DEFAULT_CONCEPTS = {
    # Programming fundamentals
    "variables": {"name": "Variables & Data Types", "domain": "programming", "description": "Variables, data types, type casting, scope"},
    "control_flow": {"name": "Control Flow", "domain": "programming", "description": "Conditionals, loops, switch statements"},
    "functions": {"name": "Functions", "domain": "programming", "description": "Parameters, return values, call stack, recursion"},
    "pointers": {"name": "Pointers & Memory", "domain": "programming", "description": "Pointer arithmetic, dynamic memory, references"},
    "arrays": {"name": "Arrays", "domain": "programming", "description": "Array indexing, multidimensional arrays, slicing"},
    # Data Structures
    "linked_lists": {"name": "Linked Lists", "domain": "data_structures", "description": "Singly, doubly, circular linked lists"},
    "stacks_queues": {"name": "Stacks & Queues", "domain": "data_structures", "description": "LIFO/FIFO, array and linked implementations"},
    "trees": {"name": "Trees", "domain": "data_structures", "description": "Binary trees, BSTs, heaps, balanced trees"},
    "graphs": {"name": "Graphs", "domain": "data_structures", "description": "Directed/undirected, adjacency matrix/list, DFS, BFS"},
    "hash_tables": {"name": "Hash Tables", "domain": "data_structures", "description": "Hash functions, collision resolution, chaining"},
    # Algorithms
    "complexity_analysis": {"name": "Complexity Analysis", "domain": "algorithms", "description": "Big-O, Omega, Theta, amortized analysis"},
    "sorting": {"name": "Sorting Algorithms", "domain": "algorithms", "description": "Quicksort, mergesort, heapsort, counting sort"},
    "searching": {"name": "Searching Algorithms", "domain": "algorithms", "description": "Binary search, interpolation search"},
    "dynamic_programming": {"name": "Dynamic Programming", "domain": "algorithms", "description": "Memoization, tabulation, optimal substructure"},
    "divide_conquer": {"name": "Divide & Conquer", "domain": "algorithms", "description": "Recursive decomposition, merge sort, quickselect"},
    "greedy": {"name": "Greedy Algorithms", "domain": "algorithms", "description": "Local optimum, interval scheduling, Huffman coding"},
    "graph_algorithms": {"name": "Graph Algorithms", "domain": "algorithms", "description": "Shortest path, MST, topological sort"},
    "np_completeness": {"name": "NP-Completeness", "domain": "algorithms", "description": "P vs NP, reductions, SAT, TSP"},
    # Systems
    "processes": {"name": "Processes", "domain": "systems", "description": "Process states, PCB, context switch, IPC"},
    "memory_management": {"name": "Memory Management", "domain": "systems", "description": "Paging, segmentation, virtual memory, TLB"},
    "file_systems": {"name": "File Systems", "domain": "systems", "description": "Inodes, directories, allocation, journaling"},
    "scheduling": {"name": "CPU Scheduling", "domain": "systems", "description": "FCFS, SJF, round-robin, priority, MLFQ"},
    "synchronization": {"name": "Synchronization", "domain": "systems", "description": "Mutexes, semaphores, monitors, deadlock"},
    # Architecture
    "instruction_sets": {"name": "Instruction Sets", "domain": "architecture", "description": "RISC vs CISC, MIPS, x86 basics"},
    "pipelines": {"name": "Pipelining", "domain": "architecture", "description": "Pipeline stages, hazards, forwarding"},
    "cache": {"name": "Cache Memory", "domain": "architecture", "description": "Cache hierarchy, associativity, replacement policies"},
    # Digital Logic
    "boolean_algebra": {"name": "Boolean Algebra", "domain": "digital_logic", "description": "Gates, truth tables, Karnaugh maps"},
    "logic_gates": {"name": "Logic Gates", "domain": "digital_logic", "description": "AND, OR, NOT, NAND, NOR, XOR"},
    # Math
    "limits": {"name": "Limits", "domain": "mathematics", "description": "Limit laws, continuity, squeeze theorem"},
    "derivatives": {"name": "Derivatives", "domain": "mathematics", "description": "Differentiation rules, chain rule, implicit differentiation"},
    "integrals": {"name": "Integrals", "domain": "mathematics", "description": "Integration techniques, definite/indefinite integrals"},
    "linear_systems": {"name": "Linear Systems", "domain": "mathematics", "description": "Gaussian elimination, LU decomposition"},
    "eigenvalues": {"name": "Eigenvalues", "domain": "mathematics", "description": "Eigenvectors, diagonalization, spectral theorem"},
    "probability": {"name": "Probability", "domain": "mathematics", "description": "Conditional probability, Bayes theorem, random variables"},
    "logic": {"name": "Logic & Proofs", "domain": "mathematics", "description": "Propositional logic, predicate logic, induction"},
    "set_theory": {"name": "Set Theory", "domain": "mathematics", "description": "Sets, relations, functions, cardinality"},
    # Networks
    "osi_model": {"name": "OSI Model", "domain": "networks", "description": "7-layer model, encapsulation, protocols"},
    "tcp_ip": {"name": "TCP/IP Stack", "domain": "networks", "description": "IP, TCP, UDP, DNS, DHCP"},
    # Security
    "cryptography": {"name": "Cryptography", "domain": "security", "description": "Symmetric/asymmetric encryption, hashing, signatures"},
    # Software Engineering
    "design_patterns": {"name": "Design Patterns", "domain": "software", "description": "Singleton, factory, observer, strategy, MVC"},
    "testing": {"name": "Testing", "domain": "software", "description": "Unit, integration, system, TDD, mocking"},
    # DB
    "sql": {"name": "SQL", "domain": "databases", "description": "SELECT, JOINs, subqueries, aggregation, indexes"},
    "relational_model": {"name": "Relational Model", "domain": "databases", "description": "Relations, keys, normalization, ACID"},
}


DEFAULT_EDGES = [
    ("variables", "arrays", "prerequisite"),
    ("variables", "pointers", "prerequisite"),
    ("pointers", "linked_lists", "prerequisite"),
    ("arrays", "linked_lists", "prerequisite"),
    ("control_flow", "stacks_queues", "prerequisite"),
    ("functions", "stacks_queues", "prerequisite"),
    ("functions", "trees", "prerequisite"),
    ("arrays", "stacks_queues", "prerequisite"),
    ("linked_lists", "stacks_queues", "prerequisite"),
    ("linked_lists", "trees", "prerequisite"),
    ("stacks_queues", "trees", "prerequisite"),
    ("trees", "graphs", "prerequisite"),
    ("arrays", "hash_tables", "prerequisite"),
    ("functions", "sorting", "prerequisite"),
    ("arrays", "sorting", "prerequisite"),
    ("linked_lists", "sorting", "prerequisite"),
    ("complexity_analysis", "sorting", "prerequisite"),
    ("complexity_analysis", "searching", "prerequisite"),
    ("sorting", "searching", "prerequisite"),
    ("arrays", "searching", "prerequisite"),
    ("trees", "graph_algorithms", "prerequisite"),
    ("graphs", "graph_algorithms", "prerequisite"),
    ("complexity_analysis", "divide_conquer", "prerequisite"),
    ("divide_conquer", "dynamic_programming", "prerequisite"),
    ("recursion", "divide_conquer", "prerequisite"),
    ("recursion", "dynamic_programming", "prerequisite"),
    ("dynamic_programming", "greedy", "prerequisite"),
    ("complexity_analysis", "np_completeness", "prerequisite"),
    ("graphs", "np_completeness", "prerequisite"),
    ("processes", "synchronization", "prerequisite"),
    ("memory_management", "file_systems", "prerequisite"),
    ("processes", "scheduling", "prerequisite"),
    ("synchronization", "file_systems", "prerequisite"),
    ("computer_architecture", "processes", "prerequisite"),
    ("boolean_algebra", "logic_gates", "prerequisite"),
    ("logic_gates", "instruction_sets", "prerequisite"),
    ("instruction_sets", "pipelines", "prerequisite"),
    ("pipelines", "cache", "prerequisite"),
    ("cache", "memory_management", "prerequisite"),
    ("limits", "derivatives", "prerequisite"),
    ("derivatives", "integrals", "prerequisite"),
    ("set_theory", "logic", "prerequisite"),
    ("logic", "complexity_analysis", "prerequisite"),
    ("set_theory", "probability", "prerequisite"),
    ("linear_systems", "eigenvalues", "prerequisite"),
    ("probability", "sql", "prerequisite"),
    ("relational_model", "sql", "prerequisite"),
    ("tcp_ip", "osi_model", "prerequisite"),
    ("networks", "cryptography", "prerequisite"),
    ("design_patterns", "testing", "prerequisite"),
]


class KnowledgeGraph:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data") / "knowledge_graph"
        self._file = self._data_dir / "graph.json"
        self._nodes: dict[str, dict] = {}
        self._edges: list[dict] = []
        self._load()

    def _load(self):
        try:
            if self._file.exists():
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                self._nodes = raw.get("nodes", {})
                self._edges = raw.get("edges", [])
            else:
                self._seed_defaults()
        except Exception as e:
            logger.debug(f"Knowledge graph load failed, using defaults: {e}")
            self._seed_defaults()

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps({
                "nodes": self._nodes,
                "edges": self._edges,
            }, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Knowledge graph save failed: {e}")

    def _seed_defaults(self):
        for cid, info in DEFAULT_CONCEPTS.items():
            self._nodes[cid] = {"id": cid, **info, "skill_level": 0, "added_at": datetime.now().isoformat()}
        for src, tgt, rel in DEFAULT_EDGES:
            if src in self._nodes and tgt in self._nodes:
                self._edges.append({"source": src, "target": tgt, "relation": rel})
        self._save()

    def add_node(self, node_id: str, name: str, domain: str = "general",
                 description: str = "") -> dict:
        if node_id in self._nodes:
            return self._nodes[node_id]
        self._nodes[node_id] = {
            "id": node_id,
            "name": name,
            "domain": domain,
            "description": description,
            "skill_level": 0,
            "added_at": datetime.now().isoformat(),
        }
        self._save()
        return self._nodes[node_id]

    def remove_node(self, node_id: str) -> bool:
        if node_id not in self._nodes:
            return False
        del self._nodes[node_id]
        self._edges = [e for e in self._edges if e["source"] != node_id and e["target"] != node_id]
        self._save()
        return True

    def add_edge(self, source: str, target: str,
                 relation: str = "prerequisite") -> bool:
        if source not in self._nodes or target not in self._nodes:
            return False
        for e in self._edges:
            if e["source"] == source and e["target"] == target:
                return True
        self._edges.append({"source": source, "target": target, "relation": relation})
        self._save()
        return True

    def remove_edge(self, source: str, target: str) -> bool:
        before = len(self._edges)
        self._edges = [e for e in self._edges
                       if not (e["source"] == source and e["target"] == target)]
        if len(self._edges) < before:
            self._save()
            return True
        return False

    def update_skill_level(self, node_id: str, level: int) -> bool:
        if node_id not in self._nodes:
            return False
        level = max(0, min(5, level))
        self._nodes[node_id]["skill_level"] = level
        self._save()
        return True

    def get_node(self, node_id: str) -> Optional[dict]:
        return self._nodes.get(node_id)

    def get_all_nodes(self) -> list[dict]:
        return list(self._nodes.values())

    def get_prerequisites(self, node_id: str) -> list[dict]:
        if node_id not in self._nodes:
            return []
        prereq_ids = [e["source"] for e in self._edges
                      if e["target"] == node_id and e["relation"] == "prerequisite"]
        return [self._nodes[pid] for pid in prereq_ids if pid in self._nodes]

    def get_dependents(self, node_id: str) -> list[dict]:
        if node_id not in self._nodes:
            return []
        dep_ids = [e["target"] for e in self._edges
                   if e["source"] == node_id and e["relation"] == "prerequisite"]
        return [self._nodes[did] for did in dep_ids if did in self._nodes]

    def get_related(self, node_id: str) -> list[dict]:
        if node_id not in self._nodes:
            return []
        related_ids = set()
        for e in self._edges:
            if e["source"] == node_id and e["relation"] == "related":
                related_ids.add(e["target"])
            elif e["target"] == node_id and e["relation"] == "related":
                related_ids.add(e["source"])
        return [self._nodes[rid] for rid in related_ids if rid in self._nodes]

    def get_learning_path(self, node_id: str) -> list[dict]:
        if node_id not in self._nodes:
            return []
        visited = set()
        path = []

        def dfs(current):
            if current in visited:
                return
            visited.add(current)
            for prereq in self.get_prerequisites(current):
                dfs(prereq["id"])
            if current not in [p["id"] for p in path]:
                path.append(self._nodes[current])

        dfs(node_id)
        return path

    def search_nodes(self, query: str) -> list[dict]:
        query = query.lower()
        results = []
        for node in self._nodes.values():
            if query in node["name"].lower() or query in node["id"].lower() or query in node.get("description", "").lower():
                results.append(node)
        return results

    def get_nodes_by_domain(self, domain: str) -> list[dict]:
        return [n for n in self._nodes.values() if n.get("domain") == domain]

    def get_status(self) -> dict:
        domains = {}
        for node in self._nodes.values():
            dom = node.get("domain", "general")
            domains.setdefault(dom, 0)
            domains[dom] += 1
        avg_skill = 0
        if self._nodes:
            avg_skill = sum(n.get("skill_level", 0) for n in self._nodes.values()) / len(self._nodes)
        return {
            "total_nodes": len(self._nodes),
            "total_edges": len(self._edges),
            "domains": domains,
            "average_skill_level": round(avg_skill, 2),
        }
