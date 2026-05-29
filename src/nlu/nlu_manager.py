"""
NLU Manager — Natural Language Understanding Pipeline

Orchestrates the intent classification and entity extraction pipeline.
Tier 1 (local) handles most commands, Tier 2 (LLM) is a future fallback.
"""

from __future__ import annotations

import logging
from typing import Any, TYPE_CHECKING

from src.nlu.intent_classifier import IntentClassifier
from src.nlu.entity_extractor import EntityExtractor

if TYPE_CHECKING:
    from src.core.event_bus import EventBus
    from src.core.performance_tracker import PerformanceTracker
    from src.context.hot_cache import HotCache

logger = logging.getLogger("jarvis.nlu")


class NLUManager:
    """
    NLU Pipeline Orchestrator.

    Flow:
        text → Intent Classifier → Entity Extractor → Pronoun Resolution → Result

    Currently: Tier 1 (local) only.
    Phase 4 will add Tier 2 (LLM fallback).
    """

    def __init__(
        self,
        event_bus: EventBus,
        perf_tracker: PerformanceTracker,
        intent_definitions: dict[str, Any],
        hot_cache: HotCache | None = None,
        confidence_threshold: float = 0.6,
    ) -> None:
        self._event_bus = event_bus
        self._perf_tracker = perf_tracker
        self._hot_cache = hot_cache
        self._confidence_threshold = confidence_threshold

        self._classifier = IntentClassifier(intent_definitions)
        self._entity_extractor = EntityExtractor()

    async def on_text_transcribed(self, event) -> None:
        """Event handler: classify transcribed text."""
        text = event.get("text", "")
        cancelled = event.get("cancelled", False)

        if cancelled or not text:
            logger.info("NLU skipped (no text)")
            return

        # Track NLU performance
        self._perf_tracker.start_stage()

        # Step 1: Resolve pronouns from hot cache
        resolved_text = self._resolve_pronouns(text)

        # Step 2: Classify intent
        result = self._classifier.classify(resolved_text)

        # Step 3: Refine entities
        result["entities"] = self._entity_extractor.refine_entities(
            result["intent"],
            result["entities"],
            resolved_text,
        )

        elapsed = self._perf_tracker.end_stage("nlu")

        # Update performance metrics
        if self._perf_tracker._current_metrics:
            self._perf_tracker._current_metrics.intent = result["intent"]
            self._perf_tracker._current_metrics.user_text = text
            self._perf_tracker._current_metrics.nlu_tier = "local"

        logger.info(
            "NLU result: intent=%s, entities=%s, confidence=%.3f, %dms",
            result["intent"], result["entities"], result["confidence"], elapsed,
        )

        # Check confidence threshold
        if result["confidence"] < self._confidence_threshold:
            logger.info(
                "Low confidence (%.3f < %.3f). Intent marked as uncertain.",
                result["confidence"], self._confidence_threshold,
            )
            # In Phase 4, this is where we'd call the LLM.
            # For now, emit with whatever we have.

        result["user_text"] = text
        result["resolved_text"] = resolved_text

        await self._event_bus.emit("intent_classified", result)

    def _resolve_pronouns(self, text: str) -> str:
        """
        Resolve pronouns using hot cache context.

        "close it" → "close chrome" (if chrome was last mentioned)
        """
        if not self._hot_cache:
            return text

        text_lower = text.lower()

        # Check for pronoun patterns
        pronoun_map = {
            "close it": ("close", "last_app"),
            "open it": ("open", "last_app"),
            "minimize it": ("minimize", "last_app"),
            "maximize it": ("maximize", "last_app"),
            "switch to it": ("switch to", "last_app"),
        }

        for pattern, (prefix, ref_key) in pronoun_map.items():
            if pattern in text_lower:
                ref_value = self._hot_cache.get_ref(ref_key)
                if ref_value:
                    resolved = f"{prefix} {ref_value}"
                    logger.info("Pronoun resolved: '%s' → '%s'", text, resolved)
                    return resolved

        return text
