"""
Audio Player — Plays audio bytes through speakers.

Supports playing WAV/MP3 data and interruption (stop playback
when user triggers wake word again).
"""

from __future__ import annotations

import io
import logging
import threading
from pathlib import Path

logger = logging.getLogger("jarvis.audio_player")


class AudioPlayer:
    """
    Plays audio through the system speakers.

    Supports:
    - Playing from file path
    - Playing from bytes (WAV/MP3)
    - Interruption (stop current playback)
    """

    def __init__(self) -> None:
        self._is_playing = False
        self._stop_flag = threading.Event()

    def play_file(self, file_path: str | Path) -> None:
        """Play an audio file (WAV, MP3)."""
        path = Path(file_path)
        if not path.exists():
            logger.error("Audio file not found: %s", path)
            return

        self._play_in_thread(str(path), is_file=True)

    def play_bytes(self, audio_data: bytes, format: str = "mp3") -> None:
        """Play audio from bytes."""
        self._play_in_thread(audio_data, is_file=False)

    def stop(self) -> None:
        """Stop current playback."""
        if self._is_playing:
            self._stop_flag.set()
            logger.debug("Playback stopped")

    @property
    def is_playing(self) -> bool:
        return self._is_playing

    def _play_in_thread(self, source, is_file: bool = False) -> None:
        """Play audio in a background thread to avoid blocking."""
        self._stop_flag.clear()
        thread = threading.Thread(
            target=self._play_audio,
            args=(source, is_file),
            name="AudioPlayer",
            daemon=True,
        )
        thread.start()

    def _play_audio(self, source, is_file: bool) -> None:
        """Actual audio playback using sounddevice."""
        import sounddevice as sd
        import soundfile as sf
        import time

        self._is_playing = True
        try:
            if is_file:
                data, samplerate = sf.read(source, dtype="float32")
            else:
                data, samplerate = sf.read(
                    io.BytesIO(source), dtype="float32"
                )

            # Play entire audio at once for smooth, uninterrupted output
            sd.play(data, samplerate)

            # Poll stop flag while audio plays (check every 50ms)
            duration = len(data) / samplerate
            elapsed = 0.0
            while elapsed < duration:
                if self._stop_flag.is_set():
                    sd.stop()
                    break
                time.sleep(0.05)
                elapsed += 0.05

            # Wait for playback to finish naturally
            if not self._stop_flag.is_set():
                sd.wait()

        except Exception:
            logger.exception("Error playing audio")
        finally:
            self._is_playing = False
