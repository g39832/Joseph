"""
executive/cognitive_core/decision_engine.py
---------------------------------------------
Decision Engine — the "what should Joseph do next?" brain.
Takes full system state and produces a ranked list of actions
with priority scores (0-1), expected impact, reasoning, and
target engine routing.
"""

import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

PRIORITY_TIERS = {
    "overdue_deadline": 1.0,
    "due_today": 0.95,
    "exam_urgent": 0.9,
    "exam_approaching": 0.8,
    "stalled_goal": 0.75,
    "knowledge_gap": 0.65,
    "learning_opportunity": 0.55,
    "maintenance": 0.4,
    "exploration": 0.3,
    "low_value": 0.15,
}


class DecisionEngine:
    def __init__(self):
        self._last_state: Optional[dict] = None
        self._last_decisions: list[dict] = []

    def evaluate_state(self, state: dict) -> list[dict]:
        self._last_state = state
        actions = []
        self._gather_overdue_deadlines(state, actions)
        self._gather_due_today(state, actions)
        self._gather_exam_actions(state, actions)
        self._gather_stalled_goals(state, actions)
        self._gather_knowledge_gaps(state, actions)
        self._gather_learning_opportunities(state, actions)
        self._gather_maintenance(state, actions)
        actions.sort(key=lambda a: a["priority_score"], reverse=True)
        self._last_decisions = actions
        return actions

    def _gather_overdue_deadlines(self, state: dict, actions: list[dict]):
        courses = state.get("courses", {})
        for overdue in courses.get("overdue_assignments", []):
            actions.append({
                "action_type": "complete_assignment",
                "priority_score": PRIORITY_TIERS["overdue_deadline"],
                "expected_impact": "Prevents grade penalty",
                "reasoning": f"Overdue: {overdue.get('name', '')} for {overdue.get('course', '')}",
                "target_engine": "initiative",
                "target_id": f"{overdue.get('course', '')}:{overdue.get('name', '')}",
                "deadline_days": 0,
                "generated_at": datetime.now().isoformat(),
            })

    def _gather_due_today(self, state: dict, actions: list[dict]):
        courses = state.get("courses", {})
        for due in courses.get("due_today", []):
            actions.append({
                "action_type": "complete_assignment",
                "priority_score": PRIORITY_TIERS["due_today"],
                "expected_impact": "Meets deadline — prevents late penalty",
                "reasoning": f"Due today: {due.get('name', '')} for {due.get('course', '')}",
                "target_engine": "initiative",
                "target_id": f"{due.get('course', '')}:{due.get('name', '')}",
                "deadline_days": 0,
                "generated_at": datetime.now().isoformat(),
            })

    def _gather_exam_actions(self, state: dict, actions: list[dict]):
        courses = state.get("courses", {})
        for exam in courses.get("upcoming_exams", []):
            days = exam.get("days_left", 99)
            if isinstance(days, str):
                try:
                    days = int(days)
                except (ValueError, TypeError):
                    days = 99
            if days <= 3:
                actions.append({
                    "action_type": "exam_prep_urgent",
                    "priority_score": PRIORITY_TIERS["exam_urgent"],
                    "expected_impact": "Critical exam preparation",
                    "reasoning": f"Exam '{exam.get('name', '')}' in {days} day(s) — generate flashcards + study guide",
                    "target_engine": "study_guide",
                    "target_id": f"{exam.get('course', '')}:{exam.get('name', '')}",
                    "deadline_days": days,
                    "generated_at": datetime.now().isoformat(),
                })
            elif days <= 7:
                actions.append({
                    "action_type": "exam_prep",
                    "priority_score": PRIORITY_TIERS["exam_approaching"],
                    "expected_impact": "Steady exam preparation",
                    "reasoning": f"Exam '{exam.get('name', '')}' in {days} day(s) — recommend study sessions",
                    "target_engine": "study",
                    "target_id": f"{exam.get('course', '')}:{exam.get('name', '')}",
                    "deadline_days": days,
                    "generated_at": datetime.now().isoformat(),
                })

    def _gather_stalled_goals(self, state: dict, actions: list[dict]):
        goals = state.get("goals", [])
        for goal in goals:
            if goal.get("is_stalled"):
                actions.append({
                    "action_type": "recover_goal",
                    "priority_score": PRIORITY_TIERS["stalled_goal"],
                    "expected_impact": "Unblocks progress on important goal",
                    "reasoning": f"Goal '{goal.get('title', '')}' is stalled at {goal.get('progress_pct', 0)}%",
                    "target_engine": "initiative",
                    "target_id": goal.get("id", ""),
                    "deadline_days": goal.get("deadline_days", 99),
                    "generated_at": datetime.now().isoformat(),
                })

    def _gather_knowledge_gaps(self, state: dict, actions: list[dict]):
        kg = state.get("knowledge_graph", {})
        if kg.get("average_skill_level", 5) < 2.0:
            actions.append({
                "action_type": "strengthen_foundations",
                "priority_score": PRIORITY_TIERS["knowledge_gap"],
                "expected_impact": "Builds fundamental knowledge across curriculum",
                "reasoning": f"Low average skill ({kg.get('average_skill_level', 0):.1f}/5) across {kg.get('total_nodes', 0)} concepts",
                "target_engine": "continuous_learning",
                "target_id": "",
                "deadline_days": 99,
                "generated_at": datetime.now().isoformat(),
            })

    def _gather_learning_opportunities(self, state: dict, actions: list[dict]):
        cont = state.get("continuous_learning", {})
        if cont.get("cycles_completed", 0) < 3:
            actions.append({
                "action_type": "continuous_learning_cycle",
                "priority_score": PRIORITY_TIERS["learning_opportunity"],
                "expected_impact": "Generates new knowledge artifacts and flashcards",
                "reasoning": "Continuous learning has room to grow",
                "target_engine": "continuous_learning",
                "target_id": "",
                "deadline_days": 99,
                "generated_at": datetime.now().isoformat(),
            })
        mi = state.get("material_ingestion", {})
        if mi.get("total_documents", 0) > 0 and mi.get("total_flashcards", 0) < 3:
            actions.append({
                "action_type": "review_ingested_material",
                "priority_score": PRIORITY_TIERS["learning_opportunity"],
                "expected_impact": "Converts ingested documents into study artifacts",
                "reasoning": f"{mi.get('total_documents', 0)} documents ingested but only {mi.get('total_flashcards', 0)} flashcards — review needed",
                "target_engine": "material_ingestion",
                "target_id": "",
                "deadline_days": 99,
                "generated_at": datetime.now().isoformat(),
            })

    def _gather_maintenance(self, state: dict, actions: list[dict]):
        ws = state.get("workspace", {})
        if ws.get("total_snapshots", 0) < 1:
            actions.append({
                "action_type": "save_workspace",
                "priority_score": PRIORITY_TIERS["maintenance"],
                "expected_impact": "Preserves current workspace state",
                "reasoning": "No workspace snapshots exist yet",
                "target_engine": "workspace",
                "target_id": "",
                "deadline_days": 99,
                "generated_at": datetime.now().isoformat(),
            })

    def get_top_action(self, state: dict) -> Optional[dict]:
        actions = self.evaluate_state(state)
        if actions:
            return actions[0]
        return None

    def get_decisions_summary(self) -> dict:
        return {
            "total_actions_considered": len(self._last_decisions),
            "top_action": self._last_decisions[0] if self._last_decisions else None,
            "priority_distribution": self._priority_distribution(),
        }

    def _priority_distribution(self) -> dict:
        dist = {}
        for a in self._last_decisions:
            tier = "high" if a["priority_score"] >= 0.7 else "medium" if a["priority_score"] >= 0.4 else "low"
            dist[tier] = dist.get(tier, 0) + 1
        return dist

    def get_status(self) -> dict:
        return {
            "actions_pending": len(self._last_decisions),
            "top_priority": self._last_decisions[0]["priority_score"] if self._last_decisions else 0,
            "top_action_type": self._last_decisions[0]["action_type"] if self._last_decisions else "none",
        }
