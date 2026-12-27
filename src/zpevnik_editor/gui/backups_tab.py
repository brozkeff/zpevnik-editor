"""Záložka pro správu záloh a verzí XML v `exporty/YYYY-MM-DD/`."""

from __future__ import annotations

import os
import subprocess
import sys
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from zpevnik_editor.backups import BackupEntry, BackupManager, compare_databases
from zpevnik_editor.models import Database
from zpevnik_editor.xml_io import load_database


class BackupsTab(ttk.Frame):
    """Historie záloh, porovnání s aktuální DB a jednokliková obnova."""

    def __init__(
        self,
        parent: ttk.Notebook,
        backup_manager: BackupManager,
        get_db: Callable[[], Database],
        on_open_file: Callable[[Path], None],
    ) -> None:
        super().__init__(parent, padding=6)
        self._backup_manager = backup_manager
        self._get_db = get_db
        self._on_open_file = on_open_file
        self._entries: dict[str, BackupEntry] = {}

        self._build_ui()

    def _build_ui(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill=tk.X, pady=(0, 6))

        ttk.Button(top, text="Vytvořit zálohu aktuální DB", command=self._snapshot_now).pack(
            side=tk.LEFT
        )
        ttk.Button(top, text="Obnovit seznam", command=self.refresh).pack(side=tk.LEFT, padx=4)
        ttk.Button(top, text="Porovnat s aktuální DB", command=self._compare_selected).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(top, text="Otevřít v editoru", command=self._open_selected).pack(side=tk.LEFT)
        ttk.Button(top, text="Obnovit do souboru...", command=self._restore_selected).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(top, text="Otevřít složku exporty", command=self._open_folder).pack(
            side=tk.RIGHT
        )

        body = ttk.Frame(self)
        body.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(
            body,
            columns=("created", "path", "songs", "playlists", "reason", "note"),
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("created", text="Datum a čas")
        self.tree.heading("path", text="Soubor v exporty/")
        self.tree.heading("songs", text="Písně")
        self.tree.heading("playlists", text="Playlisty")
        self.tree.heading("reason", text="Důvod")
        self.tree.heading("note", text="Poznámka")
        self.tree.column("created", width=150)
        self.tree.column("path", width=330)
        self.tree.column("songs", width=60, anchor=tk.CENTER)
        self.tree.column("playlists", width=70, anchor=tk.CENTER)
        self.tree.column("reason", width=110)
        self.tree.column("note", width=220)

        vsb = ttk.Scrollbar(body, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.info_label = ttk.Label(self, text="Zálohy se ukládají do exporty/YYYY-MM-DD/.")
        self.info_label.pack(anchor=tk.W, pady=(4, 0))

    def refresh(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self._entries.clear()
        for idx, entry in enumerate(self._backup_manager.list_backups()):
            iid = f"b{idx}"
            self._entries[iid] = entry
            self.tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(
                    entry.created_at.replace("T", " "),
                    entry.relative_path,
                    entry.songs_count,
                    entry.playlists_count,
                    entry.reason,
                    entry.note,
                ),
            )
        self.info_label.configure(
            text=(
                f"Záloh v manifestu: {len(self._entries)} "
                f"(složka: {self._backup_manager.exports_root.resolve()})"
            )
        )

    def _selected_entry(self) -> BackupEntry | None:
        sel = self.tree.selection()
        if not sel:
            return None
        return self._entries.get(sel[0])

    def _snapshot_now(self) -> None:
        note = simpledialog.askstring(
            "Nová záloha", "Poznámka k této verzi (nepovinné):", parent=self
        )
        if note is None:
            return
        db = self._get_db()
        entry, created = self._backup_manager.create_snapshot_from_db(
            db, reason="manual", note=note.strip()
        )
        self.refresh()
        if created:
            messagebox.showinfo("Záloha vytvořena", f"Uloženo jako:\n{entry.relative_path}")
        else:
            messagebox.showinfo(
                "Beze změny",
                f"Identický obsah (SHA-256) už existuje:\n{entry.relative_path}",
            )

    def _compare_selected(self) -> None:
        entry = self._selected_entry()
        if entry is None:
            return
        path = self._backup_manager.resolve_path(entry)
        if not path.exists():
            messagebox.showerror("Chybějící soubor", f"Záloha nebyla nalezena:\n{path}")
            return
        old_db = load_database(path)
        diff = compare_databases(old_db, self._get_db())
        lines = [
            f"Porovnání: {entry.relative_path} → aktuální stav",
            "",
            f"Písně: +{diff.added_songs} přidáno, -{diff.removed_songs} smazáno, "
            f"~{diff.changed_songs} změněno",
            f"Playlisty: +{diff.added_playlists} přidáno, -{diff.removed_playlists} smazáno, "
            f"~{diff.changed_playlists} změněno",
        ]
        if diff.sample_changes:
            lines.append("")
            lines.append("Ukázka změn:")
            lines.extend(diff.sample_changes)
        messagebox.showinfo("Porovnání verzí", "\n".join(lines))

    def _open_selected(self) -> None:
        entry = self._selected_entry()
        if entry is None:
            return
        path = self._backup_manager.resolve_path(entry)
        if not path.exists():
            messagebox.showerror("Chybějící soubor", f"Záloha nebyla nalezena:\n{path}")
            return
        self._on_open_file(path)

    def _restore_selected(self) -> None:
        entry = self._selected_entry()
        if entry is None:
            return
        target = filedialog.asksaveasfilename(
            title="Obnovit zálohu do souboru",
            defaultextension=".xml",
            filetypes=[("Zpěvník XML", "*.xml"), ("Všechny soubory", "*.*")],
        )
        if not target:
            return
        self._backup_manager.restore_to(entry, target)
        self.refresh()
        messagebox.showinfo("Obnoveno", f"Záloha byla obnovena do:\n{target}")

    def _open_folder(self) -> None:
        root = self._backup_manager.exports_root.resolve()
        root.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(str(root))
            else:
                subprocess.Popen(["xdg-open", str(root)])
        except OSError as exc:
            messagebox.showerror("Chyba", f"Složku se nepodařilo otevřít:\n{exc}")
