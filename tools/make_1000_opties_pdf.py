#!/usr/bin/env python3
"""Bouwt het vierde optieboek (HTML + A4-PDF) met 500 nieuwe opties.

De nummering loopt door op het derde boek: dit boek begint bij 501 en eindigt bij
1000. De opties staan per groep als regels "naam|uitleg", zodat het document
leesbaar blijft en het aantal controleerbaar is. Opmaak en PDF-printer komen uit
tools/make_opties_pdf.py. De inhoud is geschreven op verzoek van Tom Werdens en
gaat over de innamesoftware en de mediaworkflow eromheen.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "/home/hermes/tools")

from make_opties_pdf import CSS, print_pdf  # noqa: E402

HTML_PATH = ROOT / "docs" / "opties-501-1000.html"
PDF_PATH = ROOT / "docs" / "opties-501-1000.pdf"
PER_GROEP = 20
START = 501

RUWE_GROEPEN: list[tuple[str, str, str]] = [
    ("AA", "Bruiloften en feesten", """
Ceremonie-hoeken uitlijnen|Meerdere camerahoeken van de ceremonie worden na inname op tijdcode automatisch uitgelijnd zodat de montage direct synchroon kan starten.
Tijdlijn van de dag|Alle bestanden worden op opnametijdstip geordend tot een tijdlijn van klaarmaken tot feest, wat terugzoeken flink versnelt.
Gastenboekdigitaal koppelen|Namen van gasten uit een digitaal gastenboek worden aan clips gekoppeld zodat uitingen van gasten snel terug te vinden zijn.
Gastmicrofoons koppelen|Draadloze gastmicrofoons worden bij inname automatisch aan de juiste scene gekoppeld op basis van tijdcode.
Hoogtepunten markeren|Tijdens inname worden markers gezet bij lachweilers en applaus zodat de hoogtepunten sneller te kiezen zijn.
Uitwisseling met fotograaf|Bestanden worden in een afgesproken mapstructuur gezet die aansluit op de werkwijze van de trouwfotograaf.
Dubbele kaart vergelijken|Twee kaarten uit dezelfde camera worden vergeleken en alleen ontbrekende scenes worden aangevuld, zonder dubbel werk.
Ceremonie alvast doorkijken|Tijdens de ceremonie stuurt een tweede toestel alvast een lage resolutie door voor een snelle eerste blik.
Feestmuziek koppelen|Muziek die tijdens de feestavond draait wordt aan de tijdlijn gekoppeld voor gebruik in de montage.
Locatieprofiel bewaren|Per trouwlocatie worden vaste instellingen en mappen bewaard zodat terugkerende opdrachten sneller starten.
Licht en weernotities|Tijdens inname worden korte notities over licht en weer toegevoegd voor meer consistentie in de kleurcorrectie.
Familiegroepen labelen|Clips van familieportretten krijgen labels per familiegroep voor snelle selectie in de montage.
Direct leveren aan koppel|Een vooraf ingestelde leveringsmap stuurt de hoogtepunten automatisch naar het bruidspaar.
Meerdere trouwversies|Van dezelfde dag worden meerdere lengtes voorbereid, van korte teaser tot volledige trouwfilm.
Beelden voor leveranciers|Opnames van locatie, catering en muzikanten worden apart gehouden voor hun eigen promotie.
Ceremonie ondertitelen|Belangrijke beloftes worden automatisch uitgeschreven en als ondertitel voorbereid.
Fotos op tijdstip invoegen|Stilstaande fotos worden aan de tijdlijn gekoppeld op de opnametijdstippen voor een vloeiend geheel.
Sfeerbeelden per uur|Sfeerbeelden van de avond worden per uur gegroepeerd voor een vlot verloop in de montage.
Namenlijst voor uitspraak|Een namenlijst wordt gekoppeld om de uitspraak in voice-over of ondertiteling te controleren.
Archief per koppel|Elk koppel krijgt een eigen beveiligd archief met vaste bewaartermijn en geregelde toegang.
"""),
    ("AB", "Bedrijfsfilm en corporate video", """
Interviewronde herkennen|Meerdere interviewrondes van dezelfde spreker worden herkend en als aparte takes gegroepeerd.
Bedrijfstermen herkennen|Een begrippenlijst van de opdrachtgever wordt gebruikt om transcripties en ondertitels correct te spellen.
Logo en huisstijl koppelen|Bij inname wordt de huisstijl van de opdrachtgever aan het project gekoppeld voor gebruik in titels.
Meerdere locaties per dag|Opnames op verschillende locaties binnen een dag worden per locatie gescheiden en toch aan een project gekoppeld.
Goedkeurrondes bijhouden|Versies voor de opdrachtgever worden met datum en status vastgelegd zodat de goedkeuring navolgbaar blijft.
Bedrijfsjargon ondertitelen|Vakjargon wordt automatisch van uitleg voorzien in de ondertiteling voor een breed publiek.
Presentatoren herkennen|Vaste presentatoren worden op stem of gezicht herkend en aan hun clips gekoppeld.
B-roll bibliotheek|Algemene bedrijfsbeelden worden in een herbruikbare bibliotheek geplaatst voor toekomstige films.
Verticale en liggende versies|Van dezelfde opname worden direct een liggende en een verticale uitsnede voorbereid.
Klantnaam in metadata|De opdrachtgever wordt standaard in de metadata gezet zodat zoeken op klant altijd werkt.
Productbeelden labelen|Beelden van producten en diensten krijgen labels voor snelle selectie in verkoopfilmpjes.
Cijferbeelden controleren|Bij inname worden clips gemarkeerd waarin cijfers of grafieken te zien zijn voor extra controle.
Meertalige ondertitels|Er worden meteen meerdere talen van ondertiteling voorbereid voor internationale uitingen.
Interviewvragen koppelen|De vragenlijst van het interview wordt aan de antwoorden gekoppeld voor snelle montage.
Bedrijfsarchief hergebruiken|Eerder geleverd materiaal wordt doorzoekbaar gemaakt zodat het opnieuw te gebruiken is.
Sfeermuziek per merk|Per opdrachtgever wordt een voorselectie aan muziek bewaard die bij het merk past.
Vrijgaveformulieren|Getekende vrijgaves van medewerkers worden aan de betreffende clips gekoppeld.
Klantspecifieke export|Per klant wordt een exportprofiel bewaard dat past bij hun kanalen en verhoudingen.
Interviewduur bewaken|De lengte van elk interview wordt bewaakt zodat de montagetijd beter is te plannen.
Projectoverdracht|Het volledige project wordt met instellingen en metadata aan een collega overdraagbaar gemaakt.
"""),
    ("AC", "Sport en wedstrijdregistratie", """
