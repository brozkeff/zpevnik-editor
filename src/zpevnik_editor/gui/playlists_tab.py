"""Záložka pro správu playlistů a pořadí písní."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, simpledialog, ttk

from zpevnik_editor.models import Database, Playlist, PlaylistEntry, SongKey


class _AddSongDialog(tk.Toplevel):
    """Dialog pro vyhledání a přidání písně do playlistu."""

    def __init__(self, parent: tk.Widget, db: Database) -> None:
        super().__init__(parent)
        self.title("Přidat píseň do playlistu")
        self.geometry("620x420")
        self.transient(parent.winfo_toplevel())
        self.grab_set()

        self._db = db
        self.result: list[SongKey] = []
        self._row_keys: dict[str, SongKey] = {}

        top = ttk.Frame(self, padding=6)
        top.pack(fill=tk.X)
        ttk.Label(top, text="Hledat:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh())
        entry = ttk.Entry(top, textvariable=self.search_var)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        entry.focus_set()

        body = ttk.Frame(self, padding=(6, 0, 6, 0))
        body.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(
            body,
            columns=("title", "author", "source"),
            show="headings",
            selectmode="extended",
        )
        self.tree.heading("title", text="Název")
        self.tree.heading("author", text="Autor")
        self.tree.heading("source", text="Zdroj")
        self.tree.column("title", width=270)
        self.tree.column("author", width=180)
        self.tree.column("source", width=120)
        vsb = ttk.Scrollbar(body, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<Double-1>", lambda *_: self._confirm())

        btns = ttk.Frame(self, padding=6)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Zrušit", command=self.destroy).pack(side=tk.RIGHT, padx=(4, 0))
        ttk.Button(btns, text="Přidat vybrané", command=self._confirm).pack(side=tk.RIGHT)

        self._refresh()

    def _refresh(self) -> None:
        query = self.search_var.get().strip().lower()
        self.tree.delete(*self.tree.get_children())
        self._row_keys.clear()
        for idx, song in enumerate(self._db.songs):
            if query and query not in f"{song.title} {song.author} {song.song_id}".lower():
                continue
            iid = f"r{idx}"
            self._row_keys[iid] = song.key
            self.tree.insert(
                "", tk.END, iid=iid, values=(song.title, song.author, song.source_type)
            )

    def _confirm(self) -> None:
        self.result = [
            self._row_keys[iid] for iid in self.tree.selection() if iid in self._row_keys
        ]
        self.destroy()


class PlaylistsTab(ttk.Frame):
    """Správa playlistů (CRUD, řazení, deduplikace, proklik do písní)."""

    def __init__(
        self,
        parent: ttk.Notebook,
        get_db: Callable[[], Database],
        on_modified: Callable[[str], None],
        on_open_song: Callable[[SongKey], None],
    ) -> None:
        super().__init__(parent, padding=6)
        self._get_db = get_db
        self._on_modified = on_modified
        self._on_open_song = on_open_song
        self._selected_pl_id: str | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        paned = ttk.Panedwindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # Levý panel: seznam playlistů
        left = ttk.Frame(paned, padding=(0, 0, 6, 0))
        paned.add(left, weight=1)

        lf_pl = ttk.LabelFrame(left, text="Playlisty", padding=4)
        lf_pl.pack(fill=tk.BOTH, expand=True)

        self.pl_tree = ttk.Treeview(
            lf_pl,
            columns=("title", "count", "id"),
            show="headings",
            selectmode="browse",
        )
        self.pl_tree.heading("title", text="Název")
        self.pl_tree.heading("count", text="Písní")
        self.pl_tree.heading("id", text="ID")
        self.pl_tree.column("title", width=180)
        self.pl_tree.column("count", width=55, anchor=tk.CENTER)
        self.pl_tree.column("id", width=130)
        vsb_pl = ttk.Scrollbar(lf_pl, orient=tk.VERTICAL, command=self.pl_tree.yview)
        self.pl_tree.configure(yscrollcommand=vsb_pl.set)
        self.pl_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb_pl.pack(side=tk.RIGHT, fill=tk.Y)
        self.pl_tree.bind("<<TreeviewSelect>>", self._on_pl_select)

        pl_btns = ttk.Frame(left)
        pl_btns.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(pl_btns, text="Nový", command=self._new_playlist).pack(side=tk.LEFT)
        ttk.Button(pl_btns, text="Upravit", command=self._rename_playlist).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(pl_btns, text="Smazat", command=self._delete_playlist).pack(side=tk.LEFT)

        # Pravý panel: písně ve vybraném playlistu
        right = ttk.Frame(paned, padding=(6, 0, 0, 0))
        paned.add(right, weight=2)

        lf_entries = ttk.LabelFrame(right, text="Písně v playlistu", padding=4)
        lf_entries.pack(fill=tk.BOTH, expand=True)

        self.entries_tree = ttk.Treeview(
            lf_entries,
            columns=("pos", "title", "author", "source", "id"),
            show="headings",
            selectmode="browse",
        )
        self.entries_tree.heading("pos", text="#")
        self.entries_tree.heading("title", text="Název")
        self.entries_tree.heading("author", text="Autor")
        self.entries_tree.heading("source", text="Zdroj")
        self.entries_tree.heading("id", text="ID")
        self.entries_tree.column("pos", width=40, anchor=tk.CENTER)
        self.entries_tree.column("title", width=240)
        self.entries_tree.column("author", width=160)
        self.entries_tree.column("source", width=110)
        self.entries_tree.column("id", width=120)
        self.entries_tree.tag_configure("missing", foreground="#b00020")

        vsb_e = ttk.Scrollbar(lf_entries, orient=tk.VERTICAL, command=self.entries_tree.yview)
        self.entries_tree.configure(yscrollcommand=vsb_e.set)
        self.entries_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb_e.pack(side=tk.RIGHT, fill=tk.Y)
        self.entries_tree.bind("<Double-1>", self._open_selected_song)

        e_btns = ttk.Frame(right)
        e_btns.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(e_btns, text="Přidat píseň...", command=self._add_songs).pack(side=tk.LEFT)
        ttk.Button(e_btns, text="Odebrat", command=self._remove_entry).pack(side=tk.LEFT, padx=4)
        ttk.Button(e_btns, text="Nahoru", command=lambda: self._move_entry(-1)).pack(side=tk.LEFT)
        ttk.Button(e_btns, text="Dolů", command=lambda: self._move_entry(1)).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(e_btns, text="Deduplikovat", command=self._dedup_playlist).pack(side=tk.LEFT)

    def refresh_all(self) -> None:
        db = self._get_db()
        self.pl_tree.delete(*self.pl_tree.get_children())
        found_selected = False
        for pl in db.playlists:
            self.pl_tree.insert(
                "",
                tk.END,
                iid=pl.playlist_id,
                values=(pl.title, len(pl.entries), pl.playlist_id),
            )
            if pl.playlist_id == self._selected_pl_id:
                found_selected = True
        if found_selected and self._selected_pl_id is not None:
            self.pl_tree.selection_set(self._selected_pl_id)
        else:
            self._selected_pl_id = None
        self._refresh_entries()

    def select_playlist(self, playlist_id: str) -> None:
        self._selected_pl_id = playlist_id
        self.refresh_all()

    def _on_pl_select(self, _event: object) -> None:
        sel = self.pl_tree.selection()
        self._selected_pl_id = sel[0] if sel else None
        self._refresh_entries()

    def _current_playlist(self) -> Playlist | None:
        if self._selected_pl_id is None:
            return None
        return self._get_db().find_playlist(self._selected_pl_id)

    def _refresh_entries(self) -> None:
        self.entries_tree.delete(*self.entries_tree.get_children())
        pl = self._current_playlist()
        if pl is None:
            return
        index = self._get_db().song_index()
        for pos, entry in enumerate(pl.entries, start=1):
            song = index.get(entry.key)
            if song is None:
                self.entries_tree.insert(
                    "",
                    tk.END,
                    iid=str(pos - 1),
                    values=(pos, "[CHYBÍ V DB]", "", entry.source_type, entry.song_id),
                    tags=("missing",),
                )
            else:
                self.entries_tree.insert(
                    "",
                    tk.END,
                    iid=str(pos - 1),
                    values=(pos, song.title, song.author, entry.source_type, entry.song_id),
                )

    def _open_selected_song(self, _event: object) -> None:
        pl = self._current_playlist()
        sel = self.entries_tree.selection()
        if pl is None or not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(pl.entries):
            key = pl.entries[idx].key
            if self._get_db().find_song(key) is not None:
                self._on_open_song(key)

    def _new_playlist(self) -> None:
        db = self._get_db()
        title = simpledialog.askstring("Nový playlist", "Název playlistu:", parent=self)
        if not title or not title.strip():
            return
        title = title.strip()
        slug = "-".join(title.lower().split())
        pid = simpledialog.askstring(
            "ID playlistu",
            "ID playlistu (slug):",
            initialvalue=slug,
            parent=self,
        )
        if not pid or not pid.strip():
            return
        pid = pid.strip()
        if db.find_playlist(pid) is not None:
            messagebox.showerror("Kolize ID", f"Playlist s ID '{pid}' už existuje.")
            return
        db.playlists.append(Playlist(playlist_id=pid, title=title))
        self._selected_pl_id = pid
        self.refresh_all()
        self._on_modified(f"Vytvořen playlist '{title}'")

    def _rename_playlist(self) -> None:
        pl = self._current_playlist()
        if pl is None:
            return
        db = self._get_db()
        new_title = simpledialog.askstring(
            "Upravit playlist", "Název playlistu:", initialvalue=pl.title, parent=self
        )
        if not new_title or not new_title.strip():
            return
        new_id = simpledialog.askstring(
            "Upravit ID playlistu", "ID playlistu:", initialvalue=pl.playlist_id, parent=self
        )
        if not new_id or not new_id.strip():
            return
        new_id = new_id.strip()
        if new_id != pl.playlist_id and db.find_playlist(new_id) is not None:
            messagebox.showerror("Kolize ID", f"Playlist s ID '{new_id}' už existuje.")
            return
        pl.title = new_title.strip()
        pl.playlist_id = new_id
        self._selected_pl_id = new_id
        self.refresh_all()
        self._on_modified(f"Upraven playlist '{pl.title}'")

    def _delete_playlist(self) -> None:
        pl = self._current_playlist()
        if pl is None:
            return
        if not messagebox.askyesno(
            "Smazat playlist", f"Smazat playlist '{pl.title}' ({len(pl.entries)} písní)?"
        ):
            return
        db = self._get_db()
        db.playlists = [p for p in db.playlists if p.playlist_id != pl.playlist_id]
        self._selected_pl_id = None
        self.refresh_all()
        self._on_modified(f"Smazán playlist '{pl.title}'")

    def _add_songs(self) -> None:
        pl = self._current_playlist()
        if pl is None:
            return
        dlg = _AddSongDialog(self, self._get_db())
        self.wait_window(dlg)
        if not dlg.result:
            return
        existing = {e.key for e in pl.entries}
        added = 0
        for key in dlg.result:
            if key not in existing:
                pl.entries.append(PlaylistEntry(song_id=key.song_id, source_type=key.source_type))
                existing.add(key)
                added += 1
        self.refresh_all()
        if added:
            self._on_modified(f"Do playlistu '{pl.title}' přidáno {added} písní")

    def _remove_entry(self) -> None:
        pl = self._current_playlist()
        sel = self.entries_tree.selection()
        if pl is None or not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(pl.entries):
            pl.entries.pop(idx)
            self.refresh_all()
            self._on_modified(f"Odebrána píseň z playlistu '{pl.title}'")

    def _move_entry(self, delta: int) -> None:
        pl = self._current_playlist()
        sel = self.entries_tree.selection()
        if pl is None or not sel:
            return
        idx = int(sel[0])
        target = idx + delta
        if not (0 <= target < len(pl.entries)):
            return
        pl.entries[idx], pl.entries[target] = pl.entries[target], pl.entries[idx]
        self._refresh_entries()
        self.entries_tree.selection_set(str(target))
        self.entries_tree.see(str(target))
        self._on_modified(f"Změněno pořadí v playlistu '{pl.title}'")

    def _dedup_playlist(self) -> None:
        pl = self._current_playlist()
        if pl is None:
            return
        seen: set[SongKey] = set()
        new_entries: list[PlaylistEntry] = []
        removed = 0
        for entry in pl.entries:
            if entry.key in seen:
                removed += 1
                continue
            seen.add(entry.key)
            new_entries.append(entry)
        pl.entries = new_entries
        self.refresh_all()
        if removed:
            self._on_modified(f"Odstraněno {removed} duplicit z playlistu '{pl.title}'")
        else:
            messagebox.showinfo("Deduplikace", "Playlist neobsahuje duplicitní písně.")
