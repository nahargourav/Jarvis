"""
TTS Manager — Text-to-Speech Pipeline

Generates spoken responses and plays them through speakers.
"""

from __future__ import annotations

import asyncio
import io
import logging
from typing import TYPE_CHECKING

from src.tts.edge_tts_engine import EdgeTTSEngine
from src.audio.audio_player import AudioPlayer

if TYPE_CHECKING:
    from src.core.event_bus import EventBus
    from src.core.performance_tracker import PerformanceTracker

logger = logging.getLogger("jarvis.tts")


class TTSManager:
    """
    Manages text-to-speech synthesis and playback.

    Flow: Response text → TTS engine → Audio bytes → Audio player → Speaker
    """

    def __init__(
        self,
        event_bus: EventBus,
        perf_tracker: PerformanceTracker,
        edge_config: dict | None = None,
    ) -> None:
        self._event_bus = event_bus
        self._perf_tracker = perf_tracker
        self._player = AudioPlayer()

        ec = edge_config or {}
        self._engine = EdgeTTSEngine(
            voice=ec.get("voice", "en-US-ChristopherNeural"),
            rate=ec.get("rate", "+10%"),
            volume=ec.get("volume", "+0%"),
            pitch=ec.get("pitch", "+0Hz"),
        )

    async def on_response_ready(self, event) -> None:
        """Event handler: synthesize and speak a response."""
        text = event.get("text", "")
        if not text:
            # No spoken response needed, just signal completion
            await self._event_bus.emit("response_spoken", {"text": ""})
            return

        # Track TTS performance
        self._perf_tracker.start_stage()

        # Synthesize
        audio_bytes = await self._engine.synthesize(text)

        elapsed = self._perf_tracker.end_stage("tts")
        logger.info("TTS synthesis: %dms", elapsed)

        if audio_bytes:
            # Play audio
            self._player.play_bytes(audio_bytes, format="mp3")

            # Wait for playback to start, then emit event
            # (Don't wait for full playback to finish — let it play while returning to IDLE)
            await asyncio.sleep(0.3)

        await self._event_bus.emit("response_spoken", {
            "text": text,
            "duration_ms": elapsed,
        })

    async def speak(self, text: str) -> None:
        """Directly speak text (bypasses event system)."""
        audio_bytes = await self._engine.synthesize(text)
        if audio_bytes:
            self._player.play_bytes(audio_bytes, format="mp3")

    def stop(self) -> None:
        """Stop current speech playback."""
        self._player.stop()
