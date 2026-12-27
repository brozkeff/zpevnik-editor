# Web editoru

Místní náhled sestavíte z kořene projektu příkazem:

```sh
uv run --locked python site/build.py
```

Otevřete `build/site/index.html` v prohlížeči. Náhled použije verzi z `pyproject.toml` a dostupné ZIPy této verze z `release/` zkopíruje do `build/site/downloads/`. Chybějící balíčky označí jako nedostupné.
Přepínačem `--packages-dir <adresář>` můžete použít čerstvý lokální ZIP
z jiného adresáře. Linuxový sestavovací skript respektuje `ZPEVNIK_RELEASE_DIR`.

Pro sestavení webu k vydané značce předejte její název:

```sh
uv run --locked python site/build.py --version v1.0.0
```

Generátor vytváří obsah v `build/site/`, příručku sestaví ze stejného zdroje jako aplikace a připojí český text licence, ikonu a snímek obrazovky. Odkazy ke stažení předpokládají oba balíčky Windows a Linux u zadaného vydání.
Kandidáty jako `v1.0.0-rc.1` zobrazíte v místním náhledu. GitHub Pages používá
poslední produkční vydání.
