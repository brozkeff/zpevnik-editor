"""Kontrola otevření složky záloh na podporovaných systémech."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from zpevnik_editor.gui import backups_tab


def test_open_backup_folder_linux(tmp_path: Path, monkeypatch) -> None:
    opener = Mock()
    monkeypatch.setattr(backups_tab.sys, "platform", "linux")
    monkeypatch.setattr(backups_tab.subprocess, "Popen", opener)
    tab = SimpleNamespace(_backup_manager=SimpleNamespace(exports_root=tmp_path / "exporty"))

    backups_tab.BackupsTab._open_folder(tab)

    opener.assert_called_once_with(["xdg-open", str(tmp_path / "exporty")])
    assert (tmp_path / "exporty").is_dir()
