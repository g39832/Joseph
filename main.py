"""
main.py
--------
JOSEPH AI Assistant — Entry Point

Run modes:
    python main.py          → Desktop GUI (default)
    python main.py --cli    → Terminal CLI interface

Phase 7: JARVIS Experience Refactor
  - Operating modes: Assistant, Executive, JARVIS (default)
  - Observation Engine replaces recommendation spam
  - Notification levels: Silent, Suggestion, Important, Critical
  - Consolidated 4-tab dashboard
  - Executive settings for proactive/notification/autonomous levels
"""

import logging
import sys
import threading
import time

# ------------------------------------------------------------------ #
# Step 1: Setup logging FIRST
# ------------------------------------------------------------------ #
from configs.logging_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

# ------------------------------------------------------------------ #
# Step 2: Import everything else
# ------------------------------------------------------------------ #
from brain.llm_interface import LLMInterface
from brain.personality import PersonalityEngine
from brain.prompts import get_system_prompt
from configs.settings import settings
from memory.memory_manager import MemoryManager
from brain.orchestrator import create_router
from executive.executive_agent import ExecutiveAgent

# Phase 7: advanced capability engines
from brain.activity_tracker import ActivityTracker
from brain.project_awareness import ProjectAwareness
from brain.insight_engine import InsightEngine
from brain.research_workspace import ResearchWorkspace
from brain.followup_engine import FollowUpEngine
from brain.ambient_intelligence import AmbientIntelligence

# Phase 8: Personal Operating System
from brain.workspace_manager import WorkspaceManager
from brain.project_commander import ProjectCommander
from brain.roadmap_engine import RoadmapEngine
from brain.weekly_review import WeeklyReview
from brain.briefing_v2 import BriefingV2
from brain.project_memory import ProjectMemory
from brain.research_pipeline import ResearchPipeline
from brain.learning_companion import LearningCompanion
from brain.decision_history import DecisionHistory
from brain.continuity_engine import ContinuityEngine
from brain.memory_consolidation import MemoryConsolidationEngine

# Phase X: Cognitive Architecture
from brain.cognitive_router import CognitiveRouter, CognitivePath, quality_check
from brain.memory_relevance import MemoryRelevanceEngine
from brain.smart_cache import SmartCache

# Phase 11: Retrieval Engine
from brain.retrieval_engine import RetrievalEngine
from brain.retrieval_metrics import RetrievalMetrics

# Phase 9: Vision, Document Intelligence, Computer Awareness
from brain.document_intelligence import DocumentIntelligence
from brain.vision_engine import VisionEngine
from brain.paper_analyzer import PaperAnalyzer
from brain.screen_awareness import ScreenAwareness
from brain.code_vision import CodeVision
from brain.diagram_analyzer import DiagramAnalyzer
from brain.multimodal_memory import MultimodalMemory
from brain.background_research import BackgroundResearch

# Phase B/C: JARVIS upgrade — voice loop + ambient awareness
from brain.jarvis_voice import JarvisVoiceLoop
from brain.ambient_context import register_providers as register_ambient_providers

# Production hardening: automated data backups + integrity checks
from brain.data_backup import DataBackup

# Phase 2 accuracy: task-routed model selection (fast vs smart vs code)
from brain.multi_model import MultiModelRouter


