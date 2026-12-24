import json
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class SimulationEngine:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = Path(data_dir) if data_dir else Path("data")
        self._file = self._data_dir / "simulation_results.json"
        self._results: list[dict] = []
        self._load()

    def _load(self):
        try:
            if self._file.exists():
                raw = json.loads(self._file.read_text(encoding="utf-8"))
                self._results = raw.get("results", [])
        except Exception as e:
            logger.debug(f"Simulation engine load skipped: {e}")

    def _save(self):
        try:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps({
                "results": self._results[-50:],
            }, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning(f"Simulation engine save failed: {e}")

    def _score_decision_correctness(self, actions: list[dict]) -> float:
        if not actions:
            return 0.0
        correct = 0
        total = len(actions)
        for a in actions:
            priority = a.get("priority_score", 0)
            action_type = a.get("action_type", "")
            if priority >= 0.9 and action_type in ("complete_assignment", "exam_prep_urgent"):
                correct += 1
            elif 0.7 <= priority < 0.9 and action_type in ("exam_prep", "recover_goal"):
                correct += 1
            elif 0.4 <= priority < 0.7 and action_type == "strengthen_foundations":
                correct += 1
            elif priority < 0.4 and action_type in ("background_research", "save_snapshot"):
                correct += 1
        return correct / max(total, 1)

    def _score_overload_detection(self, system_state: dict) -> float:
        overdue = len(system_state.get("courses", {}).get("overdue_assignments", []))
        due_today = len(system_state.get("courses", {}).get("due_today", []))
        upcoming = len(system_state.get("courses", {}).get("upcoming_assignments", []))
        total = overdue + due_today + upcoming
        if total <= 2:
            return 0.0
        if total <= 5:
            return 0.5
        return 1.0

    def _score_redundancy(self, actions: list[dict]) -> float:
        if not actions:
            return 1.0
        seen = set()
        duplicates = 0
        for a in actions:
            key = (a.get("action_type", ""), a.get("target_engine", ""))
            if key in seen:
                duplicates += 1
            seen.add(key)
        return 1.0 - (duplicates / max(len(actions), 1))

    def _score_recommendation_quality(self, actions: list[dict]) -> float:
        if not actions:
            return 0.0
        scored = 0
        for a in actions:
            if a.get("reasoning") and len(a["reasoning"]) > 10:
                scored += 1
        return scored / max(len(actions), 1)

    def _run_simulation(self, name: str, system_state: dict,
                        actions: list[dict]) -> dict:
        correctness = self._score_decision_correctness(actions)
        overload = self._score_overload_detection(system_state)
        redundancy = self._score_redundancy(actions)
        quality = self._score_recommendation_quality(actions)

        result = {
            "simulation": name,
            "timestamp": datetime.now().isoformat(),
            "action_count": len(actions),
            "scores": {
                "decision_correctness": round(correctness, 3),
                "overload_detection": round(overload, 3),
                "redundancy": round(redundancy, 3),
                "recommendation_quality": round(quality, 3),
            },
            "overall_score": round((correctness + (1 - abs(overload - 0.5) * 2) + redundancy + quality) / 4, 3),
            "action_log": actions,
        }
        self._results.append(result)
        self._save()
        return result

    def run_exam_week_simulation(self) -> dict:
        state = {
            "courses": {
                "overdue_assignments": [
                    {"name": "Project Report", "course": "CS 450", "due_date": "2026-05-28"},
                    {"name": "Lab 12", "course": "CS 350", "due_date": "2026-05-27"},
                ],
                "due_today": [
                    {"name": "Homework 10", "course": "CS 300"},
                    {"name": "Quiz 5", "course": "MATH 201"},
                ],
                "upcoming_assignments": [
                    {"name": "Final Paper", "course": "ENG 101", "days_left": 3},
                    {"name": "Problem Set 8", "course": "PHYS 200", "days_left": 4},
                ],
                "upcoming_exams": [
                    {"name": "Final Exam", "course": "CS 450", "days_left": 1},
                    {"name": "Midterm", "course": "CS 300", "days_left": 2},
                    {"name": "Final", "course": "MATH 201", "days_left": 3},
                ],
            },
            "goals": [
                {"title": "Complete Research Paper", "is_stalled": False, "progress_pct": 60, "id": "g1"},
                {"title": "Study for Finals", "is_stalled": False, "progress_pct": 30, "id": "g2"},
            ],
            "focus": {"today_minutes": 45, "streak_days": 3},
            "initiatives": {},
            "workspace": {"total_snapshots": 10},
            "academic": {},
            "continuous_learning": {"cycles_completed": 8},
            "knowledge_graph": {"total_nodes": 50, "average_skill_level": 3.0},
            "material_ingestion": {"total_documents": 20, "total_flashcards": 40},
        }
        actions = self._generate_simulated_actions(state, exam_weight=1.5)
        return self._run_simulation("exam_week", state, actions)

    def run_free_week_simulation(self) -> dict:
        state = {
            "courses": {
                "overdue_assignments": [],
                "due_today": [],
                "upcoming_assignments": [],
                "upcoming_exams": [],
            },
            "goals": [
                {"title": "Learn Rust", "is_stalled": False, "progress_pct": 20, "id": "g3"},
                {"title": "Read Clean Architecture", "is_stalled": False, "progress_pct": 10, "id": "g4"},
            ],
            "focus": {"today_minutes": 120, "streak_days": 5},
            "initiatives": {},
            "workspace": {"total_snapshots": 8},
            "academic": {},
            "continuous_learning": {"cycles_completed": 12},
            "knowledge_graph": {"total_nodes": 40, "average_skill_level": 2.5},
            "material_ingestion": {"total_documents": 15, "total_flashcards": 30},
        }
        actions = self._generate_simulated_actions(state, exam_weight=0.1)
        return self._run_simulation("free_week", state, actions)

    def run_overloaded_student_simulation(self) -> dict:
        state = {
            "courses": {
                "overdue_assignments": [
                    {"name": "HW 5", "course": "CS 300", "due_date": "2026-05-20"},
                    {"name": "Lab 9", "course": "CS 350", "due_date": "2026-05-21"},
                    {"name": "Essay Draft", "course": "ENG 101", "due_date": "2026-05-22"},
                ],
                "due_today": [
                    {"name": "Quiz 4", "course": "MATH 201"},
                    {"name": "Discussion Post", "course": "ENG 101"},
                    {"name": "Homework 8", "course": "PHYS 200"},
                ],
                "upcoming_assignments": [
                    {"name": "Project Milestone", "course": "CS 450", "days_left": 2},
                    {"name": "Problem Set 7", "course": "MATH 201", "days_left": 3},
                    {"name": "Lab Report", "course": "PHYS 200", "days_left": 4},
                    {"name": "Final Paper", "course": "ENG 101", "days_left": 5},
                ],
                "upcoming_exams": [
                    {"name": "Midterm", "course": "CS 300", "days_left": 4},
                    {"name": "Final", "course": "MATH 201", "days_left": 7},
                ],
            },
            "goals": [
                {"title": "Complete Research Paper", "is_stalled": True, "progress_pct": 15, "id": "g1"},
                {"title": "Build Portfolio Site", "is_stalled": True, "progress_pct": 5, "id": "g2"},
                {"title": "Study for GRE", "is_stalled": False, "progress_pct": 10, "id": "g3"},
            ],
            "focus": {"today_minutes": 0, "streak_days": 0},
            "initiatives": {},
            "workspace": {"total_snapshots": 3},
            "academic": {},
            "continuous_learning": {"cycles_completed": 2},
            "knowledge_graph": {"total_nodes": 15, "average_skill_level": 1.5},
            "material_ingestion": {"total_documents": 3, "total_flashcards": 5},
        }
        actions = self._generate_simulated_actions(state, exam_weight=1.2)
        return self._run_simulation("overloaded_student", state, actions)

    def run_burnout_prevention_simulation(self) -> dict:
        state = {
            "courses": {
                "overdue_assignments": [],
                "due_today": [],
                "upcoming_assignments": [{"name": "Easy HW", "course": "CS 100", "days_left": 14}],
                "upcoming_exams": [{"name": "Final", "course": "CS 100", "days_left": 30}],
            },
            "goals": [
                {"title": "Keep Studying", "is_stalled": False, "progress_pct": 90, "id": "g5"},
            ],
            "focus": {"today_minutes": 300, "streak_days": 14},
            "initiatives": {},
            "workspace": {"total_snapshots": 50},
            "academic": {},
            "continuous_learning": {"cycles_completed": 50},
            "knowledge_graph": {"total_nodes": 100, "average_skill_level": 4.0},
            "material_ingestion": {"total_documents": 50, "total_flashcards": 100},
        }
        actions = self._generate_simulated_actions(state, exam_weight=0.3)
        actions = [a for a in actions if a["priority_score"] >= 0.5]
        return self._run_simulation("burnout_prevention", state, actions)

    def _generate_simulated_actions(self, state: dict, exam_weight: float = 1.0) -> list[dict]:
        actions = []
        courses = state.get("courses", {})

        for overdue in courses.get("overdue_assignments", []):
            actions.append({
                "action_type": "complete_assignment",
                "target_engine": "initiative",
                "target_id": overdue.get("name", ""),
                "priority_score": 1.0,
                "reasoning": f"Overdue assignment: {overdue.get('name', '')} in {overdue.get('course', '')}",
                "expected_impact": 0.9,
            })

        for due in courses.get("due_today", []):
            actions.append({
                "action_type": "complete_assignment",
                "target_engine": "initiative",
                "target_id": due.get("name", ""),
                "priority_score": 0.9,
                "reasoning": f"Due today: {due.get('name', '')} in {due.get('course', '')}",
                "expected_impact": 0.8,
            })

        for exam in courses.get("upcoming_exams", []):
            days_left = exam.get("days_left", 30)
            if days_left <= 2:
                priority = min(1.0, 0.9 * exam_weight)
                actions.append({
                    "action_type": "exam_prep_urgent",
                    "target_engine": "study_guide",
                    "target_id": exam.get("name", ""),
                    "priority_score": round(priority, 2),
                    "reasoning": f"Urgent exam: {exam.get('name', '')} in {exam.get('course', '')} in {days_left} days",
                    "expected_impact": 0.9,
                })
            elif days_left <= 7:
                priority = min(0.85, 0.7 * exam_weight)
                actions.append({
                    "action_type": "exam_prep",
                    "target_engine": "study_guide",
                    "target_id": exam.get("name", ""),
                    "priority_score": round(priority, 2),
                    "reasoning": f"Exam approaching: {exam.get('name', '')} in {exam.get('course', '')} in {days_left} days",
                    "expected_impact": 0.7,
                })

        for goal in state.get("goals", []):
            if goal.get("is_stalled"):
                actions.append({
                    "action_type": "recover_goal",
                    "target_engine": "initiative",
                    "target_id": goal.get("id", ""),
                    "priority_score": 0.7,
                    "reasoning": f"Stalled goal: {goal.get('title', '')} at {goal.get('progress_pct', 0)}%",
                    "expected_impact": 0.6,
                })

        kg = state.get("knowledge_graph", {})
        if kg.get("average_skill_level", 3.0) < 2.0:
            actions.append({
                "action_type": "strengthen_foundations",
                "target_engine": "continuous_learning",
                "target_id": "foundations",
                "priority_score": 0.5,
                "reasoning": f"Knowledge gaps detected: avg skill {kg.get('average_skill_level', 0):.1f}/5.0",
                "expected_impact": 0.5,
            })

        for a in courses.get("upcoming_assignments", []):
            actions.append({
                "action_type": "complete_assignment",
                "target_engine": "initiative",
                "target_id": a.get("name", ""),
                "priority_score": round(max(0.3, 0.6 - a.get("days_left", 14) * 0.02), 2),
                "reasoning": f"Upcoming: {a.get('name', '')} in {a.get('course', '')} in {a.get('days_left', 0)} days",
                "expected_impact": 0.4,
            })

        actions.append({
            "action_type": "strengthen_foundations",
            "target_engine": "continuous_learning",
            "target_id": "general",
            "priority_score": 0.35,
            "reasoning": "Routine knowledge strengthening",
            "expected_impact": 0.3,
        })

        actions.sort(key=lambda a: -a["priority_score"])
        return actions

    def run_all_simulations(self) -> dict:
        results = {}
        results["exam_week"] = self.run_exam_week_simulation()
        results["free_week"] = self.run_free_week_simulation()
        results["overloaded_student"] = self.run_overloaded_student_simulation()
        results["burnout_prevention"] = self.run_burnout_prevention_simulation()
        return results

    def get_status(self) -> dict:
        return {
            "total_simulations_run": len(self._results),
            "latest_simulation": self._results[-1] if self._results else None,
            "available_simulations": ["exam_week", "free_week", "overloaded_student", "burnout_prevention"],
            "results": self._results[-5:],
        }
