---
status: Accepted
date: 2026-12-27
---

# 0011 Linuxový balíček a vyhlazování písma

## Kontext a problém

Tk dodávaný s Pythonem 3.15 přes uv na testovaném Linuxu používá starší
vykreslování X11. Změna písma ve stylu ttk nepřidá podporu vyhlazování.
Distribuční ZIP má fungovat bez instalace Pythonu, uv nebo Tk.

## Zvažované možnosti

1. Použít Tk dodaný s Pythonem od uv a ponechat dostupné fonty na tomto sestavení.
2. Sestavit rozšíření Tkinter ke stejnému CPythonu 3.15 s Tcl/Tk, které podporuje Xft.

## Rozhodnutí

Vydání nadále používá CPython 3.15 spravovaný přes uv podle
[ADR 0010](<0010 Jednotná verze Pythonu.md>). Na Ubuntu 22.04 při sestavení
zkompilujeme rozšíření Tkinter proti systémovému Tcl/Tk 8.6 s Xft. Do
ZIPu přidáme Python, rozšíření, Tcl/Tk a jejich licenční oznámení.
X11 nebo XWayland, Xft, fontconfig a písma dodává grafické prostředí cílového
systému.

## Důsledky

Uživatel může ZIP rozbalit a spustit přímo. Sestavovací prostředí potřebuje
hlavičky Tcl/Tk a kompilátor. Přenositelnost ověřujeme spuštěním stejného
balíčku na Ubuntu a Debianu bez Pythonu nebo uv.
