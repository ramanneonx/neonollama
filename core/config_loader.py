"""
N.E.O.N Config Loader
Loads and caches config.yaml, with automatic AppData fallback for bundled exe.
Supports runtime env variable overrides for API keys.
"""
import os
import logging
from typing import Any

import yaml

logger = logging.getLogger("neon.config_loader")

_config: dict | None = None


def load_config() -> dict:
    """Load config.yaml from project root (dev) or AppData (bundled). Caches result."""
    global _config
    if _config is not None:
        return _config

    from core.path_utils import get_bundle_path, get_persistent_root

    candidates = [
        get_bundle_path("config.yaml"),
        os.path.join(get_persistent_root(), "config.yaml"),
    ]

    for path in candidates:
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    _config = yaml.safe_load(f) or {}
                logger.info(f"Config loaded from: {path}")
                _apply_env_overrides(_config)
                return _config
            except Exception as e:
                logger.warning(f"Failed to load config from {path}: {e}")

    logger.error("No config.yaml found. Using empty defaults.")
    _config = {}
    return _config


def get_config() -> dict:
    """Get cached config (load if needed)."""
    return _config if _config is not None else load_config()


def reload_config() -> dict:
    """Force reload config from disk."""
    global _config
    _config = None
    return load_config()


def _apply_env_overrides(cfg: dict):
    """Override config api_keys with environment variables if set."""
    env_keys = {
        "GROK_API_KEY":   ("api_keys", "grok"),
        "GROQ_API_KEY":   ("api_keys", "groq"),
        "OPENAI_API_KEY": ("api_keys", "openai"),
        "GEMINI_API_KEY": ("api_keys", "gemini"),
    }
    for env_var, (section, key) in env_keys.items():
        val = os.environ.get(env_var, "").strip()
        if val:
            if section not in cfg:
                cfg[section] = {}
            cfg[section][key] = val
            logger.debug(f"API key '{key}' loaded from env var {env_var}")


def get(key: str, default: Any = None) -> Any:
    """Convenience: get a top-level config key."""
    return get_config().get(key, default)
