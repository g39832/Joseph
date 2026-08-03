import logging
import threading
import time
from typing import Optional

from executive.goal_engine import GoalEngine
from executive.briefing_engine import BriefingEngine
from executive.proactivity_engine import ProactivityEngine
from executive.recommendation_store import RecommendationStore
from executive.college_mode import CollegeMode
from executive.context_engine import ContextEngine
from executive.study_guide_engine import StudyGuideEngine
from executive.focus_engine import FocusEngine
from executive.initiative_engine import InitiativeEngine
from executive.workspace_recovery import WorkspaceRecoveryEngine
from executive.semester_planner import SemesterPlanner
from executive.research_assistant import ResearchAssistant
from executive.engineering_copilot import EngineeringCopilot
from executive.life_areas import LifeAreaManager
from executive.companion_mode import CompanionMode
from executive.academic_intelligence import AcademicIntelligence
from executive.knowledge_vault import KnowledgeVault
from executive.continuous_learning_agent import ContinuousLearningAgent
from executive.course_preparation import CoursePreparation
from executive.learning_ingestion import LearningIngestion
from executive.knowledge.knowledge_graph import KnowledgeGraph
from executive.knowledge.web_curriculum import WebCurriculumIntelligence
from executive.knowledge.research_scheduler import BackgroundResearchScheduler
from executive.knowledge.material_ingestion import LectureMaterialIngestion
from executive.memory_agent import MemoryAgent
from executive.study_agent import StudyAgent
from executive.project_agent import ProjectAgent
from executive.research_agent import ResearchAgent
from executive.automation_agent import AutomationAgent
from executive.communication_agent import CommunicationAgent
from executive.cognitive_core import DecisionEngine, AutonomyScheduler, SelfImprovementEngine, CognitiveRouter
from executive.runtime import RuntimeModeManager, AutonomyBudgetManager, BehaviorScheduler, SimulationEngine
from executive.operating_modes import ModeManager, OperatingMode
from executive.observation_engine import ObservationEngine, Observation
from executive.notification_manager import NotificationManager, NotificationLevel, Notification
from executive.executive_settings import ExecutiveSettings

logger = logging.getLogger(__name__)


