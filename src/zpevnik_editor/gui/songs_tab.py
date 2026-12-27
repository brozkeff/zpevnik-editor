"""Záložka pro vyhledávání a úpravu písní."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk

from zpevnik_editor.chords import find_chord_spans
from zpevnik_editor.gui.changes import field_changes
from zpevnik_editor.gui.icons import IconManager
from zpevnik_editor.gui.song_table import Columns, SongTable
from zpevnik_editor.gui.tables import layout_table
from zpevnik_editor.models import Database, Song, SongKey, normalize_groupname

_SONG_COLUMNS: Columns = (
    ("title", "Název", 190, tk.W),
    ("author", "Autor", 130, tk.W),
    ("source", "Zdroj", 90, tk.W),
    ("id", "ID", 90, tk.W),
    ("step", "Posun", 56, tk.CENTER),
    ("yt", "YT", 40, tk.CENTER),
)


class SongsTab(ttk.Frame):
    """Seznam písní s filtrováním a editorem metadat i textu."""

    def __init__(
        self,
        parent: ttk.Notebook,
        get_db: Callable[[], Database],
        on_modified: Callable[[str, Database], None],
        icons: IconManager | None = None,
        on_draft: Callable[[], None] = lambda: None,
    ) -> None:
        super().__init__(parent, padding=6)
        self._get_db = get_db
        self._on_modified = on_modified
        self._icons = icons
        self._selected_key: SongKey | None = None
        self._row_keys: dict[str, SongKey] = {}
        self._suppress_select = False
        self._highlight_after_id: str | None = None

        self._on_draft = lambda: None
        self._loading = True
        self._build_ui()
        self._fields = (
            self.var_title,
            self.var_author,
            self.var_groupname,
            self.var_id,
            self.var_author_id,
            self.var_lang,
            self.var_step,
            self.var_youtube,
        )
        for field in self._fields:
            field.trace_add("write", self._changed)
        self.text_widget.bind("<<Modified>>", self._text_changed)
        self._reload_selected()
        self._on_draft = on_draft

    def _values(self) -> tuple[str, ...]:
        return (*(field.get() for field in self._fields), self.text_widget.get("1.0", "end-1c"))

    @property
    def pending(self) -> bool:
        return not self._loading and self._values() != self._baseline

    def draft_changes(self) -> list[str]:
        return field_changes(self._baseline, self._values())

    def _changed(self, *_args: object) -> None:
        if not self._loading:
            self._on_draft()

    def _text_changed(self, _event: object) -> None:
        if self.text_widget.edit_modified():
            self.text_widget.edit_modified(False)
            self._schedule_highlight()
            self._changed()

    def resolve(self) -> bool:
        if not self.pending:
            return True
        choice = messagebox.askyesnocancel(
            "Rozpracovaná píseň",
            "Použít změny v písni?",
            detail="Ano přenese úpravy do databáze. Ne je zahodí. Zrušit vás vrátí k úpravám.",
            parent=self,
        )
        if choice is None:
            return False
        if choice:
            return self.apply_changes()
        self._reload_selected()
        return True

    def _revert(self) -> None:
        if self.pending and messagebox.askyesno(
            "Vrátit změny", "Zahodit rozpracované úpravy této písně?", parent=self
        ):
            self._reload_selected()

    def _build_ui(self) -> None:
        paned = ttk.Panedwindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # Levý panel: filtr + tabulka písní
        left = ttk.Frame(paned, padding=(0, 0, 6, 0))
        paned.add(left, weight=2)

        filter_bar = ttk.Frame(left)
        filter_bar.pack(fill=tk.X, pady=(0, 4))

        ttk.Label(filter_bar, text="Hledat:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.refresh_list())
        search_entry = ttk.Entry(filter_bar, textvariable=self.search_var)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 8))

        ttk.Label(filter_bar, text="Zdroj:").pack(side=tk.LEFT)
        self.source_filter_var = tk.StringVar(value="(vše)")
        self.source_filter_combo = ttk.Combobox(
            filter_bar,
            textvariable=self.source_filter_var,
            state="readonly",
            width=12,
        )
        self.source_filter_combo.pack(side=tk.LEFT, padx=(4, 8))
        self.source_filter_combo.bind("<<ComboboxSelected>>", lambda *_: self.refresh_list())

        self.in_text_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            filter_bar,
            text="i v textu",
            variable=self.in_text_var,
            command=self.refresh_list,
        ).pack(side=tk.LEFT)

        tree_frame = ttk.Frame(left)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        cols = tuple(col for col, _, _, _ in _SONG_COLUMNS)
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="browse")
        self.table = SongTable(self.tree, _SONG_COLUMNS, self.refresh_list)
        layout_table(self.tree)
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        btn_bar = ttk.Frame(left)
        btn_bar.pack(fill=tk.X, pady=(4, 0))
        add_ico = self._icons.get("add") if self._icons else None
        copy_ico = self._icons.get("copy") if self._icons else None
        del_ico = self._icons.get("delete") if self._icons else None
        ttk.Button(
            btn_bar,
            text=" Nová píseň",
            image=add_ico or "",
            compound=tk.LEFT,
            command=self._new_song,
        ).pack(side=tk.LEFT)
        ttk.Button(
            btn_bar,
            text=" Lokální kopie",
            image=copy_ico or "",
            compound=tk.LEFT,
            command=self._duplicate_local,
        ).pack(side=tk.LEFT, padx=4)
        ttk.Button(
            btn_bar,
            text=" Smazat",
            image=del_ico or "",
            compound=tk.LEFT,
            command=self._delete_song,
        ).pack(side=tk.LEFT)
        self.count_label = ttk.Label(btn_bar, text="0 písní")
        self.count_label.pack(side=tk.RIGHT)

        # Pravý panel: editor detailů písně
        right = ttk.Frame(paned, padding=(6, 0, 0, 0))
        paned.add(right, weight=3)

        form = ttk.LabelFrame(right, text="Detail písně", padding=6)
        self.form = form
        form.pack(fill=tk.X)
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        self.var_title = tk.StringVar()
        self.var_author = tk.StringVar()
        self.var_groupname = tk.StringVar()
        self.var_id = tk.StringVar()
        self.var_author_id = tk.StringVar()
        self.var_lang = tk.StringVar()
        self.var_step = tk.StringVar()
        self.var_youtube = tk.StringVar()

        ttk.Label(form, text="Název:").grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_title).grid(
            row=0, column=1, columnspan=3, sticky=tk.EW, padx=(4, 0), pady=2
        )

        ttk.Label(form, text="Autor:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_author).grid(
            row=1, column=1, sticky=tk.EW, padx=(4, 8), pady=2
        )
        ttk.Label(form, text="ID autora").grid(row=1, column=2, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_author_id).grid(
            row=1, column=3, sticky=tk.EW, padx=(4, 0), pady=2
        )

        ttk.Label(form, text="Zdroj").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.group_combo = ttk.Combobox(form, textvariable=self.var_groupname)
        self.group_combo.grid(row=2, column=1, sticky=tk.EW, padx=(4, 8), pady=2)
        ttk.Label(form, text="ID:").grid(row=2, column=2, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_id).grid(
            row=2, column=3, sticky=tk.EW, padx=(4, 0), pady=2
        )

        ttk.Label(form, text="Jazyk").grid(row=3, column=0, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_lang, width=10).grid(
            row=3, column=1, sticky=tk.W, padx=(4, 8), pady=2
        )
        ttk.Label(form, text="Transpozice").grid(row=3, column=2, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_step, width=10).grid(
            row=3, column=3, sticky=tk.W, padx=(4, 0), pady=2
        )

        ttk.Label(form, text="YouTube").grid(row=4, column=0, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_youtube).grid(
            row=4, column=1, columnspan=3, sticky=tk.EW, padx=(4, 0), pady=2
        )

        text_frame = ttk.LabelFrame(right, text="Text a akordy", padding=4)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        self.text_widget = tk.Text(
            text_frame,
            wrap=tk.NONE,
            font="TkFixedFont",
            width=36,
            height=6,
            padx=12,
            pady=10,
            spacing3=2,
            undo=True,
        )
        self.text_widget.tag_configure(
            "chord",
            foreground="#006a65",
            background="#def4ef",
            font="TkFixedFont",
        )
        t_vsb = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.text_widget.yview)
        t_hsb = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL, command=self.text_widget.xview)
        self.text_widget.configure(yscrollcommand=t_vsb.set, xscrollcommand=t_hsb.set)
        self.text_widget.grid(row=0, column=0, sticky=tk.NSEW)
        t_vsb.grid(row=0, column=1, sticky=tk.NS)
        t_hsb.grid(row=1, column=0, sticky=tk.EW)
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)

        actions = ttk.Frame(right)
        actions.pack(fill=tk.X, pady=(6, 0))
        self.playlist_info_label = ttk.Label(actions, text="")
        self.playlist_info_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.playlist_info_label.configure(width=1)
        ttk.Button(actions, text="Vrátit změny", command=self._revert).pack(
            side=tk.RIGHT, padx=(4, 0)
        )
        ttk.Button(
            actions, text="Použít změny", command=self.apply_changes, style="Accent.TButton"
        ).pack(side=tk.RIGHT)

    def refresh_all(self) -> None:
        db = self._get_db()
        sources = db.known_sources()
        self.source_filter_combo["values"] = ["(vše)", *sources]
        if self.source_filter_var.get() not in self.source_filter_combo["values"]:
            self.source_filter_var.set("(vše)")
        self.group_combo["values"] = sources
        self.refresh_list()
        self._reload_selected()

    def _schedule_highlight(self, _event: object = None) -> None:
        if self._highlight_after_id is not None:
            self.after_cancel(self._highlight_after_id)
        self._highlight_after_id = self.after(120, self._highlight_chords)

    def _highlight_chords(self) -> None:
        self._highlight_after_id = None
        self.text_widget.tag_remove("chord", "1.0", tk.END)
        text = self.text_widget.get("1.0", "end-1c")
        if not text:
            return
        for start, end in find_chord_spans(text):
            self.text_widget.tag_add("chord", f"1.0+{start}c", f"1.0+{end}c")

    def refresh_list(self) -> None:
        db = self._get_db()
        query = self.search_var.get().strip().lower()
        source_filter = self.source_filter_var.get()
        search_text = self.in_text_var.get()

        self._suppress_select = True
        self.tree.delete(*self.tree.get_children())
        self._row_keys.clear()

        filtered: list[tuple[int, Song]] = []
        for idx, song in enumerate(db.songs):
            if source_filter != "(vše)" and song.groupname != source_filter:
                continue
            if query:
                haystack = f"{song.title}\n{song.author}\n{song.song_id}\n{song.groupname}".lower()
                if search_text:
                    haystack = f"{haystack}\n{song.songtext.lower()}"
                if query not in haystack:
                    continue
            filtered.append((idx, song))

        self.table.sort(filtered)
        shown = 0
        selected_iid: str | None = None
        for idx, song in filtered:
            iid = f"s{idx}"
            self._row_keys[iid] = song.key
            self.tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(
                    song.title,
                    song.author,
                    song.source_type,
                    song.song_id,
                    song.step or "",
                    "✓" if song.youtube else "",
                ),
            )
            if self._selected_key == song.key:
                selected_iid = iid
            shown += 1

        self.count_label.configure(text=f"{shown} z {len(db.songs)}")
        if selected_iid is not None:
            self.tree.selection_set(selected_iid)
            self.tree.see(selected_iid)
        self._suppress_select = False

    def select_song(self, key: SongKey) -> None:
        if not self.resolve():
            return
        self._selected_key = key
        if self.search_var.get() or self.source_filter_var.get() != "(vše)":
            self.search_var.set("")
            self.source_filter_var.set("(vše)")
        self.refresh_list()
        self._reload_selected()

    def _on_tree_select(self, _event: object) -> None:
        if self._suppress_select:
            return
        sel = self.tree.selection()
        if not sel:
            return
        key = self._row_keys.get(sel[0])
        if key is None or key == self._selected_key:
            return
        if not self.resolve():
            self.refresh_list()
            return
        self._selected_key = key
        self._reload_selected()
        # Použití změn mohlo přestavět tabulku.
        if self.tree.selection() != sel:
            self.refresh_list()

    def _reload_selected(self) -> None:
        self._loading = True
        db = self._get_db()
        song = db.find_song(self._selected_key) if self._selected_key else None
        self.text_widget.configure(state=tk.NORMAL)
        self.text_widget.delete("1.0", tk.END)
        for widget in self.form.winfo_children():
            if isinstance(widget, (ttk.Entry, ttk.Combobox)):
                widget.state(["!disabled" if song else "disabled"])
        if song is None:
            self._selected_key = None
            for field in self._fields:
                field.set("")
            self.text_widget.configure(state=tk.DISABLED)
            self.playlist_info_label.configure(text="Vyberte nebo vytvořte píseň")
        else:
            self._fill(song, db)
        self.text_widget.yview_moveto(0)
        self.text_widget.xview_moveto(0)
        self.text_widget.edit_reset()
        self.text_widget.edit_modified(False)
        self._baseline = self._values()
        self._loading = False
        self._changed()

    def _fill(self, song: Song, db: Database) -> None:
        self.var_title.set(song.title)
        self.var_author.set(song.author)
        self.var_groupname.set(song.groupname)
        self.var_id.set(song.song_id)
        self.var_author_id.set(song.author_id)
        self.var_lang.set(song.lang)
        self.var_step.set(song.step or "")
        self.var_youtube.set(song.youtube or "")

        self.text_widget.insert("1.0", song.songtext)
        self._highlight_chords()

        pls = db.playlists_referencing(song.key)
        if pls:
            names = ", ".join(p.title for p in pls[:4])
            more = f" (+{len(pls) - 4})" if len(pls) > 4 else ""
            self.playlist_info_label.configure(text=f"V playlistech ({len(pls)}): {names}{more}")
        else:
            self.playlist_info_label.configure(text="Není v žádném playlistu")

    def apply_changes(self) -> bool:
        if not self.pending:
            return True
        if self._selected_key is None:
            return False
        db = self._get_db()
        song = db.find_song(self._selected_key)
        if song is None:
            return False

        new_id = self.var_id.get().strip()
        new_group = normalize_groupname(self.var_groupname.get())
        new_title = self.var_title.get()
        if not new_id or not new_group or not new_title.strip():
            messagebox.showerror(
                "Neplatná data", "Název, ID a zdroj (groupname) musí být vyplněny."
            )
            return False

        new_step = self.var_step.get().strip()
        if new_step and not new_step.removeprefix("-").isdecimal():
            messagebox.showerror("Neplatná transpozice", "Hodnota 'step' musí být celé číslo.")
            return False

        old_key = song.key
        new_key = SongKey(source_type=new_group.strip("[]"), song_id=new_id)
        if new_key != old_key and db.find_song(new_key) is not None:
            messagebox.showerror(
                "Kolize klíče",
                f"Píseň s klíčem {new_key.format_label()} už v databázi existuje.",
            )
            return False

        before = db.copy()
        # Text widget vždy přidává koncový '\n' – odstraníme přesně tento jeden znak.
        new_text = self.text_widget.get("1.0", "end-1c")
        song.title = new_title
        song.author = self.var_author.get()
        song.author_id = self.var_author_id.get()
        song.groupname = new_group
        song.song_id = new_id
        song.lang = self.var_lang.get().strip() or "cz"
        song.step = new_step or None
        song.youtube = self.var_youtube.get().strip() or None
        song.songtext = new_text

        remapped = 0
        if new_key != old_key:
            pls = db.playlists_referencing(old_key)
            if pls and messagebox.askyesno(
                "Aktualizovat playlisty?",
                f"Klíč písně se změnil. Přepsat odkazy v {len(pls)} playlistech?",
            ):
                remapped = db.remap_song_key(old_key, new_key)
            self._selected_key = new_key

        self.refresh_all()
        extra = f" (přemapováno {remapped} referencí)" if remapped else ""
        self._on_modified(f"Upravena píseň '{song.title}'{extra}", before)
        return True

    def _new_song(self) -> None:
        if not self.resolve():
            return
        db = self._get_db()
        before = db.copy()
        counter = 1
        while db.find_song(SongKey("local", f"nova-pisen-{counter}")) is not None:
            counter += 1
        song = Song(
            song_id=f"nova-pisen-{counter}",
            lang="cz",
            songtext="",
            author="- neznámý",
            author_id="?",
            groupname="[local]",
            title=f"Nová píseň {counter}",
        )
        db.songs.append(song)
        self._selected_key = song.key
        self.refresh_all()
        self._on_modified(f"Přidána píseň '{song.title}'", before)

    def _duplicate_local(self) -> None:
        if not self.resolve():
            return
        if self._selected_key is None:
            return
        db = self._get_db()
        orig = db.find_song(self._selected_key)
        if orig is None:
            return
        before = db.copy()
        base = f"{orig.song_id}-local"
        candidate = base
        counter = 2
        while db.find_song(SongKey("local", candidate)) is not None:
            candidate = f"{base}-{counter}"
            counter += 1
        dup = orig.copy()
        dup.groupname = "[local]"
        dup.song_id = candidate
        dup.author_id = dup.author_id or "?"
        dup.title = f"{orig.title} (lokální kopie)"
        db.songs.append(dup)
        self._selected_key = dup.key
        self.refresh_all()
        self._on_modified(f"Vytvořena lokální kopie '{dup.title}'", before)

    def _delete_song(self) -> None:
        if not self.resolve():
            return
        if self._selected_key is None:
            return
        db = self._get_db()
        song = db.find_song(self._selected_key)
        if song is None:
            return
        pls = db.playlists_referencing(song.key)
        msg = f"Opravdu smazat píseň '{song.title}' ({song.key.format_label()})?"
        if pls:
            msg += f"\n\nOdkaz na ni bude odstraněn z {len(pls)} playlistů."
        if not messagebox.askyesno("Smazat píseň", msg):
            return
        before = db.copy()
        db.songs = [s for s in db.songs if s.key != song.key]
        removed_refs = db.remove_song_references(song.key)
        self._selected_key = None
        self.refresh_all()
        extra = f" (odebráno {removed_refs} referencí z playlistů)" if removed_refs else ""
        self._on_modified(f"Smazána píseň '{song.title}'{extra}", before)
