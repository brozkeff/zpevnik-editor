"""Typografie a barvy společné pro všechny záložky."""

from tkinter import Tk, font, ttk

INK = "#203449"
PAPER = "#ffffff"
CANVAS = "#f3f6f9"
LINE = "#ccd7e0"
TEAL = "#006c68"


def configure(root: Tk) -> None:
    families = {name.casefold(): name for name in font.families(root)}

    def choose(default: str, *names: str) -> str:
        for name in names:
            if name.casefold() in families:
                return families[name.casefold()]
        return font.nametofont(default).actual("family")

    sans = choose(
        "TkDefaultFont", "Segoe UI", "Helvetica Neue", "Noto Sans", "DejaVu Sans", "Helvetica"
    )
    mono = choose(
        "TkFixedFont", "Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono", "Courier"
    )
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont"):
        font.nametofont(name).configure(family=sans, size=10)
    font.nametofont("TkHeadingFont").configure(weight="bold")
    font.nametofont("TkFixedFont").configure(family=mono, size=11)
    root.option_add("*Font", "TkDefaultFont")
    root.option_add("*Text.Font", "TkFixedFont")
    root.option_add("*Text.foreground", INK)
    root.option_add("*Text.background", PAPER)
    root.option_add("*Text.relief", "flat")
    root.option_add("*Text.padX", 10)
    root.option_add("*Text.padY", 8)
    root.configure(background=CANVAS)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        ".",
        background=CANVAS,
        foreground=INK,
        font="TkDefaultFont",
        bordercolor=LINE,
        lightcolor=CANVAS,
        darkcolor=LINE,
        focuscolor=TEAL,
    )
    style.configure(
        "TButton", padding=(9, 6), width=0, background=PAPER, lightcolor=PAPER, darkcolor=PAPER
    )
    style.map(
        "TButton",
        background=[("pressed", "#cde8e6"), ("active", "#e3f2f1")],
        foreground=[("disabled", "#8796a4")],
    )
    style.configure(
        "Accent.TButton",
        background=TEAL,
        foreground=PAPER,
        bordercolor=TEAL,
        lightcolor=TEAL,
        darkcolor=TEAL,
        font="TkHeadingFont",
    )
    style.map("Accent.TButton", background=[("active", "#005550")])
    style.configure("TNotebook", tabmargins=0, borderwidth=0)
    style.configure(
        "TNotebook.Tab",
        padding=(14, 8),
        font="TkHeadingFont",
        background="#e5ecf2",
        foreground="#40576c",
    )
    style.map(
        "TNotebook.Tab",
        padding=[("selected", (14, 8))],
        background=[("selected", INK), ("active", LINE)],
        foreground=[("selected", PAPER)],
    )
    style.configure("TLabelframe.Label", foreground=TEAL, font="TkHeadingFont")
    for widget in ("TEntry", "TCombobox"):
        style.configure(widget, padding=4, fieldbackground=PAPER)
        style.map(widget, bordercolor=[("focus", TEAL)], fieldbackground=[("disabled", CANVAS)])
    height = font.nametofont("TkDefaultFont").metrics("linespace")
    style.configure("Treeview", background=PAPER, fieldbackground=PAPER, rowheight=height + 10)
    style.configure(
        "Treeview.Heading",
        padding=(3, 5),
        background="#e5ecf2",
        font="TkHeadingFont",
        relief="flat",
    )
    style.map("Treeview", background=[("selected", "#c3e8e4")], foreground=[("selected", INK)])
    style.configure("TScrollbar", arrowsize=13, troughcolor=CANVAS, background=LINE)
