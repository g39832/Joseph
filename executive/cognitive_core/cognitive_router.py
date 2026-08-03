"""
executive/cognitive_core/cognitive_router.py
----------------------------------------------
Cognitive Router — the unified decision pipeline.
Routes all system actions through:
  decision_engine → autonomy_scheduler → execution layer

This replaces fragmented decision logic across engines and
provides a single "what matters next" entry point.
"""

import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class CognitiveRouter:
    def __init__(self):
        self._decision_engine = None
        self._autonomy_scheduler = None
        self._self_improvement = None
        self._last_routing: Optional[dict] = None

    def wire(self, decision_engine=None, autonomy_scheduler=None,
             self_improvement=None):
        self._decision_engine = decision_engine
        self._autonomy_scheduler = autonomy_scheduler
        self._self_improvement = self_improvement

    def route(self, system_state: dict) -> dict:
        if not self._decision_engine:
            return {"error": "Decision engine not wired", "decided_action": None}

        decisions = self._decision_engine.evaluate_state(system_state)
        if not decisions:
            result = {
                "decided_action": None,
                "reasoning": "No actionable items from system state",
                "executed": False,
                "next_check": "default_interval",
            }
            self._last_routing = result
            return result

        for action in decisions:
            if self._autonomy_scheduler:
                allowed, reason = self._autonomy_scheduler.should_execute(action)
                if allowed:
                    self._autonomy_scheduler.record_execution(action)
                    result = {
                        "decided_action": action,
                        "reasoning": action.get("reasoning", ""),
                        "executed": True,
                        "cooldown_respected": True,
                    }
                    self._last_routing = result
                    if self._self_improvement:
                        self._self_improvement.record_cycle()
                    return result
                else:
                    logger.debug(f"Action suppressed: {reason}")
                    continue
            else:
                result = {
                    "decided_action": action,
                    "reasoning": action.get("reasoning", ""),
                    "executed": True,
                    "cooldown_respected": False,
                }
                self._last_routing = result
                if self._self_improvement:
                    self._self_improvement.record_cycle()
                return result

        result = {
            "decided_action": None,
            "reasoning": "All actions suppressed by scheduler",
            "executed": False,
            "next_check": "cooloff",
        }
        self._last_routing = result
        return result

    def record_outcome(self, action_type: str, success: bool):
        if not self._self_improvement:
            return
        if action_type in ("recommendation", "study_recommendation"):
            self._self_improvement.record_recommendation_outcome(success)
        elif action_type in ("goal", "recover_goal"):
            self._self_improvement.record_goal_outcome(success)
        elif action_type == "study_session":
            self._self_improvement.record_study_session(success)

    def get_last_routing(self) -> Optional[dict]:
        return self._last_routing

    def get_status(self) -> dict:
        return {
            "wired": all([
                self._decision_engine is not None,
                self._autonomy_scheduler is not None,
                self._self_improvement is not None,
            ]),
            "last_routing": self._last_routing.get("decided_action", {}).get("action_type", "none")
                           if self._last_routing else "never",
            "decision_engine_wired": self._decision_engine is not None,
            "autonomy_scheduler_wired": self._autonomy_scheduler is not None,
            "self_improvement_wired": self._self_improvement is not None,
        }
