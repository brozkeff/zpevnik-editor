# 0005 Synchronizace s WSA přes ADB

- **Stav:** Přijato
- **Datum:** 2026-12-26

## Kontext

Pro ověření upravené nebo sloučené databáze v originální aplikaci Zpěvník+ (`eu.karelhovorka.zpevnik.plus`) spuštěné ve Windows Subsystem for Android (WSA) se osvědčil přenos přes `adb push` / `adb pull` do cesty `/sdcard/Android/data/<package>/files/export.zpk.xml` (viz lokální skripty v `exporty/skripty/`).

## Rozhodnutí

- Přidat modul `adb_sync.py` (pouze stdlib `subprocess`, bez `shell=True`) s automatickým hledáním `adb.exe` (v `PATH`, WinGet, Android SDK).
- Přidat záložku **WSA / ADB** do GUI pro připojení (`127.0.0.1:58526`), volbu balíčku (`eu.karelhovorka.zpevnik.plus` / `eu.karelhovorka.zpevnik`), nahrání aktuální DB nebo vybraného souboru a stažení nového XML.
- Stažené i nahrané snapshoty ukládat do `exporty/YYYY-MM-DD/` s časovým razítkem a registrovat do `manifest.json`.

## Důsledky

- Rychlý cyklus úprava → nahrání do WSA → test v originální aplikaci bez ručního kopírování skriptů.
- Jádro `AdbClient` je testovatelné bez běžícího emulátoru díky injektovatelnému `runner`.
