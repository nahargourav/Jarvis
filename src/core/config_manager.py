"""
Config Manager — YAML + Environment Variable Loader

Loads settings.yaml and .env, provides typed access to configuration.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

logger = logging.getLogger("jarvis.config")

# Project root is 2 levels up from this file (src/core/config_manager.py)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = PROJECT_ROOT / "models"


class ConfigManager:
    """
    Loads and provides access to Jarvis configuration.

    Usage:
        config = ConfigManager()
        voice = config.get("tts.edge_tts.voice")
        model_size = config.get("stt.whisper.model_size", "base")
    """

    def __init__(self, settings_path: str | Path | None = None) -> None:
        self._settings_path = Path(settings_path) if settings_path else CONFIG_DIR / "settings.yaml"
        self._commands_path = CONFIG_DIR / "commands.yaml"
        self._env_path = CONFIG_DIR / ".env"
        self._settings: dict[str, Any] = {}
        self._commands: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        """Load all configuration files."""
        # Load .env if it exists
        if self._env_path.exists():
            load_dotenv(self._env_path)
            logger.info("Loaded .env from %s", self._env_path)
        else:
            logger.debug("No .env file found at %s", self._env_path)

        # Load settings.yaml
        if self._settings_path.exists():
            with open(self._settings_path, "r", encoding="utf-8") as f:
                self._settings = yaml.safe_load(f) or {}
            logger.info("Loaded settings from %s", self._settings_path)
        else:
            logger.warning("Settings file not found: %s", self._settings_path)

        # Load commands.yaml
        if self._commands_path.exists():
            with open(self._commands_path, "r", encoding="utf-8") as f:
                self._commands = yaml.safe_load(f) or {}
            logger.info("Loaded commands from %s", self._commands_path)

    def get(self, dotted_key: str, default: Any = None) -> Any:
        """
        Get a config value using dot notation.

        Example:
            config.get("stt.whisper.model_size")  →  "base"
            config.get("tts.edge_tts.voice")      →  "en-US-ChristopherNeural"
        """
        keys = dotted_key.split(".")
        value: Any = self._settings
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
            else:
                return default
            if value is None:
                return default
        return value

    def get_env(self, key: str, default: str = "") -> str:
        """Get an environment variable."""
        return os.environ.get(key, default)

    @property
    def commands(self) -> dict[str, Any]:
        """Get the commands/intents configuration."""
        return self._commands.get("intents", {})

    @property
    def project_root(self) -> Path:
        return PROJECT_ROOT

    @property
    def config_dir(self) -> Path:
        return CONFIG_DIR

    @property
    def data_dir(self) -> Path:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        return DATA_DIR

    @property
    def models_dir(self) -> Path:
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        return MODELS_DIR

    @property
    def log_dir(self) -> Path:
        log_dir = DATA_DIR / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        return log_dir

    def reload(self) -> None:
        """Reload configuration from disk."""
        self._load()
        logger.info("Configuration reloaded")
