"""Maakt twee documenten voor Werdens Media: de onderdelenlijst en het ontwerp.

De onderdelenlijst is bedoeld om te bestellen: per regel wat je nodig hebt, met
aantallen en waarom. Het ontwerp laat zien hoe de software in elkaar zit en hoe
de gegevens stromen, zodat er iets te bespreken valt zonder de code open te doen.

Beide bestanden komen in docs/ en gaan mee op de schijf.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from naslag.simple_pdf import PdfDocument  # noqa: E402

DOCS = ROOT / "docs"
#: Waar de sfeerbeelden staan. Bewust niet onder DOCS: de tests verzetten DOCS naar een tijdelijke
#: map om de uitvoer te controleren, en dan zouden de beelden daar niet liggen.
BEELDEN = ROOT / "docs" / "ontwerpbeelden"

# (onderdeel, wat het doet, bestand) — voor het ontwerpdocument.
MODULES: list[tuple[str, str, str]] = [
    ("Innamekern", "Kopiëren naar twee bestemmingen, teruglezen en met SHA-256 vergelijken, "
                   "journaal en tussenstand per bestemming, hervatten na een onderbreking, "
                   "uiteindelijke volgorde, parallelle stromen, buffergrootte en direct schrijven.",
     "werdens_media_ingest.py"),
    ("Dashboard", "De schermen met rollen en rechten, de knoppen, de voortgangsbalk en de tellers "
                  "tijdens het kopiëren.", "applicatie/dashboard_ui.py"),
    ("Aanmelden", "Inloggen, de eerste installatie en het starten van het dashboard na aanmelding.",
     "applicatie/login_ui.py, main_gui.py"),
    ("Accounts", "Gebruikers, rollen en rechten, wachtwoordbeleid, blokkade na vijf pogingen en het "
                 "verzegelde logboek.", "applicatie/accounts.py"),
    ("Instellingen", "Alles wat per machine instelbaar is, met een grens per veld zodat een typefout "
                     "geen rare waarde oplevert.", "applicatie/app_settings.py"),
    ("Uploadwachtrij", "Gecontroleerde kopieën klaarzetten voor OneDrive, opnieuw proberen, sorteren "
                       "op leeftijd en het padsjabloon per klant, productie en datum.", "doorgifte/onedrive.py"),
    ("Afleverbewijs", "PDF per draaidag met kaart, productie, bestemmingen, controlelijst en een "
                      "veld voor de handtekening.", "klant/delivery_report.py"),
    ("Hashlijst", "CSV per draaidag met alle SHA-256-waarden, puntkomma en UTF-8 met BOM zodat Excel "
                  "hem direct goed opent.", "klant/delivery_report.py"),
    ("Schijfgezondheid", "Gezondheid, slijtage, draaiuren en temperatuur van de bestemmingsschijven, "
                         "met een vervangingsadvies en een eerlijk 'onbekend' als het systeem het "
                         "niet kan zeggen.", "opslag/drive_health.py"),
    ("Geschiedenis", "Wat er per draaidag is ingenomen en het weekoverzicht daarvan.", "applicatie/history.py"),
    ("Klantportaal", "Eén zelfstandige pagina per oplevering voor de opdrachtgever: bestanden met "
                     "grootte en controlewaarde, de uitkomst van de controle, uitleg om zelf na te "
                     "rekenen en een akkoordblok; zonder internet, javascript of externe bestanden.",
     "klant/klantportaal.py"),
    ("Kaartherkenning", "Herkent per merk en formaat de kaartstructuur (Sony, ARRI, RED, "
                        "Blackmagic, Canon, Panasonic, Nikon, Fujifilm, Leica, DJI, GoPro, "
                        "Insta360, Atomos, Sound Devices) en zegt wat er mee moet en wat niet weg "
                        "mag; onbekende structuren krijgen het veilige advies en elke regel heeft "
                        "een bron.", "inname/cameraherkenning.py"),
    ("Talen", "Elke tekst voor de klant in het Nederlands, in het Engels of in beide talen naast "
              "elkaar; één plaats voor alle teksten, met een test die ontbrekende vertalingen "
              "opspoort.", "applicatie/taal.py"),
    ("Facturatie", "Klantoverzicht per maand, een CSV om klaar te zetten voor de administratie en "
                   "een boekhoudbestand met één regel per post, inclusief btw en betaaltermijn.",
     "klant/rapportage.py"),
    ("Rapporten", "Maand-, jaar-, klant-, productie- en kaartrapporten uit de manifesteren, met "
                  "totalen, periode en het pad naar elke gecontroleerde kopie; plus het uploadbewijs "
                  "en het verzendrapport uit de uploadwachtrij, met de uitkomst van de controle op de "
                  "cloudkopie.", "klant/rapportage.py"),
    ("Planning", "De draaiplanning inlezen (CSV of een agenda-bestand), kaarten per dag tonen en "
                 "kaart-ID en productie voorstellen.", "klant/planning.py"),
    ("Tarieven", "Prijslijst per dienst, vaste pakketten, kostenberekening per draaidag en een CSV "
                 "voor de boekhouding.", "klant/tarieven.py"),
    ("Meldingen en kanalen", "Veertien kanalen (sms via CheapConnect, e-mail via SMTP, Slack, "
                             "Teams, Telegram, Signal, WhatsApp, een bureaubladmelding, een "
                             "geluidssignaal, een statuslampje, een webhook, een RSS-feed, een "
                             "Windows-melding en een logboekregel) en zes gebeurtenissen (dag- en "
                             "weeksamenvatting, bij een fout, bij gereed, bij een volle schijf en "
                             "bij stilstand), met per gebeurtenis een eigen kanaal; een kanaal dat "
                             "een sleutel of apparatuur vraagt zegt wat er mist in plaats van te "
                             "doen alsof er iets verstuurd is.", "applicatie/notifications.py"),
    ("Netwerk en verbindingen", "Twintig doorvoersoorten en protocollen met de nominale én de "
                                "praktijkdoorvoer en de versleuteling; rekent de overdrachtstijd "
                                "uit, leest de netwerkkaarten van de machine waarop je draait en "
                                "meet met een proefbestand wat er werkelijk naar een bestemming "
                                "gaat (onder een derde van de verwachting heet dat 'let op').",
     "doorgifte/netwerk.py"),
    ("Formaten", "Leest de kop van de bestanden op een kaart en zegt welk beeld- of geluidsformaat "
                 "er werkelijk staat (MXF, DPX, OpenEXR, ProRes, DNxHR, RAW-varianten), met de "
                 "fourcc van het beeldspoor als bewijs in plaats van de extensie.", "formaten/formaten.py"),
    ("Naslag", "De dragers, functietitels en branches met een bron per regel, plus de verwachte "
               "leestijd per drager; een onbekende functietitel wordt geweigerd met een voorstel.",
     "naslag/naslag.py"),
    ("Cloud en opslag", "Twintig cloud- en opslagdiensten met per dienst de verbinding, de mapnaam "
                        "en het advies; controleert of een bestemming echt synchroniseert en zet "
                        "bestanden zelf in een S3-compatibele opslag (AWS Signature v4, zonder extra "
                        "pakketten).", "doorgifte/cloud.py"),
    ("Platformen", "De compatibiliteitsmatrix van twintig besturingssystemen en platforms met de "
                   "eisen per platform, plus een zelfcontrole die de machine waarop je draait toetst "
                   "(pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte) en eerlijk "
                   "meldt wat niet te controleren viel.", "naslag/platformen.py"),
    ("Postproductie", "Twintig programma's waar het materiaal naartoe gaat, met per programma de "
                      "mapstructuur die het verwacht en het overdrachtsbestand (OpenTimelineIO, "
                      "Avid Log Exchange, of een inventaris); zet de overdracht klaar vanuit het "
                      "manifest, met een LEESMIJ waarin ook staat wat er bewust niet in zit.",
     "naslag/postproductie.py"),
    ("Controles", "De twintig controles van groep K (500-boek 201-220): vijf controlesommen "
                  "(SHA-256, SHA-512, BLAKE3, XXH3, CRC32), grootte, tijdcode, aantal, bitvergelijk, "
                  "leesfouten, bestandstype, notities, gaten in de nummering, dubbele hashes, "
                  "volledige mapvergelijking, teruglezen, steekproef, oude hashlijsten en periodieke "
                  "hercontrole; aan te roepen met `--verificatie` en een eigen controlesom per stuk.",
     "inname/verificatie.py"),
    ("Tijd en planning", "De twintig opties van groep L (500-boek 221-240): tijdvensters voor de upload "
                         "(nacht, weekend), de draaidag-, week- en maandplanning met een afvinklijst, "
                         "herinneringen, deadlinebewaking, aftellen, een schatting van de duur en de "
                         "wachttijd, pauzeren en hervatten, stilte tijdens het draaien, een herstartbeleid, "
                         "planning in- en uitvoer met agendakoppeling, de Nederlandse feestdagen en de "
                         "zomertijd via de tijdzone van de machine; te zien met `--venster`.",
     "applicatie/vensters.py"),
    ("Hardware", "De twintig uitbreidingen van groep O (500-boek 281-300): aanraakscherm, toetsenbord, "
                 "muis, barcode-scanner, labelprinter, statuslamp, noodaccu, temperatuursensor, kastventilator, "
                 "montagebeugel, kabelgoot, usb-hub, tweede kaartlezer, dockingstation, tweede monitor, "
                 "monitorstaander, kastslot, rfid-lezer, toetsenbordverlichting en noodstop — met per stuk de "
                 "aansluiting, het aandachtspunt en de bron, plus een echte controle van wat er op de machine "
                 "hangt (`--hardware`, `--hardware-controle`).", "werkspoor/hardware.py"),
    ("Onderhoud", "De negentien opties van groep P (500-boek 301-320): SMART-controle, temperatuurmeting, "
                  "urenteller, schrijfvolume per schijf, vervangingsadvies, een echte schijftest met teruglezen, "
                  "lees- en schrijfsnelheid, firmwareversie en updatevergelijking, terugroloptie, een "
                  "onderhoudslog dat tegen een afgebroken schrijfactie kan, een herinnering, de reservelezer, "
                  "een kabeltest, stofvrij houden, reiniging, de jaarlijkse keuring als afvinklijst en de "
                  "afschrijving; te zien met `--onderhoud` en `--onderhoud schijf|test|keuring`.",
     "werkspoor/onderhoud.py"),
    ("Herstel", "De elf foutscenario's van groep Q (500-boek 322-340): stroomuitval, een kaart die "
                "plots wegvalt, een volle schijf, leesfouten op de kaart, netwerk- en cloudstoringen, "
                "een geblokkeerd account, een beschadigde administratie, een gedeeltelijke upload, een "
                "antivirusblokkade en een losgeraakte schijf — elk met een herstelplan op grond van de "
                "tussenstand van de ingest (`--herstel`).", "opslag/herstel.py"),
    ("Bediening", "De negentien opties van groep R (500-boek 341-360): sneltoetsen, donkere en lichte "
                  "modus met gemeten contrast, grote letters, kleurenblindvriendelijk, spraak-, aanraak-, "
                  "muis- en toetsenbordbediening, voortgang, pictogrammen, uitleg in de app, "
                  "foutmeldingen in gewone taal, ongedaan maken, bevestigingsvensters, schermafdruk en "
                  "logboek exporteren (`--bediening`).", "werkspoor/bediening.py"),
    ("Commercie", "De vijftien opties van groep S (500-boek 364-380): abonnement, jaarlicentie, eenmalige "
                  "licentie met onderhoud, proefperiode, servicecontract en -afspraken, meerwerk, kosten "
                  "per terabyte, tarief per upload en per draaidag, staffelkorting, offerte, "
                  "winstberekening, groei- en investeringsplan (`--commercie`).", "klant/commercie.py"),
    ("Opleiding", "De twintig opties van groep T (500-boek 381-400): gebruikershandleiding, quickstart, "
                  "video-instructie, spiekbriefje uit de echte opties van het programma, stickertekst met "
                  "vaste regelbreedte, training, online cursus, oefenomgeving, testset, veelgestelde "
                  "vragen, foutcode-uitleg, onderhouds-, installatie- en netwerkhandleiding, checklists "
                  "voor draaidagen en storingen, rollen-uitleg, overdrachtsdocument, release notes uit het "
                  "CHANGELOG en een demonstratie (`--opleiding`).", "naslag/opleiding.py"),
    ("Kwaliteit", "De twintig opties van groep U (500-boek 401-420): unit-, integratie-, rook- en "
                  "acceptatietests, een testset met echte media (grote kaart, kleine bestanden, veel "
                  "bestanden, lange namen, vreemde tekens, lege en beschadigde bestanden), stresstest, "
                  "langzame kaart, snelheidsmeting, terugleescontrole, foutinjectie, herstart- en "
                  "netwerktest, en een regressielijst die bijhoudt wat eerder goed ging (`--kwaliteit`).",
     "opslag/kwaliteit.py"),
    ("Contracten", "De twintig opties van groep W (500-boek 441-460): leverings-, geheimhoudings- en "
                   "gebruiksafspraken, eigendom, bewaar- en uitleverplichting, aansprakelijkheid, "
                   "verzekering, garantie, klachtenprocedure, escalatiepad, contactpersonen, "
                   "responstijden, onderhoudsvenster, wijzigings- en releasebeleid, bewaartermijnen per "
                   "klant, verwijderbewijs, meldplicht bij een datalek en een jaarlijkse evaluatie "
                   "(`--contracten`). Termijnen en bedragen zijn invoer, niet verzonnen.",
     "klant/contracten.py"),
    ("Bewijsstukken", "De twaalf rapport- en bewijsopties van groep J (500-boek 181-200): "
                      "afleverbewijs per draaidag, hash-lijsten als spreadsheet (puntkomma, UTF-8-BOM) "
                      "en als PDF, leveringsnota, weekrapport, uitzonderingen- en fotorapport, "
                      "schijflabel, QR-label, inventarislijst, onderhoudsrapport en controlebewijs "
                      "(`--bewijsstukken`).",
     "klant/bewijsstukken.py"),
    ("Continuiteit", "De veertien opties van groep X en Z (500-boek): noodstroom met de overbrugtijd uit "
                     "gemeten verbruik en accucapaciteit, back-up van instellingen en logboek die echt "
                     "wordt weggeschreven en teruggelezen, hersteltest in een proefmap, en de toekomst: "
                     "grotere volumes, snellere netwerken, 8K en HDR getoetst tegen echte eisen, plannen "
                     "voor transcriptie, beeldherkenning en scenedetectie, een koppelvlak dat de echte "
                     "opdrachten van het programma als contract oplevert, en mobiele en afstandstoegang "
                     "met hun beveiligingseisen (`--continuiteit`). Wat nog niet gebouwd is heet "
                     "gebouwd=False.",
     "opslag/continuiteit.py"),
    ("Archief", "De acht opties van groep V (500-boek 422-440): archiefopdracht naar de cloud, "
                "archieflabel, wettelijke bewaarplicht met de datum waarop iets weg mag, "
                "einde-project-archivering met controle vooraf, archiefrapport en -melding, "
                "archiefruimte met waarschuwing bij een vol raken, en een archiefbeleid dat de "
                "termijnen per soort materiaal toetst (`--archief`).",
     "opslag/archief.py"),
    ("Kaarten", "De negentien opties van 250-boek groep A (camera's en kaarten): cameraprofielen per "
                "merk, kaarttype-herkenning uit de echte mapstructuur, meerdere kaarten per camera, "
                "kaartserienummers, formaatcontrole op de bestandskoppen, kaartgeschiedenis, verloren "
                "bestanden zoeken, dubbele opnamen, clipnummer-controle met de gaten erin, "
                "klokafwijking tussen camera's, RAW en proxy scheiden, audiobronnen, drone- en "
                "actioncam-profielen, twee lezers als controle, de uitsluitlijst per camera, de "
                "doelstructuur, firmware uit de metagegevens, opnamelocatie en het wisselen van kaarten "
                "(`--kaarten`).",
     "inname/cameras_kaarten.py"),
    ("Prestaties", "De vier openstaande opties van 250-boek groep B (ingest-prestaties en schrijven): "
                   "netwerkopslag als eerste kopie, procesprioriteit met nice en ionice, overnemen op "
                   "een tweede machine en het leespatroon optimaliseren met een echte meting van de "
                   "blokgrootte (`--prestaties`).",
     "inname/ingest_prestaties.py"),
    ("Opslag en archief", "De vijftien opties van 250-boek groep C (opslag, RAID en archief): RAID-1 "
                          "als bestemming met de bruikbare ruimte van de kleinste schijf, een "
                          "archiefschijf na goedkeuring, een LTO-catalogus, bewaarbeleid per productie, "
                          "opslaglabel, mapstructuur per klant, archiefindex, maandrapport, "
                          "schijfvergelijking, het monitoren van behuizingen, hercontrole na een jaar, "
                          "terugzetten uit het archief, een quarantainemap, meerdere archieflagen en "
                          "vaste stationsletters (`--opslag`).",
     "opslag/opslag_archief.py"),
    ("Netwerk", "De zestien opties van 250-boek groep D (netwerk en verbindingen): netwerkcontrole "
                "vooraf, SMB/NFS/SFTP, doorvoer echt meten met een proefbestand, verbindingsherstel met "
                "oplopende wachttijd, routekeuze, bandbreedteverdeling, VPN, netwerklogboek, wifi "
                "afraden, een tweede locatie, Wake-on-LAN, de status van een netwerkschijf, "
                "serverprioriteit, meerdere bestemmingen tegelijk, een trage netwerklaag en de "
                "verbindingskwaliteit (`--verbindingen`).",
     "doorgifte/netwerk_verbindingen.py"),
    ("Cloudsynchronisatie", "De zeventien opties van 250-boek groep E (cloudplatformen en "
                            "synchronisatie): extra synchronisatiediensten naast wat er al is, "
                            "S3-voorinstellingen, de mapstructuur spiegelen, slimme uploadvolgorde, "
                            "uploaden na goedkeuring, uploadgeschiedenis, dubbele uploads opsporen, de "
                            "opslaglimiet, versleuteld verzenden, cloudopruiming, deelbare links, een "
                            "dagrapport, hervatten na een storing, een nachtvenster, accounts per "
                            "klant, een cloudcontrole en een spoedupload (`--cloudsync`).",
     "doorgifte/cloud_synchronisatie.py"),
    ("Sleutels en beveiliging", "De dertien openstaande opties van 250-boek groep F (accounts, "
                                "sleutels en beveiliging): een sleutelhanger of pincode uitgeven en "
                                "aanmelden, sessies tonen en op afstand beeindigen, rechten op een "
                                "tijdvenster en per machine, vergrendeling bij inactiviteit, een "
                                "sleutelregister, een beveiligde gegevensmap, een back-up van accounts, "
                                "noodtoegang, roigeschiedenis, een machinegebonden licentie en het "
                                "overdragen daarvan (`--sleutels`).",
     "applicatie/accounts_sleutels.py"),
    ("Naleving", "De vijftien openstaande opties van 250-boek groep G (controle, logboek en "
                 "naleving): een dagzegel op het logboek, doorsturen naar een centrale logserver, "
                 "bewaarplicht, een verklaring van herkomst, een persoonsgegevensregister, toegangs- "
                 "en wijzigingsrapporten, bestandshistorie, hercontrole op verzoek, een digitale "
                 "handtekening, een productie verzegelen, het beoordelen van een land, een "
                 "verzekeringsbewijs, zoeken in het logboek en het bundelen van foutmeldingen "
                 "(`--naleving`).",
     "naslag/controle_naleving.py"),
    ("Opleverrapport", "De vijftien opties van 250-boek groep H (rapportage en oplevering): een "
                       "rapport in eigen huisstijl en in klantstijl, een samenvatting van een pagina, "
                       "een leveringsnota, een schijflabel, een QR-label, een maand- en jaaroverzicht, "
                       "een bewijs van upload, een verzendrapport, een fotorapport, het rapport als "
                       "PDF en spreadsheet, automatisch versturen, een uitzonderingenrapport en een "
                       "voorblad met samenvatting (`--opleverrapport`).",
     "klant/opleverrapport.py"),
    ("Media en preview", "De zeventien opties van 250-boek groep I (media verwerken en preview): "
                         "proxy's volgens specificatie, tijdcode in het beeld, audio-normalisatie, "
                         "een contactsheet per clip, een posterframe kiezen, kleurmetagegevens, "
                         "HDR-scheiding, framerate-controle, resolutiemix, lengtecontrole, geluid "
                         "koppelen, transcriptietaken, reviewversies, een watermerk op previews, "
                         "inventarisatie, slimme thumbnails en formaat omzetten (`--media`). De "
                         "software leest geen videobeeld uit; wat niet kan heet 'onbekend' in plaats "
                         "van een gok.",
     "inname/media_preview.py"),
    ("Werkproces", "De zeventien opties van 250-boek groep J (werkproces, planning en set): "
                   "draaidagplanning, een setformulier, kaartnummers uitgeven, een statusbord, "
                   "terugkoppeling naar de set, wachttijd voorspellen, een draaiboek koppelen, "
                   "verdelen over machines, een takenlijst, een verantwoordelijke per kaart, een "
                   "defectlogboek, notities, proefdraaien, een inwerkmodus, een productie afsluiten "
                   "en heropenen met reden, en een sjabloon per klant (`--werkproces`).",
     "werkspoor/werkproces_planning.py"),
    ("Klant en goedkeuring", "De vijftien opties van 250-boek groep K (klant, samenwerking en "
                             "goedkeuring): een klantportaal, goedkeuring met een echt "
                             "goedkeuringsbewijs, klantopmerkingen per tijdcode, leverings- en "
                             "serviceafspraken per klant, voorrang per klant, klantgeschiedenis, "
                             "contactpersonen, kosten per productie, klantfeedback, een statuspagina, "
                             "meldingen naar de klant, vertrouwelijkheid, een "
                             "geheimhoudingsbevestiging en klantspecifieke naamgeving (`--samenwerking`).",
     "klant/klant_samenwerking.py"),
    ("Kiosk en stroom", "De zestien opties van 250-boek groep L (kiosk, behuizing en stroom): "
                        "kioskmodus met een onderhoudsuitweg, grote knoppen voor handschoenen, een "
                        "statuslampje, een geluidssignaal als echt WAV-bestand, voedingscontrole met "
                        "overbrugtijd, nette afsluiting voor de stroom valt, temperatuur en "
                        "luchtstroom, een behuizings- en vergrendelingsplan, kabelcontrole, autostart "
                        "als systemd-dienst, onderhoudsmodus, staand scherm, aanraakkalibratie, "
                        "bediening zonder toetsenbord, nachtmodus en stroomverbruik in kWh en kosten "
                        "(`--kiosk`).",
     "werkspoor/kiosk_behuizing.py"),
    ("Beheer en support", "De zestien opties van 250-boek groep M (onderhoud, updates en support): "
                          "bijwerken met terugrol, een updatekanaal, bijwerken buiten draaidagen, een "
                          "zelftest, een diagnosebundel, een foutcode verklaren, hulp zoeken, "
                          "sneltoetsen, vervangingsadvies per machine, instellingen terugzetten, een "
                          "proefomgeving, een serviceverzoek, herstel van instellingen, "
                          "machinegebeurtenissen, een lezer overschakelen en een werkstation keuren "
                          "tegen echte eisen (800 MB/s lezen, 700 schrijven, 100 netwerk, geen "
                          "leesfouten) (`--beheer`).",
     "naslag/beheer_support.py"),
    ("Koppelingen", "De vijftien opties van 250-boek groep N (koppelingen met andere software): een "
                    "montagemap met geldige FCP7-XML, een asset-import met MAM-kolommen, montagebins, "
                    "een tijdcode-overzicht met echte frames-omrekening, een leeg project, een "
                    "3D-LUT als echt .cube-bestand, ondertiteling als SRT, een planningstool inlezen, "
                    "een weekrapport als RFC822-bestand, een statuskaart voor een dashboard, een "
                    "melding voor een teamkanaal, een agenda als iCalendar, een backuptaak, een "
                    "wachtwoordkluis en een cameratools-rapport (`--koppeling`).",
     "werkspoor/koppelingen_software.py"),
    ("Bedrijfsvoering", "De veertien openstaande opties van 250-boek groep O (bedrijfsvoering en "
                        "dienstverlening): een prijslijst per dienst, kosten per draaidag, pakketten "
                        "met het echte voordeel, een maandabonnement, een licentiemodel, een "
                        "proefperiode, een servicecontract, storingafspraken op urgentie, een "
                        "verzekeringsbewijs, oplevering aan de eindklant, capaciteitsplanning met het "
                        "jaar van een tweede machine, onderscheidend vermogen, een opleidingsplan en "
                        "een demonstratiemodus. Bedragen komen uit de invoer of uit `klant/tarieven.py` en "
                        "`klant/commercie.py`, niet uit de lucht (`--bedrijf`).",
     "klant/bedrijfsvoering.py"),
    ("Vijftigboek", "De vijfendertig opties uit het 50-boek die nog openstonden: droogloop, de keuze "
                    "van controlesom met een waarschuwing buiten SHA-256, te kleine of lege bestanden "
                    "opsporen, twee-persoonscontrole, kaart-ID-controle, NAS- en serverbestemming, "
                    "mappen vooraf aanmaken, veilig ontkoppelen, twee kaarten tegelijk, "
                    "blokniveau-verificatie, extra clouddoelen met bron per dienst (van OneDrive tot "
                    "MinIO, en eerlijk over wat er nog niet is), een uploadvenster, versleutelde "
                    "upload, uploadbewijs per bestand, een netwerkshare als bestemming, eigen rollen "
                    "samenstellen, een tweede factor, wachtwoordverloop, tijdgebonden toegang, een "
                    "gastaccount dat alleen mag lezen, productietoewijzing per gebruiker, rechten per "
                    "productie, proxykeuze, contactsheets, geluids- en metadatacontrole, "
                    "reviewupload, automatisch hernoemen, werkbon, draaidag-afvinklijst, "
                    "terugkoppeling naar de set, sjablonen per klant, automatisch bijwerken, "
                    "instellingen exporteren en een diagnosebundel (`--vijftig`, `--doelen`, "
                    "`--rechten`, `--setwerk`).",
     "werkspoor/vijftig_ingest.py, werkspoor/vijftig_netwerk.py, werkspoor/vijftig_rechten.py, werkspoor/vijftig_media.py"),
    ("Verzenden",
     "Verzenden van bestanden naar een eigen andere computer of naar een videodienst: FTP met de eigen middelen van Python, SFTP via het programma van het systeem (het wachtwoord gaat nooit mee op de opdrachtregel), en het uploaden naar Vimeo en YouTube met de sleutel uit de omgeving.",
     "doorgifte/overdracht_diensten.py"),
    ("Controlesommen",
     "De controlesommen BLAKE3 en XXH3, allebei volledig in Python. Ze werken ook als de pakketten blake3 en xxhash niet op de machine staan; staan ze er wel, dan komt er hetzelfde uit.",
     "inname/controlesommen.py"),
    ("Signalering",
     "Meldingen zonder bureaublad (een bericht naar een meldingsdienst of een webhook), het statuslampje op de kast over het netwerk, en de hartslag voor een lamp die zijn kleur zelf niet onthoudt.",
     "doorgifte/signalering.py"),
    ("Apparatuur",
     "De labelprinter (echte ZPL- en ESC/POS-opdrachten voor een schijflabel), het ophalen en vergelijken van een updatemaniest zonder ooit stil te installeren, en het herstartbeleid met oplopende wachttijd dat een herstart overleeft.",
     "doorgifte/apparatuur.py"),
    ("Sony-formaten",
     "Het codeclabel uit de kop van een .mxf-bestand lezen (X-OCN en verwante codecs), bepalen of een set OP1a of OP-Atom is, en de eerlijke uitkomst bij XAVC: dat blijkt uit de kaartstructuur en niet uit de codec.",
     "formaten/formaten_sony.py"),
    ("Kofferstatus",
     "De flightcase in de gaten houden: het statusbericht van deze machine (activiteit, kaart, productie, voortgang, lezers, schijven, waarschuwingen en de laatste ingest), het wegschrijven en teruglezen met de leeftijd erbij, publiceren naar een share of cloudmap, en de hartslag die de status met vaste tussenpozen bijwerkt.",
     "applicatie/kofferstatus.py"),
    ("Statusdienst op de koffer",
     "Een klein leesadres op de koffer zelf: /status.json met het hele bericht en een pagina die zichzelf elke twintig seconden ververst, zodat een scherm op de set of een telefoon in hetzelfde netwerk kan meekijken.",
     "applicatie/statusserver.py"),
    ("Meldpunt in de studio",
     "Koffers die op een vreemd netwerk staan kunnen het dashboard niet bereiken; elke koffer meldt zijn stand daarom aan het meldpunt, dat er zijn eigen tijdstip van ontvangst bij zet en de standen per koffer bewaart zodat het dashboard ze met de leeftijd erbij kan tonen.",
     "applicatie/koffermeldpunt.py"),
    ("Locatie van de koffer",
     "Waar de flightcase staat: naam, adres en coördinaten, die meereizen in het statusbericht zodat de studio kan zien waar elke koffer is; de afstand en de kompasrichting vanaf de eigen locatie (haversine, zestien richtingen), een link naar de kaart en de eerlijke gevallen — geen plaats gemeld, geen coördinaten, dus geen afstand.",
     "applicatie/locatie.py"),
    ("Dag- en weekrapportage (zesde boek, groep EB)",
     "De twintig opties van groep EB uit het zesde optieboek, elk een echte functie: "
     "wat de optie belooft, wat de functie teruggeeft en waar de grens ligt.",
     "applicatie/dagrapportage.py"),
    ("Storingen en incidenten vastleggen (zesde boek, groep EC)",
     "De twintig opties van groep EC uit het zesde optieboek, elk een echte functie: "
     "wat de optie belooft, wat de functie teruggeeft en waar de grens ligt.",
     "applicatie/incidenten.py"),
    ("Preview en proxy's (zesde boek, groep EF)",
     "De twintig opties van groep EF uit het zesde optieboek, elk een echte functie: "
     "wat de optie belooft, wat de functie teruggeeft en waar de grens ligt.",
     "inname/preview_proxies.py"),
    ("Materiaal van derden (zesde boek, groep EP)",
     "De twintig opties van groep EP uit het zesde optieboek, elk een echte functie: "
     "wat de optie belooft, wat de functie teruggeeft en waar de grens ligt.",
     "applicatie/materiaal_derden.py"),
    ("Diagnose en support (zesde boek, groep ET)",
     "De twintig opties van groep ET uit het zesde optieboek, elk een echte functie: "
     "wat de optie belooft, wat de functie teruggeeft en waar de grens ligt.",
     "applicatie/diagnose.py"),
    ("Documentatie en opleiding (zesde boek, groep EU)",
     "De twintig opties van groep EU uit het zesde optieboek, elk een echte functie: "
     "wat de optie belooft, wat de functie teruggeeft en waar de grens ligt.",
     "applicatie/documentatie.py"),
]

# (onderdeel, aantal, waarvoor, let op)
ONDERDELEN: list[tuple[str, list[tuple[str, str, str, str]]]] = [
    ("Camera's, kaarten en dragers", [
        ("Camerakaart per draaiende camera", "2 tot 6",
         "Elke camera zijn eigen kaart, zodat een draaidag niet op één kaart past.",
         "Zelfde merk en soort per camera; kaartnummers in de planning zetten."),
        ("Kaartlezer met vaste kabel of hub", "2",
         "Innemen van CFexpress/SD; een tweede lezer vangt op als er één hapert.",
         "UASP en eigen voeding; goedkope hubs vallen weg bij grote bestanden."),
        ("Reservekaartlezer", "1",
         "Vervanging als een lezer tijdens een draaidag uitvalt.",
         "Zelfde type als de lezers in gebruik; houd hem getest."),
        ("Labelprinter of nummerstickers", "1 set",
         "Kaarten fysiek nummeren dat overeenkomt met de kaart-ID in de software.",
         "Nummering moet overeenkomen met het veld Kaart-ID."),
    ]),
    ("Innamemachines", [
        ("Innamecomputer (mini-pc of laptop)", "1, later 2",
         "De machine die kaarten inneemt en naar de twee bestemmingen schrijft.",
         "Windows 10/11 64-bit, 16 GB, NVMe voor het besturingssysteem; "
         "USB-poorten die los van elkaar hun snelheid halen."),
        ("Reserve-innamemachine", "1",
         "Als de eerste uitvalt kun je direct door, met dezelfde accounts en instellingen.",
         "Zelfde softwareversie en dezelfde gegevensmap; test hem per kwartaal."),
        ("Behuizing of kiosk voor de innameplek", "1",
         "Vast opgestelde innameplek met de lezers en de schijven op één plek.",
         "Ruimte voor ventilatie; de schijven mogen niet in de zon of op een warme plank staan."),
    ]),
    ("Opslag en back-up", [
        ("SSD voor bestemming 1", "1",
         "Eerste onafhankelijke kopie van elke kaart.",
         "Vaste eigen schijf, geen systeemschijf; minimaal 2 TB, liefst 4 TB."),
        ("SSD voor bestemming 2", "1",
         "Tweede onafhankelijke kopie; dat is het vangnet als de eerste uitvalt.",
         "Andere behuizing dan bestemming 1; nooit dezelfde schijf of dezelfde behuizing."),
        ("NAS of server voor archief", "1",
         "Bewaren van geleverd werk en van de hashlijsten.",
         "Twee schijven in spiegel (RAID1) en een externe schijf die buiten de deur staat."),
        ("Externe schijf voor de off-site kopie", "2",
         "Om beurten mee naar huis: één schijf in gebruik, één op een andere plek.",
         "Versleutelen en labelen met de periode die erop staat."),
        ("USB-kabels en stroomadapters op reserve", "2 van elk",
         "Kabels en voedingen zijn de meest voorkomende storing bij hoge doorvoer.",
         "Korte, dikke kabels; geen verlengstukken tussen kaartlezer en computer."),
    ]),
    ("Netwerk en verbinding", [
        ("Netwerkswitch, 1 Gbit of liever 2,5 Gbit", "1",
         "Upload naar de cloud en verbinding met de NAS.",
         "Uploads van honderden gigabytes zijn met 1 Gbit traag; 2,5 Gbit is merkbaar sneller."),
        ("Bedrade verbinding (geen wifi) voor de innamecomputers", "per machine",
         "Wifi valt weg bij grote uploads; een draad is de enige betrouwbare weg.",
         "Leg de kabel naar de vaste plek waar de inname staat."),
    ]),
    ("Werkplek en stroom", [
        ("UPS voor de schijven en de innamecomputer", "1",
         "Stroomuitval tijdens het schrijven is de belangrijkste oorzaak van half werk.",
         "Met eigen accu en minimaal vijftien minuten; getest met de zwaarste belasting."),
        ("Schakelbare stekkerdoos per bestemming", "2",
         "Schijven pas aanzetten als de computer draait, in de vaste volgorde.",
         "Volgorde op de doos schrijven; aanzetten in dezelfde volgorde als de software meldt."),
    ]),
    ("Software en licenties", [
        ("Windows 10 of 11 Pro, 64-bit", "per machine",
         "De software draait op Windows; Pro voor beleid en versleuteling.",
         "Windows 10 Home kan ook, maar zonder schijfversleuteling en beleidsregels."),
        ("Microsoft 365 OneDrive-abonnement", "1 gezin/team",
         "De uploadwachtrij zet gecontroleerde kopieën in de map die OneDrive synchroniseert.",
         "Onbeperkte opslag vraagt het juiste abonnement; reken de ruimte door."),
        ("736 MB tot 300 GB aan videobewerking (optioneel)", "-",
         "Voor het bekijken van het ingelezen materiaal op de innamecomputer.",
         "Op de innamecomputer is een viewer genoeg; monteren gebeurt op de montagecomputer."),
    ]),
    ("Diensten en abonnementen", [
        ("Sms-tegoed bij CheapConnect", "-",
         "Melding bij een mislukte ingest of controle, ook buiten kantoor.",
         "Afzender is eigen nummer of maximaal elf letters; reken op circa 7 cent per bericht."),
        ("Cloudopslag", "per gebruik",
         "De kopie die naar OneDrive gaat is de derde plek naast de twee schijven.",
         "De cloud vervangt geen schijf; houd de twee lokale kopieën leidend."),
        ("Back-up van de gegevensmap", "-",
         "Accounts, instellingen, logboek en uploadwachtrij staan in de gegevensmap.",
         "Die map hoort in de back-up; zonder logboek verlies je het bewijs."),
    ]),
]


#: Sfeerbeelden bij het ontwerp: een impressie van de set en de weg die het materiaal gaat, in de
#: eigen huisstijl van Werdens Media (licht met veel wit, accent #2ea3f2, diep blauw #1e73be en de
#: merkgradient). Het zijn geen schermafdrukken van de software en er staat geen logo, merknaam of
#: letter in: de echte schermen maakt de software zelf. De bestanden staan in docs/ontwerpbeelden/
#: als JPEG, zodat de PDF-printer ze zonder hulppakketten kan insluiten.
ONTWERPBEELDEN: list[tuple[str, str]] = [
    ("01-innameset.jpg",
     "Het hart van de set: één kist met een scherm en sleuven voor de kaarten. Het scherm laat zien "
     "wat er op dat moment wordt ingelezen, gekopieerd en gecontroleerd."),
    ("02-werkplek.jpg",
     "Op kantoor, in de truck of op afstand: hetzelfde overzicht op een groot scherm, met de "
     "voortgang van beide kopieën en de controles erachter."),
    ("03-gegevensstroom.jpg",
     "De weg die elk bestand gaat: van de kaart naar twee onafhankelijke kopieën, elk met een eigen "
     "controle, en pas daarna naar de wolk. Het verzegelde document onderaan is het bewijs."),
    ("04-oplevering.jpg",
     "Wat de klant in handen krijgt: de kist met de twee schijven met dezelfde inhoud, een schijf met "
     "de documentatie en het opstartbare hulpmiddel, en het afleverbewijs."),
]


def maak_onderdelenlijst() -> Path:
    pdf = PdfDocument("Onderdelenlijst")
    pdf.kop("Onderdelenlijst media-inname")
    pdf.regel(f"Werdens Media · opgesteld {date.today().strftime('%d-%m-%Y')}", grootte=9)
    pdf.alinea(
        "Deze lijst is bedoeld om te bestellen en te controleren. Per regel staat wat je nodig hebt, "
        "hoeveel, waarvoor het dient en waar je op moet letten. De eerste twee regels onder Opslag "
        "zijn niet optioneel: twee werkelijk onafhankelijke kopieën zijn de kern van de hele opzet. "
        "Wat als optioneel staat aangemerkt mag wachten; de rest is nodig om de software zoals "
        "beschreven te gebruiken.")
    for titel, regels in ONDERDELEN:
        pdf.kop(titel, grootte=13)
        for naam, aantal, waarvoor, let_op in regels:
            pdf.regel(f"{naam}  —  {aantal}", grootte=10, vet=True)
            pdf.alinea(f"Waarvoor: {waarvoor}", grootte=9.5, ruimte_na=2)
            pdf.alinea(f"Let op: {let_op}", grootte=9, ruimte_na=8)
        pdf.ruimte(4)
    pdf.kop("In welke volgorde aanschaffen", grootte=13)
    for stap in (
        "1. Twee bestemmingsschijven en een UPS. Zonder deze twee begint het innemen niet.",
        "2. Twee kaartlezers met eigen voeding en korte kabels, plus één reserve.",
        "3. Bedrade netwerkverbinding en, als uploads groot zijn, een 2,5 Gbit-switch.",
        "4. Nas en de twee externe schijven voor de kopie buiten de deur.",
        "5. Reserve-innamemachine en de kioskbehuizing als de innameplek vast wordt.",
        "6. Pas daarna de extra's: labelprinter, extra camera's, extra kaarten.",
    ):
        pdf.regel(stap, grootte=10, inspring=8)
    pdf.pagina_einde()
    uit = DOCS / "onderdelenlijst.pdf"
    return pdf.opslaan(uit)


def maak_ontwerp() -> Path:
    pdf = PdfDocument("Ontwerp")
    pdf.kop("Ontwerp media-inname")
    pdf.regel(f"Werdens Media · opgesteld {date.today().strftime('%d-%m-%Y')}", grootte=9)
    pdf.kop("Uitgangspunten", grootte=13)
    for punt in (
        "De bronkaart wordt nooit gewijzigd, verplaatst of geformatteerd. De kaart gaat pas weg als "
        "er twee gecontroleerde kopieën zijn.",
        "Elke kopie wordt teruggelezen en met SHA-256 vergeleken voordat hij zijn definitieve naam "
        "krijgt. Het manifest per kopie is het bewijs.",
        "Nooit stil iets overslaan: overgeslagen bestanden, leesfouten en mislukte uploads staan met "
        "de reden in het resultaat en in het logboek.",
        "Werken met rollen: kijken, controleren, innemen en beheren zijn losse rechten.",
        "Eén bestand per keer is de kern, en de software kan tot acht bestanden tegelijk kopiëren "
        "voor wie snelheid nodig heeft.",
    ):
        pdf.regel(f"• {punt}", grootte=10, inspring=6)

    pdf.kop("Opbouw van de software", grootte=13)
    for onderdeel, doet, bestand in MODULES:
        pdf.regel(f"{onderdeel}  ·  {bestand}", grootte=10, vet=True)
        pdf.alinea(doet, grootte=9.5, ruimte_na=6)

    pdf.kop("Gegevensstroom tijdens een ingest", grootte=13)
    for stap in (
        "1. De kaart wordt gelezen; systeembestanden en eigen uitsluitpatronen worden overgeslagen "
        "en met de reden gemeld.",
        "2. Voor elke bestemming wordt een tussenmap gemaakt met een journaal. Er wordt nooit direct "
        "op de eindnaam geschreven.",
        "3. Elk bestand wordt gekopieerd met een eigen hash, direct naar de schijf geschreven en "
        "daarna geforceerd naar de schijf (fsync).",
        "4. Na alle bestanden wordt elke tussenmap teruggelezen en met het manifest vergeleken.",
        "5. Pas als de controle slaagt krijgt de tussenmap zijn definitieve naam.",
        "6. De gecontroleerde kopie gaat in de uploadwachtrij naar OneDrive, met het padsjabloon "
        "per klant, productie en datum.",
        "7. Afleverbewijs (PDF) en hashlijst (CSV) worden in de map Bewijs naast de productiemap "
        "geschreven en de ingest komt in de geschiedenis.",
    ):
        pdf.regel(stap, grootte=10, inspring=6)

    pdf.kop("Zo kan het eruitzien", grootte=13)
    pdf.alinea(
        "Een impressie van de set en van de weg die het materiaal gaat, in de eigen huisstijl van "
        "Werdens Media. Dit zijn sfeerbeelden en geen schermafdrukken van de software: het echte "
        "scherm staat in de afbeeldingen die de software zelf maakt, en die staan bij het dashboard "
        "in het archief van de broncode. Er staat geen logo, geen merknaam en geen letter in deze "
        "beelden; dit is eigen pilotsoftware en geen Gravity Media-product.", grootte=9.5)
    for bestand, onderschrift in ONTWERPBEELDEN:
        pad = BEELDEN / bestand
        if not pdf.afbeelding(pad, breedte=430):
            raise SystemExit(f"Beeld ontbreekt of is geen JPEG: {pad}")
        pdf.regel(onderschrift, grootte=8.5, ruimte_na=10.0)

    pdf.kop("Rollen en rechten", grootte=13)
    pdf.tabel(["Rol", "Mag"],
              [["Beheerder", "Alles: innemen, controleren, uploaden, instellingen, gebruikers, logboek"],
               ["Operator", "Innemen, kopieën controleren en uploaden naar OneDrive"],
               ["Controleur", "Bestaande kopieën controleren en documenten lezen"],
               ["Kijker", "Alleen documenten en uitleg lezen"]],
              breedtes=[0.22, 0.78])

    pdf.kop("Waar de gegevens staan", grootte=13)
    pdf.alinea(
        "Instellingen, accounts, het logboek en de uploadwachtrij staan in de gegevensmap van de app "
        "(standaard onder de lokale toepassingsgegevens, in te stellen met een omgevingsvariabele). "
        "Nooit in de map van de software en nooit in het archief van de broncode. Van elke kopie "
        "staat het manifest in de kopie zelf; daarmee is elke controle later te herhalen zonder de "
        "software van die dag.")

    pdf.kop("Beveiliging en bewijs", grootte=13)
    for punt in (
        "Wachtwoorden als PBKDF2-HMAC-SHA256 met eigen salt; blokkade na vijf pogingen en een "
        "wachtwoordbeleid met verloop en hergebruik.",
        "Elke regel in het logboek heeft een eigen zegel in een ketting, zodat aanpassen, tussenvoegen "
        "of weghalen zichtbaar is; het dashboard toont of de ketting klopt.",
        "Eén reservebeheerder die de beheerderstaak kan overnemen, beschermd tegen verwijderen.",
        "Melding naar buiten bij een mislukte controle, een ingest met leesfouten, een geslaagde of "
        "mislukte aanmelding en een geweigerde handeling.",
    ):
        pdf.regel(f"• {punt}", grootte=10, inspring=6)

    pdf.kop("Grenzen van dit ontwerp", grootte=13)
    for punt in (
        "Het innemen van de bronkaart formatteren of de enige kopie opruimen zit er bewust niet in: "
        "de tweede kopie is het vangnet.",
        "Het meten van twee kaartlezers tegelijk en de slijtagecijfers van de schijven zijn alleen op "
        "de eigen hardware te bevestigen; de software meldt wat het systeem zegt en anders onbekend.",
        "De software is geen montagesoftware; hij levert gecontroleerd materiaal en bewijs.",
    ):
        pdf.regel(f"• {punt}", grootte=10, inspring=6)
    pdf.pagina_einde()
    uit = DOCS / "ontwerp.pdf"
    return pdf.opslaan(uit)


def main() -> None:
    for pad in (maak_onderdelenlijst(), maak_ontwerp()):
        print(pad)


if __name__ == "__main__":
    main()