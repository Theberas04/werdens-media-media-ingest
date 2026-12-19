## 0.9.40 — de documenten zijn uit de software en van de schijven gehaald

**De documenten zitten niet meer in de software en niet meer op de schijven.** Op verzoek van de
eigenaar zijn de twaalf PDF's — de gebruikershandleiding, het ontwerp, de onderdelenlijst, het
meldpunt, het bouwplan en de zeven optieboeken — uit `docs/` gehaald, met elke verwijzing erlangs.
Het scherm **Documenten** in het dashboard blijft bestaan maar meldt eerlijk dat er geen document
is, en de schijf-bouwers zetten ze niet meer op de ISO. De hulpmiddelen die de documenten maken
(`tools/make_*`) blijven staan, net als de optiegegevens zelf.

* `docs/`: de twaalf PDF's zijn verwijderd.
* `applicatie/documentatie.py`: `DOCUMENTEN_PADEN` is leeg; de module meldt in plaats van naar
  ontbrekende bestanden te verwijzen dat er geen document is.
* `applicatie/dashboard_ui.py`: het scherm Documenten blijft bestaan maar toont eerlijk dat er geen
  documenten zijn; `APP_VERSION` is 0.9.40.
* `tools/build_appliance_iso.sh` en `tools/build_iso_tree.py`: de documenten en de optieboeken
  worden niet meer op de schijf gezet.
* `.github/workflows/build.yml`: de controles op documenten in de ZIP en op `/optieboeken` in de
  ISO zijn vervallen; de overige controles blijven.

## 0.9.39 — een beheerder kiest de website van de koffer, met een echte verbindingstest

**Het doel van de flightcase is nu de website van het studio-dashboard.** Tot nu toe stond er op de
koffer een *meldadres*: een kaal adres waarnaar hij zijn stand stuurde. Dat is nu één ding met een
duidelijke naam geworden: de koffer stuurt zijn stand naar **de website van het studio-dashboard op
een eigen adres**. Een kaal adres of een adres met poort krijgt automatisch het standaardpad `/meld`
en de meldpoort, en een volledige url (met of zonder pad) blijft zoals hij is. De instellingensleutel
blijft `koffer_meld_adres`, dus bestaande installaties verliezen niets. Het hoeft geen IP-adres te
zijn: een eigen domeinnaam mag ook (`https://koffer.werdensmedia.nl`), met `https` en eventueel een
eigen pad — handig als het dashboard via een tunnel of reverse proxy bereikbaar is. De controle op de
invoer laat zulke adressen door en `meld_url` laat ze ongemoeid.

**Alleen een beheerder mag dat doel zetten.** Er is een eigen recht bijgekomen (`koffer_doel`, alleen
bij de beheerder). Wie het toch probeert te bewaren krijgt een `PermissionError` met de regel "Alleen
een beheerder mag het doel van deze koffer wijzigen." — die weigering zit in de opslaglaag
(`applicatie/app_settings.py`), niet alleen op het scherm, zodat elke weg die deze instellingen
bewaart dezelfde regel volgt. Op het scherm staan het adres en de gedeelde sleutel voor andere rollen
op alleen-lezen met dezelfde regel eronder.

**Een knop die de verbinding echt test.** Naast het doel staat nu *Verbinding testen*. Die stuurt één
echt proefbericht (herkenbaar als `proefmelding`) via `meld_status` naar de ingestelde website en toont
de werkelijke uitkomst: de gebruikte url, de HTTP-code en, als het misging, de reden in gewone taal.
Er wordt geen succes verzonnen — de uitslag die op het scherm staat, is wat de website terugmeldde.

* `applicatie/accounts.py`: nieuw recht `KOFFER_DOEL` (`koffer_doel`), alleen bij de beheerder.
* `applicatie/app_settings.py`: `update()` toetst het recht voor `koffer_meld_adres` en
  `koffer_meld_sleutel` en weigert een niet-beheerder met `PermissionError`.
* `applicatie/dashboard_ui.py`: het flightcase-blok heet nu naar de website van het studio-dashboard,
  de velden zijn voor een niet-beheerder alleen-lezen, en de knop *Verbinding testen* met de uitslag
  eronder is erbij gekomen.
* `werdens_media_ingest.py`: `--koffer meld` gebruikt zonder `--koffer-meld-adres` het adres uit de
  instellingen, dus hetzelfde doel als het scherm.
* `main_gui.py`: de schermafdrukmodus zet het veld, stuurt een echt proefbericht naar een lokaal
  meldpunt en legt de kaart vast, zodat de schermafdrukronde van de pijplijn de nieuwe kaart meeneemt
  (`main_gui.py --screenshot docs/screenshots`, op Windows).

**Eerlijk over de grens.** De knop test alleen de verbinding naar de website: dat een bericht
aankomt, bewijst niet dat het studio-dashboard er ook naar kijkt. De weigering van een niet-beheerder
is op de host en in de opslaglaag bewezen; het echt zien van de uitgeschakelde velden vraagt een
schermafdruk uit de Windows-pijplijn (op de Linux-machine van de bouwer is geen tkinter). De proef op
de opdrachtregel (`--koffer meld` naar een lokaal draaiend proefservertje) is wel echt gedraaid.

## 0.9.38 — de koffer meldt waar hij staat, en zes groepen uit het zesde boek

**De flightcase meldt zijn eigen plaats.** Het dashboard wist wat een koffer deed en hoe vers dat
bericht was, maar niet waar hij stond — en de flightcase verhuist met de productie mee. Elke machine
meldt nu zijn plaats mee in het statusbericht: de naam (bijvoorbeeld “Set 2 — Studio Hilversum”), het
adres en de coördinaten. Het dashboard rekent per koffer de afstand en de kompasrichting uit vanaf de
eigen locatie en zet er een link naar de kaart bij.

* `applicatie/locatie.py`: naam, adres en coördinaten, de afstand (haversine) en de kompasrichting in
  zestien punten, plus de eerlijke gevallen. **Zonder coördinaten wordt de afstand niet berekend** en
  staat dat er met zoveel woorden in plaats van een leeg vak of een gegokt getal; een halve
  coördinaat wordt bij het opslaan geweigerd.
* De hartslag neemt de plaats mee in elk volgend bericht, ook het bericht naar het meldpunt, zodat de
  studio de koffer ziet staan zonder er iets voor te doen. Zonder plaats komt het veld niet in het
  bericht: een leeg vak leest als “hier” en dat weten we niet.

