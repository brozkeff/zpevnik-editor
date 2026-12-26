"""Správa historie změn (Undo / Redo) pro neuložené úpravy databáze."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from zpevnik_editor.models import Database


@dataclass(slots=True)
class HistoryEntry:
    """Jeden krok v historii změn."""

    description: str
    before: Database
    after: Database
    timestamp: str


class HistoryStack:
    """Lineární Undo / Redo zásobník nad snímky `Database`.

    Sleduje pozici posledního uloženého stavu (`_saved_index`), takže vrácení změn
    zpět na uložený stav automaticky sníží počet neuložených změn na 0.
    """

    def __init__(self, max_entries: int = 100) -> None:
        self._max_entries = max_entries
        self._entries: list[HistoryEntry] = []
        self._cursor = 0
        self._saved_index = 0

    @property
    def can_undo(self) -> bool:
        return self._cursor > 0

    @property
    def can_redo(self) -> bool:
        return self._cursor < len(self._entries)

    @property
    def undo_description(self) -> str | None:
        if not self.can_undo:
            return None
        return self._entries[self._cursor - 1].description

    @property
    def redo_description(self) -> str | None:
        if not self.can_redo:
            return None
        return self._entries[self._cursor].description

    @property
    def unsaved_count(self) -> int:
        if self._saved_index < 0:
            return max(1, self._cursor)
        return abs(self._cursor - self._saved_index)

    def unsaved_entries(self) -> list[tuple[str, HistoryEntry]]:
        """Vrátí seznam změn mezi uloženým a aktuálním stavem.

        Každá položka je dvojice `(směr, entry)`, kde směr je `"+"` pro provedenou
        změnu vpřed nebo `"-"` pro změnu vrácenou za bod posledního uložení.
        """
        if self._saved_index < 0:
            return [("+", e) for e in self._entries[: self._cursor]]
        if self._cursor > self._saved_index:
            return [("+", e) for e in self._entries[self._saved_index : self._cursor]]
        if self._cursor < self._saved_index:
            return [("-", e) for e in reversed(self._entries[self._cursor : self._saved_index])]
        return []

    def record(self, description: str, before: Database, after: Database) -> None:
        """Zaznamená novou změnu a zahodí případnou větev Redo."""
        if self._cursor < len(self._entries):
            del self._entries[self._cursor :]
            if self._saved_index > self._cursor:
                # Bod uložení ležel ve větvi Redo, která byla právě přepsána.
                self._saved_index = -1

        entry = HistoryEntry(
            description=description,
            before=before.copy(),
            after=after.copy(),
            timestamp=datetime.now().strftime("%H:%M:%S"),
        )
        self._entries.append(entry)
        self._cursor += 1

        if len(self._entries) > self._max_entries:
            overflow = len(self._entries) - self._max_entries
            del self._entries[:overflow]
            self._cursor = max(0, self._cursor - overflow)
            if self._saved_index >= 0:
                self._saved_index -= overflow

    def undo(self) -> tuple[str, Database] | None:
        """Vrátí předchozí stav databáze a popis vrácené změny."""
        if not self.can_undo:
            return None
        self._cursor -= 1
        entry = self._entries[self._cursor]
        return entry.description, entry.before.copy()

    def redo(self) -> tuple[str, Database] | None:
        """Znovu provede další změnu v historii."""
        if not self.can_redo:
            return None
        entry = self._entries[self._cursor]
        self._cursor += 1
        return entry.description, entry.after.copy()

    def mark_saved(self) -> None:
        """Označí aktuální pozici kurzoru jako uloženou."""
        self._saved_index = self._cursor

    def reset(self) -> None:
        """Vymaže celou historii změn (např. při otevření jiného souboru)."""
        self._entries.clear()
        self._cursor = 0
        self._saved_index = 0
