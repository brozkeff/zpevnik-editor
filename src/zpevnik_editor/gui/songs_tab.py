"""Záložka pro vyhledávání a úpravu písní."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk

from zpevnik_editor.chords import find_chord_spans
from zpevnik_editor.gui.icons import IconManager
from zpevnik_editor.models import Database, Song, SongKey, normalize_groupname
from zpevnik_editor.sorting import cycle_sort_state, czech_sort_key, sort_heading_text

_SONG_COLUMNS: tuple[tuple[str, str, int, str], ...] = (
    ("title", "Název", 230, tk.W),
    ("author", "Autor", 150, tk.W),
    ("source", "Zdroj", 110, tk.W),
    ("id", "ID", 110, tk.W),
    ("step", "Step", 45, tk.CENTER),
    ("yt", "YT", 35, tk.CENTER),
)
_SONG_COL_LABELS = {col: label for col, label, _, _ in _SONG_COLUMNS}


class SongsTab(ttk.Frame):
    """Seznam písní s filtrováním a editorem metadat i textu."""

    def __init__(
        self,
        parent: ttk.Notebook,
        get_db: Callable[[], Database],
        on_modified: Callable[[str, Database], None],
        icons: IconManager | None = None,
    ) -> None:
        super().__init__(parent, padding=6)
        self._get_db = get_db
        self._on_modified = on_modified
        self._icons = icons
        self._selected_key: SongKey | None = None
        self._row_keys: dict[str, SongKey] = {}
        self._suppress_select = False
        self._sort_col: str | None = None
        self._sort_desc = False
        self._visible_cols: set[str] = {col for col, _, _, _ in _SONG_COLUMNS}
        self._col_vars: dict[str, tk.BooleanVar] = {}
        self._highlight_after_id: str | None = None

        self._build_ui()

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
            width=18,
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
        for col, label, width, anchor in _SONG_COLUMNS:
            self.tree.heading(
                col,
                text=label,
                command=lambda c=col: self._on_heading_click(c),
            )
            self.tree.column(col, width=width, anchor=anchor)
            self._col_vars[col] = tk.BooleanVar(value=True)

        vsb = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.tree.bind("<Button-3>", self._on_tree_right_click)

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
            text=" Duplikovat jako [local]",
            image=copy_ico or "",
            compound=tk.LEFT,
            command=self._duplicate_local,
        ).pack(side=tk.LEFT, padx=4)
        ttk.Button(
            btn_bar,
            text=" Smazat píseň",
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
        ttk.Label(form, text="authorId:").grid(row=1, column=2, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_author_id).grid(
            row=1, column=3, sticky=tk.EW, padx=(4, 0), pady=2
        )

        ttk.Label(form, text="Zdroj (group):").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.group_combo = ttk.Combobox(form, textvariable=self.var_groupname)
        self.group_combo.grid(row=2, column=1, sticky=tk.EW, padx=(4, 8), pady=2)
        ttk.Label(form, text="ID:").grid(row=2, column=2, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_id).grid(
            row=2, column=3, sticky=tk.EW, padx=(4, 0), pady=2
        )

        ttk.Label(form, text="Jazyk (lang):").grid(row=3, column=0, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_lang, width=10).grid(
            row=3, column=1, sticky=tk.W, padx=(4, 8), pady=2
        )
        ttk.Label(form, text="Transpozice (step):").grid(row=3, column=2, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_step, width=10).grid(
            row=3, column=3, sticky=tk.W, padx=(4, 0), pady=2
        )

        ttk.Label(form, text="YouTube URL:").grid(row=4, column=0, sticky=tk.W, pady=2)
        ttk.Entry(form, textvariable=self.var_youtube).grid(
            row=4, column=1, columnspan=3, sticky=tk.EW, padx=(4, 0), pady=2
        )

        text_frame = ttk.LabelFrame(right, text="Text a akordy (monospace)", padding=4)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        self.text_widget = tk.Text(
            text_frame,
            wrap=tk.NONE,
            font=("Consolas", 10),
            undo=True,
        )
        self.text_widget.tag_configure(
            "chord",
            foreground="#0d47a1",
            font=("Consolas", 10, "bold"),
        )
        self.text_widget.bind("<KeyRelease>", self._schedule_highlight)
        self.text_widget.bind("<<Paste>>", self._schedule_highlight)
        self.text_widget.bind("<<Cut>>", self._schedule_highlight)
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
        self.playlist_info_label.pack(side=tk.LEFT)
        ttk.Button(actions, text="Vrátit změny", command=self._reload_selected).pack(
            side=tk.RIGHT, padx=(4, 0)
        )
        ttk.Button(actions, text="Použít změny", command=self._apply_changes).pack(side=tk.RIGHT)

    def refresh_all(self) -> None:
        db = self._get_db()
        sources = db.known_sources()
        self.source_filter_combo["values"] = ["(vše)", *sources]
        if self.source_filter_var.get() not in self.source_filter_combo["values"]:
            self.source_filter_var.set("(vše)")
        self.group_combo["values"] = sources
        self.refresh_list()
        self._reload_selected()

    def _song_sort_key(self, song: Song, col: str) -> object:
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
            if raw and raw.lstrip("-").isdigit():
                return (0, int(raw))
            return (1, czech_sort_key(raw))
        if col == "yt":
            return 0 if song.youtube else 1
        return czech_sort_key(song.title)

    def _update_headings(self) -> None:
        for col, label, _, _ in _SONG_COLUMNS:
            self.tree.heading(
                col,
                text=sort_heading_text(label, col, self._sort_col, self._sort_desc),
            )

    def _on_heading_click(self, col: str) -> None:
        self._sort_col, self._sort_desc = cycle_sort_state(self._sort_col, self._sort_desc, col)
        self._update_headings()
        self.refresh_list()

    def _clear_sort(self) -> None:
        self._sort_col = None
        self._sort_desc = False
        self._update_headings()
        self.refresh_list()

    def _toggle_column(self, col: str) -> None:
        if self._col_vars[col].get():
            self._visible_cols.add(col)
        else:
            if len(self._visible_cols) <= 1:
                self._col_vars[col].set(True)
                return
            self._visible_cols.discard(col)
        display = [c for c, _, _, _ in _SONG_COLUMNS if c in self._visible_cols]
        self.tree.configure(displaycolumns=display)

    def _on_tree_right_click(self, event: tk.Event[tk.Misc]) -> None:
        region = self.tree.identify_region(event.x, event.y)
        if region != "heading":
            return
        menu = tk.Menu(self, tearoff=False)
        menu.add_command(
            label="Zrušit řazení (původní pořadí)",
            command=self._clear_sort,
            state=tk.NORMAL if self._sort_col is not None else tk.DISABLED,
        )
        menu.add_separator()
        for col, label, _, _ in _SONG_COLUMNS:
            menu.add_checkbutton(
                label=f"Zobrazit sloupec: {label}",
                variable=self._col_vars[col],
                command=lambda c=col: self._toggle_column(c),
            )
        menu.tk_popup(event.x_root, event.y_root)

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

        if self._sort_col is not None:
            col = self._sort_col
            filtered.sort(
                key=lambda pair: self._song_sort_key(pair[1], col),
                reverse=self._sort_desc,
            )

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

        self.count_label.configure(text=f"Zobrazeno {shown} / {len(db.songs)} písní")
        if selected_iid is not None:
            self.tree.selection_set(selected_iid)
            self.tree.see(selected_iid)
        self._suppress_select = False

    def select_song(self, key: SongKey) -> None:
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
        if key is None:
            return
        self._selected_key = key
        self._reload_selected()

    def _reload_selected(self) -> None:
        db = self._get_db()
        song = db.find_song(self._selected_key) if self._selected_key else None
        if song is None:
            self._selected_key = None
            for var in (
                self.var_title,
                self.var_author,
                self.var_groupname,
                self.var_id,
                self.var_author_id,
                self.var_lang,
                self.var_step,
                self.var_youtube,
            ):
                var.set("")
            self.text_widget.delete("1.0", tk.END)
            self.playlist_info_label.configure(text="")
            return

        self.var_title.set(song.title)
        self.var_author.set(song.author)
        self.var_groupname.set(song.groupname)
        self.var_id.set(song.song_id)
        self.var_author_id.set(song.author_id)
        self.var_lang.set(song.lang)
        self.var_step.set(song.step or "")
        self.var_youtube.set(song.youtube or "")

        self.text_widget.delete("1.0", tk.END)
        self.text_widget.insert("1.0", song.songtext)
        self._highlight_chords()

        pls = db.playlists_referencing(song.key)
        if pls:
            names = ", ".join(p.title for p in pls[:4])
            more = f" (+{len(pls) - 4})" if len(pls) > 4 else ""
            self.playlist_info_label.configure(text=f"V playlistech ({len(pls)}): {names}{more}")
        else:
            self.playlist_info_label.configure(text="Není v žádném playlistu")

    def _apply_changes(self) -> None:
        if self._selected_key is None:
            return
        db = self._get_db()
        song = db.find_song(self._selected_key)
        if song is None:
            return

        new_id = self.var_id.get().strip()
        new_group = normalize_groupname(self.var_groupname.get())
        new_title = self.var_title.get()
        if not new_id or not new_group or not new_title.strip():
            messagebox.showerror(
                "Neplatná data", "Název, ID a zdroj (groupname) musí být vyplněny."
            )
            return

        new_step = self.var_step.get().strip()
        if new_step and not new_step.lstrip("-").isdigit():
            messagebox.showerror("Neplatná transpozice", "Hodnota 'step' musí být celé číslo.")
            return

        old_key = song.key
        new_key = SongKey(source_type=new_group.strip("[]"), song_id=new_id)
        if new_key != old_key and db.find_song(new_key) is not None:
            messagebox.showerror(
                "Kolize klíče",
                f"Píseň s klíčem {new_key.format_label()} už v databázi existuje.",
            )
            return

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

    def _new_song(self) -> None:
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
