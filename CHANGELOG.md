# Changelog

Formát vychází z [Keep a Changelog](https://keepachangelog.com/cs/1.1.0/) a projekt používá [SemVer](https://semver.org/lang/cs/).

## [Unreleased]

## [0.2.0] - 2026-12-26

### Added

- České abecední řazení (collation, `sorting.py`) v seznamu písní i v dialogu **Přidat píseň do playlistu** — kliknutí na záhlaví sloupce přepíná vzestupně / sestupně s šipkou (`▲`/`▼`).
- Kontextové menu pravého tlačítka na záhlaví sloupců pro zrušení řazení (návrat do původního pořadí) a skrytí/zobrazení jednotlivých sloupců.
- Barevné zvýraznění akordů v editoru textu písně (`chords.py`): samostatné řádky s akordy bez textu, samostatné řádky s akordy v hranatých závorkách i inline akordy v textu (`[Emi]`, `[A]`, `[H7]`…).
- Drag & drop přetahování písní pro změnu pořadí v záložce **Playlisty** (doplňuje tlačítka Nahoru/Dolů).
- Kontextové menu pravého tlačítka na záhlaví sloupce v playlistu pro hromadné přerovnání celého playlistu podle zvoleného sloupce s explicitním potvrzením uživatelem (běžné kliknutí na záhlaví playlist neřadí).
- Počítadlo neuložených změn ve stavové liště dole a indikátor `*` u názvu souboru v záhlaví okna i horní liště.
- `AGENTS.md` s pravidly vývoje, verzování, testování a commitování.

### Changed

- Při spuštění aplikace se již automaticky neotvírá poslední XML soubor, ale zobrazí se dialog pro výběr souboru.

## [0.1.0] - 2026-12-26

### Added

- Základní struktura `uv` projektu pro Python 3.15+ s nulovými runtime závislostmi a launcherem `launcher.cmd`.
- Datový model (`Song`, `Playlist`, `SongKey`, `Database`) a CDATA-preserving XML parser/serializér kompatibilní s `http://zpevnik.net/InetSongDb.xsd`.
- Validátor databáze (chyby, varování, info) včetně kontroly referencí v playlistech a neznámých tagů.
- Verzování a zálohování XML do `exporty/YYYY-MM-DD/` s časovým razítkem, SHA-256 deduplikací, indexem `manifest.json` a atomickým zápisem.
- Deduplikace a 3úrovňový merge exportů ze 2 zařízení včetně řešení konfliktů a přemapování playlistů.
- `tkinter`/`ttk` GUI se záložkami: Písně, Playlisty, Validace, Sloučit (A + B), Zálohy, WSA / ADB.
- Modul `adb_sync.py` a záložka **WSA / ADB** pro `adb push` / `adb pull` souboru `export.zpk.xml` do/z WSA emulátoru (`eu.karelhovorka.zpevnik.plus` i `eu.karelhovorka.zpevnik`).
- Úvodní ADR záznamy v `docs/decisions/` a sada unit testů (`pytest`).
