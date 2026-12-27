"""Otevřený dokument, jeho historie a bezpečné ukládání bez závislosti na Tk."""

from pathlib import Path

from zpevnik_editor.backups import BackupManager
from zpevnik_editor.history import HistoryStack
from zpevnik_editor.models import Database
from zpevnik_editor.xml_io import load_database, save_database


class Document:
    def __init__(self, backups: BackupManager) -> None:
        self.backups = backups
        self.db = Database()
        self.saved = Database()
        self.history = HistoryStack()

    def open(self, path: Path) -> Database:
        self.db = load_database(path)
        self.saved = self.db.copy()
        self.history.reset()
        return self.db

    def save(self, target: Path, reason: str) -> None:
        if target.exists():
            self.backups.create_backup(target, reason=reason)
        save_database(self.db, target)
        self.db.source_path = target
        self.saved = self.db.copy()
        self.history.mark_saved()

    def navigate(self, forward: bool) -> str | None:
        result = self.history.redo() if forward else self.history.undo()
        if result is None:
            return None
        description, restored = result
        # Uložit jako mění cíl i pro starší snímky v historii.
        restored.source_path = self.db.source_path
        self.db = restored
        return description
