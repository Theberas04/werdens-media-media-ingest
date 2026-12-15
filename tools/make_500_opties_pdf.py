#!/usr/bin/env python3
"""Bouwt het derde optieboek (HTML + A4-PDF) met 500 aanvullende opties.

De opties staan per groep als regels "naam|uitleg", zodat het document leesbaar
blijft en het aantal controleerbaar is. Opmaak en PDF-printer komen uit
tools/make_opties_pdf.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "/home/hermes/tools")

from make_opties_pdf import CSS, print_pdf  # noqa: E402

HTML_PATH = ROOT / "docs" / "opties-500-uitbreidingen.html"
PDF_PATH = ROOT / "docs" / "opties-500-uitbreidingen.pdf"
PER_GROEP = 20

RUWE_GROEPEN: list[tuple[str, str, str]] = [
    ("A", "Cameramerken en -profielen", """
Sony CineAlta en FX|Verwachte kaartstructuur, bestandsnamen en velden van Sony CineAlta en FX.
ARRI Alexa|Mappen, bestandsnamen en metadata zoals ARRI ze wegschrijft.
RED|R3D-mappen en de eigen structuur van RED-camera's.
Blackmagic Design|BRAW-bestanden en de mapstructuur van Blackmagic-camera's.
Canon C-serie|Cinema EOS-mappen, XF-AVC en Cinema RAW Light.
Panasonic|VariCam- en Lumix-mappen met eigen bestandsnaamgeving.
Nikon|Z-serie en de mapstructuur die Nikon gebruikt.
Fujifilm|X- en GFX-serie met filmische profielen.
Leica|SL- en S-serie met eigen DNG-reeksen.
DJI|Drone- en gimbalmateriaal met eigen mapstructuur.
GoPro|Actioncam-mappen met nummerreeksen en kleine bestanden.
Insta360|360-gradenmateriaal met dubbele bestanden per lens.
Z CAM|Mappen en bestandsnamen van Z CAM-modellen.
Kinefinity|ProRes-reeksen van Kinefinity-camera's.
Panavision|Millennium- en DXL-materiaal.
Vision Research|Highspeed-opnamen met extreem veel frames.
Ikegami|Omroepcamera's met eigen formaten.
Aaton|Kleine cameramerken met afwijkende structuren.
Atomos-recorders|Opnamen van externe recorders met eigen naamgeving.
Sound Devices|Audiorouters en recorders met meerdere sporen.
"""),
    ("B", "Bestandsformaten en codecs", """
ARRIRAW|Ongecomprimeerde ARRI-reeksen met bijbehorende metadatabestanden.
R3D|RED-bestanden en hun eigen reconstructiebestanden.
BRAW|Blackmagic RAW met instelbare constante kwaliteit.
ProRes 422|Standaard ProRes met vaste bitrate.
ProRes 4444|ProRes met alfakanaal voor effectwerk.
ProRes RAW|ProRes RAW en de bijbehorende metadata.
DNxHR|Avid-vriendelijke DNxHR-varianten.
X-OCN|Sony X-OCN met eigen leesregels.
XAVC|Sony XAVC in meerdere smaken.
AVCHD|Oudere AVCHD-structuren met mappen per clip.
H.264|H.264-bestanden in MOV- en MP4-container.
H.265 en HEVC|HEVC-materiaal, ook met 10-bits kleur.
AV1|AV1-materiaal van nieuwe toestellen.
MXF OP1a|Één bestand per clip in MXF.
MXF OP-Atom|Losse audio- en videosporen in MXF.
MOV en MP4|Containers met meerdere sporen en metadata.
WAV en BWF|Losse audiobestanden met tijdcode.
AIFF|Audio in het Apple-formaat.
DPX en EXR|Beeldreeksen voor effect- en gradatiewerk.
TIFF- en JPEG-reeksen|Stop-motion en fotoreeksen als aparte categorie.
"""),
    ("C", "Cloud- en opslagdiensten", """
Microsoft OneDrive|Uploaden via de map die OneDrive synchroniseert.
SharePoint|Documentbibliotheken van een organisatie als bestemming.
Microsoft Teams|Bestanden in een Teamskanaal klaarzetten.
Google Drive|Drive als doel, met gedeelde mappen.
Dropbox|Dropbox als extra bestemming.
Box|Zakelijke opslag bij Box.
Backblaze B2|Goedkope cloudopslag voor archief.
Wasabi|Opslag zonder uitgaande kosten.
Amazon S3|Eigen buckets en levenscyclusregels.
Azure Blob|Opslag binnen het Microsoft-ecosysteem.
Google Cloud Storage|Buckets met eigen regels.
iCloud Drive|Particuliere Apple-omgeving.
Synology C2|Opslag passend bij een Synology-NAS.
pCloud|Alternatieve Europese aanbieder.
MEGA|Versleutelde opslag bij MEGA.
Nextcloud|Eigen cloud op een eigen server.
ownCloud|Zakelijke variant van een eigen cloud.
NAS via SMB|Direct naar een netwerkshare schrijven.
Eigen FTP- of SFTP-server|Naar een bestaande server van de klant.
MinIO|Eigen S3-compatibele opslag op locatie.
"""),
    ("D", "Software in de postproductie", """
