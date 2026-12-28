"""Řešení cest ke zdrojovým assetům i uživatelským datům (včetně PyInstaller freeze)."""

from __future__ import annotations

import sys
from pathlib import Path


def is_frozen() -> bool:
    """Vrátí True, pokud aplikace běží jako zkompilovaný PyInstaller balíček."""
    return bool(getattr(sys, "frozen", False))


def app_base_dir() -> Path:
    """Kořenová složka pro uživatelská data (mimo `_MEIPASS` kontejner při onefile)."""
    if is_frozen():
        if sys.platform == "darwin":
            return Path.home() / "Library" / "Application Support" / "ZpevnikEditor"
        return Path(sys.executable).resolve().parent
    return Path.cwd()


def default_exports_dir() -> Path:
    """Výchozí složka pro zálohy a exporty (`exporty/` vedle EXE nebo v cwd)."""
    return app_base_dir() / "exporty"


def assets_dir() -> Path:
    """Složka s přibalenými read-only assety (ikony aplikace a tlačítek)."""
    if is_frozen():
        meipass = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
        nested = meipass / "zpevnik_editor" / "assets"
        if nested.exists():
            return nested
        return meipass / "assets"
    return Path(__file__).resolve().parent / "assets"
