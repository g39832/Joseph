import json
import logging
import os
from collections import defaultdict
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class RetrievalMetrics:
    def __init__(self, metrics_dir: str = "data/metrics"):
        self._metrics_dir = metrics_dir
        self._metrics_file = os.path.join(metrics_dir, "retrieval_metrics.json")
        self._session_metrics = {
            "total_queries": 0,
            "semantic_queries": 0,
            "keyword_queries": 0,
            "personal_queries": 0,
            "hits": 0,
            "misses": 0,
            "avg_relevance": 0.0,
            "avg_response_time": 0.0,
            "source_hits": defaultdict(int),
            "query_log": [],
        }
        self._load()

    def _load(self):
        try:
            if os.path.exists(self._metrics_file):
                with open(self._metrics_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._session_metrics["total_queries"] = data.get("total_queries", 0)
                self._session_metrics["semantic_queries"] = data.get("semantic_queries", 0)
                self._session_metrics["keyword_queries"] = data.get("keyword_queries", 0)
                self._session_metrics["personal_queries"] = data.get("personal_queries", 0)
                self._session_metrics["total_queries"] = data.get("total_queries", 0)
                self._session_metrics["hits"] = data.get("hits", 0)
                self._session_metrics["misses"] = data.get("misses", 0)
                self._session_metrics["avg_relevance"] = data.get("avg_relevance", 0.0)
                self._session_metrics["avg_response_time"] = data.get("avg_response_time", 0.0)
                self._session_metrics["source_hits"] = defaultdict(int, data.get("source_hits", {}))
        except (FileNotFoundError, json.JSONDecodeError, ValueError):
            pass

    def _save(self):
        try:
            os.makedirs(self._metrics_dir, exist_ok=True)
            data = {
                "total_queries": self._session_metrics["total_queries"],
                "semantic_queries": self._session_metrics["semantic_queries"],
                "keyword_queries": self._session_metrics["keyword_queries"],
                "personal_queries": self._session_metrics["personal_queries"],
                "hits": self._session_metrics["hits"],
                "misses": self._session_metrics["misses"],
                "avg_relevance": self._session_metrics["avg_relevance"],
                "avg_response_time": self._session_metrics["avg_response_time"],
                "source_hits": dict(self._session_metrics["source_hits"]),
            }
            with open(self._metrics_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.debug(f"Failed to save retrieval metrics: {e}")

    def log_query(
        self,
        query_type: str,
        hit: bool,
        result_count: int,
        avg_relevance: float,
        response_time: float,
        source: Optional[str] = None,
        query_text: Optional[str] = None,
    ):
        self._session_metrics["total_queries"] += 1
        if query_type == "semantic":
            self._session_metrics["semantic_queries"] += 1
        elif query_type == "keyword":
            self._session_metrics["keyword_queries"] += 1
        elif query_type == "personal":
            self._session_metrics["personal_queries"] += 1
        if hit:
            self._session_metrics["hits"] += 1
        else:
            self._session_metrics["misses"] += 1
        if source:
            self._session_metrics["source_hits"][source] += 1
        old_total = self._session_metrics["total_queries"] - 1
        old_avg = self._session_metrics["avg_relevance"]
        self._session_metrics["avg_relevance"] = (
            (old_avg * old_total + avg_relevance) / self._session_metrics["total_queries"]
            if self._session_metrics["total_queries"] > 0
            else avg_relevance
        )
        old_time_avg = self._session_metrics["avg_response_time"]
        self._session_metrics["avg_response_time"] = (
            (old_time_avg * old_total + response_time) / self._session_metrics["total_queries"]
            if self._session_metrics["total_queries"] > 0
            else response_time
        )
        if query_text:
            self._session_metrics["query_log"].append({
                "text": query_text[:100],
                "type": query_type,
                "hit": hit,
                "results": result_count,
                "avg_relevance": round(avg_relevance, 3),
                "timestamp": datetime.now().isoformat(),
            })
            if len(self._session_metrics["query_log"]) > 200:
                self._session_metrics["query_log"] = self._session_metrics["query_log"][-200:]
        self._save()

    def get_summary(self) -> dict:
        m = self._session_metrics
        total = m["total_queries"]
        hit_rate = (m["hits"] / total * 100) if total > 0 else 0.0
        return {
            "total_queries": total,
            "semantic_queries": m["semantic_queries"],
            "keyword_queries": m["keyword_queries"],
            "personal_queries": m["personal_queries"],
            "hits": m["hits"],
            "misses": m["misses"],
            "hit_rate_pct": round(hit_rate, 1),
            "avg_relevance": round(m["avg_relevance"], 3),
            "avg_response_time_s": round(m["avg_response_time"], 3),
            "top_sources": sorted(m["source_hits"].items(), key=lambda x: -x[1])[:5],
        }

    def get_query_log(self, limit: int = 20) -> list:
        return self._session_metrics["query_log"][-limit:]
