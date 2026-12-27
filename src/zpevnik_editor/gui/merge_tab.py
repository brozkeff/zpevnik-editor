"""Záložka pro deduplikaci a merge dvou exportů (A + B) do nového XML."""

from __future__ import annotations

import difflib
import tkinter as tk
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from zpevnik_editor.backups import BackupManager
from zpevnik_editor.gui.tables import layout_table
from zpevnik_editor.merge import (
    ConflictResolution,
    DuplicateResolution,
    MergePlan,
    PlaylistMergeMode,
    SongConflict,
    build_merged_database,
    plan_merge,
)
from zpevnik_editor.models import SongKey
from zpevnik_editor.validator import validate_database
from zpevnik_editor.xml_io import XmlFormatError, load_database, save_database


def _format_song_for_diff(song_text: str, header: str) -> list[str]:
    return [header, *song_text.splitlines()]


class MergeTab(ttk.Frame):
    """Grafický průvodce sloučením exportů ze 2 zařízení."""

    def __init__(
        self,
        parent: ttk.Notebook,
        backup_manager: BackupManager,
        on_open_merged: Callable[[Path], None],
    ) -> None:
        super().__init__(parent, padding=6)
        self._backup_manager = backup_manager
        self._on_open_merged = on_open_merged
        self._plan: MergePlan | None = None
        self._unique_keys: dict[str, tuple[str, SongKey]] = {}

        self._build_ui()

    def _build_ui(self) -> None:
        # Výběr vstupů A / B
        picker = ttk.LabelFrame(self, text="Vstupní exporty", padding=6)
        picker.pack(fill=tk.X)
        picker.columnconfigure(1, weight=1)

        self.path_a_var = tk.StringVar()
        self.path_b_var = tk.StringVar()
        for path in (self.path_a_var, self.path_b_var):
            path.trace_add("write", self._invalidate_plan)

        ttk.Label(picker, text="Export A (zařízení 1):").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.combo_a = ttk.Combobox(picker, textvariable=self.path_a_var)
        self.combo_a.grid(row=0, column=1, sticky=tk.EW, padx=6, pady=2)
        ttk.Button(picker, text="Vybrat...", command=lambda: self._browse(self.path_a_var)).grid(
            row=0, column=2, pady=2
        )

        ttk.Label(picker, text="Export B (zařízení 2):").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.combo_b = ttk.Combobox(picker, textvariable=self.path_b_var)
        self.combo_b.grid(row=1, column=1, sticky=tk.EW, padx=6, pady=2)
        ttk.Button(picker, text="Vybrat...", command=lambda: self._browse(self.path_b_var)).grid(
            row=1, column=2, pady=2
        )

        controls = ttk.Frame(picker)
        controls.grid(row=2, column=0, columnspan=3, sticky=tk.EW, pady=(6, 0))
        ttk.Button(
            controls, text="Obnovit seznam exportů", command=self.refresh_export_choices
        ).pack(side=tk.LEFT)
        ttk.Button(controls, text="Analyzovat A + B", command=self._analyze).pack(
            side=tk.LEFT, padx=6
        )
        self.summary_label = ttk.Label(controls, text="Zvolte dva XML soubory a spusťte analýzu.")
        self.summary_label.pack(side=tk.RIGHT)

        # Podzáložky pro výsledky merge
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill=tk.BOTH, expand=True, pady=(6, 6))

        self._build_conflicts_tab()
        self._build_duplicates_tab()
        self._build_unique_tab()
        self._build_playlists_tab()

        # Spodní lišta exportu
        bottom = ttk.Frame(self)
        bottom.pack(fill=tk.X)
        ttk.Label(
            bottom,
            text="Výstup se uloží do nového souboru (vstupy A i B zůstanou nezměněny).",
        ).pack(side=tk.LEFT)
        ttk.Button(
            bottom,
            text="Ověřit a uložit nové XML...",
            command=self._export_merged,
        ).pack(side=tk.RIGHT)

        self.refresh_export_choices()

    def _build_conflicts_tab(self) -> None:
        tab = ttk.Frame(self.nb, padding=4)
        self.nb.add(tab, text="Konflikty (0)")

        paned = ttk.Panedwindow(tab, orient=tk.VERTICAL)
        paned.pack(fill=tk.BOTH, expand=True)

        top = ttk.Frame(paned)
        paned.add(top, weight=1)

        self.conflicts_tree = ttk.Treeview(
            top,
            columns=("key", "title", "fields", "resolution"),
            show="headings",
            selectmode="browse",
        )
        self.conflicts_tree.heading("key", text="Klíč")
        self.conflicts_tree.heading("title", text="Název")
        self.conflicts_tree.heading("fields", text="Rozdílná pole")
        self.conflicts_tree.heading("resolution", text="Volba")
        self.conflicts_tree.column("key", width=220)
        self.conflicts_tree.column("title", width=260)
        self.conflicts_tree.column("fields", width=180)
        self.conflicts_tree.column("resolution", width=140)
        layout_table(self.conflicts_tree)
        self.conflicts_tree.bind("<<TreeviewSelect>>", self._show_conflict_diff)

        btns = ttk.Frame(tab)
        btns.pack(fill=tk.X, pady=4)
        ttk.Button(
            btns,
            text="Ponechat A",
            command=lambda: self._set_conflict_res(ConflictResolution.KEEP_A),
        ).pack(side=tk.LEFT)
        ttk.Button(
            btns,
            text="Ponechat B",
            command=lambda: self._set_conflict_res(ConflictResolution.KEEP_B),
        ).pack(side=tk.LEFT, padx=4)
        ttk.Button(
            btns,
            text="Ponechat obě (kopie B)",
            command=lambda: self._set_conflict_res(ConflictResolution.KEEP_BOTH),
        ).pack(side=tk.LEFT)
        ttk.Button(
            btns,
            text="Vše → A",
            command=lambda: self._set_all_conflicts(ConflictResolution.KEEP_A),
        ).pack(side=tk.RIGHT, padx=(4, 0))
        ttk.Button(
            btns,
            text="Vše → B",
            command=lambda: self._set_all_conflicts(ConflictResolution.KEEP_B),
        ).pack(side=tk.RIGHT)

        diff_frame = ttk.LabelFrame(paned, text="Rozdíly mezi A a B", padding=4)
        paned.add(diff_frame, weight=2)
        self.diff_text = tk.Text(diff_frame, wrap=tk.NONE, font="TkFixedFont", state=tk.DISABLED)
        d_vsb = ttk.Scrollbar(diff_frame, orient=tk.VERTICAL, command=self.diff_text.yview)
        d_hsb = ttk.Scrollbar(diff_frame, orient=tk.HORIZONTAL, command=self.diff_text.xview)
        self.diff_text.configure(yscrollcommand=d_vsb.set, xscrollcommand=d_hsb.set)
        self.diff_text.tag_configure("add", background="#e6f4ea")
        self.diff_text.tag_configure("rem", background="#fce8e6")
        self.diff_text.tag_configure("hdr", foreground="#1a73e8")
        self.diff_text.grid(row=0, column=0, sticky=tk.NSEW)
        d_vsb.grid(row=0, column=1, sticky=tk.NS)
        d_hsb.grid(row=1, column=0, sticky=tk.EW)
        diff_frame.rowconfigure(0, weight=1)
        diff_frame.columnconfigure(0, weight=1)

    def _build_duplicates_tab(self) -> None:
        tab = ttk.Frame(self.nb, padding=4)
        self.nb.add(tab, text="Kandidáti duplicit (0)")

        body = ttk.Frame(tab)
        body.pack(fill=tk.BOTH, expand=True)
        self.dup_tree = ttk.Treeview(
            body,
            columns=("score", "reason", "song_a", "song_b", "resolution"),
            show="headings",
            selectmode="browse",
        )
        self.dup_tree.heading("score", text="Skóre")
        self.dup_tree.heading("reason", text="Důvod")
        self.dup_tree.heading("song_a", text="Píseň A")
        self.dup_tree.heading("song_b", text="Píseň B")
        self.dup_tree.heading("resolution", text="Volba")
        self.dup_tree.column("score", width=65, anchor=tk.CENTER)
        self.dup_tree.column("reason", width=170)
        self.dup_tree.column("song_a", width=270)
        self.dup_tree.column("song_b", width=270)
        self.dup_tree.column("resolution", width=130)
        layout_table(self.dup_tree)

        btns = ttk.Frame(tab)
        btns.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(
            btns,
            text="Ponechat obě",
            command=lambda: self._set_dup_res(DuplicateResolution.KEEP_BOTH),
        ).pack(side=tk.LEFT)
        ttk.Button(
            btns,
            text="Sloučit do A",
            command=lambda: self._set_dup_res(DuplicateResolution.MERGE_INTO_A),
        ).pack(side=tk.LEFT, padx=4)
        ttk.Button(
            btns,
            text="Sloučit do B",
            command=lambda: self._set_dup_res(DuplicateResolution.MERGE_INTO_B),
        ).pack(side=tk.LEFT)

    def _build_unique_tab(self) -> None:
        tab = ttk.Frame(self.nb, padding=4)
        self.nb.add(tab, text="Jen v A / Jen v B (0)")

        body = ttk.Frame(tab)
        body.pack(fill=tk.BOTH, expand=True)
        self.unique_tree = ttk.Treeview(
            body,
            columns=("origin", "include", "title", "author", "key"),
            show="headings",
            selectmode="browse",
        )
        self.unique_tree.heading("origin", text="Zdroj DB")
        self.unique_tree.heading("include", text="Zahrnout")
        self.unique_tree.heading("title", text="Název")
        self.unique_tree.heading("author", text="Autor")
        self.unique_tree.heading("key", text="Klíč")
        self.unique_tree.column("origin", width=80, anchor=tk.CENTER)
        self.unique_tree.column("include", width=80, anchor=tk.CENTER)
        self.unique_tree.column("title", width=280)
        self.unique_tree.column("author", width=180)
        self.unique_tree.column("key", width=240)
        layout_table(self.unique_tree)
        self.unique_tree.bind("<Double-1>", lambda *_: self._toggle_unique_include())

        ttk.Button(tab, text="Přepnout zahrnutí vybrané", command=self._toggle_unique_include).pack(
            anchor=tk.W, pady=(4, 0)
        )

    def _build_playlists_tab(self) -> None:
        tab = ttk.Frame(self.nb, padding=4)
        self.nb.add(tab, text="Playlisty (0)")

        body = ttk.Frame(tab)
        body.pack(fill=tk.BOTH, expand=True)
        self.pl_tree = ttk.Treeview(
            body,
            columns=("id", "title", "status", "counts", "mode", "include"),
            show="headings",
            selectmode="browse",
        )
        self.pl_tree.heading("id", text="ID")
        self.pl_tree.heading("title", text="Název")
        self.pl_tree.heading("status", text="Stav")
        self.pl_tree.heading("counts", text="Počty (A / B)")
        self.pl_tree.heading("mode", text="Režim")
        self.pl_tree.heading("include", text="Zahrnout")
        self.pl_tree.column("id", width=180)
        self.pl_tree.column("title", width=220)
        self.pl_tree.column("status", width=90, anchor=tk.CENTER)
        self.pl_tree.column("counts", width=100, anchor=tk.CENTER)
        self.pl_tree.column("mode", width=140, anchor=tk.CENTER)
        self.pl_tree.column("include", width=80, anchor=tk.CENTER)
        layout_table(self.pl_tree)

        btns = ttk.Frame(tab)
        btns.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(
            btns,
            text="Sjednotit (A pak B)",
            command=lambda: self._set_pl_mode(PlaylistMergeMode.UNION_A_FIRST),
        ).pack(side=tk.LEFT)
        ttk.Button(
            btns,
            text="Jen A",
            command=lambda: self._set_pl_mode(PlaylistMergeMode.KEEP_A),
        ).pack(side=tk.LEFT, padx=4)
        ttk.Button(
            btns,
            text="Jen B",
            command=lambda: self._set_pl_mode(PlaylistMergeMode.KEEP_B),
        ).pack(side=tk.LEFT)
        ttk.Button(btns, text="Přepnout zahrnutí", command=self._toggle_pl_include).pack(
            side=tk.LEFT, padx=(12, 0)
        )

    def refresh_export_choices(self) -> None:
        files = [str(p) for p in self._backup_manager.discover_export_files()]
        self.combo_a["values"] = files
        self.combo_b["values"] = files

    def _browse(self, target_var: tk.StringVar) -> None:
        path = filedialog.askopenfilename(
            title="Vybrat XML export",
            initialdir=str(self._backup_manager.exports_root)
            if self._backup_manager.exports_root.exists()
            else None,
            filetypes=[("Zpěvník XML", "*.xml"), ("Všechny soubory", "*.*")],
        )
        if path:
            target_var.set(path)

    def _invalidate_plan(self, *_args: str) -> None:
        if self._plan is None:
            return
        self._plan = None
        for index, tree in enumerate(
            (self.conflicts_tree, self.dup_tree, self.unique_tree, self.pl_tree)
        ):
            tree.delete(*tree.get_children())
            title = self.nb.tab(index, "text").rsplit(" (", 1)[0]
            self.nb.tab(index, text=f"{title} (0)")
        self.diff_text.configure(state=tk.NORMAL)
        self.diff_text.delete("1.0", tk.END)
        self.diff_text.configure(state=tk.DISABLED)
        self.summary_label.configure(text="Vstupy se změnily. Spusťte analýzu znovu.")

    def _analyze(self) -> None:
        path_a = Path(self.path_a_var.get().strip())
        path_b = Path(self.path_b_var.get().strip())
        if not path_a.is_file() or not path_b.is_file():
            messagebox.showerror("Chybějící soubor", "Vyberte prosím dva existující XML soubory.")
            return
        try:
            db_a = load_database(path_a)
            db_b = load_database(path_b)
        except (OSError, XmlFormatError) as exc:
            messagebox.showerror("Chyba XML", str(exc))
            return

        self._plan = plan_merge(db_a, db_b)
        self._render_plan()

    def _render_plan(self) -> None:
        if self._plan is None:
            return
        p = self._plan

        # Konflikty
        res_labels = {
            ConflictResolution.KEEP_A: "Ponechat A",
            ConflictResolution.KEEP_B: "Ponechat B",
            ConflictResolution.KEEP_BOTH: "Ponechat obě",
        }
        self.conflicts_tree.delete(*self.conflicts_tree.get_children())
        for idx, c in enumerate(p.conflicts):
            self.conflicts_tree.insert(
                "",
                tk.END,
                iid=f"c{idx}",
                values=(
                    c.key.format_label(),
                    c.song_b.title,
                    ", ".join(c.diff_fields),
                    res_labels[c.resolution],
                ),
            )
        self.nb.tab(0, text=f"Konflikty ({len(p.conflicts)})")

        # Duplicity
        dup_labels = {
            DuplicateResolution.KEEP_BOTH: "Ponechat obě",
            DuplicateResolution.MERGE_INTO_A: "Sloučit do A",
            DuplicateResolution.MERGE_INTO_B: "Sloučit do B",
        }
        self.dup_tree.delete(*self.dup_tree.get_children())
        for idx, d in enumerate(p.duplicates):
            ca = d.candidate
            self.dup_tree.insert(
                "",
                tk.END,
                iid=f"d{idx}",
                values=(
                    f"{ca.score:.0%}",
                    ca.reason,
                    f"{ca.song_a.title} ({ca.song_a.key.format_label()})",
                    f"{ca.song_b.title} ({ca.song_b.key.format_label()})",
                    dup_labels[d.resolution],
                ),
            )
        self.nb.tab(1, text=f"Kandidáti duplicit ({len(p.duplicates)})")

        # Unikátní v A / B
        self.unique_tree.delete(*self.unique_tree.get_children())
        self._unique_keys.clear()
        for idx, sa in enumerate(p.only_a_songs):
            iid = f"ua{idx}"
            self._unique_keys[iid] = ("A", sa.key)
            self.unique_tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(
                    "A",
                    "Ano" if p.include_only_a.get(sa.key, True) else "Ne",
                    sa.title,
                    sa.author,
                    sa.key.format_label(),
                ),
            )
        for idx, sb in enumerate(p.only_b_songs):
            iid = f"ub{idx}"
            self._unique_keys[iid] = ("B", sb.key)
            self.unique_tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(
                    "B",
                    "Ano" if p.include_only_b.get(sb.key, True) else "Ne",
                    sb.title,
                    sb.author,
                    sb.key.format_label(),
                ),
            )
        self.nb.tab(2, text=f"Jen v A / Jen v B ({len(p.only_a_songs) + len(p.only_b_songs)})")

        # Playlisty
        mode_labels = {
            PlaylistMergeMode.UNION_A_FIRST: "Sjednotit (A+B)",
            PlaylistMergeMode.KEEP_A: "Jen A",
            PlaylistMergeMode.KEEP_B: "Jen B",
        }
        self.pl_tree.delete(*self.pl_tree.get_children())
        for idx, item in enumerate(p.playlists):
            ca = len(item.playlist_a.entries) if item.playlist_a else 0
            cb = len(item.playlist_b.entries) if item.playlist_b else 0
            playlist = item.playlist_b or item.playlist_a
            title = playlist.title if playlist else ""
            self.pl_tree.insert(
                "",
                tk.END,
                iid=f"p{idx}",
                values=(
                    item.playlist_id,
                    title,
                    item.status,
                    f"{ca} / {cb}",
                    mode_labels[item.mode],
                    "Ano" if item.include else "Ne",
                ),
            )
        self.nb.tab(3, text=f"Playlisty ({len(p.playlists)})")

        self.summary_label.configure(
            text=(
                f"Shodné: {len(p.identical_songs)} | Jen A: {len(p.only_a_songs)} | "
                f"Jen B: {len(p.only_b_songs)} | Konflikty: {len(p.conflicts)} | "
                f"Kandidáti: {len(p.duplicates)}"
            )
        )

    def _selected_conflict(self) -> SongConflict | None:
        if self._plan is None:
            return None
        sel = self.conflicts_tree.selection()
        if not sel:
            return None
        return self._plan.conflicts[int(sel[0][1:])]

    def _show_conflict_diff(self, _event: object) -> None:
        conflict = self._selected_conflict()
        self.diff_text.configure(state=tk.NORMAL)
        self.diff_text.delete("1.0", tk.END)
        if conflict is None:
            self.diff_text.configure(state=tk.DISABLED)
            return

        meta_a = (
            f"A: title={conflict.song_a.title!r} | author={conflict.song_a.author!r} | "
            f"step={conflict.song_a.step!r} | yt={conflict.song_a.youtube!r}"
        )
        meta_b = (
            f"B: title={conflict.song_b.title!r} | author={conflict.song_b.author!r} | "
            f"step={conflict.song_b.step!r} | yt={conflict.song_b.youtube!r}"
        )
        diff = difflib.unified_diff(
            _format_song_for_diff(conflict.song_a.songtext, meta_a),
            _format_song_for_diff(conflict.song_b.songtext, meta_b),
            fromfile="Export A",
            tofile="Export B",
            lineterm="",
        )
        for line in diff:
            tag = None
            if line.startswith(("+++", "---", "@@")):
                tag = "hdr"
            elif line.startswith("+"):
                tag = "add"
            elif line.startswith("-"):
                tag = "rem"
            self.diff_text.insert(tk.END, line + "\n", tag or ())
        self.diff_text.configure(state=tk.DISABLED)

    def _set_conflict_res(self, resolution: ConflictResolution) -> None:
        conflict = self._selected_conflict()
        if conflict is None:
            return
        conflict.resolution = resolution
        self._render_plan()

    def _set_all_conflicts(self, resolution: ConflictResolution) -> None:
        if self._plan is None:
            return
        for c in self._plan.conflicts:
            c.resolution = resolution
        self._render_plan()

    def _set_dup_res(self, resolution: DuplicateResolution) -> None:
        if self._plan is None:
            return
        sel = self.dup_tree.selection()
        if not sel:
            return
        self._plan.duplicates[int(sel[0][1:])].resolution = resolution
        self._render_plan()

    def _toggle_unique_include(self) -> None:
        if self._plan is None:
            return
        sel = self.unique_tree.selection()
        if not sel or sel[0] not in self._unique_keys:
            return
        origin, key = self._unique_keys[sel[0]]
        if origin == "A":
            self._plan.include_only_a[key] = not self._plan.include_only_a.get(key, True)
        else:
            self._plan.include_only_b[key] = not self._plan.include_only_b.get(key, True)
        self._render_plan()

    def _set_pl_mode(self, mode: PlaylistMergeMode) -> None:
        if self._plan is None:
            return
        sel = self.pl_tree.selection()
        if not sel:
            return
        self._plan.playlists[int(sel[0][1:])].mode = mode
        self._render_plan()

    def _toggle_pl_include(self) -> None:
        if self._plan is None:
            return
        sel = self.pl_tree.selection()
        if not sel:
            return
        item = self._plan.playlists[int(sel[0][1:])]
        item.include = not item.include
        self._render_plan()

    def _export_merged(self) -> None:
        if self._plan is None:
            messagebox.showinfo("Nejdříve analyzujte", "Spusťte nejprve 'Analyzovat A + B'.")
            return
        merged = build_merged_database(self._plan)
        report = validate_database(merged)
        if not report.is_valid:
            preview = "\n".join(i.message for i in report.errors[:5])
            if not messagebox.askyesno(
                "Validace našla chyby",
                f"Sloučená databáze má {len(report.errors)} chyb:\n\n{preview}\n\n"
                "Chcete soubor přesto uložit?",
            ):
                return

        ts = datetime.now()
        default_dir = self._backup_manager.exports_root / ts.strftime("%Y-%m-%d")
        default_dir.mkdir(parents=True, exist_ok=True)
        default_name = f"export_merged_{ts.strftime('%Y-%m-%d_%H-%M-%S')}.zpk.xml"

        out_path_str = filedialog.asksaveasfilename(
            title="Uložit sloučené XML",
            initialdir=str(default_dir),
            initialfile=default_name,
            defaultextension=".xml",
            filetypes=[("Zpěvník XML", "*.xml"), ("Všechny soubory", "*.*")],
        )
        if not out_path_str:
            return
        out_path = Path(out_path_str).resolve()
        in_a = Path(self.path_a_var.get()).resolve()
        in_b = Path(self.path_b_var.get()).resolve()
        if out_path in (in_a, in_b):
            messagebox.showerror(
                "Chyba",
                "Výstupní soubor nesmí přepsat vstupní export A ani B.",
            )
            return

        save_database(merged, out_path)
        self._backup_manager.create_backup(
            out_path,
            reason="merged",
            note=f"Merge {in_a.name} + {in_b.name}",
            now=ts,
        )
        if messagebox.askyesno(
            "Hotovo",
            f"Uloženo {len(merged.songs)} písní a {len(merged.playlists)} playlistů.\n"
            f"Soubor: {out_path}\n\nOtevřít sloučené XML v editoru?",
        ):
            self._on_open_merged(out_path)
