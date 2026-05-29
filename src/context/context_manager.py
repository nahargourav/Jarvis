"""
Context Manager — Aggregates all context sources.

Provides a unified interface for the rest of the system to access context.
"""

from __future__ import annotations

import datetime
import logging
from typing import Any, TYPE_CHECKING

import psutil

from src.context.hot_cache import HotCache

if TYPE_CHECKING:
    from src.core.event_bus import EventBus

logger = logging.getLogger("jarvis.context")


class ContextManager:
    """
    Central context provider.

    Aggregates:
    - Hot cache (exchanges, refs, system snapshot)
    - System state (processes, battery, time)
    """

    def __init__(self, event_bus: EventBus, hot_cache: HotCache) -> None:
        self._event_bus = event_bus
        self._hot_cache = hot_cache

    @property
    def hot_cache(self) -> HotCache:
        return self._hot_cache

    def refresh_system_snapshot(self) -> dict[str, Any]:
        """Gather current system state and update hot cache."""
        snapshot = {
            "time": datetime.datetime.now().strftime("%I:%M %p"),
            "date": datetime.datetime.now().strftime("%A, %B %d, %Y"),
            "cpu_percent": psutil.cpu_percent(interval=None),
            "ram_percent": round(psutil.virtual_memory().percent, 1),
            "ram_used_gb": round(psutil.virtual_memory().used / (1024**3), 1),
            "ram_total_gb": round(psutil.virtual_memory().total / (1024**3), 1),
        }

        # Battery
        battery = psutil.sensors_battery()
        if battery:
            snapshot["battery_percent"] = battery.percent
            snapshot["battery_charging"] = battery.power_plugged
        else:
            snapshot["battery_percent"] = None
            snapshot["battery_charging"] = None

        # Top processes by memory
        try:
            procs = []
            for p in psutil.process_iter(["name", "memory_info"]):
                try:
                    mem_mb = p.info["memory_info"].rss / (1024 * 1024) if p.info["memory_info"] else 0
                    if mem_mb > 50:  # Only track processes using > 50MB
                        procs.append((p.info["name"], round(mem_mb, 0)))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            procs.sort(key=lambda x: x[1], reverse=True)
            snapshot["top_processes"] = procs[:5]
        except Exception:
            snapshot["top_processes"] = []

        self._hot_cache.update_system_snapshot(snapshot)
        return snapshot

    def get_time_response(self) -> str:
        """Generate a response for 'what time is it'."""
        now = datetime.datetime.now()
        hour = now.strftime('%I').lstrip('0')
        minute = now.strftime('%M')
        period = "A M" if now.strftime('%p') == "AM" else "P M"
        if minute == "00":
            time_str = f"{hour} {period}"
        elif minute[0] == "0":
            time_str = f"{hour} oh {minute[1]} {period}"
        else:
            time_str = f"{hour} {minute} {period}"
        return f"It's {time_str}."

    def get_date_response(self) -> str:
        """Generate a response for 'what's the date'."""
        now = datetime.datetime.now()
        return f"Today is {now.strftime('%A, %B %d, %Y')}."

    def get_battery_response(self) -> str:
        """Generate a response for battery status."""
        battery = psutil.sensors_battery()
        if not battery:
            return "I couldn't detect a battery. This might be a desktop."

        status = "charging" if battery.power_plugged else "not charging"
        return f"Battery is at {battery.percent}%, {status}."

    def get_system_status_response(self) -> str:
        """Generate a system status response."""
        snapshot = self.refresh_system_snapshot()

        parts = [
            f"CPU usage: {snapshot['cpu_percent']}%",
            f"RAM: {snapshot['ram_used_gb']}GB of {snapshot['ram_total_gb']}GB ({snapshot['ram_percent']}%)",
        ]

        if snapshot.get("battery_percent") is not None:
            status = "charging" if snapshot["battery_charging"] else "on battery"
            parts.append(f"Battery: {snapshot['battery_percent']}% ({status})")

        top = snapshot.get("top_processes", [])
        if top:
            top_str = ", ".join(f"{name} ({int(mem)}MB)" for name, mem in top[:3])
            parts.append(f"Top apps: {top_str}")

        return ". ".join(parts) + "."

    def get_processes_response(self) -> str:
        """Generate a response listing running processes."""
        self.refresh_system_snapshot()
        top = self._hot_cache.system_snapshot.get("top_processes", [])
        if not top:
            return "I couldn't get the process list."

        lines = [f"{name} using {int(mem)} megabytes" for name, mem in top[:5]]
        return "Top running apps: " + ", ".join(lines) + "."
