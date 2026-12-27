"""Regresní testy změn výběru a ukládání v reálném Tk."""

import os
import sys
from tkinter import filedialog, messagebox
from unittest.mock import Mock

import pytest

from zpevnik_editor import __version__
from zpevnik_editor.gui.app import EditorApp
from zpevnik_editor.models import Song
from zpevnik_editor.xml_io import load_database, save_database


@pytest.fixture
def editor(tmp_path, monkeypatch):
    if sys.platform.startswith("linux") and not os.getenv("DISPLAY"):
        pytest.skip("Testy Tk spusťte přes xvfb-run.")
    monkeypatch.setattr(EditorApp, "_prompt_open_on_startup", lambda self: None)
    root = EditorApp(tmp_path / "exporty")
    errors = []
    root.report_callback_exception = lambda *exc: errors.append(exc)
    root.document.db.songs = [Song("1", title="Les"), Song("2", title="Louka")]
    root.songs_tab.select_song(root.document.db.songs[0].key)
    root.update()
    yield root
    root.destroy()
    assert not errors


def test_window_title_uses_current_version(editor):
    assert editor.title().startswith(f"Editor Zpěvník / Zpěvník+ v{__version__}")


@pytest.mark.parametrize("answer", [True, False, None])
def test_selection(editor, monkeypatch, answer):
    tab = editor.songs_tab
    ask = Mock(return_value=answer)
    monkeypatch.setattr(messagebox, "askyesnocancel", ask)
    tab.var_title.set("Smrk")
    tab.text_widget.insert("1.0", "  C\nLes\n")
    tab.search_var.set("L")
    tab.table._on_heading_click("title")
    editor.update()
    assert tab.pending and not ask.called
    tab.tree.selection_set("s1")
    editor.update()
    ask.assert_called_once()
    assert tab.var_title.get() == ("Smrk" if answer is None else "Louka")
    assert tab.pending == (answer is None)
    assert editor.document.db.songs[0].songtext == ("  C\nLes\n" if answer else "")
    assert tab.tree.selection() == (("s0",) if answer is None else ("s1",))


def test_save_as_undo(editor, tmp_path, monkeypatch):
    db = editor.document.db
    db.source_path = tmp_path / "old.xml"
    save_database(db, db.source_path)
    target = tmp_path / "new.xml"
    monkeypatch.setattr(filedialog, "asksaveasfilename", lambda **kw: str(target))
    editor.songs_tab.text_widget.insert("1.0", "  G\n")
    assert editor._save_as_dialog()
    assert load_database(target).songs[0].songtext == "  G\n"
    editor._undo()
    assert editor.document.db.source_path == target
    assert editor.document.history.unsaved_count == 1
    editor._redo()
    assert editor.document.db.source_path == target
    assert not editor.document.history.unsaved_count


def test_cancel_invalid_and_failed_save(editor, monkeypatch, tmp_path):
    tab = editor.songs_tab
    monkeypatch.setattr(messagebox, "askyesnocancel", lambda *a, **kw: None)
    tab.var_step.set("--2")
    editor.notebook.select(1)
    editor.update()
    assert editor.notebook.index("current") == 0
    assert not editor._confirm_discard_if_dirty()
    monkeypatch.setattr(messagebox, "askyesnocancel", lambda *a, **kw: True)
    monkeypatch.setattr(messagebox, "showerror", Mock())
    editor.document.db.source_path = tmp_path / "song.xml"
    assert not editor._confirm_discard_if_dirty()
    assert tab.pending
    tab.var_step.set("-2")
    monkeypatch.setattr("zpevnik_editor.document.save_database", Mock(side_effect=OSError()))
    assert not editor._confirm_discard_if_dirty()
    assert editor.document.history.unsaved_count
    assert editor.document.db.songs[0].step == "-2"


def test_merge_changed_inputs(editor, tmp_path):
    tab = editor.merge_tab
    for name, var in (("a.xml", tab.path_a_var), ("b.xml", tab.path_b_var)):
        var.set(str(save_database(editor.document.db, tmp_path / name)))
    tab._analyze()
    assert tab._plan
    tab.path_a_var.set("")
    assert tab._plan is None


def test_click_change_details(editor):
    from zpevnik_editor.gui.changes import ChangesDialog

    editor.document.saved = editor.document.db.copy()
    tab = editor.songs_tab
    tab.var_title.set("Smrk")
    assert tab.apply_changes()
    tab.text_widget.insert("1.0", "Rozepsaný text")
    editor.update()
    editor.unsaved_label.event_generate("<Button-1>")
    editor.update()
    dialog = next(w for w in editor.winfo_children() if isinstance(w, ChangesDialog))
    assert dialog.detail.winfo_viewable()
    assert "+Rozepsaný text" in dialog.detail.get("1.0", "end")
    for row in ("total", "0"):
        dialog.tree.selection_set(row)
        editor.update()
        text = dialog.detail.get("1.0", "end")
        assert "-Les" in text and "+Smrk" in text
    dialog.destroy()
    assert tab.pending
