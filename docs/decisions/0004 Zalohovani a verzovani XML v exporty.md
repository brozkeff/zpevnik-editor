---
status: Accepted
date: 2026-12-26
---

# 0004 Historie exportů a záloh

## Kontext a problém

Osobní sbírky písní a playlistů nepatří do repozitáře. Uživatel potřebuje dohledat stav před přepsáním souboru i výsledek sloučení.

## Zvažované možnosti

1. Ponechat jedinou záložní kopii.
2. Ukládat datované kopie s přehledem verzí.

## Rozhodnutí

Zálohy patří do `exporty/YYYY-MM-DD/`. Název `<základ>_YYYY-MM-DD_HH-MM-SS_<důvod>.zpk.xml` uvádí čas a důvod vzniku. V `exporty/manifest.json` evidujeme SHA-256, původ souboru, počty písní a playlistů a poznámku.

## Důsledky

Pokud už stejný obsah existuje, můžeme kopii vynechat. Při přesunu historie je třeba přenést i manifest. Celý adresář zůstává mimo Git.
