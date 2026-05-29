"""
Wake Word Detector — OpenWakeWord Integration

Listens continuously for "Hey Jarvis" using the OpenWakeWord library.
Runs in a background thread with minimal CPU/RAM footprint.
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from src.core.event_bus import EventBus

logger = logging.getLogger("jarvis.wake_word")


class WakeWordDetector:
    """
    Continuously listens for the wake word using OpenWakeWord.

    Runs in a dedicated background thread. When the wake word is detected,
    it emits a 'wake_word_detected' event through the event bus.
    """

    def __init__(
        self,
        event_bus: EventBus,
        loop: asyncio.AbstractEventLoop,
        sensitivity: float = 0.6,
        cooldown_seconds: float = 2.0,
        model_names: list[str] | None = None,
        input_device_index: int | None = None,
    ) -> None:
        self._event_bus = event_bus
        self._loop = loop
        self._sensitivity = sensitivity
        self._cooldown_seconds = cooldown_seconds
        self._model_names = model_names or ["hey_jarvis"]
        self._input_device_index = input_device_index

        self._running = False
        self._paused = False
        self._thread: threading.Thread | None = None
        self._last_detection_time: float = 0.0
        self._model = None
        self._audio_stream = None

    def start(self) -> None:
        """Start wake word detection in a background thread."""
        if self._running:
            logger.warning("Wake word detector already running")
            return

        self._running = True
        self._thread = threading.Thread(
            target=self._listen_loop,
            name="WakeWordDetector",
            daemon=True,
        )
        self._thread.start()
        logger.info("Wake word detector started (sensitivity=%.2f)", self._sensitivity)

    def stop(self) -> None:
        """Stop wake word detection."""
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        self._cleanup()
        logger.info("Wake word detector stopped")

    def pause(self) -> None:
        """Pause detection and release mic so AudioCapture can use it."""
        self._paused = True
        # Close the stream so AudioCapture can use the same mic device
        if self._audio_stream:
            try:
                self._audio_stream.stop_stream()
                self._audio_stream.close()
            except Exception:
                pass
            self._audio_stream = None
        logger.info("Wake word detection paused (mic released)")

    def resume(self) -> None:
        """Resume detection and reopen mic stream."""
        self._paused = False
        logger.info("Wake word detection resumed (mic will reopen)")

    def _listen_loop(self) -> None:
        """Main detection loop — runs in a background thread."""
        import pyaudio

        try:
            # Lazy-load OpenWakeWord model
            from openwakeword.model import Model as OWWModel

            # Auto-download models if not present
            import os
            import openwakeword as oww
            models_dir = os.path.join(os.path.dirname(oww.__file__), "resources", "models")
            model_file = os.path.join(models_dir, f"{self._model_names[0]}_v0.1.onnx")
            if not os.path.exists(model_file):
                logger.info("Wake word models not found, downloading...")
                from openwakeword.utils import download_models
                download_models()
                logger.info("Wake word models downloaded")

            self._model = OWWModel(
                wakeword_models=self._model_names,
                inference_framework="onnx",
            )
            logger.info("OpenWakeWord model loaded: %s", self._model_names)
        except Exception:
            logger.exception("Failed to load wake word model")
            self._running = False
            return

        # Open audio stream
        pa = pyaudio.PyAudio()
        try:
            stream_kwargs = dict(
                format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=1280,  # 80ms chunks
            )
            if self._input_device_index is not None:
                stream_kwargs["input_device_index"] = self._input_device_index
                logger.info("Using input device index: %d", self._input_device_index)
            self._audio_stream = pa.open(**stream_kwargs)
        except Exception:
            logger.exception("Failed to open microphone for wake word detection")
            pa.terminate()
            self._running = False
            return

        logger.info("Microphone stream open — listening for wake word...")

        try:
            while self._running:
                if self._paused:
                    time.sleep(0.1)
                    continue

                # Reopen stream if it was closed during pause
                if self._audio_stream is None:
                    try:
                        self._audio_stream = pa.open(**stream_kwargs)
                        logger.info("Mic stream reopened for wake word detection")
                    except Exception:
                        logger.warning("Failed to reopen mic, retrying...")
                        time.sleep(0.5)
                        continue

                try:
                    audio_bytes = self._audio_stream.read(1280, exception_on_overflow=False)
                except Exception:
                    logger.warning("Audio read error, retrying...")
                    time.sleep(0.1)
                    continue

                # Convert to numpy array for OpenWakeWord
                audio_data = np.frombuffer(audio_bytes, dtype=np.int16)

                # Run prediction — returns dict like {'hey_jarvis': 0.95}
                prediction = self._model.predict(audio_data)

                # Check scores from predict() return value directly
                # (Don't use prediction_buffer with self._model_names —
                #  OWWModel may modify model_names to full paths, causing key mismatch)
                for model_name, score in prediction.items():
                    if score > self._sensitivity:
                        now = time.time()
                        # Cooldown check
                        if now - self._last_detection_time > self._cooldown_seconds:
                            self._last_detection_time = now
                            confidence = float(score)
                            logger.info(
                                "Wake word detected! (model=%s, confidence=%.3f)",
                                model_name, confidence,
                            )
                            # Emit event on the asyncio loop
                            asyncio.run_coroutine_threadsafe(
                                self._event_bus.emit("wake_word_detected", {
                                    "confidence": confidence,
                                    "model": model_name,
                                    "timestamp": now,
                                }),
                                self._loop,
                            )
                            # Reset the model's buffer to avoid re-triggering
                            self._model.reset()
                            break

        except Exception:
            logger.exception("Fatal error in wake word detection loop")
        finally:
            self._cleanup()
            pa.terminate()

    def _cleanup(self) -> None:
        """Clean up audio resources."""
        if self._audio_stream:
            try:
                self._audio_stream.stop_stream()
                self._audio_stream.close()
            except Exception:
                pass
            self._audio_stream = None
