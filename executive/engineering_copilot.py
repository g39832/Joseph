"""
executive/engineering_copilot.py
----------------------------------
Analyze local projects, detect technical debt, generate architecture reports.
"""

import json
import logging
import os
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class EngineeringCopilot:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "engineering_copilot.json"
        self._reports: list[dict] = []
        self._recommendations = None
        self._load()

    def wire(self, recommendations=None):
        self._recommendations = recommendations

    def _load(self):
        try:
            if self._file.exists():
                self._reports = json.loads(self._file.read_text(encoding="utf-8"))
        except Exception as e:
            logger.debug(f"Engineering copilot load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps(self._reports, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Failed to save engineering data: {e}")

    def analyze_project(self, project_path: str) -> dict:
        path = Path(project_path)
        if not path.is_dir():
            return {"error": f"Directory not found: {project_path}"}
        files = []
        for ext in ("*.py", "*.js", "*.ts", "*.tsx", "*.jsx", "*.java",
                     "*.cpp", "*.c", "*.h", "*.rs", "*.go", "*.rb"):
            files.extend(path.rglob(ext))
        total_lines = 0
        file_count = len(files)
        lang_counts = Counter()
        for f in files[:500]:
            try:
                lines = f.read_text(encoding="utf-8", errors="ignore").count("\n") + 1
                total_lines += lines
                lang_counts[f.suffix] += 1
            except Exception:
                pass
        report = {
            "id": f"ec_{int(time.time())}",
            "project_path": project_path,
            "project_name": path.name,
            "analyzed_at": datetime.now().isoformat(),
            "file_count": file_count,
            "total_lines": total_lines,
            "languages": dict(lang_counts.most_common()),
        }
        debt = self.detect_technical_debt(project_path)
        report["technical_debt"] = debt

        report["architecture"] = self._infer_architecture(path, lang_counts)
        refactors = self.suggest_refactoring(project_path, debt)
        report["refactoring_suggestions"] = refactors

        if self._recommendations and debt:
            self._recommendations.add(
                rec_type="technical_debt",
                reason=f"Found {len(debt)} technical debt items in {path.name}",
                target_id=report["id"],
                confidence=0.6,
                details={"issues": len(debt), "project": path.name},
            )
        self._reports.append(report)
        if len(self._reports) > 50:
            self._reports = self._reports[-50:]
        self._save()
        return report

    def detect_technical_debt(self, project_path: str) -> list[dict]:
        path = Path(project_path)
        if not path.is_dir():
            return []
        issues = []
        for f in path.rglob("*.py"):
            if any(p.startswith(".") or p == "__pycache__" for p in f.parts):
                continue
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                lines = content.splitlines()
                if len(lines) > 300:
                    issues.append({
                        "file": str(f.relative_to(path)),
                        "type": "long_file",
                        "severity": "medium",
                        "detail": f"{len(lines)} lines (threshold: 300)",
                        "line": 0,
                    })
                for i, line in enumerate(lines, 1):
                    stripped = line.strip()
                    if "TODO" in stripped or "FIXME" in stripped or "HACK" in stripped:
                        issues.append({
                            "file": str(f.relative_to(path)),
                            "type": "todo",
                            "severity": "low",
                            "detail": stripped[:120],
                            "line": i,
                        })
                    if len(stripped) > 150:
                        issues.append({
                            "file": str(f.relative_to(path)),
                            "type": "long_line",
                            "severity": "low",
                            "detail": f"{len(stripped)} chars (threshold: 150)",
                            "line": i,
                        })
                    if stripped.startswith("def ") or stripped.startswith("class "):
                        block_lines = 1
                        for j in range(i + 1, min(i + 100, len(lines) + 1)):
                            if lines[j - 1].strip() and (
                                lines[j - 1].startswith("def ") or
                                lines[j - 1].startswith("class ") or
                                lines[j - 1].startswith("@")
                            ):
                                break
                            block_lines += 1
                        if block_lines > 80:
                            issues.append({
                                "file": str(f.relative_to(path)),
                                "type": "long_function",
                                "severity": "medium",
                                "detail": f"{block_lines} lines in block starting at line {i}",
                                "line": i,
                            })
            except Exception:
                pass
        return issues[:50]

    def _infer_architecture(self, path: Path, lang_counts: Counter) -> dict:
        has_django = any(path.rglob("manage.py"))
        has_flask = any(path.rglob("app.py")) and any(path.rglob("requirements.txt"))
        has_react = any(path.rglob("package.json")) and any(path.rglob("node_modules"))
        has_vite = any(path.rglob("vite.config.*"))
        has_src = (path / "src").is_dir()
        has_tests = any(path.rglob("test_*")) or any(path.rglob("*_test.*"))
        return {
            "framework": "django" if has_django else "flask" if has_flask else "react" if has_react else "unknown",
            "has_src_layout": has_src,
            "has_tests": has_tests,
            "uses_vite": has_vite,
        }

    def suggest_refactoring(self, project_path: str,
                            debt: list[dict]) -> list[dict]:
        suggestions = []
        type_counts = Counter(d["type"] for d in debt)
        if type_counts.get("long_file", 0) > 0:
            suggestions.append({
                "type": "split_files",
                "description": "Split large files into modules",
                "impact": "medium",
                "effort": "medium",
            })
        if type_counts.get("long_function", 0) > 0:
            suggestions.append({
                "type": "extract_methods",
                "description": "Extract long functions into smaller units",
                "impact": "high",
                "effort": "medium",
            })
        if type_counts.get("todo", 0) >= 5:
            suggestions.append({
                "type": "resolve_todos",
                "description": f"Resolve {type_counts['todo']} TODO/FIXME markers",
                "impact": "low",
                "effort": "low",
            })
        return suggestions

    def get_reports(self) -> list[dict]:
        return self._reports

    def get_latest_report(self) -> Optional[dict]:
        return self._reports[-1] if self._reports else None

    def get_status(self) -> dict:
        return {
            "total_reports": len(self._reports),
            "latest_project": self._reports[-1]["project_name"] if self._reports else None,
        }
