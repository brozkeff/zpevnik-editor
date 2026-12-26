# 0002 Serializace XML a zachování CDATA

- **Stav:** Přijato
- **Datum:** 2026-12-26

## Kontext

Originální exporty `export.zpk.xml` používají namespace `http://zpevnik.net/InetSongDb.xsd`, všechny hodnoty elementů obalené v `<![CDATA[...]]>`, konkrétní pořadí tagů (`ID`, `lang`, `songtext`, `author`, `authorId`, `groupname`, `title`, volitelně `youtube`, `step`) a atributy `<playlist_song id='...' source_type='...' />` v apostrofech. Standardní `xml.etree.ElementTree.write()` neumí zapisovat sekce CDATA.

## Rozhodnutí

- Pro čtení použít standardní `xml.etree.ElementTree`.
- Pro zápis použít vlastní lehký serializér v `xml_io.py`, který:
  - zapisuje přesnou XML deklaraci a namespace z aplikace,
  - balí hodnoty do `<![CDATA[...]]>` (s bezpečným rozdělením případného `]]>`),
  - zachovává pořadí standardních i neznámých budoucích tagů,
  - neupravuje bílé znaky uvnitř `songtext` (kvůli zarovnání akordů nad textem),
  - zapisuje atomicky přes dočasný soubor a `os.replace()`.

## Důsledky

- Není potřeba přidávat `lxml` jako runtime závislost.
- Výstup je co nejbližší originálnímu exportu Android aplikace a bezpečný i pro případné budoucí XML tagy.
