---
status: Accepted
date: 2026-12-27
---

# 0007 Rozpracovaná píseň a historie dokumentu

## Kontext a problém

Překreslení seznamu mohlo přepsat rozepsaný text. Historie databáze o změně ve formuláři dosud nevěděla.

## Zvažované možnosti

1. Zapisovat do historie každý stisk klávesy.
2. Sledovat formulář odděleně a použít úpravu jako jeden krok.

## Rozhodnutí

Porovnáváme pole a text s hodnotami při načtení. Přechod jinam vyžaduje rozhodnutí uživatele. Uložení zahrne i rozepsanou píseň. Objekt `Document` spravuje databázi, historii a zápis se zálohou podle [ADR 0004](<0004 Zalohovani a verzovani XML v exporty.md>).

## Důsledky

Neplatná data zastaví přechod. Historie označí dokument za uložený až po úspěšném zápisu. Vrácení úpravy po volbě Uložit jako zachová novou cílovou cestu.
