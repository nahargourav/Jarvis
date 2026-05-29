"""
Resource Monitor — RAM/CPU Self-Monitoring & Cleanup

Tracks Jarvis's own resource consumption and triggers cleanup when thresholds are exceeded.
"""

from __future__ import annotations

import gc
import logging
import os
import time
from typing import TYPE_CHECKING

import psutil

if TYPE_CHECKING:
    from src.core.event_bus import EventBus

logger = logging.getLogger("jarvis.resource_monitor")


class ResourceMonitor:
    """
    Monitors Jarvis's own process for RAM and CPU usage.
    Triggers cleanup when thresholds are exceeded.
    """

    def __init__(self, event_bus: EventBus, max_ram_mb: int = 400,
                 min_free_ram_mb: int = 500) -> None:
        self._event_bus = event_bus
        self._process = psutil.Process(os.getpid())
        self._max_ram_mb = max_ram_mb
        self._min_free_ram_mb = min_free_ram_mb
        self._low_memory_mode = False
        self._cleanup_callbacks: list = []

    def register_cleanup(self, callback) -> None:
        """Register a callback to be invoked during cleanup (e.g., model unloading)."""
        self._cleanup_callbacks.append(callback)

    def get_own_memory_mb(self) -> float:
        """Get Jarvis's current RSS memory in MB."""
        mem = self._process.memory_info()
        return mem.rss / (1024 * 1024)

    def get_own_cpu_percent(self) -> float:
        """Get Jarvis's CPU usage (call twice with interval for accuracy)."""
        return self._process.cpu_percent(interval=None)

    def get_system_free_ram_mb(self) -> float:
        """Get system available RAM in MB."""
        return psutil.virtual_memory().available / (1024 * 1024)

    def get_system_cpu_percent(self) -> float:
        """Get system-wide CPU usage."""
        return psutil.cpu_percent(interval=None)

    def get_status(self) -> dict:
        """Get a snapshot of resource usage."""
        own_ram = self.get_own_memory_mb()
        sys_free = self.get_system_free_ram_mb()
        sys_total = psutil.virtual_memory().total / (1024 * 1024)

        return {
            "own_ram_mb": round(own_ram, 1),
            "own_cpu_percent": round(self.get_own_cpu_percent(), 1),
            "system_free_ram_mb": round(sys_free, 1),
            "system_total_ram_mb": round(sys_total, 1),
            "system_cpu_percent": round(self.get_system_cpu_percent(), 1),
            "ram_budget_percent": round((own_ram / self._max_ram_mb) * 100, 1),
            "low_memory_mode": self._low_memory_mode,
            "thread_count": self._process.num_threads(),
        }

    def check_and_cleanup(self) -> bool:
        """
        Check resource usage and trigger cleanup if needed.
        Returns True if cleanup was triggered.
        """
        own_ram = self.get_own_memory_mb()
        sys_free = self.get_system_free_ram_mb()

        cleaned = False

        # Check own RAM against budget
        if own_ram > self._max_ram_mb:
            logger.warning(
                "RAM budget exceeded: %.1f MB / %d MB. Triggering cleanup.",
                own_ram, self._max_ram_mb,
            )
            self._run_cleanup()
            cleaned = True

        # Check system free RAM
        if sys_free < self._min_free_ram_mb:
            if not self._low_memory_mode:
                logger.warning(
                    "System low on RAM: %.1f MB free. Entering low-memory mode.",
                    sys_free,
                )
                self._low_memory_mode = True
                self._run_cleanup()
                cleaned = True
        else:
            if self._low_memory_mode:
                logger.info("System RAM recovered. Exiting low-memory mode.")
                self._low_memory_mode = False

        return cleaned

    def _run_cleanup(self) -> None:
        """Run all registered cleanup callbacks and force garbage collection."""
        for callback in self._cleanup_callbacks:
            try:
                callback()
            except Exception:
                logger.exception("Error in cleanup callback")

        gc.collect()
        after = self.get_own_memory_mb()
        logger.info("Post-cleanup RAM: %.1f MB", after)

    @property
    def is_low_memory(self) -> bool:
        return self._low_memory_mode

    def set_process_priority(self, priority: str = "below_normal") -> None:
        """Set Jarvis process priority to minimize system impact."""
        priority_map = {
            "below_normal": psutil.BELOW_NORMAL_PRIORITY_CLASS,
            "normal": psutil.NORMAL_PRIORITY_CLASS,
            "low": psutil.IDLE_PRIORITY_CLASS,
        }
        prio = priority_map.get(priority, psutil.BELOW_NORMAL_PRIORITY_CLASS)
        try:
            self._process.nice(prio)
            logger.info("Process priority set to: %s", priority)
        except Exception:
            logger.warning("Could not set process priority (may need admin)")
