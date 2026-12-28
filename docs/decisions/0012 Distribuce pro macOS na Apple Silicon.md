---
status: Accepted
date: 2026-12-28
---

# 0012 Distribuce pro macOS na Apple Silicon

## Kontext a problém

Spuštění ze zdrojů vyžaduje Python s Tk. Distribuční balíček má fungovat
na Macu s Apple Silicon i bez instalace Pythonu a uv.

## Zvažované možnosti

1. Nabízet spuštění ze zdrojů přes uv.
2. Vydávat ZIP s nativním balíčkem aplikace z PyInstalleru.

## Rozhodnutí

Vydáváme ZIP pro arm64 s aplikací, příručkou, licencemi a samostatným
soupisem SPDX. PyInstaller přibalí CPython a Tcl/Tk z distribuce uv.
Stejný skript používáme místně i v GitHub Actions na runneru macos-26.

## Důsledky

Uživatel spouští aplikaci z Finderu. Zálohy se ukládají do uživatelské
složky Application Support. Při prvním spuštění může Gatekeeper vyžadovat
výjimku pro tuto aplikaci, protože sestavení má podpis ad hoc.