Wedstrijdhelften scheiden|Opnames worden automatisch in eerste en tweede helft gesplitst op basis van tijd en rustmoment.
Tussenstand bijhouden|Scores en tijdstippen worden aan de clips gekoppeld zodat hoogtepunten per doelpunt te vinden zijn.
Speelster namen koppelen|Spelersnamen worden aan tijdvakken gekoppeld voor snelle selectie van acties per speler.
Snelheid van herhaling|Belangrijke momenten worden gemarkeerd zodat een herhaling snel is samen te stellen.
Scheidsrechterbeslissingen|Momenten van beslissingen worden gelabeld voor nabespreking en analyse.
Momentopnames synchroniseren|Opnames van meerdere standplaatsen worden op tijdcode gesynchroniseerd voor meerdere invalshoeken.
Doelpuntmarkering|Bij inname worden doelmomenten gemarkeerd voor een vlot hoogtepuntenoverzicht.
Statistiek koppelen|Wedstrijdstatistieken worden aan de tijdlijn gekoppeld voor grafische uitingen.
Snel hoogtepunt leveren|Een kort hoogtepunt wordt direct na de wedstrijd klaargezet voor social media.
Dug-out opnames|Beelden vanaf de bank worden apart gehouden voor reacties en sfeer.
Bewegingsanalyse export|Beelden worden geexporteerd in een formaat geschikt voor bewegingsanalyse door de club.
Namenbord herkennen|Scoreborden en namenborden worden gelezen om automatisch gegevens te vullen.
Schemer en kunstlicht|Opnames onder kunstlicht worden apart gemarkeerd voor kleurcorrectie.
Meerdere competities|Opnames van verschillende competities worden per competitie geordend.
Trainingsbeelden|Trainingsopnames worden gescheiden van wedstrijden maar binnen hetzelfde project gehouden.
Commentaar koppelen|Commentaarsporen worden aan de videotijdlijn gekoppeld voor de eindmontage.
Zender-exportprofielen|Per omroep of kanaal wordt een exportprofiel bewaard met de juiste instellingen.
Kaartfouten signaleren|Beschadigde of ontbrekende frames worden bij inname direct gemeld voor hercontrole.
Snelle ruwe montage|Een ruwe montage op basis van markeringen wordt automatisch voorgesteld.
Seizoensarchief|Wedstrijden worden per seizoen gearchiveerd met vaste naamgeving.
"""),
    ("AD", "Muziekvideo en clipregistratie", """
Playback uitlijnen|Beeld wordt op de afspeeltrack uitgelijnd zodat lipsynchronisatie direct klopt.
Meerdere takes per scène|Meerdere takes van dezelfde scène worden naast elkaar gezet voor snelle keuze.
Beatmarkering|Muziektempo wordt gelezen en beatmomenten worden als markers geplaatst.
Songtekst koppelen|De songtekst wordt aan de tijdlijn gekoppeld voor tekst in beeld.
Bandleden labelen|Clips worden per bandlid gelabeld voor een eerlijke verdeling in beeld.
Kleurrijke scene groeperen|Sterk gekleurde scenes worden gegroepeerd voor consistente kleurbehandeling.
Verticale clipversie|Van dezelfde opname wordt direct een verticale versie voor korte kanalen gemaakt.
Meerdere looks scheiden|Opnames met verschillende belichtingen worden gescheiden voor eigen kleurbehandeling.
Videoclipduur bewaken|De lengte van de clip wordt aan de songduur gekoppeld zodat overgangen kloppen.
Rook en lichteffecten|Scenes met rook of flitslicht worden gemarkeerd voor extra controle.
Coverfotos meenemen|Stilstaande fotos van de shoot worden in hetzelfde project opgenomen.
Ruwe ruisonderdrukking|Bij inname wordt een eerste ruisbeoordeling gedaan voor donkere scenes.
Labelnaam in metadata|De artiest en het platenlabel worden standaard in de metadata gezet.
Meerdere montageversies|Varianten van de clip worden met status bijgehouden tot de definitieve keuze.
Dansopnames groeperen|Dansscenes worden gegroepeerd per opnameronde voor vloeiende overgangen.
Rechten van muziek|De gebruiksrechten van de muziek worden aan het project gekoppeld.
Goedkeuring artiest|Versies voor de artiest worden met datum bewaard tot goedkeuring.
Snelle teaser|Een korte teaser wordt direct na de shoot klaargezet voor aankondiging.
Locatie per clip|Opnames op verschillende locaties worden gescheiden maar binnen een clip gehouden.
Export voor streaming|Een exportprofiel voor streamingdiensten wordt aan de clip gekoppeld.
"""),
    ("AE", "Documentaire en archiefonderzoek", """
Interviewarchief doorzoeken|Transcripties van interviews worden doorzoekbaar gemaakt op trefwoord voor de montage.
Archiefmateriaal koppelen|Extern archiefmateriaal wordt met bron en recht aan het project gekoppeld.
Oud beeldformaat omzetten|Oud beeldmateriaal met afwijkend formaat wordt bij inname omgezet naar het projectformaat.
Tijdlijn van gebeurtenissen|Opnames worden op chronologie van de gebeurtenissen geordend voor het verhaalverloop.
Bronnen vastleggen|Bij elk fragment worden bron, maker en datum vastgelegd voor verantwoording.
Lange interviews splitsen|Lange interviews worden op onderwerp in hoofdstukken gesplitst voor overzicht.
Beeld zonder geluid labelen|Stille beelden worden apart gemarkeerd voor gebruik als sfeerbeeld.
Rechtenstatus bewaken|Per fragment wordt de rechtenstatus bijgehouden tot het beeld vrijgegeven is.
Onderzoeksnotities koppelen|Notities uit het onderzoek worden aan de betreffende clips gekoppeld.
Anonimisering voorbereiden|Fragmenten waar personen onherkenbaar moeten worden, worden vooraf gemarkeerd.
Meertalige interviews|Interviews in andere talen worden met transcript en vertaling gekoppeld.
Archiefkwaliteit beoordelen|De kwaliteit van oud materiaal wordt beoordeeld en vastgelegd voor de montage.
Verhaallijn markeren|Scenes worden aan verhaallijnen gekoppeld zodat de opbouw zichtbaar blijft.
Kaartmateriaal|Kaartbeelden en grafiek worden aan de tijdlijn gekoppeld voor duiding.
Sfeergeluid verzamelen|Losse sfeergeluiden worden in een aparte map per scene gehouden.
Bewaartermijn bronnen|Bronmateriaal krijgt een vaste bewaartermijn met automatische waarschuwing.
Dagboek van de shoot|Een dagboek van de opnamedagen wordt aan het project gekoppeld voor context.
Meerdere eindversies|Varianten voor festival, omroep en online worden naast elkaar bijgehouden.
Citeerbare fragmenten|Fragmenten die in de film worden gebruikt worden als citeerbaar gemarkeerd.
Export met tijdcode|Een export met zichtbare tijdcode wordt gemaakt voor besprekingen.
"""),
    ("AF", "Social media en korte content", """
Verticale uitsnede maken|Van liggend materiaal wordt automatisch een verticale uitsnede voor korte kanalen voorgesteld.
Vierkante versie|Een vierkante versie wordt naast de liggende en verticale versie voorbereid.
Korte clip knippen|Een clip van enkele seconden wordt op basis van een marker snel uitgesneden.
Automatische ondertitels|Ondertitels voor korte clips worden automatisch uitgesproken tekst gegenereerd.
Kanaalprofielen|Per kanaal worden vaste lengtes en verhoudingen bewaard voor snelle export.
Veilige zones bewaken|Belangrijke tekst en beelden worden binnen veilige zones gehouden voor elk platform.
Reeks clips plannen|Een reeks korte clips wordt uit een langere opname gepland met vaste tussenpozen.
Hooks markeren|Pakkende eerste seconden worden gemarkeerd voor sterke openingen.
Geluid normaliseren|Het geluid van korte clips wordt op een gelijk niveau gebracht voor mobiel gebruik.
Beeldformaat per platform|Exportformaten worden per platform ingesteld zonder handmatig omzetten.
Vertaling voor breed publiek|Korte clips worden met vertaalde ondertitels voorbereid voor een internationaal publiek.
Trending lengte|De lengte van de clip wordt afgestemd op wat op het platform goed werkt.
Snelle doorvoer|Korte clips worden direct na inname klaargezet zonder de volledige montage af te wachten.
Muziekrechten voor social|Alleen rechtenvrije of gelicentieerde muziek wordt aan korte clips gekoppeld.
Beeldmateriaal hergebruiken|Bestaande beelden worden in een voorraad gehouden voor snelle nieuwe clips.
Voorvertoning op telefoon|Een voorvertoning op telefoonformaat wordt naast de montage getoond.
Publicatiemoment|Het beste publicatiemoment wordt per kanaal voorgesteld op basis van eerdere resultaten.
Meerdere talen in een clip|Ondertitels in meerdere talen worden in een export gecombineerd.
Snelle nabewerking|Een lichte kleur- en geluidsbewerking wordt automatisch op korte clips toegepast.
Prestatie koppelen|Resultaten van eerdere clips worden aan het archief gekoppeld voor betere keuzes.
"""),
    ("AG", "Evenement en liveregistratie", """
