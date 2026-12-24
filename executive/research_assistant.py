"""
executive/research_assistant.py
---------------------------------
Manage research topics, store papers, generate notes and citations.
"""

import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class ResearchAssistant:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "research_assistant.json"
        self._topics: list[dict] = []
        self._papers: list[dict] = []
        self._document_intel = None
        self._load()

    def wire(self, document_intelligence=None):
        self._document_intel = document_intelligence

    def _load(self):
        try:
            if self._file.exists():
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                self._topics = raw.get("topics", [])
                self._papers = raw.get("papers", [])
        except Exception as e:
            logger.debug(f"Research assistant load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(
                json.dumps({"topics": self._topics, "papers": self._papers}, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            logger.warning(f"Failed to save research data: {e}")

    def add_topic(self, name: str, description: str = "",
                  tags: list[str] = None) -> dict:
        topic = {
            "id": f"rt_{int(time.time())}",
            "name": name,
            "description": description,
            "tags": tags or [],
            "created_at": datetime.now().isoformat(),
            "paper_count": 0,
        }
        self._topics.append(topic)
        self._save()
        return topic

    def get_topics(self) -> list[dict]:
        return self._topics

    def remove_topic(self, topic_id: str) -> bool:
        before = len(self._topics)
        self._topics = [t for t in self._topics if t["id"] != topic_id]
        if len(self._topics) < before:
            self._save()
            return True
        return False

    def store_paper(self, title: str, authors: str = "", year: str = "",
                    url: str = "", summary: str = "", topic_id: str = "",
                    file_path: str = "", tags: list[str] = None) -> dict:
        paper = {
            "id": f"rp_{int(time.time())}",
            "title": title,
            "authors": authors,
            "year": year,
            "url": url,
            "summary": summary,
            "topic_id": topic_id,
            "file_path": file_path,
            "tags": tags or [],
            "created_at": datetime.now().isoformat(),
            "cit_key": self._make_citation_key(title, authors, year),
        }
        self._papers.append(paper)
        for t in self._topics:
            if t["id"] == topic_id:
                t["paper_count"] = sum(1 for p in self._papers if p["topic_id"] == topic_id)
        self._save()
        return paper

    def _make_citation_key(self, title: str, authors: str, year: str) -> str:
        if authors:
            first_author = authors.split(",")[0].strip()
            parts = [p for p in first_author.split() if p.lower() not in ("et", "al.", "al")]
            surname = parts[-1] if parts else first_author.split()[-1] if first_author.split() else first_author
        else:
            surname = "Unknown"
        return f"{surname}{year}" if year else surname

    def get_papers(self, topic_id: str = "") -> list[dict]:
        if topic_id:
            return [p for p in self._papers if p["topic_id"] == topic_id]
        return self._papers

    def generate_citations(self, topic_id: str = "",
                           style: str = "apa") -> list[str]:
        papers = self.get_papers(topic_id)
        citations = []
        for p in papers:
            if style == "apa":
                cit = f"{p['authors']} ({p['year']}). {p['title']}."
                if p["url"]:
                    cit += f" {p['url']}"
            elif style == "mla":
                cit = f"{p['authors']}. \"{p['title']}.\" {p['year']}."
                if p["url"]:
                    cit += f" {p['url']}"
            else:
                cit = f"{p['authors']} ({p['year']}) {p['title']}"
            citations.append(cit)
        return citations

    def generate_literature_review(self, topic_id: str = "") -> str:
        papers = self.get_papers(topic_id)
        if not papers:
            return "No papers available for literature review."
        topic_name = "Literature Review"
        for t in self._topics:
            if t["id"] == topic_id:
                topic_name = t["name"]
        lines = [
            f"# Literature Review: {topic_name}",
            f"Generated: {datetime.now().strftime('%Y-%m-%d')}",
            f"Papers reviewed: {len(papers)}",
            "",
        ]
        for i, p in enumerate(papers, 1):
            lines.append(f"## {i}. {p['title']}")
            if p["authors"]:
                lines.append(f"**Authors:** {p['authors']}")
            if p["year"]:
                lines.append(f"**Year:** {p['year']}")
            if p["summary"]:
                lines.append(f"\n{p['summary']}")
            if p.get("tags"):
                lines.append(f"\n*Tags: {', '.join(p['tags'])}*")
            lines.append("")
        return "\n".join(lines)

    def generate_notes(self, paper_id: str) -> str:
        for p in self._papers:
            if p["id"] == paper_id:
                lines = [
                    f"# Notes: {p['title']}",
                    f"**Citation:** {p['cit_key']}",
                    f"",
                    p["summary"] or "No summary available.",
                    "",
                    "## Key Points",
                    "- Extract key points from the paper here.",
                    "",
                    "## Questions",
                    "- Note questions for further research.",
                ]
                return "\n".join(lines)
        return "Paper not found."

    def get_status(self) -> dict:
        return {
            "topics": len(self._topics),
            "papers": len(self._papers),
            "document_intel_wired": self._document_intel is not None,
        }