Adobe Premiere Pro|Projectmappen die Premiere direct begrijpt.
DaVinci Resolve|Bins en databases van Resolve.
Avid Media Composer|MXF-mappen met Avid-structuur.
Final Cut Pro|Bibliotheken en mappen voor Final Cut.
Adobe After Effects|Mappen met beeldreeksen voor effectwerk.
Baselight|Gradatiemappen en referenties.
Nuke|Beeldreeksen met een vaste mapstructuur.
Silverstack|Overdrachtsrapporten van Silverstack.
YoYotta|Idiomaten van YoYotta-overdrachten.
Hedge OffShoot|Mappen die aansluiten op Hedge-werkwijze.
ShotPut Pro|Rapporten en mappen van ShotPut.
Pomfort Livegrade|Kleurinformatie per clip.
Frame.io|Reviewmateriaal klaarzetten voor beoordeling.
Vimeo|Upload van previews naar Vimeo.
YouTube|Upload van goedgekeurd materiaal.
ShotGrid|Koppeling met productiebeheer.
ftrack|Koppeling met een tweede productiebeheerder.
Celtx|Draaiboeken en scripts importeren.
StudioBinder|Planning en shotlists uitwisselen.
Movie Magic Scheduling|Planning volgens een vaste industrie-indeling.
"""),
    ("E", "Rollen in een productiehuis", """
Producent|Overzicht en goedkeuring op hoofdlijnen.
Productieleider|Plant draaidagen en ziet de status.
Productieassistent|Houdt kaarten en formulieren bij.
Digital Imaging Technician|Beheert data op de set.
Datawranger|Kopieert en controleert het materiaal.
Editor|Krijgt mappen die direct te openen zijn.
Assistent-editor|Synchroniseert en ordent het materiaal.
Kleurist|Ziet kleurmetagegevens en referenties.
Geluidsman|Levert losse audiorecorders aan.
Mixage|Krijgt gesynchroniseerde audiosporen.
Regisseur|Ziet alleen de voortgang, niet de instellingen.
Director of Photography|Controleert cameragegevens en metadata.
Camera-assistent|Geeft kaarten af en krijgt bevestiging.
Script|Koppelt scènes aan clipnummers.
Klant|Kijkt mee zonder iets te wijzigen.
Eindredacteur|Beoordeelt en keurt materiaal goed.
Omroeptechnicus|Controleert specificaties per omroep.
IT-beheerder|Beheert de machines en de rechten.
Stagiair|Werkt in een oefenmodus met testmateriaal.
Externe leverancier|Krijgt tijdelijk toegang tot één productie.
"""),
    ("F", "Kaarten en dragers", """
CFexpress Type A|Kleinere kaarten met minder hoge doorvoer.
CFexpress Type B|Snelle kaarten voor 8K-opnamen.
SD UHS-I|Oudere SD-kaarten met beperkte snelheid.
SD UHS-II|Tweede generatie SD met tweede rij contacten.
SD Express|Nieuwe SD-standaard met PCIe.
microSD|Kleine kaarten in adapters.
CFast 2.0|Voor oudere cinema en omroepcamera's.
XQD|Voorloper van CFexpress Type B.
SxS|Sony-kaarten voor omroepcamera's.
RED MINI-MAG|Eigen RED-dragers.
Codex Compact Drive|Dragers van Codex.
ARRI Codex|ARRI-opslag met eigen structuur.
Atomos SSD|SSD's in externe recorders.
NVMe SSD|Snelle interne opslag in behuizing.
SATA SSD|Standaard schijven voor dagelijks gebruik.
Harddisk|Grote langzame schijven voor archief.
LTO-9|Nieuwste tape voor langdurige bewaring.
LTO-8|Tape met één generatie terug.
USB-stick|Kleine leveringen en spoedoverdrachten.
Losse camerakaart met eigen formattering|Kaarten die de camera zelf indeelt.
"""),
    ("G", "Besturingssystemen en platforms", """
Windows 11 Pro|Standaardsysteem voor de innamemachine.
Windows 10|Oudere machines die nog meelopen.
Windows Server|Machines in een bestaand beheerd netwerk.
macOS Intel|Verkennen en controleren op een Mac.
macOS Apple Silicon|Snelle arm-machines.
Ubuntu LTS|Stabiele Linux-versie.
Debian|Linux met lange ondersteuning.
Rocky Linux|RHEL-compatibel voor bedrijven.
Red Hat Enterprise Linux|Beheerde zakelijke Linux.
Proxmox VE|Draaien als virtuele machine op een server.
TrueNAS|Opslagsysteem als bestemming.
Unraid|Flexibele opslagopstelling.
Docker-container|De software in een container.
Windows Subsystem for Linux|Draaien binnen Windows.
Windows in een virtuele machine|Scheiding van de werkomgeving.
Linux in een virtuele machine|Draaien op een server.
Raspberry Pi|Kleine besturingscomputer voor de box.
Intel NUC|Compacte innamemachine.
Mini-pc|Voordelige compacte machine.
Laptop op de set|Mobiele innamemachine.
"""),
    ("H", "Netwerk en verbindingen", """
