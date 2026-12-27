# AGENTS.md — Pravidla práce na projektu

Tento soubor definuje závazná pravidla pro vývoj a údržbu projektu **Editor Zpěvník / Zpěvník+**.

## Prostředí a architektura

- **Python / balíčky:** používá se `uv` s CPython **3.15+** (`requires-python = ">=3.15"`).
- **Runtime závislosti:** nulové externí závislosti — vše běží čistě na standardní knihovně Pythonu.
- **Dev závislosti:** `pytest` a `ruff`.
- **GUI:** desktopová aplikace pro **Windows a Linux** postavená na `tkinter` / `ttk`.
- **Spouštění:** hlavní vstupní bod pro uživatele je `launcher.cmd` na Windows a `launcher.sh` na Linuxu (spouštějí aplikaci přes `uv`).

## Verzování, dokumentace a ADR

- **Changelog:** `CHANGELOG.md` ve formátu [Keep a Changelog](https://keepachangelog.com/cs/1.1.0/).
- **Verze:** [SemVer](https://semver.org/lang/cs/) (udržovat konzistentně v `pyproject.toml` i `src/zpevnik_editor/__init__.py`).
- **ADR:** zásadní architektonická a produktová rozhodnutí zaznamenávat jako krátký záznam (MADR styl) do `docs/decisions/`.

## Git a commity

- Každou změnu v rozumném uceleném balíčku postupně **lokálně commitovat** do gitu (nepushovat bez výslovné žádosti).
- Commit messages psát podle **Conventional Commits** (např. `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).
- Soubory s uživatelskými daty a binárkami (`apk/`, `exporty/`, `*.zpk.xml`) zůstávají mimo git (`.gitignore`).

## Testování a kvalita

- Po každé změně pouštět `uv run ruff check src tests` a `uv run pytest -v`.
- Pro novou funkcionalitu psát unit testy.
- Pro změny, které mohou rozbít existující chování (serializace XML/CDATA, merge, zálohy, řazení, detekce akordů, správa playlistů), přidávat **regresní testy**.
