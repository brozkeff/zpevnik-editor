"""Kontrola otevření složky záloh na podporovaných systémech."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from zpevnik_editor.gui import backups_tab


@pytest.mark.parametrize(("platform", "command"), [("linux", "xdg-open"), ("darwin", "open")])
def test_open_backup_folder(tmp_path: Path, monkeypatch, platform, command) -> None:
    opener = Mock()
    monkeypatch.setattr(backups_tab.sys, "platform", platform)
    monkeypatch.setattr(backups_tab.subprocess, "Popen", opener)
    tab = SimpleNamespace(_backup_manager=SimpleNamespace(exports_root=tmp_path / "exporty"))

    backups_tab.BackupsTab._open_folder(tab)

    opener.assert_called_once_with([command, str(tmp_path / "exporty")])
    assert (tmp_path / "exporty").is_dir()
