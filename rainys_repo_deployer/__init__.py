"""Opt-in helper to register Rainy's Extensions remote index in Blender prefs."""

from .core import (
    RAINYS_EXTENSIONS_REPO_MODULE,
    RAINYS_EXTENSIONS_REPO_NAME,
    RAINYS_EXTENSIONS_REPO_URL,
    deploy,
    repo_status,
)
from .ui import draw_preferences, register, unregister

__version__ = "1.0.0"

__all__ = [
    "RAINYS_EXTENSIONS_REPO_MODULE",
    "RAINYS_EXTENSIONS_REPO_NAME",
    "RAINYS_EXTENSIONS_REPO_URL",
    "__version__",
    "draw_preferences",
    "deploy",
    "register",
    "repo_status",
    "unregister",
]
