# Vydávání Editoru Zpěvník

## Příprava 1.0.0

Během přípravy přidávejte změny do sekce `Unreleased` v changelogu. Před
každým kandidátem nastavte stejnou verzi v `pyproject.toml` a
`src/zpevnik_editor/__init__.py` a spusťte `uv lock`. Název okna, dialog
O aplikaci, web i názvy ZIPů pak vycházejí z těchto údajů. Ve značce
`v1.0.0-rc.1` je verze ve formátu SemVer. V `uv.lock` ji uv zapíše jako
`1.0.0rc1`.

Nejdřív si otevřete [místní náhled webu](../README.md#náhled-webu).
Po jeho schválení a schválení zveřejnění nastavte v repozitáři jako zdroj
GitHub Pages možnost **GitHub Actions**. Ověřte soukromé hlášení zranitelností
v nastavení **Security** a nastavte popis repozitáře podle `pyproject.toml`.
Před první značkou spusťte ručně workflow **Release** s volbou **audit**.
Sestaví a zkontroluje všechny tři balíčky a uloží je jako artefakty běhu.

Po ověření kandidátů nastavte verzi `1.0.0`, aktualizujte lock a přesuňte
hotové položky ze sekcí kandidátů a ze sekce `Unreleased` do datované sekce
`1.0.0`. Značka `v1.0.0` spustí
produkční vydání. Po zveřejnění vydání nebo kandidáta GitHub Pages nasadí web
a příručku přímo z jeho značky. Stránka kandidáta odkazuje na jeho vlastní ZIPy.
Při ručním nasazení zadejte značku kandidáta do pole `pages_tag`. Prázdné pole
vybere nejnovější produkční vydání.

## Kontrola závislostí

Vydáváme Windows x64, Linux x86_64 a macOS arm64. Linuxový balíček stavíme na Ubuntu
22.04. Runner zůstane na této verzi do konce její podpory. Sestavení potřebuje kompilátor C a vývojové balíčky `tcl-dev` a
`tk-dev`. Rozšíření Tkinter pro Python 3.15 se při sestavení propojí
s Tcl/Tk 8.6. Systém dodává glibc a grafické knihovny včetně Xft a fontconfig.
GitHub Actions ověřují spuštění a načtení Xft z jednoho ZIPu na Ubuntu
22.04, 24.04, 26.04 a Debianu 12 a 13 bez instalace Pythonu nebo uv.
ADB si uživatel instaluje zvlášť.

Windows používají systémovou knihovnu Universal CRT a [Microsoft Visual C++
Redistributable v14 (x64)](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-170).
Tyto knihovny dodává Microsoft. Kontrola spouští rozbalený editor s cestou
k systémovým adresářům Windows, odkud se runtime načte.
Soupis součástí Windows vychází z vydání Python Build Standalone
`20261201` pro CPython 3.15.2. Při změně sestavení ověřte znovu původ
souborů, jejich otisky a licenční texty.

Distribuce pro Apple Silicon se sestavuje na runneru `macos-26`. PyInstaller
používá Python 3.15.2 spravovaný přes uv a přibaluje Tcl/Tk. Kontrola ověří
místní podpis aplikace (ad hoc) a její spuštění z rozbaleného ZIPu. Kandidát
1.0.0-rc.2 prošel i ručním ověřením spuštění ze zdrojů a z aplikace na
skutečném Macu s Apple Silicon.

Při sestavení se nejprve vytvoří obsah ZIPu. Kontrola třídí položky z
PyInstalleru, kopíruje licenční texty do `third-party/` a zastaví vydání,
pokud najde nepřiřazenou položku. Linux přebírá oznámení z balíčků Ubuntu.
Oficiální texty pro Tcl a Tk 9.0.4 jsou
převzaté ze zdrojových revizí
[Tcl](https://github.com/tcltk/tcl/blob/b68a376288c31fda7ec6b0ff8c41d33e39be095f/license.terms)
a [Tk](https://github.com/tcltk/tk/blob/584f8fcf62c320d7c341e77171188cb4d79c3725/license.terms).
Vlastní ikony generuje `scripts/generate_assets.py`. Snímek na webu
a v README má zakrytý text písně a oříznutý titulek s místní cestou.

U nové nativní knihovny nejprve určete přesnou verzi a zdroj, ověřte
podmínky redistribuce a přidejte příslušné licenční texty. Výsledek ruční
kontroly lze zaznamenat do `scripts/release_data/<platforma>.toml` v
tabulce `components.<id>`. Vyplňte `name`, `version`, `supplier`,
`license` (výraz SPDX), `url`, seznam `notices` (cesty relativní k
`scripts/release_data/`) a tabulku `members` (název položky v inventáři
PyInstalleru a SHA-256 zdrojového souboru). Pokud licence vyžaduje nabídku
zdrojů nebo další podmínky, splňte je před přidáním záznamu. Knihovnu s
neřešitelnými podmínkami odeberte z balíčku nebo ji nahraďte.

Po sestavení ZIPu vznikne samostatný soupis `*.spdx.json` ve formátu SPDX
3.0.1. Schéma pochází z [oficiálního zdroje SPDX](https://spdx.org/schema/3.0.1/spdx-json-schema.json).
Soupis obsahuje SHA-256 ZIPu a přibalené komponenty. Jde o podklad pro
evidenci součástí podle nařízení CRA.

## Ověření podpisu

Z vydání stáhněte ZIP nebo soupis SPDX a soubor stejného jména s příponou
`.sigstore.json`. K ověření použijte Cosign a hodnotu `TAG` odpovídající
značce příslušného vydání.

```sh
cosign verify-blob --bundle "$FILE.sigstore.json" \
  --certificate-identity "https://github.com/brozkeff/zpevnik-editor/.github/workflows/release.yml@refs/tags/$TAG" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  "$FILE"
```
