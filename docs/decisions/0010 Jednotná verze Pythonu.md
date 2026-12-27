---
status: Accepted
date: 2026-12-27
---

# 0010 Jednotná verze Pythonu

## Kontext a problém

[ADR 0006](<0006 Python a Tk na různých systémech.md>) povoluje různé verze Pythonu a upřednostňuje systémový Python na Linuxu kvůli vykreslování písem v Tk. Odlišná prostředí však zvyšují nároky na testování a mohou vést k rozdílům mezi spuštěním ze zdrojů a vydáním.

## Zvažované možnosti

1. Ponechat podporu Pythonu od 3.10 a výběr systémového Pythonu na Linuxu.
2. Používat jednotně CPython 3.15 ve vývoji, CI i při sestavování vydání.

## Rozhodnutí

Projekt používá CPython 3.15. Stejnou verzi používají vývojové prostředí, CI a sestavení vydání. Toto rozhodnutí nahrazuje politiku výběru a podpory verzí Pythonu v ADR 0006; zachovává Tkinter a ttk.

## Důsledky

Prostředí a testy odpovídají vydání a není třeba podporovat starší verze Pythonu. Vzhled a dostupnost písem nadále závisejí na sestavení Tk a jednotlivých systémech; macOS čeká na ověření na skutečném Macu s Apple Silicon.
