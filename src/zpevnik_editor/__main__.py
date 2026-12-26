"""Vstupní bod aplikace: `uv run python -m zpevnik_editor`."""

from __future__ import annotations


def main() -> None:
    from zpevnik_editor.gui.app import run_gui

    run_gui()


if __name__ == "__main__":
    main()
