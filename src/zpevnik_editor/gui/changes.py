"""Přehled úprav s porovnáním vybraného kroku historie."""

from __future__ import annotations

import tkinter as tk
from difflib import unified_diff
from tkinter import ttk

from zpevnik_editor.document import Document
from zpevnik_editor.gui.tables import layout_table
from zpevnik_editor.models import Database, Song


def song_values(song: Song) -> tuple[str, ...]:
    return (
        song.title,
        song.author,
        song.groupname,
        song.song_id,
        song.author_id,
        song.lang,
        song.step or "",
        song.youtube or "",
        song.songtext,
    )


def field_changes(old: tuple[str, ...], new: tuple[str, ...]) -> list[str]:
    labels = (
        "Název",
        "Autor",
        "Zdroj",
        "ID",
        "ID autora",
        "Jazyk",
        "Transpozice",
        "YouTube",
        "Text a akordy",
    )
    lines = []
    for label, before, after in zip(labels, old, new, strict=True):
        if before != after:
            lines.append(label)
            lines.extend(_diff(before.split("\n"), after.split("\n")))
    return lines


def _diff(old: list[str], new: list[str]) -> list[str]:
    return list(unified_diff(old, new, n=2, lineterm=""))[2:]


def database_changes(before: Database, after: Database) -> list[str]:
    lines = []
    left, right = before.song_index(), after.song_index()
    for key in sorted(left.keys() | right.keys()):
        old, new = left.get(key), right.get(key)
        if old == new:
            continue
        lines.append(f"Píseň {key.format_label()}")
        if old and new:
            lines.extend(field_changes(song_values(old), song_values(new)))
        elif old:
            lines.append(f"-{old.title}")
        elif new:
            lines.append(f"+{new.title}")

    def playlists(db: Database) -> dict[str, list[str]]:
        return {
            p.playlist_id: [p.title, *(e.key.format_label() for e in p.entries)]
            for p in db.playlists
        }

    first, second = playlists(before), playlists(after)
    for pid in sorted(first.keys() | second.keys()):
        if first.get(pid) != second.get(pid):
            lines.append(f"Playlist {pid}")
            lines.extend(_diff(first.get(pid, []), second.get(pid, [])))
    return lines


class ChangesDialog(tk.Toplevel):
    def __init__(self, parent: tk.Tk, document: Document, draft: list[str]):
        super().__init__(parent)
        self.withdraw()
        self.title("Neuložené změny")
        self.transient(parent)
        self.geometry("780x540")
        self.minsize(480, 320)
        self.bind("<Escape>", lambda _: self.destroy())
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill=tk.BOTH, expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)
        frame.rowconfigure(3, weight=2)
        ttk.Label(frame, text="Neuložené změny", font="TkHeadingFont").grid(
            row=0, sticky="w", pady=(0, 6)
        )
        body = ttk.Frame(frame)
        body.grid(row=1, sticky="nsew")
        self.tree = ttk.Treeview(
            body,
            columns=("time", "action", "description"),
            show="headings",
            selectmode="browse",
            height=4,
        )
        for col, label, width in (
            ("time", "Čas", 90),
            ("action", "Stav", 130),
            ("description", "Popis změny", 480),
        ):
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width)
        layout_table(self.tree)
        ttk.Label(frame, text="− Původní hodnota     + Nová hodnota").grid(
            row=2, sticky="w", pady=6
        )
        panel = ttk.Frame(frame)
        panel.grid(row=3, sticky="nsew")
        self.detail = tk.Text(
            panel, font="TkFixedFont", wrap="none", height=8, width=40, padx=8, pady=6
        )
        self.detail.tag_configure("+", foreground="#005b46", background="#def4ef")
        self.detail.tag_configure("-", foreground="#922d20", background="#fbe8e4")
        self.detail.tag_configure("@", foreground="#597184")
        y = ttk.Scrollbar(panel, command=self.detail.yview)
        x = ttk.Scrollbar(panel, orient="horizontal", command=self.detail.xview)
        self.detail.configure(xscrollcommand=x.set, yscrollcommand=y.set)
        panel.rowconfigure(0, weight=1)
        panel.columnconfigure(0, weight=1)
        self.detail.grid(row=0, column=0, sticky="nsew")
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")
        ttk.Button(frame, text="Zavřít", command=self.destroy).grid(row=4, sticky="e", pady=(8, 0))

        entries = document.history.unsaved_entries()
        if draft:
            self.tree.insert(
                "", "end", iid="draft", values=("—", "Rozepsáno", "Úpravy ve formuláři")
            )
        if document.history.unsaved_count:
            self.tree.insert(
                "", "end", iid="total", values=("—", "Souhrn", "Databáze od posledního uložení")
            )
        for index, (direction, entry) in enumerate(entries):
            action = "Změna" if direction == "+" else "Vráceno"
            self.tree.insert(
                "", "end", iid=str(index), values=(entry.timestamp, action, entry.description)
            )

        def show(_event: object) -> None:
            selection = self.tree.selection()
            if not selection:
                return
            row = selection[0]
            if row == "draft":
                lines = draft
            elif row == "total":
                lines = database_changes(document.saved, document.db)
            else:
                direction, entry = entries[int(row)]
                old, new = entry.before, entry.after
                if direction == "-":
                    old, new = new, old
                lines = database_changes(old, new)
            self.detail.configure(state="normal")
            self.detail.delete("1.0", "end")
            for line in lines or ["Bez rozdílů v písních a playlistech."]:
                self.detail.insert("end", line + "\n", (line[:1],))
            self.detail.configure(state="disabled")

        self.tree.bind("<<TreeviewSelect>>", show)
        self.tree.selection_set(self.tree.get_children()[0])
        self.deiconify()
        self.wait_visibility()
        self.grab_set()
        self.tree.focus_set()