def run_gui(
    llm: LLMInterface,
    memory: MemoryManager,
    personality: PersonalityEngine,
    router=None,
    activity_tracker=None,
    project_awareness=None,
    insight_engine=None,
    research_workspace=None,
    followup_engine=None,
    ambient_intel=None,
    workspace_manager=None,
    project_commander=None,
    roadmap_engine=None,
    weekly_review=None,
    briefing_v2=None,
    project_memory=None,
    research_pipeline=None,
    learning_companion=None,
    decision_history=None,
    continuity_engine=None,
    consolidation_engine=None,
    document_intelligence=None,
    vision_engine=None,
    paper_analyzer=None,
    screen_awareness=None,
    code_vision=None,
    diagram_analyzer=None,
    multimodal_memory=None,
    background_research=None,
    cognitive_router=None,
    memory_relevance=None,
    smart_cache=None,
    executive=None,
    retrieval_engine=None,
    retrieval_metrics=None,
    jarvis_voice=None,
    multi_model_router=None,
    backup=None,
):
    """Launch the desktop GUI."""
    try:
        from ui.app import JosephApp
        app = JosephApp(
            llm=llm,
            memory=memory,
            personality=personality,
            router=router,
            multi_model_router=multi_model_router,
            backup=backup,
            activity_tracker=activity_tracker,
            project_awareness=project_awareness,
            insight_engine=insight_engine,
            research_workspace=research_workspace,
            followup_engine=followup_engine,
            ambient_intel=ambient_intel,
            workspace_manager=workspace_manager,
            project_commander=project_commander,
            roadmap_engine=roadmap_engine,
            weekly_review=weekly_review,
            briefing_v2=briefing_v2,
            project_memory=project_memory,
            research_pipeline=research_pipeline,
            learning_companion=learning_companion,
            decision_history=decision_history,
            continuity_engine=continuity_engine,
            consolidation_engine=consolidation_engine,
            document_intelligence=document_intelligence,
            vision_engine=vision_engine,
            paper_analyzer=paper_analyzer,
            screen_awareness=screen_awareness,
            code_vision=code_vision,
            diagram_analyzer=diagram_analyzer,
            multimodal_memory=multimodal_memory,
            executive=executive,
            jarvis_voice=jarvis_voice,
        )
        app.mainloop()
    except ImportError as e:
        logger.error(f"GUI failed to import: {e}")
        print(f"\nGUI unavailable: {e}")
        print("Falling back to CLI. Run with --cli to skip this message.\n")
        run_cli(
            llm, memory, personality,
            continuity_engine=continuity_engine,
            consolidation_engine=consolidation_engine,
        )

def run_cli(
    llm: LLMInterface,
    memory: MemoryManager,
    personality: PersonalityEngine,
    continuity_engine=None,
    consolidation_engine=None,
    cognitive_router=None,
    memory_relevance=None,
    smart_cache=None,
    retrieval_engine=None,
    retrieval_metrics=None,
):
    """Launch the terminal CLI interface with cognitive routing."""
    from ui.cli_interface import CLIInterface

    cli = CLIInterface()
    memory.start_session()
    if continuity_engine:
        continuity_engine.record_session_start()

    cli.show_welcome(memory_status=memory.format_status())
    cli.show_joseph_response(personality.get_greeting())

    logger.info("CLI chat loop started (Phase X cognitive routing)")

    while True:
        try:
            user_input = cli.get_user_input()
            if not user_input:
                continue

            command, argument = cli.parse_command(user_input)

            if command:
                if command in ("quit", "exit", "bye"):
                    break
                elif command == "help":
                    cli.show_help()
                elif command == "memory":
                    cli.show_memory_info(memory.format_status())
                elif command == "facts":
                    cli.show_facts(memory.long_term.get_all_facts())
                elif command == "clear":
                    memory.short_term.clear()
                    cli.show_system_message("Conversation history cleared.")
                elif command == "status":
                    cli.show_system_message(
                        memory.format_status() + "\n" + personality.get_session_summary()
                    )
                elif command == "remember" and argument:
                    memory.save_explicit_memory(argument)
                    cli.show_success(f"Saved to memory: {argument}")
                elif command == "search" and argument:
                    results = memory.search(argument)
                    cli.show_memories(
                        results.get("semantic_results") or results.get("keyword_results", [])
                    )
                else:
                    cli.show_error(f"Unknown command: /{command}. Type /help.")
                continue

            memory.add_user_message(user_input)
            request_start = time.perf_counter()

            decision = cognitive_router.classify(user_input, llm_interface=llm) if cognitive_router else None
            depth = decision.response_depth if decision else 0.5
            path = decision.path if decision else CognitivePath.FAST

            # Phase X: Build memory context with relevance engine + smart cache
            _cache_key = f"memctx:{user_input[:50]}"
            if smart_cache:
                memory_context = smart_cache.get_memory(_cache_key)
            if not memory_context:
                memory_context = memory.get_context_for_llm(query=user_input)
                if memory_relevance and depth >= 0.4:
                    try:
                        raw_search = memory.search(user_input)
                        semantic = raw_search.get("semantic_results") or []
                        if len(semantic) > 2:
                            ranked = memory_relevance.rank_memories(
                                query=user_input,
                                semantic_results=semantic,
                                active_project=getattr(memory, '_active_project', None),
                            )
                            selected = memory_relevance.select_top(
                                ranked,
                                max_items=3 if depth < 0.5 else 5,
                                max_estimate_chars=int(depth * 2000),
                            )
                            ranked_text = memory_relevance.format_for_prompt(selected)
                            if ranked_text:
                                memory_context = f"{memory_context}\n\n## Ranked Memories\n{ranked_text}"
                    except Exception:
                        pass
                if smart_cache:
                    smart_cache.set_memory(_cache_key, memory_context, ttl=120)

            depth_instruction = cognitive_router.get_depth_instruction(decision) if cognitive_router else ""
            path_instruction = cognitive_router.get_path_instruction(decision) if cognitive_router else ""
            if depth_instruction or path_instruction:
                instr = "\n".join(filter(None, [depth_instruction, path_instruction]))
                memory_context = f"{memory_context}\n\n{instr}" if memory_context else instr

            system_prompt = get_system_prompt(
                user_name=settings.USER_NAME,
                memory_context=memory_context,
            )
            messages = memory.get_conversation_history()

            cli.start_joseph_response()
            full_response = ""

            try:
                for chunk in llm.chat_stream(messages=messages, system_prompt=system_prompt):
                    cli.print_stream_chunk(chunk)
                    full_response += chunk
            except (ConnectionError, ValueError) as e:
                cli.end_joseph_response()
                cli.show_error(str(e))
                memory.short_term._messages.pop() if memory.short_term._messages else None
                continue

            cli.end_joseph_response()
            final_response = personality.format_response(full_response)
            final_response = quality_check(final_response, user_input)

            memory.add_assistant_message(final_response)
            latency_ms = (time.perf_counter() - request_start) * 1000

            if decision is not None:
                decision.latency.total_ms = latency_ms
                decision.latency.llm_ms = latency_ms * 0.7

            try:
                memory.extract_and_save_facts(user_input, llm)
                memory.maybe_summarize(llm)
            except Exception:
                pass

            if continuity_engine:
                try:
                    continuity_engine.record_turn(user_input, final_response)
                except Exception:
                    pass

            if consolidation_engine:
                try:
                    consolidation_engine.consolidate_conversation(
                        user_messages=[user_input],
                        assistant_messages=[final_response],
                        session_id=memory.session_id,
                    )
                except Exception:
                    pass

        except KeyboardInterrupt:
            print()
            cli.show_system_message("Use /quit to exit.")
        except Exception as e:
            logger.exception(f"CLI loop error: {e}")

    if continuity_engine:
        continuity_engine.record_session_end()
    try:
        memory.end_session()
    except Exception:
        pass

    if consolidation_engine and memory.short_term.total_added >= 2:
        try:
            summary = memory.short_term.get_conversation_text()[:500]
            consolidation_engine.consolidate_session_end(
                session_id=memory.session_id,
                summary=summary,
                message_count=memory.short_term.total_added,
            )
        except Exception:
            pass

    from ui.cli_interface import CLIInterface
    CLIInterface().show_goodbye()


