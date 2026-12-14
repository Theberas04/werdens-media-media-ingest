# Bouwplan v0.1 — Werdens Media Media Ingest

## Doel en uitgangspunten

Een compacte, netgevoede ingestkoffer voor één operator: kaart aansluiten, software laten kopiëren en twee kopieën checksum-verifiëren. De huidige software werkt met handmatig ingevoerde bron- en bestemmingspaden. Bouw de koffer pas nadat dit prototype met de eigen camera's en kaartmedia is getest.

Gravity Media beschrijft een workflow van automatische herkenning, bitniveau-controle, meerdere back-ups en versleutelde verzending naar postproductie.[1] Dit ontwerp levert bewust eerst de lokale ingest-kern; cloud, proxies en camera-autodetectie zijn volgende ontwikkelstappen, niet aanwezige functies.

## Onderdelenlijst (EU/Nederland, onderdelenkeuze)

1. **Mini-pc: MINISFORUM UN100D, Intel N100 / 16 GB RAM / SSD** — 1. De fabrikant specificeert N100, 16 GB onboard RAM, twee USB-A 3.2 Gen 2-poorten, één USB-C 3.2 Gen 2-poort, HDMI en DisplayPort.[7] Geschikt als compacte basis voor de eerste Python-app. Controleer vóór bestellen dat de actuele uitvoering daadwerkelijk deze poorten en RAM-configuratie heeft.
2. **Kaartlezer: ProGrade Digital CFexpress Type B + SD UHS-II dual-slot (PG05.5)** — 1, alleen als de camera's CFexpress Type B en/of SD UHS-II gebruiken. De fabrikant vermeldt USB 3.2 Gen 2, CFexpress Type B en SD-ondersteuning, plus USB-A- en USB-C-kabels.[8] Andere kaartfamilies (CFexpress Type A, CFast, XQD, microSD) vragen een aparte, specifiek geteste lezer.
3. **Samsung Portable SSD T7 Shield, 4 TB** — 2 identieke exemplaren, als kopie A en kopie B. Deze SSD is leverbaar tot 4 TB, USB 3.2 Gen 2 en fabrikantsspecificatie tot 1.050/1.000 MB/s; de IP65- en valbestendigheidsclaims zijn onder testcondities en maken hem niet waterdicht met aangesloten kabels.[9] Houd ze fysiek gescheiden tijdens transport/opslag.
4. **NANUK 935 hardcase met schuim of maatwerkverdeler** — 1. Binnenmaat is circa 521 × 287 × 191 mm; buitenmaat 559 × 356 × 229 mm.[10] Controleer de maatvoering van mini-pc, kabels, SSD's en eventuele monitor vóór het schuim wordt uitgesneden. Deze case is een beschermkoffer, geen gecertificeerde flightcase voor ingebouwde elektronica.
5. **HDMI-monitor + USB-toetsenbord/muis** — 1 set, bestaande monitor/spares volstaan voor de pilot. Een touchscreen is optioneel en nog niet door de software ondersteund.
6. **Kabels** — korte HDMI-kabel, 3 passende USB-datakabels (kaartlezer en beide SSD's), en netvoedingskabel voor de mini-pc; label beide SSD-kabels. Gebruik de meegeleverde lezerkabels waar mogelijk. Geen hub nodig in deze opstelling: de drie snelle mini-pc-poorten zijn direct beschikbaar. Als later meer apparaten nodig zijn, test een gevoede hub als aparte wijziging.
7. **Reserve opslag** — minstens één extra SSD van 4 TB voor roulatie/offsite, sterk aanbevolen. Twee SSD's in dezelfde koffer zijn twee kopieën, maar niet twee onafhankelijke locaties.

**Geen vaste prijs opgegeven:** prijzen/voorraad verschillen per retailer en capaciteit/uitvoering; de zoekresultaten boden geen betrouwbare actuele Nederlandse totaalprijs. Controleer actuele EU-prijzen en garantie vóór aankoop. Dit is een onderdelenkeuze, geen bestelmand.

## Opbouw en bekabeling

- Plaats mini-pc en kaartlezer bereikbaar aan de bovenkant/voorzijde; monteer niets permanent voordat de proef in de open koffer goed werkt.
- Sluit kaartlezer, SSD-A en SSD-B elk rechtstreeks aan op een eigen USB 3.2 Gen 2-poort. De ProGrade-lezer kan tot 10 Gb/s op de interface bieden; werkelijke snelheid wordt begrensd door kaart, poort en opslag.[8]
- Voer stroom naar de mini-pc vanuit een netstopcontact. Dit eerste ontwerp is **niet batterijgevoed**; zet niet in op een losse consumenten-powerbank zonder compatibiliteits-/runtime-test.
- Zorg dat ventilatieopeningen van de mini-pc vrij blijven; niet in gesloten foam laten draaien. Laat warme lucht ontsnappen.
- Label de schijven permanent **A** en **B**. Maak op elk volume vooraf een map `IRISBOX`. Bewaar een derde kopie buiten de koffer zodra praktische netwerkverbinding beschikbaar is.

## Softwareworkflow v0.1

1. Sluit kaartlezer en twee SSD's aan; open de kaart in de bestandsbeheerder en identificeer de juiste bronmap en volumes.
2. Maak op beide SSD's vooraf doelmappen (bijvoorbeeld `IRISBOX`).
3. Voer het commando uit zoals in `README.md`; kies unieke kaart-ID en productienaam.
4. Wacht tot het proces eindigt met `status: verified`. Controleer dat beide bestemmingen en het manifest worden genoemd.
5. Open beide kopieën en het JSON-manifest; laat de kaart in de camera totdat een extra kopie en visuele steekproef zijn gedaan.
6. Bewaar SSD-A en SSD-B niet permanent naast elkaar. Een cloud/offsite upload volgt pas na implementatie en test van encryptie, hervatten en ontvangstcontrole.

## Acceptatietest vóór echte opnames

Gebruik eerst testbestanden, daarna kopieën van een lege/afgeschreven kaart. Test: normale kaart; hele directorystructuur en sidecars; bestaande kaart-ID; volle doel-SSD; kabel los tijdens kopiëren; stroomuitval; kaartlezer die verdwijnt; herstart na fout. In alle foutgevallen: software mag brondata nooit verwijderen en moet een onvolledige kopie niet als `verified` presenteren. Herhaal met elk gewenst kaarttype en camera. De huidige testset dekt alleen normale kopie, checksum, overlappende paden en bescherming tegen overschrijven; de overige scenario's zijn nog niet gevalideerd.

## Niet inbegrepen in deze bouwfase

Touchscreen/kiosk-UI, automatische kaartdetectie/identificatie, cloudversleuteling, remote statusdashboard, proxies/transcodes, S3/Resolve/Blackmagic-integratie, hervatten van onderbroken ingest, Windows smoke-test op de gekozen mini-pc, batterij/UPS en productiereliabiliteit. Hiervoor is eerst jouw lijst met camera's, kaarttypes, gewenste post/cloudbestemming en gewenste gebruikservaring nodig.

## Bronnen

[1] https://www.gravitymedia.com/nl/news-and-blogs/2025/maak-kennis-met-gravity-medias-eigen-iris-box — Gravity Media IRIS Box
[7] https://store.minisforum.uk/products/minisforum-un100l — MINISFORUM UN100D specs
[8] https://progradedigital.com/wp-content/uploads/2023/05/ProGrade_PG5.5_DS_CFx_SD_reader050323.pdf — ProGrade CFexpress Type B and SD reader
[9] https://samsung.com/uk/memory-storage/portable-ssd/t7-shield-4tb-black-external-storage-nvme-1050-mbs-mu-pe4t0s-eu — Samsung T7 Shield 4TB
[10] https://nanuk.eu/products/nanuk-935?variant=37869873430712 — NANUK 935 case
