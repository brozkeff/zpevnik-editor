# 0004 Zálohování a verzování XML v exporty

- **Stav:** Přijato
- **Datum:** 2026-12-26

## Kontext

Exporty z aplikace obsahují osobní sbírku písní a playlistů, jsou velké (~2,7 MB) a mají být mimo git (`exporty/` je v `.gitignore`). Současně je nutné mít před každou úpravou či sloučením obnovitelnou historii verzí.

## Rozhodnutí

- Všechny exporty i automatické/ruční zálohy se ukládají do **`exporty/YYYY-MM-DD/`** (jedna složka pro den).
- Soubory záloh nesou časové razítko a důvod v názvu: `<zaklad>_YYYY-MM-DD_HH-MM-SS_<duvod>.zpk.xml`.
- Vedle záloh se v kořeni `exporty/` udržuje lehký `manifest.json` se SHA-256 otiskem, počty písní/playlistů, zdrojem a poznámkou uživatele.
- Při shodném SHA-256 se nevytváří zbytečný duplicitní snapshot.

## Důsledky

- Všechna uživatelská data a jejich verze jsou soustředěná na jednom místě (`exporty/`) a zůstávají mimo git.
- Uživatel snadno dohledá den i přesný čas verze přímo v Průzkumníku i v záložce Zálohy v GUI.
