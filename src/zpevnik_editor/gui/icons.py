"""Načítání přibalených ikon aplikace a tlačítek (funguje i po PyInstaller freeze)."""

from __future__ import annotations

import contextlib
import tkinter as tk

from zpevnik_editor.paths import assets_dir


class IconManager:
    """Drží reference na `tk.PhotoImage`, aby je garbage collector neuvolnil."""

    def __init__(self, master: tk.Misc) -> None:
        self._master = master
        self._cache: dict[str, tk.PhotoImage] = {}

    def get(self, name: str) -> tk.PhotoImage | None:
        if name in self._cache:
            return self._cache[name]
        path = assets_dir() / "icons" / f"{name}.png"
        if not path.is_file():
            return None
        try:
            image = tk.PhotoImage(master=self._master, file=str(path))
        except tk.TclError:
            return None
        self._cache[name] = image
        return image

    def apply_window_icon(self, window: tk.Tk) -> None:
        """Nastaví vlastní ikonu aplikace na hlavní okno."""
        ico = assets_dir() / "app_icon.ico"
        if ico.is_file():
            with contextlib.suppress(tk.TclError):
                window.iconbitmap(default=str(ico))
        png = assets_dir() / "app_icon.png"
        if png.is_file():
            try:
                photo = tk.PhotoImage(master=window, file=str(png))
                self._cache["__app_icon__"] = photo
                window.iconphoto(True, photo)
            except tk.TclError:
                pass