def main():
    """Main startup sequence."""
    logger.info("=" * 60)
    logger.info(f"Starting {settings.JOSEPH_NAME} v1.0 — Phase 7")
    logger.info("=" * 60)

    settings.ensure_directories()

    # Parse args
    use_cli = "--cli" in sys.argv

    # Initialize core components
    llm = LLMInterface()
    memory = MemoryManager()
    personality = PersonalityEngine()

    # Executive System: goal-driven proactive companion
    executive = ExecutiveAgent(heartbeat_interval=300)
    if hasattr(settings, 'OPERATING_MODE') and settings.OPERATING_MODE:
        executive.set_mode(settings.OPERATING_MODE)
    executive.start()
    logger.info(f"Executive Agent: heartbeat started (mode={executive.get_operating_mode()})")

    # Crash resilience: watchdog restarts the executive heartbeat if it dies
    def _executive_watchdog():
        while True:
            time.sleep(30)
            try:
                if not executive._thread or not executive._thread.is_alive():
                    logger.warning("Executive heartbeat thread died — restarting")
                    executive.start()
            except Exception as e:
                logger.warning(f"Executive watchdog error: {e}")

    threading.Thread(target=_executive_watchdog, daemon=True, name="executive-watchdog").start()

    # Phase X: Cognitive Architecture (initialized early so all subsystems can use it)
    cognitive_router = CognitiveRouter()
    memory_relevance = MemoryRelevanceEngine()
    smart_cache = SmartCache()
    logger.info("Phase X: Cognitive architecture initialized")

    # Phase 6: assistant router (orchestration layer)
    router = create_router(llm=llm, memory=memory,
                          memory_relevance=memory_relevance, smart_cache=smart_cache)
    logger.info("Phase 6: AssistantRouter created")

    # Phase 7: advanced capability engines
    activity_tracker = ActivityTracker()
    insight_engine = InsightEngine(activity_tracker=activity_tracker)
    research_workspace = ResearchWorkspace()
    followup_engine = FollowUpEngine(
        research_workspace=research_workspace,
    )
    ambient_intel = AmbientIntelligence(
        activity_tracker=activity_tracker,
    )
    project_awareness = ProjectAwareness()
    logger.info("Phase 7: Capability engines initialized")

    # Phase 8: Personal Operating System
    decision_history = DecisionHistory()
    workspace_manager = WorkspaceManager(
        research_workspace=research_workspace,
    )
    project_commander = ProjectCommander(
        workspace_manager=workspace_manager,
    )
    roadmap_engine = RoadmapEngine(
        workspace_manager=workspace_manager,
    )
    weekly_review = WeeklyReview(
        workspace_manager=workspace_manager,
        project_commander=project_commander,
        activity_tracker=activity_tracker,
        insight_engine=insight_engine,
        research_workspace=research_workspace,
    )
    briefing_v2 = BriefingV2(
        workspace_manager=workspace_manager,
        project_commander=project_commander,
        weekly_review=weekly_review,
        activity_tracker=activity_tracker,
        insight_engine=insight_engine,
        research_workspace=research_workspace,
    )
    project_memory = ProjectMemory(
        memory_manager=memory,
        workspace_manager=workspace_manager,
        project_store=None,
    )
    research_pipeline = ResearchPipeline(
        research_workspace=research_workspace,
    )
    learning_companion = LearningCompanion(
        roadmap_engine=roadmap_engine,
        workspace_manager=workspace_manager,
    )
    continuity_engine = ContinuityEngine(
        workspace_manager=workspace_manager,
        project_commander=project_commander,
        activity_tracker=activity_tracker,
        decision_history=decision_history,
    )
    consolidation_engine = MemoryConsolidationEngine()
    logger.info(f"Memory consolidation loaded: {consolidation_engine.memory_count} memories")

    # Phase 9: Vision, Document Intelligence, Computer Awareness
    document_intelligence = DocumentIntelligence()
    vision_engine = VisionEngine()
    paper_analyzer = PaperAnalyzer(
        document_intelligence=document_intelligence,
        research_workspace=research_workspace,
    )
    screen_awareness = ScreenAwareness()
    code_vision = CodeVision(vision_engine=vision_engine)
    diagram_analyzer = DiagramAnalyzer(vision_engine=vision_engine)
    multimodal_memory = MultimodalMemory()
    background_research = BackgroundResearch(
        llm=llm,
        research_workspace=research_workspace,
        research_pipeline=research_pipeline,
    )
    logger.info("Phase 9: Vision/Document engines initialized")

    # Phase 11: Retrieval Engine — unified search across all JOSEPH knowledge
    retrieval_metrics = RetrievalMetrics()
    retrieval_engine = RetrievalEngine(
        memory=memory,
        chroma_store=getattr(memory, 'chroma', None),
        goal_engine=executive.goal_engine,
        college_mode=executive.college_mode,
        knowledge_vault=executive.knowledge_vault,
        knowledge_graph=executive.knowledge_graph,
        research_workspace=research_workspace,
        notes_manager=getattr(executive, 'notes_manager', None),
        project_awareness=project_awareness,
        study_guide_engine=executive.study_guide_engine,
        workspace_recovery=executive.workspace_recovery,
        material_ingestion=executive.material_ingestion,
        continuous_learning=executive.continuous_learning,
    )
    executive._retrieval_engine = retrieval_engine
    executive._retrieval_metrics = retrieval_metrics
    router.set_retrieval_engine(retrieval_engine, retrieval_metrics)
    router.set_executive(executive)
    logger.info("Phase 11: Retrieval Engine initialized")

    # Phase 2 accuracy: task-routed model selection
    multi_model_router = MultiModelRouter(llm_interface=llm)
    logger.info(f"Phase 2: Multi-model routing active: {multi_model_router}")

    # Phase B/C: JARVIS voice loop + ambient awareness providers
    jarvis_voice = JarvisVoiceLoop(
        llm=llm,
        memory=memory,
        personality=personality,
        router=router,
    )
    from brain.clipboard_monitor import clipboard_monitor

    def _ambient_clipboard() -> str:
        try:
            item = clipboard_monitor.get_last()
            return item.content if item else ""
        except Exception:
            return ""

    register_ambient_providers(
        active_window=lambda: (screen_awareness.get_active_window_info() if screen_awareness else {}),
        clipboard=_ambient_clipboard,
        focus=lambda: (executive.focus_engine.get_statistics() if executive else {}),
    )
    logger.info("Phase B/C: JARVIS voice loop + ambient awareness initialized")

    # Production: data integrity pre-start check + scheduled backups
    backup = None
    if settings.BACKUP_ENABLED:
        backup = DataBackup()
        report = backup.pre_start_check()
        if report.get("restored"):
            logger.warning(f"Data recovery: restored {report['restored']} from backup")
        elif report.get("status") != "ok":
            logger.warning(f"Data integrity degraded: {report.get('problems')}")
        backup.start_scheduler(
            interval_hours=settings.BACKUP_INTERVAL_HOURS,
            keep=settings.BACKUP_KEEP,
        )
        logger.info("Production backup system started")

    # Health check
    if use_cli:
        from ui.cli_interface import CLIInterface
        cli = CLIInterface()
        cli.show_system_message(f"Connecting to Ollama ({settings.OLLAMA_BASE_URL})...")
        if not llm.health_check():
            cli.show_error(
                f"Cannot connect to Ollama or model '{settings.OLLAMA_MODEL}' not found.\n"
                f"  1. Ollama should be running automatically on Windows.\n"
                f"  2. Pull the model: ollama pull {settings.OLLAMA_MODEL}"
            )
            sys.exit(1)
        cli.show_success(f"Connected to {llm.get_active_model()}")
    else:
        if not llm.health_check():
            # Show error in a simple popup if GUI fails before launching
            try:
                import customtkinter as ctk
                import tkinter.messagebox as mb
                root = ctk.CTk()
                root.withdraw()
                mb.showerror(
                    "JOSEPH — Connection Error",
                    f"Cannot connect to Ollama.\n\n"
                    f"Make sure Ollama is installed and the model is pulled:\n"
                    f"  ollama pull {settings.OLLAMA_MODEL}\n\n"
                    f"Ollama runs automatically on Windows after install.",
                )
                root.destroy()
            except Exception:
                print(f"ERROR: Cannot connect to Ollama. Run: ollama pull {settings.OLLAMA_MODEL}")
            sys.exit(1)

    # Generate startup briefing
    try:
        briefing = executive.generate_briefing()
        logger.info(f"Daily Briefing:\n{briefing[:500]}")
    except Exception as e:
        logger.debug(f"Briefing generation skipped: {e}")

    # Launch
    if use_cli:
        run_cli(
            llm, memory, personality,
            continuity_engine=continuity_engine,
            consolidation_engine=consolidation_engine,
            cognitive_router=cognitive_router,
            memory_relevance=memory_relevance,
            smart_cache=smart_cache,
            retrieval_engine=retrieval_engine,
            retrieval_metrics=retrieval_metrics,
        )
    else:
        run_gui(
            llm, memory, personality,
            router=router,
            activity_tracker=activity_tracker,
            project_awareness=project_awareness,
            insight_engine=insight_engine,
            research_workspace=research_workspace,
            followup_engine=followup_engine,
            ambient_intel=ambient_intel,
            workspace_manager=workspace_manager,
            project_commander=project_commander,
            roadmap_engine=roadmap_engine,
            weekly_review=weekly_review,
            briefing_v2=briefing_v2,
            project_memory=project_memory,
            research_pipeline=research_pipeline,
            learning_companion=learning_companion,
            decision_history=decision_history,
            continuity_engine=continuity_engine,
            consolidation_engine=consolidation_engine,
            document_intelligence=document_intelligence,
            vision_engine=vision_engine,
            paper_analyzer=paper_analyzer,
            screen_awareness=screen_awareness,
            code_vision=code_vision,
            diagram_analyzer=diagram_analyzer,
            multimodal_memory=multimodal_memory,
            background_research=background_research,
            cognitive_router=cognitive_router,
            memory_relevance=memory_relevance,
            smart_cache=smart_cache,
            executive=executive,
            retrieval_engine=retrieval_engine,
            retrieval_metrics=retrieval_metrics,
            jarvis_voice=jarvis_voice,
            multi_model_router=multi_model_router,
            backup=backup,
        )

    executive.stop()
    logger.info(f"{settings.JOSEPH_NAME} shutdown complete.")


if __name__ == "__main__":
    main()
