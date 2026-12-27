---
status: "Superseded: by 0006 Python a Tk na různých systémech.md"
date: 2026-12-26
---

# 0001 Python a desktopové rozhraní

## Kontext a problém

Pro úpravy exportů ve Windows potřebujeme lokální nástroj. Uživatel má aplikaci spustit bez ruční instalace knihoven pro grafické rozhraní.

## Zvažované možnosti

1. Použít Tkinter ze standardní knihovny.
2. Přidat externí grafickou knihovnu, například PySide.

## Rozhodnutí

Původní verze používá CPython 3.15 a Tkinter s ttk. Prostředí spravuje `uv`, ve Windows ho spouští `launcher.cmd`. Pro testy používáme pytest a pro kontrolu kódu Ruff.

## Důsledky

Jádro aplikace lze testovat bez grafického prostředí. Vzhled a dostupná písma závisí na sestavení Tk. Požadavky na Python od verze 0.4.0 upravuje [ADR 0006](<0006 Python a Tk na různých systémech.md>).