Meerdere camera's samenvoegen|Beelden van meerdere camera's tijdens een evenement worden op tijdcode samengevoegd.
Programmabeeld opnemen|Het gemonteerde programmabeeld wordt naast de losse camerabeelden opgenomen.
Publieksgeluid|Geluid van zaal en publiek wordt apart opgenomen voor de nabewerking.
Sprekers herkennen|Sprekers worden op stem herkend zodat hun fragmenten snel te vinden zijn.
Ondertitels tijdens live|Ondertiteling wordt tijdens de uitzending meegeschreven voor doven en slechthorenden.
Snelle samenvatting|Een samenvatting van het evenement wordt direct na afloop opgebouwd.
Meerdere zalen|Opnames uit verschillende zalen worden gescheiden maar binnen een evenement gehouden.
Tijdschema koppelen|Het programma van de dag wordt aan de opnames gekoppeld voor ordening.
Slides opnemen|Presentatieslides worden naast het beeld opgenomen voor volledige weergave.
Sfeerbeelden evenement|Sfeerbeelden van het publiek worden apart gehouden voor omlijsting.
Live inleiding en uitleiding|Vaste inleidende en afsluitende beelden worden klaargezet voor de uitzending.
Noodsignaal herstel|Bij uitval wordt een noodbeeld automatisch getoond en vastgelegd.
Duur en opslag bewaken|De beschikbare opslagruimte wordt tijdens de opname bewaakt om uitval te voorkomen.
Sponsorbeelden|Beelden met sponsoren worden gemarkeerd voor verantwoording aan de opdrachtgever.
Meerdere uitzendlengtes|Varianten voor een korte en een volledige uitzending worden naast elkaar gehouden.
Persoon aan het woord|Fragmenten met sprekers aan het woord worden per persoon gegroepeerd.
Beeldmerk toevoegen|Een beeldmerk van het evenement wordt aan de uitzending toegevoegd.
Snel terugblikken|Een korte terugblik wordt uit de opnames samengesteld voor de volgende dag.
Meertalige uitzending|Ondertitels in meerdere talen worden voor de uitzending voorbereid.
Archief per editie|Elke editie van een terugkerend evenement krijgt een eigen archiefmap met vaste naamgeving.
"""),
    ("AH", "Vastgoed en makelaarsvideo", """
Meerdere ruimtes scheiden|Opnames worden per ruimte gesplitst voor een vloeiende rondleiding.
Binnen en buiten koppelen|Opnames binnen en buiten worden aan een vaste route gekoppeld.
Tekst met oppervlaktes|Oppervlaktes en prijzen worden aan de tijdlijn gekoppeld voor tekst in beeld.
Liggende en verticale tour|Van de rondleiding worden een liggende en verticale versie voorbereid.
Snelle montage|Een eerste montage van de rondleiding wordt automatisch uit de opnames voorgesteld.
Stabilisatie bij lopen|Beelden uit de hand tijdens het lopen worden zo nodig gestabiliseerd.
Adres in metadata|Het adres en de woningkenmerken worden standaard in de metadata gezet.
Kleurcorrectie binnenshuis|Beelden onder kunstlicht worden apart behandeld voor een warme, rustige uitstraling.
Beeldmerk makelaar|Het beeldmerk van het kantoor wordt aan het eindproduct toegevoegd.
Meerdere woningen per dag|Opnames van verschillende woningen op een dag worden gescheiden gehouden.
Nabijheid voorzieningen|Beelden van de omgeving worden aan de woning gekoppeld voor sfeer.
Snelle levering aan kantoor|Het eindproduct wordt direct naar de makelaar geleverd in het juiste formaat.
Woning per opdracht archiveren|Elke woning krijgt een eigen archief met vaste bewaartermijn.
Wisselende belichting|Sterk wisselende belichting tussen ramen en kamers wordt vooraf beoordeeld.
Vrijgave eigenaar|Getekende vrijgave van de eigenaar wordt aan het project gekoppeld.
Ondertitels buitenlandse kopers|Ondertitels in meerdere talen worden voorbereid voor internationale kopers van de woning.
Dak en tuin opnemen|Opnames van dak en tuin worden apart gehouden voor volledige weergave.
Looproute bewaken|De logische looproute door de woning wordt bewaakt bij de ordening.
Vlotte kleurcorrectie woning|Een lichte kleurcorrectie en geluidsbewerking worden automatisch op de rondleiding toegepast.
Portaalformaten|Formaten die woningportalen eisen worden als profiel bewaard.
"""),
    ("AI", "Onderwijs en e-learningvideo", """
Hoofdstukken koppelen|Opnames worden per lesonderdeel gesplitst voor duidelijke hoofdstukken.
Schermopname samenvoegen|Schermopnames en camera worden naast elkaar gehouden voor uitleg.
Ondertitels van de les|Ondertitels van de les worden automatisch gegenereerd en daarna nagekeken.
Vakbegrippen herkennen|Vakbegrippen worden uit een lijst herkend om transcripties correct te spellen.
Quizmomenten markeren|Momenten voor een tussentijdse vraag worden gemarkeerd voor de lessenreeks.
Lestekst in meerdere talen|Ondertitels in meerdere talen worden voorbereid voor brede inzet van het lesmateriaal.
Korte en lange les|Van dezelfde les worden een korte samenvatting en de volledige versie gemaakt.
Toegankelijkheid bewaken|Contrast en leesbaarheid van tekst in beeld worden gecontroleerd.
Vaste lestitels|Een vaste titelopbouw per cursus wordt aan de opnames gekoppeld.
Aantekeningen koppelen|Aantekeningen van de docent worden aan de lessen gekoppeld.
Voorlezen van tekst|Getoonde tekst wordt als gesproken versie voorbereid voor toegankelijkheid.
Volgorde van lessen|De volgorde van de lessen wordt bewaakt bij het ordenen van de opnames.
Schermtekst verduidelijken|Kleine schermtekst wordt waar nodig uitvergroot in de bewerking.
Lesarchief per cursus|Elke cursus krijgt een eigen archief met doorzoekbare inhoud.
Rechten van leermateriaal|Gebruikte afbeeldingen en teksten krijgen een vastgelegde rechtenstatus.
Snelle updates|Een klein gewijzigd onderdeel wordt snel opnieuw gemonteerd en geleverd.
Beeldformaat voor platform|Exportformaten voor het leerplatform worden als profiel bewaard.
Geluidsniveau gelijk|Het geluidsniveau van alle lessen wordt gelijkgetrokken.
Beeldmerk school|Het beeldmerk van de instelling wordt aan de lessen toegevoegd.
Vooruitgang koppelen|Resultaten van deelnemers worden aan het materiaal gekoppeld voor verbetering.
"""),
    ("AJ", "Sony-camera-ecosysteem", """
