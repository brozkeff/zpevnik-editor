# Editor Zpěvník / Zpěvník+

V editoru můžete upravit písně a playlisty ze Zpěvníku a Zpěvníku+ od Karla Hovorky. Otevře XML z telefonu, zkontroluje odkazy v playlistech a pomůže sloučit exporty ze dvou zařízení. Před přepsáním existujícího XML vytvoří zálohu.

**[Web projektu a česká příručka](https://brozkeff.github.io/zpevnik-editor/)** ·
**[Stáhnout nejnovější vydání](https://github.com/brozkeff/zpevnik-editor/releases/latest)**

![Editor Zpěvník se seznamem písní a formulářem pro úpravy](docs/screenshot.png)

Editor vyvíjejí Martin Malec, Josef Malec a přispěvatelé. Jde o neoficiální
projekt poskytovaný bez záruky, nezávislý na [aplikacích Karla Hovorky](https://karel-hovorka.eu/zpevnik/).

## První spuštění

Rozbalte celý ZIP do složky, kam můžete zapisovat. Ve Windows spusťte `ZpevnikEditor.exe`, na Linuxu `./ZpevnikEditor`. Pokud při rozbalení zmizelo oprávnění ke spuštění, obnovte ho příkazem `chmod +x ZpevnikEditor`. Vedle programu ve Windows a Linuxu vznikne složka `exporty` se zálohami.

Na Macu s Apple Silicon rozbalte ZIP ve Finderu a otevřete `ZpevnikEditor.app`.
Na skutečném Macu s Apple Silicon jsme ověřili spuštění balíčku i spuštění
ze zdrojů přes `launcher.sh`. Zálohy najdete v `~/Library/Application Support/ZpevnikEditor/exporty`.
Aplikace má místní podpis (ad hoc) a Apple ji nenotarizoval. Pokud macOS
zablokuje první spuštění, ověřte původ staženého ZIPu a v **Nastavení systému
→ Soukromí a zabezpečení** použijte **Přesto otevřít**. Podrobnosti uvádí
[podpora Apple](https://support.apple.com/cs-cz/102445).

Windows potřebují [Microsoft Visual C++ Redistributable v14 (x64)](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-170). Pokud ho už máte, stačí rozbalit ZIP.

Otevřete export z telefonu. První upravenou verzi uložte přes **Uložit jako** pod novým názvem. **Použít změny** upraví píseň v paměti. **Uložit** zapíše do XML celý zpěvník včetně rozepsané písně.

[Česká příručka se snímky obrazovky](docs/user/README.md) je v programu dostupná přes **Nápověda → Uživatelská příručka** nebo F1. V ZIP ji najdete také jako `prirucka.html`. Funguje bez internetu.

## Spuštění ze zdrojů

Potřebujete [uv](https://docs.astral.sh/uv/), Python 3.15 s Tkinterem a grafické prostředí. Při prvním spuštění uv připraví prostředí projektu.

| Systém | Spuštění | Poznámka |
| --- | --- | --- |
| Windows | `launcher.cmd` | Spusťte z Průzkumníku nebo terminálu. |
| Linux | `./launcher.sh` | Pokud systém nabízí Python 3.15 s Tk, skript ho upřednostní. |
| macOS | `./launcher.sh` | Ověřeno na Apple Silicon. Spouštějte z Terminálu. |

Linuxový ZIP používá Tk s vyhlazováním písma přes Xft. Při spuštění ze zdrojů
můžete pro stejný výsledek připravit rozšíření Tkinter příkazem
`uv run --locked sh scripts/linux_tk.sh build/linux-tk`. Konkrétní Python
můžete vybrat příkazem `UV_PYTHON=/cesta/k/python3 ./launcher.sh`.
Na Macu použijte Python s podporou Tk pro macOS. Otevření a uložení mají zkratky Cmd+O a Cmd+S.

ADB potřebujete pouze pro přímý přenos do Androidu. Editor hledá program v PATH a v běžných složkách Android SDK. Cestu můžete zadat na kartě **WSA / ADB**.

## Sestavení a kontrola

Ve Windows spusťte v PowerShellu `./scripts/build_exe.ps1`. Na Linuxu použijte `./scripts/build_linux.sh` s nainstalovaným programem `zip`. PyInstaller vytvoří spustitelný soubor pro daný systém v `dist/` a skript připraví ZIP v `release/`. Na Apple Silicon použijte `./scripts/build_macos.sh`. Výsledný ZIP obsahuje aplikaci `.app`, příručku a licence. Vedle ZIPu vznikne soupis SPDX.

Oba skripty před sestavením převádějí [zdroj příručky](docs/user/README.md) do HTML. Pro náhled spusťte `uv run python src/zpevnik_editor/guide.py` a otevřete `build/prirucka.html`. Obrázky ukládejte vedle Markdownu a odkazujte na ně relativní cestou.

Kontrolu kódu spustíte přes `uv run ruff check src tests` a `uv run ty check src`. Testy spustíte příkazem `uv run pytest -v`. Na Linuxu bez obrazovky použijte `xvfb-run -a uv run pytest -v`, aby proběhly i testy Tk.

## Náhled webu

```sh
uv run --locked python site/build.py
uv run --locked python -m http.server 8765 --bind 127.0.0.1 --directory build/site
```

Otevřete [místní náhled](http://127.0.0.1:8765/). Postup pro vydání a ověření
podpisů najdete v [návodu k vydávání](docs/releasing.md).

## Licence a hlášení problémů

Editor je dostupný pod licencí EUPL 1.2 v [českém](LICENSE.cs) i [anglickém](LICENSE) znění.
Chybu nahlaste přes [GitHub Issues](https://github.com/brozkeff/zpevnik-editor/issues).
Pro bezpečnostní zranitelnosti použijte [soukromé hlášení](SECURITY.md).

[Architektonická rozhodnutí](docs/decisions/) popisují formát XML, zálohování a chování editoru. Změny jednotlivých verzí najdete v [historii vydání](CHANGELOG.md).
