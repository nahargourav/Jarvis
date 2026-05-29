"""
Jarvis V-01 — Main Entry Point

Wires all modules together and runs the voice assistant pipeline:
Wake Word → Audio Capture → STT → NLU → Execute → TTS → Repeat

Usage:
    python -m src.main
    python src/main.py
"""

from __future__ import annotations

import asyncio
import logging
import signal
import sys
from pathlib import Path

# Ensure project root is in path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.core.event_bus import EventBus
from src.core.state_machine import StateMachine, State
from src.core.config_manager import ConfigManager
from src.core.resource_monitor import ResourceMonitor
from src.core.performance_tracker import PerformanceTracker
from src.core.safety_sandbox import SafetySandbox

from src.audio.wake_word import WakeWordDetector
from src.audio.audio_capture import AudioCapture

from src.stt.stt_manager import STTManager
from src.nlu.nlu_manager import NLUManager
from src.tts.tts_manager import TTSManager

from src.context.hot_cache import HotCache
from src.context.context_manager import ContextManager

logger = logging.getLogger("jarvis")


class Jarvis:
    """
    Main Jarvis application — orchestrates all modules.
    """

    def __init__(self) -> None:
        # Load configuration
        self.config = ConfigManager()

        # Setup logging
        self._setup_logging()

        logger.info("=" * 60)
        logger.info("  JARVIS V-01 — Starting up")
        logger.info("=" * 60)

        # Core systems
        self.event_bus = EventBus()
        self.state_machine = StateMachine(self.event_bus)
        self.perf_tracker = PerformanceTracker()
        self.resource_monitor = ResourceMonitor(
            self.event_bus,
            max_ram_mb=self.config.get("resources.max_ram_mb", 400),
            min_free_ram_mb=self.config.get("resources.min_system_free_ram_mb", 500),
        )
        self.safety = SafetySandbox()

        # Context
        self.hot_cache = HotCache(
            max_exchanges=self.config.get("context.hot_cache.max_exchanges", 5),
        )
        self.context_manager = ContextManager(self.event_bus, self.hot_cache)

        # Audio pipeline
        self._loop: asyncio.AbstractEventLoop | None = None

        # Modules (initialized in start())
        self.wake_word: WakeWordDetector | None = None
        self.audio_capture: AudioCapture | None = None
        self.stt_manager: STTManager | None = None
        self.nlu_manager: NLUManager | None = None
        self.tts_manager: TTSManager | None = None

        self._running = False

    def _setup_logging(self) -> None:
        """Configure logging."""
        log_level = self.config.get("logging.level", "INFO")
        log_file = self.config.get("logging.file")

        # Create formatter
        fmt = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s",
            datefmt="%H:%M:%S",
        )

        # Console handler
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(fmt)
        console.setLevel(getattr(logging, log_level, logging.INFO))

        # Root logger
        root_logger = logging.getLogger("jarvis")
        root_logger.setLevel(logging.DEBUG)
        root_logger.addHandler(console)

        # File handler (if configured)
        if log_file:
            log_path = self.config.project_root / log_file
            log_path.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(str(log_path), encoding="utf-8")
            file_handler.setFormatter(fmt)
            file_handler.setLevel(logging.DEBUG)
            root_logger.addHandler(file_handler)

    def _init_modules(self, loop: asyncio.AbstractEventLoop) -> None:
        """Initialize all modules with the event loop."""
        self._loop = loop

        # Resolve input device index from config
        input_device = self.config.get("audio.input_device")
        if input_device is not None:
            input_device = int(input_device)
            logger.info("Using configured audio input device: %d", input_device)

        # Wake Word Detector
        self.wake_word = WakeWordDetector(
            event_bus=self.event_bus,
            loop=loop,
            sensitivity=self.config.get("wake_word.sensitivity", 0.6),
            cooldown_seconds=self.config.get("wake_word.cooldown_seconds", 2.0),
            model_names=self.config.get("wake_word.model_names", ["hey_jarvis"]),
            input_device_index=input_device,
        )

        # Audio Capture
        self.audio_capture = AudioCapture(
            event_bus=self.event_bus,
            loop=loop,
            sample_rate=self.config.get("audio.sample_rate", 16000),
            vad_aggressiveness=self.config.get("audio.vad_aggressiveness", 2),
            silence_threshold=self.config.get("audio.silence_threshold_seconds", 1.5),
            max_duration=self.config.get("audio.max_recording_seconds", 15),
            input_device_index=input_device,
        )

        # STT
        self.stt_manager = STTManager(
            event_bus=self.event_bus,
            perf_tracker=self.perf_tracker,
            whisper_config=self.config.get("stt.whisper", {}),
        )

        # NLU
        self.nlu_manager = NLUManager(
            event_bus=self.event_bus,
            perf_tracker=self.perf_tracker,
            intent_definitions=self.config.commands,
            hot_cache=self.hot_cache,
            confidence_threshold=self.config.get("nlu.local_confidence_threshold", 0.6),
        )

        # TTS
        self.tts_manager = TTSManager(
            event_bus=self.event_bus,
            perf_tracker=self.perf_tracker,
            edge_config=self.config.get("tts.edge_tts", {}),
        )

        # Register cleanup callbacks for resource monitor
        self.resource_monitor.register_cleanup(lambda: self.stt_manager.unload())

    def _wire_events(self) -> None:
        """Subscribe all event handlers."""
        bus = self.event_bus

        # Wake word → Start recording
        bus.subscribe("wake_word_detected", self._on_wake_word)

        # Audio captured → STT
        bus.subscribe("audio_captured", self._on_audio_captured)

        # Text transcribed → NLU
        bus.subscribe("text_transcribed", self.nlu_manager.on_text_transcribed)

        # Intent classified → Execute & Respond
        bus.subscribe("intent_classified", self._on_intent_classified)

        # Response ready → TTS
        bus.subscribe("response_ready", self.tts_manager.on_response_ready)

        # Response spoken → Return to IDLE
        bus.subscribe("response_spoken", self._on_response_spoken)

        logger.info("Event handlers wired")

    # ─── Event Handlers ─────────────────────────────────────────

    async def _on_wake_word(self, event) -> None:
        """Handle wake word detection."""
        if self.state_machine.state != State.IDLE:
            logger.debug("Ignoring wake word — not in IDLE state")
            return

        confidence = event.get("confidence", 0.0)
        logger.info("Wake word detected! (confidence=%.3f)", confidence)

        # Pause wake word detection while processing
        self.wake_word.pause()

        # Start tracking command performance
        self.perf_tracker.begin_command()

        # Transition to LISTENING
        await self.state_machine.transition_to(State.LISTENING)

        # Start audio capture
        await self.audio_capture.on_wake_word_detected(event)

    async def _on_audio_captured(self, event) -> None:
        """Handle captured audio."""
        cancelled = event.get("cancelled", False)

        if cancelled:
            logger.info("Audio capture cancelled, returning to IDLE")
            self.perf_tracker.end_command(success=False, error_message="cancelled")
            self.wake_word.resume()
            await self.state_machine.reset_to_idle()
            return

        # Transition to PROCESSING
        await self.state_machine.transition_to(State.PROCESSING)

        # Send to STT
        await self.stt_manager.on_audio_captured(event)

    async def _on_intent_classified(self, event) -> None:
        """Handle classified intent — execute command and generate response."""
        intent = event.get("intent", "unknown")
        entities = event.get("entities", {})
        user_text = event.get("user_text", "")
        confidence = event.get("confidence", 0.0)
        tier = event.get("tier", "safe")
        response_template = event.get("response_template")

        logger.info(
            "Intent: %s | Entities: %s | Tier: %s | Confidence: %.3f",
            intent, entities, tier, confidence,
        )

        # Track execution stage
        self.perf_tracker.start_stage()

        # Generate response based on intent
        response = await self._execute_intent(intent, entities, response_template)

        self.perf_tracker.end_stage("execution")

        # Update hot cache
        self.hot_cache.add_exchange(
            user_text=user_text,
            intent=intent,
            entities=entities,
            result="success",
        )

        # Transition to RESPONDING
        await self.state_machine.transition_to(State.RESPONDING)

        # Emit response
        await self.event_bus.emit("response_ready", {"text": response})

    async def _execute_intent(self, intent: str, entities: dict,
                               response_template: str | None) -> str:
        """
        Execute an intent and return a response string.

        Phase 1: Only handles basic responses (no actual system control).
        Phase 2 will add real execution for system commands.
        """
        # Dynamic responses (no template)
        if intent == "time_query":
            return self.context_manager.get_time_response()

        if intent == "date_query":
            return self.context_manager.get_date_response()

        if intent == "battery_status":
            return self.context_manager.get_battery_response()

        if intent == "system_status":
            return self.context_manager.get_system_status_response()

        if intent == "list_processes":
            return self.context_manager.get_processes_response()

        if intent == "jarvis_performance":
            summary = self.perf_tracker.get_summary()
            return (
                f"I've been running for {summary['uptime_human']}. "
                f"Processed {summary['total_commands']} commands. "
                f"Using {summary['current_ram_mb']:.0f} megabytes of RAM. "
                f"Average response time: {summary['avg_latency_ms']:.0f} milliseconds."
            )

        if intent == "jarvis_status":
            return response_template or "I'm here and ready to help."

        if intent == "jarvis_stop":
            return response_template or "Cancelled."

        if intent == "unknown":
            return (
                f"I heard you say '{entities.get('user_text', 'something')}' "
                f"but I'm not sure what to do. "
                f"System command execution will be added in Phase 2."
            )

        # Template-based responses (fill in entities)
        if response_template:
            try:
                return response_template.format(**entities)
            except KeyError:
                return response_template

        # Default for known but unimplemented intents
        return f"I understood: {intent}. This command will be fully functional in Phase 2."

    async def _on_response_spoken(self, event) -> None:
        """Handle TTS completion — return to IDLE."""
        # End performance tracking
        self.perf_tracker.end_command(success=True)

        # Resume wake word detection
        self.wake_word.resume()

        # Return to IDLE
        await self.state_machine.reset_to_idle()

        # Periodic resource check
        self.resource_monitor.check_and_cleanup()

    # ─── Lifecycle ───────────────────────────────────────────────

    async def _run(self) -> None:
        """Main async run loop."""
        loop = asyncio.get_event_loop()
        self._init_modules(loop)
        self._wire_events()

        # Set process priority
        priority = self.config.get("resources.process_priority", "below_normal")
        self.resource_monitor.set_process_priority(priority)

        # Start wake word detector
        self.wake_word.start()
        self._running = True

        # Initial system snapshot
        self.context_manager.refresh_system_snapshot()

        # Startup greeting
        startup_msg = "Jarvis online. Say 'Hey Jarvis' to give me a command."
        logger.info(startup_msg)
        print(f"\n[READY] {startup_msg}\n")

        # Speak greeting
        await self.tts_manager.speak(startup_msg)

        # Print resource status
        status = self.resource_monitor.get_status()
        logger.info(
            "Resources: RAM=%.1fMB, CPU=%.1f%%, Threads=%d",
            status["own_ram_mb"], status["own_cpu_percent"], status["thread_count"],
        )

        # Keep running
        try:
            while self._running:
                await asyncio.sleep(1)

                # Periodic system snapshot refresh (every 10 seconds)
                if int(asyncio.get_event_loop().time()) % 10 == 0:
                    self.context_manager.refresh_system_snapshot()

        except asyncio.CancelledError:
            pass

    def start(self) -> None:
        """Start Jarvis (blocking)."""
        try:
            asyncio.run(self._run())
        except KeyboardInterrupt:
            logger.info("Jarvis shutting down (Ctrl+C)")
            self.stop()

    def stop(self) -> None:
        """Stop Jarvis gracefully."""
        self._running = False
        if self.wake_word:
            self.wake_word.stop()
        if self.stt_manager:
            self.stt_manager.unload()
        logger.info("Jarvis stopped. Goodbye!")


def main() -> None:
    jarvis = Jarvis()
    jarvis.start()


if __name__ == "__main__":
    main()