Sony-profielen herkennen|Vaste kleurprofielen van Sony-cameras worden bij inname herkend en aan het project gekoppeld.
XAVC-formaten splitsen|Verschillende XAVC-varianten worden bij inname gescheiden en gelabeld.
Twee kaartslots uitlezen|Beide kaartslots van Sony-cameras worden naast elkaar uitgelezen en vergeleken.
Sony-tijdcode bewaren|De tijdcode en datum van Sony-bestanden worden in de metadata bewaard.
Objectiefgegevens uitlezen|Objectiefgegevens uit Sony-bestanden worden bewaard voor latere correctie.
Sony-menu instellingen|Vaste menu-instellingen per camera worden als profiel bewaard.
Log-opnames herkennen|Sony S-log opnames worden herkend en apart gemarkeerd voor kleurbehandeling.
Sony-audiosporen koppelen|Meerdere audiosporen uit Sony-bestanden worden aan de juiste scene gekoppeld.
Proxy bij inname|Sony-proxybestanden worden naast de originelen klaargezet voor snelle montage.
Sony-firmware noteren|De firmwareversie van de camera wordt bij de opnames vastgelegd.
Sony-sensorformaat labelen|Volledig beeld en uitsneden worden op sensorformaat gelabeld.
Sony-beeldstijlen|Vaste beeldstijlen worden herkend en aan de kleurbehandeling gekoppeld.
Meerdere Sony-body's|Beelden van meerdere Sony-body's worden op model gescheiden.
Sony-snelheid herkennen|Opnames in vertraging worden herkend en als aparte groep gehouden.
Sony-ruisbeoordeling|Bij hoge gevoeligheid wordt de ruis bij inname beoordeeld.
Sony-glasgegevens|Gebruikte objectieven worden uit de bestanden gelezen en vastgelegd.
Sony-updates signaleren|Beschikbare firmware-updates voor de gebruikte modellen worden gemeld.
Sony-sleepprofiel|Een vast uitleesprofiel per Sony-model versnelt het innemen.
Sony naar montage|Bestanden worden direct in het montageprogramma van de klant ingeladen.
Sony-archief|Sony-opnames krijgen een vast archiefprofiel met bewaartermijn.
"""),
    ("AK", "Canon-camera-ecosysteem", """
Canon-profielen herkennen|Vaste Canon-beeldprofielen worden bij inname herkend en aan het project gekoppeld.
Cinema RAW herkennen|Canon-RAW opnames worden herkend en apart gemarkeerd voor kleurbehandeling.
Canon-tijdcode bewaren|De tijdcode en datum uit Canon-bestanden worden in de metadata bewaard.
Dubbele kaarten uitlezen|Beide kaarten van Canon-cameras worden naast elkaar uitgelezen en vergeleken.
Canon-menu profiel|Vaste menu-instellingen per Canon-model worden als profiel bewaard.
Clog-opnames markeren|Canon Log-opnames worden herkend en apart gemarkeerd voor kleurcorrectie.
Canon-audiosporen|Meerdere audiosporen worden aan de juiste scene gekoppeld.
Canon-lichtmeting uitlezen|De belichtingskeuzes en lichtmeting uit Canon-bestanden worden bewaard voor nabespreking en correctie.
Objectiefgegevens|Objectiefgegevens uit Canon-bestanden worden bewaard voor latere correctie.
Canon-firmware noteren|De firmwareversie van de camera wordt bij de opnames vastgelegd.
Dual Gain herkennen|Opnames met verschillende gevoeligheden worden gescheiden gehouden.
Canon-sensorformaat|Volledig beeld en uitsneden worden op sensorformaat gelabeld.
Meerdere Canon-body's|Beelden van meerdere Canon-body's worden op model gescheiden.
Snelheid herkennen|Opnames in vertraging worden herkend en als aparte groep gehouden.
Ruisbeoordeling|Bij hoge gevoeligheid wordt de ruis bij inname beoordeeld.
Canon-beeldstijlen|Vaste beeldstijlen worden herkend en aan de kleurbehandeling gekoppeld.
Updates signaleren|Beschikbare firmware-updates voor de gebruikte modellen worden gemeld.
Uitleesprofiel|Een vast uitleesprofiel per Canon-model versnelt het innemen.
Canon naar montage|Bestanden worden direct in het montageprogramma van de klant ingeladen.
Canon-archief|Canon-opnames krijgen een vast archiefprofiel met bewaartermijn.
"""),
    ("AL", "Panasonic-camera-ecosysteem", """
Panasonic-profielen herkennen|Vaste beeldprofielen van Panasonic-cameras worden bij inname herkend en gekoppeld.
V-log herkennen|Panasonic V-log opnames worden herkend en apart gemarkeerd voor kleurbehandeling.
Tijdcode bewaren|De tijdcode en datum uit Panasonic-bestanden worden in de metadata bewaard.
Panasonic kaarten spiegelen|De kaarten van Panasonic-cameras worden gespiegeld uitgelezen zodat bij uitval niets verloren gaat.
Menuprofiel bewaren|Vaste menu-instellingen per model worden als profiel bewaard.
Audiosporen koppelen|Meerdere audiosporen worden aan de juiste scene gekoppeld.
Panasonic lichte versies|Lichte versies van Panasonic-bestanden worden naast de originelen gezet voor vlot monteren.
Panasonic lensgegevens|Gebruikte lenzen worden uit Panasonic-bestanden gelezen en vastgelegd voor kleurcorrectie.
Firmware noteren|De firmwareversie van de camera wordt bij de opnames vastgelegd.
Panasonic vertraagde beelden|Opnames in vertraging worden bij Panasonic herkend en als aparte groep gehouden.
Sensorformaat labelen|Volledig beeld en uitsneden worden op sensorformaat gelabeld.
Meerdere body's|Beelden van meerdere Panasonic-body's worden op model gescheiden.
Panasonic ruisbeoordeling|Bij hoge gevoeligheid wordt de ruis van Panasonic-opnames bij inname beoordeeld.
Beeldstijlen herkennen|Vaste beeldstijlen worden herkend en aan de kleurbehandeling gekoppeld.
Panasonic firmware melden|Beschikbare firmware-updates voor Panasonic-modellen worden automatisch gemeld.
Panasonic uitleesprofiel|Een vast uitleesprofiel per Panasonic-model verkort de tijd bij het innemen.
Naar montage|Bestanden worden direct in het montageprogramma van de klant ingeladen.
Archiefprofiel|Panasonic-opnames krijgen een vast archiefprofiel met bewaartermijn.
Speciale opnamestanden|Bijzondere opnamestanden worden herkend en apart gehouden.
Wisselwerking met lenzen|Gebruikte lenzen worden uit de bestanden gelezen en vastgelegd.
"""),
    ("AM", "Blackmagic-camera-ecosysteem", """
Blackmagic-profielen herkennen|Vaste beeldprofielen van Blackmagic-cameras worden bij inname herkend en gekoppeld.
BRAW herkennen|Blackmagic RAW opnames worden herkend en apart gemarkeerd voor kleurbehandeling.
Blackmagic-tijdstip vastleggen|Het exacte opnametijdstip uit Blackmagic-bestanden wordt bewaard voor het ordenen van de dag.
Blackmagic kaarten spiegelen|De kaarten van Blackmagic-cameras worden gespiegeld uitgelezen zodat bij uitval niets verloren gaat.
Blackmagic menuprofiel|Vaste menu-instellingen per Blackmagic-model worden als profiel bewaard voor herhaalbaarheid.
Blackmagic audiosporen|Meerdere audiosporen uit Blackmagic-bestanden worden aan de juiste scene gekoppeld.
Blackmagic lichte versies|Lichte versies van Blackmagic-bestanden worden naast de originelen gezet voor vlot monteren.
Blackmagic lensgegevens|Gebruikte lenzen worden uit Blackmagic-bestanden gelezen en vastgelegd voor kleurcorrectie.
Blackmagic firmware noteren|De firmwareversie van de Blackmagic-camera wordt bij de opnames vastgelegd.
Blackmagic vertraagde beelden|Opnames in vertraging worden bij Blackmagic herkend en als aparte groep gehouden.
Blackmagic sensorformaat|Volledig beeld en uitsneden van Blackmagic-opnames worden op sensorformaat gelabeld.
Blackmagic body's scheiden|Beelden van meerdere Blackmagic-body's worden per model gescheiden gehouden.
Blackmagic ruisbeoordeling|Bij hoge gevoeligheid wordt de ruis van Blackmagic-opnames bij inname beoordeeld.
Blackmagic beeldstijlen|Vaste beeldstijlen van Blackmagic-cameras worden herkend en aan de kleurbehandeling gekoppeld.
Blackmagic firmware melden|Beschikbare firmware-updates voor Blackmagic-modellen worden automatisch gemeld.
Blackmagic uitleesprofiel|Een vast uitleesprofiel per Blackmagic-model verkort de tijd bij het innemen.
Blackmagic naar montage|Blackmagic-bestanden worden direct in het montageprogramma van de klant ingeladen.
Blackmagic archiefprofiel|Blackmagic-opnames krijgen een vast archiefprofiel met bewaartermijn.
RAW naar eindformaat|RAW-opnames worden met vaste instellingen naar het eindformaat omgezet.
Kleurruimte bewaken|De kleurruimte van de opnames wordt bewaakt bij het omzetten.
"""),
    ("AN", "GoPro en actiecamera's", """
