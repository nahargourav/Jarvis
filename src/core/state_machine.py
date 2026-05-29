"""
State Machine — Application State Management

Manages Jarvis's operational states and transitions.
Only valid transitions are allowed.

States:
    IDLE        — Listening for wake word only
    LISTENING   — Recording user command
    PROCESSING  — Running STT → NLU → Execute pipeline
    RESPONDING  — Playing TTS response
    ERROR       — An error occurred (auto-recovers to IDLE)
"""

from __future__ import annotations

import asyncio
import logging
import time
from enum import Enum, auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.event_bus import EventBus

logger = logging.getLogger("jarvis.state_machine")


class State(Enum):
    IDLE = auto()
    LISTENING = auto()
    PROCESSING = auto()
    RESPONDING = auto()
    ERROR = auto()


# Valid transitions: {from_state: [allowed_to_states]}
VALID_TRANSITIONS: dict[State, list[State]] = {
    State.IDLE: [State.LISTENING, State.ERROR],
    State.LISTENING: [State.PROCESSING, State.IDLE, State.ERROR],
    State.PROCESSING: [State.RESPONDING, State.IDLE, State.ERROR],
    State.RESPONDING: [State.IDLE, State.ERROR],
    State.ERROR: [State.IDLE],
}


class StateMachine:
    """
    Manages Jarvis state transitions with validation.

    Emits 'state_changed' events through the event bus.
    """

    def __init__(self, event_bus: EventBus) -> None:
        self._state = State.IDLE
        self._event_bus = event_bus
        self._last_transition_time = time.time()
        self._transition_count = 0

    @property
    def state(self) -> State:
        return self._state

    @property
    def state_name(self) -> str:
        return self._state.name

    @property
    def time_in_state(self) -> float:
        return time.time() - self._last_transition_time

    async def transition_to(self, new_state: State) -> bool:
        """
        Attempt to transition to a new state.

        Returns True if transition was valid, False otherwise.
        """
        if new_state == self._state:
            return True

        allowed = VALID_TRANSITIONS.get(self._state, [])
        if new_state not in allowed:
            logger.warning(
                "Invalid transition: %s → %s (allowed: %s)",
                self._state.name,
                new_state.name,
                [s.name for s in allowed],
            )
            return False

        old_state = self._state
        self._state = new_state
        self._last_transition_time = time.time()
        self._transition_count += 1

        logger.info("State: %s → %s", old_state.name, new_state.name)

        await self._event_bus.emit("state_changed", {
            "old_state": old_state.name,
            "new_state": new_state.name,
            "transition_count": self._transition_count,
        })

        return True

    async def reset_to_idle(self) -> None:
        """Force reset to IDLE state (for error recovery)."""
        old = self._state
        self._state = State.IDLE
        self._last_transition_time = time.time()
        logger.info("State RESET: %s → IDLE", old.name)
        await self._event_bus.emit("state_changed", {
            "old_state": old.name,
            "new_state": "IDLE",
            "forced_reset": True,
        })

    async def error(self, message: str) -> None:
        """Transition to ERROR state, then auto-recover to IDLE."""
        logger.error("State machine error: %s", message)
        await self.transition_to(State.ERROR)
        await self._event_bus.emit("error_occurred", {"message": message})
        # Auto-recover after brief pause
        await asyncio.sleep(0.5)
        await self.transition_to(State.IDLE)
