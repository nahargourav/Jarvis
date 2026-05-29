"""
Audio Capture — Microphone Recording with Voice Activity Detection

Records audio after the wake word is detected. Uses WebRTC VAD
to detect when the user stops speaking, then emits the captured audio.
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

logger = logging.getLogger("jarvis.audio_capture")


class AudioCapture:
    """
    Records user speech after wake word detection.

    Uses WebRTC VAD to detect speech boundaries and stops recording
    after a configurable silence threshold.
    """

    def __init__(
        self,
        event_bus: EventBus,
        loop: asyncio.AbstractEventLoop,
        sample_rate: int = 16000,
        vad_aggressiveness: int = 2,
        silence_threshold: float = 1.5,
        max_duration: float = 15.0,
        input_device_index: int | None = None,
    ) -> None:
        self._event_bus = event_bus
        self._loop = loop
        self._sample_rate = sample_rate
        self._vad_aggressiveness = vad_aggressiveness
        self._silence_threshold = silence_threshold
        self._max_duration = max_duration
        self._input_device_index = input_device_index
        self._is_recording = False

    async def on_wake_word_detected(self, event) -> None:
        """Event handler: start recording when wake word is detected."""
        if self._is_recording:
            logger.debug("Already recording, ignoring wake word")
            return

        logger.info("Starting audio capture...")
        self._is_recording = True

        # Run recording in a thread (blocking I/O)
        thread = threading.Thread(
            target=self._record_audio,
            name="AudioCapture",
            daemon=True,
        )
        thread.start()

    def _record_audio(self) -> None:
        """Record audio with VAD until silence is detected. Runs in thread."""
        import pyaudio
        import webrtcvad

        vad = webrtcvad.Vad(self._vad_aggressiveness)
        pa = pyaudio.PyAudio()

        chunk_duration_ms = 30  # WebRTC VAD requires 10, 20, or 30ms
        chunk_size = int(self._sample_rate * chunk_duration_ms / 1000)  # 480 samples

        try:
            stream_kwargs = dict(
                format=pyaudio.paInt16,
                channels=1,
                rate=self._sample_rate,
                input=True,
                frames_per_buffer=chunk_size,
            )
            if self._input_device_index is not None:
                stream_kwargs["input_device_index"] = self._input_device_index
            stream = pa.open(**stream_kwargs)
        except Exception:
            logger.exception("Failed to open microphone for recording")
            self._is_recording = False
            pa.terminate()
            return

        audio_chunks: list[bytes] = []
        speech_detected = False
        silence_start: float | None = None
        recording_start = time.time()

        logger.info("Listening for speech... (max %.1fs)", self._max_duration)

        try:
            while True:
                elapsed = time.time() - recording_start

                # Max duration check
                if elapsed > self._max_duration:
                    logger.info("Max recording duration reached (%.1fs)", elapsed)
                    break

                try:
                    chunk = stream.read(chunk_size, exception_on_overflow=False)
                except Exception:
                    logger.warning("Audio read error")
                    continue

                audio_chunks.append(chunk)

                # Check VAD
                try:
                    is_speech = vad.is_speech(chunk, self._sample_rate)
                except Exception:
                    is_speech = True  # Assume speech on VAD error

                if is_speech:
                    speech_detected = True
                    silence_start = None
                else:
                    if speech_detected and silence_start is None:
                        silence_start = time.time()
                    elif silence_start and (time.time() - silence_start) > self._silence_threshold:
                        logger.info(
                            "Silence detected (%.1fs). Stopping recording.",
                            self._silence_threshold,
                        )
                        break

                # If no speech detected within 5 seconds, give up
                if not speech_detected and elapsed > 5.0:
                    logger.info("No speech detected within 5s, cancelling")
                    break

        finally:
            stream.stop_stream()
            stream.close()
            pa.terminate()

        # Combine chunks into numpy array
        if speech_detected and audio_chunks:
            audio_bytes = b"".join(audio_chunks)
            audio_array = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            duration = len(audio_array) / self._sample_rate

            logger.info("Audio captured: %.2f seconds", duration)

            self._is_recording = False
            # Emit captured audio
            asyncio.run_coroutine_threadsafe(
                self._event_bus.emit("audio_captured", {
                    "audio": audio_array,
                    "sample_rate": self._sample_rate,
                    "duration": duration,
                    "cancelled": False,
                }),
                self._loop,
            )
        else:
            self._is_recording = False
            asyncio.run_coroutine_threadsafe(
                self._event_bus.emit("audio_captured", {
                    "audio": None,
                    "duration": 0,
                    "cancelled": True,
                }),
                self._loop,
            )
