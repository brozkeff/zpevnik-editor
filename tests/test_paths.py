"""Unit testy pro řešení cest (dev režim i PyInstaller --onefile freeze)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from zpevnik_editor.paths import app_base_dir, assets_dir, default_exports_dir, is_frozen


def test_dev_paths() -> None:
    assert not is_frozen()
    assert default_exports_dir() == app_base_dir() / "exporty"
    assert (assets_dir() / "app_icon.ico").is_file()
    assert (assets_dir() / "icons" / "open.png").is_file()


@pytest.mark.parametrize("platform", ["win32", "linux", "darwin"])
def test_frozen_paths_keep_exports_outside_meipass(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, platform: str,
) -> None:
    exe_dir = tmp_path / "app"
    meipass_dir = tmp_path / "_MEI12345"
    (meipass_dir / "zpevnik_editor" / "assets").mkdir(parents=True)
    exe_dir.mkdir(parents=True)

    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe_dir / "ZpevnikEditor.exe"))
    monkeypatch.setattr(sys, "_MEIPASS", str(meipass_dir), raising=False)

    assert is_frozen()
    base = exe_dir
    if platform == "darwin":
        base = tmp_path / "Library/Application Support/ZpevnikEditor"
    assert app_base_dir() == base
    assert default_exports_dir() == base / "exporty"
    assert assets_dir() == meipass_dir / "zpevnik_editor" / "assets"