1 GbE|Standaard netwerk, voldoende voor kleine dagen.
2,5 GbE|Sneller netwerk met bestaande kabels.
10 GbE|Snelle netwerkopslag zonder wachten.
25 GbE|Voor grote volumes en meerdere machines.
Wifi 6|Draadloos voor lichte dagen.
Wifi 7|Nieuwste draadloze standaard.
USB 3.2|Snel genoeg voor losse kaarten.
USB4 en Thunderbolt 4|Hoogste doorvoer voor externe schijven.
eSATA|Oudere externe schijven.
SMB|Standaard Windows-bestandsdeling.
NFS|Deling voor Linux- en opslagsystemen.
AFP|Deling voor oudere Apple-omgevingen.
FTP|Eenvoudig, zonder versleuteling.
FTPS|FTP met versleuteling.
SFTP|Overdracht via SSH.
WebDAV|Deling via het web.
S3-API|Opslag als dienst met een eigen sleutel.
iSCSI|Opslag als blokapparaat op afstand.
VPN|Veilige verbinding naar een andere locatie.
Directe kabel tussen twee machines|Cross-over zonder netwerk.
"""),
    ("I", "Meldingen en kanalen", """
Sms via CheapConnect|Korte melding op de telefoon, ook zonder internet.
E-mail via SMTP|Rapporten en meldingen per mail.
Slack|Een bericht in een gedeeld kanaal.
Microsoft Teams|Melding in een teamkanaal.
Telegram|Melding via een bot.
Signal|Versleutelde korte melding.
WhatsApp Business|Melding naar de productie.
Pushmelding|Melding op het bureaublad.
Geluidssignaal|Een piep zodra een ingest klaar is.
Statuslampje op de kast|Groen bij klaar, rood bij storing.
Webhook|Een eigen systeem laten reageren.
RSS-feed|Status opvragen in een eigen systeem.
Windows-melding|Bekende melding in het systeemvak.
Logboekregel|Alles vastleggen zonder bericht te sturen.
Dagelijkse samenvatting|Één bericht per dag met de totalen.
Wekelijkse samenvatting|Overzicht per week voor het team.
Melding bij een fout|Alleen bericht als het misgaat.
Melding bij gereed|Alleen bericht als het gelukt is.
Melding bij een volle schijf|Waarschuwing voordat het misgaat.
Melding bij inactiviteit|Bericht als er lang niets gebeurt tijdens een ingest.
"""),
    ("J", "Rapporten en bewijsstukken", """
Afleverbewijs per draaidag|Met kaarten, aantallen, hashes en een tekenveld.
Hashlijst als spreadsheet|Voor de klant en het archief.
Hashlijst als PDF|Hetzelfde overzicht in drukbare vorm.
Leveringsnota|Formulier om bij de schijf af te tekenen.
Weekrapport|Wat is er verwerkt en afgeleverd.
Maandrapport|Totalen per maand voor de administratie.
Jaarrapport|Overzicht van alles wat is opgeslagen.
Klantrapport|Rapport met alleen de gegevens van die klant.
Productierapport|Alles van één productie bij elkaar.
Kaartrapport|Wat stond er op kaart 4 en waar is het gebleven.
Uploadbewijs|Bevestiging dat de cloudkopie er is.
Verzendrapport|Wat is waarheen gegaan, met controlesom.
Uitzonderingenrapport|Alleen de afwijkingen.
Fotorapport|Schermafdrukken van de ingest als bijlage.
Schijflabel|Label met productie, datum en inhoud.
QR-label op de schijf|Scannen en direct de inhoud zien.
Inventarislijst|Alle bestanden met grootte en duur.
Archiefindex|Waar staat welke productie.
Onderhoudsrapport|Wat is er aan de machine gebeurd.
Controlebewijs|Bewijs dat een eerdere kopie nog klopt.
"""),
    ("K", "Controles en verificatie", """
SHA-256|Huidige standaard voor de controle.
SHA-512|Strengere variant voor kritieke dagen.
BLAKE3|Snelle moderne controlesom.
XXH3|Extreem snel voor grote volumes.
CRC32|Zeer snel, maar minder sterk.
Bestandsgrootte vergelijken|Eerste zeef voordat er wordt gehasht.
Tijdcode vergelijken|Zien of clips compleet zijn.
Aantal bestanden vergelijken|Tellen per map en per kaart.
Mediavergelijking|Bron en kopie naast elkaar leggen.
Bitvergelijk|Volledige vergelijking zonder controlesom.
Leesfouten registreren|Per blok vastleggen wat niet leesbaar was.
Bestandstype controleren|Onverwachte bestanden signaleren.
Metadatacontrole|Tijdcode, camera en lens uitlezen.
Gaten in de nummering|Ontbrekende clipnummers melden.
Dubbele hashes|Dubbel materiaal herkennen.
Volledige mapvergelijking|Structuur én inhoud controleren.
Teruglezen na kopiëren|De kopie opnieuw lezen in plaats van vertrouwen op de schrijfcache.
Steekproefcontrole|Een paar bestanden volledig doorrekenen.
Oude hashlijsten hergebruiken|Vergelijken met een eerdere controle.
Periodieke hercontrole|Maandelijks of jaarlijks alles opnieuw controleren.
"""),
    ("L", "Tijd, planning en vensters", """
