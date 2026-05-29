"""
Performance Tracker — Per-Command Latency & Resource Instrumentation

Tracks timing and resource usage for every command processed.
Provides a decorator for easy instrumentation.
"""

from __future__ import annotations

import functools
import logging
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

import psutil
import os

logger = logging.getLogger("jarvis.perf")


@dataclass
class CommandMetrics:
    """Metrics for a single command execution."""
    command_id: str = ""
    user_text: str = ""
    intent: str = ""
    timestamp: float = field(default_factory=time.time)

    # Latency breakdown (milliseconds)
    wake_to_listen_ms: int = 0
    audio_capture_ms: int = 0
    stt_engine: str = ""
    stt_latency_ms: int = 0
    stt_confidence: float = 0.0
    nlu_tier: str = ""
    nlu_latency_ms: int = 0
    execution_latency_ms: int = 0
    tts_latency_ms: int = 0
    total_latency_ms: int = 0

    # Resource usage
    ram_before_mb: float = 0.0
    ram_peak_mb: float = 0.0
    ram_after_mb: float = 0.0
    cpu_peak_percent: float = 0.0

    success: bool = True
    error_message: str = ""


class PerformanceTracker:
    """
    Tracks performance metrics for Jarvis operations.

    Stores metrics in a circular buffer (last 200 commands) and
    provides aggregate statistics.
    """

    def __init__(self, max_history: int = 200) -> None:
        self._process = psutil.Process(os.getpid())
        self._history: deque[CommandMetrics] = deque(maxlen=max_history)
        self._session_start = time.time()
        self._total_commands = 0
        self._total_errors = 0
        self._current_metrics: CommandMetrics | None = None
        self._stage_start_time: float = 0.0

    def begin_command(self, command_id: str = "") -> CommandMetrics:
        """Start tracking a new command."""
        metrics = CommandMetrics(
            command_id=command_id or f"cmd_{int(time.time())}",
            ram_before_mb=self._get_ram_mb(),
        )
        self._current_metrics = metrics
        self._total_commands += 1
        return metrics

    def start_stage(self) -> None:
        """Mark the start of a pipeline stage (STT, NLU, etc.)."""
        self._stage_start_time = time.perf_counter()

    def end_stage(self, stage_name: str) -> int:
        """
        Mark the end of a pipeline stage.
        Returns elapsed time in ms and stores it in current metrics.
        """
        elapsed_ms = int((time.perf_counter() - self._stage_start_time) * 1000)

        if self._current_metrics:
            field_name = f"{stage_name}_latency_ms"
            if hasattr(self._current_metrics, field_name):
                setattr(self._current_metrics, field_name, elapsed_ms)

        return elapsed_ms

    def end_command(self, success: bool = True, error_message: str = "") -> CommandMetrics | None:
        """Finish tracking the current command."""
        if not self._current_metrics:
            return None

        metrics = self._current_metrics
        metrics.success = success
        metrics.error_message = error_message
        metrics.ram_after_mb = self._get_ram_mb()
        metrics.ram_peak_mb = max(metrics.ram_before_mb, metrics.ram_after_mb)
        metrics.total_latency_ms = int((time.time() - metrics.timestamp) * 1000)

        if not success:
            self._total_errors += 1

        self._history.append(metrics)
        self._current_metrics = None

        logger.info(
            "Command completed: %s | %dms total | RAM: %.0f→%.0f MB",
            metrics.intent or "unknown",
            metrics.total_latency_ms,
            metrics.ram_before_mb,
            metrics.ram_after_mb,
        )

        return metrics

    def get_summary(self) -> dict[str, Any]:
        """Get aggregate session statistics."""
        uptime = time.time() - self._session_start
        recent = list(self._history)

        avg_latency = 0.0
        avg_stt = 0.0
        avg_tts = 0.0
        peak_ram = 0.0

        if recent:
            avg_latency = sum(m.total_latency_ms for m in recent) / len(recent)
            stt_vals = [m.stt_latency_ms for m in recent if m.stt_latency_ms > 0]
            tts_vals = [m.tts_latency_ms for m in recent if m.tts_latency_ms > 0]
            avg_stt = sum(stt_vals) / len(stt_vals) if stt_vals else 0
            avg_tts = sum(tts_vals) / len(tts_vals) if tts_vals else 0
            peak_ram = max(m.ram_peak_mb for m in recent)

        error_rate = (self._total_errors / self._total_commands * 100) if self._total_commands > 0 else 0

        return {
            "uptime_seconds": round(uptime, 0),
            "uptime_human": self._format_uptime(uptime),
            "total_commands": self._total_commands,
            "total_errors": self._total_errors,
            "error_rate_percent": round(error_rate, 1),
            "avg_latency_ms": round(avg_latency, 0),
            "avg_stt_ms": round(avg_stt, 0),
            "avg_tts_ms": round(avg_tts, 0),
            "peak_ram_mb": round(peak_ram, 1),
            "current_ram_mb": round(self._get_ram_mb(), 1),
            "commands_per_hour": round(self._total_commands / (uptime / 3600), 1) if uptime > 0 else 0,
        }

    def _get_ram_mb(self) -> float:
        return self._process.memory_info().rss / (1024 * 1024)

    @staticmethod
    def _format_uptime(seconds: float) -> str:
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        if h > 0:
            return f"{h}h {m}m"
        return f"{m}m"
