---
status: "Superseded: by 0010 Jednotná verze Pythonu.md"
date: 2026-12-27
---

# 0006 Python a Tk na různých systémech

## Kontext a problém

Na testovaném Linuxu vidí Tk z Pythonu 3.15 dodaného přes uv jen starší písma X11. Systémový Python 3.10 s Tk nabízí i vyhlazená písma přes Xft. Samotná změna názvu písma v aplikaci nestačí.

## Zvažované možnosti

1. Vyžadovat všude Python 3.15 podle původního ADR 0001.
2. Povolit Python od 3.10 a na Linuxu přednostně použít systémový Tk.

## Rozhodnutí

Zachováme Tkinter a uv. Pokud uživatel neurčil `UV_PYTHON`, linuxové skripty zkusí `/usr/bin/python3` s Tkinterem. Jinak výběr ponechají na uv. Grafické rozhraní vybírá dostupná písma a odvozuje výšku řádků z jejich rozměrů.

## Důsledky

Na jednotlivých systémech používáme různá virtuální prostředí. Testujeme i nejnižší podporovanou verzi Pythonu. Na macOS zatím počítáme se spuštěním ze zdrojů.
