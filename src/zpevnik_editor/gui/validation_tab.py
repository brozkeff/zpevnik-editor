"""Záložka pro zobrazení výsledků validace s proklikem na záznam."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from zpevnik_editor.models import Database, SongKey
from zpevnik_editor.validator import Severity, ValidationIssue, ValidationReport, validate_database


class ValidationTab(ttk.Frame):
    """Přehled chyb, varování a informací z validace databáze."""

    def __init__(
        self,
        parent: ttk.Notebook,
        get_db: Callable[[], Database],
        on_open_song: Callable[[SongKey], None],
        on_open_playlist: Callable[[str], None],
    ) -> None:
        super().__init__(parent, padding=6)
        self._get_db = get_db
        self._on_open_song = on_open_song
        self._on_open_playlist = on_open_playlist
        self._report = ValidationReport(issues=[])
        self._issue_by_iid: dict[str, ValidationIssue] = {}

        self._build_ui()

    def _build_ui(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill=tk.X, pady=(0, 6))

        ttk.Button(top, text="Spustit validaci", command=self.run_validation).pack(side=tk.LEFT)

        self.show_errors = tk.BooleanVar(value=True)
        self.show_warnings = tk.BooleanVar(value=True)
        self.show_infos = tk.BooleanVar(value=True)

        ttk.Checkbutton(top, text="Chyby", variable=self.show_errors, command=self._render).pack(
            side=tk.LEFT, padx=(12, 4)
        )
        ttk.Checkbutton(
            top, text="Varování", variable=self.show_warnings, command=self._render
        ).pack(side=tk.LEFT, padx=4)
        ttk.Checkbutton(top, text="Info", variable=self.show_infos, command=self._render).pack(
            side=tk.LEFT, padx=4
        )

        self.summary_label = ttk.Label(top, text="Validace ještě nebyla spuštěna.")
        self.summary_label.pack(side=tk.RIGHT)

        body = ttk.Frame(self)
        body.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(
            body,
            columns=("severity", "code", "message"),
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("severity", text="Úroveň")
        self.tree.heading("code", text="Kód")
        self.tree.heading("message", text="Popis")
        self.tree.column("severity", width=90, anchor=tk.CENTER)
        self.tree.column("code", width=200)
        self.tree.column("message", width=650)

        self.tree.tag_configure("error", foreground="#b00020")
        self.tree.tag_configure("warning", foreground="#9a5b00")
        self.tree.tag_configure("info", foreground="#37474f")

        vsb = ttk.Scrollbar(body, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<Double-1>", self._on_double_click)

        hint = ttk.Label(self, text="Dvojklikem na nález otevřete dotčenou píseň nebo playlist.")
        hint.pack(anchor=tk.W, pady=(4, 0))

    def run_validation(self) -> ValidationReport:
        self._report = validate_database(self._get_db())
        self._render()
        return self._report

    def _render(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self._issue_by_iid.clear()
        labels = {
            Severity.ERROR: "CHYBA",
            Severity.WARNING: "VAROVÁNÍ",
            Severity.INFO: "INFO",
        }
        for idx, issue in enumerate(self._report.issues):
            if issue.severity == Severity.ERROR and not self.show_errors.get():
                continue
            if issue.severity == Severity.WARNING and not self.show_warnings.get():
                continue
            if issue.severity == Severity.INFO and not self.show_infos.get():
                continue
            iid = f"i{idx}"
            self._issue_by_iid[iid] = issue
            self.tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(labels[issue.severity], issue.code, issue.message),
                tags=(issue.severity.value,),
            )

        self.summary_label.configure(
            text=(
                f"Chyby: {len(self._report.errors)} | "
                f"Varování: {len(self._report.warnings)} | "
                f"Info: {len(self._report.infos)}"
            )
        )

    def _on_double_click(self, _event: object) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        issue = self._issue_by_iid.get(sel[0])
        if issue is None:
            return
        if issue.target_type == "song" and issue.song_key is not None:
            self._on_open_song(issue.song_key)
        elif issue.target_type == "playlist" and issue.playlist_id is not None:
            self._on_open_playlist(issue.playlist_id)
