# Editor Zpěvník a Zpěvník+

V počítači upravujete kopii zpěvníku ve formátu XML. Do telefonu se změny dostanou až po přenosu a importu souboru v aplikaci Zpěvník nebo Zpěvník+.

## První úprava

1. V aplikaci na telefonu exportujte databázi. Přeneste soubor `export.zpk.xml` do počítače. Pokud používáte ADB, můžete ho stáhnout přímo v editoru.
2. Po spuštění vyberte XML. Později můžete použít **Otevřít XML** (Ctrl+O). Chcete-li začít s prázdným zpěvníkem, úvodní dialog zrušte a klikněte na **Nová píseň**.
3. Na kartě **Písně** vyberte řádek vlevo. Vpravo opravte název nebo text.
4. Zvolte **Uložit jako** a pojmenujte kopii třeba `zkouska.zpk.xml`. Původní export vám zůstane pro porovnání.
5. Klikněte na **Validovat**. Před importem opravte chyby a projděte varování.

> **Použít změny** přenese rozepsanou píseň do otevřené databáze v paměti. **Uložit** (Ctrl+S) zapíše celou databázi včetně rozepsané písně do XML. Na Macu použijte místo Ctrl klávesu Cmd.

## Písně a akordy

![Seznam písní s vybranou písní Přes řeku, jejími údaji a zvýrazněnými akordy](pisne.png)

Do pole **Hledat** napište část názvu, autora, ID nebo zdroje. Pokud znáte jen úryvek, zaškrtněte **i v textu**. Filtr **Zdroj** omezí seznam na jednu sbírku. Pro návrat ke všem písním smažte dotaz a vyberte **(vše)**.

Kliknutím na záhlaví sloupce seřadíte seznam. Dalším kliknutím směr obrátíte. Pravým tlačítkem na záhlaví můžete skrýt sloupce nebo obnovit původní pořadí. Šířku obou částí okna upravíte tažením za předěl.

- **Nová píseň** dostane vlastní ID a zdroj `[local]`. Název, zdroj i ID musí být vyplněné. Stejné ID se může vyskytovat v různých zdrojích.
- **Lokální kopie** vytvoří další verzi s vlastním ID. Hodí se třeba pro jinou tóninu. Původní píseň zůstane v playlistech.
- **Transpozice** přijímá celé číslo, například `-2`. Pole můžete nechat prázdné. Akordy nad slabikami zarovnejte mezerami. Barevné zvýraznění se do textu neukládá.
- Při změně ID nebo zdroje potvrďte přepsání odkazů, pokud má píseň zůstat v playlistech. **Smazat** odstraní píseň i její výskyty v playlistech.

## Rozpracované změny

Když přejdete na jinou píseň nebo kartu, editor se zeptá, co s rozepsanými úpravami. **Ano** je použije v databázi, **Ne** je zahodí a **Zrušit** vás vrátí do formuláře. Pokud chybí název nebo má píseň stejné ID i zdroj jako jiná, opravte údaj a zkuste to znovu.

**Vrátit změny** obnoví formulář podle databáze v paměti. Pro již použité úpravy slouží **Zpět** a **Vpřed** na horní liště. Kliknutím na počet neuložených změn vpravo dole zobrazíte jejich přehled. Po vrácení dříve uložené změny znovu uložte XML.

V okně **Neuložené změny** vyberte řádek. **Rozepsáno** ukazuje úpravy ve formuláři před použitím. **Souhrn** porovná databázi v paměti s posledním uložením. Pod ním můžete vybrat jednotlivé kroky historie. Znaménko minus označuje původní hodnotu, plus novou. Okno zavřete klávesou Esc nebo tlačítkem **Zavřít**.

![Porovnání původního a nového názvu písně v okně Neuložené změny](zmeny.png)

Při zavření okna nebo otevření jiného souboru se dotaz týká **celé databáze**. Volba **Ne** v tomto dialogu zahodí všechny neuložené úpravy.

## Playlisty

![Playlist Páteční zkouška a pořadí sedmi písní s tlačítky pro přesun](playlisty.png)

