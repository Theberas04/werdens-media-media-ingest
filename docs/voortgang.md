# Voortgang media ingest

Deze lijst volgt de opties die in de chat zijn aangevinkt. Alleen een optie die echt in de
software zit staat op af; twijfel telt als open.

## Stand van zaken

- Aangevinkt: **648** opties — 35 uit het 50-boek, 183 uit het 250-boek (losse nummers plus de groepen F en M), en 430 uit het 500-boek (losse nummers plus 19 hele groepen).
- Af: **89**.
- Gedeeltelijk: **4**.
- Open: **555**.

> Naast deze lijst staat de fundering die eerder apart is gevraagd — aanmelden, vier rollen met
> rechten, gebruikersbeheer en de OneDrive-uploadwachtrij — als versie 0.3.0, het
> robuustheidsblok als versie 0.4.0 en de bootbare schijf als versie 0.5.0 in de release.

## Af

- **Leesfoutenrapport** (50-boek 2) — leesfoutenrapport per bestand; de rest wordt wel overgezet en gecontroleerd
- **Bestandsfilters en uitsluitlijsten** (50-boek 4) — systeembestanden, thumbnails en tijdelijke bestanden worden overgeslagen, met eigen patronen
- **Voorrang voor kleine bestanden** (50-boek 8) — klein-eerst staat standaard aan, zodat een preview in de montage snel compleet is; ook groot-eerst en de volgorde van de kaart kunnen
- **Onderbrekingspunt** (50-boek 9) — onderbrekingspunt met journaal per bestemming; opnieuw starten gaat verder
- **Rustiger kopiëren** (50-boek 10) — rust tussen bestanden en een doorvoerplafond in MB/s
- **SMART-controle vooraf** (50-boek 11) — schijfcontrole vóór de ingest: gezondheid, slijtage, draaiuren en temperatuur, met een waarschuwing en vervangingsadvies
- **Ruimteprognose** (50-boek 17) — ruimteprognose per bestemming, ook los te bekijken zonder te kopiëren
- **Duidelijke wachtrijstatus** (50-boek 21) — de wachtrij toont per taak de status, de pogingen en hoe lang de taak al wacht; de lijst staat op leeftijd, oudste eerst (ook nieuwste-eerst en op kaartnummer)
- **Cloudmap per klant** (50-boek 23) — de cloudmap is per machine én met een padsjabloon per klant, productie, kaart, datum, jaar en maand in te delen; ontbrekende waarden krijgen een nette plaatsvervanger in plaats van een lege mapnaam
- **Afleverbewijs als PDF** (50-boek 32) — afleverbewijs als PDF met kaart, productie, bestemmingen, controlelijst en een veld voor de handtekening
- **Hashlijst als CSV** (50-boek 33) — hashlijst als CSV per draaidag (puntkomma en UTF-8 met BOM, zodat Excel het direct goed opent)
- **Schermafdruk in het rapport** (50-boek 34) — het resultaatscherm wordt als afbeelding in het afleverbewijs gezet; lukt dat niet, dan staat dat er met de reden
- **Doorzoekbaar logboek** (50-boek 35) — logboek met filters op gebruiker, actie, kaart of productie en op periode, met een teller van het aantal getoonde regels
- **Melding bij een mislukte controle** (50-boek 36) — melding bij een mislukte controle of een ingest met leesfouten: via een webhook of per sms (CheapConnect), nooit stil
- **Wekelijkse samenvatting** (50-boek 37) — weekoverzicht uit de ingestgeschiedenis: kaarten, bestanden, verwerkte terabytes, mislukte innames en mislukte uploads
- **Parallelle stromen** (250-boek 20) — parallelle stromen: een tot acht bestanden tegelijk, instelbaar per machine en met --stromen op de opdrachtregel
- **Buffergrootte instellen** (250-boek 21) — buffergrootte instelbaar van 64 kB tot 64 MB (0 = automatisch), op de opdrachtregel met --buffer
- **Snelheidsmeting per schijf** (250-boek 23) — doorvoer over de hele ingest én per bestemming apart, met het aantal bestanden en de gemeten tijd per schijf; bij te weinig data blijft de snelheid leeg in plaats van verzonnen
- **Temperatuurbewaking** (250-boek 24) — temperatuurbewaking tijdens de ingest met een instelbare grens en een melding per schijf
- **Pauzeren en doorgaan** (250-boek 25) — pauzeren, doorgaan en stoppen; de tussenstand blijft bewaard
- **Bestandsvolgorde per grootte** (250-boek 27) — bestandsvolgorde per machine instelbaar: klein-eerst, groot-eerst of de volgorde van de kaart
- **Vooraf inventariseren** (250-boek 28) — vooraf inventariseren: bestandslijst, totale omvang en ruimteprognose voor het kopiëren
- **Tussenstand bewaren** (250-boek 29) — tussenstand bewaren in een journaal per bestemming
- **Schrijfcache uitzetten** (250-boek 32) — elke schrijfactie wordt geforceerd naar de schijf en met --direct-schrijven wordt de schrijfsysteemcache overgeslagen, zodat ook bij stroomuitval de tussenstand op de schijf staat
- **Trage kaart melden** (250-boek 33) — waarschuwing als de overdracht onder de twintig MB/s blijft
- **Doorvoerplafond** (250-boek 34) — doorvoerplafond in MB/s
- **Bestandsteller** (250-boek 35) — tellers in het resultaat én een eigen tellerweergave tijdens de ingest: aantal bestanden, omvang gedaan van totaal, tempo in MB/s, verstreken tijd en het aantal leesfouten, elke 120 ms bijgewerkt zonder de werkdraad aan het venster te laten komen
- **Herstel zonder dataverlies** (250-boek 36) — herstel zonder dataverlies: niets wordt overschreven en de tussenstand blijft staan
- **Schijfvervanging voorspellen** (250-boek 41) — vervangingsadvies op basis van slijtage, draaiuren, temperatuur en de gezondheidsmelding van het systeem
- **Ruimte begroten per draaidag** (250-boek 51) — ruimte begroten per draaidag: nodig, vrij en welk deel van de schijf
- **Wachtwoordbeleid** (250-boek 92) — PBKDF2-HMAC-SHA256 met eigen salt en blokkade na vijf pogingen, plus een wachtwoordbeleid: na 365 dagen moet het vervangen worden en de laatste vijf wachtwoorden mogen niet terugkomen
- **Aanmeldmelding** (250-boek 93) — aanmeldingen staan in het logboek én gaan naar buiten: een mislukte aanmelding wordt altijd gemeld (met de reden en de machinenaam), een geslaagde aanmelding alleen als de beheerder dat zelf aanzet
- **Geweigerde handeling melden** (250-boek 99) — een geweigerde handeling staat als 'geweigerd' in het logboek en gaat als bericht naar de beheerder, met wie het probeerde, zijn rol en wat hij wilde; uit te zetten in de instellingen
- **Reserve-beheerder** (250-boek 101) — meerdere beheerders kunnen bestaan, de laatste beheerder is beschermd en er kan één reservebeheerder worden aangewezen die de taak kan overnemen; die is tegen verwijderen en uitzetten beschermd
- **Onveranderlijk logboek** (250-boek 104) — elke logregel krijgt een eigen zegel in een ketting (SHA-256 over de regel plus het zegel ervoor, met plaatsnummer); het dashboard toont of de ketting klopt en bij welke regel het misgaat
- **Periodieke hercontrole** (250-boek 120) — verify_manifest rekent een kopie na en de software zoekt zelf uit welke kopieën aan hercontrole toe zijn (--verificatieplanning MAP --dagen N, oudste eerst)
- **Meertalig rapport** (250-boek 124) — meertalig rapport: het rapport van de klant, de maand, het jaar, de productie en de kaart kan in het Nederlands, in het Engels of in beide talen naast elkaar; ook de opsomming, de tabelkoppen en de waarschuwingen zijn dan tweetalig
- **Klantoverzicht** (250-boek 129) — klantoverzicht: `--klantoverzicht --rapport-map MAP` laat per klant per maand zien wat er is geleverd (opleveringen, kaarten, terabytes) en wat het kost, met subtotaal, btw en totaal; met `--koers` er ook in dollars
- **Klaarzetten voor facturatie** (250-boek 180) — klaarzetten voor facturatie: `--facturatie-csv BESTAND` schrijft de regels per klant per maand weg als CSV (puntkomma, UTF-8 met BOM) zodat de administratie ze direct kan inlezen
- **Boekhouding** (250-boek 228) — boekhouding: `--boekhouding BESTAND` levert één regel per factuurpost met klant, periode, omschrijving, aantal, eenheid, tarief, bedrag, btw-tarief, btw-bedrag, totaal en betaaltermijn, plus een totaalregel per klant en maand
- **Facturatie-overzicht** (250-boek 246) — facturatie-overzicht: wat er per maand aan wie is geleverd staat in het klantoverzicht en in de CSV; de bedragen komen uit het tarievenbestand, niet uit een aparte lijst
- **Sony CineAlta en FX** (500-boek 1) — Sony: herkent XAVC S/HS (PRIVATE/M4ROOT/CLIP met de XML per clip, proxy's in SUB), XAVC/XDCAM (XDROOT/Clip met DISCMETA/MEDIAPRO/CUEUP-XML) en XDCAM EX (BPAV/CLPR) aan de mappen en de naamgeving; de XML-bestanden horen bij het beeld en mogen niet weg
- **ARRI Alexa** (500-boek 2) — ARRI Alexa: herkent de reel-map (bijvoorbeeld A016R1K4) met de MXF- of QuickTime-bestanden plus het .ALE-bestand voor Avid en de XML-lijst; bestandsnamen worden nooit gewijzigd
- **RED** (500-boek 3) — RED: herkent de .RDM-kaartmap met .RDC-mappen erin; meldt dat een lange opname uit R3D-segmenten van ongeveer 4 GB bestaat die alleen samen één clip vormen en dat de .RMD de look bevat
- **Blackmagic Design** (500-boek 4) — Blackmagic: herkent .braw-clips met de naamgeving A001_datum_C001 en het .sidecar-bestand dat de Camera RAW-aanpassingen bevat; verhuist dat bestand, dan is de aanpassing weg
- **Canon C-serie** (500-boek 5) — Canon C-serie en EOS: herkent XFVC/REEL_xxxx (.MP4), CRM/REEL_xxxx (.CRM, Cinema RAW Light) en de XML die naast een film kan staan
- **Panasonic** (500-boek 6) — Panasonic: herkent AVCHD (PRIVATE/AVCHD/BDMV/STREAM met .MTS plus CLIPINF en PLAYLIST) en de Lumix-indeling; zonder CLIPINF en PLAYLIST is niet meer te zien welke stukken één opname zijn
- **Nikon** (500-boek 7) — Nikon: herkent DCIM/1xxNCZ_x (en 100NIKON), .NEF voor foto's, .MOV/.MP4 en .NEV voor films, plus NC_FLLST.DAT dat bij het importeren hoort
- **Fujifilm** (500-boek 8) — Fujifilm: herkent DCIM/100_FUJI (of een eigen naam na de drie cijfers) met .RAF en .MOV door elkaar in dezelfde map
- **Leica** (500-boek 9) — Leica: herkent DCIM/1xxLEICA met de DNG-reeksen en de bestandsnaam die met het mapnummer begint (L100/S101/Q102); alle LEICA-mappen horen mee, niet alleen de nieuwste
- **DJI** (500-boek 10) — DJI: herkent DCIM/100MEDIA en DJI_001 met de oude teller-naamgeving en de nieuwe datum-naamgeving; meldt dat de teller per map opnieuw begint en dat je dus in elke map moet kijken in plaats van alleen de laatste
- **GoPro** (500-boek 11) — GoPro: herkent DCIM/100GOPRO met de hoofdstuk-nummering (GH/GX/GOPR/GP) en de .LRV- en .THM-bestanden; zegt dat hoofdstukken bij elkaar horen en dat de kleine bestanden weg mogen als de klant alleen beeld nodig heeft
- **Insta360** (500-boek 12) — Insta360: herkent DCIM/Camera01 met .insv (X5/X4 in één bestand, X3 één per lens) en de .pb-bestanden in MISC/Camera01 met calibratie en sensorgegevens; zonder die .pb-bestanden is stabiliseren niet meer te doen
- **Atomos-recorders** (500-boek 19) — Atomos-recorders: herkent de SCENE/SHOT/TAKE-mappen met ProRes-clips (000.mov en verder) en meldt dat de stukken in één TAKE-map bij elkaar horen en dat meerdere SCENE-mappen allemaal mee moeten
- **Sound Devices** (500-boek 20) — Sound Devices: herkent de dagmappen (09Y10M15) met WAV-bestanden, de SOUNDDEV-map met SDINFO.TXT en de .SDA-bestanden van een nog niet afgesloten opname; die .SDA-bestanden blijven staan omdat ze te herstellen zijn
- **ARRIRAW** (500-boek 21) — ARRIRAW: .ari en .arx worden herkend met het advies de hele clipmap mee te nemen en nooit losse beeldjes te kiezen; het formaat staat in `--formaten` en in de herkenning van de kaart
- **R3D** (500-boek 22) — REDCODE: .r3d wordt herkend, met de waarschuwing dat de segmenten en de .RMD bij elkaar horen
- **BRAW** (500-boek 23) — Blackmagic RAW: .braw wordt als één ondeelbaar bestand herkend, met de .sidecar ernaast
- **ProRes 422** (500-boek 24) — ProRes 422: de fourcc's in de kop (apch/apcn/apcs/apco = HQ/422/LT/Proxy) worden gelezen, met het advies het bestand heel te laten en niet om te zetten
- **ProRes 4444** (500-boek 25) — ProRes 4444: ap4h en ap4x worden herkend; het advies noemt het alfakanaal dat je met omzetten weggooit
- **ProRes RAW** (500-boek 26) — ProRes RAW: aprn en aprh worden herkend als RAW in een .mov-container
- **DNxHR** (500-boek 27) — DNxHR: de fourcc 'AVdn' in de kop wordt gelezen, met de specificatie van Avid als bron
- **AVCHD** (500-boek 30) — AVCHD: .mts en .m2ts plus de map AVCHD/BDMV/STREAM worden herkend, met het advies de hele BDMV-map mee te nemen en de .CPI en .MPL te laten staan
- **H.264** (500-boek 31) — H.264: de fourcc avc1/avc3 in de container wordt gelezen, met de long-GOP-waarschuwing: niet in stukken knippen
- **H.265 en HEVC** (500-boek 32) — H.265/HEVC: hvc1 en hev1 worden gelezen, met dezelfde waarschuwing plus de opmerking over oudere software
- **AV1** (500-boek 33) — AV1: av01 wordt gelezen, met de opmerking dat niet elk montageprogramma het kan lezen
- **MXF OP1a** (500-boek 34) — MXF OP1a: de magic 0D0D0DFA en 060E2B34 worden gelezen; één bestand is de hele clip, met de XML en .bim ernaast
- **MXF OP-Atom** (500-boek 35) — MXF OP-Atom: meerdere .mxf-bestanden met dezelfde naam in verschillende mappen worden als één opname gezien, met het advies nooit één bestand los te kopiëren
- **MOV en MP4** (500-boek 36) — MOV en MP4: de container wordt herkend en de fourcc in de kop bepaalt welk beeld erin zit; noemt de kop niets, dan zegt de software dat in plaats van te gokken
- **WAV en BWF** (500-boek 37) — WAV en Broadcast Wave: RIFF/WAVE wordt gelezen en het bext-blok wordt apart gemeld, met het advies de tijdcode niet weg te gooien en niet om te zetten
- **AIFF** (500-boek 38) — AIFF: FORM/AIFF en AIFF-C worden herkend
- **DPX en EXR** (500-boek 39) — DPX en OpenEXR: SDPX/XPDS en de OpenEXR-magic worden gelezen, met het advies de reeks aaneengesloten te houden
- **TIFF- en JPEG-reeksen** (500-boek 40) — TIFF- en JPEG-reeksen: II*, MM* en FFD8FF worden gelezen, met hetzelfde advies plus de .xmp- en .dop-zijbestanden
- **Maandrapport** (500-boek 186) — maandrapport: `--rapport maand --rapport-map MAP --maand jjjj-mm` telt per maand de opleveringen, bestanden, omvang, kaarten en klanten uit de manifesteren en zet ze in een tabel; naar het scherm of naar een bestand
- **Jaarrapport** (500-boek 187) — jaarrapport: `--rapport jaar` groepeert per jaar en telt per jaar de opleveringen en de omvang
- **Klantrapport** (500-boek 188) — klantrapport: `--rapport klant --rapport-waarde "Naam"` laat alleen de opleveringen van die klant zien, met de totalen van die klant; de klantnaam komt sinds deze versie uit het manifest (`--opdrachtgever`), en een manifest zonder klant blijft eerlijk onder "zonder klant" staan
- **Productierapport** (500-boek 189) — productierapport: `--rapport productie` zet alles van één productie bij elkaar met de kaarten en de omvang
- **Kaartrapport** (500-boek 190) — kaartrapport: `--rapport kaart` laat per kaartnummer zien wat erop stond, wanneer het is ingenomen en waar het nu staat (het pad naar de gecontroleerde kopie)
- **Uploadbewijs** (500-boek 191) — uploadbewijs: `--uploadbewijs WACHTRIJ` bevestigt per afgeronde upload waar de kopie in de cloud staat, hoeveel mediabestanden er zijn en of die kopie nu nog gelijk is aan het manifest; een ontbrekende of gewijzigde kopie wordt met zoveel woorden gemeld in plaats van stil goedgekeurd
- **Verzendrapport** (500-boek 192) — verzendrapport: `--verzendrapport WACHTRIJ` zet elke upload op een rij met klant, productie, kaart, doelpad, omvang, tijdstip en de uitkomst van de controle, plus de mislukte taken met hun fout en het aantal pogingen
- **Meertalig** (500-boek 346) — meertalig: `--taal nl|en|beide` op rapporten, het uploadbewijs en het verzendrapport; bij beide staan Nederlands en Engels naast elkaar ("Datum / Date"), alle teksten staan in taal.py en een test bewaakt dat geen enkele tekst maar in één taal bestaat
- **Prijslijst per dienst** (500-boek 361) — prijslijst per dienst: innemen, archiveren en uploaden per terabyte, uren op locatie, voorrijkosten en de btw, met een eigen tarievenbestand naast de app
- **Kostenberekening per draaidag** (500-boek 362) — kostenberekening per draaidag: --kosten --tb 2 --uren 4 --voorrijkosten geeft een indicatie met losse posten, korting, btw en totaal, en kan als CSV naar de boekhouding
- **Pakketten** (500-boek 363) — pakketten: een vaste combinatie voor een kleine (tot 2 TB en 4 uur) of grote productie (tot 8 TB en 10 uur), met de inhoud op de regel en een weigering als de draaidag buiten het pakket valt
- **Facturatie-overzicht** (500-boek 371) — facturatie-overzicht per maand: het klantoverzicht groepeert per klant en per maand, met de terabytes en de bedragen die daarbij horen
- **Betalingsvoorwaarden** (500-boek 377) — betalingsvoorwaarden: de betaaltermijn staat in tarieven.json ("betaaltermijn_dagen", standaard 14) en is met `--betaaltermijn DAGEN` te overschrijven; hij staat in het overzicht en als kolom in beide CSV's
- **Koppeling met facturatie** (500-boek 494) — koppeling met facturatie: het boekhoudbestand is één regel per post met vaste kolommen, dus te importeren zonder op te schonen; wat niet in het manifest staat (uren op locatie, voorrijkosten) wordt met zoveel woorden als handwerk gemeld
- **Webportaal** (500-boek 497) — webportaal: één zelfstandige pagina per oplevering die de klant zonder software opent — bestanden, groottes, controlewaarden, opnieuw nagekeken of niet, een uitleg om zelf te controleren en een akkoordblok om af te drukken; zonder internet, javascript of externe bestanden en met alle namen veilig overgenomen
- **Buitenlandse uitbreiding** (500-boek 500) — buitenlandse uitbreiding: meerdere talen (nl/en/beide) en bedragen in euro én dollar — `--koers` of "usd_koers" in tarieven.json rekent de prijslijst, de kostenberekening en de CSV om; is er geen koers, dan zegt de software dat er geen koers is in plaats van er een te verzinnen

## Gedeeltelijk af

- **Eigen rollen samenstellen** (50-boek 25) — eigen werkruimtes per rol: een beheerder maakt in het scherm Gebruikers een werkruimte (naam, soort scherm, en bij innemen een bron- en bestemmingsmap), vinkt aan welke rollen hem mogen gebruiken en ziet het resultaat meteen in de navigatie; de vaste rechtensets van de vier rollen zelf zijn nog niet los samen te stellen
- **Rechten per productie** (50-boek 31) — mappen per werkruimte worden afgedwongen: hoort er een bron- of bestemmingsmap bij een werkruimte van de rol, dan weigert het dashboard een ingest buiten die mappen (`Store.mag_pad`); de uploadbevoegdheid zelf is nog rolbreed en niet per productie te beperken
- **X-OCN** (500-boek 28) — X-OCN: alleen te herkennen als MXF OP1a met de Sony-kaartstructuur; het codeclabel in de kop van het .mxf-bestand wordt nog niet gelezen
- **XAVC** (500-boek 29) — XAVC: uit de mapstructuur (XDROOT, M4ROOT) te herkennen; de codec zelf is niet van gewone H.264 of H.265 te onderscheiden en dat zegt de software ook

## Als eerste aan de beurt

1. Formaten herkennen: ARRIRAW, R3D, BRAW, ProRes, DNxHR, X-OCN, XAVC, AVCHD, H.264/265, MXF en beeldreeksen (500-boek 21–40), elk met de bron erbij in `cameraherkenning.py`.
2. De groepen van het 250-boek die nog openstaan — eerst de controle- en rapportagegroepen (250-boek 41–60).
3. De rest van het 500-boek in groepen van twintig, te beginnen bij de opslag- en schijfopties.
4. Twee kaartlezers tegelijk: echt meten op de hardware van Tom voordat dit als af geldt (50-boek 12).

## 50-boek

| Nr | Optie | Status |
| --- | --- | --- |
| 2 | Leesfoutenrapport | af |
| 4 | Bestandsfilters en uitsluitlijsten | af |
| 8 | Voorrang voor kleine bestanden | af |
| 9 | Onderbrekingspunt | af |
| 10 | Rustiger kopiëren | af |
| 11 | SMART-controle vooraf | af |
| 12 | NAS- of serverbestemming | open |
| 13 | Vooraf mappen aanmaken | open |
| 14 | Veilig ontkoppelen | open |
| 15 | Twee kaarten tegelijk | open |
| 17 | Ruimteprognose | af |
| 18 | Extra clouddoelen | open |
| 21 | Duidelijke wachtrijstatus | af |
| 22 | Uploadbewijs per bestand | open |
| 23 | Cloudmap per klant | af |
| 24 | Netwerkshare als bestemming | open |
| 25 | Eigen rollen samenstellen | gedeeltelijk |
| 30 | Productietoewijzing per gebruiker | open |
| 31 | Rechten per productie | gedeeltelijk |
| 32 | Afleverbewijs als PDF | af |
| 33 | Hashlijst als CSV | af |
| 34 | Schermafdruk in het rapport | af |
| 35 | Doorzoekbaar logboek | af |
| 36 | Melding bij een mislukte controle | af |
| 37 | Wekelijkse samenvatting | af |
| 38 | Proxykeuze | open |
| 39 | Contactsheet per kaart | open |
| 40 | Geluidscontrole | open |
| 41 | Metadatacontrole | open |
| 44 | Werkbon per kaart | open |
| 45 | Draaidagplanning | open |
| 47 | Sjablonen per klant | open |
| 48 | Automatisch bijwerken | open |
| 49 | Instellingen exporteren | open |
| 50 | Diagnosebundel | open |

## 250-boek

| Nr | Optie | Status |
| --- | --- | --- |
| 1 | Cameraprofielen per merk | open |
| 2 | Kaarttype-herkenning | open |
| 3 | Meerdere kaarten per camera | open |
| 4 | Kaartserienummers vastleggen | open |
| 5 | Formaatcontrole | open |
| 7 | Verloren bestanden zoeken | open |
| 10 | Camera-klok afwijking | open |
| 11 | RAW- en proxykaarten scheiden | open |
| 12 | Audio-apparaten | open |
| 13 | Drone- en actioncam-profielen | open |
| 16 | Cameranaam in de structuur | open |
| 18 | Opnamelocatie | open |
| 20 | Parallelle stromen | af |
| 21 | Buffergrootte instellen | af |
| 22 | Netwerkopslag als eerste kopie | open |
| 23 | Snelheidsmeting per schijf | af |
| 24 | Temperatuurbewaking | af |
| 25 | Pauzeren en doorgaan | af |
| 26 | Procesprioriteit | open |
| 27 | Bestandsvolgorde per grootte | af |
| 28 | Vooraf inventariseren | af |
| 29 | Tussenstand bewaren | af |
| 31 | Leespatroon optimaliseren | open |
| 32 | Schrijfcache uitzetten | af |
| 33 | Trage kaart melden | af |
| 34 | Doorvoerplafond | af |
| 35 | Bestandsteller | af |
| 36 | Herstel zonder dataverlies | af |
| 40 | Bewaarbeleid per productie | open |
| 41 | Schijfvervanging voorspellen | af |
| 42 | Opslaglabel genereren | open |
| 43 | Mapstructuur per klant | open |
| 44 | Archiefindex | open |
| 45 | Opslagrapport per maand | open |
| 46 | Schijfvergelijking | open |
| 47 | Behuizingen monitoren | open |
| 48 | Controle na een jaar | open |
| 50 | Quarantainemap | open |
| 51 | Ruimte begroten per draaidag | af |
| 52 | Meerdere archieflagen | open |
| 53 | Vaste stationsletters | open |
| 54 | Netwerkcontrole vooraf | open |
| 55 | SMB, NFS en SFTP | open |
| 56 | Netwerkdoorvoer meten | open |
| 57 | Verbindingsherstel | open |
| 58 | Meerdere netwerkpaden | open |
| 59 | Bandbreedteverdeling | open |
| 60 | VPN-koppeling | open |
| 61 | Netwerklogboek | open |
| 62 | Wifi afraden | open |
| 64 | Wake-on-LAN | open |
| 65 | Netwerkschijf-status | open |
| 66 | Prioriteit op de server | open |
| 67 | Naar meerdere bestemmingen tegelijk | open |
| 68 | Trage netwerklaag | open |
| 69 | Verbindingskwaliteit loggen | open |
| 70 | Dropbox en Box | open |
| 71 | Eigen S3-opslag | open |
| 72 | Cloudstructuur spiegelen | open |
| 73 | Slimme uploadvolgorde | open |
| 75 | Uploadgeschiedenis | open |
| 77 | Opslaglimiet bewaken | open |
| 81 | Uploadrapport per dag | open |
| 82 | Herstart na internetstoring | open |
| 84 | Meerdere cloudaccounts | open |
| 85 | Cloudcontrole | open |
| 86 | Spoedupload | open |
| 87 | Sleutelhanger of pincode | open |
| 88 | Sessieoverzicht | open |
| 89 | Sessie op afstand beëindigen | open |
| 90 | Rechten op tijdvenster | open |
| 91 | Rechten per machine | open |
| 92 | Wachtwoordbeleid | af |
| 93 | Aanmeldmelding | af |
| 94 | Vergrendeling bij inactiviteit | open |
| 95 | Sleutelbeheer | open |
| 96 | Beveiligde gegevensmap | open |
| 97 | Back-up van accounts | open |
| 98 | Noodtoegang | open |
| 99 | Geweigerde handeling melden | af |
| 100 | Rolgeschiedenis | open |
| 101 | Reserve-beheerder | af |
| 102 | Machinegebonden licentie | open |
| 103 | Licentie overdragen | open |
| 104 | Onveranderlijk logboek | af |
| 105 | Logboek ondertekend | open |
| 106 | Naar een centrale logserver | open |
| 107 | Bewaarplicht instellen | open |
| 108 | Verklaring van herkomst | open |
| 109 | Register van persoonsgegevens | open |
| 110 | Toegangsrapport | open |
| 111 | Wijzigingsrapport | open |
| 112 | Bestandshistorie | open |
| 116 | Regels per land | open |
| 117 | Bewijs voor de verzekering | open |
| 118 | Doorzoekbaar logboek | open |
| 119 | Foutmeldingen bundelen | open |
| 120 | Periodieke hercontrole | af |
| 121 | Rapport in eigen huisstijl | open |
| 122 | Rapport in klantstijl | open |
| 123 | Samenvatting van één pagina | open |
| 124 | Meertalig rapport | af |
| 125 | Leveringsnota | open |
| 126 | Schijflabel-generator | open |
| 128 | Maandoverzicht | open |
| 129 | Klantoverzicht | af |
| 130 | Bewijs van upload | open |
| 131 | Verzendrapport | open |
| 132 | Fotorapport | open |
| 133 | PDF en spreadsheet | open |
| 134 | Automatisch versturen | open |
| 135 | Jaaroverzicht | open |
| 136 | Uitzonderingenrapport | open |
| 137 | Voorblad met samenvatting | open |
| 138 | Proxies op specificatie | open |
| 139 | Tijdcode in het beeld | open |
| 140 | Audio-normalisatie | open |
| 141 | Contactsheet per clip | open |
| 142 | Posterframe kiezen | open |
| 143 | Kleurmetagegevens | open |
| 144 | HDR-detectie | open |
| 145 | Framerate-controle | open |
| 146 | Resolutiemix | open |
| 147 | Lengtecontrole | open |
| 148 | Geluid koppelen | open |
| 149 | Transcriptie | open |
| 151 | Watermerk op previews | open |
| 152 | Inventarisatie | open |
| 153 | Slimme thumbnails | open |
| 158 | Statusbord | open |
| 159 | Terugkoppeling naar de set | open |
| 160 | Wachttijd voorspellen | open |
| 165 | Defect melden | open |
| 171 | Sjabloon voor terugkerende klant | open |
| 176 | Voorrang per klant | open |
| 177 | Klantgeschiedenis | open |
| 178 | Contactpersonen | open |
| 179 | Kosten zichtbaar maken | open |
| 180 | Klaarzetten voor facturatie | af |
| 188 | Kioskmodus zonder uitgang | open |
| 189 | Grote aanraakknoppen | open |
| 190 | Statuslampje op de behuizing | open |
| 192 | Voedingscontrole | open |
| 193 | Nette afsluiting bij stroomuitval | open |
| 194 | Temperatuur in de behuizing | open |
| 195 | Behuizing met slot | open |
| 196 | Kabelcontrole | open |
| 197 | Direct opstarten in de app | open |
| 198 | Onderhoudsmodus | open |
| 200 | Aanraakkalibratie | open |
| 201 | Zonder toetsenbord | open |
| 202 | Nachtmodus | open |
| 203 | Stroomverbruik meten | open |
| 204 | Updates met terugroloptie | open |
| 205 | Updatekanaal | open |
| 206 | Bijwerken buiten draaidagen | open |
| 207 | Zelftest bij opstarten | open |
| 208 | Diagnosebundel | open |
| 209 | Foutcodes met uitleg | open |
| 210 | Hulp in de app | open |
| 211 | Sneltoetsen | open |
| 212 | Onderhoudsherinnering | open |
| 213 | Vorige instellingen terugzetten | open |
| 214 | Proefomgeving | open |
| 215 | Fout melden met één klik | open |
| 216 | Herstelmodus | open |
| 217 | Onderhoudslogboek | open |
| 218 | Reservekaartlezer | open |
| 219 | Testset voor de machine | open |
| 223 | Tijdcode-overzicht | open |
| 228 | Boekhouding | af |
| 229 | Weekrapport per e-mail | open |
| 230 | Statuskaart op een dashboard | open |
| 232 | Agenda | open |
| 233 | Backupsoftware | open |
| 236 | Prijslijst per dienst | open |
| 237 | Kosten per draaidag | open |
| 238 | Pakketten | open |
| 239 | Abonnement | open |
| 240 | Licentiemodel | open |
| 246 | Facturatie-overzicht | af |
| 249 | Opleiding en instructie | open |
| 250 | Demonstratiemodus | open |

## 500-boek

| Nr | Optie | Status |
| --- | --- | --- |
| 1 | Sony CineAlta en FX | af |
| 2 | ARRI Alexa | af |
| 3 | RED | af |
| 4 | Blackmagic Design | af |
| 5 | Canon C-serie | af |
| 6 | Panasonic | af |
| 7 | Nikon | af |
| 8 | Fujifilm | af |
| 9 | Leica | af |
| 10 | DJI | af |
| 11 | GoPro | af |
| 12 | Insta360 | af |
| 13 | Z CAM | open |
| 14 | Kinefinity | open |
| 15 | Panavision | open |
| 16 | Vision Research | open |
| 17 | Ikegami | open |
| 18 | Aaton | open |
| 19 | Atomos-recorders | af |
| 20 | Sound Devices | af |
| 21 | ARRIRAW | af |
| 22 | R3D | af |
| 23 | BRAW | af |
| 24 | ProRes 422 | af |
| 25 | ProRes 4444 | af |
| 26 | ProRes RAW | af |
| 27 | DNxHR | af |
| 28 | X-OCN | gedeeltelijk |
| 29 | XAVC | gedeeltelijk |
| 30 | AVCHD | af |
| 31 | H.264 | af |
| 32 | H.265 en HEVC | af |
| 33 | AV1 | af |
| 34 | MXF OP1a | af |
| 35 | MXF OP-Atom | af |
| 36 | MOV en MP4 | af |
| 37 | WAV en BWF | af |
| 38 | AIFF | af |
| 39 | DPX en EXR | af |
| 40 | TIFF- en JPEG-reeksen | af |
| 41 | Microsoft OneDrive | open |
| 42 | SharePoint | open |
| 43 | Microsoft Teams | open |
| 44 | Google Drive | open |
| 45 | Dropbox | open |
| 46 | Box | open |
| 47 | Backblaze B2 | open |
| 48 | Wasabi | open |
| 49 | Amazon S3 | open |
| 50 | Azure Blob | open |
| 51 | Google Cloud Storage | open |
| 52 | iCloud Drive | open |
| 53 | Synology C2 | open |
| 54 | pCloud | open |
| 55 | MEGA | open |
| 56 | Nextcloud | open |
| 57 | ownCloud | open |
| 58 | NAS via SMB | open |
| 59 | Eigen FTP- of SFTP-server | open |
| 60 | MinIO | open |
| 61 | Adobe Premiere Pro | open |
| 62 | DaVinci Resolve | open |
| 63 | Avid Media Composer | open |
| 64 | Final Cut Pro | open |
| 65 | Adobe After Effects | open |
| 66 | Baselight | open |
| 67 | Nuke | open |
| 68 | Silverstack | open |
| 69 | YoYotta | open |
| 70 | Hedge OffShoot | open |
| 71 | ShotPut Pro | open |
| 72 | Pomfort Livegrade | open |
| 73 | Frame.io | open |
| 74 | Vimeo | open |
| 75 | YouTube | open |
| 76 | ShotGrid | open |
| 77 | ftrack | open |
| 78 | Celtx | open |
| 79 | StudioBinder | open |
| 80 | Movie Magic Scheduling | open |
| 81 | Producent | open |
| 82 | Productieleider | open |
| 83 | Productieassistent | open |
| 84 | Digital Imaging Technician | open |
| 85 | Datawranger | open |
| 86 | Editor | open |
| 87 | Assistent-editor | open |
| 88 | Kleurist | open |
| 89 | Geluidsman | open |
| 90 | Mixage | open |
| 91 | Regisseur | open |
| 92 | Director of Photography | open |
| 93 | Camera-assistent | open |
| 94 | Script | open |
| 95 | Klant | open |
| 96 | Eindredacteur | open |
| 97 | Omroeptechnicus | open |
| 98 | IT-beheerder | open |
| 99 | Stagiair | open |
| 100 | Externe leverancier | open |
| 101 | CFexpress Type A | open |
| 102 | CFexpress Type B | open |
| 103 | SD UHS-I | open |
| 104 | SD UHS-II | open |
| 105 | SD Express | open |
| 106 | microSD | open |
| 107 | CFast 2.0 | open |
| 108 | XQD | open |
| 109 | SxS | open |
| 110 | RED MINI-MAG | open |
| 111 | Codex Compact Drive | open |
| 112 | ARRI Codex | open |
| 113 | Atomos SSD | open |
| 114 | NVMe SSD | open |
| 115 | SATA SSD | open |
| 116 | Harddisk | open |
| 117 | LTO-9 | open |
| 118 | LTO-8 | open |
| 119 | USB-stick | open |
| 120 | Losse camerakaart met eigen formattering | open |
| 121 | Windows 11 Pro | open |
| 122 | Windows 10 | open |
| 123 | Windows Server | open |
| 124 | macOS Intel | open |
| 125 | macOS Apple Silicon | open |
| 126 | Ubuntu LTS | open |
| 127 | Debian | open |
| 128 | Rocky Linux | open |
| 129 | Red Hat Enterprise Linux | open |
| 130 | Proxmox VE | open |
| 131 | TrueNAS | open |
| 132 | Unraid | open |
| 133 | Docker-container | open |
| 134 | Windows Subsystem for Linux | open |
| 135 | Windows in een virtuele machine | open |
| 136 | Linux in een virtuele machine | open |
| 137 | Raspberry Pi | open |
| 138 | Intel NUC | open |
| 139 | Mini-pc | open |
| 140 | Laptop op de set | open |
| 141 | 1 GbE | open |
| 142 | 2,5 GbE | open |
| 143 | 10 GbE | open |
| 144 | 25 GbE | open |
| 145 | Wifi 6 | open |
| 146 | Wifi 7 | open |
| 147 | USB 3.2 | open |
| 148 | USB4 en Thunderbolt 4 | open |
| 149 | eSATA | open |
| 150 | SMB | open |
| 151 | NFS | open |
| 152 | AFP | open |
| 153 | FTP | open |
| 154 | FTPS | open |
| 155 | SFTP | open |
| 156 | WebDAV | open |
| 157 | S3-API | open |
| 158 | iSCSI | open |
| 159 | VPN | open |
| 160 | Directe kabel tussen twee machines | open |
| 162 | E-mail via SMTP | open |
| 163 | Slack | open |
| 168 | Pushmelding | open |
| 170 | Statuslampje op de kast | open |
| 171 | Webhook | open |
| 174 | Logboekregel | open |
| 175 | Dagelijkse samenvatting | open |
| 176 | Wekelijkse samenvatting | open |
| 177 | Melding bij een fout | open |
| 178 | Melding bij gereed | open |
| 179 | Melding bij een volle schijf | open |
| 180 | Melding bij inactiviteit | open |
| 181 | Afleverbewijs per draaidag | open |
| 182 | Hashlijst als spreadsheet | open |
| 183 | Hashlijst als PDF | open |
| 184 | Leveringsnota | open |
| 185 | Weekrapport | open |
| 186 | Maandrapport | af |
| 187 | Jaarrapport | af |
| 188 | Klantrapport | af |
| 189 | Productierapport | af |
| 190 | Kaartrapport | af |
| 191 | Uploadbewijs | af |
| 192 | Verzendrapport | af |
| 193 | Uitzonderingenrapport | open |
| 194 | Fotorapport | open |
| 195 | Schijflabel | open |
| 196 | QR-label op de schijf | open |
| 197 | Inventarislijst | open |
| 198 | Archiefindex | open |
| 199 | Onderhoudsrapport | open |
| 200 | Controlebewijs | open |
| 201 | SHA-256 | open |
| 202 | SHA-512 | open |
| 203 | BLAKE3 | open |
| 204 | XXH3 | open |
| 205 | CRC32 | open |
| 206 | Bestandsgrootte vergelijken | open |
| 207 | Tijdcode vergelijken | open |
| 208 | Aantal bestanden vergelijken | open |
| 209 | Mediavergelijking | open |
| 210 | Bitvergelijk | open |
| 211 | Leesfouten registreren | open |
| 212 | Bestandstype controleren | open |
| 213 | Metadatacontrole | open |
| 214 | Gaten in de nummering | open |
| 215 | Dubbele hashes | open |
| 216 | Volledige mapvergelijking | open |
| 217 | Teruglezen na kopiëren | open |
| 218 | Steekproefcontrole | open |
| 219 | Oude hashlijsten hergebruiken | open |
| 220 | Periodieke hercontrole | open |
| 221 | Uploadvenster | open |
| 222 | Nachtvenster | open |
| 223 | Weekendvenster | open |
| 224 | Draaidagplanning | open |
| 225 | Weekplanning | open |
| 226 | Maandplanning | open |
| 227 | Herinnering | open |
| 228 | Deadlinebewaking | open |
| 229 | Aftellen | open |
| 230 | Verwachte duur | open |
| 231 | Geschatte wachttijd | open |
| 232 | Pauzeren | open |
| 233 | Stille uren | open |
| 234 | Meldingsstilte | open |
| 235 | Automatische herstart | open |
| 236 | Planning importeren | open |
| 237 | Planning exporteren | open |
| 238 | Agenda-koppeling | open |
| 239 | Feestdagen | open |
| 240 | Zomertijd | open |
| 241 | Omroep | open |
| 242 | Nieuws | open |
| 243 | Sport | open |
| 244 | Documentaire | open |
| 245 | Commercieel | open |
| 246 | Corporate | open |
| 247 | Bruiloft | open |
| 248 | Muziekvideo | open |
| 249 | Speelfilm | open |
| 250 | Serie | open |
| 251 | Animatie | open |
| 252 | Fashion | open |
| 253 | Vastgoed | open |
| 254 | Overheid | open |
| 255 | Onderwijs | open |
| 256 | Zorg | open |
| 257 | Sportclub | open |
| 258 | Kerkgenootschap | open |
| 259 | Evenement | open |
| 260 | Livestream | open |
| 268 | Sessietimeout | open |
| 277 | Noodtoegang | open |
| 281 | Aanraakscherm | open |
| 282 | Toetsenbord | open |
| 283 | Muis | open |
| 284 | Barcode-scanner | open |
| 285 | Labelprinter | open |
| 286 | Statuslamp | open |
| 287 | Noodaccu | open |
| 288 | Temperatuursensor | open |
| 289 | Kastventilator | open |
| 290 | Montagebeugel | open |
| 291 | Kabelgoot | open |
| 292 | USB-hub | open |
| 293 | Tweede kaartlezer | open |
| 294 | Dockingstation | open |
| 295 | Tweede monitor | open |
| 296 | Monitorstaander | open |
| 297 | Kastslot | open |
| 298 | RFID-lezer | open |
| 299 | Toetsenbordverlichting | open |
| 300 | Noodstop | open |
| 301 | SMART-controle | open |
| 302 | Temperatuurmeting | open |
| 303 | Urenteller | open |
| 304 | Schrijfvolume per schijf | open |
| 305 | Vervangingsadvies | open |
| 306 | Schijftest | open |
| 307 | Leessnelheidstest | open |
| 308 | Schrijfsnelheidstest | open |
| 309 | Firmwareversie | open |
| 310 | Updates | open |
| 311 | Terugroloptie | open |
| 312 | Onderhoudslog | open |
| 313 | Onderhoudsherinnering | open |
| 314 | Reservelezer | open |
| 315 | Reserveschijf | open |
| 316 | Kabeltest | open |
| 317 | Stofvrij houden | open |
| 318 | Reiniging | open |
| 319 | Jaarlijkse keuring | open |
| 320 | Afschrijving | open |
| 322 | Stroomuitval | open |
| 323 | Kaart plots weg | open |
| 324 | Schijf vol | open |
| 325 | Leesfout op de kaart | open |
| 327 | Netwerkstoring | open |
| 328 | Cloud uitval | open |
| 330 | Account geblokkeerd | open |
| 331 | Beschadigde administratie | open |
| 333 | Gedeeltelijke upload | open |
| 339 | Antivirusblokkade | open |
| 340 | Schijf losgeraakt | open |
| 341 | Sneltoetsen | open |
| 342 | Donkere modus | open |
| 343 | Lichte modus | open |
| 344 | Grote letters | open |
| 345 | Kleurenblindvriendelijk | open |
| 346 | Meertalig | af |
| 347 | Spraakbediening | open |
| 348 | Aanraakbediening | open |
| 349 | Muisbediening | open |
| 350 | Toetsenbordnavigatie | open |
| 351 | Voortgangsbalk | open |
| 352 | Voortgang per bestand | open |
| 353 | Pictogrammen | open |
| 354 | Uitleg in de app | open |
| 355 | Eerste-keer-uitleg | open |
| 356 | Foutmeldingen in gewone taal | open |
| 357 | Ongedaan maken | open |
| 358 | Bevestigingsvenster | open |
| 359 | Schermafdruk maken | open |
| 360 | Logboek exporteren | open |
| 361 | Prijslijst per dienst | af |
| 362 | Kostenberekening per draaidag | af |
| 363 | Pakketten | af |
| 364 | Abonnement | open |
| 365 | Licentie per jaar | open |
| 366 | Eenmalige licentie | open |
| 367 | Proefperiode | open |
| 368 | Servicecontract | open |
| 369 | Serviceafspraken | open |
| 370 | Meerwerk | open |
| 371 | Facturatie-overzicht | af |
| 372 | Kosten per terabyte | open |
| 373 | Tarief per upload | open |
| 374 | Prijs per draaidag | open |
| 375 | Korting bij volume | open |
| 376 | Offerte-sjabloon | open |
| 377 | Betalingsvoorwaarden | af |
| 378 | Winstberekening | open |
| 379 | Groeiplanning | open |
| 380 | Investeringsplan | open |
| 381 | Gebruikershandleiding | open |
| 382 | Quickstart | open |
| 383 | Video-instructie | open |
| 384 | Spiekbriefje | open |
| 385 | Sticker op de machine | open |
| 386 | Training op locatie | open |
| 387 | Online cursus | open |
| 388 | Oefenomgeving | open |
| 389 | Testset | open |
| 390 | Veelgestelde vragen | open |
| 391 | Foutcode-uitleg | open |
| 392 | Onderhoudshandleiding | open |
| 393 | Installatiehandleiding | open |
| 394 | Netwerkhandleiding | open |
| 395 | Checklist voor draaidagen | open |
| 396 | Checklist voor storingen | open |
| 397 | Rollen-uitleg | open |
| 398 | Overdrachtsdocument | open |
| 399 | Release notes | open |
| 400 | Demonstratie voor klanten | open |
| 401 | Unittests | open |
| 402 | Integratietests | open |
| 403 | Rooktest | open |
| 404 | Acceptatietest | open |
| 405 | Testset met echte media | open |
| 406 | Stresstest | open |
| 407 | Grote kaart | open |
| 408 | Kleine bestanden | open |
| 409 | Veel bestanden in één map | open |
| 410 | Lange bestandsnamen | open |
| 411 | Vreemde tekens | open |
| 412 | Lege bestanden | open |
| 413 | Beschadigde bestanden | open |
| 414 | Langzame kaart | open |
| 415 | Snelheidsmeting | open |
| 416 | Terugleescontrole | open |
| 417 | Foutinjectie | open |
| 418 | Herstarttest | open |
| 419 | Netwerktest | open |
| 420 | Regressietest | open |
| 422 | Cloudarchief | open |
| 432 | Archieflabel | open |
| 433 | Juridische bewaring | open |
| 434 | Einde-project archivering | open |
| 437 | Archiefrapport | open |
| 438 | Archiefmelding | open |
| 439 | Archiefruimte | open |
| 440 | Archiefbeleid | open |
| 441 | Leveringsafspraken | open |
| 442 | Geheimhouding | open |
| 443 | Gebruiksrecht | open |
| 444 | Eigendom van materiaal | open |
| 445 | Bewaarplicht | open |
| 446 | Uitleverplichting | open |
| 447 | Aansprakelijkheid | open |
| 448 | Verzekering | open |
| 449 | Garantie | open |
| 450 | Klachtenprocedure | open |
| 451 | Escalatiepad | open |
| 452 | Contactpersonen | open |
| 453 | Responstijden | open |
| 454 | Onderhoudsvenster | open |
| 455 | Wijzigingsbeheer | open |
| 456 | Releasebeleid | open |
| 457 | Bewaartermijnen per klant | open |
| 458 | Verwijderafspraken | open |
| 459 | Meldplicht bij een datalek | open |
| 460 | Jaarlijkse evaluatie | open |
| 464 | Noodstroom | open |
| 476 | Back-up van instellingen | open |
| 477 | Back-up van het logboek | open |
| 478 | Hersteltest | open |
| 485 | Grotere volumes | open |
| 486 | Snellere netwerken | open |
| 487 | 8K-materiaal | open |
| 488 | HDR-workflow | open |
| 489 | Automatische transcriptie | open |
| 490 | Beeldherkenning | open |
| 491 | Scènedetectie | open |
| 494 | Koppeling met facturatie | af |
| 496 | Eigen koppelvlak | open |
| 497 | Webportaal | af |
| 498 | Mobiele app | open |
| 499 | Status op afstand | open |
| 500 | Buitenlandse uitbreiding | af |

---

Deze lijst wordt met `tools/maak_voortgang.py` opnieuw opgebouwd zodra er werk is
afgerond; de status staat in dat script, niet in dit bestand.
