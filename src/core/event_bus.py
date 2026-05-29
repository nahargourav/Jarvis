"""
Event Bus — Pub/Sub Inter-Module Communication

Central nervous system of Jarvis. Modules communicate by emitting
and subscribing to events, keeping them decoupled.

Events:
    wake_word_detected  — Wake word heard
    audio_captured      — Audio recording finished (carries audio data)
    text_transcribed    — STT produced text (carries text + confidence)
    intent_classified   — NLU identified intent (carries intent, entities, tier)
    command_executed    — Command finished (carries result)
    response_ready      — Response text ready for TTS
    response_spoken     — TTS finished speaking
    state_changed       — State machine transitioned
    error_occurred      — An error happened
    shutdown_requested  — Graceful shutdown
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine

logger = logging.getLogger("jarvis.event_bus")


@dataclass
class Event:
    """An event carrying a name and optional payload data."""
    name: str
    data: dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)


# Subscriber type: async callable that takes an Event
Subscriber = Callable[[Event], Coroutine[Any, Any, None]]


class EventBus:
    """
    Async publish/subscribe event bus.

    Usage:
        bus = EventBus()
        bus.subscribe("wake_word_detected", my_handler)
        await bus.emit("wake_word_detected", {"confidence": 0.95})
    """

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Subscriber]] = defaultdict(list)
        self._event_log: list[Event] = []
        self._max_log_size = 100

    def subscribe(self, event_name: str, handler: Subscriber) -> None:
        """Register a handler for an event type."""
        self._subscribers[event_name].append(handler)
        logger.debug("Subscribed %s to '%s'", handler.__qualname__, event_name)

    def unsubscribe(self, event_name: str, handler: Subscriber) -> None:
        """Remove a handler from an event type."""
        if handler in self._subscribers[event_name]:
            self._subscribers[event_name].remove(handler)

    async def emit(self, event_name: str, data: dict[str, Any] | None = None) -> None:
        """Emit an event to all subscribers."""
        event = Event(name=event_name, data=data or {})

        # Keep a rolling log for debugging
        self._event_log.append(event)
        if len(self._event_log) > self._max_log_size:
            self._event_log.pop(0)

        subscribers = self._subscribers.get(event_name, [])
        if not subscribers:
            logger.debug("Event '%s' emitted but no subscribers", event_name)
            return

        logger.debug(
            "Event '%s' → %d subscriber(s)",
            event_name,
            len(subscribers),
        )

        # Call all subscribers concurrently
        tasks = []
        for handler in subscribers:
            tasks.append(self._safe_call(handler, event))
        await asyncio.gather(*tasks)

    async def _safe_call(self, handler: Subscriber, event: Event) -> None:
        """Call a handler with error catching so one failure doesn't crash others."""
        try:
            await handler(event)
        except Exception:
            logger.exception(
                "Error in handler %s for event '%s'",
                handler.__qualname__,
                event.name,
            )

    def get_recent_events(self, count: int = 10) -> list[Event]:
        """Get the N most recent events for debugging."""
        return self._event_log[-count:]

    def clear(self) -> None:
        """Remove all subscribers and event log."""
        self._subscribers.clear()
        self._event_log.clear()
