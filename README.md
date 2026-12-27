# Editor Zpěvník / Zpěvník+

Desktopový nástroj (Python 3.15+, `uv`, `tkinter`) pro úpravu, validaci, zálohování, deduplikaci a merge XML databází písní a playlistů z aplikací **Zpěvník** a **Zpěvník+** od Karla Hovorky.

Autoři: Josef Malec a Martin Malec ([@brozkeff](https://github.com/brozkeff)).

## Spuštění

Na Windows spusťte [`launcher.cmd`](launcher.cmd), na Linuxu `./launcher.sh`. Na obou systémech je potřeba `uv` a Python s podporou Tkinteru. Na Linuxu je navíc potřeba grafické prostředí. Veškeré soubory i volby se zadávají graficky v okně aplikace.

Ručně z terminálu:

```powershell
$env:PYTHONPATH = "src"
uv run python -m zpevnik_editor
```

Na Linuxu musí být pro synchronizaci Android zařízení dostupný `adb` v PATH nebo jej vyberte v aplikaci. WSA je prostředí Windows. Otevření složky záloh používá `xdg-open`.

## Sestavení

Na Windows použijte `scripts/build_exe.ps1`. Na Linuxu spusťte `./scripts/build_linux.sh`; skript vytvoří spustitelný soubor v `dist/` a ZIP s dokumentací v `release/`. PyInstaller sestavuje balíček pro systém a architekturu, na kterých běží.

## Hlavní funkce

- Editace písní (metadata, `step`, `youtube`, text v monospace písmu) a správa playlistů.
- Validace XML struktury, kompozitních klíčů `(source_type, ID)` a referencí v playlistech.
- Deduplikace a merge exportů ze 2 zařízení do nového XML (vč. přemapování playlistů).
- Lokální zálohy a verze ukládané do `exporty/YYYY-MM-DD/` s časovým razítkem v názvu.
- Nahrání a stažení `export.zpk.xml` do/z WSA emulátoru (Zpěvník / Zpěvník+) přes ADB.

## Struktura

- `src/zpevnik_editor/` – jádro (`models`, `xml_io`, `validator`, `backups`, `dedup`, `merge`, `adb_sync`) a `gui/`.
- `tests/` – unit testy (`uv run pytest`).
- `docs/decisions/` – architektonická rozhodnutí (ADR, zjednodušený MADR).
- `apk/`, `exporty/` – lokální APK a exporty/zálohy XML (**mimo git**).
