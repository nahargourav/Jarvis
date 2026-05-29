"""
Intent Classifier — Rule-Based Local Pattern Matching (Tier 1)

Matches user text against predefined patterns to classify intent.
Uses fuzzy matching for flexibility. Handles ~80% of commands without cloud.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from rapidfuzz import fuzz

logger = logging.getLogger("jarvis.nlu.intent")


class IntentClassifier:
    """
    Rule-based intent classifier using pattern matching and fuzzy search.

    Loads patterns from commands.yaml and matches user text against them.
    """

    def __init__(self, intent_definitions: dict[str, Any]) -> None:
        self._intents = intent_definitions
        self._compiled_patterns: list[tuple[str, str, re.Pattern, list[str]]] = []
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """Pre-compile all patterns into regex for fast matching."""
        self._compiled_patterns.clear()

        for intent_name, intent_def in self._intents.items():
            patterns = intent_def.get("patterns", [])
            for pattern in patterns:
                # Extract entity names from {entity} placeholders
                entities = re.findall(r"\{(\w+)\}", pattern)

                # Convert pattern to regex:
                # "open {app_name}" → "^open (.+)$"
                regex_str = re.escape(pattern)
                for entity in entities:
                    # Replace escaped placeholder with capture group
                    regex_str = regex_str.replace(
                        re.escape("{" + entity + "}"),
                        r"(.+?)"
                    )
                regex_str = "^" + regex_str + "$"

                try:
                    compiled = re.compile(regex_str, re.IGNORECASE)
                    self._compiled_patterns.append(
                        (intent_name, pattern, compiled, entities)
                    )
                except re.error:
                    logger.warning("Failed to compile pattern: %s", pattern)

        logger.info("Compiled %d intent patterns", len(self._compiled_patterns))

    def classify(self, text: str) -> dict[str, Any]:
        """
        Classify user text into an intent.

        Returns:
            {
                "intent": str,          # intent name or "unknown"
                "entities": dict,       # extracted entities
                "confidence": float,    # 0.0 to 1.0
                "tier": str,            # safety tier
                "response_template": str or None
            }
        """
        text = text.strip().lower()

        if not text:
            return self._unknown_result()

        # Try exact regex match first (fastest)
        result = self._exact_match(text)
        if result and result["confidence"] > 0.8:
            return result

        # Try fuzzy match (handles minor variations)
        result = self._fuzzy_match(text)
        if result and result["confidence"] > 0.5:
            return result

        return self._unknown_result()

    def _exact_match(self, text: str) -> dict[str, Any] | None:
        """Try exact regex pattern matching."""
        for intent_name, pattern, compiled, entities in self._compiled_patterns:
            match = compiled.match(text)
            if match:
                # Extract entity values
                entity_dict = {}
                for i, entity_name in enumerate(entities):
                    entity_dict[entity_name] = match.group(i + 1).strip()

                intent_def = self._intents.get(intent_name, {})

                return {
                    "intent": intent_name,
                    "entities": entity_dict,
                    "confidence": 0.95,
                    "tier": intent_def.get("tier", "caution"),
                    "response_template": intent_def.get("response"),
                    "matched_pattern": pattern,
                }

        return None

    def _fuzzy_match(self, text: str) -> dict[str, Any] | None:
        """Try fuzzy matching against all patterns."""
        best_match: dict[str, Any] | None = None
        best_score = 0.0

        for intent_name, pattern, compiled, entities in self._compiled_patterns:
            # For patterns with entities, create a simplified version
            simple_pattern = re.sub(r"\{.*?\}", "", pattern).strip().lower()

            if not simple_pattern:
                continue

            # Check if the pattern keywords are in the text
            score = fuzz.partial_ratio(simple_pattern, text) / 100.0

            # Also try token sort ratio for word-order variations
            sort_score = fuzz.token_sort_ratio(simple_pattern, text) / 100.0
            score = max(score, sort_score)

            if score > best_score and score > 0.5:
                best_score = score

                # Try to extract entities from text
                entity_dict = self._extract_entities_fuzzy(text, pattern, entities)

                intent_def = self._intents.get(intent_name, {})

                best_match = {
                    "intent": intent_name,
                    "entities": entity_dict,
                    "confidence": round(best_score * 0.9, 3),  # Slight penalty for fuzzy
                    "tier": intent_def.get("tier", "caution"),
                    "response_template": intent_def.get("response"),
                    "matched_pattern": pattern,
                }

        return best_match

    def _extract_entities_fuzzy(self, text: str, pattern: str,
                                 entities: list[str]) -> dict[str, str]:
        """
        Best-effort entity extraction for fuzzy matches.
        Extracts entity values by removing known keywords from the text.
        """
        if not entities:
            return {}

        entity_dict = {}

        # Get the non-entity parts of the pattern as keywords
        keywords = re.sub(r"\{.*?\}", " ", pattern).strip().lower().split()

        # Remove keywords from text to get entity values
        remaining = text.lower()
        for keyword in keywords:
            remaining = remaining.replace(keyword, "", 1).strip()

        # If we have remaining text and exactly one entity, assign it
        if remaining and len(entities) == 1:
            entity_dict[entities[0]] = remaining.strip()
        elif remaining and len(entities) > 1:
            # For multiple entities, just assign to the first one
            entity_dict[entities[0]] = remaining.strip()

        return entity_dict

    @staticmethod
    def _unknown_result() -> dict[str, Any]:
        return {
            "intent": "unknown",
            "entities": {},
            "confidence": 0.0,
            "tier": "safe",
            "response_template": None,
        }
