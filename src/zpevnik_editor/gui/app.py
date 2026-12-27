"""Hlavní okno aplikace Editor Zpěvník / Zpěvník+."""

from __future__ import annotations

import tkinter as tk
import webbrowser
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from zpevnik_editor import __version__
from zpevnik_editor.backups import BackupManager
from zpevnik_editor.document import Document
from zpevnik_editor.gui import theme
from zpevnik_editor.gui.adb_tab import AdbTab
from zpevnik_editor.gui.backups_tab import BackupsTab
from zpevnik_editor.gui.icons import IconManager
from zpevnik_editor.gui.merge_tab import MergeTab
from zpevnik_editor.gui.playlists_tab import PlaylistsTab
from zpevnik_editor.gui.songs_tab import SongsTab
from zpevnik_editor.gui.tooltip import Tooltip
from zpevnik_editor.gui.validation_tab import ValidationTab
from zpevnik_editor.guide import guide_path
from zpevnik_editor.history import HistoryStack
from zpevnik_editor.models import Database, SongKey
from zpevnik_editor.paths import default_exports_dir
from zpevnik_editor.xml_io import XmlFormatError


class _UnsavedChangesDialog(tk.Toplevel):
    """Přehledný seznam neuložených změn od posledního uložení."""

    def __init__(self, parent: tk.Misc, history: HistoryStack) -> None:
        super().__init__(parent)
        self.title("Neuložené změny")
        self.geometry("620x360")
        self.transient(parent.winfo_toplevel())
        self.grab_set()

        entries = history.unsaved_entries()
        header = ttk.Label(
            self,
            text=(
                f"Počet neuložených změn: {len(entries)}"
                if entries
                else "Aktuálně nejsou žádné neuložené změny."
            ),
            font="TkHeadingFont",
            padding=(8, 8, 8, 4),
        )
        header.pack(anchor=tk.W)

        body = ttk.Frame(self, padding=(8, 0, 8, 4))
        body.pack(fill=tk.BOTH, expand=True)

        tree = ttk.Treeview(
            body,
            columns=("num", "time", "dir", "desc"),
            show="headings",
            selectmode="browse",
        )
        tree.heading("num", text="#")
        tree.heading("time", text="Čas")
        tree.heading("dir", text="Směr")
        tree.heading("desc", text="Popis změny")
        tree.column("num", width=40, anchor=tk.CENTER)
        tree.column("time", width=75, anchor=tk.CENTER)
        tree.column("dir", width=75, anchor=tk.CENTER)
        tree.column("desc", width=390)

        for idx, (direction, entry) in enumerate(entries, start=1):
            dir_label = "Změna" if direction == "+" else "Vráceno"
            tree.insert("", tk.END, values=(idx, entry.timestamp, dir_label, entry.description))

        vsb = ttk.Scrollbar(body, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        btns = ttk.Frame(self, padding=8)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Zavřít", command=self.destroy).pack(side=tk.RIGHT)


class EditorApp(tk.Tk):
    """Hlavní tkinter aplikace se šesti záložkami."""

    def __init__(self, exports_root: Path | str | None = None) -> None:
        super().__init__()
        self.title(f"Editor Zpěvník / Zpěvník+ v{__version__}")
        width = min(1360, self.winfo_screenwidth() - 32)
        height = min(850, self.winfo_screenheight() - 88)
        self.geometry(f"{width}x{height}")
        self.minsize(980, 640)

        self._icons = IconManager(self)
        self._icons.apply_window_icon(self)
        theme.configure(self)

        resolved_exports = default_exports_dir() if exports_root is None else Path(exports_root)
        self._backup_manager = BackupManager(exports_root=resolved_exports)
        self.document = Document(self._backup_manager)

        self._build_menu()
        self._build_toolbar()
        self._build_statusbar()
        self._build_tabs()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        if self.tk.call("tk", "windowingsystem") == "aqua":
            self.tk.createcommand("tk::mac::Quit", self._on_close)
        self.backups_tab.refresh()
        self.merge_tab.refresh_export_choices()
        self._update_header()
        self.after(0, self._prompt_open_on_startup)

    def _build_menu(self) -> None:
        aqua = self.tk.call("tk", "windowingsystem") == "aqua"
        shortcut = "Command" if aqua else "Control"
        label = "Cmd" if aqua else "Ctrl"
        menubar = tk.Menu(self)
        file_menu = tk.Menu(menubar, tearoff=False)
        file_menu.add_command(
            label="Otevřít XML...", command=self._open_dialog, accelerator=f"{label}+O"
        )
        file_menu.add_command(label="Uložit", command=self._save_current, accelerator=f"{label}+S")
        file_menu.add_command(label="Uložit jako...", command=self._save_as_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="Vytvořit zálohu nyní", command=self._create_backup_now)
        file_menu.add_separator()
        file_menu.add_command(label="Konec", command=self._on_close)
        menubar.add_cascade(label="Soubor", menu=file_menu)

        edit_menu = tk.Menu(menubar, tearoff=False)
        edit_menu.add_command(label="Zpět (Undo)", command=self._undo)
        edit_menu.add_command(label="Vpřed (Redo)", command=self._redo)
        menubar.add_cascade(label="Úpravy", menu=edit_menu)

        tools_menu = tk.Menu(menubar, tearoff=False)
        tools_menu.add_command(label="Spustit validaci", command=self._run_validation_and_show)
        tools_menu.add_command(
            label="Sloučit dva exporty (A + B)", command=lambda: self.notebook.select(3)
        )
        tools_menu.add_command(
            label="Synchronizace WSA / ADB", command=lambda: self.notebook.select(5)
        )
        menubar.add_cascade(label="Nástroje", menu=tools_menu)

        help_menu = tk.Menu(menubar, tearoff=False)
        help_menu.add_command(label="Uživatelská příručka", accelerator="F1", command=self._help)
        self.bind("<F1>", lambda _: self._help())
        help_menu.add_command(label="O aplikaci", command=self._show_about)
        menubar.add_cascade(label="Nápověda", menu=help_menu)

        self.config(menu=menubar)
        self.bind(f"<{shortcut}-o>", lambda *_: self._open_dialog())
        self.bind(f"<{shortcut}-s>", lambda *_: self._save_current())

    def _toolbar_btn(
        self,
        parent: ttk.Frame,
        text: str,
        icon_name: str,
        command: Callable[[], object],
        padx: tuple[int, int] = (0, 0),
    ) -> ttk.Button:
        icon = self._icons.get(icon_name)
        btn = ttk.Button(
            parent,
            text=text,
            image=icon if icon is not None else "",
            compound=tk.LEFT,
            style="Accent.TButton" if icon_name == "save" else "TButton",
            command=command,
        )
        btn.pack(side=tk.LEFT, padx=padx)
        return btn

    def _build_toolbar(self) -> None:
        bar = ttk.Frame(self, padding=(12, 10))
        bar.pack(fill=tk.X)

        self._toolbar_btn(bar, " Otevřít XML...", "open", self._open_dialog)
        self._toolbar_btn(bar, " Uložit", "save", self._save_current, padx=(4, 0))
        self._toolbar_btn(bar, " Uložit jako...", "save_as", self._save_as_dialog, padx=(4, 0))

        ttk.Separator(bar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=2)

        self.undo_btn = self._toolbar_btn(bar, " Zpět", "undo", self._undo)
        self.redo_btn = self._toolbar_btn(bar, " Vpřed", "redo", self._redo, padx=(4, 0))
        Tooltip(self.undo_btn, self._undo_tooltip_text)
        Tooltip(self.redo_btn, self._redo_tooltip_text)

        ttk.Separator(bar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=2)

        self._toolbar_btn(bar, " Validovat", "validate", self._run_validation_and_show)
        self._toolbar_btn(bar, " Zálohovat nyní", "backup", self._create_backup_now, padx=(4, 0))

        self.file_label = ttk.Label(bar, text="Žádný soubor neotevřen")
        self.file_label.pack(side=tk.RIGHT)

    def _undo_tooltip_text(self) -> str:
        desc = self.document.history.undo_description
        if desc is None:
            return "Zpět (Undo): žádné změny k vrácení"
        return f"Zpět (Undo): {desc}"

    def _redo_tooltip_text(self) -> str:
        desc = self.document.history.redo_description
        if desc is None:
            return "Vpřed (Redo): žádné změny k obnovení"
        return f"Vpřed (Redo): {desc}"

    def _build_tabs(self) -> None:
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 2))

        self.songs_tab = SongsTab(
            self.notebook,
            get_db=lambda: self.document.db,
            on_modified=self._mark_dirty,
            on_draft=self._update_header,
            icons=self._icons,
        )
        self.playlists_tab = PlaylistsTab(
            self.notebook,
            get_db=lambda: self.document.db,
            on_modified=self._mark_dirty,
            on_open_song=self._jump_to_song,
            icons=self._icons,
        )
        self.validation_tab = ValidationTab(
            self.notebook,
            get_db=lambda: self.document.db,
            on_open_song=self._jump_to_song,
            on_open_playlist=self._jump_to_playlist,
        )
        self.merge_tab = MergeTab(
            self.notebook,
            backup_manager=self._backup_manager,
            on_open_merged=self.open_file,
        )
        self.backups_tab = BackupsTab(
            self.notebook,
            backup_manager=self._backup_manager,
            get_db=lambda: self.document.db,
            on_open_file=self.open_file,
        )
        self.adb_tab = AdbTab(
            self.notebook,
            backup_manager=self._backup_manager,
            get_db=lambda: self.document.db,
            on_open_file=self.open_file,
            on_backups_changed=self._refresh_export_views,
        )

        self.notebook.add(self.songs_tab, text="Písně")
        self.notebook.add(self.playlists_tab, text="Playlisty")
        self.notebook.add(self.validation_tab, text="Validace")
        self.notebook.add(self.merge_tab, text="Sloučit (A + B)")
        self.notebook.add(self.backups_tab, text="Zálohy")
        self.notebook.add(self.adb_tab, text="WSA / ADB")

        self.notebook.bind("<<NotebookTabChanged>>", self._tab_changed)

    def _tab_changed(self, _event: object) -> None:
        if self.notebook.index("current") != 0 and not self.songs_tab.resolve():
            self.notebook.select(0)
        elif self.notebook.index("current") == 2:
            self.validation_tab.run_validation()

    def _build_statusbar(self) -> None:
        status_frame = ttk.Frame(self, relief=tk.SUNKEN)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.status_var = tk.StringVar(value="Připraveno — vyberte XML soubor k otevření")
        ttk.Label(
            status_frame, textvariable=self.status_var, width=1, anchor=tk.W, padding=(6, 4)
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Separator(status_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, pady=2)

        self.unsaved_var = tk.StringVar(value="Vše uloženo")
        self.unsaved_label = ttk.Label(
            status_frame, textvariable=self.unsaved_var, anchor=tk.E, padding=(8, 4)
        )
        self.unsaved_label.pack(side=tk.RIGHT)
        self.unsaved_label.bind("<Button-1>", self._show_unsaved_dialog)

    def _update_header(self) -> None:
        name = (
            str(self.document.db.source_path) if self.document.db.source_path else "(nová databáze)"
        )
        unsaved = self.document.history.unsaved_count
        draft = self.songs_tab.pending
        has_unsaved = unsaved > 0 or draft
        dirty_mark = " *" if has_unsaved else ""
        self.title(f"Editor Zpěvník / Zpěvník+ v{__version__} — {name}{dirty_mark}")
        self.file_label.configure(
            text=(
                f"{Path(name).name}{dirty_mark} | {len(self.document.db.songs)} písní | "
                f"{len(self.document.db.playlists)} playlistů"
            )
        )
        if draft:
            self.unsaved_var.set(
                "Rozpracovaná píseň" + (f"  ·  Další změny: {unsaved}" if unsaved else "")
            )
            self.unsaved_label.configure(foreground="#a34300", cursor="hand2")
        elif has_unsaved:
            self.unsaved_var.set(f"Neuložené změny: {unsaved} * (klikněte pro detail)")
            self.unsaved_label.configure(foreground="#b00020", cursor="hand2")
        else:
            self.unsaved_var.set("Vše uloženo")
            self.unsaved_label.configure(foreground="", cursor="")

        self.undo_btn.configure(state=tk.NORMAL if self.document.history.can_undo else tk.DISABLED)
        self.redo_btn.configure(state=tk.NORMAL if self.document.history.can_redo else tk.DISABLED)

    def _show_unsaved_dialog(self, _event: object = None) -> None:
        if self.document.history.unsaved_count == 0:
            if self.songs_tab.pending:
                self.notebook.select(0)
                self.songs_tab.text_widget.focus_set()
            return
        _UnsavedChangesDialog(self, self.document.history)

    def _mark_dirty(self, message: str, before: Database | None = None) -> None:
        if before is not None:
            self.document.history.record(message, before, self.document.db)
        self.status_var.set(message)
        self.playlists_tab.refresh_all()
        self._update_header()

    def _undo(self) -> None:
        self._navigate_history(False)

    def _redo(self) -> None:
        self._navigate_history(True)

    def _navigate_history(self, forward: bool) -> None:
        if not self.songs_tab.resolve():
            return
        desc = self.document.navigate(forward)
        if desc is None:
            return
        self.songs_tab.refresh_all()
        self.playlists_tab.refresh_all()
        self.validation_tab.run_validation()
        self._update_header()
        self.status_var.set(("Obnoveno: " if forward else "Vráceno: ") + desc)

    def _confirm_discard_if_dirty(self) -> bool:
        if not self.document.history.unsaved_count and not self.songs_tab.pending:
            return True
        choice = messagebox.askyesnocancel(
            "Neuložené změny",
            "Uložit všechny úpravy do XML?",
            detail="Volbou Ne zahodíte i případnou rozpracovanou píseň.",
            parent=self,
        )
        return choice is False or (choice is True and self._save_current())

    def _prompt_open_on_startup(self) -> None:
        self._open_dialog()

    def open_file(self, path: Path, confirm_dirty: bool = True) -> None:
        if confirm_dirty and not self._confirm_discard_if_dirty():
            return
        try:
            db = self.document.open(path)
        except (OSError, XmlFormatError) as exc:
            messagebox.showerror("Nelze otevřít XML", str(exc))
            return

        self.songs_tab.refresh_all()
        self.playlists_tab.refresh_all()
        self.validation_tab.run_validation()
        self.backups_tab.refresh()
        self.merge_tab.refresh_export_choices()
        self._update_header()
        self.status_var.set(
            f"Načteno: {path.name} ({len(db.songs)} písní, {len(db.playlists)} playlistů)"
        )

    def _open_dialog(self) -> None:
        if not self._confirm_discard_if_dirty():
            return
        path = filedialog.askopenfilename(
            title="Otevřít XML databázi",
            initialdir=str(self._backup_manager.exports_root)
            if self._backup_manager.exports_root.exists()
            else None,
            filetypes=[("Zpěvník XML", "*.xml"), ("Všechny soubory", "*.*")],
        )
        if path:
            self.open_file(Path(path), confirm_dirty=False)

    def _save_current(self) -> bool:
        if self.document.db.source_path is None:
            return self._save_as_dialog()
        return self._write(self.document.db.source_path, "before-save")

    def _save_as_dialog(self) -> bool:
        target_str = filedialog.asksaveasfilename(
            title="Uložit XML databázi jako",
            initialdir=str(self._backup_manager.exports_root)
            if self._backup_manager.exports_root.exists()
            else None,
            initialfile="export.zpk.xml",
            defaultextension=".xml",
            filetypes=[("Zpěvník XML", "*.xml"), ("Všechny soubory", "*.*")],
        )
        return bool(target_str) and self._write(Path(target_str), "before-overwrite")

    def _write(self, target: Path, reason: str) -> bool:
        if not self.songs_tab.apply_changes():
            return False
        try:
            self.document.save(target, reason)
        except (OSError, ValueError, XmlFormatError) as exc:
            messagebox.showerror("Uložení se nezdařilo", str(exc), parent=self)
            return False
        self._refresh_export_views()
        self._update_header()
        self.status_var.set(f"Uloženo: {target}")
        return True

    def _create_backup_now(self) -> None:
        if not self.songs_tab.resolve():
            return
        if not self.document.db.songs and not self.document.db.playlists:
            messagebox.showinfo("Prázdná databáze", "Není co zálohovat.")
            return
        entry, created = self._backup_manager.create_snapshot_from_db(
            self.document.db, reason="manual", note="Ruční záloha z lišty"
        )
        self.backups_tab.refresh()
        self.status_var.set(
            f"Záloha: {entry.relative_path}" if created else "Záloha už existuje (beze změny)"
        )

    def _refresh_export_views(self) -> None:
        self.backups_tab.refresh()
        self.merge_tab.refresh_export_choices()

    def _run_validation_and_show(self) -> None:
        if not self.songs_tab.resolve():
            return
        report = self.validation_tab.run_validation()
        self.notebook.select(2)
        self.status_var.set(
            f"Validace: {len(report.errors)} chyb, "
            f"{len(report.warnings)} varování, {len(report.infos)} info"
        )

    def _jump_to_song(self, key: SongKey) -> None:
        self.notebook.select(0)
        self.songs_tab.select_song(key)

    def _jump_to_playlist(self, playlist_id: str) -> None:
        self.notebook.select(1)
        self.playlists_tab.select_playlist(playlist_id)

    def _help(self) -> None:
        try:
            path = guide_path()
            if not webbrowser.open(path.as_uri()):
                messagebox.showwarning("Nápověda", f"Otevřete příručku v prohlížeči:\n{path}")
        except (OSError, ImportError, ValueError, webbrowser.Error) as exc:
            messagebox.showerror("Příručku nelze otevřít", str(exc), parent=self)

    def _show_about(self) -> None:
        messagebox.showinfo(
            "O aplikaci",
            f"Editor Zpěvník / Zpěvník+ v{__version__}\n\n"
            "Nástroj pro úpravu, validaci, zálohování a merge XML databází\n"
            "z Android aplikací od Karla Hovorky.\n\n"
            "Josef Malec a Martin Malec (@brozkeff)",
        )

    def _on_close(self) -> None:
        if not self._confirm_discard_if_dirty():
            return
        self.destroy()


def run_gui() -> None:
    app = EditorApp()
    app.mainloop()
