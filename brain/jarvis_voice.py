"""
brain/jarvis_voice.py
---------------------
Always-on JARVIS duplex voice loop — Phase B of the JARVIS upgrade.

Wraps the lower-level `voice.voice_controller.VoiceController` into a
conversational loop that feels like talking to JARVIS:

    wake word ("Joseph")  →  TTS "Yes?"  →  listen  →  STT
        →  LLM (with memory + ambient context + personality)
        →  TTS speaks the reply sentence-by-sentence  →  back to listening

Key design points:
  - Non-blocking: all audio/LLM work runs on background threads
  - Ambient awareness: every spoken turn is enriched with environment context
  - Graceful degradation: if mic/STT/TTS are missing, start() returns False
    and the app keeps working text-only
  - One handle_text() entry point the UI, CLI, and API can all reuse

Usage:
    voice = JarvisVoiceLoop(llm=llm, memory=memory, personality=personality)
    voice.start()                       # begins listening for wake word
    voice.push_to_talk()                # manual trigger
    voice.handle_text("What's on my screen?")   # programmatic text
    voice.stop()

The UI may pass callbacks:
    JarvisVoiceLoop(..., on_text_display=ui_show_user, on_response=ui_show_ai)
"""

import logging
import re
import threading
import time
from typing import Callable, Optional

from configs.settings import settings

logger = logging.getLogger(__name__)

# Sentence boundary for streaming TTS
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