Meerdere actiecamera's|Beelden van meerdere actiecamera's worden op tijdcode samengevoegd.
Sterke beweging stabiliseren|Beelden met sterke beweging worden voorbereid voor beeldstabilisatie.
Onderwateropnames|Onderwateropnames worden herkend en apart behandeld voor kleur en geluid.
Groothoek vervorming|De sterke groothoekvervorming wordt herkend voor correctie in de montage.
Accu en opnamestatus|De opnamestatus en accu per clip worden uit de bestanden gelezen.
Opnames met hoge snelheid|Vertraagde opnames worden herkend en als aparte groep gehouden.
Geluid vervangen|Het doorgaans zwakke geluid wordt gemarkeerd voor vervanging in de montage.
Bevestigingsstand|De stand van de bevestiging wordt waar mogelijk uit de bestanden gelezen.
Datum en tijd gelijk|De klok van alle actiecamera's wordt vooraf gelijk gezet om tijden te kloppen.
Snelle clip voor social media|Korte actieclips worden direct na inname klaargezet voor de kanalen van social media.
Kleurcorrectie actie|Beelden van actiecamera's krijgen een eigen kleurbehandeling.
Waterdruppels markeren|Clip met waterdruppels op de lens worden gemarkeerd voor hercontrole.
Meerdere resoluties|Verschillende resoluties binnen een shoot worden gescheiden gehouden.
Meta gegevens lezen|Snelheid en hoogte uit de bestanden worden waar mogelijk vastgelegd.
Snel knippen|Pakkende momenten worden op marker snel uitgesneden voor korte clips.
Bestandsgrootte bewaken|De bestandsgrootte van hoge resoluties wordt bewaakt voor opslagplanning.
Waterdicht controleren|Een controlelijst voor waterdichte behuizing wordt aan het project gekoppeld.
GoPro uitleesprofiel|Een vast uitleesprofiel per actiecameramodel versnelt het innemen van de beelden.
Actiebeelden naar montage|Beelden van actiecamera's worden direct in het montageprogramma van de klant ingeladen.
Actiearchief|Actieopnames krijgen een vast archiefprofiel met bewaartermijn.
"""),
    ("AO", "Drone en luchtopnames", """
Vluchtgegevens koppelen|Opnametijd en vlieggegevens worden aan de clips gekoppeld voor verantwoording.
Beweging van de drone|Snelle dronebewegingen worden gemarkeerd voor stabilisatie in de montage.
Vluchtlogboek bewaren|Het logboek van elke vlucht wordt naast de opnames bewaard.
Meerdere batterijen|Opnames worden per batterijvlucht gescheiden voor overzicht.
Beelden van hoogte|Beelden van verschillende hoogtes worden als aparte groep gehouden.
Lensvervorming drone|De groothoekvervorming van droneobjectieven wordt voorbereid voor correctie in de montage.
Kleurcorrectie lucht|Luchtbeelden krijgen een eigen kleurbehandeling voor een heldere uitstraling.
Vluchtgebieden noteren|Het vlieggebied wordt bij de opnames vastgelegd voor latere verantwoording.
Toestemming vastleggen|Vergunningen en toestemmingen worden aan het project gekoppeld.
Snel hoogtepunt|Een kort luchtbeeld wordt direct na inname klaargezet voor aankondiging.
Stabiele overgangen|Luchtbeelden worden voorbereid op vloeiende overgangen met grondbeelden.
Beeldstabilisatie vooraf|Beelden uit de hand of met zijwind worden gemarkeerd voor stabilisatie.
Hoogte uit bestanden lezen|Hoogte en snelheid van de drone worden uit de bestanden gelezen en bij de clips vastgelegd.
Resolutie bewaken|De resolutie van luchtbeelden wordt bewaakt voor het montagedoel.
Drone lensgegevens|Gebruikte objectieven van de drone worden uit de bestanden gelezen en vastgelegd.
Windinvloed markeren|Clips met sterke windinvloed worden gemarkeerd voor hercontrole.
Drone uitleesprofiel|Een vast uitleesprofiel per dronemodel versnelt het innemen van de luchtbeelden.
Luchtbeelden naar montage|Luchtbeelden worden direct in het montageprogramma van de klant ingeladen.
Luchtarchief|Luchtbeelden krijgen een vast archiefprofiel met bewaartermijn.
Wisselwerking met de klant|De gewenste luchtbeelden worden vooraf met de klant afgestemd.
"""),
    ("AP", "360-graden en immersieve opnames", """
Beeldbol samenvoegen|Losse beelden van meerdere lenzen worden bij inname tot een beeldbol samengevoegd.
Naden verbergen|De naden tussen de lenzen worden beoordeeld en waar nodig verzacht.
Beeldstand van kijker|Een standaard kijkrichting wordt bij inname vastgelegd voor de montage.
Boven en onder|De boven- en onderkant van de beeldbol worden apart beoordeeld.
Geluid ruimtelijk|Ruimtelijk geluid wordt aan de beelden gekoppeld voor meeslepend effect.
Vertoning op bril|Een export voor een kijkbril wordt naast de gewone versie voorbereid.
Nabijheid van objecten|Objecten dichtbij de camera worden gemarkeerd voor afstandcorrectie.
Stabilisatie in de bol|Beweging van de camera wordt in de bol gestabiliseerd.
Statiefafdruk|De afdruk van het statief in de bol wordt gemarkeerd voor correctie.
Kleine schermversies|Van de bol worden korte uitsneden voor gewone schermen voorbereid.
Kleurcorrectie rondom|Kleur en belichting rondom de bol worden gelijkgetrokken.
Meelezen van kijker|Kijkrichtingen van proefkijkers worden vastgelegd voor verbetering.
Bolresolutie bewaken|De hoge resolutie van de beeldbol wordt bewaakt voor het beoogde vertoon.
Overgangen in de bol|Vloeiende overgangen tussen bolopnames worden voorbereid.
Meerdere standpunten|Verschillende standpunten in de ruimte worden aan een rondleiding gekoppeld.
Bolcamera uitleesprofiel|Een vast uitleesprofiel per bolcameramodel versnelt het innemen van de beelden.
Bolbeelden naar montage|Bolbeelden worden direct in het montageprogramma van de klant ingeladen.
Kleine bestandsversies|Lichtere versies worden naast de originelen gehouden voor snelle montage.
Bolarchief|Bolopnames krijgen een vast archiefprofiel met bewaartermijn.
Toegankelijkheid|Een gewone schermversie wordt voorbereid voor wie geen bril gebruikt.
"""),
    ("AQ", "Snelle overdracht en doorvoer", """