Uploadvenster|Alleen buiten kantooruren uploaden.
Nachtvenster|Alles tussen middernacht en zes uur.
Weekendvenster|Grote achterstanden in het weekend wegwerken.
Draaidagplanning|Geplande kaarten met een afvinklijst.
Weekplanning|Overzicht van de hele week.
Maandplanning|Langere producties in één oogopslag.
Herinnering|Waarschuwing als een taak blijft liggen.
Deadlinebewaking|Melden als een levering dreigt te laat te komen.
Aftellen|Resterende tijd tot een deadline.
Verwachte duur|Vooraf schatten hoe lang de ingest duurt.
Geschatte wachttijd|De set vertellen wanneer de kaart klaar is.
Pauzeren|Een ingest stilzetten zonder verlies.
Stille uren|Geen meldingen tijdens opnames.
Meldingsstilte|Meldingen tijdelijk uitzetten.
Automatische herstart|Na een storing zelf opnieuw beginnen.
Planning importeren|Draaidagen uit een ander systeem halen.
Planning exporteren|De planning delen met de productie.
Agenda-koppeling|Innames in een agenda zetten.
Feestdagen|Rekening houden met niet-werkdagen.
Zomertijd|Tijdverschuiving netjes verwerken.
"""),
    ("M", "Klanttypen en branches", """
Omroep|Strenge specificaties per zender.
Nieuws|Snelheid boven perfectie.
Sport|Veel materiaal in korte tijd.
Documentaire|Lange producties met veel archief.
Commercieel|Korte draaidagen met veel partijen.
Corporate|Bedrijfsfilms en interne communicatie.
Bruiloft|Particuliere opdrachtgevers met vaste verwachtingen.
Muziekvideo|Korte intensieve dagen.
Speelfilm|Grote volumes en veel afdelingen.
Serie|Terugkerende producties met vaste structuur.
Animatie|Beeldreeksen in plaats van bewegend beeld.
Fashion|Veel beeld en weinig geluid.
Vastgoed|Korte clips met vaste oplevering.
Overheid|Aanbestedings- en bewaareisen.
Onderwijs|Terugkerende opnamen met vaste mappen.
Zorg|Privacygevoelig materiaal.
Sportclub|Vrijwilligers met beperkte uitleg.
Kerkgenootschap|Terugkerende diensten met vaste structuur.
Evenement|Eenmalige grote dagen.
Livestream|Opnamen direct naast de uitzending.
"""),
    ("N", "Beveiliging, privacy en naleving", """
Register van persoonsgegevens|Bijhouden welk materiaal gevoelig is.
Geheimhoudingsbevestiging|Vastleggen dat geheimhouding is afgesproken.
Versleutelde upload|Bestanden beveiligen voordat ze de deur uit gaan.
Versleutelde SSD-kopie|De schijf zelf beveiligen.
Sleutelbeheer|Sleutels uitgeven, intrekken en bewaren.
Tweefactor|Pincode of kaartlezer naast het wachtwoord.
Wachtwoordbeleid|Lengte, verloop en hergebruik regelen.
Sessietimeout|Automatisch afmelden bij inactiviteit.
Audit trail|Alles vastleggen zonder gaten.
Onveranderlijk logboek|Alleen toevoegen, nooit aanpassen.
Toegang per productie|Iemand alleen bij zijn eigen productie laten.
Gegevensminimalisatie|Alleen bewaren wat nodig is.
Bewaartermijn|Automatisch opruimen volgens afspraak.
Verwijderverzoek|Materiaal aantoonbaar verwijderen.
Datalekprocedure|Wat te doen bij een incident.
Back-up van accounts|Gebruikers en rechten veiligstellen.
Noodtoegang|Binnenkomen als de beheerder uitvalt.
Logging van exports|Vastleggen wie gegevens meenam.
Pincode op de kiosk|Korte code in plaats van een lang wachtwoord.
Kioskvergrendeling|De machine aan de app binden.
"""),
    ("O", "Hardware-uitbreidingen", """
