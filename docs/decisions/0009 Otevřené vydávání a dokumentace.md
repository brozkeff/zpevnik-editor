---
status: Accepted
date: 2026-12-27
---

# 0009 Otevřené vydávání a dokumentace

## Kontext a problém

Projekt má být veřejně dostupný a jeho vydání snadno ověřitelná. Uživatelé potřebují instalační balíčky a odpovídající dokumentaci; správci potřebují před zveřejněním zkontrolovat jejich obsah i licence závislostí.

## Zvažované možnosti

1. Vydávat balíčky a dokumentaci ručně bez jednotného ověření.
2. Zveřejnit zdrojový kód pod EUPL-1.2 a sestavování, kontrolu licencí a publikaci připravit v automatizovaném procesu.

## Rozhodnutí

Zdrojový kód zveřejníme pod licencí EUPL-1.2. Distribuce sestavujeme pro Windows x64 a Linux x86_64 pomocí GitHub Actions spouštěných značkami vydání; použité akce připínáme úplným SHA commitu. Součástí kontroly vydání je audit licencí se SPDX a Sigstore.

Linuxový balíček stavíme záměrně na runneru `ubuntu-22.04`. Na novější
Ubuntu přejdeme po konci podpory Ubuntu 22.04. Novější Ubuntu a Debian
používáme k ověření hotového ZIPu bez instalace Pythonu nebo uv.

Dokumentaci zveřejníme na GitHub Pages. Lokální náhled a zveřejněná podoba používají společný generátor. Produkční odkazy vedou na zveřejněné stránky a příručka pro vydání odpovídá jeho značce.

Změny, balíčky a dokumentaci nejprve zkontrolujeme lokálně. Před vydáním `v1.0.0` připravíme kandidáta na vydání (RC) a ověříme jej před finální značkou.

## Důsledky

Veřejný repozitář a distribuce musí obsahovat příslušné licenční informace. Připnuté akce vyžadují průběžnou údržbu a audit závislostí je součástí procesu vydání. Společný generátor omezuje rozdíly mezi náhledem a publikovanou dokumentací, ale produkční odkazy a příručku ke značce je třeba ověřit při vydání.
