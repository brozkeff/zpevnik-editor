# AGENTS.md — Pravidla práce na projektu

Tento soubor definuje závazná pravidla pro vývoj a údržbu projektu **Editor Zpěvník / Zpěvník+**.

## Prostředí a architektura

- Projekt používá `uv` a CPython 3.10 nebo novější. Ověřujte i kompatibilitu s Pythonem 3.15.
- GUI používá Tkinter a ttk. Styly patří do `gui/theme.py`, práci se souborem a historií řídí `Document`. Při změně výběru chraňte rozepsanou píseň. Uložení musí zahrnout i formulář.
- Windows používá `launcher.cmd`. Linux a macOS používají `launcher.sh` se společným nastavením v `scripts/unix_env.sh`. macOS čeká na ověření na skutečném Macu s Apple Silicon. Balíčky vytváříme jen pro Windows a Linux.
- Jádro používá standardní knihovnu. Vývojové závislosti zahrnují pytest, Ruff a Python-Markdown. PyInstaller spouštíme přes `uv run --with pyinstaller`.
- Text nápovědy upravujte v `docs/user/README.md`. Při změnách GUI aktualizujte snímky s ukázkovými daty. Nápovědu generuje `guide.py` při sestavení i při otevření ze zdrojů. Vygenerované HTML nepatří do Gitu.
- Ikony jsou hotové podklady. Sestavovací skripty nesmějí spouštět `scripts/generate_assets.py`.

## Verzování, dokumentace a ADR

- **Changelog:** `CHANGELOG.md` ve formátu [Keep a Changelog](https://keepachangelog.com/cs/1.1.0/).
- **Verze:** [SemVer](https://semver.org/lang/cs/) (udržovat konzistentně v `pyproject.toml` i `src/zpevnik_editor/__init__.py`).
- Každou další opravu po sestavení vydání vydejte s novým číslem opravné verze. Aktualizujte i `uv.lock` a changelog. Předchozí distribuční ZIP nepřepisujte.
- **ADR:** zásadní architektonická a produktová rozhodnutí zaznamenávat jako krátký záznam (MADR styl) do `docs/decisions/`.

- U ADR zachovejte české nadpisy a metadata `status` a `date`. Strukturu ověřte příkazem `mdschema check "docs/decisions/*.md" --schema docs/decisions/.mdschema`.

## Git a commity

- Každou změnu v rozumném uceleném balíčku postupně **lokálně commitovat** do gitu (nepushovat bez výslovné žádosti).
- Commit messages psát podle **Conventional Commits** (např. `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).
- Soubory s uživatelskými daty a binárkami (`apk/`, `exporty/`, `*.zpk.xml`) zůstávají mimo git (`.gitignore`).

## Testování a kvalita

- Po každé změně pouštět `uv run ruff check src tests` a `uv run pytest -v`. Bez obrazovky použijte `xvfb-run -a uv run pytest -v`. Typy ověřte přes `ty check src`.
- Pro novou funkcionalitu psát unit testy.
- Pro změny, které mohou rozbít existující chování (serializace XML/CDATA, merge, zálohy, řazení, detekce akordů, správa playlistů), přidávat **regresní testy**.