1. Klikněte na **Nový**, napište název a potvrďte navržené ID nebo zadejte vlastní. ID musí být jedinečné.
2. Vyberte playlist a klikněte na **Přidat píseň**. V seznamu můžete označit víc řádků a potvrdit je tlačítkem **Přidat vybrané**.
3. Přesuňte píseň myší nebo tlačítky **Nahoru** a **Dolů**. Pravým tlačítkem na záhlaví můžete přerovnat celý playlist. Po potvrzení tím změníte i pořadí v exportu.
4. Dvojklikem otevřete píseň v editoru. **Odebrat** ji odstraní jen z playlistu. **Deduplikovat** ponechá první výskyt každé písně. Pokud chcete během koncertu některou píseň zopakovat, ponechte oba výskyty.
5. Uložte XML.

## Kontrola před importem

Na kartě **Validace** můžete zvlášť zobrazit chyby, varování a informace. Dvojklikem na nález přejdete k příslušné písni nebo playlistu, pokud ho editor dokáže určit.

Například u odkazu na chybějící píseň vyberte v playlistu řádek označený **[CHYBÍ V DB]**. Odeberte ho a přidejte správnou píseň. Klikněte na **Spustit validaci** a zkontrolujte výsledek.

## Sloučení dvou exportů

Na kartě **Sloučit (A + B)** pracujete se soubory na disku. Rozpracovanou databázi nejdřív uložte, pokud ji chcete použít jako jeden ze vstupů.

1. Vyberte exporty A a B a klikněte na **Analyzovat A + B**. Shodné záznamy se spojí automaticky.
2. V **Konfliktech** vyberte řádek a porovnejte obě verze dole. Mají stejný zdroj a ID, ale liší se obsahem. Můžete ponechat A, B nebo obě verze s kopií B.
3. U **Kandidátů duplicit** zkontrolujte, zda jde o stejnou píseň. Při sloučení do A nebo B se upraví také odkazy v playlistech. Pokud si nejste jistí, ponechte obě.
4. V části **Jen v A / Jen v B** dvojklikem vyloučíte píseň nebo ji znovu zahrnete. V **Playlistech** zvolte sjednocení v pořadí A a pak B, případně jedinou verzi.
5. Klikněte na **Ověřit a uložit nové XML**. Vyberte nový název a výsledek otevřete v editoru. Před přenosem zkontrolujte pořadí písní.

Změnou vstupních cest zrušíte předchozí analýzu i volby pro sloučení.

## Zálohy a obnova

Při ukládání přes existující soubor editor zálohuje jeho dosavadní obsah. **Zálohovat nyní** zachytí aktuální stav v paměti. Pro připojení poznámky použijte **Zálohy → Nová záloha**. Shodný obsah editor běžně uloží jen jednou.

Vyberte verzi podle data a klikněte na **Porovnat**. Uvidíte počty přidaných, odstraněných a změněných záznamů. Tlačítkem **Obnovit do souboru** uložte kopii pod novým názvem. Otevřete ji přes **Otevřít XML**. Pokud jste otevřeli přímo zálohu, použijte před další prací **Uložit jako**.

Soubory najdete přes **Složka exporty** v podsložkách podle data. Při přenosu historie na jiný počítač zkopírujte i soubor `manifest.json`.

## Přenos přes ADB

K běžné práci s XML ADB nepotřebujete. Pro přímý přenos nainstalujte Android SDK Platform-Tools. Na kartě **WSA / ADB** případně vyberte program `adb` (ve Windows `adb.exe`).

1. Pro WSA je předvyplněná adresa `127.0.0.1:58526`. Pro jediný telefon připojený přes USB pole **Adresa zařízení** vymažte. V telefonu povolte ladění USB a potvrďte přístup počítače.
2. Klikněte na **Připojit a ověřit**. Ve výpisu hledejte u zařízení stav `device`. Při stavu `unauthorized` odemkněte telefon a potvrďte výzvu.
3. Zvolte balíček `eu.karelhovorka.zpevnik.plus` pro Zpěvník+ nebo `eu.karelhovorka.zpevnik` pro Zpěvník. Zkontrolujte cílovou cestu.
4. Před nahráním si přes **Stáhnout XML ze zařízení** uschovejte dosavadní export. Pokud soubor chybí, nejdřív vytvořte export v aplikaci na telefonu.
5. Nahrajte aktuální databázi nebo vyberte uložené XML. Přenos přepíše soubor `export.zpk.xml` v zařízení. Potom v mobilní aplikaci spusťte import a ověřte písně i playlisty.