Snelle kaartuitlezing|Meerdere kaartlezers lezen gelijktijdig uit voor een korte totaaltijd.
Kopieren met controle|Bestanden worden gekopieerd met een directe controle op leesbaarheid.
Voorrang aan spoed|Bij haast wordt het spoedmateriaal met voorrang uitgelezen.
Achtergrond kopieren|Er wordt op de achtergrond gekopieerd terwijl de volgende taak al start.
Herstart na onderbreking|Een onderbroken overdracht wordt zonder verlies hervat.
Snelle proxy maken|Tijdens het kopieren worden al lichte versies voor de montage gemaakt.
Snelheid bewaken|De overdrachtssnelheid wordt bewaakt en bij terugval gemeld.
Meerdere doelen|Er wordt gelijktijdig naar meerdere schijven of locaties geschreven.
Vooraf scannen|Kaarten worden vooraf op fouten gescand voordat het kopieren begint.
Ruimte reserveren|De benodigde ruimte wordt vooraf gereserveerd om volraken te voorkomen.
Wachtrij|Taken komen in een wachtrij die automatisch wordt afgewerkt.
Netwerkversnelling|Tijdens overdracht worden meerdere verbindingen gebundeld voor snelheid.
Snelheid op afstand|Overdracht op afstand wordt versneld door slimme overdracht van alleen wijzigingen.
Tussenopslag|Een snelle tussenopslag verkort de tijd tot de montage.
Doorvoer met prioriteit|Bepaalde soorten bestanden krijgen voorrang bij drukke momenten.
Automatische naamgeving|Bestanden krijgen bij doorvoer direct de juiste naam.
Voortgang op afstand|De voortgang van de overdracht is op afstand te volgen.
Herstel van netwerkval|Bij netwerkval wordt de overdracht zonder handmatig werk hersteld.
Voorbereiden voor montage|Bestanden worden direct in de juiste mapstructuur voor de montage gezet.
Rapport van doorvoer|Een kort rapport toont wat is overgedragen en waar het staat.
"""),
    ("AR", "Beeldkwaliteit en validatie", """
Scherpe opname controleren|Bij inname wordt de scherpte van elke opname beoordeeld en gemarkeerd.
Belichting beoordelen|Over- en onderbelichte opnames worden direct gesignaleerd.
Ruis beoordelen|Storende ruis in donkere opnames wordt gemarkeerd voor behandeling.
Onbedoelde opnames|Lege of onbedoelde opnames worden herkend en apart gezet.
Beeldschokken|Beeldschokken of haperingen worden opgespoord en gemeld.
Kleurverloop|Onverwachte kleurverschuivingen worden gesignaleerd voor correctie.
Bruikbare lengte|Te korte of te lange opnames worden gemarkeerd voor beoordeling.
Geluid aanwezig|Opnames zonder bruikbaar geluid worden apart gezet.
Beeldstilstand|Vastgelopen of stilstaande beelden worden herkend en gemeld.
Consistentie tussen cameras|Belichting en kleur tussen cameras worden vergeleken voor eenduidigheid.
Witbalans controleren|Afwijkende witbalans wordt gesignaleerd voor correctie.
Bewegingsonscherpte|Onscherpte door te snelle beweging wordt gemarkeerd bij beoordeling.
Kwaliteitsrapport|Een kort rapport per opname toont de belangrijkste kwaliteitspunten.
Voorafkeuring|Beelden worden vooraf gekeurd voordat de montage begint.
Kleurenblind vriendelijk|Beelden worden beoordeeld op onderscheidbaarheid voor kleurenblinden.
Contrast bewaken|Te laag contrast wordt gesignaleerd voor verbetering.
Vreemde pixels|Vaste of dode pixels worden opgespoord en gemeld.
Controle na bewerking|Na de bewerking wordt de kwaliteit nogmaals gecontroleerd.
Drempel instellen|Vaste drempels bepalen vanaf welk kwaliteitsverlies een melding volgt.
Snelle herkeuring|Alleen verdachte opnames worden opnieuw beoordeeld voor tijdwinst.
"""),
    ("AS", "Metadata en mediabibliotheek", """
Vaste naamgeving|Bestanden krijgen bij inname automatisch een vaste, doorzoekbare naam.
Trefwoorden toevoegen|Veelgebruikte trefwoorden worden automatisch aan de opnames toegevoegd.
Soort opname labelen|Interview, sfeer, detail en omgeving worden als soort gelabeld.
Locatie in metadata|De opnamelocatie wordt standaard in de metadata vastgelegd.
Datum en tijd|Datum en tijd worden uit de bestanden gelezen en bewaard.
Aanwezigheid personen|Aanwezige personen worden aan de clips gekoppeld.
Doorzoekbare bibliotheek|Alle opnames komen in een doorzoekbare mediabibliotheek terecht.
Slim zoeken|Zoeken op meerdere kenmerken tegelijk versnelt het terugvinden.
Voorbeeldframes tonen|Van elke opname wordt een voorbeeldframe getoond voor snel herkennen.
Soortgelijke opnames vinden|Het systeem stelt vergelijkbare opnames voor als aanvulling.
Klant en project|De opdrachtgever en het project worden standaard aan de opname gekoppeld.
Koppeling met ander systeem|Metadata gaat automatisch mee naar het bedrijfssysteem.
Rechten toevoegen|De gebruiksrechten worden aan de metadata toegevoegd.
Versiebeheer|Versies van bewerkte beelden worden in de bibliotheek bijgehouden.
Dubbele opnames herkennen|Dubbele of sterk lijkende opnames worden herkend en gemarkeerd.
Vaste rubrieken|Een vaste set rubrieken houdt de metadata eenduidig.
Bulk aanpassen|Metadata van een hele groep opnames wordt in een keer aangepast.
Meenemen bij export|Metadata gaat mee in het bestand bij export en levering.
Vaste invoerlijsten|Vaste keuzelijsten voorkomen losse of fout gespelde invoer.
Bewaartermijn per rubriek|Per rubriek wordt bepaald hoe lang de metadata bewaard blijft.
"""),
    ("AT", "Ondertiteling en transcriptie", """
Automatisch uitschrijven|Gesproken tekst wordt automatisch uitgeschreven als basis voor ondertitels.
Sprekers scheiden|Verschillende sprekers worden in het transcript herkend en gescheiden.
Nauwkeurige timing|Ondertitels worden op de juiste momenten gezet met korte regels.
Namen corrigeren|Namen en vakbegrippen worden via een lijst automatisch gecorrigeerd.
Meerdere talen|Ondertitels in meerdere talen worden in een keer voorbereid.
Leesbaarheid bewaken|Regellengte en leestijd worden bewaakt voor goede leesbaarheid.
Vaste stijl|Lettertype, grootte en kleur van ondertitels worden vast ingesteld.
Ondertitels inleveren|Ondertitels worden in het gangbare leveringsformaat klaargezet.
Transcript als tekst|Het transcript wordt als leesbare tekst bij het materiaal geleverd.
Zoeken in transcript|In het transcript kan op trefwoord worden gezocht voor snelle selectie.
Tussentitels|Tussentitels voor hoofdstukken worden automatisch uit de tekst voorgesteld.
Controle na correctie|Na correctie wordt de ondertiteling nog eens nagelopen op fouten.
Geluid zonder tekst|Fragmenten zonder gesproken tekst worden als stil gemarkeerd.
Vertaling met context|De vertaling houdt rekening met de context van het onderwerp.
Speciale tekens|Lastige leestekens en symbolen worden correct weergegeven.
Ondertitels per scène|Ondertitels worden aan de juiste scène gekoppeld voor de montage.
Meegeleverd bij levering|Ondertitels worden automatisch met het eindproduct meegeleverd.
Oude transcripten|Van eerder materiaal worden transcripten toegevoegd aan de bibliotheek.
Toegankelijkheid voor doven|Geluidssignalen worden als tekst weer gegeven voor dove kijkers.
Ondertitels direct bijwerken|Een gewijzigde scene krijgt direct bijgewerkte ondertitels zonder handmatig werk.
"""),
    ("AU", "Kleur en audio in de workflow", """
