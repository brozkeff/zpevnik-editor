# Changelog

Formát vychází z [Keep a Changelog](https://keepachangelog.com/cs/1.1.0/) a projekt používá [SemVer](https://semver.org/lang/cs/).

## [Unreleased]

## [1.0.0-rc.2] - 2026-12-28

### Added

- Distribuční ZIP s aplikací pro macOS na Apple Silicon, soupisem SPDX a postupem prvního spuštění.

### Fixed

- Aplikace na macOS zapisuje zálohy do uživatelské složky Application Support.

## [1.0.0-rc.1] - 2026-12-27

### Added

- Místní náhled českého webu s příručkou, odkazy ke stažení a licencí EUPL 1.2.
- Sestavení vydání pro Windows a Linux přes GitHub Actions, soupis součástí SPDX a podpisy Sigstore.
- Oficiální české znění licence EUPL 1.2 a postup pro soukromé hlášení zranitelností.

### Changed

- Spuštění ze zdrojů, testy a sestavení používají Python 3.15.
- Linuxový balíček používá Tk s vyhlazováním písma přes Xft.
- Balíček pro Windows používá systémový Microsoft Visual C++ Redistributable (x64).
- Web odkazuje na obě aplikace v Google Play a ukazuje náhled editoru ve 32 barvách.

### Poznámka k vydání

- Soupis SPDX pro Windows uvádí u LibTomMath revizi, ze které přibalený soubor pochází. Přesné číslo verze se nepodařilo ověřit.

## [0.4.1] - 2026-12-27

### Fixed

- Okno Neuložené změny a výběr písní pro playlist převezmou ovládání až po zobrazení. Tlačítko Zavřít zůstane viditelné i v menším okně.
- V okně Neuložené změny lze porovnat rozepsanou píseň, jednotlivé kroky i stav databáze od posledního uložení.

## [0.4.0] - 2026-12-27

### Added

- Česká příručka se snímky obrazovky v nabídce Nápověda, pod klávesou F1 a v distribučním ZIP.
- Spouštění ze zdrojů na macOS přes `launcher.sh`. Ověření na Macu s Apple Silicon zatím čeká.

### Changed

- Všech šest karet používá společné styly, písma a posuvníky tabulek.
- Linux přednostně používá systémový Python s Tk kvůli vykreslování písma. Editor nyní podporuje Python od verze 3.10.
- Správu dokumentu a historie jsme oddělili od okna editoru. Oba seznamy pro výběr písní sdílejí řazení a nastavení sloupců.


### Fixed

- Při změně výběru editor chrání rozepsanou píseň. Uložení zahrne i změny ve formuláři. Filtrování a řazení už text nepřepíšou.
- Po volbě Uložit jako zůstane při pohybu historií cílem nový soubor.
- Změna vstupů pro sloučení zruší předchozí analýzu.
- Sestavení na Windows a Linuxu již nepřegenerovává uložené ikony.

## [0.3.1] - 2026-12-27

### Added

- Spouštěcí a sestavovací skript pro Linux.
- Martin Malec mezi autory projektu.

### Fixed

- Otevření složky záloh v Linuxu a výběr programu ADB.

## [0.3.0] - 2026-12-26

### Added

- Historie neuložených změn (`history.py`) s tlačítky **Zpět (Undo)** a **Vpřed (Redo)** v horní liště a dynamickými tooltipy zobrazujícími přesný popis vracené/obnovované změny.
- Klikatelný indikátor **Neuložené změny** ve stavové liště dole otevírající dialog se seznamem všech neuložených změn v pořadí od posledního uložení.
- Originální ikona aplikace (`app_icon.ico` / `app_icon.png`) a sada 16×16 UI ikon na tlačítkách (generované skriptem `scripts/generate_assets.py` bez externích závislostí).
- Výraznější stylování a větší rozestupy záložek (`TNotebook.Tab`).
- Podpora pro PyInstaller `--onefile` (`paths.py`): assety se čtou z `_MEIPASS`, uživatelská složka `exporty/` zůstává mimo dočasný kontejner vedle spustitelného `.exe`.
- Build skript `scripts/build_exe.ps1` pro zkompilování `ZpevnikEditor.exe` do `dist/` a zabalení do distribučního ZIP archivu v `release/` (včetně `LICENSE`, `README.md` a `CHANGELOG.md`).
- Licence **EUPL-1.2** (`LICENSE`, `pyproject.toml`).

### Changed

- Záložka **Sloučit (A + B)** již automaticky nepředvyplňuje žádné XML soubory do polí Export A / Export B.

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
