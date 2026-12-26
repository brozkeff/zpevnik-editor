# 0001 SW stack projektu

- **Stav:** Přijato
- **Datum:** 2026-12-26

## Kontext

Projekt slouží k lokální úpravě, validaci, zálohování a slučování XML exportů z Android aplikací Zpěvník a Zpěvník+ (Karel Hovorka) na Windows. Je potřeba snadné spuštění bez složité instalace a minimální údržba.

## Rozhodnutí

- Jazyk a správa prostředí: **Python 3.15+** spravovaný přes **`uv`**.
- Grafické rozhraní: **`tkinter` / `ttk`** (součást standardní knihovny).
- Runtime závislosti: **žádné** (pouze Python stdlib).
- Vývojové nástroje: **`pytest`** (testy) a **`ruff`** (lint/formát).
- Spouštění: **`launcher.cmd`**, který spouští `uv run python -m zpevnik_editor`.

## Důsledky

- Rychlé spuštění a přenositelnost bez externích GUI frameworků (PyQt/PySide/Electron).
- Jádro aplikace (`models`, `xml_io`, `validator`, `backups`, `dedup`, `merge`) je oddělené od GUI a snadno testovatelné.
- Vzhled `tkinter` je jednodušší než webové/Qt UI, ale pro formulářový editor písní a tabulky plně dostačuje.
