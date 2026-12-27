"""Společné řazení a volba sloupců v obou seznamech písní."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk
from typing import Literal

from zpevnik_editor.models import Song
from zpevnik_editor.sorting import cycle_sort_state, czech_sort_key, sort_heading_text

Columns = tuple[tuple[str, str, int, Literal["w", "center"]], ...]


class SongTable:
    def __init__(self, tree: ttk.Treeview, columns: Columns, refresh: Callable[[], None]):
        self.tree = tree
        self.columns = columns
        self.refresh = refresh
        self._sort_col: str | None = None
        self._sort_desc = False
        self._visible_cols = {col for col, _, _, _ in columns}
        self._col_vars = {}
        for col, label, width, anchor in columns:
            tree.heading(col, text=label, command=lambda c=col: self._on_heading_click(c))
            tree.column(col, width=width, anchor=anchor)
            self._col_vars[col] = tk.BooleanVar(tree, value=True)
        tree.bind("<Button-3>", self._on_tree_right_click)

    def sort(self, rows: list[tuple[int, Song]]) -> None:
        col = self._sort_col
        if col:
            rows.sort(key=lambda pair: self._song_sort_key(pair[1], col), reverse=self._sort_desc)

    def _song_sort_key(self, song: Song, col: str) -> tuple:
        if col == "title":
            return czech_sort_key(song.title)
        if col == "author":
            return czech_sort_key(song.author)
        if col == "source":
            return czech_sort_key(song.source_type)
        if col == "id":
            return czech_sort_key(song.song_id)
        if col == "step":
            raw = (song.step or "").strip()
            if raw and raw.removeprefix("-").isdecimal():
                return (0, int(raw))
            return (1, czech_sort_key(raw))
        if col == "yt":
            return (0 if song.youtube else 1,)
        return czech_sort_key(song.title)

    def _update_headings(self) -> None:
        for col, label, _, _ in self.columns:
            self.tree.heading(
                col,
                text=sort_heading_text(label, col, self._sort_col, self._sort_desc),
            )

    def _on_heading_click(self, col: str) -> None:
        self._sort_col, self._sort_desc = cycle_sort_state(self._sort_col, self._sort_desc, col)
        self._update_headings()
        self.refresh()

    def _clear_sort(self) -> None:
        self._sort_col = None
        self._sort_desc = False
        self._update_headings()
        self.refresh()

    def _toggle_column(self, col: str) -> None:
        if self._col_vars[col].get():
            self._visible_cols.add(col)
        else:
            if len(self._visible_cols) <= 1:
                self._col_vars[col].set(True)
                return
            self._visible_cols.discard(col)
        display = [c for c, _, _, _ in self.columns if c in self._visible_cols]
        self.tree.configure(displaycolumns=display)

    def _on_tree_right_click(self, event: tk.Event[tk.Misc]) -> None:
        region = self.tree.identify_region(event.x, event.y)
        if region != "heading":
            return
        menu = tk.Menu(self.tree, tearoff=False)
        menu.add_command(
            label="Zrušit řazení (původní pořadí)",
            command=self._clear_sort,
            state=tk.NORMAL if self._sort_col is not None else tk.DISABLED,
        )
        menu.add_separator()
        for col, label, _, _ in self.columns:
            menu.add_checkbutton(
                label=f"Zobrazit sloupec: {label}",
                variable=self._col_vars[col],
                command=lambda c=col: self._toggle_column(c),
            )
        menu.tk_popup(event.x_root, event.y_root)