Aanraakscherm|Bediening zonder muis of toetsenbord.
Toetsenbord|Intypen van kaart-ID en productienaam.
Muis|Voor wie liever klikt.
Barcode-scanner|Kaart of label scannen in plaats van typen.
Labelprinter|Schijflabels direct drukken.
Statuslamp|Kleur tonen zonder naar het scherm te kijken.
Noodaccu|De ingest veilig afronden bij stroomuitval.
Temperatuursensor|Warmte in de kast bewaken.
Kastventilator|Extra koeling voor zware dagen.
Montagebeugel|De machine vastzetten op een plank.
Kabelgoot|Geen losse kabels op de set.
USB-hub|Meerdere toestellen aansluiten.
Tweede kaartlezer|Doorwerken zonder wachten.
Dockingstation|Snel wisselen tussen schijven.
Tweede monitor|Wachtrij en resultaat naast elkaar.
Monitorstaander|Stevig scherm op de juiste hoogte.
Kastslot|Schijven fysiek afschermen.
RFID-lezer|Toegang met een pasje.
Toetsenbordverlichting|Werken in donkere ruimtes.
Noodstop|De ingest direct kunnen stoppen.
"""),
    ("P", "Onderhoud en levensduur", """
SMART-controle|Restlevensduur en temperatuur van de schijven.
Temperatuurmeting|Warmte tijdens zware kopieersessies.
Urenteller|Hoeveel draait de machine al.
Schrijfvolume per schijf|Bijhouden welke schijf veel te verduren krijgt.
Vervangingsadvies|Melden wanneer vervangen verstandig is.
Schijftest|Volledige lees- en schrijftest.
Leessnelheidstest|Meten wat een kaart of schijf werkelijk haalt.
Schrijfsnelheidstest|Idem voor de bestemming.
Firmwareversie|Zien welke firmware op de machine staat.
Updates|Nieuwe versies ophalen.
Terugroloptie|Terug naar de vorige versie kunnen.
Onderhoudslog|Wat is er aan de machine gebeurd.
Onderhoudsherinnering|Op tijd onderhoud plannen.
Reservelezer|Tweede lezer klaar hebben liggen.
Reserveschijf|Een geteste schijf op voorraad.
Kabeltest|Kabels controleren op fouten.
Stofvrij houden|Schijven en lezers schoon houden.
Reiniging|Periodiek schoonmaken van de kast.
Jaarlijkse keuring|Alles nalopen op een vast moment.
Afschrijving|Zien wanneer apparatuur is afgeschreven.
"""),
    ("Q", "Foutscenario's en herstel", """
Kabel losgeraakt|Melden en hervatten zonder opnieuw te beginnen.
Stroomuitval|Veilig stoppen en later doorgaan.
Kaart plots weg|Onmiddellijk stoppen en de tussenstand bewaren.
Schijf vol|Vooraf waarschuwen en een alternatief voorstellen.
Leesfout op de kaart|Per bestand vastleggen wat niet lukte.
Hashafwijking|De kopie weigeren en niets overschrijven.
Netwerkstoring|Wachten zonder pogingen te verspillen.
Cloud uitval|Taak in de wachtrij laten staan.
Wachtwoord verlopen|Herinneren voordat iemand vastloopt.
Account geblokkeerd|Zelf ontgrendelen met beheerdersrechten.
Beschadigde administratie|Terugvallen op een eerdere versie.
Instellingen kwijt|Standaardwaarden zonder gegevensverlies.
Gedeeltelijke upload|Controleren wat al overgezet is.
Dubbele taak|Dezelfde kaart niet twee keer verwerken.
Verkeerde bestemming|Waarschuwen voordat er iets wordt geschreven.
Verkeerde bron|Controleren of de kaart wel de juiste is.
Manifest ontbreekt|De kopie als onbevestigd behandelen.
Vergrendeld bestand|Wachten en daarna opnieuw proberen.
Antivirusblokkade|Uitsluitingen voor de gegevensmap.
Schijf losgeraakt|Melden en na aansluiten hervatten.
"""),
    ("R", "Gebruiksgemak en bediening", """
Sneltoetsen|Werken zonder muis.
Donkere modus|Rustiger voor de ogen in een donkere ruimte.
Lichte modus|Duidelijker in daglicht.
Grote letters|Beter leesbaar op afstand.
Kleurenblindvriendelijk|Niet alleen kleur gebruiken voor status.
Meertalig|Nederlands en Engels naast elkaar.
Spraakbediening|Kaart-ID inspreken in plaats van typen.
Aanraakbediening|Grote knoppen voor het touchscreen.
Muisbediening|Klassieke bediening met de muis.
Toetsenbordnavigatie|Alles met Tab en Enter te doen.
Voortgangsbalk|Zien dat er iets gebeurt.
Voortgang per bestand|Weten welk bestand bezig is.
Pictogrammen|Sneller herkennen wat een knop doet.
Uitleg in de app|Hulp zonder een pdf te zoeken.
Eerste-keer-uitleg|Korte uitleg bij het eerste gebruik.
Foutmeldingen in gewone taal|Geen technisch jargon.
Ongedaan maken|Een verkeerde handeling terugdraaien.
Bevestigingsvenster|Bij onomkeerbare stappen.
Schermafdruk maken|Het resultaat als bewijs opslaan.
Logboek exporteren|Zelf een bestand met gebeurtenissen maken.
"""),
    ("S", "Commercieel en financieel", """
