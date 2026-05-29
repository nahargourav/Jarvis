"""
Whisper Local STT — Speech-to-Text using faster-whisper

Uses CTranslate2 backend for 2-4x speedup over standard Whisper.
Supports lazy loading and auto-unloading to minimize RAM usage.
"""

from __future__ import annotations

import gc
import logging
import threading
import time
from typing import Any

import numpy as np

logger = logging.getLogger("jarvis.stt.whisper")


class WhisperLocalSTT:
    """
    Local Speech-to-Text using faster-whisper.

    Features:
    - Lazy loading: model loaded on first transcription
    - Auto-unload: model freed after configurable idle period
    - GPU acceleration: uses CUDA if available
    """

    def __init__(
        self,
        model_size: str = "base",
        device: str = "auto",
        compute_type: str = "int8",
        language: str = "en",
        beam_size: int = 1,
        auto_unload_seconds: float = 60.0,
    ) -> None:
        self._model_size = model_size
        self._device = device
        self._compute_type = compute_type
        self._language = language
        self._beam_size = beam_size
        self._auto_unload_seconds = auto_unload_seconds

        self._model = None
        self._last_used: float = 0.0
        self._lock = threading.Lock()
        self._unload_timer: threading.Timer | None = None

    def _load_model(self) -> None:
        """Load the Whisper model (lazy, thread-safe)."""
        if self._model is not None:
            return

        with self._lock:
            if self._model is not None:
                return  # Double-check after acquiring lock

            from faster_whisper import WhisperModel

            # Resolve device
            device = self._device
            if device == "auto":
                try:
                    import torch
                    device = "cuda" if torch.cuda.is_available() else "cpu"
                except ImportError:
                    device = "cpu"

            # Adjust compute type for CPU
            compute_type = self._compute_type
            if device == "cpu" and compute_type == "float16":
                compute_type = "int8"

            logger.info(
                "Loading Whisper model: %s (device=%s, compute=%s)",
                self._model_size, device, compute_type,
            )
            start = time.perf_counter()

            self._model = WhisperModel(
                self._model_size,
                device=device,
                compute_type=compute_type,
            )

            elapsed = time.perf_counter() - start
            logger.info("Whisper model loaded in %.2fs", elapsed)

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000) -> dict[str, Any]:
        """
        Transcribe audio to text.

        Args:
            audio: Float32 numpy array of audio samples
            sample_rate: Sample rate of the audio (must be 16000)

        Returns:
            dict with keys: text, confidence, language, duration_ms
        """
        self._load_model()
        self._last_used = time.time()
        self._schedule_unload()

        start = time.perf_counter()

        try:
            segments, info = self._model.transcribe(
                audio,
                language=self._language,
                beam_size=self._beam_size,
                vad_filter=True,                # Filter non-speech
                vad_parameters=dict(
                    min_silence_duration_ms=500,
                    speech_pad_ms=200,
                ),
                no_speech_threshold=0.6,
                log_prob_threshold=-1.0,
                condition_on_previous_text=False,  # Better for short commands
            )

            # Collect segments
            texts = []
            confidences = []
            for segment in segments:
                text = segment.text.strip()
                if text:
                    texts.append(text)
                    # Average log probability as confidence proxy
                    confidences.append(
                        max(0.0, min(1.0, 1.0 + segment.avg_logprob))
                    )

            full_text = " ".join(texts).strip()
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

            elapsed_ms = int((time.perf_counter() - start) * 1000)

            result = {
                "text": full_text,
                "confidence": round(avg_confidence, 3),
                "language": info.language if info else self._language,
                "duration_ms": elapsed_ms,
                "engine": "whisper_local",
                "model_size": self._model_size,
            }

            logger.info(
                "Transcribed: '%s' (confidence=%.3f, %dms)",
                full_text, avg_confidence, elapsed_ms,
            )

            return result

        except Exception:
            logger.exception("Whisper transcription error")
            return {
                "text": "",
                "confidence": 0.0,
                "language": self._language,
                "duration_ms": 0,
                "engine": "whisper_local",
                "error": True,
            }

    def unload(self) -> None:
        """Unload the model from memory."""
        with self._lock:
            if self._model is not None:
                logger.info("Unloading Whisper model to free RAM")
                del self._model
                self._model = None
                gc.collect()

                # Try to free CUDA memory too
                try:
                    import torch
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                except ImportError:
                    pass

    def _schedule_unload(self) -> None:
        """Schedule auto-unload after idle period."""
        if self._unload_timer:
            self._unload_timer.cancel()

        self._unload_timer = threading.Timer(
            self._auto_unload_seconds,
            self._auto_unload_check,
        )
        self._unload_timer.daemon = True
        self._unload_timer.start()

    def _auto_unload_check(self) -> None:
        """Check if model should be unloaded due to inactivity."""
        if time.time() - self._last_used > self._auto_unload_seconds:
            self.unload()

    @property
    def is_loaded(self) -> bool:
        return self._model is not None