class JarvisVoiceLoop:
    """Always-on JARVIS-style duplex voice loop."""

    def __init__(
        self,
        llm=None,
        memory=None,
        personality=None,
        router=None,
        on_text_display: Optional[Callable[[str], None]] = None,
        on_response: Optional[Callable[[str], None]] = None,
        on_state_change: Optional[Callable[[str], None]] = None,
    ):
        self.llm = llm
        self.memory = memory
        self.personality = personality
        self.router = router
        self._on_text_display = on_text_display
        self._on_response = on_response
        self._on_state_change = on_state_change

        self._controller = None
        self._started = False
        self._last_state = "disabled"
        self._state_lock = threading.Lock()

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def start(self, push_to_talk: bool = False) -> bool:
        """Start the voice loop. Returns True if voice is active."""
        if self._started:
            return True
        try:
            from voice.voice_controller import VoiceController

            self._controller = VoiceController(
                on_text_callback=self.handle_text,
                on_state_change=self._on_state_change or self._emit_state,
            )
            started = self._controller.start(push_to_talk=push_to_talk)
            if started:
                self._started = True
                logger.info("JARVIS voice loop started (always-on)")
            else:
                logger.warning("JARVIS voice loop could not start — text-only mode")
            return started
        except Exception as e:
            logger.warning(f"JARVIS voice loop init failed: {e}")
            return False

    def stop(self) -> None:
        """Stop the voice loop cleanly."""
        if self._controller:
            try:
                self._controller.stop()
            except Exception as e:
                logger.debug(f"Voice stop error: {e}")
        self._started = False
        logger.info("JARVIS voice loop stopped")

    def push_to_talk(self) -> None:
        """Manually trigger listening (button/hotkey)."""
        if self._controller:
            self._controller.push_to_talk()

    @property
    def is_active(self) -> bool:
        return self._started and bool(self._controller)

    @property
    def tts(self):
        return self._controller.tts if self._controller else None

    @property
    def state(self):
        """Return the current VoiceState enum (matches VoiceController API)."""
        if not self._controller:
            return None
        return self._controller.state

    @property
    def state_name(self) -> str:
        s = self.state
        return s.value if s is not None else "disabled"

    def _emit_state(self, state) -> None:
        name = state.value if hasattr(state, "value") else str(state)
        with self._state_lock:
            self._last_state = name
        if self._on_state_change:
            try:
                self._on_state_change(state)
            except Exception as e:
                logger.debug(f"State callback error: {e}")

    # ------------------------------------------------------------------ #
    # Core text handling — reused by voice, UI, CLI, and API
    # ------------------------------------------------------------------ #

    def handle_text(self, text: str) -> str:
        """
        Full JARVIS pipeline for a single spoken/typed utterance.

        automation-first → LLM with memory + ambient context + personality
        → streams the reply to TTS → returns the final text.

        Returns the assistant's response string (or "" if none).
        """
        if not text or not text.strip():
            return ""
        text = text.strip()
        logger.info(f"JARVIS voice input: '{text}'")

        if self._on_text_display:
            try:
                self._on_text_display(text)
            except Exception as e:
                logger.debug(f"Text display callback error: {e}")

        # 1) Automation / tools first (via the router's auto-tool selector)
        if self.router:
            try:
                auto_tools = getattr(self.router, "_lazy_auto_tools", None)
                if auto_tools:
                    at = auto_tools()
                    if at and hasattr(at, "select_and_execute"):
                        result = at.select_and_execute(text)
                        if isinstance(result, dict) and result.get("result"):
                            self._emit_response(result["result"])
                            return result["result"]
            except Exception as e:
                logger.debug(f"Automation dispatch error: {e}")

        # 2) LLM reply
        if not self.llm:
            fallback = "My language model isn't available right now."
            self._emit_response(fallback)
            return fallback

        try:
            from brain.ambient_context import enrich_system_prompt
            from brain.prompts import get_system_prompt

            memory_context = ""
            messages = []
            if self.memory:
                try:
                    self.memory.add_user_message(text)
                    messages = self.memory.get_conversation_history()
                    memory_context = self.memory.get_context_for_llm(query=text)
                except Exception as e:
                    logger.debug(f"Memory update error: {e}")

            system_prompt = get_system_prompt(
                user_name=settings.USER_NAME,
                memory_context=memory_context,
            )
            system_prompt = enrich_system_prompt(system_prompt)

            # Accuracy Phase 2: learned style + honesty rule enrichment
            if self.router:
                try:
                    enrichment = self.router.get_prompt_enrichment(text)
                    if enrichment:
                        system_prompt += f"\n\n{enrichment}"
                except Exception as e:
                    logger.debug(f"Voice prompt enrichment error: {e}")

            full_response = ""
            tts_buffer = ""

            try:
                stream = self.llm.chat_stream(
                    messages=messages,
                    system_prompt=system_prompt,
                )
                for chunk in stream:
                    full_response += chunk
                    tts_buffer += chunk
                    if self._controller and self._controller.tts.is_available:
                        parts = SENTENCE_END.split(tts_buffer)
                        if len(parts) > 1:
                            for sentence in parts[:-1]:
                                sentence = sentence.strip()
                                if sentence and len(sentence) > 3:
                                    self._controller.tts.speak(sentence)
                            tts_buffer = parts[-1]
            except Exception as e:
                logger.error(f"Voice LLM stream error: {e}")
                full_response = full_response or "Sorry, something went wrong."

            if tts_buffer.strip() and self._controller and self._controller.tts.is_available:
                self._controller.tts.speak(tts_buffer.strip())

            if self.personality:
                full_response = self.personality.format_response(full_response)

            # Accuracy Phase 2: self-correction post-process
            if self.router:
                try:
                    full_response = self.router.post_process_response(
                        text,
                        full_response,
                        messages=messages,
                        system_prompt=system_prompt,
                    )
                except Exception as e:
                    logger.debug(f"Voice self-correction error: {e}")

            if self.memory and full_response:
                try:
                    self.memory.add_assistant_message(full_response)
                except Exception as e:
                    logger.debug(f"Memory assistant add error: {e}")

            self._emit_response(full_response)
            return full_response

        except Exception as e:
            logger.error(f"JARVIS voice handle error: {e}")
            error_msg = "Sorry, something went wrong."
            self._emit_response(error_msg)
            return error_msg

    def _emit_response(self, response: str) -> None:
        if self._on_response:
            try:
                self._on_response(response)
            except Exception as e:
                logger.debug(f"Response callback error: {e}")

    def get_status(self) -> dict:
        """Return voice-loop status for dashboards."""
        status = {
            "active": self.is_active,
            "state": self.state_name,
        }
        if self._controller:
            status["microphone"] = self._controller.audio.is_available
            status["tts"] = self._controller.tts.is_available
            status["stt"] = self._controller.stt.is_available
            status["wake_word"] = self._controller.wake_detector.is_available
        return status

    def __repr__(self) -> str:
        return f"JarvisVoiceLoop(active={self.is_active}, state={self.state})"
