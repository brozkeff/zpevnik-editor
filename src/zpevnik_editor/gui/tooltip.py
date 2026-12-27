"""Jednoduchý dynamický tooltip pro tkinter / ttk widgety."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable


class Tooltip:
    """Zobrazí textovou bublinu při najetí myší na widget."""

    def __init__(self, widget: tk.Widget, text_fn: Callable[[], str]) -> None:
        self._widget = widget
        self._text_fn = text_fn
        self._tip_window: tk.Toplevel | None = None
        self._after_id: str | None = None

        widget.bind("<Enter>", self._on_enter, add="+")
        widget.bind("<Leave>", self._on_leave, add="+")
        widget.bind("<ButtonPress>", self._on_leave, add="+")

    def _on_enter(self, _event: object) -> None:
        self._cancel()
        self._after_id = self._widget.after(350, self._show)

    def _on_leave(self, _event: object) -> None:
        self._cancel()
        self._hide()

    def _cancel(self) -> None:
        if self._after_id is not None:
            self._widget.after_cancel(self._after_id)
            self._after_id = None

    def _show(self) -> None:
        text = self._text_fn().strip()
        if not text:
            return
        self._hide()
        x = self._widget.winfo_rootx() + 12
        y = self._widget.winfo_rooty() + self._widget.winfo_height() + 4
        win = tk.Toplevel(self._widget)
        win.wm_overrideredirect(True)
        win.wm_geometry(f"+{x}+{y}")
        label = tk.Label(
            win,
            text=text,
            justify=tk.LEFT,
            background="#fffde7",
            foreground="#212121",
            relief=tk.SOLID,
            borderwidth=1,
            padx=6,
            pady=3,
            font="TkDefaultFont",
        )
        label.pack()
        self._tip_window = win

    def _hide(self) -> None:
        if self._tip_window is not None:
            self._tip_window.destroy()
            self._tip_window = None
