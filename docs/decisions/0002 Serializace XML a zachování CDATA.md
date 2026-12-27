---
status: Accepted
date: 2026-12-26
---

# 0002 Serializace XML a zachování CDATA

## Kontext a problém

Export používá jmenný prostor `http://zpevnik.net/InetSongDb.xsd`. Zápis přes `ElementTree.write()` neumožňuje přímo vytvářet sekce CDATA. Mezery v textu určují polohu akordů.

## Zvažované možnosti

1. Přidat knihovnu lxml.
2. Číst pomocí ElementTree a zápis přizpůsobit formátu exportu.

## Rozhodnutí

Modul `xml_io.py` čte XML pomocí ElementTree. Vlastní serializér zapisuje deklaraci, jmenný prostor a pole v pořadí `ID`, `lang`, `songtext`, `author`, `authorId`, `groupname`, `title`, případně `youtube` a `step`. Zachovává i další pole. Hodnoty balí do CDATA a výskyt `]]>` rozdělí mezi dvě sekce. Atributy odkazu `playlist_song` uzavírá do apostrofů.

## Důsledky

Zarovnání akordů zůstane zachované. Soubor nahradíme přes `os.replace()` až po dokončení zápisu do dočasného souboru. Kompatibilitu vlastního zápisu ověřují testy opakovaného načtení.