Kleurprofiel koppelen|Bij inname wordt het juiste kleurprofiel automatisch aan de opnames gekoppeld.
Referentiebeelden|Referentiebeelden van de set worden naast de opnames gehouden voor kleur.
Witbalansvoorstel|Op basis van de opnames wordt een witbalanscorrectie voorgesteld.
Kleur tussen cameras|Kleur tussen cameras wordt gelijkgetrokken voor een eenduidig beeld.
Log naar gewoon|Log-opnames worden met vaste instellingen naar gewoon beeld omgezet.
Kleurlijst per klant|Per klant wordt een vaste kleurlijst bewaard voor herkenbare uitstraling.
Geluidssterkte gelijkzetten|Het geluidsniveau van alle opnames wordt gelijkgetrokken voor een rustige kijkervaring.
Achtergrondruis verminderen|Storende achtergrondruis wordt bij inname al verminderd.
Meerdere geluidssporen|Meerdere geluidssporen worden gescheiden en aan de scenes gekoppeld.
Synchronisatie geluid|Extern geluid wordt op tijdcode aan het beeld gesynchroniseerd.
Sfeergeluid bewaren|Losse sfeergeluiden worden in een aparte map bewaard voor de montage.
Geluid en kleurtest|Een korte test van kleur en geluid wordt aan het begin van de dag vastgelegd.
Muziekrechten bewaken|Bij het koppelen van muziek wordt de rechtenstatus bewaakt.
Dialoogniveau|Het niveau van dialoog wordt apart bewaakt voor verstaanbaarheid.
Eindmix voorbereiden|Een voorbereiding voor de eindmix wordt naast het beeld klaargezet.
Kleurcorrectie vooraf|Een eerste kleurcorrectie wordt op lichte versies toegepast voor overzicht.
Koppeling met kleurprogramma|Beelden worden direct naar het kleurprogramma van de klant gestuurd.
Koppeling met audioprogramma|Geluid wordt direct naar het audioprogramma van de klant gestuurd.
Vaste voorinstellingen|Vaste voorinstellingen versnellen kleur en geluid bij terugkerende opdrachten.
Controle voor levering|Voor levering worden kleur en geluid nog eens gecontroleerd.
"""),
    ("AV", "Bediening en detailfuncties", """
Sneltoetsen|Veelgebruikte handelingen krijgen sneltoetsen voor vlot werken.
Donkere bediening|Een rustige donkere bediening verkleint vermoeide ogen bij lange sessies.
Voortgang in stappen|Elke stap toont de voortgang zodat de gebruiker weet waar het staat.
Herstart veilig|Na een storing gaat het programma verder waar het gebleven was.
Vooraf gekozen voorkeuren|Veelgebruikte instellingen worden als voorkeur bewaard.
Werkbalk aanpasbaar|De knoppen in de werkbalk zijn naar eigen inzicht te ordenen.
Taal instellen|De bediening is volledig in het Nederlands in te stellen.
Grote letters|Grote letters en duidelijke knoppen helpen bij snel werken op de set.
Waarschuwing bij ruimte|Bij weinig ruimte wordt ruim op tijd een waarschuwing getoond.
Onklaar maken ongedaan|Een verkeerde keuze is zonder verlies ongedaan te maken.
Werk in stappen|Grote taken worden in overzichtelijke stappen verdeeld.
Automatisch opslaan|Werk wordt automatisch bewaard zodat niets verloren gaat.
Snel zoeken|Met een zoekveld is direct bij de juiste opname of taak.
Overzicht van taken|Alle lopende en wachtende taken zijn in een oogopslag te zien.
Melding zonder geluid|Meldingen kunnen stil gebeuren tijdens opnames.
Koppeling met agenda|Inname en montage zijn aan de agenda te koppelen.
Werkbestanden scheiden|Werkbestanden worden netjes gescheiden van eindproducten.
Nazorg bij fouten|Bij een fout toont het programma direct een bruikbare vervolgstap.
Controle voor afsluiten|Bij afsluiten wordt gecontroleerd of alles is overgedragen.
Vaste beginstaat|Het programma begint elke keer in dezelfde, voorspelbare staat.
"""),
    ("AW", "Opdrachtgevers en brancheprofielen", """
Vast profiel per klant|Per opdrachtgever worden vaste instellingen en mappen bewaard.
Brancheprofiel|Per branche wordt een passend werkprofiel bewaard voor terugkerende opdrachten.
Vaste leveringsafspraken|Per klant worden de leveringsafspraken als profiel vastgelegd.
Overleg door werk|Opdrachtgevers hebben een eigen overlegafspraak voor spoed en doorvoer.
Branche-eisen bewaken|Eisen uit de branche worden bewaakt bij levering.
Planning per klant|De gebruikelijke doorlooptijd per klant is vooraf bekend.
Vaste contactpersonen|De juiste contactpersoon per klant wordt direct getoond.
Koppeling met klantsysteem|Leveranties worden aan het systeem van de opdrachtgever gekoppeld.
Afgesproken veiligheid|De afgesproken veiligheid per klant wordt automatisch toegepast.
Rapport voor de klant|Een kort rapport toont de stand van zaken aan de klant.
Meerdere projecten per klant|Projecten van dezelfde klant blijven netjes gescheiden.
Vaste huistijl|De huisstijl van de klant wordt aan het project gekoppeld.
Vaste mappenstructuur|De mappenstructuur per klant staat van tevoren vast.
Toegang per rol|Wie namens de klant toegang krijgt is per rol geregeld.
Overdracht bij wissel|Bij wissel van medewerker blijft het profiel van de klant behouden.
Vaste tarieven|Vaste tarieven en leveringsafspraken worden aan het profiel gekoppeld.
Overzicht per klant|Een overzicht toont alle lopende zaken per opdrachtgever.
Feedback verwerken|Feedback van de klant wordt aan de betreffende levering gekoppeld.
Bewaartermijn per klant|Per klant wordt de bewaartermijn vastgelegd en automatisch bewaakt.
Snelle herstart|Een terugkerende klant start met een paar klikken een nieuw project.
"""),
    ("AX", "Remote en mobiele workflow", """
Overdracht op afstand|Materiaal wordt veilig van een afgelegen locatie naar de basis verstuurd.
Doorvoer met lichte bestanden|Alleen lichte versies worden onderweg verstuurd om tijd te sparen.
Hervatten bij storing|Een onderbroken overdracht op afstand wordt zonder verlies hervat.
Werk zonder verbinding|Op locatie wordt gewerkt ook als er geen verbinding is.
Nabijheid van vaste stroom|Opslag en overdracht worden voorbereid op wisselende stroom op locatie.
Beveiligde verbinding|Materiaal gaat via een beveiligde verbinding met vaste sleutels.
Voortgang vanaf de set|De voortgang van het werk op locatie is thuis te volgen via een rustig overzicht.
Montage op afstand|Een eerste montage kan vanuit een andere locatie worden bekeken.
Meerdere locaties|Materiaal uit verschillende locaties komt in een gezamenlijk project.
Mobiele controle|Op een telefoon of tablet wordt het werk op locatie gecontroleerd.
Lichte voorvertoning|Op een klein scherm is een lichte voorvertoning van de opnames te zien.
Vaste standaardmappen|Op locatie wordt in vaste mappen gewerkt voor orde en herkenbaarheid.
Wisselende verbinding|Bij wisselende verbinding worden bestanden slim verstuurd.
Klank en beeld testen|Voor vertrek wordt verbinding en apparatuur op locatie getest.
Veilig op afstand|Materiaal op afstand wordt versleuteld bewaard tot het is binnengehaald.
Snelle hulp op afstand|Hulp op afstand wordt bij problemen direct geboden.
Terugkoppeling naar basis|Korte terugkoppelingen gaan automatisch naar de basis.
Vaste overdrachtstijden|Op afgesproken tijden wordt automatisch overgedragen.
Voorbereiding van een reis|Een reis wordt vooraf voorbereid met alle nodige instellingen.
Controle na binnenkomst|Na binnenkomst wordt gecontroleerd of alles compleet is aangekomen.
"""),
    ("AZ", "Levering en verpakking van eindproducten", """