Prijslijst per dienst|Innemen, archiveren en uploaden als losse posten.
Kostenberekening per draaidag|Vooraf een indicatie geven.
Pakketten|Vaste combinaties voor kleine en grote producties.
Abonnement|Maandelijks bedrag voor opslag en dienstverlening.
Licentie per jaar|Doorlopend recht op updates.
Eenmalige licentie|Eenmalig betalen, zelf bijwerken.
Proefperiode|Dagen volledige functionaliteit.
Servicecontract|Onderhoud en ondersteuning vastleggen.
Serviceafspraken|Responstijd en beschikbaarheid.
Meerwerk|Extra werk apart in rekening brengen.
Facturatie-overzicht|Wat is er per maand geleverd.
Kosten per terabyte|Opslagtarief inzichtelijk maken.
Tarief per upload|Grote overdrachten apart rekenen.
Prijs per draaidag|Vaste prijs voor een dag innemen.
Korting bij volume|Afspraken voor grote klanten.
Offerte-sjabloon|Snel een voorstel sturen.
Betalingsvoorwaarden|Wanneer wordt er betaald.
Winstberekening|Blijft het werk winstgevend.
Groeiplanning|Wanneer is een tweede machine nodig.
Investeringsplan|Wanneer is welk apparaat terugverdiend.
"""),
    ("T", "Opleiding en documentatie", """
Gebruikershandleiding|Stap voor stap innemen en controleren.
Quickstart|Eén vel met alleen de basis.
Video-instructie|Kort filmpje voor nieuwe medewerkers.
Spiekbriefje|Eén pagina naast de machine.
Sticker op de machine|Kort stappenplan op de kast.
Training op locatie|Uitleg in de praktijk.
Online cursus|Zelf leren in eigen tempo.
Oefenomgeving|Testen zonder risico voor echt materiaal.
Testset|Vaste bestanden om mee te oefenen.
Veelgestelde vragen|Snel antwoord op de meest gestelde vragen.
Foutcode-uitleg|Wat betekent deze melding.
Onderhoudshandleiding|Wat mag de beheerder zelf doen.
Installatiehandleiding|Op een nieuwe machine zetten.
Netwerkhandleiding|Instellingen voor de netwerkopslag.
Checklist voor draaidagen|Alles nalopen voordat je begint.
Checklist voor storingen|Wat te doen als het misgaat.
Rollen-uitleg|Wie mag wat en waarom.
Overdrachtsdocument|Netjes overdragen aan een collega.
Release notes|Wat is er veranderd per versie.
Demonstratie voor klanten|Veilig laten zien wat de software doet.
"""),
    ("U", "Kwaliteit en testen", """
Unittests|Losse functies controleren.
Integratietests|Samenhang tussen onderdelen.
Rooktest|Korte controle na elke bouw.
Acceptatietest|Samen met de gebruiker testen.
Testset met echte media|Bestanden van echte camera's.
Stresstest|Extreem veel bestanden tegelijk.
Grote kaart|Volumen van honderden gigabytes.
Kleine bestanden|Duizenden kleine bestandjes.
Veel bestanden in één map|Structuur onder druk.
Lange bestandsnamen|Tot de maximale lengte.
Vreemde tekens|Accenten, emoji's en leestekens.
Lege bestanden|Nul bytes en lege mappen.
Beschadigde bestanden|Half geschreven bestanden.
Langzame kaart|Werkelijk trage dragers.
Snelheidsmeting|Doorvoer in de praktijk.
Terugleescontrole|De kopie echt opnieuw lezen.
Foutinjectie|Opzettelijk fouten maken om te zien wat er gebeurt.
Herstarttest|Stoppen en hervatten.
Netwerktest|Kabel eruit en er weer in.
Regressietest|Oude fouten mogen niet terugkomen.
"""),
    ("V", "Archivering en bewaring", """
LTO-archief|Tape voor de lange termijn.
Cloudarchief|Koude opslag bij een aanbieder.
Koud archief|Materiaal dat bijna nooit wordt teruggehaald.
Warm archief|Snel toegankelijk archief.
Offsite kopie|Een kopie op een andere locatie.
Bewaartermijn|Afspreken hoe lang iets blijft.
Archiefindex|Terugvinden wat waar staat.
Terugzetten|Een productie terug naar de SSD.
Verificatie na een jaar|Controleren of het archief nog klopt.
Tapebibliotheek|Overzicht van alle tapes.
Schijvendoolhof voorkomen|Vaste naamgeving voor ariefschijven.
Archieflabel|Duidelijk label op elk medium.
Juridische bewaring|Bewaren omdat het moet.
Einde-project archivering|Bij afronding alles netjes opbergen.
Doorspoelen naar archief|Automatisch verplaatsen na een termijn.
Versleuteld archief|Beveiligde bewaring.
Archiefrapport|Wat is er gearchiveerd en wanneer.
Archiefmelding|Bericht als iets klaar is met archiveren.
Archiefruimte|Overzicht van wat er nog past.
Archiefbeleid|Vastgelegde regels, niet per dag anders.
"""),
    ("W", "Afspraken, regels en contracten", """