class ExecutiveAgent:
    def __init__(self, heartbeat_interval: int = 300):
        self._heartbeat_interval = heartbeat_interval
        self._running = False
        self._thread: Optional[threading.Thread] = None

        self.goal_engine = GoalEngine()
        self.recommendation_store = RecommendationStore()
        self.college_mode = CollegeMode()
        self.context_engine = ContextEngine()
        self.study_guide_engine = StudyGuideEngine()
        self.focus_engine = FocusEngine()
        self.initiative_engine = InitiativeEngine()

        self.workspace_recovery = WorkspaceRecoveryEngine()
        self.semester_planner = SemesterPlanner()
        self.research_assistant = ResearchAssistant()
        self.engineering_copilot = EngineeringCopilot()
        self.life_areas = LifeAreaManager()
        self.companion_mode = CompanionMode()

        self.academic_intelligence = AcademicIntelligence()
        self.knowledge_vault = KnowledgeVault()
        self.continuous_learning = ContinuousLearningAgent()
        self.course_preparation = CoursePreparation()
        self.learning_ingestion = LearningIngestion()

        self.knowledge_graph = KnowledgeGraph()
        self.web_curriculum = WebCurriculumIntelligence()
        self.research_scheduler = BackgroundResearchScheduler()
        self.material_ingestion = LectureMaterialIngestion()

        self.decision_engine = DecisionEngine()
        self.autonomy_scheduler = AutonomyScheduler()
        self.self_improvement = SelfImprovementEngine()
        self.cognitive_router = CognitiveRouter()

        self.runtime_mode = RuntimeModeManager()
        self.autonomy_budget = AutonomyBudgetManager()
        self.behavior_scheduler = BehaviorScheduler()
        self.simulation_engine = SimulationEngine()

        self.briefing_engine = BriefingEngine(goal_engine=self.goal_engine)
        self.proactivity_engine = ProactivityEngine()

        self._mode_manager = ModeManager(initial_mode=OperatingMode.JARVIS)
        self._observation_engine = ObservationEngine()
        self._notification_manager = NotificationManager()
        self._executive_settings = ExecutiveSettings()
        self._retrieval_engine = None
        self._retrieval_metrics = None

        self._study_agent_impl: Optional[StudyAgent] = None
        self._memory_agent: Optional[MemoryAgent] = None
        self._project_agent: Optional[ProjectAgent] = None
        self._research_agent: Optional[ResearchAgent] = None
        self._automation_agent: Optional[AutomationAgent] = None
        self._communication_agent: Optional[CommunicationAgent] = None

        self._wire_engines()

    def _wire_engines(self):
        self.study_guide_engine.wire(college=self.college_mode, recommendations=self.recommendation_store)
        self.initiative_engine.wire(
            goal_engine=self.goal_engine,
            college=self.college_mode,
            recommendations=self.recommendation_store,
        )
        self.focus_engine.wire_goal_engine(self.goal_engine)

        self.briefing_engine.register_college_mode(lambda: self.college_mode)
        self.briefing_engine.register_study_agent(lambda: self.study_agent)
        self.briefing_engine.register_initiative_engine(lambda: self.initiative_engine)
        self.briefing_engine.register_context_engine(lambda: self.context_engine)
        self.briefing_engine.register_focus_engine(lambda: self.focus_engine)

        self.proactivity_engine.register_college_mode(lambda: self.college_mode)
        self.proactivity_engine.register_goal_engine(lambda: self.goal_engine)

        self.workspace_recovery.wire_context_engine(self.context_engine)
        self.semester_planner.wire_college_mode(self.college_mode)
        self.engineering_copilot.wire(recommendations=self.recommendation_store)
        self.life_areas.wire_goal_engine(self.goal_engine)
        self.companion_mode.wire(
            context_engine=self.context_engine,
            proactivity_engine=self.proactivity_engine,
        )

        self.continuous_learning.wire(
            academic_intelligence=self.academic_intelligence,
            knowledge_vault=self.knowledge_vault,
        )
        self.course_preparation.wire(academic_intelligence=self.academic_intelligence)
        self.learning_ingestion.wire(
            academic_intelligence=self.academic_intelligence,
            knowledge_vault=self.knowledge_vault,
        )

        self.web_curriculum.wire(academic_intelligence=self.academic_intelligence)
        self.material_ingestion.wire(
            knowledge_graph=self.knowledge_graph,
            knowledge_vault=self.knowledge_vault,
        )
        self.research_scheduler.register_callback(self._research_scheduler_tick)

        self.cognitive_router.wire(
            decision_engine=self.decision_engine,
            autonomy_scheduler=self.autonomy_scheduler,
            self_improvement=self.self_improvement,
        )

    def _research_scheduler_tick(self) -> dict:
        try:
            if self.continuous_learning.should_run():
                result = self.continuous_learning.run_cycle()
                return {"cycle": True, "topics": result.get("topics_generated", 0)}
            self.web_curriculum.get_curriculum_summary()
            return {"cycle": True}
        except Exception as e:
            return {"cycle": False, "error": str(e)}

    @property
    def study_agent(self) -> StudyAgent:
        if self._study_agent_impl is None:
            self._study_agent_impl = StudyAgent()
            self._study_agent_impl.wire(
                college=self.college_mode,
                goals=self.goal_engine,
                recommendations=self.recommendation_store,
            )
        return self._study_agent_impl

    @property
    def memory_agent(self) -> MemoryAgent:
        if self._memory_agent is None:
            self._memory_agent = MemoryAgent()
        return self._memory_agent

    @property
    def project_agent(self) -> ProjectAgent:
        if self._project_agent is None:
            self._project_agent = ProjectAgent()
        return self._project_agent

    @property
    def research_agent(self) -> ResearchAgent:
        if self._research_agent is None:
            self._research_agent = ResearchAgent()
        return self._research_agent

    @property
    def automation_agent(self) -> AutomationAgent:
        if self._automation_agent is None:
            self._automation_agent = AutomationAgent()
        return self._automation_agent

    @property
    def communication_agent(self) -> CommunicationAgent:
        if self._communication_agent is None:
            self._communication_agent = CommunicationAgent()
        return self._communication_agent

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._heartbeat_loop, daemon=True, name="executive-heartbeat")
        self._thread.start()
        logger.info("Executive Agent started")

    def stop(self):
        self._running = False
        logger.info("Executive Agent stopped")

    @property
    def mode_manager(self) -> ModeManager:
        return self._mode_manager

    @property
    def observation_engine(self) -> ObservationEngine:
        return self._observation_engine

    @property
    def notification_manager(self) -> NotificationManager:
        return self._notification_manager

    @property
    def executive_settings(self) -> ExecutiveSettings:
        return self._executive_settings

    def set_mode(self, mode: str) -> dict:
        parsed = OperatingMode.from_string(mode)
        result = self._mode_manager.set_mode(parsed)
        behavior = self._mode_manager.get_behavior()
        self._notification_manager.set_max_level(
            NotificationLevel(behavior["max_notification_level"])
        )
        return result

    def get_operating_mode(self) -> str:
        return self._mode_manager.mode.value

    def scan_observations(self) -> list[Observation]:
        system_state = self._build_cognitive_state()
        system_state["courses"] = self.college_mode.get_academic_context()
        return self._observation_engine.scan(system_state)

    def get_pending_observations(self) -> list[Observation]:
        return self._observation_engine.get_pending_observations()

    def dismiss_observation(self, title: str) -> bool:
        return self._observation_engine.dismiss_observation(title)

    def _should_create_task(self, confidence: float, urgency: float, user_requested: bool = False) -> bool:
        if user_requested:
            return True
        if not self._mode_manager.can_create_tasks():
            if urgency > 0.8:
                return True
            if confidence > 0.90:
                return True
            return False
        return True

    def _filter_notification(self, level: NotificationLevel, title: str, message: str, source: str = "") -> Optional[Notification]:
        if not self._mode_manager.is_proactive() and level < NotificationLevel.IMPORTANT:
            return None
        return self._notification_manager.notify(level, title, message, source)

    def _heartbeat_loop(self):
        while self._running:
            try:
                self._tick()
            except Exception as e:
                logger.error(f"Executive heartbeat error: {e}")
            time.sleep(self._heartbeat_interval)

    def _evaluate_academic_state(self):
        try:
            self.study_agent.generate_study_recommendations()
        except Exception as e:
            logger.debug(f"Study recommendations error: {e}")
        try:
            throttled, reason = self.behavior_scheduler.should_throttle("study_guide_generation")
            if not throttled:
                self.study_guide_engine.scan_and_generate(threshold_days=7)
                self.behavior_scheduler.record_activity("study_guide_generation")
        except Exception as e:
            logger.debug(f"Study guide scan error: {e}")

    def _evaluate_goal_state(self):
        try:
            self.initiative_engine.create_recurring_tasks()
        except Exception as e:
            logger.debug(f"Recurring tasks error: {e}")
        try:
            self.initiative_engine.detect_stalled_and_recover()
        except Exception as e:
            logger.debug(f"Stalled recovery error: {e}")

    def _evaluate_context_state(self):
        try:
            self.context_engine.refresh()
        except Exception as e:
            logger.debug(f"Context refresh error: {e}")

    def _evaluate_workspace_state(self):
        try:
            self.workspace_recovery.save_snapshot(label="Heartbeat auto-save")
        except Exception as e:
            logger.debug(f"Workspace snapshot error: {e}")

    def _evaluate_semester_state(self):
        try:
            if len(self.college_mode.get_all_courses()) > 0:
                from datetime import date, timedelta
                start = date.today() - timedelta(days=30)
                end = date.today() + timedelta(days=90)
                self.semester_planner.forecast_workload(
                    "current", start, end,
                )
        except Exception as e:
            logger.debug(f"Semester forecast error: {e}")

    def _evaluate_companion_state(self):
        try:
            suggestions = self.companion_mode.generate_passive_suggestions()
            for s in suggestions:
                if not self._should_create_task(
                    confidence=s.get("confidence", 0.3),
                    urgency=s.get("urgency", 0.2),
                ):
                    continue
                self._filter_notification(
                    level=NotificationLevel.SUGGESTION,
                    title=s.get("type", "companion_suggestion"),
                    message=s.get("reason", s.get("suggestion", "")),
                    source="companion",
                )
        except Exception as e:
            logger.debug(f"Companion observation error: {e}")

    def _evaluate_academic_intelligence_state(self):
        try:
            self.academic_intelligence.get_curriculum_progress()
        except Exception as e:
            logger.debug(f"Academic intelligence eval error: {e}")

    def _evaluate_continuous_learning(self):
        try:
            throttled, reason = self.behavior_scheduler.should_throttle("continuous_learning_cycles")
            if throttled:
                logger.debug(f"Behavior scheduler throttled continuous learning: {reason}")
                return
            if self.continuous_learning.should_run():
                result = self.continuous_learning.run_cycle()
                if result.get("topics_generated", 0) > 0:
                    logger.info(f"Continuous learning: {result['topics_generated']} topics generated")
                    self.behavior_scheduler.record_activity("continuous_learning_cycles", {"topics": result["topics_generated"]})
        except Exception as e:
            logger.debug(f"Continuous learning error: {e}")

    def _evaluate_knowledge_state(self):
        try:
            throttled, reason = self.behavior_scheduler.should_throttle("knowledge_graph_updates")
            if throttled:
                logger.debug(f"Behavior scheduler throttled knowledge graph: {reason}")
            else:
                if self.knowledge_graph.get_status().get("total_nodes", 0) > 0:
                    self.behavior_scheduler.record_activity("knowledge_graph_updates")
            if self.research_scheduler.should_run():
                rs_throttled, rs_reason = self.behavior_scheduler.should_throttle("research_scheduler_cycles")
                if rs_throttled:
                    logger.debug(f"Behavior scheduler throttled research: {rs_reason}")
                    return
                self.research_scheduler.run_cycle()
                self.behavior_scheduler.record_activity("research_scheduler_cycles")
        except Exception as e:
            logger.debug(f"Knowledge state error: {e}")

    def _evaluate_runtime_state(self):
        try:
            mode = self.runtime_mode.get_mode()
            if mode == "OFF":
                logger.debug("Runtime mode OFF — skipping all cognitive evaluation")
                return {"mode": "OFF", "blocked": True}
            budget_status = self.autonomy_budget.get_status()
            if budget_status.get("any_hard_limit_hit"):
                logger.debug("Runtime budget hard limit hit — throttling cognitive evaluation")
            return {"mode": mode, "blocked": False, "budget": budget_status}
        except Exception as e:
            logger.debug(f"Runtime state error: {e}")
            return {"mode": "ACTIVE", "blocked": False}

    def _evaluate_cognitive_state(self):
        try:
            runtime = self._evaluate_runtime_state()
            if runtime.get("blocked"):
                return

            system_state = self._build_cognitive_state()

            candidates = self.decision_engine.evaluate_state(system_state)
            if not candidates:
                return

            top_action = candidates[0]
            can_run, mode_reason = self.runtime_mode.can_execute(top_action.get("action_type", ""))
            if not can_run:
                logger.debug(f"Runtime mode blocked: {mode_reason}")
                return

            budget_check = self.autonomy_budget.check_budget(top_action.get("action_type", ""))
            if not budget_check.get("allowed"):
                logger.debug(f"Budget blocked: {budget_check.get('reason', '')}")
                return

            routing = self.cognitive_router.route(system_state)
            if routing.get("executed") and routing.get("decided_action"):
                action = routing["decided_action"]
                logger.info(f"Cognitive core decided: {action['action_type']} (priority={action['priority_score']:.2f}) — {action['reasoning'][:80]}")
                self.autonomy_budget.record_usage(action.get("action_type", ""), action)
                self._execute_cognitive_action(action)
        except Exception as e:
            logger.debug(f"Cognitive state error: {e}")

    def _build_cognitive_state(self) -> dict:
        return {
            "goals": self.goal_engine.get_goals_for_recommendations(),
            "courses": self.college_mode.get_academic_context(),
            "focus": self.focus_engine.get_statistics(),
            "initiatives": self.initiative_engine.get_status(),
            "workspace": self.workspace_recovery.get_status(),
            "academic": self.academic_intelligence.get_status(),
            "continuous_learning": self.continuous_learning.get_status(),
            "knowledge_graph": self.knowledge_graph.get_status(),
            "material_ingestion": self.material_ingestion.get_status(),
        }

    def _execute_cognitive_action(self, action: dict):
        engine = action.get("target_engine", "")
        action_type = action.get("action_type", "")
        try:
            if engine == "initiative":
                if action_type == "complete_assignment":
                    # Follow through: surface the most urgent action as a
                    # critical notification so the user can act on it.
                    next_actions = self.initiative_engine.recommend_next_actions()
                    if next_actions:
                        top = next_actions[0]
                        self._filter_notification(
                            level=NotificationLevel.CRITICAL if top.get("urgency") == "critical" else NotificationLevel.IMPORTANT,
                            title=f"Action needed: {top['title'][:40]}",
                            message=top["suggested_next"],
                            source="cognitive:complete_assignment",
                        )
                    else:
                        logger.debug("complete_assignment: no pending actions to surface")
                elif action_type == "recover_goal":
                    self.initiative_engine.detect_stalled_and_recover()
            elif engine == "study_guide":
                if "exam" in action_type:
                    self.study_guide_engine.scan_and_generate(threshold_days=3)
            elif engine == "study":
                self.study_agent.generate_study_recommendations()
            elif engine == "continuous_learning":
                if self.continuous_learning.should_run():
                    self.continuous_learning.run_cycle()
            elif engine == "material_ingestion":
                # Follow through: report ingestion status so knowledge is used.
                status = self.material_ingestion.get_status()
                if status.get("total_documents", 0) > 0:
                    self._filter_notification(
                        level=NotificationLevel.SUGGESTION,
                        title="Knowledge ingested",
                        message=(
                            f"{status['total_documents']} documents ingested, "
                            f"{status['total_flashcards']} flashcards ready."
                        ),
                        source="cognitive:material_ingestion",
                    )
            elif engine == "workspace":
                self.workspace_recovery.save_snapshot(label="Cognitive auto-save")
        except Exception as e:
            logger.debug(f"Cognitive action execution failed: {e}")

    def _evaluate_opportunities(self):
        opportunities = self.proactivity_engine.evaluate()
        for opp in opportunities:
            if not self._should_create_task(
                confidence=opp.get("confidence", 0.5),
                urgency=opp.get("urgency", 0.0),
            ):
                continue
            n_level = NotificationLevel.CRITICAL if opp.get("urgency", 0) > 0.7 else NotificationLevel.IMPORTANT
            self._filter_notification(
                level=n_level,
                title=opp["type"],
                message=opp["reason"],
                source="proactivity",
            )

    def _tick(self):
        self._evaluate_academic_state()
        self._evaluate_goal_state()
        self._evaluate_context_state()
        self._evaluate_workspace_state()
        self._evaluate_semester_state()
        self._evaluate_companion_state()
        self._evaluate_academic_intelligence_state()
        self._evaluate_continuous_learning()
        self._evaluate_knowledge_state()
        self._evaluate_opportunities()
        self._evaluate_runtime_state()
        self._evaluate_cognitive_state()
        self._run_observation_scan()

    def _run_observation_scan(self):
        try:
            context = self._build_cognitive_state()
            context["courses"] = self.college_mode.get_academic_context()
            new_obs = self._observation_engine.scan(context)
            for obs in new_obs:
                n_level = NotificationLevel.CRITICAL if obs.urgency > 0.7 else (
                    NotificationLevel.IMPORTANT if obs.urgency > 0.4 else NotificationLevel.SUGGESTION
                )
                self._filter_notification(
                    level=n_level,
                    title=obs.title,
                    message=obs.detail,
                    source=f"observation:{obs.category}",
                )
        except Exception as e:
            logger.debug(f"Observation scan error: {e}")

    def generate_briefing(self) -> str:
        return self.briefing_engine.generate()

    def generate_daily_agenda(self) -> str:
        items = []
        actions = self.initiative_engine.recommend_next_actions()
        if actions:
            items.append("Priority Actions:")
            for a in actions[:5]:
                items.append(f"  - {a['suggested_next']}{a['deadline_info']}")
            items.append("")
        college_ctx = self.college_mode.get_academic_context()
        if college_ctx["due_today"]:
            items.append("Due Today:")
            for d in college_ctx["due_today"]:
                items.append(f"  - {d['name']} ({d['course']})")
            items.append("")
        if college_ctx["upcoming_assignments"]:
            items.append("Upcoming Assignments:")
            for a in college_ctx["upcoming_assignments"][:5]:
                items.append(f"  - {a['name']} ({a['course']}) — {a['days_left']} day(s)")
            items.append("")
        if college_ctx["upcoming_exams"]:
            items.append("Upcoming Exams:")
            for e in college_ctx["upcoming_exams"][:5]:
                items.append(f"  - {e['name']} ({e['course']}) — {e['days_left']} day(s)")
            items.append("")
        focus_stats = self.focus_engine.get_statistics()
        items.append(f"Focus: {focus_stats['today_minutes']}min today | {focus_stats['streak_days']} day streak")
        pending_recs = self.recommendation_store.get_pending_count()
        if pending_recs:
            items.append(f"Recommendations: {pending_recs} pending")
        life_balance = self.life_areas.get_balance_report()
        if life_balance.get("neglected_areas"):
            items.append(f"Neglected areas: {', '.join(life_balance['neglected_areas'])}")
        ws = self.workspace_recovery.get_latest_snapshot()
        if ws:
            items.append(f"Workspace snapshots: {self.workspace_recovery.get_status()['total_snapshots']} saved")
        eng = self.engineering_copilot.get_latest_report()
        if eng:
            items.append(f"Engineering: {eng['project_name']} — {eng.get('file_count', 0)} files")
        research_count = len(self.research_assistant.get_papers())
        if research_count:
            items.append(f"Research papers: {research_count}")
        return "\n".join(items)

    def get_cognitive_status(self) -> dict:
        return {
            "decision_engine": self.decision_engine.get_status(),
            "autonomy_scheduler": self.autonomy_scheduler.get_status(),
            "self_improvement": self.self_improvement.get_status(),
            "cognitive_router": self.cognitive_router.get_status(),
            "last_routing": self.cognitive_router.get_last_routing(),
        }

    def get_runtime_status(self) -> dict:
        return {
            "mode_manager": self.runtime_mode.get_status(),
            "autonomy_budget": self.autonomy_budget.get_status(),
            "behavior_scheduler": self.behavior_scheduler.get_status(),
            "simulation_engine": self.simulation_engine.get_status(),
        }

    def get_autonomy_usage(self) -> dict:
        return self.autonomy_budget.get_usage_report()

    def get_dashboard_data(self) -> dict:
        return {
            "goals": self.goal_engine.get_goals_for_recommendations(),
            "courses": self.college_mode.get_academic_context(),
            "recommendations": self.recommendation_store.get_active()[:10],
            "focus": self.focus_engine.get_statistics(),
            "initiatives": self.initiative_engine.get_status(),
            "context": self.context_engine.get_status(),
            "study_guides": self.study_guide_engine.get_status(),
            "briefing": self.generate_briefing(),
            "agenda": self.generate_daily_agenda(),
            "workspace": self.workspace_recovery.get_status(),
            "semester": self.semester_planner.get_status(),
            "research": self.research_assistant.get_status(),
            "engineering": self.engineering_copilot.get_status(),
            "life_areas": self.life_areas.get_status(),
            "companion": self.companion_mode.get_status(),
            "academic": self.academic_intelligence.get_status(),
            "continuous_learning": self.continuous_learning.get_status(),
            "course_preparation": self.course_preparation.get_status(),
            "learning_ingestion": self.learning_ingestion.get_status(),
            "knowledge_graph": self.knowledge_graph.get_status(),
            "web_curriculum": self.web_curriculum.get_status(),
            "research_scheduler": self.research_scheduler.get_status(),
            "material_ingestion": self.material_ingestion.get_status(),
            "cognitive_core": self.get_cognitive_status(),
            "runtime": self.get_runtime_status(),
            "operating_mode": self._mode_manager.get_status(),
            "observations": self._observation_engine.get_status(),
            "notifications": self._notification_manager.get_status(),
            "settings": self._executive_settings.to_dict(),
            "retrieval_metrics": self._retrieval_metrics.get_summary() if self._retrieval_metrics else None,
        }

    def get_status(self) -> dict:
        return {
            "running": self._running,
            "heartbeat_interval": self._heartbeat_interval,
            "proactivity": self.proactivity_engine.get_stats(),
            "recommendations_pending": self.recommendation_store.get_pending_count(),
            "courses": len(self.college_mode.get_all_courses()),
            "focus": self.focus_engine.get_statistics(),
            "initiatives": self.initiative_engine.get_status(),
            "study_guides": self.study_guide_engine.get_status(),
            "workspace": self.workspace_recovery.get_status(),
            "semester": self.semester_planner.get_status(),
            "research_assistant": self.research_assistant.get_status(),
            "engineering": self.engineering_copilot.get_status(),
            "life_areas": self.life_areas.get_status(),
            "companion": self.companion_mode.get_status(),
            "academic": self.academic_intelligence.get_status(),
            "continuous_learning": self.continuous_learning.get_status(),
            "course_preparation": self.course_preparation.get_status(),
            "learning_ingestion": self.learning_ingestion.get_status(),
            "knowledge_vault": self.knowledge_vault.get_statistics(),
            "knowledge_graph": self.knowledge_graph.get_status(),
            "web_curriculum": self.web_curriculum.get_status(),
            "research_scheduler": self.research_scheduler.get_status(),
            "material_ingestion": self.material_ingestion.get_status(),
            "cognitive_core": self.get_cognitive_status(),
            "runtime": self.get_runtime_status(),
            "agents": {
                "study": self._study_agent_impl.status() if self._study_agent_impl else {"initialized": False},
                "memory": self._memory_agent.status() if self._memory_agent else {"initialized": False},
                "project": self._project_agent.status() if self._project_agent else {"initialized": False},
                "research": self._research_agent.status() if self._research_agent else {"initialized": False},
                "automation": self._automation_agent.status() if self._automation_agent else {"initialized": False},
                "communication": self._communication_agent.status() if self._communication_agent else {"initialized": False},
            },
            "operating_mode": self._mode_manager.get_status(),
            "observations": self._observation_engine.get_status(),
            "notifications": self._notification_manager.get_status(),
            "settings": self._executive_settings.to_dict(),
        }
