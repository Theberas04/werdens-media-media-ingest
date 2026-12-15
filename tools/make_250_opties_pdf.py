#!/usr/bin/env python3
"""Bouwt het tweede optieboek (HTML + A4-PDF) met 250 aanvullende opties.

De opmaak en de PDF-printer komen uit tools/make_opties_pdf.py, zodat beide
documenten dezelfde huisstijl houden.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "/home/hermes/tools")

from make_opties_pdf import CSS, print_pdf  # noqa: E402

HTML_PATH = ROOT / "docs" / "opties-250-uitbreidingen.html"
PDF_PATH = ROOT / "docs" / "opties-250-uitbreidingen.pdf"

GROUPS: list[tuple[str, str, list[tuple[str, str]]]] = [
    ("A", "Camera's en kaarten", [
        ("Cameraprofielen per merk", "Vaste instellingen en de verwachte mapstructuur per cameramerk en -model."),
        ("Kaarttype-herkenning", "CFexpress, SD, CFast of SxS herkennen en de juiste leesroute kiezen."),
        ("Meerdere kaarten per camera", "De A- en B-kaart van één camera als set innemen en aan elkaar koppelen."),
        ("Kaartserienummers vastleggen", "Het serienummer van de kaart bij de ingest bewaren voor het terugvinden."),
        ("Formaatcontrole", "Waarschuwen als een kaart afwijkend geformatteerd is."),
        ("Kaartgeschiedenis", "Per kaart-ID tonen wanneer en hoe vaak hij eerder is ingenomen."),
        ("Verloren bestanden zoeken", "Bestanden buiten de standaardmappen van de camera alsnog vinden."),
        ("Dubbele opname-detectie", "Clips met overlappende tijdcode markeren als vermoedelijk dubbel opgenomen."),
        ("Clipnummer-controle", "Gaten in de clipnummering melden, bijvoorbeeld C001 en dan C003."),
        ("Camera-klok afwijking", "Het verschil tussen cameratijd en werkelijke tijd melden."),
        ("RAW- en proxykaarten scheiden", "Aparte regels voor camera's die naast RAW ook proxy's wegschrijven."),
        ("Audio-apparaten", "Externe audiorecorders met eigen kaart als aparte bron innemen."),
        ("Drone- en actioncam-profielen", "Afwijkende mapstructuren van drones en actioncams herkennen."),
        ("Twee lezers als controle", "Dezelfde kaart via een tweede lezer lezen en de uitkomst vergelijken."),
        ("Uitsluitlijst per camera", "Bestanden die een camera altijd meestuurt maar die je nooit nodig hebt."),
        ("Cameranaam in de structuur", "De cameranaam als mapniveau in plaats van alleen het kaartnummer."),
        ("Firmware uitlezen", "De firmwareversie van de camera uit de metadata tonen."),
        ("Opnamelocatie", "GPS- of locatiegegevens uit de metadata in het rapport zetten."),
        ("Kaart wisselen op een draaidag", "Een nieuwe kaart in dezelfde productie automatisch doorlopend nummeren."),
    ]),
    ("B", "Ingest-prestaties en schrijven", [
        ("Parallelle stromen", "Meerdere bestanden tegelijk kopiëren met een instelbaar aantal."),
        ("Buffergrootte instellen", "De lees- en schrijfbuffer aanpassen aan kaartlezer en SSD."),
        ("Netwerkopslag als eerste kopie", "Eerst naar een snelle server schrijven en daarna naar de SSD's."),
        ("Snelheidsmeting per schijf", "Tijdens de ingest zien welke schijf de doorvoer beperkt."),
        ("Temperatuurbewaking", "Waarschuwen als een SSD of kaartlezer te warm wordt."),
        ("Pauzeren en doorgaan", "Een lopende ingest tijdelijk stilzetten zonder de controle te verliezen."),
        ("Procesprioriteit", "De ingest voorrang geven op andere taken op de machine."),
        ("Bestandsvolgorde per grootte", "Van klein naar groot of omgekeerd, instelbaar per productie."),
        ("Vooraf inventariseren", "De kaart eerst volledig scannen zodat de geschatte tijd klopt."),
        ("Tussenstand bewaren", "Elke minuut een tussenstand wegschrijven zodat niets verloren gaat."),
        ("Overnemen op een tweede machine", "Een ingest voortzetten op een ander werkstation."),
        ("Leespatroon optimaliseren", "Sequentieel lezen waar de kaart dat toelaat."),
        ("Schrijfcache uitzetten", "Direct schrijven zonder cache voor maximale zekerheid."),
        ("Trage kaart melden", "Melden wanneer een kaart trager is dan zijn klasse belooft."),
        ("Doorvoerplafond", "Een maximum instellen zodat andere taken kunnen doorwerken."),
        ("Bestandsteller", "Tijdens de ingest zien hoeveel bestanden er nog te gaan zijn."),
        ("Herstel zonder dataverlies", "Na stroomuitval de laatste onvolledige bestanden automatisch opnieuw kopiëren."),
    ]),
    ("C", "Opslag, RAID en archief", [
        ("RAID-1 als bestemming", "Twee schijven als één bestemming met dubbele veiligheid."),
        ("Archiefschijf na goedkeuring", "Materiaal automatisch naar een langzame archiefschijf verplaatsen."),
        ("LTO-tapekoppeling", "Naar tape archiveren volgens een vaste catalogus."),
        ("Bewaarbeleid per productie", "Instellen hoe lang materiaal op de SSD blijft staan."),
        ("Schijfvervanging voorspellen", "Op basis van leeftijd en gebruik aangeven wanneer vervangen verstandig is."),
        ("Opslaglabel genereren", "Een leesbaar label met productie, datum en kaartnummers."),
        ("Mapstructuur per klant", "Een vaste structuur afdwingen zodat alles terug te vinden is."),
        ("Archiefindex", "Eén bestand met alle gearchiveerde producties, kaarten en locaties."),
        ("Opslagrapport per maand", "Groei per klant en per productie in beeld."),
        ("Schijfvergelijking", "Twee SSD's naast elkaar op snelheid, leeftijd en vrije ruimte."),
        ("Behuizingen monitoren", "USB- en Thunderbolt-behuizingen op verbindingsfouten controleren."),
        ("Controle na een jaar", "Een geplande hercontrole van oudere kopieën."),
        ("Terugzetten uit archief", "Een productie vanuit het archief terugzetten naar SSD."),
        ("Quarantainemap", "Verwijderde bestanden eerst apart zetten in plaats van direct weg."),
        ("Ruimte begroten per draaidag", "Vooraf schatten hoeveel ruimte een draaidag kost."),
        ("Meerdere archieflagen", "Warm, koud en offsite onderscheiden met eigen regels."),
        ("Vaste stationsletters", "Vaste letters en labels afdwingen per SSD."),
    ]),
    ("D", "Netwerk en verbindingen", [
        ("Netwerkcontrole vooraf", "Controleren of de doelserver bereikbaar en beschrijfbaar is."),
        ("SMB, NFS en SFTP", "Meerdere netwerkprotocollen ondersteunen als bestemming."),
        ("Netwerkdoorvoer meten", "Een snelheidstest naar de server voordat je begint."),
        ("Verbindingsherstel", "Een afgebroken netwerkkopie automatisch hervatten."),
        ("Meerdere netwerkpaden", "Bij storing automatisch een tweede route of server proberen."),
        ("Bandbreedteverdeling", "Regelen hoeveel de ingest mag gebruiken naast andere taken."),
        ("VPN-koppeling", "Veilig naar een externe locatie schrijven via een vaste tunnel."),
        ("Netwerklogboek", "Elke netwerkactie met tijd en resultaat vastleggen."),
        ("Wifi afraden", "Ingest via een draadloze verbinding waarschuwen of blokkeren."),
        ("Tweede locatie als doel", "Naar een ander kantoor of een andere vestiging kopiëren."),
        ("Wake-on-LAN", "Een doelmachine op afstand aanzetten voordat de ingest start."),
        ("Netwerkschijf-status", "Waarschuwen wanneer een netwerkbestemming bijna vol is."),
        ("Prioriteit op de server", "Instellen dat de ingest voorrang krijgt op het netwerk."),
        ("Naar meerdere bestemmingen tegelijk", "Hetzelfde materiaal gelijktijdig naar meerdere doelen sturen."),
        ("Trage netwerklaag", "Een aparte laag voor grote maar langzame netwerkopslag."),
        ("Verbindingskwaliteit loggen", "Packetverlies en vertraging tijdens de ingest bijhouden."),
    ]),
    ("E", "Cloudplatformen en synchronisatie", [
        ("Dropbox en Box", "Naast OneDrive en SharePoint ook andere bekende diensten ondersteunen."),
        ("Eigen S3-opslag", "Naar Wasabi, Backblaze of een eigen MinIO schrijven."),
        ("Cloudstructuur spiegelen", "Dezelfde mappenstructuur als op de SSD aanhouden in de cloud."),
        ("Slimme uploadvolgorde", "Kleine bestanden eerst, of juist de belangrijkste scènes."),
        ("Upload na goedkeuring", "Pas uploaden als een tweede persoon het materiaal heeft goedgekeurd."),
        ("Uploadgeschiedenis", "Per bestand zien wanneer het is geüpload en naar welke dienst."),
        ("Dubbele upload voorkomen", "Controleren of een bestand al in de cloud staat voordat je begint."),
        ("Opslaglimiet bewaken", "Waarschuwen wanneer de cloudopslag bijna vol is."),
        ("Versleuteld verzenden", "Bestanden versleutelen en de sleutel apart aan de klant geven."),
        ("Cloudopruiming", "Oude uploads volgens beleid verwijderen of naar koud archief verplaatsen."),
        ("Deelbare link", "Automatisch een link per productie genereren voor de klant."),
        ("Uploadrapport per dag", "Zien welke producties volledig zijn overgezet."),
        ("Herstart na internetstoring", "Automatisch doorgaan waar de upload stopte."),
        ("Uploads 's nachts", "Grote dagen buiten kantooruren verwerken."),
        ("Meerdere cloudaccounts", "Verschillende accounts per klant of per productie."),
        ("Cloudcontrole", "Controleren of het bestand in de cloud onveranderd is gebleven."),
        ("Spoedupload", "Voorrang geven aan één productie bij een deadline."),
    ]),
    ("F", "Accounts, sleutels en beveiliging", [
        ("Sleutelhanger of pincode", "Aanmelden met een apparaatje of een korte code."),
        ("Sessieoverzicht", "Zien wie nu is aangemeld en op welke machine."),
        ("Sessie op afstand beëindigen", "Iemand direct uitloggen bij verdachte activiteit."),
        ("Rechten op tijdvenster", "Toegang alleen tijdens draaidagen of kantooruren."),
        ("Rechten per machine", "Dezelfde gebruiker mag op de ene machine meer dan op de andere."),
        ("Wachtwoordbeleid", "Lengte, herhaling en verloop zelf bepalen."),
        ("Aanmeldmelding", "Een bericht bij een aanmelding vanaf een onbekende machine."),
        ("Vergrendeling bij inactiviteit", "Het scherm sluiten na een instelbare tijd."),
        ("Sleutelbeheer", "Licentiesleutels per werkstation uitgeven en intrekken."),
        ("Beveiligde gegevensmap", "Accounts en instellingen extra afschermen op de machine."),
        ("Back-up van accounts", "Gebruikers en rechten veilig opslaan en terugzetten."),
        ("Noodtoegang", "Een speciale sleutel om binnen te komen als de beheerder uitvalt."),
        ("Geweigerde handeling melden", "Een melding bij een poging die niet is toegestaan."),
        ("Rolgeschiedenis", "Zien wie iemands rol heeft gewijzigd en wanneer."),
        ("Reserve-beheerder", "Automatisch een tweede beheerder aanstellen."),
        ("Machinegebonden licentie", "De software aan één machine binden."),
        ("Licentie overdragen", "Licenties verplaatsen bij vervanging van een werkstation."),
    ]),
    ("G", "Controle, logboek en naleving", [
        ("Onveranderlijk logboek", "Het logboek kan alleen worden aangevuld, nooit aangepast."),
        ("Logboek ondertekend", "Per dag een controlesom over het logboek."),
        ("Naar een centrale logserver", "Gebeurtenissen doorsturen naar één centrale plek."),
        ("Bewaarplicht instellen", "Hoe lang logboeken bewaard blijven."),
        ("Verklaring van herkomst", "Vastleggen dat materiaal van een bepaalde kaart komt."),
        ("Register van persoonsgegevens", "Bijhouden welk materiaal gevoelig kan zijn."),
        ("Toegangsrapport", "Wie had toegang tot welke productie."),
        ("Wijzigingsrapport", "Alle instellingenwijzigingen met wie en wanneer."),
        ("Bestandshistorie", "Per bestand zien wanneer het is ingenomen en gecontroleerd."),
        ("Controle op verzoek van de klant", "Een hercontrole van een kopie starten op verzoek."),
        ("Digitale handtekening bij overdracht", "Ondertekend overdragen van materiaal."),
        ("Productie verzegelen", "Een productie afsluiten zodat wijzigingen zichtbaar worden."),
        ("Regels per land", "Instellingen voor landen met strengere eisen."),
        ("Bewijs voor de verzekering", "Aantonen dat materiaal veilig is opgeslagen."),
        ("Doorzoekbaar logboek", "Filteren op gebruiker, kaart, datum en resultaat."),
        ("Foutmeldingen bundelen", "Dezelfde fout één keer samengevat in plaats van tien keer."),
        ("Periodieke hercontrole", "Een geplande controle van de volledige voorraad."),
    ]),
    ("H", "Rapportage en oplevering", [
        ("Rapport in eigen huisstijl", "Het rapport in de stijl van Werdens Media met logo en kleuren."),
        ("Rapport in klantstijl", "Een rapport in de stijl van de klant als dat gevraagd wordt."),
        ("Samenvatting van één pagina", "Alleen de kern voor de productie."),
        ("Meertalig rapport", "Nederlands en Engels naast elkaar."),
        ("Leveringsnota", "Een formulier om samen met de schijf af te tekenen."),
        ("Schijflabel-generator", "Labels met productie, datum en inhoud."),
        ("QR-code op het label", "Scannen en direct de inhoud van de schijf zien."),
        ("Maandoverzicht", "Wat is er verwerkt en afgeleverd."),
        ("Klantoverzicht", "Totalen per klant voor de facturatie."),
        ("Bewijs van upload", "Een document dat de cloudkopie bevestigt."),
        ("Verzendrapport", "Wat is waarheen gegaan en met welke controlesom."),
        ("Fotorapport", "Afbeeldingen van de ingest bij het rapport."),
        ("PDF en spreadsheet", "Beide formaten in één handeling."),
        ("Automatisch versturen", "Het rapport direct naar de klant of de productie."),
        ("Jaaroverzicht", "Een overzicht van alles wat is opgeslagen."),
        ("Uitzonderingenrapport", "Alleen de afwijkingen, voor snelle controle."),
        ("Voorblad met samenvatting", "Eén vel dat de hele draaidag samenvat."),
    ]),
    ("I", "Media verwerken en preview", [
        ("Proxies op specificatie", "Resolutie, bitrate en codec per klant instellen."),
        ("Tijdcode in het beeld", "Tijdcode en clipnaam zichtbaar in het beeld van de preview."),
        ("Audio-normalisatie", "Geluid op een vast niveau zetten voor previews."),
        ("Contactsheet per clip", "Meerdere frames uit één clip naast elkaar."),
        ("Posterframe kiezen", "Automatisch een representatief beeld per clip."),
        ("Kleurmetagegevens", "Waarschuwen bij clips zonder correcte kleurgegevens."),
        ("HDR-detectie", "HDR- en SDR-materiaal scheiden in het overzicht."),
        ("Framerate-controle", "Afwijkende framerates binnen één productie melden."),
        ("Resolutiemix", "Verschillende resoluties binnen één kaart signaleren."),
        ("Lengtecontrole", "Extreem korte of lange clips markeren."),
        ("Geluid koppelen", "Externe audio aan de juiste clip koppelen."),
        ("Transcriptie", "Automatisch een tekstversie van het geluid maken."),
        ("Reviewversies", "Lichte bestanden voor beoordeling op afstand."),
        ("Watermerk op previews", "Een zichtbaar merkteken op reviewmateriaal."),
        ("Inventarisatie", "Een lijst met alle clips, duur en grootte."),
        ("Slimme thumbnails", "Thumbnails per scène in plaats van per clip."),
        ("Formaat omzetten", "Materiaal na de ingest naar een ander formaat zetten."),
    ]),
    ("J", "Werkproces, planning en set", [
        ("Draaidagplanning", "Welke kaarten worden er vandaag verwacht."),
        ("Setformulier", "Camera, scène en kaartnummer vastleggen bij afgifte."),
        ("Kaartnummers uitgeven", "De set gebruikt vaste nummers die de software kent."),
        ("Statusbord", "Een scherm dat toont wat binnen is en wat nog onderweg is."),
        ("Terugkoppeling naar de set", "Een melding zodra een kaart veilig staat."),
        ("Wachttijd voorspellen", "Hoe lang duurt deze kaart nog."),
        ("Draaiboek koppelen", "Koppelen aan een draaiboek of shotlist."),
        ("Meerdere innamemachines", "Werk verdelen over twee werkstations."),
        ("Takenlijst", "Openstaande acties per productie."),
        ("Verantwoordelijke per kaart", "Wie is er verantwoordelijk voor deze kaart."),
        ("Defect melden", "Een kapotte kaart of camera melden bij de set."),
        ("Notities bij een ingest", "Vrije aantekeningen bij het materiaal."),
        ("Proefdraaien", "Een oefenronde met testmateriaal voor nieuwe medewerkers."),
        ("Inwerkmodus", "Een nieuw iemand laten meekijken zonder rechten."),
        ("Productie afsluiten", "Een productie formeel afronden en op slot zetten."),
        ("Heropenen met reden", "Een afgesloten productie heropenen met verplichte reden."),
        ("Sjabloon voor terugkerende klant", "Vaste instellingen per klant."),
    ]),
    ("K", "Klant, samenwerking en goedkeuring", [
        ("Klantportaal", "Een pagina waar de klant ziet wat er klaarstaat."),
        ("Goedkeuring door de klant", "De klant keurt het materiaal goed voor archivering."),
        ("Opmerkingen van de klant", "Terugkoppeling per clip vastleggen."),
        ("Leveringsafspraken", "Per klant vastleggen hoe materiaal wordt aangeleverd."),
        ("Voorrang per klant", "Spoedopdrachten automatisch vooraan in de rij."),
        ("Klantgeschiedenis", "Wat is er eerder geleverd en hoe ging dat."),
        ("Contactpersonen", "Wie bellen bij vragen over een productie."),
        ("Kosten zichtbaar maken", "Opslag- en uploadkosten per productie tonen."),
        ("Klaarzetten voor facturatie", "Materiaal per klant klaarzetten voor de administratie."),
        ("Serviceafspraken", "Responstijd en beschikbaarheid per klant."),
        ("Klantfeedback", "Een korte beoordeling na een levering."),
        ("Gedeelde statuspagina", "De klant ziet de status zonder de software te gebruiken."),
        ("Melding naar de klant", "Automatisch bericht zodra een levering klaarstaat."),
        ("Vertrouwelijkheid per productie", "Extra afscherming voor gevoelig materiaal."),
        ("Geheimhoudingsbevestiging", "Vastleggen dat geheimhouding is afgesproken."),
        ("Klantspecifieke naamgeving", "Bestandsnamen volgens klantafspraak."),
    ]),
    ("L", "Kiosk, behuizing en stroom", [
        ("Kioskmodus zonder uitgang", "Volledig scherm zonder afsluitknop."),
        ("Grote aanraakknoppen", "Bediening met werkhandschoenen aan."),
        ("Statuslampje op de behuizing", "Kleur tonen zonder naar het scherm te kijken."),
        ("Geluidssignaal bij klaar", "Een piep zodra de ingest klaar is."),
        ("Voedingscontrole", "Waarschuwen bij stroomuitval of een noodaccu die bijna leeg is."),
        ("Nette afsluiting bij stroomuitval", "De ingest veilig stoppen in plaats van abrupt."),
        ("Temperatuur in de behuizing", "Warmte binnen de kast bewaken."),
        ("Behuizing met slot", "Fysieke afscherming van de schijven."),
        ("Kabelcontrole", "Melden als een schijf of lezer is losgeraakt."),
        ("Direct opstarten in de app", "De machine start meteen in de innamesoftware."),
        ("Onderhoudsmodus", "Tijdelijk beheer toestaan met een beheerderscode."),
        ("Staand scherm", "Indeling voor een verticaal scherm."),
        ("Aanraakkalibratie", "Een test voor het touchscreen."),
        ("Zonder toetsenbord", "Alles bedienbaar met alleen aanraking."),
        ("Nachtmodus", "Minder fel scherm in een donkere ruimte."),
        ("Stroomverbruik meten", "Verbruik van de innamemachine bijhouden."),
    ]),
    ("M", "Onderhoud, updates en support", [
        ("Updates met terugroloptie", "Veilig bijwerken en terug kunnen naar de vorige versie."),
        ("Updatekanaal", "Kiezen tussen een stabiele en een testversie."),
        ("Bijwerken buiten draaidagen", "Updates alleen op rustige momenten."),
        ("Zelftest bij opstarten", "Controle van kaartlezer, schijven en netwerk."),
        ("Diagnosebundel", "Logboeken en status in één bestand voor support."),
        ("Foutcodes met uitleg", "Elke fout met een vaste code en een begrijpelijke tekst."),
        ("Hulp in de app", "Uitleg zonder naar een pdf te zoeken."),
        ("Sneltoetsen", "Bediening zonder muis voor ervaren gebruikers."),
        ("Onderhoudsherinnering", "Melden wanneer een schijf of lezer vervangen moet worden."),
        ("Vorige instellingen terugzetten", "Terug naar de instellingen van gisteren."),
        ("Proefomgeving", "Een testmodus waarin niets echt wordt weggeschreven."),
        ("Fout melden met één klik", "Logboeken direct naar support sturen."),
        ("Herstelmodus", "De software herstellen bij beschadigde instellingen."),
        ("Onderhoudslogboek", "Wat is er aan de machine gebeurd."),
        ("Reservekaartlezer", "Automatisch overschakelen naar een tweede lezer."),
        ("Testset voor de machine", "Testbestanden waarmee je een werkstation kunt keuren."),
    ]),
    ("N", "Koppelingen met andere software", [
        ("Montagesoftware", "Een map klaarzetten die Premiere of DaVinci direct begrijpt."),
        ("Asset management", "Koppelen aan een bestaand media-asset-management-systeem."),
        ("Montagebins", "Automatisch bins maken op basis van kaart en dag."),
        ("Tijdcode-overzicht", "Uitvoer voor het synchroniseren met losse audio."),
        ("Leeg project aanmaken", "Een project met de juiste mappenstructuur."),
        ("Vaste kleurworkflow", "Verwijzen naar een vaste kleurpijplijn."),
        ("Ondertiteling", "Uitvoer voor ondertitelingssoftware."),
        ("Planningstool", "Draaidagen importeren uit de planning."),
        ("Boekhouding", "Geleverd materiaal doorgeven voor de facturatie."),
        ("Weekrapport per e-mail", "Automatisch verstuurd overzicht."),
        ("Statuskaart op een dashboard", "De innamestatus op een bestaand intern dashboard."),
        ("Melding in een teamkanaal", "Een bericht zodra een productie klaar is."),
        ("Agenda", "Geplande innames in de agenda zetten."),
        ("Backupsoftware", "Samenwerken met bestaande backupprogramma's."),
        ("Wachtwoordkluis", "Sleutels veilig beheren in een bestaande kluis."),
        ("Cameratools", "Samenwerken met bestaande uitleesprogramma's van camera's."),
    ]),
    ("O", "Bedrijfsvoering en dienstverlening", [
        ("Prijslijst per dienst", "Innemen, archiveren en uploaden als losse posten."),
        ("Kosten per draaidag", "Vooraf een indicatie van opslag en upload."),
        ("Pakketten", "Vaste combinaties voor kleine en grote producties."),
        ("Abonnement", "Maandelijkse opslag en dienstverlening."),
        ("Licentiemodel", "Kiezen tussen eenmalig of per jaar."),
        ("Proefperiode", "Een aantal dagen volledige functionaliteit."),
        ("Servicecontract", "Onderhoud en ondersteuning vastleggen."),
        ("Afspraken bij haast of storing", "Vooraf vastleggen wie wat doet als het misgaat."),
        ("Bewijs voor de verzekeraar", "Aantonen dat materiaal veilig wordt bewaard."),
        ("Oplevering aan de eindklant", "Materiaal namens de klant doorsturen."),
        ("Facturatie-overzicht", "Wat is er per maand aan wie geleverd."),
        ("Groeiplanning", "Wanneer is een tweede innamemachine nodig."),
        ("Onderscheidend vermogen", "Waarin verschilt deze werkwijze van anderen."),
        ("Opleiding en instructie", "Korte training voor nieuwe medewerkers."),
        ("Demonstratiemodus", "Een veilige demo met voorbeeldmateriaal voor klanten."),
    ]),
]


def build_html() -> str:
    total = sum(len(items) for _, _, items in GROUPS)
    delen = []
    nummer = 0
    for letter, titel, items in GROUPS:
        rijen = []
        for naam, uitleg in items:
            nummer += 1
            rijen.append(f'<li><div class="nr">{nummer}</div><div><b>{naam}</b> — <span>{uitleg}</span></div></li>')
        delen.append(f'<h2><span class="letter">{letter}</span>{titel}</h2>'
                     f'<ol class="opties">{"".join(rijen)}</ol>')
    return f"""<!doctype html><html lang="nl"><head><meta charset="utf-8">