Leveringsafspraken|Wie levert wat, wanneer en hoe.
Geheimhouding|Wat mag er niet naar buiten.
Gebruiksrecht|Hoe mag het materiaal worden gebruikt.
Eigendom van materiaal|Wie is de eigenaar.
Bewaarplicht|Wat moet bewaard blijven.
Uitleverplichting|Wanneer materiaal moet worden overgedragen.
Aansprakelijkheid|Wie is waarvoor verantwoordelijk.
Verzekering|Materiaal en aansprakelijkheid dekken.
Garantie|Wat als apparatuur uitvalt.
Klachtenprocedure|Hoe wordt een klacht behandeld.
Escalatiepad|Wie bellen als het echt misgaat.
Contactpersonen|Vaste namen en nummers.
Responstijden|Hoe snel wordt er gereageerd.
Onderhoudsvenster|Wanneer mag de machine even uit.
Wijzigingsbeheer|Wat mag worden aangepast en hoe.
Releasebeleid|Wanneer komen nieuwe versies.
Bewaartermijnen per klant|Per klant afwijkende afspraken.
Verwijderafspraken|Wanneer materiaal weg mag.
Meldplicht bij een datalek|Wat te doen binnen welke tijd.
Jaarlijkse evaluatie|Een keer per jaar samen terugkijken.
"""),
    ("X", "Bedrijfscontinuïteit", """
Reserve-innamemachine|Als de eerste uitvalt direct door kunnen.
Reservekaartlezer|Idem voor de lezer.
Reserveschijf|Getest reserve-exemplaar.
Noodstroom|Korte stroomuitval overbruggen.
Tweede locatie|Uitwijken naar een andere plek.
Uitwijkprocedure|Stap voor stap wat te doen.
Noodnummer|Wie je belt buiten kantooruren.
Sleutelbeheer|Wie heeft toegang tot de ruimte.
Reservebeheerder|Een tweede beheerder in de software.
Noodwachtwoord|Binnenkomen als de beheerder weg is.
Papieren terugvaloptie|Inname met de hand kunnen aftekenen.
Handmatige hashcontrole|Bij twijfel zelf een controlesom berekenen.
Werkinstructie bij uitval|Wat de set moet doen.
Jaarlijkse oefening|Een keer per jaar oefenen met een storing.
Contactboom|Wie waarschuwt wie.
Back-up van instellingen|Snel opnieuw inrichten.
Back-up van het logboek|Bewijs niet kwijtraken.
Hersteltest|Echt testen of terugzetten lukt.
Afspraken over hersteltijd|Hoe lang mag het duren voor alles weer loopt.
Afspraken over dataverlies|Hoeveel mag er maximaal verloren gaan.
"""),
    ("Z", "Toekomst en groei", """
Tweede innamemachine|Meer draaidagen tegelijk aankunnen.
Tweede locatie|Op twee plaatsen innemen.
Extra medewerkers|Werk verdelen zonder uitleg te herhalen.
Meerdere klanten tegelijk|Scheiding per klant.
Grotere volumes|Honderden terabytes per maand.
Snellere netwerken|25 of 100 GbE voor grote dagen.
8K-materiaal|Bestanden van tientallen gigabytes per clip.
HDR-workflow|Kleur- en helderheidsinformatie bewaren.
Automatische transcriptie|Tekstversie van het geluid.
Beeldherkenning|Automatisch scènes en objecten herkennen.
Scènedetectie|Lange clips opdelen in scènes.
Automatische foutdetectie|Zelf zien dat er iets niet klopt.
Koppeling met planning|Dagen en kaarten automatisch klaarzetten.
Koppeling met facturatie|Geleverd werk direct doorgeven.
Koppeling met montage|Materiaal direct klaarzetten in de montage.
Eigen koppelvlak|Andere systemen laten aansturen.
Webportaal|Klanten laten meekijken zonder software.
Mobiele app|Op de telefoon zien wat er klaarstaat.
Status op afstand|Op een dashboard zien hoe de machine loopt.
Buitenlandse uitbreiding|Meerdere talen en valuta.
"""),
]


def groepen() -> list[tuple[str, str, list[tuple[str, str]]]]:
    resultaat = []
    for letter, titel, blok in RUWE_GROEPEN:
        items = []
        for regel in blok.strip().splitlines():
            if not regel.strip():
                continue
            naam, _, uitleg = regel.partition("|")
            items.append((naam.strip(), uitleg.strip()))
        if len(items) != PER_GROEP:
            raise SystemExit(f"Groep {letter} heeft {len(items)} opties in plaats van {PER_GROEP}")
        resultaat.append((letter, titel, items))
    return resultaat


TOP10: list[tuple[str, str, str]] = [
    ("Q", "Kabel losgeraakt", "De meest voorkomende oorzaak van een dag overdoen."),
    ("Q", "Stroomuitval", "Idem voor een plotselinge onderbreking van de stroom."),
    ("P", "SMART-controle", "Een schijf die op zijn eind loopt wil je vooraf weten."),
    ("K", "Leesfouten registreren", "Je wilt weten welk bestand niet goed is, niet dat alles stopt."),
    ("I", "Melding bij een fout", "De set hoeft niet te bellen om te weten dat het misging."),
    ("I", "Melding bij gereed", "Idem als het juist goed ging."),
    ("N", "Onveranderlijk logboek", "Bewijs is later meer waard dan gemak nu."),
    ("J", "Kaartrapport", "Wat stond er op kaart 4 en waar is het gebleven."),
    ("K", "Periodieke hercontrole", "Stille beschadiging zie je anders pas als het te laat is."),
    ("T", "Checklist voor draaidagen", "Iedereen doet het hetzelfde, ook een invaller."),
]


def nummers_per_naam() -> dict[str, int]:
    index: dict[str, int] = {}
    nummer = 0
    for _letter, _titel, items in groepen():
        for naam, _uitleg in items:
            nummer += 1
            index[naam] = nummer
    return index


def top10_tabel() -> str:
    index = nummers_per_naam()
    rijen = []
    for volgorde, (letter, naam, waarom) in enumerate(TOP10, start=1):
        nummer = index[naam]
        rijen.append(f"<tr><td>{volgorde}</td><td>{naam} ({nummer}, groep {letter})</td><td>{waarom}</td></tr>")
    return "\n".join(rijen)


def build_html() -> str:
    groepen_lijst = groepen()
    totaal = sum(len(items) for _, _, items in groepen_lijst)
    delen = []
    nummer = 0
    for letter, titel, items in groepen_lijst:
        rijen = []
        for naam, uitleg in items:
            nummer += 1
            rijen.append(f'<li><div class="nr">{nummer}</div><div><b>{naam}</b> — <span>{uitleg}</span></div></li>')
        delen.append(f'<h2><span class="letter">{letter}</span>{titel}</h2>'
                     f'<ol class="opties">{"".join(rijen)}</ol>')
    return f"""<!doctype html><html lang="nl"><head><meta charset="utf-8">
