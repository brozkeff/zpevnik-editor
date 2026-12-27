---
status: Accepted
date: 2026-12-26
---

# 0003 Identita písní při slučování

## Kontext a problém

V exportech z 14. listopadu a 26. prosince 2026 se například ID `555` vyskytuje u více zdrojů. Playlist ukládá u každého odkazu také zdroj. Pole `authorId` může obsahovat i text nebo otazník.

## Zvažované možnosti

1. Porovnávat písně jen podle ID.
2. Použít stejnou dvojici údajů jako playlist.

## Rozhodnutí

Klíčem je `SongKey(source_type, song_id)`. Zdroj získáme z `groupname` bez hranatých závorek. Shodné záznamy se stejným klíčem spojíme. Pokud se liší, rozhodne uživatel. Podobnost názvu, interpreta či textu slouží jen k návrhu duplicit. Samostatné záznamy lze z výsledku vyloučit.

## Důsledky

Při spojení duplicit upravíme odkazy v playlistech. Výsledek zapíšeme do nového XML podle [ADR 0002](<0002 Serializace XML a zachování CDATA.md>). Oba vstupy zůstanou beze změny.
