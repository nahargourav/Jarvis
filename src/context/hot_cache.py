"""
Hot Cache — Sub-Millisecond Context Retrieval

Maintains a tiny in-memory cache of:
- Last N exchanges (for pronoun resolution)
- Active references (what "it", "this", "that" refer to)
- Current system snapshot
"""

from __future__ import annotations

import logging
import time
from collections import deque
from typing import Any

logger = logging.getLogger("jarvis.context.hot_cache")


class HotCache:
    """
    In-memory hot cache for instant context resolution.

    This is the first tier of the tiered memory system.
    ~1KB of memory, <1ms lookups.
    """

    def __init__(self, max_exchanges: int = 5, ref_decay_seconds: float = 300) -> None:
        self._max_exchanges = max_exchanges
        self._ref_decay_seconds = ref_decay_seconds

        # Last N exchanges
        self._exchanges: deque[dict[str, Any]] = deque(maxlen=max_exchanges)

        # Active references for pronoun resolution
        self._refs: dict[str, Any] = {
            "last_app": None,
            "last_file": None,
            "last_window": None,
            "last_path": None,
            "last_action": None,
            "last_target": None,
        }
        self._refs_updated_at: float = time.time()

        # Current system snapshot
        self._system: dict[str, Any] = {}

    def add_exchange(
        self,
        user_text: str,
        intent: str,
        entities: dict[str, Any],
        result: str = "success",
    ) -> None:
        """Record a completed exchange."""
        exchange = {
            "user_text": user_text,
            "intent": intent,
            "entities": entities,
            "result": result,
            "timestamp": time.time(),
        }
        self._exchanges.append(exchange)

        # Update active references
        self._update_refs(intent, entities)

        logger.debug("Hot cache: added exchange (intent=%s)", intent)

    def _update_refs(self, intent: str, entities: dict[str, Any]) -> None:
        """Update active references based on the latest exchange."""
        self._refs_updated_at = time.time()

        # Update last_action
        self._refs["last_action"] = intent

        # Update based on entity types
        if "app_name" in entities:
            self._refs["last_app"] = entities["app_name"]
            self._refs["last_target"] = entities["app_name"]

        if "file_name" in entities:
            self._refs["last_file"] = entities["file_name"]
            self._refs["last_target"] = entities["file_name"]

        if "path" in entities:
            self._refs["last_path"] = entities["path"]

    def get_ref(self, key: str) -> Any:
        """Get an active reference, respecting decay time."""
        if time.time() - self._refs_updated_at > self._ref_decay_seconds:
            # References have decayed
            return None
        return self._refs.get(key)

    def get_last_exchanges(self, count: int = 3) -> list[dict[str, Any]]:
        """Get the N most recent exchanges."""
        return list(self._exchanges)[-count:]

    def update_system_snapshot(self, snapshot: dict[str, Any]) -> None:
        """Update the system state snapshot."""
        self._system = snapshot

    @property
    def system_snapshot(self) -> dict[str, Any]:
        return self._system

    @property
    def refs(self) -> dict[str, Any]:
        return dict(self._refs)

    def get_context_for_llm(self) -> str:
        """
        Build a compact context string for LLM injection.
        Designed to be small (~200-300 tokens).
        """
        parts = []

        # System snapshot
        if self._system:
            sys = self._system
            parts.append(f"System: {sys.get('active_window', 'unknown')} active, "
                        f"CPU {sys.get('cpu_percent', '?')}%, "
                        f"RAM {sys.get('ram_percent', '?')}%, "
                        f"Vol {sys.get('volume', '?')}%")

        # Recent exchanges
        recent = self.get_last_exchanges(3)
        if recent:
            parts.append("Recent:")
            for ex in recent:
                parts.append(f"  User: {ex['user_text']} → {ex['intent']} ({ex['result']})")

        # Active references
        active_refs = {k: v for k, v in self._refs.items() if v is not None}
        if active_refs:
            refs_str = ", ".join(f"{k}={v}" for k, v in active_refs.items())
            parts.append(f"Refs: {refs_str}")

        return "\n".join(parts)

    def clear(self) -> None:
        """Clear all cached data."""
        self._exchanges.clear()
        for key in self._refs:
            self._refs[key] = None
        self._system.clear()