<title>Werdens Media — Media Ingest | Optieboek 500 uitbreidingen</title><style>{CSS}</style></head><body>
<section class="cover"><img src="werdens-media-logo.png">
<div class="pill">WERDENS MEDIA · MEDIA INGEST</div>
<h1>Optieboek<br><span>vijfhonderd uitbreidingen</span></h1>
<p>Van cameramerk tot archiefmedium: vijfhonderd opties voor het innamesysteem, bovenop de eerdere twee optieboeken.</p>
<div class="bar"></div>
<p class="small">{totaal} opties in {len(groepen_lijst)} groepen, alles in het Nederlands beschreven en per groep gesorteerd.</p>
<div class="foot">Eigen software voor Werdens Media · 15 december 2026</div></section>
<header><img src="werdens-media-logo.png"><div><b>WERDENS MEDIA</b><small>MEDIA INGEST · OPTIEBOEK 500 UITBREIDINGEN</small></div></header>
<div class="notice"><b>Lees dit eerst.</b> De groepen A tot en met I zijn concrete technische varianten: een optie per cameramerk, per bestandsformaat, per opslagdienst, per netwerkprotocol of per meldingskanaal. Groep J tot en met X gaan over het werkproces, de beveiliging, de administratie en de continuïteit. Groep Z kijkt vooruit. Dit is een catalogus om uit te kiezen, geen takenlijst: één optie per keer goed bouwen is meer waard dan tien half af.<br><br>Er zit bewust geen functie in die het materiaal zelf in gevaar brengt — de bronkaart formatteren vanuit deze software, of de enige SSD-kopie automatisch opruimen. De tweede kopie is je vangnet.</div>
{"".join(delen)}
<h2><span class="letter">✓</span>Als je maar tien dingen doet</h2>
<table><tr><th>Volgorde</th><th>Optie</th><th>Waarom</th></tr>
{top10_tabel()}
</table>
<footer>Werdens Media · Optieboek 500 uitbreidingen bij Media Ingest · Dit document hoort bij de eigen pilotsoftware en is geen Gravity Media-product.</footer>
</body></html>"""


def main() -> int:
    groepen_lijst = groepen()
    totaal = sum(len(items) for _, _, items in groepen_lijst)
    if totaal != 500:
        raise SystemExit(f"Verwacht 500 opties, gevonden {totaal}")
    HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    HTML_PATH.write_text(build_html(), encoding="utf-8")
    print_pdf(HTML_PATH, PDF_PATH)
    data = PDF_PATH.read_bytes()
    if not data.startswith(b"%PDF"):
        raise SystemExit("Geen geldige PDF geschreven")
    paginas = data.count(b"/Type /Page") - data.count(b"/Type /Pages")
    if paginas < 15:
        raise SystemExit(f"Te weinig pagina's: {paginas}")
    print(json.dumps({"html": str(HTML_PATH), "pdf": str(PDF_PATH), "paginas": paginas,
                      "bytes": len(data), "opties": totaal, "groepen": len(groepen_lijst)},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
