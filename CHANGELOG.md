# Changelog

Formát vychází z [Keep a Changelog](https://keepachangelog.com/cs/1.1.0/) a projekt používá [SemVer](https://semver.org/lang/cs/).

## [Unreleased]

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
