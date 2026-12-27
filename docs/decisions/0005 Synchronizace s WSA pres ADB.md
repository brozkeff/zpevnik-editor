---
status: Accepted
date: 2026-12-26
---

# 0005 Přenos exportů přes ADB

## Kontext a problém

Upravené XML potřebujeme ověřit v původní aplikaci. Při práci s Windows Subsystem for Android (WSA) se osvědčily příkazy `adb push` a `adb pull`.

## Zvažované možnosti

1. Ponechat přenos v ručně spouštěných skriptech.
2. Volat ADB z editoru.

## Rozhodnutí

Modul `adb_sync.py` spouští ADB přes `subprocess` bez shellu. Ve Windows hledá `adb.exe` v PATH, ve WinGet a v Android SDK. Karta WSA / ADB nabízí adresu `127.0.0.1:58526` a balíčky `eu.karelhovorka.zpevnik.plus` a `eu.karelhovorka.zpevnik`. Přenos používá cestu `/sdcard/Android/data/<balíček>/files/export.zpk.xml`.

## Důsledky

Uživatel může odeslat otevřenou databázi nebo soubor. Stažené exporty a snímky odesílané databáze evidujeme podle [ADR 0004](<0004 Zalohovani a verzovani XML v exporty.md>). Při testování můžeme spouštění příkazů nahradit.