**Zes groepen uit het zesde optieboek (120 opties).** Groep EB (dag- en weekrapportage), EC (storingen
en incidenten), EF (preview en proxy's), EP (materiaal van derden), ET (diagnose en support) en EU
(documentatie en opleiding). Elke optie is een echte functie met een eigen test, als bibliotheek naast
de software — nog niet aan een scherm gekoppeld, net als de groepen uit de eerdere boeken. Van de 120
zijn er 95 af en 25 gedeeltelijk; de grens staat met de reden in `NOG_NA_TE_GAAN`:

* **EB — Dag- en weekrapportage (2581–2600)**, `applicatie/dagrapportage.py`. Zes gedeeltelijk: wie een
  kaart innam, de gewerkte uren, de standaardfasen, de teams en afdelingen van een productie en de
  schrijfsnelheid per schijf staan in geen enkele registratie van deze software, dus die rapporten
  zeggen wat ze niet weten in plaats van een getal te verzinnen.
* **EC — Storingen en incidenten (2601–2620)**, `applicatie/incidenten.py`. Drie gedeeltelijk: de
  gemiddelde hersteltijd (alleen uit incidenten met begin én eind), de verwachte extra tijd voor de
  klant en de oorzaak van een lezer- of schijffout.
* **EF — Preview en proxy's (2661–2680)**, `inname/preview_proxies.py`. Vijf gedeeltelijk: het echt
  wegschrijven van een proxy vraagt een omzettingsprogramma dat deze software niet meelevert, het
  kleuroordeel van een preview vraagt een uitgelezen beeld, en het hosten van de reviewlink, het
  afspelen op afstand en het bufferen op een echte speler gebeuren buiten deze machine.
* **EP — Materiaal van derden (2861–2880)**, `applicatie/materiaal_derden.py`. Drie gedeeltelijk: 2865
  de werkelijke tijdzone van een levering (die levert de aanroeper aan), 2869 het ophalen van een
  WeTransfer-bijlage (de dienst zelf) en 2871 het beoordelen van een LUT of ICC-profiel (kleurmeting).
  De bronkaart blijft ongewijzigd: een test vergelijkt de SHA-256-sommen vóór en ná.
* **ET — Diagnose en support (2941–2960)**, `applicatie/diagnose.py`. Acht gedeeltelijk: het openen van
  een verbinding op afstand (2944, 2945, 2960), of een melding of crashrapport werkelijk aankomt
  (2946, 2947, 2956), de doorvoer voorbij bereikbaarheid (2949, 2959) en een crash die het draaiende
  programma zelf opvangt.
* **EU — Documentatie en opleiding (2961–2980)**, `applicatie/documentatie.py`. Twintig af, uit de
  eigen handleiding, de video's, de sneltoetsen en de kennisbank.
* De zes modules staan op **beide** PyInstaller-regels (CLI én dashboard) en in `MODULES` van het
  ontwerp; `docs/ontwerp.pdf` en `docs/onderdelenlijst.pdf` zijn opnieuw gemaakt.

**De voortgangslijst staat op 922 af, 88 gedeeltelijk en 172 open** (1182 aangevinkt). Van de veertien
gekozen groepen uit het zesde boek zijn er tien gebouwd.

Versie 0.9.38. Hele suite: 2938 tests groen.

## 0.9.37 — de documenten staan op het scherm Documenten, en de ZIP gaat mee met alles

Het scherm **Documenten** toonde twee documenten in vaste regels. Nu toont het er vijf, plus de
optieboeken:

* **Vijf documenten met een eigen kaart:** de gebruikershandleiding, de onderdelenlijst, het ontwerp,
  het bouwplan en het nieuwe **meldpunt-document**. Elk met titel, omschrijving en een knop Open PDF.
* **Alle optieboeken staan eronder**, gezocht in plaats van geteld: een nieuw boek verschijnt vanzelf
  op dit scherm. Ze staan in de volgorde van het boek (het boek zonder nummer eerst, dan 250, 500,
  501-1000, 1001-2000 en 2001-3000).
* **Ontbreekt een document in deze installatie, dan zegt de kaart dat** met de bestandsnaam erbij, in
  plaats van een knop die niets doet. Er is geen zesde regel die iemand kan vergeten.
* **De ZIP voor Windows gaat nu mee met alle PDF's** in plaats van alleen de handleiding en het
  bouwplan, en de pakketcontrole weigert een ZIP zonder het meldpunt-document of zonder optieboeken.
  Op de installatieschijf stond het meldpunt-document al.
* Een test controleert dat elk document dat het scherm noemt echt in docs/ ligt en dat de
  optieboeken in de juiste volgorde gevonden worden.

Versie 0.9.37. Hele suite: 2391 tests groen.

## 0.9.36 — vier groepen uit het zesde boek, en het zesde boek in de voortgangslijst

Uit het zesde optieboek (2001–3000) zijn de eerste vier groepen uit Toms lijst gebouwd. Ze staan als
bibliotheek naast de software: echte functies met eigen tests en een eerlijke grens, nog niet aan een
scherm gekoppeld — net als de groepen uit de eerdere boeken.

* **Groep CY — Ingestcontrole en verificatie (2001–2020)**, `inname/ingestcontrole.py`: het
  verificatieverslag per kaart, het aantal frames uit het stts-blok van QuickTime/MP4 naast de kopie,
  het bestandsaantal tegen een meegegeven verwachting, de mapstructuur tegen het cameraprofiel, de
  steekproef voor grote kaarten, de innameverklaring en de verificatiedrempel per productie. Voor MXF,
  R3D, BRAW en ARRIRAW is de frame-index per fabrikant anders en niet openbaar nagerekend: die
  gevallen melden "niet vast te stellen" in plaats van een getal.
* **Groep DA — Foutherstel en herkansing (2041–2060)**, `inname/foutherstel.py`: opnieuw proberen met
  oplopende wachttijd, de wachtrij van mislukte bestanden, hervatten van een gedeeltelijke inname
  (hergebruikt `opslag.herstel.lees_tussenstand`), het herkansingslogboek, blijvende fouten markeren,
  het herstelrapport per draaidag en de automatische pauze bij te veel fouten.
* **Groep DB — Kaartveiligheid en schrijfbeveiliging (2061–2080)**, `inname/kaartveiligheid.py`: de
  bronkaart blijft onaantastbaar. Een test vergelijkt de SHA-256-sommen van een echte bronmap vóór en
  ná een nagebootste inname en toont dat schrijfpogingen op de bron worden geweigerd. Formatteren en
  uitwerpen worden als besluit met bewijsstuk berekend; het echte wissen doet deze software nooit.
* **Groep DC — Logboek en audittrail (2081–2100)**, `applicatie/audittrail.py`: tijdstempel en
  gebruikersnaam per handeling, filteren en doorzoeken, het auditspoor van een inname, chain of
  custody, het tekenen met een controlesom, de tijdlijn van een dag, de bewaartermijn en de
  controlesom van het logboek zelf. Een klok die achteruitgaat wordt gemeld; een echt geverifieerde
  tijdstempel (RFC 3161) vraagt een vertrouwde tijdserver en is niet nagebootst.
* **Alle vier de modules melden hun grens met de reden** in `NOG_NA_TE_GAAN`; er is geen codecwaarde,
  framegetal of bewaartermijn verzonnen.
* **Het zesde boek staat nu in de voortgangslijst.** `tools/maak_voortgang.py` kent het zesde boek:
  veertien gekozen groepen en de losse nummers uit Toms lijst, met de vier gebouwde groepen op hun
  plek en de reden per optie. Van de 1182 aangevinkte opties staan er nu **827 op af**, **63 op
  gedeeltelijk** en **292 open** — die laatste zijn de tien groepen en de losse nummers die nog niet
  aan de beurt zijn, en ze staan als open in de lijst in plaats van als af.
* 187 nieuwe tests over de vier groepen. Hele suite: 2383 tests groen. Versie 0.9.36.
* **Het meldpunt heeft nu een eigen document:** `docs/meldpunt.pdf` (uit
  `tools/make_meldpunt_pdf.py`, in dezelfde opmaak als de onderdelenlijst en het ontwerp). Waarom er
  een meldpunt is, de drie delen, welke velden een koffer elke twintig seconden verstuurt, de weg van
  een bericht, de adressen van het meldpunt, wat het dashboard laat zien, koppelen in zeven stappen,
  de instellingen op een rij, wat je wel en niet moet doen, een checklist als er geen stand doorkomt
  en de grenzen. Het document gaat mee op de schijf. De generator controleert elke tabelcel zelf:
  `PdfDocument.tabel` knipt een te lange cel af op één regel en dat is stil verlies van uitleg, dus
  een cel die niet past stopt het document met een melding.
* **Een test die alleen op Windows zakte, is hersteld.** De wachtrij van groep DA werd in de test met
  de hand als JSON geschreven met het pad erin; op Windows bevat zo'n pad backslashes en die zijn in
  JSON een stuurteken, dus las de functie daar geen enkele regel en heette de wachtrij leeg. De regel
  wordt nu met `json.dumps` gemaakt.
* **Een onleesbare wachtrij heet geen lege wachtrij meer.** `handmatige_herkansing` (2044) bouwde het
  bestand opnieuw op en gooide regels die niet te lezen waren weg, en bij een wachtrij die helemaal
  onleesbaar was meldde hij "de wachtrij was leeg". Onleesbare regels blijven nu letterlijk staan,
  de uitkomst zegt hoeveel dat er zijn, en een wachtrij zonder leesbare regels krijgt de status
  `onleesbaar` in plaats van `leeg`.

## 0.9.35 — de koffer meldt zich in de studio

Tom: "ik wil dat het buiten het netwerk van het koffer op een dashboard te zien is, dus op het
dashboard wat nu al op mijn netwerk draait". Dat is de richting die ontbrak: een koffer op een vreemd
netwerk kan het dashboard niet bereiken, maar de koffer kan de studio wél bereiken. Daarom draait er
nu een meldpunt in de studio.

* **`applicatie/koffermeldpunt.py`:** het meldpunt ontvangt de standen (`POST /meld`), zet er **zijn
  eigen tijdstip van ontvangst** bij, bewaart elke stand per koffer in een map en laat ze lezen
  (`/koffers`, en `/` als rustige pagina die zichzelf elke tien seconden ververst). Een bericht
  zonder machinenaam wordt geweigerd, een meldpunt kan met een gedeelde sleutel dichtgezet worden, en
  een te groot bericht komt er niet in.
* **Het eigen tijdstip is geen detail.** Het uur van een koffer op een vreemd netwerk kan verkeerd
  staan en de klok van de studio is de klok waarnaar Tom kijkt; de leeftijd van een stand rekent het
  meldpunt daarom vanaf het moment van ontvangst, met het tijdstip ín het bericht als terugval (en
  dat zegt het er dan bij). Zonder leesbaar tijdstip heet een bericht verouderd.
* **De hartslag meldt mee:** `Hartslag` heeft `meld_adres` en `meld_sleutel` en stuurt elke tik naar
  het meldpunt. Lukt dat niet, dan gaat de ingest gewoon door en staat de reden in `fouten` — een
  onbereikbaar meldpunt mag nooit het innemen van materiaal stoppen.
* **Het dashboard:** het scherm **Koffers** heeft een kaart *Vanuit de studio (meldpunt)* met alle
  koffers die zich gemeld hebben en de leeftijd van elk bericht, plus knoppen voor het aan- en
  uitzetten van het meldpunt en *Melden nu*. De eigen status, de dienst op de set en het
  publiceerdoel blijven zoals ze waren; de drie wegen staan naast elkaar.
* **Instellingen erbij** (en nu ook op het scherm Instellingen, met de bestaande koffervelden die er
  nog niet stonden): `koffer_meld_adres`, `koffer_meld_sleutel`, `koffer_meldpunt_pad` en
  `koffer_meldpunt_poort`. Een onbruikbaar meldadres wordt geweigerd met de reden en een voorbeeld
  erbij.
* **Op de opdrachtregel:** `--koffer meld`, `--koffer meldpunt` en `--koffer meldpunt-lees`, met
  `--koffer-meld-adres`, `--koffer-meld-sleutel`, `--koffer-meldpunt-pad` en `--koffer-meldpunt-poort`.
* **Een echt gat hersteld:** `applicatie.kofferstatus` en `applicatie.statusserver` stonden niet in de
  `--hidden-import`-lijst van de bouw, terwijl de opdrachtregel ze pas tijdens het draaien laadt; in de
  gebouwde `.exe` zou `--koffer` dus niet werken. Alle drie de koffermodules staan nu in de bouw van
  beide programma's, en de onderdelenlijst van het ontwerp noemt ze.
* **Nagemeten op de echte opdrachtregel** (niet alleen met unittests): meldpunt gestart, een koffer
  meldt zich met een schijfmeting (5,6% vrij → oordeel "krap"), een tweede post van buiten, allebei
  teruggelezen met "0 seconden geleden" vanaf het ontvangstmoment, de pagina op het meldpunt toont
  beide koffers, en een melding naar een dicht adres geeft exitcode 1 met de reden.
* 26 nieuwe tests (`tests/test_koffermeldpunt.py` en uitbreiding van `tests/test_kofferscherm.py`),
  waaronder een echte HTTP-ronde over een poort, de weigering met een verkeerde sleutel, een
  onbereikbaar meldpunt dat de hartslag niet stopt en het ontsnappen van vreemde tekens op de pagina.
* Versie 0.9.35; hele suite groen.

## 0.9.34 — de flightcase op afstand volgen

Tom bouwt de innamesoftware in een flightcase in: een pc met kaartlezers en SSD-lezers eraan, die met
de productie meeverhuist. Zijn vraag: kan ik vanaf mijn dashboard altijd de status van die koffer
zien? Dat kan nu, langs twee wegen die elkaar aanvullen.

* **Rechtstreeks op hetzelfde netwerk.** `applicatie/statusserver.py` zet een klein adres op de
  koffer: `/status.json` geeft het statusbericht en `/` een rustige pagina die zichzelf elke twintig
  seconden ververst, voor een scherm op de set of een telefoon. Er valt niets te bedienen; het is
  alleen lezen.
* **Buiten het eigen netwerk.** `applicatie/kofferstatus.py` schrijft de status weg als klein
  JSON-bestand en kan hem met dezelfde hartslag naar een publiceerdoel zetten: een netwerkshare of de
  map die naar de cloud synchroniseert. Het dashboard leest dan de laatst weggeschreven stand en zegt
  erbij hoe oud die is.
* **Een nieuw scherm Koffers** in het dashboard: de eigen status met voortgang, tempo, schijven en
  waarschuwingen, plus een kaart per andere koffer met de bron erbij ("rechtstreeks" of "laatst
  gepubliceerde stand"). Knoppen voor verversen, schijven meten, publiceren en het starten van de
  statusdienst. De hartslag loopt zolang het dashboard openstaat en meldt tijdens een ingest de
  kaart, de productie en de voortgang; na afloop gaat de status op rust met de uitkomst erbij.
* **Op de opdrachtregel:** `--koffer status`, `--koffer dienst`, `--koffer publiceer` en
  `--koffer lees`, met `--koffer-pad`, `--koffer-doel`, `--koffer-bron`, `--koffer-poort`,
  `--koffer-machine` en `--koffer-schijf`.
* **Instellingen:** `koffer_status_pad`, `koffer_publiceer_doel`, `koffer_poort`, `koffer_dienst` en
  `koffers` (als "naam=adres"); een kapotte kofferlijst wordt geweigerd met de reden erbij.
* **De eerlijke grens:** zonder publiceerdoel is "geen antwoord van de koffer" het antwoord, en met
  een doel zie je de laatste stand met de leeftijd. Een status zonder leeftijd is een gok, dus de
  leeftijd zit in elk bericht en alles ouder dan vijf minuten heet verouderd.
* **Een echte fout onderweg gevonden en hersteld:** de hartslag en een handmatige tik schreven
  tegelijk naar hetzelfde tijdelijke bestand, waardoor een bericht kon wegvallen en er soms een half
  bestand bleef liggen. Het tijdelijke bestand heeft nu een unieke naam per schrijver en de hartslag
  zet een slot om het schrijven; een nieuwe test laat twee schrijvers naast elkaar lopen en eist dat
  het resultaat leesbaar is en er geen resten blijven.
* 35 nieuwe tests (`tests/test_kofferstatus.py` en `tests/test_kofferscherm.py`), waaronder een
  echte HTTP-ronde naar de statusdienst en het terugvallen op de laatst gepubliceerde stand.

## 0.9.33 — zesde optieboek: duizend opties over de software zelf

Tom vroeg "het boek met de 1000 opties maar dan het eerste boek": duizend nieuwe opties over
hetzelfde onderwerp als het eerste boek — de innamesoftware zelf, van innemen en veiligheid tot
opslag, netwerk en cloud, accounts en rechten, rapportage en bewijs, media en preview, het
werkproces op de set en beheer en onderhoud.

* **`docs/opties-2001-3000.pdf`** (en de HTML ernaast): duizend opties, genummerd 2001 tot en met
  3000, in vijftig groepen van twintig (de letters CY tot en met EV), 51 pagina's. De nummering
  loopt door op het vijfde boek.
* Geschreven in vijf delen van elk tweehonderd opties en daarna gecontroleerd en samengevoegd. De
  controle weigert een dubbel nummer, een dubbele naam, een naam van één of meer dan zes woorden,
  een uitleg buiten zestig tot tweehonderdtwintig tekens, en **elke naam die al in een van de vijf
  eerdere boeken staat**. Tussen twee delen zat één dubbele naam (Escalatieladder bij storing in de
  groepen EC en EN); die is hernoemd naar Meldroute bij storing.
* Acht nieuwe tests bewaken de vorm, waaronder de belofte dat de namen nieuw zijn: er worden ruim
  tweeduizend namen uit de vijf eerdere boeken naast gelegd.
* De omslag, een groepspagina en de top-10 staan als schermafdruk in `docs/screenshots/`
  (`opties-2001-3000-omslag.png`, `-groep.png` en `-top10.png`) en de omslag staat in de README,
  naast die van het vijfde boek.
* De schijf pikt het boek vanzelf op: `tools/build_iso_tree.py` neemt elk `docs/opties-*.pdf` mee
  naar `/optieboeken/`.

## 0.9.32 — actiecamera's, drone, 360 graden en snelle overdracht

De tweede batch van de aangewezen reeks: tachtig opties in vier groepen, elk met een echte functie
en tests.

* Vier nieuwe modules: `inname/ecosysteem_gopro.py` (761–780), `inname/ecosysteem_drone.py`
  (781–800), `inname/ecosysteem_360.py` (801–820) en `inname/doorvoer_snelheid.py` (821–840), met
  een eigen testbestand per groep. De suite groeit van 1912 naar **2127 tests**, allemaal groen.
* **Wat er echt uit het materiaal komt:** de dozen in het MP4-bestand van een actiecamera (mvhd,
  tkhd, stsd, stts, colr) plus de GPMF-sensorgegevens, het vluchtlogboek en de modelcode van een
  drone, de projectie van een bolbestand (sv3d, proj, equi, prhd, st3d) en bij de doorvoer echte
  metingen op tijdelijke bestanden.
* **Wat niet kan en dus gedeeltelijk heet:** de onderwatervlag, de montagestand, de beeldhoek
  (Wide/Medium/Narrow/SuperView), waterdruppels op het objectief, de windsterkte, de plaats en
  zichtbaarheid van de naad tussen de lenzen, de afdruk van een statief, het kleurverschil tussen de
  lenzen, de kijktelemetrie, de vereiste bolresolutie per toestel en het volledig ontleden van de
  GPMF-waarden. Die grenzen staan met reden in `NOG_NA_TE_GAAN`; er is geen waarde verzonnen en er
  is bewust geen nep-proxybestand gemaakt toen een echte proxy een encoder bleek te vragen.
* Eerlijke telling van deze batch: **eenenzestig af, negentien gedeeltelijk.** De hele reeks staat
  nu op 160 van de 220 opties.
* `docs/voortgang.md`: **af 699 naar 760, gedeeltelijk 31 naar 50, open 140 naar 60.**

## 0.9.31 — de vier camerasystemen: Sony, Canon, Panasonic en Blackmagic

Tom gaf dit project alle prioriteit. De openstaande werkvoorraad was 220 opties (de groepen AJ tot en
met AX uit het vierde boek, 681 tot en met 900). De eerste vier groepen zijn nu gebouwd: tachtig
opties, elk met een echte functie en tests.

* Vier nieuwe modules, elk twintig functies: `inname/ecosysteem_sony.py` (681–700),
  `inname/ecosysteem_canon.py` (701–720), `inname/ecosysteem_panasonic.py` (721–740) en
  `inname/ecosysteem_blackmagic.py` (741–760), met een eigen testbestand per groep. De suite groeit
  van 1696 naar **1912 tests**, allemaal groen.
* **Eerlijke telling:** van de tachtig staan er **zesenvijftig op af en vierentwintig op
  gedeeltelijk**. Gedeeltelijk betekent hier: de functie is er en doet echt werk, maar de optie
  vraagt om een feit dat niet in het materiaal staat — de menustand, de firmwareversie, een actuele
  updatelijst, de fysieke sensormaat, gemeten ruis of een bewaartermijn. Die grenzen staan per
  functie in een `NOG_NA_TE_GAAN`-constante met de reden erbij, en de optie staat in de
  voortgangslijst op gedeeltelijk in plaats van op af.
* **Wat er wel uit het echte materiaal komt:** de Sony-clip-XML (gamma, tijdcode, lens, audio,
  proxy), de XAVC-variant uit de sample-entry in de MXF-kop, de Canon-`.crm`-kop en de
  CONTENTS-mappen, de Panasonic P2-clipmetadata, en bij Blackmagic de BRAW-kop (`00 00 00 08 77 69
  64 65`, op byte 11 `F8 6D 64 61 74`, en op 0x10C/0x10E de breedte en hoogte). Bij elke waarde
  staat waarop hij rust; er is geen SMPTE-UL, codecwaarde, firmwareversie of sensorbreedte
  verzonnen.
* De werkvoorraad gaat van **220 naar 140 open** (643 naar 699 af, 7 naar 31 gedeeltelijk), en
  `docs/voortgang.md` zegt nu per optie welke functie hem draagt.
* Los opgeruimd: er stonden drie lege mappen in de projectmap waarvan de naam een volledig pad was
  (resten van een proefrun). De hygiene-test keek alleen naar bestanden; die controleert nu ook de
  mappen en slaat aan op elke naam met een schuine streep erin, zodat zoiets niet meer blijft staan.

## 0.9.30 — sfeerbeelden in de eigen huisstijl

Tom vroeg de afbeeldingen bij het ontwerp te baseren op de beelden van Gravity Media, en daarna
meteen: wel in zijn eigen huisstijl. Dat laatste is het geworden.

* De vier sfeerbeelden in `docs/ontwerp.pdf` staan nu in de huisstijl van Werdens Media: licht met
  veel wit, accent `#2ea3f2`, diep blauw `#1e73be` en de merkgradient. Als stijlreferentie is een
  echt scherm van het eigen dashboard gebruikt, zodat de beelden dezelfde kleuren en rust hebben als
  de software zelf. De scènes zijn dezelfde vier gebleven: de innameset, het scherm op kantoor of op
  afstand, de weg die het materiaal gaat, en de oplevering.
* **Wat er bewust niet in zit:** hun logo, hun productnaam en hun beeldmateriaal. Een tussenversie in
  hun donkere beeldtaal (oranje LED-accenten, een zwarte kist op structuurplaat) is weggegooid, en de
  eerste versie van het schema bevatte hun kist met de naam erin — die is ook weggegooid. Alle vier
  de beelden zijn met eigen ogen nagerekend op letters, cijfers en merknamen; bij één ervan stond een
  merknaam op de laptop, en dat beeld is opnieuw gemaakt.
* De onderschriften passen bij wat er werkelijk te zien is, en het ontwerp zegt nu zelf dat de
  beelden in de eigen huisstijl zijn en dat het sfeerbeelden zijn en geen schermafdrukken van de
  software.

## 0.9.29 — vijfde optieboek: duizend nieuwe opties en beelden bij het ontwerp

Tom wees een reeks groepen uit het vierde boek aan (groep AJ tot en met AX, plus twee losse nummers)
en vroeg om nog duizend opties, om een bijgewerkte onderdelenlijst met een ontwerp, en om een paar
beelden erbij.

* **Optieboek 1001–2000.** Duizend opties in vijftig groepen van twintig, als
  `docs/opties-1001-2000.pdf` (52 pagina's) en als HTML ernaast. De nummering loopt door op het
  vierde boek. De groepen zijn nieuw ten opzichte van de vier eerdere boeken: de ecosystemen van de
  apparatuur zelf (BA–BJ: ARRI, RED, Nikon, Fujifilm, Leica en OM System, Insta360, DJI, Z CAM en
  Kinefinity, telefoons en pocketcamera's, audio), de techniek en het toebehoren eromheen (BK–BT:
  draadloze audio, licht, grip, lenzen, tijdcode, monitoren, stroom, dragers, codecs, HDR en kleur),
  nieuwe productievormen (BU–BY: broadcast en live, studio en multicam, virtuele productie, VFX,
  animatie), eenentwintig branches met elk hun eigen eisen (BZ–CN: mode, horeca, muziek en podium,
  automotive, bouw, zorg, wetenschap, overheid, juridisch bewijs, verzekering, agrarisch, toerisme,
  kunst en erfgoed, beveiliging, luchtvaart en spoor, maritiem, energie) en de bedrijfsvoering rond
  de opname (CQ–CX: crews, administratie, vergunningen, reizen, veiligheid, duurzaamheid,
  toegankelijkheid, groei).
* **Sfeerbeelden bij het ontwerp.** `docs/ontwerp.pdf` heeft een nieuwe sectie met vier beelden: de
  werkplek op de set, de werkplek op kantoor, de weg die het materiaal gaat (kaart, twee kopieën,
  twee keer controle, dan pas de wolk) en wat de klant in handen krijgt. Het zijn sfeerbeelden en
  geen schermafdrukken van de software; dat staat er met zoveel woorden bij, met een verwijzing naar
  de schermafdrukken die de software zelf maakt.
* **Het boek bewaakt zichzelf.** `tests/test_optieboek_2000.py` toetst de vorm: vijftig groepen van
  precies twintig, duizend unieke namen op de nummers 1001 tot en met 2000, een groepsletter die
  niet botst met de eerdere boeken, een echte uitleg van elke regel en een top 10 die naar bestaande
  opties wijst.
* **De README noemt nu alle documenten** in plaats van twee ervan, met een beeld van de omslag
  erbij. De versieaanduiding in de badge liep een versie achter en is rechtgezet.

**Hoe dit is nagerekend.** Met de uitvoer van het generatorscript (duizend opties, vijftig groepen,
52 pagina's) en met de HTML zelf (duizend lijstregels en vijftig groepskoppen). De PDF's van de
optieboeken worden door Chromium gemaakt en bevatten de tekst als letterglyphen, dus die zijn op het
beeld beoordeeld en niet op tekstontleding; van het ontwerp en de onderdelenlijst is de tekst wél
uit de PDF gelezen, inclusief de onderschriften bij de nieuwe beelden.

## 0.9.28 — verzenden, seinen, eigen controlesommen en Sony-formaten

Dertien opties uit het 500-boek stonden op 'gedeeltelijk' met de eerlijke mededeling dat de
software het koppelvlak nog niet had. Die zijn nu gebouwd, in vijf nieuwe modules, allemaal in het
Nederlands en met alleen de standaardbibliotheek.

* **Verzenden (59, 74, 75).** FTP werkt met de eigen middelen van Python: verbinden, geneste mappen
  aanmaken, uploaden en netjes afsluiten. Dat is bewezen tegen een echte FTP-server die de proef zelf
  op 127.0.0.1 opzet, niet tegen een tabel. SFTP gaat via het `sftp`-programma van OpenSSH en meldt
  eerlijk dat het er niet is als het ontbreekt. Vimeo en YouTube bouwen het hele uploadverzoek op en
  versturen het werkelijk (het uploadadres uit het antwoord, respectievelijk de Location-kop). Het
  wachtwoord en de toegangssleutels komen uit de omgeving — nooit van de opdrachtregel, want daar
  staan ze in de geschiedenis en in de proceslijst. **Grens:** Vimeo en YouTube zijn tegen een
  nagebouwde server getoetst, niet tegen een echt account; daarvoor is een sleutel nodig.
* **Controlesommen (203, 204).** BLAKE3 en XXH3 zijn nu volledig in Python gebouwd (compressiefunctie,
  blokken, chunks, de boomstructuur voor invoer langer dan een chunk, en de accumulator-lus voor de
  lange invoer). Ze werken dus ook als de pakketten `blake3` en `xxhash` er niet zijn — dat was
  precies het gat. De eigen code is byte voor byte vergeleken met het echte pakket over 45 vaste en
  400 willekeurige lengtes tot 60000 byte.
* **Seinen (168, 170, 286).** Een melding naar een meldingsdienst (ntfy-vorm) of een webhook, en het
  statuslampje op de kast als echte bytes over een socket, met de vertaling van toestand naar kleur
  (storing wint) en een hartslag voor een lamp die zijn kleur niet onthoudt. **Grens:** bewezen tegen
  een eigen server en socket; er hangt hier geen lamp.
* **Apparatuur (285, 310, 235).** Echte printeropdrachten voor een schijflabel in ZPL II en
  ESC/POS-achtige tekst, met afkapping in plaats van een gebroken opdracht. Een updatemaniest wordt
  echt opgehaald en eerlijk vergeleken, en de software installeert nooit stil. Het herstartbeleid
  verdubbelt de wachttijd tot een maximum en overleeft een herstart doordat de toestand te bewaren
  is. **Grens:** naar echte hardware is niet gestuurd; er hangt hier geen printer.
* **Sony-formaten (28, 29).** Het codeclabel wordt uit de kop van het .mxf-bestand gelezen en
  vergeleken met 28 nagerekende labels, met per label de bron. Staat het er niet in, dan meldt de
  software `onbekend` mét het gevonden label in hex in plaats van te gokken. Van de Sony X-OCN-UL is
  de vaste kern met twee bronnen nagerekend; de sluitbytes verschillen per kwaliteit en daarom matcht
  de software op die kern. Sony RAW en H.265 als losse MXF-beeld-UL staan bewust niet in de tabel.
  Voor XAVC zegt de software met zoveel woorden dat het op de kaartstructuur berust en niet op de
  codec.
* **Te gebruiken met** `--controlesom BESTAND`, `--mxf-ul BESTAND`, `--verzend BESTAND`, 
  `--proefmelding TEKST`, `--lamp KLEUR`, `--label BESTAND`, `--update-controle ADRES` en
  `--herstart-beleid`. Elke vlag is met de hand gedraaid; de vlaggenlijst is nagerekend op dubbele
  namen (185 namen, 185 uniek), want één botsing legt de hele opdrachtregel om.
* **Documenten bijgewerkt:** `docs/ontwerp.pdf` noemt de vijf nieuwe modules met hun taak, en
  `docs/voortgang.md` staat op **642 af, 6 gedeeltelijk, 0 open** van de 648 aangevinkte opties.

## 0.9.27 — Azure Blob als echte bestemming

Optie 50 uit het 500-boek stond op 'gedeeltelijk' met de eerlijke mededeling dat Azure anders
ondertekent dan S3 en dat de software dat nog niet deed. Dat is nu gebouwd.

* **Eigen ondertekening, zonder extra pakketten.** Azure rekent met een eigen tekenreeks (Shared
  Key): twaalf vaste regels, daaronder de `x-ms-`-hoofden op naam gesorteerd, en daaronder de
  canonieke bron `/account/container/blob`. De sleutel is base64 en gaat er eerst door
  `base64.b64decode`; de handtekening is base64 van de HMAC-SHA256 daarvan. Alles uit de
  standaardbibliotheek.
* **Twee keer hetzelfde pad, met een eigen doel.** In de URL staat het pad percent-gecodeerd, in de
  tekenreeks ontsleuteld. Dat zijn twee functies in de code, want één functie voor beide is precies
  de fout die je pas bij een echte upload ziet (een 403 zonder uitleg).
* **Te gebruiken met** `--cloud azure-upload --cloud-container NAAM`, met `--cloud-voorvoegsel` voor
  een map binnen de container, `--cloud-doel` voor de naam van de blob en `--cloud-test` voor een
  proefblob heen en terug. Het account en de sleutel komen uit `WERDENS_MEDIA_AZURE_ACCOUNT` en
  `WERDENS_MEDIA_AZURE_SLEUTEL`; een sleutel op de opdrachtregel staat in de geschiedenis van de
  shell en in de proceslijst, dus die weg is er niet.
* **Nagemeten, niet aangenomen.** De tekenreeks is vastgelegd in een test met de vaste vorm uit de
  documentatie van Microsoft, de handtekening is nagerekend met `openssl` (zodat de test geen
  kringetje met de eigen code is) en het hele pad — ondertekenen, wegschrijven, teruglezen — is
  tegen een nagebouwde container gedraaid. **Dat is nog niet tegen een echte Azure-container**, en
  dat staat er ook zo bij.
* De dienstentabel noemt Azure niet langer als iets dat de software niet doet, en een test bewaakt
  dat die tekst niet terugkeert.

* **Het werk van 0.9.26 zit hier ook in.** Die versie is nooit apart uitgegeven: de pijplijn viel
  erop om met negen fouten, alle negen alleen op Windows. Ze zijn alle negen gerepareerd en
  nagemeten. Drie waren echte fouten in de software — `os.getpriority` (de prioriteit van het
  proces), `os.sync` (de buffers wegschrijven) en `os.chmod` (de gegevensmap afschermen) bestaan
  niet of werken niet op Windows, en de software viel daar om in plaats van het te melden.
  De prioriteit en het wegschrijven melden nu eerlijk dat dit systeem dat niet kent; de
  gegevensmap wordt op Windows met `icacls` afgeschermd in plaats van met rechten die daar niet
  bestaan. De andere zes kwamen doordat een pad met een schuine streep naar buiten ging: op
  Windows staan er dan backslashes in een manifest, een rapport of een lijst, en dan klopt geen
  enkele vergelijking meer. Elk pad dat naar buiten gaat is nu met schuine streepjes.

## 0.9.26 — het 50-boek, en daarmee alle drie de boeken

De vijfendertig opties uit het 50-boek die nog openstonden, in vier modules: `vijftig_ingest.py`
(groepen A en B), `vijftig_netwerk.py` (C), `vijftig_rechten.py` (D) en `vijftig_media.py`
(F, G en H). Ze zijn te zien met `--vijftig`, `--doelen`, `--rechten` en `--setwerk`. **Daarmee zijn
alle groepen van het 50-boek, het 250-boek én het 500-boek gebouwd.**

* **Ingest, opslag en veiligheid** (A en B). Een droogloop die de kopieerlijst opbouwt zonder één
  byte te schrijven, de keuze van controlesom met een waarschuwing zodra je van SHA-256 afwijkt, te
  kleine of lege bestanden opsporen, twee-persoonscontrole voordat een kaart wordt vrijgegeven,
  kaart-ID-controle met de twee innames naast elkaar, een NAS- of serverbestemming, mappen vooraf
  volgens de conventie, veilig ontkoppelen, twee kaarten tegelijk naar aparte mappen, en een tweede
  controlelaag op blokniveau.
* **Netwerk en cloud** (C). Twintig clouddoelen met per dienst het transport, de mapnaam, een advies
  en **een bron die je kunt nalezen** (Microsoft, Google, Dropbox, Box, Apple, Synology, pCloud,
  MEGA, Nextcloud, ownCloud, AWS, Backblaze, Wasabi, MinIO, Google Cloud). Azure Blob en een eigen
  FTP/SFTP-server staan er met de eerlijke mededeling dat de software dat nog niet doet en waarom.
  Verder een uploadvenster, versleutelde upload, uploadbewijs per bestand en een netwerkshare als
  bestemming.
* **Accounts en rechten** (D). Eigen rollen samenstellen uit losse rechten (was gedeeltelijk, nu
  af), een tweede factor met blokkade, wachtwoordverloop, tijdgebonden toegang tot draaidagen en
  uren, een gastaccount dat alleen mag lezen, productietoewijzing per gebruiker en rechten per
  productie (was gedeeltelijk, nu af). Gebouwd op `accounts.py` en `accounts_sleutels.py` in plaats
  van ernaast.
* **Media en set** (F, G en H). Proxykeuze, contactsheets per kaart, geluids- en metadatacontrole,
  reviewupload, automatisch hernoemen, werkbon per kaart, draaidag-afvinklijst, terugkoppeling naar
  de set, sjablonen per klant, automatisch bijwerken, instellingen exporteren en een diagnosebundel.
  Geen uitspraken over beeldinhoud: contactsheets blijven plannen met tijdstippen en een ontbrekend
  geluidsspoor heet "onbekend" in plaats van "stil".
* **Narekening.** Van alle vier de modules klopten de optienummers precies tegen het kaartbestand.
  Deze keer is vóór het toevoegen van de vlaggen eerst gecontroleerd dat geen van de twaalf nieuwe
  namen al bestond — dat misging in de vorige ronde met `--klant`, en dat kostte de hele
  opdrachtregel.
* **De laatste vier open plekken zijn dichtgemaakt.** De teller stond op vier opties uit het
  500-boek zonder statusregel: 198 Archiefindex, 268 Sessietimeout, 277 Noodtoegang en 315
  Reserveschijf. Drie ervan bleken hetzelfde onderwerp te zijn als werk dat al af was — de
  archiefindex, het sessiebeheer en de noodtoegang zitten in `opslag_archief.py` en
  `accounts_sleutels.py` — en hebben nu een regel die eerlijk naar die functie verwijst.
  `Reserveschijf` bestond nog niet en is gebouwd als `opslag_archief.reserveschijf`: hij kiest de
  meest recent geteste reserve, meldt versleten of nooit geteste schijven, en weigert te adviseren
  als er geen bruikbare reserve is — een reserve die je niet getest hebt is geen reserve.
* De teller in `docs/voortgang.md` gaat naar **af 628 · gedeeltelijk 20 · open 0**.

## 0.9.25 — het 250-boek is af

De laatste vijf groepen van het 250-boek, samen zesenzeventig opties: `klant_samenwerking.py`
(groep K), `kiosk_behuizing.py` (groep L), `beheer_support.py` (groep M),
`koppelingen_software.py` (groep N) en `bedrijfsvoering.py` (groep O). Ze zijn te zien met `--samenwerking`,
`--kiosk`, `--beheer`, `--koppeling` en `--bedrijf`. **Daarmee zijn alle vijftien groepen van het
250-boek gebouwd.**

* **Klant en goedkeuring** (K). Klantportaal, goedkeuring met een echt goedkeuringsbewijs,
  klantopmerkingen per tijdcode, leverings- en serviceafspraken per klant, voorrang, geschiedenis,
  contactpersonen, kosten per productie, feedback, een statuspagina, meldingen, vertrouwelijkheid,
  een geheimhoudingsbevestiging en klantspecifieke naamgeving.
* **Kiosk, behuizing en stroom** (L). Kioskmodus met een onderhoudsuitweg, knoppen die groot genoeg
  zijn voor handschoenen (omgerekend naar millimeters), een statuslampje dat de zwaarste toestand
  volgt, een geluidssignaal als echt WAV-bestand, voedingscontrole met overbrugtijd, nette afsluiting
  voordat de stroom valt, temperatuur en luchtstroom, een behuizingsplan, kabelcontrole, autostart
  als echte systemd-dienst, onderhoudsmodus met vervaltijd, staand scherm, aanraakkalibratie,
  bediening zonder toetsenbord, nachtmodus en het stroomverbruik in kWh en kosten.
* **Beheer en support** (M). Bijwerken met terugrol, een updatekanaal, bijwerken buiten draaidagen,
  een zelftest, een diagnosebundel, een foutcode verklaren, hulp zoeken, sneltoetsen,
  vervangingsadvies, instellingen terugzetten, een proefomgeving, serviceverzoeken, herstel van
  instellingen, machinegebeurtenissen, een lezer overschakelen en een werkstation keuren tegen echte
  eisen. `onderhoud.py` is met rust gelaten en waar het kon hergebruikt.
* **Koppelingen** (N). Een montagemap met geldige FCP7-XML, een asset-import met MAM-kolommen,
  montagebins, tijdcode met echte frames-omrekening, een leeg project, een 3D-LUT als echt
  .cube-bestand, ondertiteling als SRT, een planningstool inlezen, een weekrapport als
  RFC822-bestand, een statuskaart, een melding voor een teamkanaal, een agenda als iCalendar, een
  backuptaak, een wachtwoordkluis en een cameratools-rapport.
* **Bedrijfsvoering** (O). Prijslijst per dienst, kosten per draaidag, pakketten met het echte
  voordeel, een maandabonnement, een licentiemodel, een proefperiode, een servicecontract,
  storingafspraken op urgentie, een verzekeringsbewijs, oplevering aan de eindklant,
  capaciteitsplanning met het jaar waarin een tweede machine nodig is, onderscheidend vermogen, een
  opleidingsplan en een demonstratiemodus. Bedragen komen uit de invoer of uit `tarieven.py` en
  `commercie.py`; de module verzint ze niet.
* **Narekening.** Van alle vijf de groepen klopten de optienummers precies tegen het kaartbestand
  van de optieboeken. De functies zijn daarnaast met de hand aangeroepen.
* De teller in `docs/voortgang.md` gaat naar **af 604 · gedeeltelijk 22 · open 22**.

## 0.9.24 — 250-boek groepen F tot en met J

Vijf modules erbij, samen zevenenzeventig opties: `accounts_sleutels.py` (groep F),
`controle_naleving.py` (groep G), `opleverrapport.py` (groep H), `media_preview.py` (groep I) en
`werkproces_planning.py` (groep J). Ze zijn te zien met `--sleutels`, `--naleving`,
`--opleverrapport`, `--media` en `--werkproces`.

* **Sleutels en beveiliging** (F). Een sleutelhanger of pincode uitgeven en aanmelden, sessies tonen
  en op afstand beeindigen, rechten op een tijdvenster en per machine, vergrendeling bij
  inactiviteit, een sleutelregister met intrekken, een beveiligde gegevensmap, een back-up van
  accounts, noodtoegang, roigeschiedenis, en een machinegebonden licentie met overdracht. Gebruikt de
  bestaande rollen en rechten uit `accounts.py` in plaats van ze opnieuw te verzinnen.
* **Naleving** (G). Een dagzegel op het logboek, doorsturen naar een centrale logserver,
  bewaarplicht, een verklaring van herkomst, een persoonsgegevensregister, toegangs- en
  wijzigingsrapporten, bestandshistorie, hercontrole op verzoek, een digitale handtekening, een
  productie verzegelen, het beoordelen van een land, een verzekeringsbewijs, zoeken in het logboek en
  het bundelen van foutmeldingen.
* **Opleverrapport** (H). Rapporten in eigen huisstijl en in klantstijl, een samenvatting van een
  pagina, leveringsnota, schijflabel, QR-label, maand- en jaaroverzicht, bewijs van upload,
  verzendrapport, fotorapport, PDF en spreadsheet, automatisch versturen, uitzonderingenrapport en
  een voorblad met samenvatting. De bestanden worden echt weggeschreven.
* **Media en preview** (I). Proxy's volgens specificatie, tijdcode-overlay, audio-normalisatie,
  contactsheets, posterframes, kleurmetagegevens, HDR-scheiding, framerate-controle, resolutiemix,
  lengtecontrole, geluid koppelen, transcriptietaken, reviewversies, watermerken, inventarisatie,
  slimme thumbnails en formaat omzetten. **De software leest geen videobeeld uit**: wat niet vast te
  stellen is heet "onbekend" — bij HDR-scheiding staat er letterlijk bij dat een ontbrekend signaal
  geen bewijs is.
* **Werkproces** (J). Draaidagplanning, setformulier, kaartnummers uitgeven, statusbord,
  terugkoppeling naar de set, wachttijd voorspellen, draaiboek koppelen, verdelen over machines,
  takenlijst, verantwoordelijke per kaart, defectlogboek, notities, proefdraaien, inwerkmodus, een
  productie afsluiten en heropenen met reden, en een sjabloon per klant.
* **Narekening.** Van elke module zijn de optienummers tegen het kaartbestand van de optieboeken
  gelegd: alle vijf klopten ze precies, zonder ontbrekende of te veel gebouwde opties. De functies
  zijn daarnaast met de hand aangeroepen; die gaven echte uitkomsten (een machinegebonden licentie,
  een echte sleutel, een framerate-afwijking, een bundeling van meldingen).
* De teller in `docs/voortgang.md` gaat naar **af 558 · gedeeltelijk 22 · open 68**.

## 0.9.23 — de eerste vijf groepen van het 250-boek

Vijf modules erbij uit het 250-boek, samen zeventig opties: `cameras_kaarten.py` (groep A),
`ingest_prestaties.py` (groep B), `opslag_archief.py` (groep C), `netwerk_verbindingen.py` (groep D)
en `cloud_synchronisatie.py` (groep E). Ze zijn te zien met `--kaarten`, `--prestaties`, `--opslag`,
`--verbindingen` en `--cloudsync`.

* **Camera's en kaarten** (A). Cameraprofielen per merk met de verwachte mapstructuur, het kaarttype
  uit de echte mappen en bestanden (met het bewijs erbij, en "onbekend" als er niets sterk genoeg is),
  kaartsets per camera, een echt serienummerregister, formaatcontrole op de bestandskoppen,
  kaartgeschiedenis, verloren bestanden tegen het manifest, dubbele opnamen, gaten in de
  clipnummering, klokafwijking, RAW en proxy scheiden, audiobronnen, drone- en actioncam-profielen,
  twee lezers als controle, de uitsluitlijst, de doelstructuur, firmware en opnamelocatie uit de
  metagegevens, en het wisselen van kaarten op een draaidag.
* **Ingest-prestaties** (B). Netwerkopslag als eerste kopie, procesprioriteit (nice en ionice, met
  wat er werkelijk staat), overnemen op een tweede machine, en het leespatroon met een echte meting
  van de blokgrootte.
* **Opslag, RAID en archief** (C). RAID-1 met de bruikbare ruimte van de kleinste schijf, een
  archiefschijf alleen na goedkeuring, een LTO-catalogus, bewaarbeleid per productie, opslaglabel,
  mapstructuur per klant, een echte archiefindex, maandrapport, schijfvergelijking, het monitoren van
  behuizingen, hercontrole na een jaar, terugzetten uit het archief, een quarantainemap, meerdere
  archieflagen en vaste stationsletters.
* **Netwerk en verbindingen** (D). Netwerkcontrole vooraf met een proefbestand, SMB/NFS/SFTP,
  doorvoer echt gemeten en naast de verwachting gelegd, verbindingsherstel met oplopende wachttijd,
  routekeuze, bandbreedteverdeling, VPN, een netwerklogboek, wifi afraden, een tweede locatie,
  Wake-on-LAN (een echt magic packet van honderdtwee bytes), de status van een netwerkschijf,
  serverprioriteit, meerdere bestemmingen, de traagste netwerklaag en de verbindingskwaliteit.
* **Cloudplatformen en synchronisatie** (E). Zeventien opties over extra synchronisatiediensten,
  S3-voorinstellingen, het spiegelen van de mapstructuur, de uploadvolgorde, uploaden na goedkeuring,
  de uploadgeschiedenis, dubbele uploads, de opslaglimiet, versleuteld verzenden, cloudopruiming,
  deelbare links, een dagrapport, hervatten na een storing, een nachtvenster, accounts per klant,
  een cloudcontrole en een spoedupload.
* **Bij de narekening bleek één bouwer optie 15 opnieuw te hebben gebouwd**, die al af was
  (uitsluitlijst per camera). De functie staat er nu dubbel; aan de telling verandert niets en de
  optie blijft eenmaal op af staan.
* De teller in `docs/voortgang.md` gaat naar **af 499 · gedeeltelijk 22 · open 127**.

## 0.9.22 — kwaliteit, contracten, bewijsstukken, continuïteit en archief

Vijf modules erbij, samen vierenzeventig opties: `kwaliteit.py` (groep U, 401-420),
`contracten.py` (groep W, 441-460), `bewijsstukken.py` (de openstaande rapport- en bewijsopties van
groep J, 181-200), `continuiteit.py` (groep X en Z) en `archief.py` (groep V, 422-440). Ze zijn te
zien met `--kwaliteit`, `--contracten`, `--bewijsstukken`, `--continuiteit` en `--archief`.

* **Kwaliteit** (U). Unit-, integratie-, rook-, acceptatie-, stress- en regressietests, een testset
  met echte media (grote kaart, kleine bestanden, veel bestanden, lange namen, vreemde tekens, lege
  en beschadigde bestanden), een langzame kaart nagebootst, een echte snelheidsmeting,
  terugleescontrole tegen het manifest, en foutinjectie die de software moet opmerken.
* **Contracten** (W). Afspraken, bewaar- en uitleverplichting, aansprakelijkheid, verzekering,
  garantie, klachtenprocedure, escalatiepad, responstijden, onderhoudsvenster, wijzigings- en
  releasebeleid, bewaartermijnen per klant, verwijderbewijs, meldplicht bij een datalek en een
  jaarlijkse evaluatie. Termijnen en bedragen zijn invoer: de module verzint geen juridische feiten.
* **Bewijsstukken** (J). Afleverbewijs per draaidag, hash-lijsten als spreadsheet (puntkomma,
  UTF-8-BOM) en als PDF, leveringsnota, weekrapport, uitzonderingen- en fotorapport, schijflabel,
  QR-label, inventarislijst, onderhoudsrapport en controlebewijs.
* **Continuïteit** (X en Z). De overbrugtijd van een noodstroomvoorziening uit gemeten verbruik en
  accucapaciteit, een back-up van instellingen en logboek die echt wordt weggeschreven en teruggelezen,
  een hersteltest in een proefmap, en de toekomst: grotere volumes, snellere netwerken, 8K en HDR
  getoetst tegen echte eisen, plannen voor transcriptie, beeldherkenning en scènedetectie, een
  koppelvlak dat de echte opdrachten van het programma als contract oplevert, en mobiele en
  afstandstoegang. Wat nog niet gebouwd is draagt `gebouwd=False` in plaats van een belofte.
* **Archief** (V). Archiefopdracht naar de cloud (en weigert een opdracht zonder projectnaam),
  archieflabel, wettelijke bewaarplicht met de datum waarop iets weg mag, einde-project-archivering
  met een controle vooraf, archiefrapport en -melding, archiefruimte met waarschuwing, en een
  archiefbeleid dat de termijnen per soort materiaal toetst.
* **Narekening in plaats van napraten.** Van elke module is nagegaan dat de optienummers precies
  kloppen, dat `beschrijf()` gevuld is en dat de functies echt werk doen in een proefmap — inclusief
  de weigeringen: een back-up schrijft nergens anders dan in de opgegeven map en een archiefopdracht
  zonder projectnaam wordt geweigerd.
* De teller in `docs/voortgang.md` gaat naar **af 447 · gedeeltelijk 22 · open 179**.

## 0.9.21 — herstel, bediening, commercie en opleiding (500-boek 322-400)

Vier modules erbij, samen vijfenzestig opties: `herstel.py` (groep Q, 322-340), `bediening.py`
(groep R, 341-360), `commercie.py` (groep S, 364-380) en `opleiding.py` (groep T, 381-400). Ze zijn
te zien met `--herstel`, `--bediening`, `--commercie` en `--opleiding`.

* **Herstel** (Q). Wat er na een storing nog staat en waar het werk hervat wordt, op grond van het
  voortgangsjournaal: stroomuitval, een kaart die plots wegvalt, een volle schijf met het tekort in
  leesbare maten, leesfouten per blok, netwerk- en cloudstoringen, een geblokkeerd account, een
  beschadigde administratie, een gedeeltelijke upload, een antivirusblokkade en een losgeraakte
  schijf. Wat niet vast te stellen is heet "onbekend" en wordt niet verzonnen.
* **Bediening** (R). Sneltoetsen, een donker en een licht thema waarvan het contrast echt wordt
  gemeten (WCAG-verhouding), grote letters, een kleurenblindvriendelijk palet, spraak-, aanraak-,
  muis- en toetsenbordbediening (met de 44-puntsgrens voor aanraakdoelen), voortgang, uitleg,
  foutmeldingen in gewone taal, ongedaan maken, bevestigingsvensters, schermafdruk en logboekexport.
* **Commercie** (S). Abonnement, jaarlicentie en eenmalige licentie naast elkaar met het omslagpunt,
  proefperiode, servicecontract en -afspraken, meerwerk, kosten per terabyte, tarief per upload en
  per draaidag, staffelkorting, een offerte (btw geleend uit `tarieven.py`), winstberekening en een
  groei- en investeringsplan met terugverdientijd.
* **Opleiding** (T). Handleidingen, quickstart, draaiboek voor de instructiefilm, een spiekbriefje
  dat uit de echte opties van het programma wordt opgebouwd, stickertekst met vaste regelbreedte,
  oefenomgeving en testset, veelgestelde vragen met bron, foutcode-uitleg, checklists, rollen-uitleg
  uit `accounts.py`, release notes uit het echte CHANGELOG en een demonstratiedraaiboek.
* **Wat de bouwers beweerden is nagerekend, niet nagepraat.** De functies zijn met de hand
  aangeroepen (schijf vol, gedeeltelijke upload, contrast, foutmelding, licentievergelijking,
  foutcode, release notes) en één fout is daarbij gerepareerd: een tekort van 40 MB werd als
  "0,0 GB" getoond, nu als "38,1 MB".
* De teller in `docs/voortgang.md` gaat naar **af 373 · gedeeltelijk 22 · open 253**.

## 0.9.20 — onderhoud en levensduur (500-boek 301-320)

`onderhoud.py` is nieuw: de negentien opties van groep P, te zien met `--onderhoud` en te gebruiken
met `--onderhoud schijf|test|keuring`.

* **Tellen en meten** (303, 304, 307, 308, 316). De draaiuren komen van de schijf zelf, met de grens
  van 43.800 uur (vijf jaar continu) erbij. Het geschreven volume per schijf komt uit de
  geschiedenis, in TB volgens beide maten (1000⁴ en 1024⁴) zodat daar geen verwarring over blijft.
  De lees- en schrijfsnelheid worden echt gemeten, met een `fsync` erachteraan; een kabel die meer
  dan dertig procent onder het gemiddelde blijft, wordt als verdacht aangemerkt.
* **Een echte schijftest** (306): een proefbestand van 64 MB wegschrijven, teruglezen en vergelijken,
  daarna opruimen. Bestaat de map niet, dan weigert de test in plaats van ergens anders te schrijven.
* **Vastleggen en herinneren** (309-313): de firmwareversie van de schijf, de vergelijking met een
  opgegeven laatste versie (met de bron erbij; zonder opgave zegt de software dat er niets te
  vergelijken valt), een terugrolplan dat de vorige stand bewaart, een onderhoudslog als JSON-regels
  dat een afgebroken schrijfactie overleeft, en een herinnering op grond van dat log.
* **De jaarlijkse kant** (314, 317-320): de kastlijst met de vijf reserveonderdelen waarvan drie
  noodzakelijk, stofvrij houden, de reinigingstermijn, de jaarlijkse keuring als afvinklijst van acht
  punten, en de afschrijving — lineair met een restwaarde, waarbij de som van de jaarlijkse bedragen
  precies uitkomt op aanschaf min restwaarde.
* **Wat al goed was wordt niet overgedaan.** Opties 301, 302 en 305 leunen op het bestaande
  `drive_health.py` in plaats van er een tweede waarheid naast te zetten.
* **Eerlijk over de grens.** Optie 310 (firmware bijwerken) staat op gedeeltelijk: de vergelijking
  werkt, maar de software haalt zelf geen firmware op en installeert hem niet — dat gaat met het
  gereedschap van de fabrikant.
* De teller in `docs/voortgang.md` gaat naar **af 308 · gedeeltelijk 22 · open 318**.

## 0.9.19 — de controles, de tijd en de hardware (500-boek 201-300)

Deze uitgave bundelt drie ronden werk: groep K (controles en verificatie, 201-220), groep L (tijd,
planning en vensters, 221-240) en groep O (hardware-uitbreidingen, 281-300), samen zestig opties.

> De tussenliggende nummers 0.9.17 en 0.9.18 zijn nooit verschenen: het publiceren van een uitgave
> viel in de pijplijn om met `HTTP 403: Resource not accessible by integration`. De software en de
> proefopstelling waren daar niet de oorzaak van: de standaardrechten van het GitHub-token in deze
> repo stonden op alleen-lezen en zijn hierna op schrijven gezet. Alles wat onder 0.9.17 en 0.9.18
> stond zit in deze uitgave, plus de reparatie van de zomertijd hieronder.

### `verificatie.py` — de controles van groep K (201-220)

Aan te roepen met `--verificatie` en een van de woorden `lijst`, `digest`, `vergelijk` of
`nummering`.

* **Vijf controlesommen** (201-205): SHA-256 en SHA-512 uit de standaardbibliotheek, CRC32 via
  `zlib`, en BLAKE3 en XXH3 zodra het pakket `blake3` respectievelijk `xxhash` op de machine staat.
  Staat het pakket er niet, dan zegt de software dat met de reden en de bron in plaats van een
  verkeerde uitkomst te geven. De getoetste waarden komen uit FIPS 180-4 (de bekende uitkomst van
  `abc`), niet uit de functie zelf.
* **Vergelijken en tellen** (206-216): grootte, tijdcode, aantal bestanden, bitvergelijk byte voor
  byte, leesfouten per blok, onverwachte bestandstypes, gaten in de clipnummering, dubbele hashes en
  een volledige mapvergelijking die elk verschil benoemt.
* **Bewijs en administratie** (217-220): teruglezen na het kopiëren, een steekproef van de eerste en
  de laatste bestanden, oude hashlijsten hergebruiken, en een periodieke hercontrole per kaart.
* Alleen wat de software werkelijk leest komt in de uitslag: een tijdcode of cameranaam die niet in
  de bestandskop staat heet "niet in dit bestand" en wordt niet verzonnen.

### `vensters.py` — tijd, planning en vensters (221-240)

Aan te roepen met `--venster`.

* **Vensters** (221-223, 233-234): een uploadvenster, een nachtvenster en een weekendvenster, met
  een venster dat over middernacht loopt. Daarnaast stille uren en een meldingsstilte, zodat er
  tijdens het draaien niets afgaat. Te zien met `--venster lijst` en `--venster nu`.
* **Planning** (224-226, 236-238): de draaidag met een afvinklijst per kaart, de week van maandag
  tot zondag en de maand met alleen de draaidagen. In- en uitvoer als CSV met puntkomma's, en een
  echt agenda-bestand (RFC 5545) waarmee de innames in een agenda komen te staan.
* **Klok** (227-231, 239-240): herinneringen voor taken die blijven liggen, deadlinebewaking,
  aftellen, een schatting van de duur en van de wachttijd, de Nederlandse feestdagen (Pasen volgens
  het algoritme van Meeus/Jones/Butcher, Koningsdag die naar de 26e wijkt als de 27e een zondag is)
  en de zomertijd.
* **Onderbreken** (232, 235): pauzeren en hervatten zonder verlies, plus een herstartbeleid met een
  oplopende wachttijd. Dat beleid is gebouwd en getoetst, maar de wachtrij gebruikt het nog niet bij
  het opnieuw proberen: optie 235 staat daarom op gedeeltelijk.
* **De zomertijd valt terug op de EU-regel.** Op Windows zit er geen tijdzonedatabase bij Python,
  waardoor `zoneinfo` het `Europe/Amsterdam` daar niet kan laden en drie tests in de pijplijn omvielen
  met "de tijdzonebestanden ontbreken". `vensters.py` gebruikt nu de echte tijdzone als het kan en
  anders de regel uit Richtlijn 2000/84/EG (laatste zondag van maart 01:00 UTC tot de laatste zondag
  van oktober 01:00 UTC), met eigen tests op precies dezelfde overgangen.

### `hardware.py` — hardware-uitbreidingen (281-300)

Aan te roepen met `--hardware` en `--hardware-controle`.

* **Per stuk de aansluiting, het aandachtspunt en de bron.** Bijvoorbeeld: een barcode-scanner zet
  je in de toetsenbordmodus en sluit je af met Enter, dan is er geen koppeling nodig; een muis in
  een kast wordt een trackball of aanraakpad, want een muis heeft ruimte nodig.
* **De software kijkt wat er echt hangt.** `--hardware-controle` leest de invoerapparaten
  (`/dev/input`), de usb-apparaten, de voedingen, de warmtesensoren, de ventilatoren, de
  beeldschermen (`drm`) en de schijven van de machine. Wat er niet is, heet "ontbreekt"; wat het
  systeem niet aanbiedt, heet "niet te controleren" — nooit stil goedgekeurd.
* **Eerlijk over wat de software niet doet.** Een labelprinter en een statuslamp vragen een eigen
  aansturing per merk: die twee opties staan daarom op gedeeltelijk en niet op af.

De teller in `docs/voortgang.md` staat na deze uitgave op **af 290 · gedeeltelijk 21 · open 337**.

## 0.9.16 — het versienummer in de kop

De kop van het dashboard meldde nog **v0.9.12** terwijl de releases al bij 0.9.15 waren. Dat is te
zien op elke schermafdruk en het is misleidend: wie een oud bouwsel heeft, ziet niet welk nummer er
loopt.

* het versienummer staat nu op 0.9.16 en loopt mee met de badge en de kop van het CHANGELOG;
* een test bewaakt dat: het nummer in de software, de badge in de README en de bovenste sectie van
  het CHANGELOG moeten gelijk zijn, elk versienummer mag maar één keer voorkomen en de nieuwste
  staat bovenaan;
* de uitsnede van het instellingenscherm wordt berekend uit de echte plaats van het kanalenblok in
  plaats van geraden, zodat het kanaal-per-gebeurtenis-veld ook in beeld staat.

## 0.9.15 — de kanalen in beeld

De software verandert niet, de beelden wel. In 0.9.14 viel de schermafdrukronde om op de regel die
proefgegevens in de meldingsvelden zet: die variabelen bestaan pas nadat het instellingenscherm is
getekend, en de ronde zette ze er eerder neer. De schermafbeeldingen liepen daardoor tot en met het
gebruikerscherm en stopten daarna.

* het instellingenscherm wordt gezet vóór de proefgegevens erin gaan, en elk veld wordt defensief
  ingevuld (`getattr`), zodat een scherm dat al is opgeruimd de ronde niet meer laat vallen;
* er is een tweede beeld van onderaan het instellingenscherm bij het kanalenblok, zodat de
  veertien kanalen en de kanaalkeuze per gebeurtenis te zien zijn;
* het logboek van de ronde eindigt met het aantal gemaakte schermen en waarschuwt als dat er minder
  zijn dan verwacht;
* de beelden staan in de repo (`docs/screenshots`) en gaan zo ook mee op de opstartschijf.

Het instellingenscherm zelf was al gemaakt in 0.9.14 (`KeyError: 'notify_on_ready'`).

## 0.9.14 — het instellingenscherm weer open

0.9.13 ging de deur uit met een fout die de pijplijn niet zag: het instellingenscherm opende niet
meer (`KeyError: 'notify_on_ready'` — de nieuwe schakelaar stond wel in de lijst van het scherm maar
niet in de variabelen). De schermafdrukstap viel daardoor om, maar die staat op `continue-on-error`,
dus de keten bleef groen en de release ging door. Terecht dat dat opviel.

Wat er nu anders is:

* de schakelaar bestaat, dus het scherm opent weer;
* de **opstarttest opent elk scherm van de beheerder** en laat de pijplijn vallen als er één niet
  meer opbouwt — dat had deze fout meteen gevangen;
* een **contracttest op de broncode** toetst dat elke sleutel die het instellingenscherm opvraagt
  bestaat, dat elke bewaarde sleutel een echte instelling is en dat er geen venstervariabelen
  zonder instelling zijn (op de host is er geen tkinter, dus dit is de enige plek waar dat te
  toetsen is);
* de schermafdrukronde telt aan het eind hoeveel schermen er echt gemaakt zijn en waarschuwt als
  dat er minder zijn dan verwacht;
* het instellingenscherm wordt nu met proefgegevens vastgelegd (kanalen, server, ontvanger,
  kanaalkeuze per gebeurtenis), plus een tweede beeld onderaan het scherm bij de kanalen.

## 0.9.13 — het netwerk en de meldingen

Twee groepen uit het 500-boek erbij: **H (netwerk en verbindingen, 141–160)** en
**I (meldingen en kanalen, 161–180)**.

**Netwerk (`netwerk.py`).** Twintig regels: negen doorvoersoorten (1 GbE tot 25 GbE, Wifi 6 en 7,
USB 3.2, USB4/Thunderbolt 4, eSATA) en elf protocollen (SMB, NFS, AFP, FTP, FTPS, SFTP, WebDAV,
S3-API, iSCSI, VPN, een directe kabel). Per regel de nominale én de praktijkdoorvoer, de
versleuteling, het advies, de grens en een bron. De echte toepassing:

* `--netwerk tijd` rekent de overdrachtstijd uit met de praktijkdoorvoer en de productiefactor van
  het protocol; voor een protocol is `--netwerk-link` de verbinding eronder verplicht — zonder die
  weigert de software te rekenen in plaats van te gokken;
* `--netwerk toets` leest de netwerkkaarten van de machine waarop je draait (`/sys/class/net` op
  Linux, `Get-NetAdapter` op Windows) en meldt eerlijk wat niet te controleren viel;
* `--netwerk controle` schrijft een proefbestand naar de bestemming en meet wat er werkelijk
  langskomt. Onder een derde van de verwachting heet dat `let op`, met de reden erbij. Dezelfde
  drempel als bij de kaartlezer, zodat traag overal hetzelfde betekent.

**Meldingen (`notifications.py`).** Van twee kanalen naar veertien: sms via CheapConnect, e-mail via
SMTP (standaardbibliotheek), Slack, Microsoft Teams, Telegram, Signal, WhatsApp, een
bureaubladmelding, een geluidssignaal, een statuslampje, een webhook, een RSS-feed, een
Windows-melding en een logboekregel. Zes gebeurtenissen met elk een eigen kanaal
(`notify_kanalen`): dag- en weeksamenvatting, bij een fout, bij gereed, bij een volle schijf en bij
stilstand tijdens een ingest. De kanalen die het zonder sleutel doen worden echt verstuurd; de
kanalen die een sleutel of apparatuur vragen zeggen wat er mist in plaats van te doen alsof er iets
verstuurd is. `--melding test` stuurt een proefbericht.

De gebeurtenissen hangen aan echte paden: de foutmelding bij een mislukte controle en bij een
ingest met leesfouten, "gereed" na een ingest zonder fouten (standaard uit: één per kaart),
de volle schijf bij het vollopen van een bestemming en de inactiviteitswacht die één keer meldt als
er tijdens een ingest niets gebeurt.

**Eerlijk op gedeeltelijk:** Signal (geen officiële koppeling), WhatsApp Business (Cloud
API-token en goedgekeurde sjablonen nodig), het statuslampje (vraagt een relais in een kast), en de
bureaublad- en Windows-melding (de aanroep en de foutafhandeling zijn getest, maar de melding zelf
is zonder bureaublad niet na te gaan).

Verder: `--netwerk` en `--melding` in de opdrachtregel, de nieuwe velden in het
instellingenscherm, een exitcode die de uitkomst doorgeeft (0 in orde, 1 let op, 2 fout), en de
onderdelenlijst en het ontwerp opnieuw gegenereerd. 499 tests.

# Wijzigingen

## 0.9.12 — het materiaal naar de post, en de matrix van systemen

Twee groepen uit het 500-boek: software in de postproductie (61–80) en besturingssystemen en
platforms (121–140). Veertig opties.

- **Twintig postproductieprogramma's in `postproductie.py`** (`--postproductie-lijst`), met per
  programma de mapstructuur die het verwacht en het overdrachtsbestand. `--postproductie-post NAAM
  --bron <gecontroleerde kopie> --post-doel <map>` zet het klaar vanuit het manifest.
- **Het overdrachtsbestand is wat de software eerlijk kan maken**, en dat is een bewuste keuze:
  voor de montageprogramma's (Premiere, Resolve, Final Cut) een **OpenTimelineIO**-bestand met
  `source_range: null` — dat betekent in OTIO "de hele media", dus het programma haalt de lengte uit
  het bestand zelf. Een duur, tijdcode of beeldsnelheid invullen zou een verzonnen knipbestand
  opleveren: die staan niet in het manifest en de software leest de media niet uit. Voor Avid een
  echte **ALE** met de logkolommen (de tijdkolommen staan er leeg in, met de reden in de LEESMIJ);
  voor de overdrachts- en beheerprogramma's een **inventaris** met per bestand de naam, het pad, de
  grootte en de SHA-256 uit het manifest.
- **Livegrade krijgt de kleurinformatie per clip uit het materiaal zelf**: de software zoekt de
  lookbestanden naast de clip (`.rmd`, `.cdl`, `.cube`, `.look`, `.lut`, `.3dl`) en zet per clip op
  een rij welke er zijn — geen aanname, maar wat er staat.
- **Celtx leest een draaiboek** in de open Fountain-indeling (`--script`): de scènekoppen komen
  naast het materiaal te staan, zodat een clip aan een scène te koppelen is. Vindt hij geen
  scènekoppen, dan zegt hij dat in plaats van stilte.
- **Vimeo en YouTube blijven op gedeeltelijk.** De titel, de omschrijving, de zichtbaarheid en de
  bestandenlijst worden klaargezet (`upload.json`), maar het uploaden zelf vraagt een account en een
  sleutel van Tom. Dat staat er ook zo bij — de software doet niet alsof.
- **Elke overdracht krijgt een `LEESMIJ.TXT`** met de bron, de kaart, het aantal bestanden, het
  advies per programma, de grens én de uitleg wat er bewust niet in zit. Een overdracht zonder die
  uitleg is een bestand waar de monteur niet op kan vertrouwen.
- **Twintig systemen in `platformen.py`** (`--platform-matrix`, `--platform NAAM`): per systeem de
  eisen (Python-versie, gegevensmap, waar de kaart verschijnt, de padregels, of het dashboard kan) en
  wat er op dat systeem **niet** kan. Een typefout krijgt een voorstel, en de gebruikelijke
  afkortingen uit de praktijk werken: `pve`, `wsl2`, `m3`, `win11`.
- **`--platform-controle` toetst de machine waarop je draait** en zegt eerlijk wat er niet te
  controleren viel: de pythonversie, of tkinter er is, of er een scherm is, of de gegevensmap
  beschrijfbaar is, of de bestemming hoofdlettergevoelig is (twee namen die alleen in hoofdletters
  verschillen overschrijven elkaar op een bestemming die daar niet op let — precies de fout die deze
  software moet voorkomen) en of de gereedschappen voor de opstartschijf er zijn.
- **De matrix liegt niet over verificatie.** Bij elke regel staat waar hij is nagegaan: de
  Windows-regels in de pijplijn op een echte Windows-machine, de Linux-familie op de machine waar de
  testreeks loopt, en macOS, een container en de Raspberry Pi als "nog niet op een echte machine
  nagegaan". Die vier staan daarom op gedeeltelijk.
- **Ook de documenten bijgewerkt:** het ontwerp noemde vijf modules niet die er al waren (formaten,
  naslag, cloud en de twee nieuwe). Het ontwerp en de onderdelenlijst zijn opnieuw gemaakt en staan
  in deze release.
- 49 nieuwe tests (447 in totaal), waaronder een rondgang langs alle twintig programma's die de
  mappen en het overdrachtsbestand echt aanmaakt, en een test die de OpenTimelineIO-lezer naleest op
  `source_range: null`.

## 0.9.11 — de clouddiensten en de laatste cameramerken

Twee groepen uit het 500-boek: de cameramerken (1–20, waarvan er nog zes open stonden) en de
cloud- en opslagdiensten (41–60). Zesentwintig opties.

- **Twintig cloud- en opslagdiensten in `cloud.py`**, met per dienst de verbinding, de mapnaam en
  waar je op moet letten: `--cloud lijst`. OneDrive, SharePoint, Teams, Google Drive, Dropbox, Box,
  iCloud, Synology C2, pCloud, MEGA, Nextcloud en ownCloud lopen via een synchronisatiemap; een NAS
  via een netwerkshare.
- **`--cloud controle --cloud-map MAP`** kijkt of een bestemming echt is wat hij zegt. Dat is de
  gevaarlijkste fout in deze software: een map die als een synchronisatiemap heet maar niet meer
  loopt, betekent dat je enige kopie stil blijft staan. De controle test het schrijven met een
  proefbestand, zoekt naar sporen van de client en zegt het met zoveel woorden als er niets te zien
  is ("deze map ziet eruit als een gewone map: test de synchronisatie met één bestand").
- **Een eigen S3-client** (`--cloud s3-upload`) voor Amazon S3, Backblaze B2, Wasabi, MinIO en
  Google Cloud Storage: de software ondertekent elk verzoek zelf met AWS Signature versie 4 en
  heeft daarvoor geen extra pakketten nodig. `--cloud-test` schrijft een proefbestand heen en leest
  het terug. Het geheim komt uit de omgevingsvariabele `WERDENS_MEDIA_CLOUD_SLEUTEL`, niet van de
  opdrachtregel.
- **Azure Blob en FTP/SFTP blijven eerlijk op gedeeltelijk.** Azure ondertekent anders dan S3 en
  voor SFTP is een eigen bibliotheek nodig; de software zegt wat er nodig is in plaats van te doen
  alsof het werkt.
- **Vier cameramerken erbij.** Z CAM (herkend aan de merkeigen map `MISC/profile`), Kinefinity
  (aan `.krw`), Vision Research (aan `.cine`) en Aaton (aan de Cantar-bestandsnaam
  `XXnnnn==SSSSSSSStNN==_TT.wav`). Daarvoor is er een nieuwe signaalsoort: extensies die alleen dat
  merk gebruikt (`.krw`, `.cine`) gelden als even sterk bewijs als een mapnaam — een `.mov` of
  `.wav` niet.
- **Panavision en Ikegami blijven op gedeeltelijk**, met de reden erbij: de DXL2 schrijft R3D (dat
  dekt de RED-herkenning al), de Millennium is een filmcamera zonder kaart, en een Ikegami-Editcam
  schrijft op een FieldPak in plaats van een kaart — daar valt geen structuur aan te herkennen.
- **Kleine correctie in bestaand gedrag:** een gewone telefoonkaart in `DCIM/100MEDIA` werd als DJI
  gezien. `100MEDIA` is geen merkeigen map, dus dat telt niet meer mee; de DJI-bestandsnaam doet dat
  wel. Zonder die correctie zou de nieuwe Z CAM-rij er ook op afgaan.
- 24 nieuwe tests (398 in totaal), waaronder de S3-ondertekening tegen een nagebouwde server en de
  toetsingswaarde uit de AWS-documentatie.

## 0.9.10 — de software kent de drager, de functietitel en de branche

Drie groepen uit het 500-boek in één keer: de dragers (101–120), de rollen in een productiehuis
(81–100) en de klanttypen (241–260). Zestig opties, elk met een bron die nagelopen is.

- **`--naslag dragers|rollen|branches|alles`** toont de drie lijsten; dezelfde gegevens zitten in
  `naslag.py` als `DRAGERS`, `ROLLEN` en `BRANCHES`.
- **De drager zegt hoe lang het duurt en waar je op moet letten.** `--kaartsoort "SD UHS-II"` geeft
  de nominale doorvoer (312 MB/s), het bewaaradvies en de verwachte leestijd voor deze kaart —
  en waarschuwt als er ver onder de specificatie van de drager wordt gelezen (trage lezer, USB-2,
  of een kaart die op zijn eind loopt). Van een kaart met een eigen formattering is geen doorvoer
  bekend; dan meet de software de snelheid in plaats van te rekenen.
- **Een gebruiker heeft een functietitel.** Kies uit de twintig titels uit het optieboek (DIT,
  datawranger, kleurist, eindredacteur, …); de titel staat naast de rol op het scherm van de
  gebruikers en in het logboek, is later te wijzigen en hoort bij een van de vier dashboardrollen.
  Een verkeerd gespelde titel wordt geweigerd met een voorstel ("Bedoelde je: Kleurist").
- **`--branche "Bruiloft"`** zet de branche in het manifest en levert de eisen en het advies van
  die branche erbij: omroep "vraag de specificaties van de zender op vóór de draaidag", zorg "neem
  alleen beeld mee, geen gegevens", bruiloft "altijd twee kopieën en de klant zelf laten
  narekenen".
- Elke regel in de drie lijsten heeft een `bron`: de CompactFlash Association, de SD Association,
  NVM Express, LTO, USB-IF, SATA-IO en ARRI voor de dragers, Wikipedia en de NPO voor de rollen,
  en de NPO, Rijksoverheid, de Autoriteit Persoonsgegevens en Wikipedia voor de branches.
- 26 nieuwe tests (374 in totaal).

## 0.9.9 — de formaten op de kaart, niet alleen het merk

- **`--formaten BRON` leest de bestandskoppen en zegt welk beeld- of geluidformaat er werkelijk staat.** Van de twintig formaten uit het 500-boek (21–40) worden er achttien met zekerheid herkend: ARRIRAW, REDCODE, Blackmagic RAW, ProRes 422, ProRes 4444, ProRes RAW, DNxHR, H.264, H.265, AV1, MXF OP1a, MXF OP-Atom, MOV/MP4, AVCHD, WAV/BWF, AIFF, DPX/OpenEXR en TIFF/JPEG-reeksen.
- **Het bewijs staat erbij.** Per formaat noemt de software waar het uit blijkt — de fourcc in de kop (`apch`, `ap4h`, `AVdn`, `avc1`, `hvc1`, `av01`), de magic bytes (`0D0D0DFA` voor MXF, `SDPX` voor DPX, `762F3101` voor EXR, `FFD8FF` voor JPEG) of de mapstructuur — plus de bron waar die ondertekening vandaan komt.
- **Eén .mov is niet hetzelfde als één formaat.** Zegt de kop niets over het beeldspoor, dan meldt de software "container" in plaats van een gok. Zo blijft ProRes niet ongemoeid onder "H.264" hangen en andersom.
- **MXF OP-Atom wordt van OP1a onderscheiden.** Meerdere .mxf-bestanden met dezelfde naam in verschillende mappen zijn samen één opname; de software zegt dan met zoveel woorden dat je nooit één zo'n bestand los mag kopiëren.
- **X-OCN en XAVC staan eerlijk op gedeeltelijk.** X-OCN is alleen als MXF OP1a met de Sony-structuur te herkennen en XAVC is niet van gewone H.264/H.265 te onderscheiden; de software zegt dat in plaats van te doen alsof.
- De formaten staan ook in de kaartherkenning (`--herkenning`) en dus in het manifest van elke ingest, met dezelfde bron per regel.
- 13 nieuwe tests (348 in totaal).

## 0.9.8 — zelf werkruimtes toevoegen aan een rol

- **Een beheerder stelt de werkruimtes van elke rol zelf samen.** In het scherm **Gebruikers** staat onder de gebruikerslijst een kaart **Werkruimtes per rol**: je ziet per werkruimte de naam, de soort, de rollen en de mappen, je vinkt aan wie hem mag gebruiken, en je haalt hem weg. Standaard heeft elke installatie acht werkruimtes (één per scherm) bij de rollen die het recht hebben; die blijven werken zoals altijd.
- **Een eigen werkruimte maken.** Naam, soort scherm (overzicht, innemen, controleren, OneDrive, documenten, instellingen, gebruikers of logboek), en bij innemen ook een bron- en een bestemmingsmap. Zo krijgt een rol bijvoorbeeld een eigen tegel **Bruiloften** die het innamescherm opent met de kaartmap en de archiefmap al ingevuld.
- **Rechten blijven leidend.** Een werkruimte kan een scherm weghalen of hernoemen, maar nooit meer geven dan de rol sowieso mag: een controleur of kijker kan geen innameruimte krijgen (het dashboard weigert dat met een uitleg), en wat een rol niet mag, blijft dicht ook al staat de werkruimte in de lijst.
- **Mappen per werkruimte worden afgedwongen.** Heeft een werkruimte van de rol een bron- of bestemmingsmap, dan weigert het dashboard een ingest die daarbuiten valt ("Deze rol mag niet in … werken. Kies een werkruimte van je rol of vraag een beheerder om die map toe te voegen."). Rollen zonder eigen mappen merken niets van deze grens.
- Elke wijziging komt in het logboek: *werkruimte toevoegen*, *werkruimte-rollen wijzigen* en *werkruimte verwijderen*, met naam en rollen erbij.
- `WerdensMediaIngestDashboard.exe --werkruimtes` toont de hele indeling (naam, soort, rollen, mappen) zonder het venster te openen.

## 0.9.7 — elke rol in beeld, en de weigering in het logboek

- **De schermafdrukronde legt nu alle rollen vast**: beheerder, operator, controleur en kijker, plus het logboek met een geweigerde beheerdersactie. Zo is te zien — en te controleren — wat een account zonder beheerdersrechten wel en niet te zien krijgt.
- **De opstarttest controleert de rollen ook zelf.** De test eist dat een controleur geen ingest, upload of beheerdersterrein ziet, dat een kijker alleen de documenten en het overzicht heeft, en dat een poging van een account zonder rechten als "geweigerd" in het logboek staat. Zonder die regels faalt de test, ook als het scherm er goed uitziet.
- De README toont de vier rollen naast elkaar.

## 0.9.6 — kaartherkenning per merk

- **`--herkenning BRON` vertelt wat voor kaart er in de lezer zit.** De software herkent de structuur aan de mappen, de extensies en de bestandsnaamgeving en geeft dan het advies dat erbij hoort: wat je vooral niet moet weglaten en wat je juist wél kunt overslaan. Elke ingest legt de uitkomst ook in het manifest vast.
- **Zestien structuren met een bron erbij**: Sony (XAVC S/HS, XAVC/XDCAM, XDCAM EX/BPAV), ARRI ALEXA, RED, Blackmagic, Canon (XFVC/CRM), Panasonic en AVCHD, Nikon Z, Fujifilm, Leica, DJI, GoPro, Insta360, Atomos en Sound Devices. Bij elke regel staat de documentatie waar de mappen en extensies vandaan komen, zodat na te gaan is waarom de software iets adviseert.
- **Waar het misgaat, zegt de software het.** RED: losse R3D-segmenten horen bij elkaar en de .RMD bevat de look. Insta360: zonder de .pb-bestanden is niet meer te stabiliseren. Sound Devices: een .SDA-bestand is een niet-afgesloten opname die nog te redden is. Canon, ARRI en Sony: de XML- en ALE-bestanden horen bij het beeld.
- **Herkent de software de kaart niet, dan liegt ze niet.** Er geldt dan het veilige advies: de hele kaart meenemen en niets uitkiezen. Losse extensies als .mov en .xml gelden niet als bewijs, want die komen bij te veel merken voor.
- **Een oversla-filter dat metadata raakt levert een waarschuwing op** in het resultaat van de ingest.
- 30 nieuwe tests, waaronder een nagemaakte kaart per merk, een onbekende kaart en een filter dat een sidecar zou weglaten.

## 0.9.5 — klantoverzicht en klaarzetten voor de administratie

> Van deze uitgave is geen release gepubliceerd: het publiceren gaf een fout van GitHub
> (403, rechten van de pijplijn) op het moment dat de uitgave werd aangemaakt. De inhoud zit
> in 0.9.6 en is daar wel uitgebracht.

- **Klantoverzicht (`--klantoverzicht --rapport-map MAP`).** Per klant per maand wat er is geleverd (opleveringen, kaarten, terabytes) en wat het kost: subtotaal, btw en totaal, met de betaaltermijn erbij. Met `--koers` komen de bedragen er ook in dollars bij.
- **Klaarzetten voor facturatie (`--facturatie-csv BESTAND`).** Eén regel per dienst per klant per maand, puntkomma en UTF-8 met BOM, dus direct in te lezen in Excel of een boekhoudpakket.
- **Koppeling met de boekhouding (`--boekhouding BESTAND`).** Eén regel per factuurpost met klant, periode, omschrijving, aantal, eenheid, tarief, bedrag, btw-tarief, btw-bedrag, totaal en betaaltermijn, plus een totaalregel per klant en maand.
- **Betalingsvoorwaarden.** De betaaltermijn staat in tarieven.json (`betaaltermijn_dagen`, standaard 14) en is met `--betaaltermijn DAGEN` te overschrijven.
- **De grens staat er eerlijk in.** De bedragen gaan over innemen, archiveren en uploaden per terabyte; uren op locatie en voorrijkosten staan niet in een manifest (een draaidag is geen kaart) en moeten er met de hand bij. Dat staat als opmerking onder het overzicht in plaats van stil op nul te blijven.
- 15 nieuwe tests, waaronder de bedragen zelf (tarief × terabytes, btw en totaal) en een controle dat er geen onbedoelde functietekst in het overzicht belandt.

## 0.9.4 — meertalig en in euro en dollar

- **Rapporten in het Nederlands, in het Engels of in beide talen naast elkaar** (`--taal nl|en|beide`), voor het maand-, jaar-, klant-, productie- en kaartrapport, het uploadbewijs en het verzendrapport. Bij `beide` staan de twee talen naast elkaar ("Datum / Date", "Samen / Total"), zodat één stuk naar een Nederlandse en een buitenlandse klant kan.
- **Alle teksten staan in `taal.py`**, met per tekst een Nederlandse en een Engelse versie; twee tests bewaken dat er geen tekst is die maar in één taal bestaat en dat de plaatshouders in beide talen gelijk zijn.
- **Bedragen in euro én dollar.** Met `--koers 1.08` (of `"usd_koers"` in tarieven.json) komen de prijslijst, de kostenberekening en de CSV met een dollarkolom erbij. Zonder koers staat er één regel die zegt dat er geen koers bekend is — de software verzint er geen, want een verkeerde koers in een prijsopgave is erger dan geen koers.
- 23 nieuwe tests.

## 0.9.3 — uploadbewijs en verzendrapport

- **Uploadbewijs (`--uploadbewijs WACHTRIJ`).** Per afgeronde upload staat er waar de kopie in de cloud staat, hoeveel mediabestanden er zijn, wanneer het klaar was, en of die kopie nú nog gelijk is aan het manifest. Staat de map er niet meer of is er iets gewijzigd, dan zegt het bewijs dat met zoveel woorden en waarschuwt het voordat je de SSD-kopie laat vervallen.
- **Verzendrapport (`--verzendrapport WACHTRIJ`).** Elke upload op een rij met klant, productie, kaart, doelpad, omvang, tijdstip en de uitkomst van de controle, plus de mislukte taken met hun fout en het aantal pogingen.
- **Een uploadtaak onthoudt nu waar de kopie terechtkwam**, zodat een bewijs later niet afhangt van het padsjabloon van dat moment; taken van vóór deze versie krijgen met `--onedrive-map` alsnog hun pad, en anders staat er eerlijk "onbekend" in plaats van een gegokt pad.
- **Media en manifest worden apart geteld.** "1 mediabestand(en) en het manifest" in plaats van een getal waarin het manifest als beeldmateriaal meetelt.
- 18 nieuwe tests, waaronder een echte uploadronde naar een OneDrive-map, een gewijzigde cloudkopie en een mislukte upload met drie pogingen.

## 0.9.2 — rapporten

> Deze uitgave bevat ook het werk dat onder 0.9.0 (onderdelenlijst, ontwerp, tellers tijdens de
> ingest) en 0.9.1 (klantportaal) is gebouwd. Die twee kregen geen eigen uitgave: de pijplijn kon
> vanwege een leesrecht op de workflow geen release aanmaken, en dat is hier verholpen.

- **Rapporten uit de manifesteren (`--rapport maand|jaar|klant|productie|kaart|alles`).** Geef met `--rapport-map` een of meer mappen op met gecontroleerde kopieën; de rapporten lezen de manifesteren en tellen wat er werkelijk staat: opleveringen, bestanden, omvang, kaarten, klanten en de periode. Naar het scherm of met `--rapport-uit` naar een markdownbestand, met een samenvatting als json.
- **De klant hoort in het manifest.** `--opdrachtgever "Naam"` zet de klant in het manifest, zodat een klantrapport alleen die klant laat zien (en zo ook op het klantportaal komt te staan). Een manifest van vóór deze versie blijft eerlijk onder "zonder klant" staan in plaats van bij een verzonnen klant.
- Een kapot of ontbrekend manifest wordt overgeslagen en geteld, niet geraden; overgeslagen en mislukte bestanden staan als waarschuwing in het rapport.
- 19 nieuwe tests, waaronder een klantrapport met de juiste totalen, een jaarrapport per jaar en een opdrachtregelronde over een echt archief.

## 0.9.1 — klantportaal

- **Webportaal per oplevering (`--klantportaal KOPIE --klant "Naam"`).** Eén zelfstandige pagina die de klant zonder software opent: welke productie en kaart het is, welke bestanden er zijn met hun grootte en SHA-256, of de kopie opnieuw is nagekeken, een uitleg waarmee de klant het zelf met `certutil` kan narekenen, en een akkoordblok om af te drukken. De pagina werkt zonder internet, zonder javascript en zonder externe bestanden; bestandsnamen en klantnamen kunnen geen html uitvoeren.
- **De oorspronkelijke productienaam blijft bewaard.** Het manifest houdt naast de mapveilige naam ook de naam zoals hij is ingevuld, zodat de klant "Bruiloft Van Dijk" ziet staan en niet "Bruiloft_Van_Dijk".
- 12 nieuwe tests, waaronder een pagina met een kwaadaardige bestandsnaam en het narekenen van elke hash op de pagina tegen het echte bestand.

## 0.9.0 — tellers tijdens de ingest, plus de onderdelenlijst en het ontwerp

- **Aparte tellerweergave tijdens het kopiëren.** Naast de voortgangsbalk staat nu wat er echt gebeurt: `12/48 bestanden · 78,4 GB van 310 GB · 210,5 MB/s · 372s`, plus het aantal leesfouten als die er zijn. De teller wordt acht keer per seconde bijgewerkt, bijgehouden in de werkdraad en pas op de hoofddraad getekend, zodat de ingest nooit vastloopt op het scherm.
- **Onderdelenlijst (`docs/onderdelenlijst.pdf`).** Een concrete bestellijst: per onderdeel het aantal, waarvoor het dient en waar je op moet letten — camera's en kaarten, kaartlezers, innamemachines, opslag en back-up, netwerk, werkplek en stroom, software en licenties, diensten en abonnementen. Met een aanbevolen aanschafvolgorde.
- **Ontwerp (`docs/ontwerp.pdf`).** Uitgangspunten, de opbouw van de software per onderdeel, de gegevensstroom tijdens een ingest in zeven stappen, rollen en rechten, waar de gegevens staan, beveiliging en bewijs, en de grenzen van dit ontwerp.
- Beide documenten staan op de opstartschijf onder `documenten/` en zijn met `python3 tools/make_onderdelenlijst.py` opnieuw te maken.

## 0.8.3 — meldingen bij aanmelden en bij een geweigerde handeling

- **Mislukte aanmelding gaat naar buiten.** Een verkeerd of geraden wachtwoord blijft niet ongemerkt: de beheerder krijgt een bericht met wie het probeerde, de reden en de naam van de machine. Een geslaagde aanmelding wordt alleen gemeld als de beheerder dat zelf aanzet (Instellingen → *Melden bij elke geslaagde aanmelding*).
- **Geweigerde handeling gaat naar buiten.** Probeert iemand iets wat zijn rol niet mag (gebruikers beheren, instellingen wijzigen, wachtwoord opnieuw instellen), dan staat dat niet alleen als "geweigerd" in het logboek maar gaat er ook een bericht uit met zijn rol en wat hij wilde. Uit te zetten met *Melden wanneer iemand iets probeert dat zijn rol niet mag*.
- Een melding mag de app nooit laten vallen: lukt versturen niet, dan staat de reden in de statusbalk en gaat de app gewoon door.

## 0.8.2 — doorvoer per schijf, direct schrijven en de cloudmap

- **Doorvoer per bestemming.** Het resultaat meldt per schijf de gemeten snelheid, het aantal bestanden en het aantal bytes, naast de doorvoer over de hele ingest. Is er te weinig data om iets over de snelheid te zeggen, dan blijft die leeg in plaats van verzonnen.
- **Direct schrijven (`--direct-schrijven`).** De schrijfsysteemcache wordt overgeslagen: elke schrijfactie wacht op de schijf zelf. Langzamer, maar de tussenstand staat dan ook bij stroomuitval op de schijf.
- **De wachtrij op leeftijd.** Taken staan oudste-eerst, met een kolom WACHT die laat zien hoe lang een taak al wacht ("3m", "5u", "2d"); sorteren kan ook nieuwste-eerst of op kaartnummer.
- **De cloudmap per klant, productie en datum.** Een padsjabloon (standaard `{productie}/{kaart}`) bepaalt de mapstructuur in OneDrive; beschikbaar zijn `{klant}`, `{productie}`, `{kaart}`, `{datum}`, `{jaar}` en `{maand}`. Ontbrekende waarden krijgen een nette naam in plaats van een lege map. Elk stuk wordt apart schoongemaakt, zodat een schuine streep in een kaartnummer geen extra mapniveau maakt. In te stellen bij Instellingen.

## 0.8.1 — prijslijst, pakketten en kostenberekening

- **Prijslijst per dienst.** Innemen, archiveren en uploaden per terabyte, uren op locatie, voorrijkosten en de btw staan in een eigen bestand naast de app (`tarieven.json`). Ontbreekt dat bestand, dan gelden de standaardtarieven; een half ingevuld bestand valt per regel terug op de standaard in plaats van een verkeerde prijs te geven. Zichtbaar met `--prijslijst`.
- **Kostenberekening per draaidag.** `--kosten --tb 2 --uren 4 --voorrijkosten --korting 10` geeft een indicatie met de losse posten, de korting vóór de btw en het totaal. Met `--kosten-csv BESTAND` gaat dezelfde berekening als CSV (puntkomma, UTF-8 met BOM) naar de boekhouding.
- **Pakketten.** Een vaste combinatie voor een kleine productie (tot 2 TB en 4 uur) of een grote (tot 8 TB en 10 uur), met de inhoud op de regel. Een draaidag die buiten het pakket valt wordt geweigerd met de uitleg erbij in plaats van stil door te rekenen.
- De Windows-pakketten krijgen de modules die pas tijdens het draaien geladen worden nu expliciet mee (`--hidden-import`), zodat een vers gebouwde `.exe` de planning, tarieven en geschiedenis ook echt kan gebruiken.

## 0.8.0 — beveiliging en bewijs

- **Wachtwoordbeleid.** Een wachtwoord moet na 365 dagen vervangen worden, en de laatste vijf wachtwoorden mogen niet terugkomen. Bij het instellen of wijzigen hoort de gebruiker waarom een keuze geweigerd wordt; bij het aanmelden met een verlopen wachtwoord staat dat in het logboek.
- **Verzegeld logboek.** Elke regel krijgt een eigen zegel: een SHA-256 over de inhoud plus het zegel van de regel ervoor, met het plaatsnummer erin. Aanpassen, tussenvoegen of weghalen is daarmee zichtbaar. Het logboekenscherm meldt of de ketting klopt en bij welke regel het misgaat; regels van vóór deze versie worden geteld in plaats van als vervalsing opgevoerd.
- **Reservebeheerder.** Naast de beheerder kan één reservebeheerder worden aangewezen die de taak kan overnemen; zolang die aangewezen is, kan hij niet verwijderd of uitgezet worden.
- **Hercontrole van bestaande kopieën.** `--verificatieplanning MAP [MAP …] --dagen 30` zoekt zelf uit welke kopieën aan een nieuwe controle toe zijn, oudste eerst, met kaart, productie, leeftijd en aantal bestanden.

## 0.7.4 — instellingen weer in één kolom

- Het instellingenscherm staat weer in één kolom. De tweekoloms opzet uit 0.7.2 paste niet in de vensterbreedte van het dashboard: labels en keuzeteksten werden afgesneden en de buffer-, volgorde- en webhookvelden vielen buiten de kaart. Op één kolom is alles leesbaar; het scherm is langer en schuift, en dat is beter dan tekst die wegvalt.
- De teksten van de keuzelijst zijn kort gehouden en de uitleg staat in één blok onderaan.

## 0.7.3 — koppeling met de draaiplanning

- **Planning inlezen (CSV of ICS).** De software leest de draaiplanning van de zaak: een spreadsheet met puntkomma's (kolommen datum, productie, kaart, operator, klant, bestemming) of een agenda-bestand. Meerdere kaarten per draaidag mogen, gescheiden door een komma of spatie.
- **Kaart-ID en productie worden aangevuld** vanuit de planning zodra je één van de twee invult; wat je zelf hebt ingevuld blijft staan. Zonder duidelijke draaidag zegt de software dat er een keuze nodig is in plaats van te gokken.
- **Draaidag van vandaag** in één oogopslag: het dashboard toont met de knop **Planning inlezen…** de draaidagen van die dag met kaarten, operator en klant; op de opdrachtregel doet `--planning BESTAND --datum 2026-12-15` hetzelfde.
- Regels zonder leesbare datum of zonder productie worden overgeslagen, met de reden erbij; er verdwijnt niets stil.

## 0.7.2 — kortere labels op het instellingenscherm

- Labels en keuzeteksten op het instellingenscherm zijn ingekort zodat ze binnen de kaart passen (tweekoloms opzet, in 0.7.4 teruggedraaid omdat de tekst afgesneden werd).

## 0.7.1 — filterregel van het logboek binnen de kaart

- De filtervelden van het logboek (gebruiker, kaart of productie, actie, vanaf, tot) passen nu binnen de kaartbreedte; de uitleg over de datumnotatie staat bij de knoppen in plaats van tussen de velden.
- Verse schermafdrukken uit de pijplijn van alle dashboardschermen, inclusief Instellingen en Logboek.

## 0.7.0 — de zes blokken van de voortgangslijst

Alle zes blokken die als eerste op de voortgangslijst stonden zijn gebouwd, met tests per blok.

- **Parallelle stromen en buffergrootte.** Een tot acht bestanden tegelijk kopiëren (`--stromen`), met een instelbare lees- en schrijfbuffer van 64 kB tot 64 MB (`--buffer`, 0 = automatisch). Het tempo-plafond geldt voor het geheel en wordt eerlijk over de stromen verdeeld; de rust tussen bestanden vervalt bij meerdere stromen en dat staat als waarschuwing in het resultaat.
- **Bestandsvolgorde.** Klein-eerst (standaard, zodat een preview snel compleet is), groot-eerst of de volgorde van de kaart (`--volgorde`), per machine instelbaar.
- **Schijfcontrole vóór de ingest.** Gezondheid, slijtage, draaiuren, lees- en schrijffouten en temperatuur van beide bestemmingsschijven, met een vervangingsadvies (`nu`, `binnenkort` of `geen`) en een harde melding bij een schijf die op zijn eind loopt. Kan het systeem de cijfers niet geven, dan zegt het resultaat dat eerlijk in plaats van te gokken. `--schijfcontrole` toont het rapport zonder te kopiëren.
- **Temperatuurbewaking tijdens de ingest**, met een instelbare grens; de hoogste gemeten temperatuur staat in het resultaat en in het afleverbewijs.
- **Afleverbewijs (PDF) en hashlijst (CSV)** per draaidag: kaart, productie, bestemmingen, het aantal gecontroleerde kopieën, de volledige controlelijst en een veld voor de handtekening van de ontvanger. De PDF wordt zonder extra bibliotheken geschreven en opent in de gewone PDF-lezers; de CSV gebruikt puntkomma's en UTF-8 met BOM zodat Excel het in het Nederlands direct goed opent. `--bewijs MAP` schrijft beide na de ingest.
- **Het resultaatscherm in het bewijs.** Het dashboard legt het resultaat vast en zet dat beeld in het afleverbewijs; lukt dat niet, dan staat de reden in het bewijs.
- **Doorzoekbaar logboek.** Filteren op gebruiker, actie, kaart of productie en op periode, met een teller van het aantal getoonde regels.
- **Melding bij een mislukte controle.** Via een webhook of per sms via CheapConnect (het adres en de velden `apikey`, `from`, `to`, `msg` komen uit hun eigen API). De sleutel staat in de gegevensmap van de machine, niet in het programma. Een melding laten mislukken houdt de ingest nooit tegen; de reden staat in de statusbalk.
- **Weekoverzicht.** Kaarten, bestanden, verwerkte terabytes, mislukte innames en mislukte uploads over de laatste zeven dagen, in het dashboard en op de opdrachtregel met `--samenvatting`.
- De voortgangslijst staat nu op **25 opties af, 11 gedeeltelijk, 612 open** van de 648 aangevinkte opties.

## 0.6.0 — vierde optieboek in de release

- **Optieboek 501–1000**: 500 nieuwe opties in 25 nieuwe groepen, bovenop de drie eerdere boeken en met doorlopende nummering. De groepen gaan over soorten opdrachten (bruiloft, bedrijfsfilm, sport, muziekvideo, documentaire, social, evenement, vastgoed, onderwijs), camerasystemen (Sony, Canon, Panasonic, Blackmagic, GoPro, drone, 360), snelheid en kwaliteit van de overdracht, metadata en ondertiteling, en tot in de bediening, klantprofielen, werken op afstand en aflevering. Als PDF in `docs/opties-501-1000.pdf` en op de bootbare schijf.
- Elk van de 500 optienamen is uniek, zodat een optie met één nummer of naam eenduidig aan te wijzen is; de nummering loopt door op het derde boek (groep AA is 501–520, groep AZ is 981–1000).
- De voortgangslijst telt nu 648 aangevinkte opties uit alle boeken: 35 uit het 50-boek, 183 uit het 250-boek en 430 uit het 500-boek (50 losse nummers plus 19 hele groepen).
- De bootbare schijf bevat dit boek automatisch, omdat de bouw alle `docs/opties-*.pdf` meeneemt.

## 0.5.1 — opstarttest die het menu echt bewijst

- De opstarttest kijkt niet meer alleen naar kleur op het scherm. GRUB schrijft het menu ook naar de seriële poort; de pijplijn eist nu dat de menuregels daar echt in staan **en** dat er geen enkele `error:`-regel tussen zit. Een foutenscherm over de eigen achtergrond kan de test dus niet meer laten slagen.
- Opstartmodules uitgebreid (`fat`, `exfat`, `ntfs`, `ext2`, `gfxmenu`, `ls`, `read`, `serial`, `terminal`), zodat elke menuoptie en het thema werken zonder `file .../ntfs.mod not found`.
- Het EFI-inspringbestand zoekt op een bestand dat alleen op de schijf staat, met een controle eromheen; de eerdere versie las zichzelf opnieuw en liep vast op `maximum recursion depth exceeded`.
- De opstartbeelden van beide modi staan in de repo (`docs/screenshots/opstart-bios.png` en `opstart-uefi.png`).
- Controle op de schijf zelf: `xorriso -report_el_torito` moet beide opstartbeelden (BIOS en UEFI) tonen; dat is een harde eis in de pijplijn geworden.

## 0.5.0 — bootbare schijf

- De ISO is nu een **bootbare schijf**: hij start met BIOS (legacy) én met UEFI, via El Torito met een hybride opstartrecord, zodat hij ook met `dd` naar een USB-stick te schrijven is.
- Eigen opstartmenu in de huisstijl: donkere achtergrond, Nederlandstalige keuzes en een uitleg onderaan. Zonder keuze start na dertig seconden de interne schijf van de computer, zodat een vergeten schijf geen kwaad kan.
- Menu: de computer normaal opstarten vanaf de interne schijf (zoekt het Windows-opstartbestand op hd0 tot hd3), opstarten vanaf de eerste schijf, de leesmij-tekst, wat het menu wel en niet doet, de inhoud van de schijf, een opdrachtregel, opnieuw opstarten en uitschakelen.
- Op de schijf staan de software, de documentatie, de optieboeken en de schermafdrukken, met per bestand de grootte in een inhoudslijst.
- De pijplijn bouwt de schijf nu met `grub-mkimage`, `grub-mkstandalone`, `mtools` en `xorriso`, controleert de El Torito-gegevens van de schijf en **start de schijf echt op in QEMU** met BIOS en met UEFI; de schermafdrukken daarvan zijn het bewijs.
- Eerlijk over de grens: de innamesoftware zelf is een Windows-programma en start niet vanuit dit menu. De schijf is bedoeld om software en documentatie bij de hand te hebben, en om een computer die niet meer opstart tóch op te starten.

## 0.4.0 — robuuste ingest

- Onderbrekingspunt: na een crash, stroomuitval of een bewuste stop gaat de ingest verder bij het laatste volledig gekopieerde en gecontroleerde bestand in plaats van opnieuw te beginnen.
- Tussenstand per bestemming: een afgebroken poging laat een journaal achter in de bestemmingsmap. Hetzelfde commando opnieuw starten hergebruikt wat klaar was; het resultaat meldt hoeveel bestanden zijn hergebruikt.
- Leesfoutenrapport: een onleesbaar bestand stopt de ingest niet. Het resultaat en het manifest noemen per bestand wat er misging, de rest wordt wel overgezet en gecontroleerd, en de uitkomst heet dan `partial` in plaats van `verified`.
- Bestandsfilters: systeembestanden (`.DS_Store`, `Thumbs.db`, `desktop.ini`, `System Volume Information`, `lost+found`), tijdelijke bestanden en camera-thumbnails worden overgeslagen, met per bestand de reden. Eigen uitsluitpatronen kunnen erbij, bijvoorbeeld `*.LRV`. Alles meenemen kan ook.
- Ruimteprognose: vóór het kopiëren wordt per bestemming gemeld hoeveel ruimte er is, of de kaart past en welk deel van de schijf nodig is. Te weinig ruimte stopt de ingest met de cijfers erbij. Los te bekijken zonder te kopiëren, ook vanaf de opdrachtregel.
- Rustiger kopiëren: een instelbare rust tussen bestanden voor oudere of warme kaartlezers, plus een doorvoerplafond in MB/s.
- Trage kaart wordt gemeld: blijft de overdracht onder de twintig MB/s, dan staat dat als waarschuwing in het resultaat.
- Pauzeren, doorgaan en stoppen in het dashboard; de tussenstand blijft bij een stop bewaard. Met `discard_incomplete()` is die tussenstand bewust op te ruimen.
- Nieuwe instellingen per machine: filters aan of uit, rust tussen bestanden, doorvoerplafond en verdergaan na een onderbreking.
- Opdrachtregel: `--ruimte`, `--vertraging`, `--plafond`, `--filter`, `--alles-meenemen` en `--geen-vervolg`.

## 0.3.0 — aanmelden, rollen en OneDrive

- Aanmeldscherm vóór de software opent: gebruiker kiezen, wachtwoord invullen. Bij de eerste start maakt de beheerder zichzelf aan.
- Vier rollen met eigen rechten (beheerder, operator, controleur, kijker); de navigatie en de knoppen volgen die rechten.
- Beheerdersschermen: gebruikers aanmaken, rol wijzigen, account aan- of uitzetten, wachtwoord opnieuw instellen, ontgrendelen en verwijderen.
- Instellingen per machine: OneDrive-map, mapnaam in de cloud, automatisch uploaden, bevestiging bij ingest, aantal uploadpogingen en controle-interval.
- Logboek met aanmeldingen, beheeracties en geweigerde pogingen.
- OneDrive-uploadwachtrij: offline kost geen poging, mislukte uploads tonen de echte fout en zijn opnieuw te proberen, en de SSD-kopie wordt nooit opgeruimd.
- Na een geslaagde ingest gaat één kopie automatisch de wachtrij in (de tweede blijft lokaal als vangnet).
- Wachtwoorden als PBKDF2-HMAC-SHA256 met eigen salt; blokkade na vijf mislukte pogingen; de laatste beheerder is beschermd.
- Nieuwe tests voor accounts, instellingen en de uploadwachtrij; de GUI-rooktest dekt aanmelden, rollen, ingest, controle en upload. In totaal 54 unittests.
- Schermafbeeldingen van elk scherm worden in de bouwpijplijn gemaakt met de echte Windows-versie.

## 0.2.0 — dashboard met kiesbare functies

- Desktopdashboard (Tkinter) met vier werkruimtes: overzicht, nieuwe ingest, kopie controleren en documenten.
- Ingest en controle lopen op de achtergrond; het venster blijft reageren en fouten komen in het scherm terecht.
- Nieuwe functie `verify_manifest`: controleert een bestaande kopie op ontbrekende, gewijzigde en niet-geregistreerde bestanden.
- Opdrachtregel uitgebreid met `--controleer MANIFEST`.
- Dashboard-`.exe` in de bouwpijplijn, met een rooktest op het gebouwde bestand en een schermafbeelding.
- Code, tests en documentatie in het Nederlands; de bronkaart blijft ongewijzigd en bestaande productiemappen worden niet overschreven.

## Repository-presentatie (code ongewijzigd)

- README vernieuwd met uitleg, downloadlinks en echte console-demo-afbeeldingen.
- Drie 1280×720-consolebeelden en een 15-secondenvideo toegevoegd; uitsluitend synthetische testbestanden gebruikt.
- Geen nieuwe GUI of gebruikersfunctie toegevoegd.

## 0.1.0 — eerste pilot

- Werdens Media-branded CLI voor kopiëren naar twee doelen en SHA-256-readbackverificatie.
- Manifest per doel, bronkaart ongemoeid, bestaande jobs worden niet overschreven.
- PDF-handleiding en hardware-/bouwplan.
- Windows `.exe` en niet-bootbare data-ISO via GitHub Actions.