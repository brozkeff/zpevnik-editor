"""Posuvníky pro tabulky v samostatném rámečku."""

from tkinter import ttk


def layout_table(tree: ttk.Treeview) -> None:
    parent = tree.master
    vertical = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
    horizontal = ttk.Scrollbar(parent, orient="horizontal", command=tree.xview)

    def update_width(first: float | str, last: float | str) -> None:
        horizontal.set(float(first), float(last))
        if float(first) <= 0 and float(last) >= 1:
            horizontal.grid_remove()
        else:
            horizontal.grid()

    parent.rowconfigure(0, weight=1)
    parent.columnconfigure(0, weight=1)
    tree.grid(row=0, column=0, sticky="nsew")
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")
    tree.configure(yscrollcommand=vertical.set, xscrollcommand=update_width)
