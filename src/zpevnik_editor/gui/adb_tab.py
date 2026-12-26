"""Záložka pro nahrání a stažení XML z WSA emulátoru nebo Android zařízení přes ADB."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from zpevnik_editor.adb_sync import (
    DEFAULT_PACKAGE,
    DEFAULT_WSA_ENDPOINT,
    KNOWN_PACKAGES,
    AdbClient,
    AdbResult,
    find_adb_executable,
    remote_export_path,
)
from zpevnik_editor.backups import BackupManager
from zpevnik_editor.models import Database
from zpevnik_editor.xml_io import save_database


class AdbTab(ttk.Frame):
    """Ovládání přenosu `export.zpk.xml` přes `adb push` / `adb pull`."""

    def __init__(
        self,
        parent: ttk.Notebook,
        backup_manager: BackupManager,
        get_db: Callable[[], Database],
        on_open_file: Callable[[Path], None],
        on_backups_changed: Callable[[], None],
    ) -> None:
        super().__init__(parent, padding=6)
        self._backup_manager = backup_manager
        self._get_db = get_db
        self._on_open_file = on_open_file
        self._on_backups_changed = on_backups_changed

        self._build_ui()

    def _build_ui(self) -> None:
        cfg = ttk.LabelFrame(self, text="Nastavení WSA / ADB", padding=8)
        cfg.pack(fill=tk.X)
        cfg.columnconfigure(1, weight=1)

        self.adb_path_var = tk.StringVar(value=find_adb_executable() or "adb")
        self.endpoint_var = tk.StringVar(value=DEFAULT_WSA_ENDPOINT)
        self.package_var = tk.StringVar(value=DEFAULT_PACKAGE)
        self.remote_var = tk.StringVar(value=remote_export_path(DEFAULT_PACKAGE))
        self.package_var.trace_add(
            "write", lambda *_: self.remote_var.set(remote_export_path(self.package_var.get()))
        )

        ttk.Label(cfg, text="Cesta k adb.exe:").grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Entry(cfg, textvariable=self.adb_path_var).grid(
            row=0, column=1, sticky=tk.EW, padx=6, pady=2
        )
        ttk.Button(cfg, text="Vybrat...", command=self._browse_adb).grid(row=0, column=2, pady=2)

        ttk.Label(cfg, text="Adresa zařízení:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Entry(cfg, textvariable=self.endpoint_var).grid(
            row=1, column=1, sticky=tk.EW, padx=6, pady=2
        )
        ttk.Button(cfg, text="Připojit a ověřit", command=self._check_connection).grid(
            row=1, column=2, pady=2
        )

        ttk.Label(cfg, text="Aplikace (package):").grid(row=2, column=0, sticky=tk.W, pady=2)
        pkg_combo = ttk.Combobox(cfg, textvariable=self.package_var, values=list(KNOWN_PACKAGES))
        pkg_combo.grid(row=2, column=1, sticky=tk.EW, padx=6, pady=2)

        ttk.Label(cfg, text="Cílová cesta v zařízení:").grid(row=3, column=0, sticky=tk.W, pady=2)
        ttk.Entry(cfg, textvariable=self.remote_var, state="readonly").grid(
            row=3, column=1, columnspan=2, sticky=tk.EW, padx=(6, 0), pady=2
        )

        actions = ttk.LabelFrame(self, text="Přenos XML", padding=8)
        actions.pack(fill=tk.X, pady=(8, 8))

        ttk.Button(
            actions,
            text="Nahrát aktuální DB do emulátoru",
            command=self._push_current_db,
        ).pack(side=tk.LEFT)
        ttk.Button(
            actions,
            text="Nahrát vybraný XML soubor...",
            command=self._push_selected_file,
        ).pack(side=tk.LEFT, padx=6)
        ttk.Button(
            actions,
            text="Stáhnout XML z emulátoru",
            command=self._pull_from_device,
        ).pack(side=tk.LEFT)

        hint = ttk.Label(
            self,
            text=(
                "Po nahrání XML spusťte import přímo v aplikaci Zpěvník / Zpěvník+ na WSA "
                "(stejný postup jako exporty/skripty/). Stažený soubor se uloží do "
                "exporty/YYYY-MM-DD/ s časovým razítkem."
            ),
            wraplength=900,
        )
        hint.pack(anchor=tk.W, pady=(0, 6))

        log_frame = ttk.LabelFrame(self, text="Výstup ADB", padding=4)
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.log_text = tk.Text(log_frame, wrap=tk.WORD, font=("Consolas", 9), state=tk.DISABLED)
        vsb = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=vsb.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

    def _client(self) -> AdbClient:
        return AdbClient(adb_path=self.adb_path_var.get().strip() or None)

    def _append_log(self, text: str) -> None:
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def _log_results(self, results: list[AdbResult]) -> None:
        for res in results:
            ts = datetime.now().strftime("%H:%M:%S")
            cmd_line = " ".join(res.command)
            self._append_log(f"[{ts}] $ {cmd_line}")
            if res.combined_output:
                self._append_log(res.combined_output)
            self._append_log(f"→ exit code: {res.returncode}\n")

    def _browse_adb(self) -> None:
        path = filedialog.askopenfilename(
            title="Vybrat adb.exe",
            filetypes=[("ADB executable", "adb.exe"), ("Všechny soubory", "*.*")],
        )
        if path:
            self.adb_path_var.set(path)

    def _check_connection(self) -> None:
        client = self._client()
        ep = self.endpoint_var.get().strip()
        results: list[AdbResult] = []
        if ep:
            results.append(client.connect(ep))
        results.append(client.devices())
        self._log_results(results)

    def _push_current_db(self) -> None:
        db = self._get_db()
        if not db.songs and not db.playlists:
            messagebox.showinfo("Prázdná databáze", "Aktuální databáze neobsahuje žádné písně.")
            return

        ts = datetime.now()
        date_dir = self._backup_manager.exports_root / ts.strftime("%Y-%m-%d")
        date_dir.mkdir(parents=True, exist_ok=True)
        staged = date_dir / f"export_{ts.strftime('%Y-%m-%d_%H-%M-%S')}_adb-push.zpk.xml"
        save_database(db, staged)
        self._backup_manager.create_backup(
            staged,
            reason="adb-push",
            note=f"Odesláno do {self.package_var.get()} ({self.endpoint_var.get()})",
            now=ts,
        )
        self._on_backups_changed()
        self._run_push(staged)

    def _push_selected_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Vybrat XML k nahrání do emulátoru",
            initialdir=str(self._backup_manager.exports_root)
            if self._backup_manager.exports_root.exists()
            else None,
            filetypes=[("Zpěvník XML", "*.xml"), ("Všechny soubory", "*.*")],
        )
        if path:
            self._run_push(Path(path))

    def _run_push(self, local_file: Path) -> None:
        results = self._client().push_xml(
            local_file,
            package=self.package_var.get(),
            endpoint=self.endpoint_var.get(),
        )
        self._log_results(results)
        if results and results[-1].ok:
            messagebox.showinfo(
                "Nahráno do emulátoru",
                f"Soubor byl úspěšně nahrán:\n{self.remote_var.get()}\n\n"
                "Nyní v aplikaci spusťte import databáze.",
            )
        else:
            messagebox.showerror(
                "Chyba při nahrávání",
                results[-1].combined_output if results else "Neznámá chyba ADB.",
            )

    def _pull_from_device(self) -> None:
        ts = datetime.now()
        date_dir = self._backup_manager.exports_root / ts.strftime("%Y-%m-%d")
        date_dir.mkdir(parents=True, exist_ok=True)
        dest = date_dir / f"export_{ts.strftime('%Y-%m-%d_%H-%M-%S')}_adb-pull.zpk.xml"

        results = self._client().pull_xml(
            dest,
            package=self.package_var.get(),
            endpoint=self.endpoint_var.get(),
        )
        self._log_results(results)
        if not results or not results[-1].ok:
            if dest.exists() and dest.stat().st_size == 0:
                dest.unlink(missing_ok=True)
            messagebox.showerror(
                "Chyba při stahování",
                results[-1].combined_output if results else "Neznámá chyba ADB.",
            )
            return

        self._backup_manager.create_backup(
            dest,
            reason="adb-pull",
            note=f"Staženo z {self.package_var.get()} ({self.endpoint_var.get()})",
            now=ts,
            deduplicate=True,
        )
        self._on_backups_changed()
        if messagebox.askyesno(
            "Staženo z emulátoru",
            f"XML bylo uloženo jako:\n{dest}\n\nOtevřít jej nyní v editoru?",
        ):
            self._on_open_file(dest)
