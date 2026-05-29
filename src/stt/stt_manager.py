"""
STT Manager — Strategy Selector for Speech-to-Text

Selects the appropriate STT engine and handles fallback.
"""

from __future__ import annotations

import logging
from typing import Any, TYPE_CHECKING

import numpy as np

from src.stt.whisper_local import WhisperLocalSTT

if TYPE_CHECKING:
    from src.core.event_bus import EventBus
    from src.core.performance_tracker import PerformanceTracker

logger = logging.getLogger("jarvis.stt")


class STTManager:
    """
    Manages Speech-to-Text transcription.

    Currently supports:
    - whisper_local (primary, default)
    Future:
    - cloud STT fallback
    """

    def __init__(
        self,
        event_bus: EventBus,
        perf_tracker: PerformanceTracker,
        primary_engine: str = "whisper_local",
        whisper_config: dict[str, Any] | None = None,
    ) -> None:
        self._event_bus = event_bus
        self._perf_tracker = perf_tracker

        # Initialize engines
        wc = whisper_config or {}
        self._whisper = WhisperLocalSTT(
            model_size=wc.get("model_size", "base"),
            device=wc.get("device", "auto"),
            compute_type=wc.get("compute_type", "int8"),
            language=wc.get("language", "en"),
            beam_size=wc.get("beam_size", 1),
            auto_unload_seconds=wc.get("auto_unload_seconds", 60),
        )

        self._primary_engine = primary_engine
        self._confidence_threshold = wc.get("confidence_threshold", 0.6)

    async def on_audio_captured(self, event) -> None:
        """Event handler: transcribe captured audio."""
        audio = event.get("audio")
        if audio is None:
            logger.info("No audio captured (cancelled)")
            await self._event_bus.emit("text_transcribed", {
                "text": "",
                "confidence": 0.0,
                "cancelled": True,
            })
            return

        sample_rate = event.get("sample_rate", 16000)

        # Track STT performance
        self._perf_tracker.start_stage()

        # Transcribe using primary engine
        result = self._whisper.transcribe(audio, sample_rate)

        elapsed = self._perf_tracker.end_stage("stt")

        # Update performance metrics
        if self._perf_tracker._current_metrics:
            self._perf_tracker._current_metrics.stt_engine = result.get("engine", "whisper_local")
            self._perf_tracker._current_metrics.stt_confidence = result.get("confidence", 0.0)

        text = result.get("text", "").strip()
        confidence = result.get("confidence", 0.0)

        if not text:
            logger.info("STT produced no text (silence or noise)")
            await self._event_bus.emit("text_transcribed", {
                "text": "",
                "confidence": 0.0,
                "cancelled": True,
            })
            return

        logger.info("STT result: '%s' (confidence=%.3f, %dms)", text, confidence, elapsed)

        await self._event_bus.emit("text_transcribed", {
            "text": text,
            "confidence": confidence,
            "engine": result.get("engine", "whisper_local"),
            "duration_ms": elapsed,
        })

    def unload(self) -> None:
        """Unload STT models to free memory."""
        self._whisper.unload()
