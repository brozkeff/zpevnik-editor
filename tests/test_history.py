"""Unit a regresní testy pro Undo / Redo historii změn a počítadlo neuložených změn."""

from __future__ import annotations

from zpevnik_editor.history import HistoryStack
from zpevnik_editor.models import Database, Song


def _make_db(title: str) -> Database:
    return Database(songs=[Song(song_id="1", title=title, groupname="[local]")])


def test_undo_redo_and_unsaved_count() -> None:
    history = HistoryStack()
    assert not history.can_undo
    assert not history.can_redo
    assert history.unsaved_count == 0

    db0 = _make_db("Původní")
    db1 = _make_db("Změna 1")
    db2 = _make_db("Změna 2")

    history.record("Úprava 1", db0, db1)
    assert history.unsaved_count == 1
    assert history.undo_description == "Úprava 1"
    assert history.redo_description is None

    history.record("Úprava 2", db1, db2)
    assert history.unsaved_count == 2
    assert [e.description for _, e in history.unsaved_entries()] == ["Úprava 1", "Úprava 2"]

    desc, restored = history.undo()  # type: ignore[misc]
    assert desc == "Úprava 2"
    assert restored.songs[0].title == "Změna 1"
    assert history.unsaved_count == 1
    assert history.redo_description == "Úprava 2"

    desc2, restored2 = history.undo()  # type: ignore[misc]
    assert desc2 == "Úprava 1"
    assert restored2.songs[0].title == "Původní"
    assert history.unsaved_count == 0

    desc3, restored3 = history.redo()  # type: ignore[misc]
    assert desc3 == "Úprava 1"
    assert restored3.songs[0].title == "Změna 1"
    assert history.unsaved_count == 1


def test_mark_saved_and_undo_past_save_point() -> None:
    history = HistoryStack()
    db0 = _make_db("A")
    db1 = _make_db("B")
    db2 = _make_db("C")

    history.record("A->B", db0, db1)
    history.mark_saved()
    assert history.unsaved_count == 0

    # Vrácení změny před uložený bod
    history.undo()
    assert history.unsaved_count == 1
    entries = history.unsaved_entries()
    assert len(entries) == 1
    assert entries[0][0] == "-"

    # Nová změna přepíše Redo větev obsahující save point
    history.record("A->C", db0, db2)
    assert history.unsaved_count == 1
    assert not history.can_redo
    assert history.unsaved_entries()[0][1].description == "A->C"
