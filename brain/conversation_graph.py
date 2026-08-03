"""
brain/conversation_graph.py
---------------------------
Lightweight conversation knowledge graph — replaces the removed Hyper layer graph.

Automatically maintains a persistent graph of topics, projects, technologies,
and user interests extracted from conversations. Provides the same API surface
the old `hyper.knowledge_graph` exposed (`add_node`, `add_relation`,
`build_context`) so existing callers (graph_automation, context_assembler)
work without modification.

Persistence: data/conversation_graph.json
"""

import json
import logging
import re
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_MAX_CONTEXT_CHARS = 800


class ConversationGraph:
    """A small persistent knowledge graph of conversation entities."""

    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "conversation_graph.json"
        self._nodes: dict[str, dict] = {}
        self._relations: list[dict] = []
        self._lock = threading.Lock()
        self._load()

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #

    def _load(self):
        try:
            if self._file.exists():
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                self._nodes = raw.get("nodes", {})
                self._relations = raw.get("relations", [])
        except Exception as e:
            logger.debug(f"Conversation graph load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(
                json.dumps(
                    {"nodes": self._nodes, "relations": self._relations},
                    indent=2,
                ),
                encoding="utf-8",
            )
        except Exception as e:
            logger.warning(f"Conversation graph save failed: {e}")

    # ------------------------------------------------------------------ #
    # Nodes
    # ------------------------------------------------------------------ #

    def add_node(
        self,
        label: str,
        node_type: str = "topic",
        importance: float = 0.5,
        properties: Optional[dict] = None,
    ) -> str:
        """Add a node keyed by normalized label. Returns its node id."""
        with self._lock:
            key = self._key(label)
            if key in self._nodes:
                node = self._nodes[key]
                node["importance"] = max(
                    float(node.get("importance", 0)), float(importance)
                )
                if properties:
                    node.setdefault("properties", {}).update(properties)
                return key

            node = {
                "id": key,
                "label": str(label)[:60],
                "type": str(node_type)[:20],
                "importance": float(importance),
                "properties": properties or {},
                "created_at": datetime.now().isoformat(),
            }
            self._nodes[key] = node
            self._save()
            return key

    def get_node(self, label: str) -> Optional[dict]:
        return self._nodes.get(self._key(label))

    def remove_node(self, label: str) -> bool:
        key = self._key(label)
        if key not in self._nodes:
            return False
        with self._lock:
            del self._nodes[key]
            self._relations = [
                r
                for r in self._relations
                if r.get("source") != key and r.get("target") != key
            ]
            self._save()
            return True

    # ------------------------------------------------------------------ #
    # Relations
    # ------------------------------------------------------------------ #

    def add_relation(
        self,
        source_label: str,
        target_label: str,
        relation: str,
        source_type: str = "topic",
        target_type: str = "topic",
        weight: float = 0.5,
        evidence: str = "",
    ) -> bool:
        """Add an edge between two node labels (auto-creating nodes)."""
        src = self.add_node(source_label, source_type)
        tgt = self.add_node(target_label, target_type)
        if src == tgt:
            return False
        with self._lock:
            for r in self._relations:
                if (
                    r.get("source") == src
                    and r.get("target") == tgt
                    and r.get("relation") == relation
                ):
                    r["weight"] = max(float(r.get("weight", 0)), float(weight))
                    if evidence:
                        r["evidence"] = evidence
                    return True
            self._relations.append(
                {
                    "source": src,
                    "target": tgt,
                    "relation": str(relation),
                    "weight": float(weight),
                    "evidence": str(evidence),
                    "created_at": datetime.now().isoformat(),
                }
            )
            self._save()
            return True

    def get_related(self, label: str, relation: Optional[str] = None, limit: int = 5) -> list[dict]:
        """Return nodes related to the given label."""
        key = self._key(label)
        related = []
        for r in self._relations:
            if relation and r.get("relation") != relation:
                continue
            if r.get("source") == key and r.get("target") in self._nodes:
                related.append(self._nodes[r["target"]])
            elif r.get("target") == key and r.get("source") in self._nodes:
                related.append(self._nodes[r["source"]])
        related.sort(key=lambda n: -n.get("importance", 0))
        return related[:limit]

    # ------------------------------------------------------------------ #
    # Context building
    # ------------------------------------------------------------------ #

    def build_context(self, query: str, limit: int = 5, max_chars: int = DEFAULT_MAX_CONTEXT_CHARS) -> str:
        """Build a short context block about entities related to the query."""
        terms = self._extract_terms(query)
        if not terms:
            return ""
        found: dict[str, dict] = {}
        for term in terms:
            node = self.get_node(term)
            if node:
                found[node["id"]] = node
            for rel in self.get_related(term, limit=limit):
                found[rel["id"]] = rel

        if not found:
            return ""

        lines = []
        for node in list(found.values())[:limit]:
            lines.append(f"- {node['label']} ({node['type']})")
            related = self.get_related(node["label"], limit=3)
            if related:
                names = ", ".join(r["label"] for r in related)
                lines.append(f"  related: {names}")
        text = "## Conversation Knowledge\n" + "\n".join(lines)
        return text[:max_chars]

    def get_status(self) -> dict:
        return {
            "total_nodes": len(self._nodes),
            "total_relations": len(self._relations),
            "file": str(self._file),
        }

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _key(self, label: str) -> str:
        return re.sub(r"\s+", "_", str(label).strip().lower())[:60]

    def _extract_terms(self, query: str) -> list[str]:
        # 1) The full query itself (so "Machine Learning" matches its node)
        # 2) Quoted phrases
        # 3) Individually capitalized words
        full = query.strip().strip('"').strip()
        phrases = re.findall(r"\"([^\"]+)\"", query)
        words = re.findall(r"\b[A-Z][a-zA-Z0-9_]{2,}\b", query)
        terms = []
        if len(full) > 2:
            terms.append(full)
        terms += [p for p in phrases if len(p.strip()) > 2]
        terms += [w for w in words if len(w) > 2]
        seen, out = set(), []
        for t in terms:
            key = self._key(t)
            if key and key not in seen:
                seen.add(key)
                out.append(t)
        return out


# Module-level singleton
conversation_graph = ConversationGraph()
