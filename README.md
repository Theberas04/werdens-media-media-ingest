# Werdens Media Media Ingest

Een compacte Werdens Media-pilot voor het gecontroleerd innemen van camerakaarten. Er zijn twee manieren om mee te werken: een **desktopdashboard** met kiesbare functies en een **opdrachtregelversie** voor scriptgebruik. Beide kopiëren een kaart naar twee onafhankelijke bestemmingen, vergelijken de inhoud met SHA-256 en bewaren per kopie een controleerbaar manifest. De bronkaart wordt niet gewist of gewijzigd.

[![Build en tests](https://github.com/Theberas04/werdens-media-media-ingest/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/Theberas04/werdens-media-media-ingest/actions/workflows/build.yml)
[![Release v0.9.39](https://img.shields.io/badge/release-v0.9.39-20a982)](https://github.com/Theberas04/werdens-media-media-ingest/releases/latest)
[![Licentie: alle rechten voorbehouden](https://img.shields.io/badge/licentie-alle%20rechten%20voorbehouden-55657f)](#licentie)

[![Aanmelden met een rol](docs/screenshots/dashboard-aanmelden.png)](docs/screenshots/dashboard-aanmelden.png)

## Rondleiding

Alles in het Nederlands en zonder externe pakketten. De video hieronder loopt in ruim anderhalve
minuut langs de echte schermen; de beelden komen uit de pijplijn, die ze bij elke bouw opnieuw
vastlegt — dus niet nagetekend.

**Videorondleiding · 1 minuut 23 · 1920×1080 · H.264:** [Bekijk de rondleiding](docs/video/media-ingest-dashboard-rondleiding.mp4)

| Overzicht van de werkruimte | Een ingest starten | Een gevonden afwijking |
|---|---|---|
| ![Overzicht met de werkruimte en de twee stappen](docs/screenshots/dashboard-overzicht.png) | ![Ingestformulier met bronkaart, twee SSD-doelen en de veiligheidsbevestiging](docs/screenshots/dashboard-ingest.png) | ![Controlescherm met een gewijzigd bestand en een bestand dat niet in het manifest staat](docs/screenshots/dashboard-afwijking.png) |

En de schijf start echt op, in BIOS én in UEFI:

| BIOS | UEFI |
|---|---|
| ![Opstartmenu van de schijf in BIOS-modus](docs/screenshots/opstart-bios.png) | ![Opstartmenu van de schijf in UEFI-modus](docs/screenshots/opstart-uefi.png) |

## Klantportaal en afleverbewijs

Wat de klant in handen krijgt, komt altijd uit een gecontroleerde kopie — nooit uit de kaart.
`--klantportaal KOPIE --klant "Naam"` maakt één zelfstandige pagina per oplevering: welke productie
en kaart het is, alle bestanden met grootte en SHA-256, of de kopie opnieuw is nagekeken, een uitleg
om het zelf met `certutil` na te rekenen, en een akkoordblok om af te drukken. De pagina werkt zonder
internet, zonder javascript en zonder externe bestanden, dus ook vanaf een schijf of een gedeelde map.

![Klantpagina met productie, bestandslijst met controlewaarden en een akkoordblok](docs/screenshots/klantportaal.png)

## Aanmelden en rollen

Vóór het dashboard opent, kiest de gebruiker zijn naam en vult het wachtwoord in. Wat daarna zichtbaar en toegestaan is, hangt af van de rol. Er is geen server nodig: accounts staan lokaal op de machine.

| Rol | Mag innemen | Mag controleren | Mag uploaden | Mag instellen |
|---|---|---|---|---|
| Beheerder | ja | ja | ja | ja |
| Operator | ja | ja | ja | nee |
| Controleur | nee | ja | nee | nee |
| Kijker | nee | nee | nee | nee |

- Wachtwoorden worden opgeslagen als PBKDF2-HMAC-SHA256 met 260.000 herhalingen en een eigen salt per gebruiker; er staat nooit een wachtwoord in platte tekst in het bestand.
- Na vijf mislukte aanmeldingen gaat een account vijf minuten op slot; een beheerder kan het direct ontgrendelen.
- De laatste actieve beheerder kan zichzelf niet degraderen, uitzetten of verwijderen.
- Alle aanmeldingen en beheeracties komen in het logboek, inclusief geweigerde pogingen.

![Beheerdersscherm voor gebruikers en rechten](docs/screenshots/dashboard-gebruikers.png)

## Cloud- en opslagdiensten

`--cloud lijst` toont de twintig diensten met hun verbinding en waar je op moet letten:

```
$ werdens_media_ingest --cloud lijst
DIENST                  VERBINDING          MAP                 EERSTE PUNT
Microsoft OneDrive      synchronisatiemap   OneDrive            De map OneDrive staat in de eigen map van de gebruiker
SharePoint              synchronisatiemap   SharePoint          Synchroniseer alleen de bibliotheek die je nodig hebt: een hele 
Microsoft Teams         synchronisatiemap   Microsoft Teams     Wat in een kanaal staat, staat in SharePoint: hetzelfde bestand,
…
Amazon S3               S3-compatibel       —                   De software ondertekent elk verzoek zelf
Google Cloud Storage    S3-compatibel       —                   Voor het S3-koppelvlak van Google is een eigen toegangssleutel n
```

**`--cloud controle --cloud-map MAP`** is de belangrijkste controle van deze module: loopt de
bestemming echt synchroon? Een map die als een synchronisatiemap heet maar niet meer synchroniseert,
is de gevaarlijkste bestemming die er is — dan staat je enige kopie stil. De controle test het
schrijven met een proefbestand, zoekt naar sporen van de client en zegt het als er niets te zien is.

```
$ werdens_media_ingest --cloud controle --cloud-map ~/Dropbox/Materiaal --cloud-dienst Dropbox
{
  "pad": "/home/tom/Dropbox/Materiaal",
  "bestaat": true,
  "schrijfbaar": true,
  "sporen": [".dropbox"],
  "dienst": "Dropbox",
  "transport": "synchronisatiemap",
  "koppelvlak": "map",
  "advies": ["Dropbox is streng op namen met vreemde tekens", "…", "Bron: https://help.dropbox.com/"],
  "waarschuwingen": []
}
```

**S3 en alles wat daarop lijkt** (Amazon S3, Backblaze B2, Wasabi, MinIO, Google Cloud Storage)
krijgen een eigen uploader: de software ondertekent de verzoeken zelf met AWS Signature versie 4 en
heeft daarvoor geen extra pakketten nodig. Het geheim komt uit de omgevingsvariabele
`WERDENS_MEDIA_CLOUD_SLEUTEL`, niet van de opdrachtregel.

```
$ WERDENS_MEDIA_CLOUD_SLEUTEL=… werdens_media_ingest --cloud s3-upload \
    --bron A001_C001.mov --cloud-eindpunt https://s3.eu-central-003.backblazeb2.com \
    --cloud-emmer materiaal --cloud-sleutel-id WERDENS01 --cloud-voorvoegsel "Werdens Media/2026"
{
  "status": 200,
  "sleutel": "A001_C001.mov",
  "url": "https://…/materiaal/Werdens%20Media/2026/A001_C001.mov",
  "etag": "d41d8cd98f00b204e9800998ecf8427e"
}
```

## Naar de postproductie

`--postproductie-lijst` toont de twintig programma's waar het materiaal naartoe gaat; `--postproductie-post`
zet de mapstructuur en het overdrachtsbestand klaar vanuit het manifest van de gecontroleerde kopie:

```
$ werdens_media_ingest --postproductie-post "DaVinci Resolve" \
    --bron /media/tom/SSD-A/Bruiloft_Van_Dijk/CAM-A-001 --post-doel ~/post/2026-01-15
{
  "programma": "DaVinci Resolve",
  "mappen": ["01_Media", "02_Project", "03_Grade", "04_Uitvoer"],
  "overdracht": "/home/tom/post/2026-01-15/materiaal.otio",
  "overdracht_soort": "OpenTimelineIO (.otio)",
  "aantal_clips": 3,
  "waarschuwingen": []
}
```

Wat er **niet** in dat overdrachtsbestand staat en waarom: tijdcode, duur en beeldsnelheid. Die
staan niet in het manifest en de software leest de media zelf niet uit; ze invullen zou een
knipbestand opleveren dat er in de montage net naast zit. De `source_range` staat daarom op `null`,
wat in OpenTimelineIO betekent: de hele media. Naast het overdrachtsbestand komt altijd een
`LEESMIJ.TXT` met de herkomst, het advies en die grens.

## Op welk systeem draait dit?

`--platform-matrix` toont twintig systemen met de eisen en de grenzen; `--platform NAAM` het
volledige verhaal bij één systeem (`--platform pve`, `--platform wsl2`, `--platform win11`).
`--platform-controle` toetst de machine waarop je het draait en zegt wat er niet te controleren viel:

```
$ werdens_media_ingest --platform-controle
Deze machine: Debian (matrixregel 127)
Gegevensmap: /home/tom/.local/share/WerdensMediaMediaIngest (standaard)
  [           in orde] Python-versie: 3.14.9 (eis 3.10 of nieuwer)
  [           in orde] Gegevensmap: … is beschrijfbaar
  [           in orde] Hoofdlettergevoelige bestemming: CLIP1.MOV en clip1.mov blijven apart (veilig)
  [niet te controleren] Opstartschijf bouwen: xorriso en grub-mkrescue zijn hier niet geïnstalleerd
Nog niet op een echte machine nagegaan: macOS Intel, macOS Apple Silicon, Docker-container, Raspberry Pi
```

## Netwerk en verbindingen

`--netwerk lijst` toont twintig doorvoersoorten en protocollen met de nominale én de
praktijkdoorvoer, de versleuteling en waar het mis kan gaan. `--netwerk-naam "10 GbE"` geeft één
regel met de bron erbij:

```
$ werdens_media_ingest --netwerk-naam "10 GbE"
10 GbE (optie 143, bekabeld netwerk)
  Nominaal:        10 Gbit/s
  In de praktijk:  9,4 Gbit/s
  Advies:          Snelle netwerkopslag zonder wachten; de gebruikelijke keuze op een set.
  Let op:          Vraagt Cat6a of glas; over een lange Cat5e-kabel onderhandelt de poort terug.
  Bron:            IEEE 802.3ae (10 Gigabit Ethernet)
```

`--netwerk tijd` rekent uit hoe lang een volume doet, met de **praktijk**doorvoer en de
productiefactor van het protocol eronder — niet met de folderwaarde:

```
$ werdens_media_ingest --netwerk tijd --netwerk-naam SMB --netwerk-link "10 GbE" --netwerk-omvang 750
{ "verbinding": "SMB", "link": "10 GbE", "doorvoer_mbps": 7191.0, "seconden": 834.4, "tekst": "14 minuten" }
```

`--netwerk toets` leest de netwerkkaarten van de machine waarop je draait en `--netwerk controle`
meet met een proefbestand wat er werkelijk naar een bestemming gaat (onder een derde van de
verwachting heet dat `let op`, met de reden erbij):

```
$ werdens_media_ingest --netwerk controle --netwerk-pad "Z:\Werk" --netwerk-naam "10 GbE"
{ "gemeten_mbps": 1970.1, "verwacht_mbps": 9400.0, "oordeel": "let op",
  "waarschuwingen": ["Gemeten 1,97 Gbit/s tegen 9,4 Gbit/s verwacht voor 10 GbE (21%). …"] }
```

## Meldingen en kanalen

`--melding kanalen` toont de veertien kanalen en `--melding gebeurtenissen` de zes momenten waarop
gemeld wordt; `--melding uitleg telegram` geeft één kanaal met zijn eisen en zijn grens.

```
$ werdens_media_ingest --melding gebeurtenissen
   #  gebeurtenis                sleutel        standaardkanaal      wanneer
 175  Dagelijkse samenvatting    dagelijks      logboek              één keer per dag, aan het eind van de dag
 176  Wekelijkse samenvatting    wekelijks      smtp                 één keer per week, aan het eind van de week
 177  Melding bij een fout       fout           sms                  zodra een controle of ingest mislukt
 178  Melding bij gereed         gereed         webhook              zodra een ingest klaar is
 179  Melding bij een volle schijf volle_schijf sms                  zodra de vrije ruimte onder de drempel komt
 180  Melding bij inactiviteit   inactiviteit   webhook              als er lang niets gebeurt tijdens een ingest
```

`--melding test` stuurt een echt proefbericht via het kanaal dat je opgeeft (of via het kanaal uit
de instellingen). Elk kanaal krijgt per gebeurtenis een eigen kanaal via `notify_kanalen`,
bijvoorbeeld `{"gereed": "geluid", "fout": "sms"}`. Een kanaal dat een sleutel of apparatuur vraagt
zegt wat er mist in plaats van te doen alsof er iets verstuurd is:

```
$ werdens_media_ingest --melding test --melding-kanaal push
{ "verstuurd": false, "kanaal": "push",
  "fout": "Geen bureaubladmelding mogelijk op dit systeem: [Errno 2] No such file or directory: 'notify-send'" }
```

## Naslag: dragers, functietitels en branches

`--naslag dragers|rollen|branches|alles` toont de drie lijsten die de software moet kennen om
advies te kunnen geven. Elke regel heeft een bron.

```
$ werdens_media_ingest --naslag dragers
DRAGER                                    SOORT     NOMINAAL  BEWAARADVIES
CFexpress Type A                          kaart     800 MB/s  Erg compact: raak de contacten niet aan en bewaar hem in he…
CFexpress Type B                          kaart     1.5 GB/s  Deze kaart vraagt een lezer op USB 3.2 of sneller
SD UHS-I                                  kaart     104 MB/s  104 MB/s is de bovengrens van de hele weg: gebruik een UHS-…
SD UHS-II                                 kaart     312 MB/s  Alleen sneller met een UHS-II-lezer: kijk naar de tweede ri…
SD Express                                kaart     985 MB/s  Nieuwe generatie: controleer of de lezer SD Express aankan,…
…
```

De functietitels vertellen wie wat op de set doet en welke rol dat in het dashboard is:

```
$ werdens_media_ingest --naslag rollen
FUNCTIETITEL                    ROL IN HET DASHBOARD  WAT DE TITEL DOET
Producent                       kijker                Opdrachtgever of producent: keurt het geheel goed en hoeft …
Productieleider                 beheerder             Regelt de draaidag en de mensen: planning, kaarten en afspr…
Datawranger                     operator              Uitsluitend de gegevens: kaarten leeghalen, controleren en …
Digital Imaging Technician      operator              De DIT bewaakt het beeldtechnische deel op de set en het ko…
```

Een gebruiker krijgt een **functietitel** naast zijn rol (te kiezen op het scherm Gebruikers, later
te wijzigen, en terug te vinden in het logboek). De **branche** van een klant gaat mee met de
ingest: `--branche "Bruiloft"` zet hem in het manifest en levert de eisen en het advies van die
branche erbij. En `--kaartsoort "SD UHS-II"` rekent uit hoe lang een volle kaart ongeveer duurt en
waarschuwt als er ver onder de specificatie van de drager wordt gelezen.

## Formaten op de kaart

`--formaten BRON` leest de bestandskoppen van een gemounte kaart en zegt welk beeld- of
geluidformaat er werkelijk staat, met het bewijs en de bron erbij:

```
$ werdens_media_ingest --formaten /media/A001
 AANTAL  ZEKERHEID     FORMAAT                                                 BEWIJS
      5  zeker         ARRIRAW (.ari / .arx, of MXF/ARRIRAW)                   extensie .ari
      3  zeker         DPX- en OpenEXR-reeksen                                 extensie .dpx; kop begint met 53445058
      1  zeker         Apple ProRes 422 (HQ / 422 / LT / Proxy)                extensie .mov; fourcc 'apch' in de kop
      1  zeker         MXF OP1a                                                extensie .mxf; kop begint met 0D0D0DFA
      1  mapstructuur  Sony XAVC (XAVC-I en XAVC-L in MXF, XAVC S in MP4)      map 'xdroot' in de kaartstructuur
      1  zeker         WAV en Broadcast Wave (BWF, met bext)                   extensie .wav; kop begint met 52494646
```

Elk formaat krijgt zijn eigen uitleg en advies mee — bij ARRIRAW "nooit losse beeldjes kiezen",
bij ProRes "het bestand is met één kopie compleet", bij een DPX- of EXR-reeks "de nummering
aaneengesloten houden". Dezelfde lijst staat in de kaartherkenning (`--herkenning BRON`) en dus in
het manifest van elke ingest.

Twee formaten zeggen we eerlijk niet met zekerheid te kunnen: **X-OCN** (alleen als MXF OP1a met de
Sony-structuur) en **XAVC** (niet van gewone H.264/H.265 te onderscheiden). Liever dat dan een
verkeerd advies over materiaal dat je maar één keer kunt innemen.

## Werkruimtes: zelf indelen per rol

Het dashboard noemt zijn schermen **werkruimtes**. Een beheerder deelt ze zelf in, in het scherm
**Gebruikers**, onder de gebruikerslijst. Elke werkruimte heeft een naam, een soort (welk scherm
eropent), de rollen die hem mogen gebruiken, en — bij een innameruimte — een bron- en een
bestemmingsmap.

![Werkruimtes per rol: toewijzen, toevoegen en weghalen](docs/screenshots/dashboard-werkruimtes-per-rol.png)

Een eigen werkruimte geeft een rol zijn eigen tegel in de navigatie. Hieronder heeft de operator
naast de gewone schermen een eigen ruimte **Bruiloften** (bron en eerste bestemming al ingevuld) en
een ruimte **Bruiloften nakijken** om alleen die productie te controleren:

![Eigen werkruimte van een operator, met de mappen al ingevuld](docs/screenshots/dashboard-werkruimte-eigen-ingest.png)

Twee regels houden dit veilig:

- **Rechten blijven leidend.** Een werkruimte kan een scherm weghalen of hernoemen, maar nooit meer
  geven dan de rol sowieso mag. Een controleur of kijker krijgt geen innameruimte; dat weigert de
  software met de uitleg erbij.
- **Mappen worden afgedwongen.** Zodra een werkruimte van de rol een bron- of bestemmingsmap heeft,
  weigert het dashboard een ingest die daarbuiten valt. Rollen zonder eigen mappen merken niets van
  deze grens.

Zonder venster op te starten:\
`WerdensMediaIngestDashboard.exe --werkruimtes`

## Wat een account zonder beheerdersrechten ziet

Er zijn vier rollen: **beheerder** (alles), **operator** (innemen, controleren en uploaden),
**controleur** (alleen bestaande kopieën controleren) en **kijker** (alleen de documenten lezen).
Het menu laat per rol alleen zien wat die rol mag; de schermen erachter weigeren ook zelf, en een
poging van een account zonder rechten komt als "geweigerd" in het logboek te staan.

| Operator | Controleur | Kijker |
|---|---|---|
| ![Operator: innemen, controleren en uploaden](docs/screenshots/dashboard-rol-operator.png) | ![Controleur: alleen kopieën controleren](docs/screenshots/dashboard-rol-controleur.png) | ![Kijker: alleen documenten](docs/screenshots/dashboard-rol-kijker.png) |

Zet een operator of controleur iets toch met de hand in beweging (een aanroep buiten het scherm om),
dan weigert de opslaglaag het alsnog en staat de weigering in het logboek:

![Logboek met een geweigerde beheerdersactie](docs/screenshots/dashboard-logboek-geweigerd.png)

## Dashboard

`WerdensMediaIngestDashboard.exe` opent een lokaal Windows-venster met links de werkruimtes die bij de rol horen. Er is geen internetverbinding nodig voor de ingest zelf.

- **Overzicht** — de veilige workflow in één regel: bronkaart → twee onafhankelijke kopieën → SHA-256-controle.
- **Nieuwe ingest** — mappen kiezen met Bladeren, kaart-ID en productie invullen, bevestigen en starten. Kopiëren en verifiëren loopt op de achtergrond, zodat het venster reageert.
- **Kopie controleren** — een `WERDENS_MEDIA_SHA256.json` van een eerdere ingest kiezen en de kopie opnieuw laten doorrekenen: ontbrekende, gewijzigde en niet-geregistreerde bestanden worden apart gemeld.
- **OneDrive** — de uploadwachtrij, de status van de verbinding en de laatste melding per taak.
- **Documenten** — de handleiding en het bouwplan openen vanuit de app.
- **Instellingen** — de OneDrive-map, de mapnaam in de cloud, het aantal pogingen en het controle-interval.
- **Koffers** — de flightcase volgen: wat deze machine doet en hoe vers dat bericht is, het meldpunt met de standen van de andere koffers, en de knoppen om te verversen, de schijven te meten, te publiceren en het meldpunt aan te zetten (zie [De flightcase op afstand](#de-flightcase-op-afstand)).
- **Gebruikers** — accounts aanmaken, rollen wijzigen, aan- of uitzetten, wachtwoord opnieuw instellen, ontgrendelen en verwijderen.
- **Logboek** — wie deed wat, wanneer en met welk resultaat.

| Overzicht | Nieuwe ingest |
|---|---|
| ![Dashboardoverzicht met functiekaarten](docs/screenshots/dashboard-overzicht.png) | ![Ingestformulier met bronkaart, twee SSD-doelen en veiligheidsbevestiging](docs/screenshots/dashboard-ingest.png) |

| Resultaat van de ingest | Kopie controleren |
|---|---|
| ![Resultaatvak met status, kaart-ID en beide manifestpaden](docs/screenshots/dashboard-resultaat.png) | ![Controlescherm met gekozen manifestbestand en geslaagde controle](docs/screenshots/dashboard-controle.png) |

| Afwijkingen worden bij naam gemeld | Instellingen |
|---|---|
| ![Controlescherm met een gewijzigd bestand en een bestand dat niet in het manifest staat](docs/screenshots/dashboard-afwijking.png) | ![Instellingenscherm met OneDrive-map, cloudmap en uploadgedrag](docs/screenshots/dashboard-instellingen.png) |

| Dezelfde app gezien door een operator | Logboek |
|---|---|
| ![Overzicht met minder werkruimtes omdat de rol beperkter is](docs/screenshots/dashboard-rol-operator.png) | ![Logboek met aanmeldingen en beheeracties](docs/screenshots/dashboard-logboek.png) |

Deze beelden komen uit de echte Windows-versie zoals die in de bouwpijplijn wordt gestart; de testbestanden zijn synthetisch en er zijn geen klantmedia te zien.

## De flightcase op afstand

De innamesoftware wordt ingebouwd in een flightcase: een pc met kaartlezers en SSD-lezers eraan, die met de productie meeverhuist. Zo'n koffer hangt op de set aan een ander netwerk dan de studio, dus kan het dashboard in de studio hem niet rechtstreeks vragen. Daarvoor zijn er twee wegen, en ze kunnen naast elkaar bestaan:

**1. Rechtstreeks op hetzelfde netwerk.** De knop *Statusdienst starten* op het scherm **Koffers** zet een leesadres op de koffer zelf: `/status.json` geeft het hele statusbericht en op `/` staat een rustige pagina die zichzelf elke twintig seconden ververst, voor een scherm op de set of een telefoon. Er valt niets te bedienen — het is alleen lezen, dus zet dit op het interne netwerk.

**2. Via het meldpunt in de studio.** De koffer stuurt zijn status naar de studio toe, want die richting werkt altijd: de koffer staat bij de productie, maar de studio is bereikbaar (een VPN, een doorgestuurde poort, of een share die naar de cloud synchroniseert). Op de studiomachine zet je het meldpunt aan; elke koffer meldt zich daar en het dashboard toont alle koffers op één scherm.

- **Het meldpunt zet er zijn eigen tijdstip bij.** Het uur van een koffer op een vreemd netwerk kan verkeerd staan, en de klok van de studio is de klok waarnaar je kijkt. Een bericht zonder leesbaar tijdstip heet verouderd, nooit "net binnen"; alles ouder dan vijf minuten kleurt rood.
- **Waar deze koffer zijn stand naartoe stuurt, is de website van het studio-dashboard.** Op de koffer stel je in bij welke website hij hoort: de website van het studio-dashboard op een eigen adres (bijvoorbeeld `192.168.1.100`, `studio.example:8090` of een volledige url met een eigen pad). Het hoeft geen IP-adres te zijn: een **eigen domeinnaam** mag ook (`https://koffer.werdensmedia.nl`), wat handig is als het dashboard via een tunnel of een reverse proxy bereikbaar is. `https` wordt ondersteund, net als een url met een eigen pad. Een kaal adres krijgt automatisch het standaardpad `/meld` en de meldpoort; staat er niets ingevuld, dan blijft de status lokaal. **Alleen een beheerder mag dit doel (en de bijbehorende gedeelde sleutel) wijzigen** — voor andere rollen staan die velden op alleen-lezen, en de opslaglaag weigert de wijziging ook.
- **Verbinding testen.** Naast het doel staat de knop *Verbinding testen*: die stuurt één echt proefbericht (herkenbaar als proefmelding) naar de ingestelde website en toont de echte uitkomst — de gebruikte url, de HTTP-code en, als het misgaat, de reden in gewone taal. Geen verzonnen succes.
- **In de studio instellen:** *Poort van het meldpunt* (standaard 8090) en *Map waarin het meldpunt de standen bewaart*. Zet die map op een share als een tweede scherm of een telefoon dezelfde standen moet zien.
- **Op de opdrachtregel:** `--koffer meld` (één keer melden), `--koffer meldpunt` (het meldpunt starten) en `--koffer meldpunt-lees` (tonen wat er binnenkwam), met `--koffer-meld-adres`, `--koffer-meld-sleutel`, `--koffer-meldpunt-pad` en `--koffer-meldpunt-poort`. Zonder `--koffer-meld-adres` gebruikt `--koffer meld` het adres uit de instellingen, dus hetzelfde doel als het scherm.
- **Waar de koffer staat.** Op de koffer vul je de plaats in: de naam (bijvoorbeeld `Set 2 — Studio
  Hilversum`), het adres en, als je ze hebt, de coördinaten. Die plaats reist mee in elk statusbericht,
  ook in het bericht naar het meldpunt, zodat de studio ziet waar elke koffer staat zonder dat iemand
  er iets voor hoeft te doen. Vul je bij het dashboard ook de eigen locatie in, dan komt er per koffer
  de afstand en de kompasrichting bij te staan, met een link naar de kaart. **Zonder coördinaten wordt
  de afstand niet berekend** en staat dat er met zoveel woorden in plaats van een gegokt getal; een
  halve coördinaat wordt bij het opslaan geweigerd.
- **Eerlijk over de grens:** een koffer die zich niet meldt, is niet te zien. Zonder publiceerdoel en zonder meldpad is "geen antwoord van de koffer" het antwoord; het dashboard verzint er geen status bij. Elke stand die je ziet, draagt daarom de leeftijd van het bericht.

## OneDrive

Zodra een ingest geslaagd is, kan de app de kopie naar OneDrive zetten. Dat gebeurt via de map die de **OneDrive-desktopapp** op deze pc gesynchroniseerd houdt:

![Uploadwachtrij met een voltooide en een wachtende taak](docs/screenshots/dashboard-onedrive.png)

- **Geen internet?** De taak blijft in de wachtrij staan en er wordt geen poging verbruikt. Zodra de verbinding terug is, gaat hij verder.
- **Mislukte upload?** De taak telt een poging en toont de echte foutmelding; na het ingestelde aantal pogingen staat hij op mislukt, met een knop om het alsnog te proberen.
- **Eén kopie naar de cloud.** Beide SSD-kopieën zijn identiek; er gaat één kopie omhoog en de tweede blijft lokaal als vangnet.
- **De bron wordt nooit opgeruimd.** Er wordt alleen gekopieerd; de SSD-kopie en de kaart blijven staan.
- **Met echte OneDrive-API** (Graph, met app-registratie) is nog niet gebouwd; deze versie gebruikt de gesynchroniseerde map, zodat er geen sleutels of accountgegevens in de software staan.
- Accounts, instellingen en de wachtrij staan in `%LOCALAPPDATA%\WerdensMediaMediaIngest` en niet in de programmamap.

## Opdrachtregel

De consoleversie blijft bestaan voor onbeheerd en gescript gebruik:

```powershell
.\WerdensMediaMediaIngest.exe --bron "E:\" --doel "F:\IRIS" "G:\IRIS" --kaart CAM-A-001 --productie "Pilot draaidag 1"
.\WerdensMediaMediaIngest.exe --controleer "F:\IRIS\Pilot_draaidag_1\CAM-A-001\WERDENS_MEDIA_SHA256.json"
```

De bestemmingsmappen moeten al bestaan. De kopieën komen in `<doel>/<productie>/<kaart-ID>/`; namen worden opgeschoond voor gebruik als mapnaam. Bij iedere kopie wordt `WERDENS_MEDIA_SHA256.json` aangemaakt. Alleen `status: verified` betekent dat beide bestemmingen zijn teruggelezen en de SHA-256-controle doorstonden.

| Helptekst | Gecontroleerde ingest | SHA-256-manifest |
|---|---|---|
| ![De echte helptekst van de consoleversie](docs/screenshots/01-help.jpg) | ![Geslaagde run: drie testbestanden, twee bestemmingen, status verified](docs/screenshots/02-resultaat.jpg) | ![Manifestfragment met bestandshashes en twee geverifieerde bestemmingen](docs/screenshots/03-manifest.jpg) |

**Videorondleiding · 15 seconden · 1280×720 · H.264:** [Bekijk de console-demo](docs/video/media-ingest-console-demo.mp4)

In de console-afbeeldingen zijn alleen tijdelijke paden van de bouwmachine vervangen door korte SSD-labels; de getoonde status, bestandsnamen en checksums komen uit een echte uitvoering van de ingestcode.

Extra schakelaars sinds 0.4.0:

```powershell
# Alleen kijken of de kaart nog past, zonder iets te kopiëren
.\WerdensMediaMediaIngest.exe --ruimte --bron "E:\" --doel "F:\IRIS" "G:\IRIS"

# Rustig kopiëren voor een oude of warme kaartlezer, met een plafond van 20 MB/s
.\WerdensMediaMediaIngest.exe --bron "E:\" --doel "F:\IRIS" "G:\IRIS" --kaart CAM-A-001 --productie "Draaidag 1" --vertraging 0,5 --plafond 20

# Eigen uitsluitpatronen, of juist alles meenemen
.\WerdensMediaMediaIngest.exe --bron "E:\" --doel "F:\IRIS" "G:\IRIS" --kaart CAM-A-001 --productie "Draaidag 1" --filter "*.LRV" --filter "*.THM"
.\WerdensMediaMediaIngest.exe --bron "E:\" --doel "F:\IRIS" "G:\IRIS" --kaart CAM-A-001 --productie "Draaidag 1" --alles-meenemen

# Sneller overzetten: vier bestanden tegelijk, klein eerst, buffer van 8 MB,
# en direct een afleverbewijs (PDF) plus hashlijst (CSV) in de bewijsmap
.\WerdensMediaMediaIngest.exe --bron "E:\" --doel "F:\IRIS" "G:\IRIS" --kaart CAM-A-001 --productie "Draaidag 1" `
    --stromen 4 --volgorde klein-eerst --buffer 8388608 --bewijs "F:\Bewijs" --ontvanger "Familie Van Dijk"

# Eerst kijken of beide bestemmingsschijven nog te vertrouwen zijn, zonder te kopiëren
.\WerdensMediaMediaIngest.exe --schijfcontrole --doel "F:\IRIS" "G:\IRIS"

# Het weekoverzicht van de laatste zeven dagen uit de geschiedenis
.\WerdensMediaMediaIngest.exe --samenvatting 7
```

## Hervatten na een onderbreking

Een ingest die stopt door stroomuitval, een losgeraakte kabel, een crash of de knop **Stoppen** laat zijn tussenstand staan: in elke bestemmingsmap blijft een verborgen map `.KAART.incomplete-…` met een journaal van de bestanden die al volledig gekopieerd en gecontroleerd zijn. Hetzelfde commando opnieuw starten of **Start veilige ingest** opnieuw indrukken gaat verder waar het gebleven was; het resultaat meldt hoeveel bestanden zijn hergebruikt. De bronkaart wordt ook dan alleen gelezen.

Wat er verder in het resultaat staat:

- **Overgeslagen** — systeembestanden, thumbnails en tijdelijke bestanden, per bestand met de reden.
- **Niet leesbaar** — bestanden die de kaart niet wilde afgeven. De ingest gaat door, de uitkomst heet `partial` en het manifest laat die bestanden weg. Bewaar in dat geval de kaart en probeer het bestand opnieuw met een andere lezer.
- **Doorvoer** — de gemeten snelheid over de hele ingest, plus een waarschuwing als die onder de 20 MB/s blijft.
- **Ruimteprognose** — per bestemming hoeveel er vrij is, of de kaart past en welk deel van de schijf nodig is.

De tussenstand opruimen kan bewust met `discard_incomplete(destination, card_id, shoot)`; er verdwijnt dan niets uit de bestemming zelf, alleen het onafgemaakte werk.

[![Ruimteprognose vóór het kopiëren: beide SSD's met vrije ruimte en welk deel van de schijf nodig is](docs/screenshots/dashboard-ruimteprognose.png)](docs/screenshots/dashboard-ruimteprognose.png)

[![Na een gestopte ingest verdergegaan met het bestand dat al gecontroleerd was](docs/screenshots/dashboard-herstel.png)](docs/screenshots/dashboard-herstel.png)

## Download

Open [de nieuwste GitHub Release](https://github.com/Theberas04/werdens-media-media-ingest/releases/latest) voor:

- `WerdensMediaIngestDashboard.exe` — Windows-desktopdashboard met de vier werkruimtes hierboven.
- `WerdensMediaMediaIngest.exe` — opdrachtregelversie voor ingest en controle.
- `WerdensMediaMediaIngest.zip` — beide programma's plus PDF-handleiding en bouwplan.
- `WerdensMediaMediaIngest.iso` — **bootbare hulpschijf** met een eigen opstartmenu; start op met BIOS én UEFI en is ook met `dd` naar een USB-stick te schrijven. Bevat de software, de documentatie, de optieboeken en de schermafdrukken.
- `WerdensMediaMediaIngestAppliance.iso` — **appliance-schijf**: een pc die hiermee opstart staat meteen in alleen deze software, scherm vol, zonder bureaublad. Voor de innamemachine in de flight case. Zie [de appliance](docs/appliance.md).

## Bootbare schijf

De ISO is geen dataschijf meer maar een echte opstartschijf. Het menu komt in de huisstijl op het scherm, met Nederlandstalige keuzes:

- **Deze computer normaal opstarten (interne schijf)** — zoekt het Windows-opstartbestand op de eerste vier schijven en start de computer gewoon door.
- **Deze computer opstarten (eerste schijf)** — voor machines zonder Windows-opstartbestand.
- **Lees mij eerst**, **wat dit opstartmenu wel en niet doet** en **de inhoud van deze schijf** — de uitleg staat op de schijf zelf, dus ook op een machine die niet meer opstart.
- **Opdrachtregel van de opstartlader**, **opnieuw opstarten** en **uitschakelen**.

Zonder keuze start na dertig seconden de interne schijf, zodat een vergeten schijf in het station geen kwaad kan.

## Appliance: een pc die alleen deze software doet

De tweede schijf in de release (`WerdensMediaMediaIngestAppliance.iso`) is geen hulpmiddel maar een
machine: hij start op met BIOS én UEFI en staat meteen in de innamesoftware, scherm vol, zonder
bureaublad en zonder knoppen om uit te breken. Bedoeld voor de pc in de flight case die niets anders
hoeft te doen dan beeldmateriaal innemen, opslaan en versturen.

- De kiosk start de software met `main_gui.py --kiosk`: het venster krijgt het hele scherm en geen
  omlijsting, en de maat wordt opnieuw opgelegd als een scherm van de app zelf een andere maat zet.
- Er zit een klein X-scherm op en verder niets: geen bureaublad, geen browser, geen extra's.
- Schijven met een label dat met `WMEDI` begint worden automatisch gekoppeld onder `/media/<label>`,
  met lezen en schrijven; de schijf waar het systeem van opstart wordt nooit aangeraakt.
- Onderhoud gaat via `Ctrl+Alt+F2` (console) en `Ctrl+Alt+F1` terug naar de software. De kiosk
  herstart de app hooguit drie keer en blijft daarna eerlijk op de console staan in plaats van te
  blijven proberen.
- Wat het niet is: geen Windows-schijf (dat mag niet worden meegeleverd) en geen bewaarplaats — het
  systeem loopt in het geheugen, het materiaal staat op de gekoppelde schijven.

Alles over gebruik, opslag, versturen en zelf bouwen staat in [de appliance](docs/appliance.md).

Wat het menu van de hulpschijf **niet** doet: de innamesoftware zelf starten. Dat is een Windows-programma; die schijf is bedoeld om software en documentatie altijd bij de hand te hebben en om een machine die niet meer opstart tóch op te starten. De appliance-schijf hierboven start de software wél.

De pijplijn bewijst het opstarten elke bouw: de schijf wordt in QEMU opgestart met BIOS en met UEFI en de schermafdrukken daarvan worden bewaard.

[![Opstartmenu van de schijf in BIOS-modus](docs/screenshots/opstart-bios.png)](docs/screenshots/opstart-bios.png)

[![Opstartmenu van de schijf in UEFI-modus](docs/screenshots/opstart-uefi.png)](docs/screenshots/opstart-uefi.png)

## Veilig gebruik

- Gebruik twee **fysiek onafhankelijke** SSD's; twee mappen op dezelfde schijf zijn geen twee back-ups.
- Bewaar de originele kaart totdat beide kopieën gecontroleerd zijn én er een extra onafhankelijke kopie is.
- De software kiest geen stations automatisch. Controleer bron en doelen vóór elke run.
- Bij een fout of stroomonderbreking: start dezelfde opdracht opnieuw. De ingest gaat verder bij het laatste gecontroleerde bestand; behandel de uitkomst pas als definitief bij `verified`. De eerste bestemming kan al afgerond zijn voordat de tweede klaar is.
- Test eerst met niet-kritische bestanden. Deze pilot is nog niet gevalideerd met fysieke camera's, kaarten of kaartlezers en is niet bedoeld als bewezen productieworkflow.

## Wat de software doet (v0.9.39)

**Innemen.** Aanmelden met rollen en rechten (twee-persoonscontrole, rechten per machine en per
tijdvenster, een gastaccount dat alleen mag lezen, sleutelhanger of pincode), de volledige
directorystructuur naar twee onafhankelijke bestemmingen, SHA-256-controle met teruglezen, een
manifest per kopie, hervatten na een onderbreking, pauzeren en stoppen, een leesfoutenrapport per
bestand, bestandsfilters met een waarschuwing zodra een filter metadata raakt, ruimteprognose
vooraf, rust en een doorvoerplafond, een NAS of netwerkshare als bestemming, twee kaarten tegelijk
naar aparte mappen, en een kioskmodus met grote knoppen, statuslampje en noodaccu.

**Weten wat er op de kaart staat.** Cameraherkenning per merk met een bron per regel, formaten uit
de bestandskop (magic bytes, fourcc en mapstructuur), en een eerlijk antwoord als iets niet vast te
stellen is in plaats van een gok.

**Verder.** De uploadwachtrij naar OneDrive (ook uitgesteld als er geen internet is), vijf
S3-compatibele diensten plus Azure Blob met een eigen uploader, het klantportaal en het
afleverbewijs, rapporten per maand, jaar, klant, productie en kaart, het verzegelde logboek, en een
schijf die zelf opstart.

**Verzenden en seinen.** FTP met de eigen middelen van Python en SFTP via het programma van
het systeem, uploaden naar Vimeo en YouTube met de sleutel uit de omgeving, een melding naar
een meldingsdienst of webhook, het statuslampje op de kast over het netwerk, en de
hartslag voor een lamp die zijn kleur zelf niet onthoudt. Daarnaast de controlesommen BLAKE3
en XXH3 volledig in Python (ze werken ook zonder de pakketten), het codeclabel uit de kop van
een .mxf-bestand, echte printeropdrachten voor een schijflabel in ZPL en ESC/POS, een
updatemaniest dat alleen meldt en nooit stil installeert, en een herstartbeleid dat een
herstart overleeft.

**Eerlijk over de grens.** Zes opties staan op 'gedeeltelijk' en dat is per optie terug te
lezen in `docs/voortgang.md` met de reden erbij. Het zijn er twee soorten. Panavision en
Ikegami: daar valt geen kaartstructuur te herkennen (de DXL2 schrijft R3D via de RED-herkenning en
de Millennium is film; Ikegami gebruikt een FieldPak in plaats van een kaart). En de regels voor
macOS Intel, macOS Apple Silicon, Docker en een Raspberry Pi: die moeten op die machines gemeten
worden, en die machines staan hier niet. De matrixregel met de grenzen staat er al; alleen de
meting ontbreekt. Niets daarvan is als 'af' geteld.

Bij FTP, het statuslampje, de labelprinter en de uploads naar Vimeo en YouTube staat in
`docs/voortgang.md` precies wat wel en niet is nagegaan: de weg is gebouwd en getoetst tegen een
eigen server of socket op deze machine, maar er hangt hier geen lamp en geen printer, en
een echte upload vraagt een account van de klant. Dat staat er met zoveel woorden bij in plaats
van dat het als bewezen doorgaat. De OneDrive-API van Microsoft zelf (Graph) is nog niet gebouwd;
nu loopt het via de map die de OneDrive-app synchroniseert.

## Documenten

Alles staat in `docs/` en zit ook op de bootbare schijf.

- [Gebruikershandleiding (PDF)](docs/handleiding.pdf)
- [Ontwerp (PDF)](docs/ontwerp.pdf) — uitgangspunten, opbouw per module, gegevensstroom, rollen, beveiliging, grenzen en een paar sfeerbeelden
- [Onderdelenlijst (PDF)](docs/onderdelenlijst.pdf) — welke hardware er nodig is, per onderdeel met aantal, waarvoor en let op
- [Meldpunt en koffers (PDF)](docs/meldpunt.pdf) — hoe een koffer zijn stand naar de studio stuurt, wat er over de lijn gaat, aansluiten in zeven stappen en de grenzen
- [Bouwplan (PDF)](docs/bouwplan.pdf)

De optieboeken lopen op elkaar door: elk boek nummert verder waar het vorige ophield.

- [Opties voor de software (50)](docs/opties-voor-de-software.pdf) — 1 tot en met 50
- [Uitbreidingen (250)](docs/opties-250-uitbreidingen.pdf) — 1 tot en met 250
- [Uitbreidingen (500)](docs/opties-500-uitbreidingen.pdf) — 1 tot en met 500
- [Optieboek 501–1000 (PDF)](docs/opties-501-1000.pdf)
- [Optieboek 1001–2000 (PDF)](docs/opties-1001-2000.pdf) — duizend nieuwe opties in vijftig groepen
- [Optieboek 2001–3000 (PDF)](docs/opties-2001-3000.pdf) — duizend opties over de software zelf, in vijftig groepen
- [Optieboek 3001–4000 (PDF)](docs/opties-3001-4000.pdf) — duizend opties over het werk na de inname, in vijftig groepen

[![Omslag van optieboek 1001–2000](docs/screenshots/opties-1001-2000-omslag.png)](docs/opties-1001-2000.pdf)

[![Omslag van optieboek 2001–3000](docs/screenshots/opties-2001-3000-omslag.png)](docs/opties-2001-3000.pdf)

[![Omslag van optieboek 3001–4000](docs/screenshots/opties-3001-4000-omslag.png)](docs/opties-3001-4000.pdf)

## Testen en preview opnieuw maken

Vereist Python 3.10+; de ingestcode gebruikt alleen de standaardbibliotheek. Het dashboard gebruikt `tkinter`, dat bij de Windows-versie van Python wordt meegeleverd. Voer vanuit de repository uit:

```bash
python -m unittest discover -v
python werdens_media_ingest.py --help
```

De synthetische voorbeeldpagina's kunnen opnieuw worden opgebouwd met `python tools/build_visual_demo.py`; die voert de echte CLI uit op tijdelijke testbestanden. De 15-secondenvideo kan opnieuw worden gerenderd met `python tools/make_visual_video.py` en de rondleiding met `python tools/make_dashboard_video.py` (beide vereisen FFmpeg en FFprobe). De optieboeken worden gemaakt met `python tools/make_opties_pdf.py` (50 opties), `python tools/make_250_opties_pdf.py` (250), `python tools/make_500_opties_pdf.py` (500, genummerd 1–500), `python tools/make_1000_opties_pdf.py` (500 nieuwe opties, genummerd 501–1000) en `python tools/make_2000_opties_pdf.py` (1000 nieuwe opties, genummerd 1001–2000, in vijftig groepen) en `python tools/make_3000_opties_pdf.py` (1000 nieuwe opties over de software zelf, genummerd 2001–3000, in vijftig groepen) en `python tools/make_4000_opties_pdf.py` (1000 nieuwe opties over het werk na de inname, genummerd 3001–4000, in vijftig groepen). De sfeerbeelden in het ontwerp staan in `docs/ontwerpbeelden/` en horen bij `python tools/make_onderdelenlijst.py`. De voortgangslijst komt uit `python tools/maak_voortgang.py`.

Het dashboard heeft `python main_gui.py --selftest rapport.json`: dat zet een tijdelijke omgeving op, maakt een beheerder en een operator, controleert dat de beheerder de beheerderschermen ziet en de operator niet, en voert een volledige synthetische ingest, controle én upload uit. `python main_gui.py --screenshot map` legt daarna elk scherm vast als PNG.

De GitHub Actions-workflow test de code, bouwt beide Windows-programma's, rooktest de gebouwde bestanden inclusief aanmelden en rollen, legt de schermen vast, maakt de hulpschijf, en bouwt de appliance-schijf die hij daarna in QEMU opstart met BIOS én UEFI tot de software in beeld staat. De nieuwste uitvoering staat bij [Actions](https://github.com/Theberas04/werdens-media-media-ingest/actions).

## Licentie en herkomst

© 2026 Tom Werdens. Alle rechten voorbehouden. Zie [LICENSE.txt](LICENSE.txt). Dit is eigen Werdens Media-pilotsoftware;