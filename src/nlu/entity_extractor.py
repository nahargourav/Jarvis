"""
Entity Extractor — Extract structured data from user text.

Handles: app names, numbers, directions, time expressions, and pronouns.
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger("jarvis.nlu.entity")

# Common number words
NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
    "ninety": 90, "hundred": 100,
}

# Direction synonyms
DIRECTION_UP = {"up", "increase", "raise", "higher", "louder", "more", "brighter"}
DIRECTION_DOWN = {"down", "decrease", "lower", "softer", "quieter", "less", "dimmer"}


class EntityExtractor:
    """
    Extracts and refines entities from classified intent results.
    """

    def extract_number(self, text: str) -> int | None:
        """Extract a numeric value from text."""
        # Try direct number
        match = re.search(r"\b(\d+)\b", text)
        if match:
            return int(match.group(1))

        # Try number words
        text_lower = text.lower()
        for word, value in NUMBER_WORDS.items():
            if word in text_lower:
                return value

        return None

    def extract_direction(self, text: str) -> str | None:
        """Extract direction (up/down) from text."""
        words = set(text.lower().split())
        if words & DIRECTION_UP:
            return "up"
        if words & DIRECTION_DOWN:
            return "down"
        return None

    def refine_entities(self, intent: str, entities: dict[str, Any],
                        text: str) -> dict[str, Any]:
        """
        Refine extracted entities with additional processing.

        Adds missing entities that can be inferred from text.
        """
        refined = dict(entities)

        # Extract numeric value if entity is present but needs parsing
        if "value" in refined:
            num = self.extract_number(str(refined["value"]))
            if num is not None:
                refined["value"] = num

        # For volume/brightness intents, try to extract value from text
        if intent in ("set_volume", "set_brightness") and "value" not in refined:
            num = self.extract_number(text)
            if num is not None:
                refined["value"] = num

        # For direction-based intents
        if intent in ("volume_up", "volume_down", "brightness_up", "brightness_down"):
            direction = self.extract_direction(text)
            if direction:
                refined["direction"] = direction

        # Clean up app names
        if "app_name" in refined:
            refined["app_name"] = self._clean_app_name(refined["app_name"])

        return refined

    @staticmethod
    def _clean_app_name(name: str) -> str:
        """Clean and normalize an application name."""
        # Remove common filler words
        fillers = {"the", "a", "an", "my", "please", "app", "application", "program"}
        words = name.lower().split()
        cleaned = [w for w in words if w not in fillers]
        return " ".join(cleaned).strip() if cleaned else name.lower().strip()
