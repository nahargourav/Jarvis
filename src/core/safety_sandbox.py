"""
Safety Sandbox — Command Whitelist & OS Protection

Enforces strict rules about what Jarvis can and cannot do.
Uses a WHITELIST approach: only pre-defined actions are allowed.
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger("jarvis.safety")

# User home directory
USER_HOME = Path.home()

# Allowed directories for write/delete operations
DEFAULT_ALLOWED_WRITE_DIRS = [
    USER_HOME / "Desktop",
    USER_HOME / "Documents",
    USER_HOME / "Downloads",
    USER_HOME / "Pictures",
    USER_HOME / "Videos",
    USER_HOME / "Music",
]

# Blocked file extensions for write/delete
BLOCKED_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".ps1", ".vbs", ".reg",
    ".sys", ".dll", ".msi", ".com", ".scr",
}

# Known safe intents that need no confirmation
SAFE_INTENTS = {
    "open_application", "volume_up", "volume_down", "set_volume",
    "brightness_up", "brightness_down", "set_brightness",
    "minimize_window", "maximize_window", "switch_window", "show_desktop",
    "system_status", "battery_status", "time_query", "date_query",
    "list_processes", "screenshot", "web_search",
    "jarvis_status", "jarvis_stop", "jarvis_performance",
    "search_file", "open_file", "mute", "unmute",
}

# Intents requiring verbal confirmation
CAUTION_INTENTS = {
    "close_application", "kill_process", "lock_screen",
}

# Intents requiring double confirmation
DANGEROUS_INTENTS = {
    "shutdown", "restart", "sleep_mode",
}

# Intents that are completely blocked
BLOCKED_INTENTS: set[str] = set()  # None blocked at Phase 1


class SafetySandbox:
    """
    Validates commands before execution.
    Every command must pass through this sandbox.
    """

    def __init__(self, allowed_write_dirs: list[Path] | None = None) -> None:
        self._allowed_write_dirs = allowed_write_dirs or DEFAULT_ALLOWED_WRITE_DIRS

    def classify_intent(self, intent: str) -> str:
        """
        Classify an intent's safety tier.

        Returns: 'safe', 'caution', 'dangerous', or 'blocked'
        """
        if intent in BLOCKED_INTENTS:
            return "blocked"
        if intent in DANGEROUS_INTENTS:
            return "dangerous"
        if intent in CAUTION_INTENTS:
            return "caution"
        if intent in SAFE_INTENTS:
            return "safe"
        # Unknown intents default to caution
        return "caution"

    def validate_path(self, path_str: str, operation: str = "read") -> tuple[bool, str]:
        """
        Validate a file path for safety.

        Args:
            path_str: The path to validate
            operation: 'read', 'write', or 'delete'

        Returns:
            (is_valid, reason)
        """
        try:
            path = Path(path_str).resolve()
        except Exception:
            return False, "Invalid path format"

        # Block path traversal attempts
        if ".." in str(path_str):
            return False, "Path traversal not allowed"

        # Block UNC paths
        if str(path).startswith("\\\\"):
            return False, "Network paths not allowed"

        # Read operations are generally safe
        if operation == "read":
            if path.exists():
                return True, "OK"
            return False, "File not found"

        # Write/delete operations need stricter checks
        if operation in ("write", "delete"):
            # Check extension
            if path.suffix.lower() in BLOCKED_EXTENSIONS:
                return False, f"Cannot {operation} files with extension {path.suffix}"

            # Check if path is in allowed directories
            path_allowed = any(
                self._is_subpath(path, allowed)
                for allowed in self._allowed_write_dirs
            )
            if not path_allowed:
                return False, f"Path not in allowed directories for {operation}"

            # Block system directories
            system_dirs = [
                Path("C:/Windows"),
                Path("C:/Program Files"),
                Path("C:/Program Files (x86)"),
                Path(os.environ.get("SystemRoot", "C:/Windows")),
            ]
            for sys_dir in system_dirs:
                if self._is_subpath(path, sys_dir):
                    return False, "Cannot modify system files"

            return True, "OK"

        return False, f"Unknown operation: {operation}"

    def validate_numeric_value(self, value: Any, min_val: int = 0,
                                max_val: int = 100) -> int:
        """Clamp a numeric value to safe bounds."""
        try:
            v = int(float(value))
            return max(min_val, min(max_val, v))
        except (ValueError, TypeError):
            return min_val

    @staticmethod
    def _is_subpath(path: Path, parent: Path) -> bool:
        """Check if path is under parent directory."""
        try:
            path.resolve().relative_to(parent.resolve())
            return True
        except ValueError:
            return False