Vast leveringsprofiel|Per klant of kanaal wordt een vast leveringsprofiel bewaard.
Meerdere formaten tegelijk|De gewenste formaten worden in een keer tegelijk aangemaakt.
Ondertitels meeleveren|Ondertitels worden als los bestand met de levering meegegeven.
Huisstijl op de levering|Het beeldmerk en de huisstijl worden automatisch aan het eindproduct toegevoegd.
Juiste bestandsnaam|Het eindproduct krijgt direct de afgesproken naam.
Vaste map bij levering|De levering komt in de afgesproken map met vaste structuur.
Controle voor verzending|Voor verzending wordt het eindproduct automatisch gecontroleerd.
Groot en licht bestand|Naast het volledige bestand wordt een lichte versie geleverd.
Levering met beschrijving|Een korte beschrijving van de levering gaat automatisch mee.
Bevestiging van ontvangst|Na levering volgt een bevestiging van ontvangst.
Vaste links|De klant ontvangt een vaste, beveiligde link naar de levering.
Bewaartermijn van levering|De levering blijft een vaste tijd beschikbaar en verdwijnt daarna.
Meerdere leveringen|Deelopleveringen worden bijgehouden tot de volledige levering compleet is.
Aangepaste versie|Een aangepaste versie voor een specifiek kanaal wordt apart geleverd.
Archief van leveringen|Alle leveringen worden in een archief bijgehouden.
Herlevering|Een eerdere levering wordt met een paar klikken opnieuw geleverd.
Veilige overdracht|Levering gebeurt via een beveiligde verbinding met toegangscontrole.
Controle op volledigheid|Bij levering wordt gecontroleerd of alle afgesproken stukken aanwezig zijn.
Proefversie eerst|Een proefversie wordt ter goedkeuring geleverd voor de definitieve levering.
Afronding van het project|Na levering wordt het project netjes afgerond en gearchiveerd.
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
    ("AA", "Ceremonie-hoeken uitlijnen", "Meerdere camerastanden op tijdcode scheelt de montage een halve dag."),
    ("AQ", "Snelle kaartuitlezing", "Wachten op een volle kaart is op de set de grootste tijdvreter."),
    ("AQ", "Kopieren met controle", "Een leesfout wil je meteen weten, niet pas in de montage."),
    ("AR", "Kwaliteitsrapport", "In een overzicht zien wat bruikbaar is en wat niet."),
    ("AJ", "Sony-profielen herkennen", "Sony-materiaal komt het meest binnen; hier win je direct tijd."),
    ("AT", "Automatisch uitschrijven", "Ondertitels zijn steeds vaker direct onderdeel van de opdracht."),
    ("AF", "Verticale uitsnede maken", "Verticale versies voor social zijn bijna altijd nodig."),
    ("AS", "Trefwoorden toevoegen", "Goede trefwoorden maken materiaal later vindbaar zonder zoeken."),
    ("AW", "Vast profiel per klant", "Vaste klantafspraken in de software schelen handwerk per klus."),
    ("AZ", "Vast leveringsprofiel", "Een vaste afleverstructuur voorkomt gedoe bij de klant."),
]


def nummers_per_naam() -> dict[str, int]:
    index: dict[str, int] = {}
    nummer = START - 1
    for _letter, _titel, items in groepen():
        for naam, _uitleg in items:
            nummer += 1
            if naam in index:
                raise SystemExit(f"Dubbele optienaam: {naam}")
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
    einde = START + totaal - 1
    delen = []
    nummer = START - 1
    for letter, titel, items in groepen_lijst:
        rijen = []
        for naam, uitleg in items:
            nummer += 1
            rijen.append(f'<li><div class="nr">{nummer}</div><div><b>{naam}</b> — <span>{uitleg}</span></div></li>')
        eerste = nummer - len(items) + 1
        delen.append(f'<h2><span class="letter">{letter}</span>{titel} <small>({eerste}–{nummer})</small></h2>'
                     f'<ol class="opties">{"".join(rijen)}</ol>')
    return f"""<!doctype html><html lang="nl"><head><meta charset="utf-8">
<title>Werdens Media — Media Ingest | Optieboek 501 tot en met 1000</title><style>{CSS}</style></head><body>
<section class="cover"><img src="werdens-media-logo.png">
<div class="pill">WERDENS MEDIA · MEDIA INGEST</div>
<h1>Optieboek<br><span>vijfhonderd nieuwe opties</span></h1>
<p>Nieuwe opties 501 tot en met 1000, in vijfentwintig groepen die nog niet in de eerdere boeken zaten: per soort opdracht, per camerasysteem, per soort klant en tot in de bediening.</p>
<div class="bar"></div>
<p class="small">{totaal} opties in {len(groepen_lijst)} groepen ({START} tot en met {einde}), alles in het Nederlands beschreven en per groep gesorteerd.</p>
<div class="foot">Eigen software voor Werdens Media · 15 december 2026</div></section>
<header><img src="werdens-media-logo.png"><div><b>WERDENS MEDIA</b><small>MEDIA INGEST · OPTIEBOEK 501–1000</small></div></header>
<div class="notice"><b>Lees dit eerst.</b> Dit is het vierde optieboek en het nummert door op het derde: de nummers lopen van {START} tot en met {einde}. De eerste negen groepen (AA tot en met AI) gaan over soorten opdrachten, de groepen AJ tot en met AP over camerasystemen, de groepen AQ tot en met AU over kwaliteit en snelheid van de overdracht, en AV tot en met AZ over bediening, klantafspraken, werken op afstand en aflevering. Eerdere boeken blijven geldig: een nummer onder 501 hoort bij een van die drie boeken, een nummer vanaf {START} bij dit boek.<br><br>Dit is een catalogus om uit te kiezen, geen takenlijst: één optie per keer goed bouwen is meer waard dan tien half af. Er zit bewust geen functie in die het materiaal zelf in gevaar brengt — de bronkaart formatteren vanuit deze software, of de enige SSD-kopie automatisch opruimen. De tweede kopie is je vangnet.</div>
{"".join(delen)}
<h2><span class="letter">✓</span>Als je maar tien dingen doet</h2>
<table><tr><th>Volgorde</th><th>Optie</th><th>Waarom</th></tr>
{top10_tabel()}
</table>
<footer>Werdens Media · Optieboek 501–1000 bij Media Ingest · Dit document hoort bij de eigen pilotsoftware en is geen Gravity Media-product.</footer>
</body></html>"""


def main() -> int:
    groepen_lijst = groepen()
    totaal = sum(len(items) for _, _, items in groepen_lijst)
    if totaal != 500:
        raise SystemExit(f"Verwacht 500 opties, gevonden {totaal}")
    nummers_per_naam()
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
                      "bytes": len(data), "opties": totaal, "groepen": len(groepen_lijst),
                      "eerste": START, "laatste": START + totaal - 1}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