<title>Werdens Media — Media Ingest | Optieboek 250 uitbreidingen</title><style>{CSS}</style></head><body>
<section class="cover"><img src="werdens-media-logo.png">
<div class="pill">WERDENS MEDIA · MEDIA INGEST</div>
<h1>Optieboek<br><span>tweehonderdvijftig uitbreidingen</span></h1>
<p>Van cameraherkenning tot behuizing en bedrijfsvoering: tweehonderdvijftig aanvullende functies, bovenop het eerste optieboek van vijftig.</p>
<div class="bar"></div>
<p class="small">Alles in het Nederlands beschreven, {total} opties in {len(GROUPS)} groepen. Kies per groep wat je nodig hebt en nummer in volgorde van belang.</p>
<div class="foot">Eigen software voor Werdens Media · 15 december 2026</div></section>
<header><img src="werdens-media-logo.png"><div><b>WERDENS MEDIA</b><small>MEDIA INGEST · OPTIEBOEK 250 UITBREIDINGEN</small></div></header>
<div class="notice"><b>Lees dit eerst.</b> De eerste honderd opties in dit boek gaan over veiligheid, snelheid, opslag en beheer: dat is de kern van een innamesysteem. Daarna wordt de lijst fijnmaziger en komen er zaken bij die pas interessant zijn als je meer klanten, meer machines of meer medewerkers hebt. Twintig goede functies die echt werken zijn meer waard dan tweehonderd die half af zijn. Kies dus gerust een handvol en laat de rest liggen.</div>
{"".join(delen)}
<h2><span class="letter">✓</span>Als je maar tien dingen doet</h2>
<table><tr><th>Volgorde</th><th>Optie</th><th>Waarom</th></tr>
<tr><td>1</td><td>Herstel zonder dataverlies (36)</td><td>Een hapering mag nooit betekenen dat je opnieuw begint.</td></tr>
<tr><td>2</td><td>Onveranderlijk logboek (104)</td><td>Bewijs is later meer waard dan gemak nu.</td></tr>
<tr><td>3</td><td>Kaartserienummers vastleggen (4)</td><td>Zonder serienummer is een kaart later niet te herleiden.</td></tr>
<tr><td>4</td><td>Netwerkcontrole vooraf (54)</td><td>Een onbereikbare server ontdek je liever voor de ingest.</td></tr>
<tr><td>5</td><td>Proxies op specificatie (138)</td><td>Maakt materiaal beoordeelbaar zonder de originelen te openen.</td></tr>
<tr><td>6</td><td>Trage kaart melden (33)</td><td>Een kaart die traag is, is vaak een kaart die op zijn eind loopt.</td></tr>
<tr><td>7</td><td>Statusbord op de set (158)</td><td>De set hoeft niet te bellen om te weten of materiaal veilig staat.</td></tr>
<tr><td>8</td><td>Zelftest bij opstarten (207)</td><td>Voorkomt de klassieke storing midden in een draaidag.</td></tr>
<tr><td>9</td><td>Mappenstructuur per klant (43)</td><td>Zonder vaste structuur raakt het terugvinden zoek.</td></tr>
<tr><td>10</td><td>Demonstratiemodus (250)</td><td>Verkoopt de werkwijze aan klanten zonder risico voor hun materiaal.</td></tr>
</table>
<div class="warning"><b>Bewust niet in dit boek.</b> Functies die het materiaal zelf in gevaar brengen: de bronkaart formatteren vanuit deze software, en de enige SSD-kopie automatisch opruimen. Ook niet opgenomen: functies die alleen mooi staan in een folder, zoals een eigen sociaal netwerk of een compleet klantportaal met betalingen — dat hoort niet in een innametool.</div>
<footer>Werdens Media · Optieboek 250 uitbreidingen bij Media Ingest · Dit document hoort bij de eigen pilotsoftware en is geen Gravity Media-product.</footer>
</body></html>"""


def main() -> int:
    totaal = sum(len(items) for _, _, items in GROUPS)
    if totaal != 250:
        raise SystemExit(f"Verwacht 250 opties, gevonden {totaal}")
    HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    HTML_PATH.write_text(build_html(), encoding="utf-8")
    print_pdf(HTML_PATH, PDF_PATH)
    data = PDF_PATH.read_bytes()
    if not data.startswith(b"%PDF"):
        raise SystemExit("Geen geldige PDF geschreven")
    pages = data.count(b"/Type /Page") - data.count(b"/Type /Pages")
    if pages < 10:
        raise SystemExit(f"Te weinig pagina's: {pages}")
    print(json.dumps({
        "html": str(HTML_PATH), "pdf": str(PDF_PATH), "paginas": pages,
        "bytes": len(data), "opties": totaal, "groepen": len(GROUPS),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    start = time.time()
    raise SystemExit(main())
