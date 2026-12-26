# 0003 Identita písní a strategie merge

- **Stav:** Přijato
- **Datum:** 2026-12-26

## Kontext

Analýza reálných exportů (`2026-11-14`, `2026-12-26`) ukázala, že samotné `ID` písně není unikátní (např. `555`, `hodinovy-hotel`, `vecer-krupavych-srdicek` existují pod různými zdroji `groupname`). Naopak kompozitní dvojice `(source_type, ID)` je unikátní a přesně odpovídá všem referencím v `<playlist_song>`. Navíc `authorId` není číselné – obsahuje slugy, hashe i `?`.

## Rozhodnutí

- Přirozený klíč písně je **`SongKey(source_type, song_id)`**, kde `source_type = groupname.strip("[]")`.
- Merge dvou exportů (A, B) funguje ve 3 úrovních:
  1. shoda klíče `(source_type, ID)` – identický záznam se sloučí automaticky, rozdílný jde do řešení konfliktů,
  2. podobnostní shoda (normalizovaný název + interpret / podobnost textu) – pouze návrh kandidáta, nikdy automatické smazání,
  3. unikátní záznamy z A nebo B – zahrnuty do výstupu (s možností vyloučení).
- Při sloučení duplicitních písní se automaticky přemapují reference v playlistech.
- Výstup merge se ukládá vždy do **nového XML souboru**.

## Důsledky

- Nedochází k tiché ztrátě různých verzí stejné písně ani ke vzniku mrtvých referencí v playlistech.
- Vstupní exporty A i B zůstávají vždy nedotčené.
