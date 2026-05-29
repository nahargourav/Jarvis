"""
Edge TTS Engine — Microsoft Edge Neural Text-to-Speech

Uses the free Edge TTS API for high-quality, natural-sounding voice.
No API key required.
"""

from __future__ import annotations

import asyncio
import io
import logging
import tempfile
from pathlib import Path

logger = logging.getLogger("jarvis.tts.edge")


class EdgeTTSEngine:
    """
    Text-to-Speech using Microsoft Edge's neural TTS.

    Features:
    - Free, no API key needed
    - High-quality neural voices
    - Async generation
    """

    def __init__(
        self,
        voice: str = "en-US-ChristopherNeural",
        rate: str = "+10%",
        volume: str = "+0%",
        pitch: str = "+0Hz",
    ) -> None:
        self._voice = voice
        self._rate = rate
        self._volume = volume
        self._pitch = pitch

    async def synthesize(self, text: str) -> bytes | None:
        """
        Synthesize text to audio bytes (MP3 format).

        Returns MP3 bytes or None on failure.
        """
        if not text or not text.strip():
            return None

        import edge_tts

        try:
            communicate = edge_tts.Communicate(
                text=text,
                voice=self._voice,
                rate=self._rate,
                volume=self._volume,
                pitch=self._pitch,
            )

            # Collect audio data
            audio_chunks: list[bytes] = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_chunks.append(chunk["data"])

            if audio_chunks:
                audio_bytes = b"".join(audio_chunks)
                logger.info(
                    "TTS synthesized: '%s...' (%d bytes)",
                    text[:50], len(audio_bytes),
                )
                return audio_bytes
            else:
                logger.warning("TTS produced no audio for: '%s'", text[:50])
                return None

        except Exception:
            logger.exception("Edge TTS synthesis error")
            return None

    async def synthesize_to_file(self, text: str, output_path: str | Path) -> bool:
        """Synthesize text and save to a file."""
        audio = await self.synthesize(text)
        if audio:
            path = Path(output_path)
            path.write_bytes(audio)
            return True
        return False

    @staticmethod
    async def list_voices(language: str = "en") -> list[dict]:
        """List available voices for a language."""
        import edge_tts
        voices = await edge_tts.list_voices()
        return [v for v in voices if v.get("Locale", "").startswith(language)]
