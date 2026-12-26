"""Hlavní okno aplikace Editor Zpěvník / Zpěvník+."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from zpevnik_editor import __version__
from zpevnik_editor.backups import BackupManager
from zpevnik_editor.gui.adb_tab import AdbTab
from zpevnik_editor.gui.backups_tab import BackupsTab
from zpevnik_editor.gui.merge_tab import MergeTab
from zpevnik_editor.gui.playlists_tab import PlaylistsTab
from zpevnik_editor.gui.songs_tab import SongsTab
from zpevnik_editor.gui.validation_tab import ValidationTab
from zpevnik_editor.models import Database, SongKey
from zpevnik_editor.xml_io import XmlFormatError, load_database, save_database


class EditorApp(tk.Tk):
    """Hlavní tkinter aplikace s pěti záložkami."""

    def __init__(self, exports_root: Path | str = Path("exporty")) -> None:
        super().__init__()
        self.title(f"Editor Zpěvník / Zpěvník+ v{__version__}")
        self.geometry("1240x780")
        self.minsize(960, 620)

        self._backup_manager = BackupManager(exports_root=exports_root)
        self._db = Database()
        self._unsaved_changes = 0

        self._build_menu()
        self._build_toolbar()
        self._build_tabs()
        self._build_statusbar()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.backups_tab.refresh()
        self.merge_tab.refresh_export_choices()
        self._update_header()
        self.after(0, self._prompt_open_on_startup)

    def _build_menu(self) -> None:
        menubar = tk.Menu(self)
        file_menu = tk.Menu(menubar, tearoff=False)
        file_menu.add_command(
            label="Otevřít XML...", command=self._open_dialog, accelerator="Ctrl+O"
        )
        file_menu.add_command(label="Uložit", command=self._save_current, accelerator="Ctrl+S")
        file_menu.add_command(label="Uložit jako...", command=self._save_as_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="Vytvořit zálohu nyní", command=self._create_backup_now)
        file_menu.add_separator()
        file_menu.add_command(label="Konec", command=self._on_close)
        menubar.add_cascade(label="Soubor", menu=file_menu)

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
        help_menu.add_command(label="O aplikaci", command=self._show_about)
        menubar.add_cascade(label="Nápověda", menu=help_menu)

        self.config(menu=menubar)
        self.bind_all("<Control-o>", lambda *_: self._open_dialog())
        self.bind_all("<Control-s>", lambda *_: self._save_current())

    def _build_toolbar(self) -> None:
        bar = ttk.Frame(self, padding=(6, 4))
        bar.pack(fill=tk.X)
        ttk.Button(bar, text="Otevřít XML...", command=self._open_dialog).pack(side=tk.LEFT)
        ttk.Button(bar, text="Uložit", command=self._save_current).pack(side=tk.LEFT, padx=4)
        ttk.Button(bar, text="Uložit jako...", command=self._save_as_dialog).pack(side=tk.LEFT)
        ttk.Button(bar, text="Validovat", command=self._run_validation_and_show).pack(
            side=tk.LEFT, padx=(12, 4)
        )
        ttk.Button(bar, text="Zálohovat nyní", command=self._create_backup_now).pack(side=tk.LEFT)
        self.file_label = ttk.Label(bar, text="Žádný soubor neotevřen")
        self.file_label.pack(side=tk.RIGHT)

    def _build_tabs(self) -> None:
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=4, pady=(0, 2))

        self.songs_tab = SongsTab(
            self.notebook,
            get_db=lambda: self._db,
            on_modified=self._mark_dirty,
        )
        self.playlists_tab = PlaylistsTab(
            self.notebook,
            get_db=lambda: self._db,
            on_modified=self._mark_dirty,
            on_open_song=self._jump_to_song,
        )
        self.validation_tab = ValidationTab(
            self.notebook,
            get_db=lambda: self._db,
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
            get_db=lambda: self._db,
            on_open_file=self.open_file,
        )
        self.adb_tab = AdbTab(
            self.notebook,
            backup_manager=self._backup_manager,
            get_db=lambda: self._db,
            on_open_file=self.open_file,
            on_backups_changed=self._refresh_export_views,
        )

        self.notebook.add(self.songs_tab, text="Písně")
        self.notebook.add(self.playlists_tab, text="Playlisty")
        self.notebook.add(self.validation_tab, text="Validace")
        self.notebook.add(self.merge_tab, text="Sloučit (A + B)")
        self.notebook.add(self.backups_tab, text="Zálohy")
        self.notebook.add(self.adb_tab, text="WSA / ADB")

    def _build_statusbar(self) -> None:
        status_frame = ttk.Frame(self, relief=tk.SUNKEN)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.status_var = tk.StringVar(value="Připraveno — vyberte XML soubor k otevření")
        ttk.Label(
            status_frame, textvariable=self.status_var, anchor=tk.W, padding=(6, 4)
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Separator(status_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, pady=2)

        self.unsaved_var = tk.StringVar(value="Vše uloženo")
        self.unsaved_label = ttk.Label(
            status_frame, textvariable=self.unsaved_var, anchor=tk.E, padding=(8, 4)
        )
        self.unsaved_label.pack(side=tk.RIGHT)

    def _update_header(self) -> None:
        name = str(self._db.source_path) if self._db.source_path else "(nová databáze)"
        has_unsaved = self._unsaved_changes > 0
        dirty_mark = " *" if has_unsaved else ""
        self.title(f"Editor Zpěvník / Zpěvník+ v{__version__} — {name}{dirty_mark}")
        self.file_label.configure(
            text=(
                f"{name}{dirty_mark} | {len(self._db.songs)} písní | "
                f"{len(self._db.playlists)} playlistů"
            )
        )
        if has_unsaved:
            self.unsaved_var.set(f"Neuložené změny: {self._unsaved_changes} *")
            self.unsaved_label.configure(foreground="#b00020")
        else:
            self.unsaved_var.set("Vše uloženo")
            self.unsaved_label.configure(foreground="")

    def _mark_dirty(self, message: str) -> None:
        self._unsaved_changes += 1
        self.status_var.set(message)
        self.playlists_tab.refresh_all()
        self._update_header()

    def _confirm_discard_if_dirty(self) -> bool:
        if self._unsaved_changes == 0:
            return True
        return messagebox.askyesno(
            "Neuložené změny",
            f"Máte {self._unsaved_changes} neuložených změn. Pokračovat bez uložení?",
        )

    def _prompt_open_on_startup(self) -> None:
        self._open_dialog()

    def open_file(self, path: Path, confirm_dirty: bool = True) -> None:
        if confirm_dirty and not self._confirm_discard_if_dirty():
            return
        try:
            db = load_database(path)
        except (OSError, XmlFormatError) as exc:
            messagebox.showerror("Nelze otevřít XML", str(exc))
            return

        self._db = db
        self._unsaved_changes = 0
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

    def _save_current(self) -> None:
        if self._db.source_path is None:
            self._save_as_dialog()
            return
        target = self._db.source_path
        if target.exists():
            self._backup_manager.create_backup(
                target,
                reason="before-save",
                note=f"Automatická záloha před uložením {target.name}",
            )
        save_database(self._db, target)
        self._unsaved_changes = 0
        self.backups_tab.refresh()
        self.merge_tab.refresh_export_choices()
        self._update_header()
        self.status_var.set(f"Uloženo: {target}")

    def _save_as_dialog(self) -> None:
        target_str = filedialog.asksaveasfilename(
            title="Uložit XML databázi jako",
            initialdir=str(self._backup_manager.exports_root)
            if self._backup_manager.exports_root.exists()
            else None,
            initialfile="export.zpk.xml",
            defaultextension=".xml",
            filetypes=[("Zpěvník XML", "*.xml"), ("Všechny soubory", "*.*")],
        )
        if not target_str:
            return
        target = Path(target_str)
        if target.exists():
            self._backup_manager.create_backup(target, reason="before-overwrite")
        save_database(self._db, target)
        self._db.source_path = target
        self._unsaved_changes = 0
        self.backups_tab.refresh()
        self.merge_tab.refresh_export_choices()
        self._update_header()
        self.status_var.set(f"Uloženo jako: {target}")

    def _create_backup_now(self) -> None:
        if not self._db.songs and not self._db.playlists:
            messagebox.showinfo("Prázdná databáze", "Není co zálohovat.")
            return
        entry, created = self._backup_manager.create_snapshot_from_db(
            self._db, reason="manual", note="Ruční záloha z lišty"
        )
        self.backups_tab.refresh()
        self.status_var.set(
            f"Záloha: {entry.relative_path}" if created else "Záloha už existuje (beze změny)"
        )

    def _refresh_export_views(self) -> None:
        self.backups_tab.refresh()
        self.merge_tab.refresh_export_choices()

    def _run_validation_and_show(self) -> None:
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

    def _show_about(self) -> None:
        messagebox.showinfo(
            "O aplikaci",
            f"Editor Zpěvník / Zpěvník+ v{__version__}\n\n"
            "Nástroj pro úpravu, validaci, zálohování a merge XML databází\n"
            "z Android aplikací od Karla Hovorky.\n\n"
            "Python 3.15+ | uv | tkinter/ttk",
        )

    def _on_close(self) -> None:
        if not self._confirm_discard_if_dirty():
            return
        self.destroy()


def run_gui() -> None:
    app = EditorApp()
    app.mainloop()
