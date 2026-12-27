---
status: Accepted
date: 2026-12-27
---

# 0008 Offline příručka

## Kontext a problém

Uživatel potřebuje stejný návod v repozitáři i v aplikaci bez přístupu k internetu. Dočasný adresář PyInstalleru po zavření aplikace zmizí.

## Zvažované možnosti

1. Udržovat text v okně Tk zvlášť.
2. Sestavit samostatné HTML ze stejného Markdownu.

## Rozhodnutí

Při sestavení obou distribucí převedeme `docs/user/README.md` pomocí Python-Markdown a vložíme CSS i obrázky do HTML. Výsledek přibalíme do programu a do ZIP. Při spuštění ze zdrojů vytvoříme HTML při každém otevření nápovědy.

## Důsledky

Hotový program nepotřebuje knihovnu Markdown. Před otevřením v prohlížeči uloží příručku do uživatelské mezipaměti. Chybějící obrázek zastaví sestavení.
