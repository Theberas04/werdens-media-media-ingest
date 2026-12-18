#!/usr/bin/env python3
"""Bouwt het zevende optieboek (HTML + A4-PDF): duizend opties over het werk na de inname.

Het zevende boek gaat over wat er na het innemen komt en over het bedrijf eromheen: kunstmatige
intelligentie en beeldherkenning bij de inname, spraak, ondertiteling en slim zoeken, multicamera en
virtuele productie, live, audio-post, effecten, archief op band en langetermijnopslag, koppelingen
met bestaande systemen, het klantportaal en de reviewrondes, marketing en sociale formaten, soorten
producties van trouwerij tot serie, verhuur en onderhoud van apparatuur, energie en certificering,
verzekering, contracten, facturatie en uren, planning, veiligheid en reizen, meerdere vestigingen en
onderaannemers, koppelingen met agenda en mail, automatisering, meldingen, stuurinformatie, zoeken en
versiebeheer, hergebruik, kwaliteitscontrole en het opvangen van fouten. De nummering loopt door op
het zesde boek: dit boek begint bij 3001 en eindigt bij 4000, in vijftig groepen van twintig (de
letters EW tot en met GT). De opties staan per groep als regels "naam|uitleg". Opmaak en PDF-printer
komen uit tools/make_opties_pdf.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "/home/hermes/tools")

from make_opties_pdf import CSS, print_pdf  # noqa: E402

HTML_PATH = ROOT / "docs" / "opties-3001-4000.html"
PDF_PATH = ROOT / "docs" / "opties-3001-4000.pdf"
PER_GROEP = 20
START = 3001

RUWE_GROEPEN: list[tuple[str, str, str]] = [
    ("EW", "Kunstmatige intelligentie bij de inname", """
Beste beelden voorstellen|Wijs na de inname de scherpste en best belichte opnames per scène aan, zodat de monteur niet door alles heen hoeft.
Onscherpe opnames markeren|AI herkent bewogen en onscherpe shots direct bij inname en zet ze apart zodat alleen bruikbaar beeld overblijft.
Belichtingsfouten opsporen|Signaleert over- en onderbelichte clips met een seintje per scène zodat de monteur geen tijd verliest aan onbruikbaar materiaal.
Innameverslag met AI|AI vat samen wat er per kaart is binnengekomen in gewone taal, zodat de redactie meteen weet wat er is gedraaid.
Samenvatting per draaidag|Maakt na inname een korte samenvatting van de dag met de belangrijkste scènes en opvallendheden erin.
AI-keuring van de kaart|Laat AI de kaart beoordelen op bruikbaarheid voordat er wordt gekopieerd, met een advies per bestand.
Zwarte beelden overslaan|Herkent volledig zwarte of lege opnames bij inname en houdt ze buiten de selectie.
Camerabeweging herkennen|Onderscheidt statische shots van panning en handheld zodat de monteur op beweging kan filteren.
Beste take kiezen|Vergelijkt meerdere takes van dezelfde scène en stelt automatisch de beste voor.
Gezichtsherkenning bij inname|Groepeert opnames per persoon die in beeld is, zodat je alle shots van iemand bij elkaar hebt.
Aantal personen tellen|Telt hoeveel mensen in een shot voorkomen en maakt daar een bruikbaar kenmerk van.
Innamekwaliteit voorspellen|Geeft per clip een score voor bruikbaarheid, gebaseerd op scherpte, belichting en stabiliteit.
Afgekeurde opnames verklaren|Vertelt in gewone taal waarom een clip is afgekeurd, zodat de cameraploeg ervan leert.
AI-advies per levering|Adviseert welke opnames het beste passen bij de gevraagde levering van de klant.
Interviewkandidaat herkennen|Herkent bij inname welke clips bruikbare interviewfragmenten bevatten.
Lege kaartruimte benutten|Waarschuwt bij inname dat de kaart bijna vol is, nog voordat de camera stopt.
Innamefouten voorspellen|AI merkt patronen op die op een vastlopende camera of volle kaart wijzen en meldt dat vroegtijdig.
Eerste selectie automatisch|Stelt na inname een eerste selectie samen van de beste shots per scène.
Shotgrootte herkennen|Herkent close-up, medium en totaalshot en labelt ze zodat de monteur op kadergrootte kan kiezen.
Afwijkende opnames uitlichten|Markeert shots die afwijken van de rest van de reeks, bijvoorbeeld een verkeerde instelling.
"""),
    ("EX", "Beeldherkenning en scène-indeling", """
Scènes automatisch splitsen|Verdeelt een lang bestand in losse scènes op basis van beeldverandering, zodat de montage direct kan beginnen.
Shotgrenzen markeren|Zet markers op elke shotovergang zodat de monteur precies ziet waar knippen mogelijk is.
Locatie herkennen|Herkent aan het beeld waar is gedraaid en groepeert opnames per locatie.
Binnen en buiten scheiden|Onderscheidt binnen- van buitenopnames zodat je snel kunt filteren op setting.
Objecten in beeld benoemen|Benoemt herkenbare objecten zoals auto, boot of meubel zodat erop te zoeken valt.
Tekst in beeld lezen|Leest tekst die in beeld komt, zoals borden en logo's, en maakt die doorzoekbaar.
Logoherkenning in beeld|Herkent merklogo's in het beeld zodat sponsor- of merkmateriaal terug te vinden is.
Kleding herkennen|Herkent kledingstijlen en kleuren zodat shots op uiterlijk te groeperen zijn.
Dag en nacht onderscheiden|Deelt opnames in naar dag, schemer en nacht op basis van het licht in het beeld.
Weersomstandigheden herkennen|Herkent regen, sneeuw en zon in het beeld zodat je op weertype kunt selecteren.
Scène-indeling per verhaal|Groepeert scènes tot logische verhaallijnen zodat de montage sneller op gang komt.
Overgangen detecteren|Vindt fades en dissolves in het materiaal en markeert die als overgangen.
Herhalende scènes vinden|Sporen shots op die sterk op elkaar lijken zodat je geen dubbele opnames monteert.
Beeldverhouding herkennen|Detecteert per clip de gebruikte beeldverhouding zodat mixen in de montage opvalt.
Kleurtoon per scène|Bepaalt de gemiddelde kleurtoon per scène zodat kleurcorrectie per scène kan worden voorbereid.
Groene schermen vinden|Herkent clips met een chromakey-achtergrond zodat die apart kunnen worden verwerkt.
Emotie in gezichten|Leest de overheersende gezichtsuitdrukking per shot zodat je op sfeer kunt selecteren.
Bewegingsintensiteit meten|Geeft per shot aan hoeveel beweging erin zit zodat rustige en drukke shots te scheiden zijn.
Vage shots uitsluiten|Herkent onscherpte en bewegingsonscherpte en zet die clips buiten de voorselectie.
Scènekaart genereren|Maakt een visueel overzicht van alle scènes met een miniatuur per scène.
"""),
    ("EY", "Spraak en transcriptie", """
Automatisch transcriberen|Zet gesproken tekst om in een uitgeschreven bestand direct na inname.
Tijdcode bij elk woord|Koppelt elke uitgeschreven regel aan de tijdcode zodat je er direct naartoe kunt springen.
Spreker per regel|Herkent wie wat zegt en zet bij elke regel de spreker, zodat gesprekken leesbaar worden.
Interview uittypen|Werkt een interview volledig uit met vragen en antwoorden op de juiste plek.
Transcriptie per clip|Maakt per clip een losse uitgeschreven tekst naast het beeldbestand.
Zoeken in gesproken tekst|Maakt alle gesproken woorden doorzoekbaar zodat je een uitspraak terugvindt zonder te luisteren.
Steekwoorden markeren|Haalt de belangrijkste begrippen uit een gesprek en zet ze als trefwoorden bovenaan.
Vraag en antwoord splitsen|Deelt een interview op in vraag en antwoord zodat het als gesprek te lezen is.
Meertalige spraak herkennen|Herkent automatisch in welke taal er wordt gesproken per fragment.
Namen correct spellen|Vult bekende namen en termen aan met een eigen woordenlijst zodat transcripties kloppen.
Tijdlijn met tekst|Toont de uitgeschreven tekst op de tijdlijn zodat tekst en beeld samen te lezen zijn.
Audio naar notities|Zet een ingesproken notitie om in leesbare tekst bij de betreffende clip.
Verslag uit draadgesprek|Maakt van gesproken productieoverleg een beknopt verslag.
Transcriptie exporteren|Levert de uitgeschreven tekst als los bestand mee bij de clip.
Trefwoorden voor archief|Gebruikt de transcriptie om clips automatisch van trefwoorden te voorzien.
Citaat terugvinden|Zoekt een gezochte uitspraak op in alle transcripties van een productie.
Onduidelijke spraak melden|Markeert fragmenten waar de spraak te onduidelijk is om goed uit te schrijven.
Dialect herkennen|Geeft aan dat er in dialect wordt gesproken zodat de transcriptie kan worden nagelopen.
Spraak scheiden van muziek|Onderscheidt gesproken woord van muziek in de audio zodat alleen het gesprek wordt uitgeschreven.
Live transcriptie bij opname|Toont tijdens het draaien al een meelopende tekst zodat de ploeg kan controleren wat er gezegd wordt.
"""),
    ("EZ", "Ondertiteling en vertaling", """
Ondertitels automatisch maken|Genereert ondertitels uit de gesproken tekst en zet ze op de juiste tijdcode.
Vertaling naar vaste talen|Vertaalt ondertitels naar de talen die de klant standaard vraagt.
Ondertitels inkorten|Kort te lange regels in tot leesbare ondertitels die het beeld niet volzetten.
Twee talen onder elkaar|Toont twee talen tegelijk in de ondertitel zodat meertalige uitzendingen mogelijk zijn.
Ondertitels als los bestand|Levert de ondertitels als apart bestand mee naast de video.
Tijdcode verschuiven|Laat je de ondertitels met een handeling gelijkzetten met een andere versie van het beeld.
Opgemaakte ondertitels|Zet namen en nadruk schuin of vet zoals in de uitzendstandaard.
Vertaalgeheugen gebruiken|Hergebruikt eerder goedgekeurde vertalingen zodat vaste termen steeds hetzelfde blijven.
Termenlijst per klant|Houdt per klant een lijst met vaste vertalingen bij zodat namen en termen kloppen.
Ondertitels controleren|Laat een tweede doorloop de ondertitels nalezen op tijd en leesbaarheid.
Vertaalkosten beperken|Vertaalt eerst naar een basisversie zodat de vertaler alleen nog hoeft na te lopen.
Ondertiteling per doelgroep|Maakt een eenvoudige taalversie voor kinderen of ander publiek.
Voorlezen van ondertitels|Leest de ondertitels in als gesproken tekst voor versies zonder ondertitel.
Automatische nasynchronisatie|Vervangt de gesproken tekst door een vertaalde stem op dezelfde timing.
Vertaling van schermtekst|Vertaalt ook de tekst die in het beeld zelf voorkomt.
Ondertitels in branden|Zet de ondertitels vast in het beeld voor leveringen zonder losse bestanden.
Tijdstempel voor archivering|Bewaart per ondertitel de tijdcode zodat latere aanpassingen eenvoudig zijn.
Spellingcontrole ondertitels|Controleert de ondertitels op spelfouten voordat ze de deur uit gaan.
Klantversie van ondertitels|Maakt een versie met alleen de ondertitels die de klant wenst.
Vertaalde titelkaarten|Vertaalt ook de titel en aftiteling mee in dezelfde stijl.
"""),
    ("FA", "Slim zoeken in het materiaal", """
Zoeken op gesproken woord|Vindt clips door te zoeken op wat er gezegd wordt, zonder te hoeven afspelen.
Zoeken op wat je ziet|Zoekt in het materiaal op herkenbare objecten en personen in het beeld.
Zoeken op locatie|Vindt al het materiaal dat op een bepaalde plek is gedraaid.
Zoeken op datum|Haalt al het materiaal van een bepaalde draaidag of periode tevoorschijn.
Zoeken op tijdcode|Springt direct naar een ingevoerde tijdcode binnen een clip of productie.
Zoeken op cameranummer|Toont alle clips van een bepaalde camera uit een multicamera-opname.
Zoeken op klant|Bundelt al het materiaal dat voor een bepaalde klant is gedraaid.
Zoeken op onderwerp|Vindt clips op thema door trefwoorden uit transcriptie en tags te combineren.
Zoeken op shotgrootte|Selecteert shots op kadergrootte zodat je snel close-ups of totaalshots vindt.
Zoeken op sfeer|Vindt rustige of juist drukke shots op basis van beweging en geluid.
Zoeken op taal|Filtert materiaal op de taal die erin gesproken wordt.
Zoeken op personen|Vindt alle shots waarin een bepaalde persoon voorkomt.
Zoeken op weer|Haalt alle opnames van een bepaald weertype bij elkaar.
Slimme zoekbalk|Begrijpt een gewone zin als zoekvraag en vertaalt die naar de juiste selectie.
Zoekresultaat als selectie|Zet een zoekresultaat om in een montageselectie met een klik.
Zoeken in het archief|Doorzoekt ook ouder materiaal op dezelfde manier als nieuwe inname.
Zoeken op kleur|Vindt shots met een overheersende kleur voor een specifieke sfeer.
Recente zoekopdrachten|Bewaart eerdere zoekopdrachten zodat dezelfde selectie snel terug is.
Zoeken op duur|Selecteert clips binnen een gewenste lengte zodat je direct bruikbare fragmenten hebt.
Zoekvraag delen|Deelt een zoekopdracht met een collega zodat die dezelfde selectie ziet.
"""),
    ("FB", "Automatisch taggen en metadata verrijken", """
Automatische trefwoorden|Voorziet elke clip van trefwoorden op basis van beeld, geluid en tekst.
Metadata aanvullen|Vult ontbrekende velden zoals datum, camera en locatie automatisch aan.
Persoonsnamen toevoegen|Zet herkende personen als metadata bij de clip zodat ze terug te vinden zijn.
Locatienaam koppelen|Koppelt de opname aan de juiste plaatsnaam in de metadata.
Onderwerptags genereren|Kent elk fragment een onderwerptag toe zodat het archief overzichtelijk blijft.
Trefwoorden uit transcript|Haalt trefwoorden uit de uitgeschreven tekst en zet ze in de metadata.
Vaste taxonomie gebruiken|Gebruikt een vaste lijst met begrippen zodat tags consistent blijven.
Dubbel getagde clips opsporen|Vindt clips met tegenstrijdige of dubbele tags zodat de metadata klopt.
Metadata overnemen uit kaart|Leest de gegevens die de camera meeschrijft en neemt ze over in het systeem.
Tags goedkeuren|Laat een medewerker voorgestelde tags in een keer goedkeuren of aanpassen.
Seizoensgebonden tags|Kent tags toe op basis van seizoen en feestdagen in het materiaal.
Merknamen herkennen als tag|Zet herkende merken als tag bij de clip voor sponsoroverzichten.
Samenvatting als metadata|Voegt een korte beschrijving van de clip toe als leesbare metadata.
Metadata in meerdere talen|Schrijft trefwoorden in meerdere talen weg zodat het archief internationaal te doorzoeken is.
Verrijking bij import|Verrijkt de metadata meteen bij het inlezen van de kaart.
Verbanden tussen clips|Legt vast welke clips bij dezelfde scène of hetzelfde onderwerp horen.
Ontbrekende metadata melden|Waarschuwt wanneer essentiële gegevens bij een clip ontbreken.
Metadata terugschrijven naar bestand|Schrijft de verrijkte gegevens terug in het bestand zelf.
Trefwoorden voorstellen|Doet suggesties voor trefwoorden die de redactie zelf kan overnemen.
Metadatakwaliteit meten|Geeft per collectie aan hoe compleet en betrouwbaar de metadata is.
"""),
    ("FC", "Multicamera en synchronisatie", """
Cameras koppelen op tijdcode|Voegt beelden van meerdere camera's samen op basis van dezelfde tijdcode.
Synchroniseren op klap|Lijnt camera's en audiosporen uit op de klap van het filmbord.
Hoeken naast elkaar|Toont alle camerahoeken naast elkaar zodat de regisseur kan kiezen.
Hoek wisselen tijdens afspelen|Laat tijdens het afspelen wisselen tussen camerahoeken voor een snelle montage.
Audio en beeld gelijkzetten|Zet losse audio-opnames exact gelijk met het beeld.
Cameranamen toekennen|Geeft elke camera in een opname een duidelijke naam in het overzicht.
Tijdverschil corrigeren|Corrigeert kleine afwijkingen in tijdcode tussen camera's automatisch.
Multicamera exporteren|Levert de gesynchroniseerde opname als een bestand met alle hoeken erin.
Sync controleren|Toont per camera of de synchronisatie klopt voordat de montage begint.
Ontbrekende hoek melden|Waarschuwt wanneer een van de camera's in een opname ontbreekt.
Referentieklank gebruiken|Gebruikt een vast referentiesignaal om alle opnames op uit te lijnen.
Hoeken voor de regie|Stelt de beste hoek per moment voor zodat de regie sneller kiest.
Multicamera in het archief|Bewaart de gesynchroniseerde opname zodat alle hoeken later terug te vinden zijn.
Tijdcode herstellen|Herstelt ontbrekende of foutieve tijdcode zodat de sync alsnog lukt.
Meerdere draaidagen koppelen|Lijnt materiaal van verschillende draaidagen op dezelfde tijdlijn uit.
Klap herkennen|Detecteert de klap in beeld en geluid automatisch om te synchroniseren.
Sync-verslag per productie|Maakt een overzicht van welke camera's per opname zijn gesynchroniseerd.
Hoeken wisselen op tijdcode|Laat op een opgegeven tijdcode automatisch van hoek wisselen.
Losse audiosporen samenvoegen|Voegt meerdere microfoonsporen samen tot een gesynchroniseerd spoor.
Multicamera voor live|Houdt de hoeken gesynchroniseerd door naar een live-regie te sturen.
"""),
    ("FD", "Virtuele productie en LED-wanden", """
Trackingbestanden bewaren|Bewaart de camerabeweging als bestand zodat de nabewerking de virtuele achtergrond kan volgen.
Groenwerk bewaren|Bewaart de onbewerkte chromakey-opname naast de afgewerkte versie voor de nabewerking.
Achtergrond koppelen aan opname|Legt vast welke virtuele achtergrond bij welke opname hoort.
LED-wand kalibreren|Zet de kleur en helderheid van de wand gelijk met de camera voor een kloppend beeld.
Scènebestand bewaren|Bewaart de opbouw van de virtuele scène zodat een opname later te herhalen is.
Camerabeweging doorgeven|Geeft de beweging van de camera door aan de computer die de achtergrond tekent.
Maskers voor de nabewerking|Bewaart de maskers van het groene scherm voor fijnere nabewerking.
Referentieopname van de wand|Legt een referentiebeeld van de wand vast voor kleurcorrectie later.
Virtuele camera-opstelling|Bewaart de virtuele camerastand zodat dezelfde hoek later opnieuw te maken is.
Plattegrond van de studio|Toont de opstelling van camera's en wand in een overzicht.
Groen en virtueel vergelijken|Zet de opname met groen naast de virtuele versie om verschillen te zien.
Tijdcode van wand en camera|Houdt de tijdcode van de wand en de camera gelijk voor een vloeiende combinatie.
Lensgegevens vastleggen|Bewaart de gebruikte lens en brandpuntsafstand bij de virtuele opname.
Bibliotheek van achtergronden|Houdt een verzameling virtuele achtergronden bij elkaar voor hergebruik.
Verlichting vastleggen|Legt de belichtingsopstelling vast zodat een virtuele scène reproduceerbaar is.
Groenwerk per take|Koppelt elk groenwerk aan de juiste take zodat niets door elkaar loopt.
Virtuele scène terugvinden|Vindt een eerder gebruikte virtuele scène terug via het archief.
Compositie vooraf bekijken|Toont de gecombineerde opname al tijdens het draaien zodat de regie ziet wat het wordt.
Tracking controleren|Controleert of de tracking van de camera goed genoeg is voor de nabewerking.
Wandopname archiveren|Bewaart de ruwe wandopname zodat de nabewerking opnieuw kan beginnen.
"""),
    ("FE", "360 graden en VR", """
360-beeld rechtzetten|Zet het bolvormige 360-beeld om naar een plat beeld zodat het in de montage past.
Kijkrichting kiezen|Kiest een vaste kijkrichting uit een 360-opname voor een gewone levering.
360-kaart innemen|Leest 360- en VR-materiaal in met de juiste koppeling van de lenzen.
Naden tussen lenzen wegwerken|Verbergt de overgangen tussen de lenzen van een 360-camera.
Voorvertoning in de bril|Laat de opname direct in een VR-bril bekijken zodat de ploeg meekijkt.
Kijkrichting volgen|Legt vast waar de kijker tijdens het kijken naartoe keek.
Naar platte video omzetten|Maakt van een 360-opname een gewone video met de belangrijkste kijkrichting.
Stereoscopie koppelen|Houdt het linker- en rechterbeeld van een 3D-opname netjes bij elkaar.
Rondleiding in 360|Maakt van een 360-opname een rondleiding waarin de kijker zelf rondkijkt.
Hotspots plaatsen|Zet klikbare punten in een 360-beeld zodat de kijker naar informatie kan springen.
Stabilisatie van 360|Stiliseert de schommelingen van een 360-opname voor een rustig beeld.
Scènes splitsen in 360|Deelt een lange 360-opname op in scènes zodat de montage overzichtelijk blijft.
Kijkhoek voor de klant|Levert dezelfde 360-opname met verschillende gekozen kijkrichtingen.
Beeldkwaliteit per lens|Controleert de scherpte van elke lens apart zodat een zwakke lens opvalt.
360 in het archief|Bewaart 360-materiaal met de juiste gegevens zodat het later terug te vinden is.
Bewegingsziekte beperken|Kiest een rustige kijkrichting zodat de kijker niet duizelig wordt.
Rondkijken in de montage|Laat de monteur tijdens het monteren door het 360-beeld rondkijken.
Meerdere kijkers tegelijk|Ondersteunt meerdere kijkrichtingen naast elkaar voor een groep.
Naadcontrole bij levering|Controleert bij de levering of de naden tussen de lenzen niet zichtbaar zijn.
Ondertitels in VR-beeld|Plaatst ondertitels op de juiste plek in het 360-beeld zodat ze leesbaar blijven.
"""),
    ("FF", "Drone en luchtbeelden", """
Luchtbeelden innemen|Leest dronebeelden in met de juiste gegevens zoals hoogte en positie.
Vluchtgegevens bewaren|Bewaart de positie en hoogte van de drone bij de opname voor later gebruik.
Luchtbeeld stabiliseren|Stiliseert schommelingen in dronebeelden voor een rustig eindresultaat.
Grond en lucht koppelen|Lijnt dronebeelden uit met de opnames vanaf de grond op dezelfde tijdcode.
Kaart van de vlucht|Toont de gevlogen route op een kaart naast het beeld.
Hoogte per shot|Legt de vlieghoogte per opname vast zodat shots te vergelijken zijn.
Luchtfoto's op de kaart|Zet luchtfoto's op hun werkelijke plek op de kaart zodat je ze kunt terugvinden.
Dronebeeld rechtzetten|Corrigeert de scheefstand van de camera onder de drone.
Verboden gebied melden|Waarschuwt voor vliegverboden rond de opnamelocatie.
Batterijduur bijhouden|Houdt de resterende vliegtijd bij zodat de drone veilig terugkomt.
Meerdere drones combineren|Voegt beelden van meerdere drones tot een geheel samen.
Luchtbeeld naar platte kaart|Maakt van een loodrechte dronefoto een platte kaart van het gebied.
Opstijg- en landingsmoment|Markeert het begin en einde van een vlucht in het materiaal.
Windinvloed herkennen|Meldt wanneer wind de opname heeft beinvloed zodat een take opnieuw kan.
Dronevlucht archiveren|Bewaart de vlucht met alle gegevens zodat dezelfde route later te herhalen is.
Zon en schaduw bijhouden|Houdt bij hoe de zon tijdens de vlucht stond voor consistente belichting.
Luchtbeeld in de montage|Voegt dronebeelden op de juiste plek in de tijdlijn van de montage.
Volgen van een onderwerp|Houdt een persoon of voertuig vanuit de lucht in beeld tijdens de opname.
Samenvoegen tot panorama|Voegt meerdere luchtfoto's samen tot een breed panorama.
Veilige vliegroute voorstellen|Stelt een veilige route voor op basis van de omgeving en het weer.
"""),
    ("FG", "Live en streaming", """
Live doorgifte vanaf locatie|Het signaal vanaf een draaidag direct naar de regie of de klant sturen zonder eerst kaarten in te nemen.
Multistream naar platforms|Tegelijk naar meerdere platforms uitzenden met één enkele handeling.
Lage vertraging inschakelen|De vertraging van de livestream terugbrengen tot enkele seconden voor interactieve uitzendingen.
Streamkwaliteit aanpassen|Automatisch schakelen tussen resoluties op basis van de beschikbare verbinding.
Ruggespraak met de regie|Een apart audiokanaal openzetten voor commentaar tussen locatie en regie.
Live-ondertiteling meesturen|Ondertitels real-time in de uitzending opnemen zodat kijkers meteen kunnen meelezen.
Uitzendklaar logo in beeld|Een stationair logo of klantlogo over de livestream leggen.
Terugkijken na de uitzending|De uitzending automatisch als bestand bewaren zodat hij later terug te kijken is.
Opnamestart op afstand|De opname op de camera op afstand starten vanuit de regie.
Streamverbinding bewaken|Waarschuwen bij een wegvallende of haperende verbinding tijdens de uitzending.
Noodscène in de wacht|Een vooraf klaargezette scène tonen als het signaal onverwacht wegvalt.
Meerdere camera's in de stream|Tussen camerabeelden wisselen zonder de uitzending te onderbreken.
Tijdcode in de stream|De tijdcode zichtbaar of als metagegeven in de livestream meesturen.
Uitzendrechten per uitzending|Vastleggen wie een uitzending mag bekijken en wie niet.
Beveiligde stream met wachtwoord|De uitzending alleen toegankelijk maken met een wachtwoord of een geheime link.
Live-clips knippen|Tijdens de uitzending hoogtepunten als losse clip wegzetten voor later gebruik.
Chat en reacties inlezen|Reacties van kijkers naast het beeld tonen zodat de presentator kan reageren.
Streamopname met alle sporen|De uitzending met aparte beeld- en geluidssporen bewaren voor de montage.
Verbruik van data meten|Bijhouden hoeveel data een uitzending heeft gebruikt en wat dat kost.
Terugval naar proxy|Bij een zwakke verbinding automatisch een lichtere proxy uitzenden.
"""),
    ("FH", "Audio-post en mixage", """
Automatische ruisonderdrukking|Achtergrondruis uit opnames halen zonder het stemgeluid aan te tasten.
Dialoogniveau gelijktrekken|Alle stemmen op hetzelfde volume brengen over een hele productie.
Muziek onder de stem|Muziek automatisch zachter zetten zodra er iemand begint te praten.
Geluidseffecten klaarzetten|Een vaste bibliotheek met effecten direct bij de hand hebben tijdens de mix.
Loudness meten voor levering|Het luidheidsniveau meten en bijstellen tot de norm van het platform.
Meerdere talen mixen|Per taal een aparte mix maken vanuit hetzelfde beeldmateriaal.
Klankverbetering oude opnames|Oude of doffe opnames helderder maken zodat ze weer bruikbaar zijn.
Audio-sync herstellen|Beeld en geluid weer gelijk laten lopen als ze zijn losgeraakt.
Achtergrondmuziek vervangen|De muziek in een bestaande montage vervangen zonder de rest aan te raken.
Stemmen scheiden van omgeving|Een stem losmaken van rumoerige omstandigheden voor schonere nabewerking.
Mixversies per doelgroep|Aparte mixen voor tv, online en radio maken vanuit één project.
Automatische audio-beschrijving|Een gesproken beschrijving toevoegen van wat er in beeld te zien is.
Stiltes opvullen|Stiltes of gaten in de audio netjes opvullen zonder een hoorbare sprong.
Ademhaling verzachten|Harde ademhalingen in een interview zachter maken voor een rustiger geheel.
Snelheidscontrole van de mix|Waarschuwen als een audiospoor te hard of te zacht is voor uitzending.
Sporen een naam geven|Elk spoor een duidelijke naam geven zodat de monteur weet wat waar zit.
Surroundmix naast stereo|Een surroundmix naast de gewone stereomix leveren voor wie dat wil.
Spraak normaliseren per clip|Elke clip op hetzelfde spraakniveau brengen voor een egale reeks.
Tijdelijke mix voor review|Een snelle tussenmix sturen zodat de klant alvast kan meeluisteren.
Audionotities bij de montage|Opmerkingen over het geluid op tijdcode vastleggen voor de monteur.
"""),
    ("FI", "Visuele effecten en overdracht aan VFX", """
VFX-opnamelijst opstellen|Per scène vastleggen wat er later aan effecten bij moet komen.
Groene doeken signaleren|Clips met chroma key automatisch markeren voor de effectafdeling.
Trackingpunten controleren|Waarschuwen als markeringspunten op het decor ontbreken of loslaten.
Platen en referenties meesturen|De benodigde referentiefoto's per scène aan de effectafdeling leveren.
Effecten op tijdcode klaarzetten|Elke effectopdracht aan de juiste tijdcode koppelen voor de overdracht.
Bewegingssporen bewaren|Legt de beweging van de camera vast als spoor, zodat de effectafdeling die later opnieuw kan gebruiken.
Lensgegevens meesturen|Brandpuntsafstand en lensinformatie bij het materiaal leveren voor correcte effecten.
Overdrachtsformaat voor effecten|Materiaal in het juiste formaat en zonder compressie naar de effectafdeling sturen.
Versiebeheer van effectshots|Bijhouden welke versie van een effectshot de laatste goedgekeurde is.
Effecten terugontvangen|Resultaten van de effectafdeling terugzetten op de juiste plek in de montage.
Ontbrekende shots melden|Signaleert welke effectshots nog niet zijn aangeleverd voor de deadline.
Effectbudget per scène|Een kostenoverzicht maken per scène met veel effecten.
Blauwe schermen herkennen|Clips met een blauw scherm apart zetten voor de effectpijplijn.
Maskers en mattes klaarzetten|Voorbewerkte maskers leveren zodat de effectafdeling sneller kan starten.
Kleurruimte voor effecten|Het materiaal in de juiste kleurruimte leveren voor correcte effecten.
Effectwachtlijst met prioriteit|Een lijst met effectshots op volgorde van urgentie voor de effectafdeling.
Opnames voor effecten herhalen|Markeren welke scènes opnieuw opgenomen moeten worden voor de effecten.
Scangegevens koppelen|Scan- of dieptegegevens aan de juiste clip koppelen voor de effecten.
Effecten vrijgeven aan derden|Een selectie materiaal tijdelijk delen met een externe effectstudio.
Controle op effecten bij levering|Nakijken of alle effecten in de eindversie zitten voor de aflevering.
"""),
    ("FJ", "Archief op band", """
Banden met inhoudsopgave|Elke band voorzien van een lijst met wat erop staat en waar het te vinden is.
Terugzoekroute per band|Van een zoekvraag naar de juiste band en tijdcode zonder alles af te spelen.
Bandnummer en locatie|Elke band een vast nummer en een vaste bewaarplek geven.
Bandconditie beoordelen|Voor het afspelen controleren of een band nog veilig te lezen is.
Verouderde banden digitaliseren|Oude banden inlezen voordat ze onleesbaar worden.
Bandenlabel printen|Etiketten met inhoud, datum en nummer voor op de band maken.
Bandcatalogus doorzoeken|Zoeken in alle banden op onderwerp, datum of klant.
Schimmel en plakband melden|Waarschuwen bij banden die plakken of schimmel vertonen.
Bandenregistratie bij inname|Bij binnenkomst van een band meteen vastleggen wat erop staat.
Referentieclip per band|Een korte voorbeeldclip bij elke band zetten zodat je snel ziet wat erop staat.
Terugvinden op klantnaam|Alle banden van één klant bij elkaar vinden.
Banden met tijdcodes koppelen|De inhoudsopgave met de tijdcodes op de band verbinden.
Bandopslag condities bewaken|Temperatuur en vochtigheid van het bandenarchief in de gaten houden.
Leningen van banden bijhouden|Bijhouden wie een band heeft geleend en wanneer die terugkomt.
Reservekopie van belangrijke banden|Van cruciale banden een extra kopie op een ander medium bewaren.
Bandenindex samenvoegen|Losse bandenlijsten samenbrengen tot één doorzoekbaar geheel.
Vindplaats op een plattegrond|Op een plattegrond zien in welke kast en rij een band staat.
Banden uitsorteren op waarde|Banden met blijvende waarde scheiden van wegwerpmateriaal.
Oude bandformaten herkennen|Uiteenlopende bandformaten herkennen en de juiste afspeler kiezen.
Bandenhistorie per titel|Bij een titel zien op welke banden hij door de jaren heen heeft gestaan.
"""),
    ("FK", "Langetermijnopslag en migratie", """
Migratie naar nieuw medium|Materiaal in één keer overzetten naar een nieuw opslagsysteem zonder verlies.
Controle na migratie|Na het overzetten elk bestand opnieuw lezen om te bevestigen dat niets kwijt is.
Opslaglaag kiezen per project|Bepalen welk materiaal op snelle of juist op goedkope opslag hoort.
Verouderd materiaal verplaatsen|Zeldzaam gebruikte bestanden automatisch naar goedkopere opslag laten verhuizen.
Bewaartermijn per opdrachtgever|Per klant instellen hoe lang materiaal bewaard blijft.
Signaal voor dreigend verlies|Waarschuwen wanneer een opslagmedium zijn einde nadert.
Formaatmigratie bij veroudering|Bestanden omzetten naar een duurzaam formaat voordat het oude niet meer leest.
Opslagkosten per project|Inzicht in hoeveel ruimte en kosten elk project met zich meebrengt.
Drievoudige veilige opslag|Materiaal op drie plekken bewaren waarvan één buiten de deur.
Jaarlijkse leesbaarheidstest|Periodiek steekproeven nemen om te zien of oude bestanden nog openen.
Checksum bij langdurige opslag|Een vingerafdruk per bestand om stil bederf van gegevens op te sporen.
Migratie zonder uitzending te raken|Opslag vernieuwen terwijl lopende producties gewoon doorwerken.
Terugdraaien van een migratie|Een overzetting ongedaan maken als er onderweg iets misgaat.
Opslagcapaciteit voorspellen|Vooruit berekenen wanneer de opslag vol raakt op basis van het gebruik.
Koude opslag voor oud materiaal|Zeer oud materiaal naar een langzame maar goedkope opslag brengen.
Klant laten meebetalen aan opslag|Opslagkosten per klant in rekening brengen op basis van het gebruik.
Oude schijven ontmantelen|Vrijgekomen opslag veilig wissen voordat de schijf weggaat.
Opslagverslag per kwartaal|Een overzicht van wat er is opgeslagen, verplaatst en verwijderd.
Terugvinden na jaren|Materiaal van jaren geleden snel terugvinden zonder het hele archief te doorzoeken.
Noodherstel van opslag|Materiaal terugkrijgen als een opslagschijf onverwacht uitvalt.
"""),
    ("FL", "Koppelingen met MAM en DAM", """
Materiaal naar het MAM sturen|Ingenomen materiaal automatisch in het mediamanagementsysteem zetten.
Metagegevens uitwisselen|Titel, datum en omschrijving automatisch tussen systemen delen.
Zoeken over meerdere systemen|Vanuit één zoekvak zoeken in zowel het archief als het MAM.
Rechten in het DAM beheren|Bijhouden wie welk materiaal mag gebruiken.
Voorraadbeelden aanbieden|Beeldmateriaal in het digitale assetbeheer klaarzetten voor hergebruik.
Automatisch labelen voor het MAM|Materiaal voorzien van bruikbare labels zodra het binnenkomt.
Versies tussen systemen gelijkhouden|Voorkomen dat het MAM en het archief uit elkaar lopen.
Terugkoppeling van gebruik|Zien welk materiaal uit het DAM daadwerkelijk is gebruikt.
Collecties per klant in het DAM|Voor elke klant een eigen map of collectie in het assetbeheer.
Trefwoorden verrijken|Bestaande trefwoorden aanvullen met extra zoektermen voor het MAM.
Materiaal vrijgeven uit het MAM|Met één handeling goedgekeurd materiaal voor anderen beschikbaar maken.
Foutieve koppelingen herstellen|Melden en herstellen wanneer een bestand niet meer aan zijn gegevens hangt.
Import uit een extern MAM|Materiaal uit een systeem van een klant overnemen.
Metagegevens vertalen|Omschrijvingen in meerdere talen in het DAM vastleggen.
Rechtenverval in het DAM|Automatisch waarschuwen wanneer gebruiksrechten bijna verlopen.
Synchronisatie op de achtergrond|Systemen stil op de achtergrond gelijk laten lopen.
Zoekgeschiedenis bewaren|Eerdere zoekopdrachten in het archief hergebruiken.
Koppeling met een beeldbank|Eigen materiaal koppelen aan een publieke beeldbank.
Dubbele items in het DAM opsporen|Hetzelfde materiaal dat twee keer in het assetbeheer staat opsporen.
Rapport over het archiefgebruik|Een overzicht van welk archiefmateriaal het meest wordt gebruikt.
"""),
    ("FM", "Koppelingen met montagesoftware", """
Project automatisch aanmaken|Bij een nieuwe productie meteen een montageproject klaarzetten.
Bins gevuld met het juiste materiaal|Het ingenomen materiaal meteen in de juiste mappen in de montage zetten.
Proxy's voor de montage|Lichte versies van het materiaal klaarzetten zodat de montage vlot loopt.
Tijdcode tussen systemen|Dezelfde tijdcode in de montage als in het archief houden.
Markers overzetten|Aantekeningen bij de opname als markers in de montage plaatsen.
Montage terug naar het archief|De eindmontage en alle gebruikte clips netjes terugboeken.
Selecties delen met de monteur|Een voorselectie van het materiaal naar de monteur sturen.
Audio en beeld gescheiden aanleveren|Beeld en geluid als aparte bestanden in de montage zetten.
Aanpassen aan de montageversie|Werken met dezelfde projectversie als de monteur.
Kleurcorrectie voorbereiden|Een voorbereidend kleurprofiel met het materiaal meegeven.
Ondertitels aanleveren aan de montage|Ondertitels als bestand in het montageproject laden.
Camera's als aparte sporen|Elke camera als eigen spoor in de montage openen.
Materiaal klaarzetten per scène|Het materiaal per scène gegroepeerd aanbieden aan de monteur.
Vastleggen welke clips zijn gebruikt|Bijhouden welke opnames in de eindmontage terechtkwamen.
Montage-opdracht met instructies|Een opdracht aan de monteur sturen met de wensen erbij.
Versies van de montage vergelijken|Twee versies van een montage naast elkaar leggen.
Projectinstellingen bewaken|Waarschuwen als een montageproject andere instellingen gebruikt dan het materiaal.
Leveren vanuit de montage|De eindversie rechtstreeks uit de montage aan de klant leveren.
Media offline melden|Waarschuwen als een clip in de montage niet meer te vinden is.
Projectsjablonen per klant|Vaste montageprojecten per klant klaarzetten.
"""),
    ("FN", "Klantportaal", """
Eigen inlog voor de klant|De klant met een eigen account toegang geven tot zijn materiaal.
Materiaal online bekijken|De klant laat zijn opnames bekijken zonder iets te hoeven downloaden.
Selecteren van shots door de klant|De klant kan zelf aankruisen welke opnames hij wil gebruiken.
Voortgang van de productie volgen|De klant ziet in welke fase zijn productie zit.
Facturen in het portaal|De klant bekijkt en betaalt facturen in zijn eigen omgeving.
Downloads in het juiste formaat|De klant kiest zelf in welk formaat hij materiaal downloadt.
Aanvragen van extra materiaal|De klant vraagt vanuit het portaal om extra of nieuw materiaal.
Melding bij nieuw materiaal|De klant krijgt bericht zodra er nieuwe opnames klaarstaan.
Contactpersoon per klant|Vaste contactgegevens en afspraken per klant in het portaal.
Rechten en gebruiksduur tonen|De klant ziet welke gebruiksrechten bij het materiaal horen.
Doorsturen naar collega's|De klant deelt materiaal met zijn eigen team.
Overzicht van eerdere leveringen|De klant vindt al zijn eerdere leveringen terug.
Wachtwoord vergeten herstellen|De klant herstelt zelf zijn toegang zonder te hoeven bellen.
Beperkte toegang per productie|De klant ziet alleen de producties die voor hem bedoeld zijn.
Verzoek om een offerte|De klant vraagt vanuit het portaal een prijsopgave aan.
Beeldmerk van de klant|Het portaal toont het logo en de huisstijl van de klant.
Feedback geven op het materiaal|De klant laat per clip weten wat hij ervan vindt.
Portaal in de eigen taal|De klant kiest zijn eigen taal in het portaal.
Oude klanten automatisch afsluiten|Accounts van klanten zonder activiteit netjes sluiten.
Overzicht van openstaande punten|De klant ziet in één oogopslag wat er nog van hem wordt verwacht.
"""),
    ("FO", "Goedkeuring en reviewrondes", """
Goedkeuring met één klik|De klant keurt een versie goed met een enkele handeling.
Aantekeningen op het beeld|Commentaar direct op een plek in het beeld plaatsen.
Rondes bijhouden|Bijhouden hoeveel reviewrondes al zijn geweest en wat erin veranderde.
Versiegeschiedenis van de review|Zien welke versie is goedgekeurd en welke is afgewezen.
Meerdere beoordelaars|Verschillende mensen laten meekijken en hun stem laten geven.
Automatisch herinneren|Beoordelaars die te lang stil zijn automatisch herinneren.
Tijdcode bij opmerkingen|Elke opmerking aan de juiste tijdcode in het beeld koppelen.
Status van de goedkeuring|In één oogopslag zien of iets wacht, goedgekeurd of afgewezen is.
Akkoord met naam en datum|De goedkeuring vastleggen met wie het deed en wanneer.
Vergelijken van twee versies|Twee versies naast elkaar afspelen om de verschillen te zien.
Opmerkingen sorteren|Reacties ordenen op tijdcode of op wie ze maakte.
Afwijzing met reden|Bij een afwijzing verplicht een reden opgeven.
Eén waarheid per productie|Voorkomen dat er per ongeluk in een oude versie wordt gewerkt.
Voorlopige goedkeuring|Een versie goedkeuren onder voorbehoud van kleine aanpassingen.
Goedkeuring door meerdere partijen|Pas doorgaan als alle betrokkenen akkoord zijn.
Review op mobiel|Beoordelaars laten meekijken op telefoon of tablet.
Watermerk op de reviewversie|Een watermerk op de te beoordelen versie zetten tegen misbruik.
Opmerkingen als takenlijst|Reviewopmerkingen omzetten in een afvinklijst voor de monteur.
Vastleggen wie wat wijzigde|Zien welke aanpassing na welke opmerking is gedaan.
Definitieve goedkeuring vergrendelen|De goedgekeurde versie op slot zetten zodat er niets meer aan verandert.
"""),
    ("FP", "Marketing en promotie", """
Trailers knippen uit het materiaal|Korte promotiefilmpjes samenstellen uit bestaande opnames.
Hoogtepunten automatisch selecteren|De meest spraakmakende momenten uit een productie lichten.
Sociale media-formaten knippen|Materiaal direct in de juiste verhoudingen voor elk platform zetten.
Ondertitels voor promotie|Korte teksten in de promotieclips automatisch toevoegen.
Persmap samenstellen|Een pakket met foto's, tekst en clips voor de pers klaarzetten.
Stills uit het beeld halen|Stilstaande beelden uit het materiaal halen voor promotie.
Promotiemateriaal per doelgroep|Verschillende versies voor verschillende doelgroepen maken.
Postmoment plannen|Bepalen wanneer promotiemateriaal naar buiten gaat.
Klantlogo in promotieclips|Het logo van de klant standaard in promotiemateriaal plaatsen.
Voorbeeldlinks delen|Een makkelijke link maken om promotiemateriaal te bekijken.
Aftelvideo maken|Een korte video die naar een uitzending of evenement aftelt.
Publieksbereik bijhouden|Zien hoe vaak promotiemateriaal is bekeken en gedeeld.
Interviewfragmenten klaarzetten|Losse quote-fragmenten voor promotie uit interviews halen.
Muziek met licentie voor promotie|Rechtenvrije muziek aan promotiemateriaal koppelen.
Vertaling van promotieteksten|Promotiemateriaal in meerdere talen aanleveren.
Thumbnails maken|Een pakkende omslagafbeelding per video genereren.
Materiaal hergebruiken voor campagnes|Oud materiaal inzetten voor een nieuwe campagne.
Persbericht met beeld|Een persbericht met bijpassend beeldmateriaal klaarzetten.
Promotieprestaties per kanaal|Vergelijken welk kanaal het beste resultaat oplevert.
Goedkeuring van promotiemateriaal|Promotiemateriaal eerst laten goedkeuren voordat het naar buiten gaat.
"""),
    ("FQ", "Sociale media en formaten", """
Automatisch verticale versie|Uit een breedbeeldopname rolt meteen een staande clip van negen bij zestien, zodat je niet handmatig hoeft bij te snijden.
Vierkante variant uit breedbeeld|Een vierkante uitsnede met het onderwerp in het midden, klaar voor kanalen die geen breedbeeld tonen.
Ondertitelbestand per platform|Losse ondertitelbestanden met de juiste regellengte voor elk kanaal, zodat je niet met de hand hoeft te herknippen.
Platformformaat kiezen|Per kanaal het gevraagde beeldformaat, de maximale lengte en de bestandsgrootte in een keer goed gezet.
Thumbnail uit de beste seconde|Een voorstel voor het omslagbeeld uit de scherpste seconde van de clip, zodat je niet zelf hoeft te zoeken.
Eerste drie seconden kiezen|De openingsseconden worden zo gekozen dat de kijker blijft hangen voordat de clip begint te lopen.
Reeks korte clips uit één opname|Een lange opname wordt opgedeeld in vijf korte clips, elk met een eigen haakje voor het publiek.
Veilige zone voor tekst|Een hulplijn laat zien waar tekst en logo veilig staan, zodat niets achter de knoppen van het kanaal verdwijnt.
Logo klein in de hoek|Het merkwatermerk staat zo klein in beeld dat het de clip niet stoort maar wel herkenbaar blijft.
Geluid normaliseren voor mobiel|Het volume wordt op mobiel afspelen afgestemd, zodat de clip niet te zacht of vervormd klinkt.
Verticale ondertitels inbranden|De ondertitels worden direct in de staande versie gezet, zodat ze ook zonder instellingen meelezen.
Ondertitelstijl per merk|Lettertype, kleur en balk van de ondertitels volgen de huisstijl van de klant.
Publicatiekalender per kanaal|Een overzicht wanneer welke clip op welk kanaal verschijnt, zodat het ritme niet stilvalt.
Formaatcheck vooraf|Voor het exporteren zie je of de clip aan de eisen van het kanaal voldoet, zodat je geen afgekeurde upload krijgt.
Staande opname rechtzetten|Beeld dat per ongeluk rechtop is gedraaid komt toch goed te staan, zonder kwaliteitsverlies.
Korte versie zonder inleiding|Een variant die direct met de kern begint, bedoeld voor kijkers die geen geduld hebben voor een intro.
Eindkaart met aftiteling|Aan het slot een korte kaart met naam en contactgegevens die past bij de stijl van het kanaal.
Meerdere formaten in één export|Liggend, staand en vierkant komen in één keer uit de montage, elk met de juiste instellingen.
Beschrijving en hashtags|Per clip een voorstel voor de begeleidende tekst en de hashtags, klaar om te plakken.
Duur aanpassen aan platform|De speelduur wordt per kanaal begrensd, zodat de clip niet wordt afgekapt door het platform.
"""),
    ("FR", "Evenementen en meerdaagse producties", """
Draaiboek per dag|Een apart draaiboek voor elke dag van het evenement, zodat de crew weet wat wanneer moet gebeuren.
Kaartwissel over meerdere dagen|Kaarten worden per dag genummerd en weggelegd, zodat materiaal van verschillende dagen niet door elkaar raakt.
Accreditatie bijhouden|Wie welke toegang heeft op welke dag staat in een lijst, zodat niemand zonder pas binnenstaat.
Personeelsplanning over dagen|Per dag ingevuld wie draait, wie monteert en wie rust, zodat de ploeg niet omvalt.
Materiaallijst per dag|Wat elke dag nodig is aan camera, licht en geluid, afgestemd op het programma van die dag.
Oplaadplanning op locatie|Een schema dat aangeeft wanneer batterijen worden gewisseld en opgeladen tussen de onderdelen door.
Regenscenario klaarzetten|Bij slecht weer schuift het programma automatisch naar de overdekte variant, zodat je niet hoeft te improviseren.
Opslag op locatie regelen|Een veilige plek voor kaarten en schijven tijdens meerdaagse producties, met tussentijdse back-up.
Dagafsluiting met back-up|Aan het eind van elke dag worden alle kaarten gekopieerd en gecontroleerd voordat de crew naar huis gaat.
Extra kaarten meenemen|Een berekening hoeveel kaarten en schijven een meerdaagse klus vraagt, zodat je niet halverwege zonder zit.
Stroomplan voor de locatie|Waar stroom vandaan komt en hoeveel, per dag uitgetekend zodat de apparatuur nooit zonder valt.
Rustpauzes inplannen|Lange draaidagen worden opgedeeld met vaste pauzes, zodat de ploeg scherp blijft tot het einde.
Vervoer tussen locaties|Reistijd en volgorde tussen de verschillende plekken van een evenement staan vooraf vast.
Meerdere podia volgen|Als er meerdere podia of hallen zijn, legt het systeem vast wie waar staat en wat al gefilmd is.
Overdracht aan de volgende ploeg|Bij een wissel van dienst krijgt de volgende ploeg precies te zien wat al gedaan is en wat nog moet.
Contactlijst per locatie|Per plek de juiste contactpersoon en het telefoonnummer, zodat je niet hoeft te zoeken als er iets misgaat.
Tussentijdse levering aan de klant|Al tijdens het evenement kan de klant een eerste selectie ontvangen, nog voordat alles is gemonteerd.
Hoogtepunten per dag markeren|Tijdens het draaien worden de beste momenten van elke dag al aangevinkt voor de montage.
Herinnering voor vertrek|Een controlelijst vlak voor het laden, zodat er geen accu, kabel of pas vergeten wordt.
Weerverwachting inplannen|De verwachting per draaidag staat naast het programma, zodat buitenopnamen op het juiste moment vallen.
"""),
    ("FS", "Documentaires en lange trajecten", """
Interviewarchief opbouwen|Alle gesprekken komen op één plek met datum, naam en onderwerp, zodat je ze jaren later terugvindt.
Personages bijhouden|Per hoofdpersoon een overzicht van wat al gefilmd is en wat nog ontbreekt in het verhaal.
Verhaallijn per scène|Elke scène krijgt een plek in de verhaallijn, zodat je ziet waar nog gaten zitten.
Transcriptie van interviews|Gesproken tekst wordt omgezet in doorzoekbare tekst, zodat je citaten snel terugvindt.
Citaten zoeken in gesproken tekst|Een zoekvraag over alle interviews heen levert de uitspraken op waar je naar zocht.
Onderzoeksmateriaal koppelen|Documenten, beeld en notities hangen aan het bijbehorende interview of de scène.
Tijdlijn van het verhaal|Gebeurtenissen in het verhaal staan op een tijdlijn, zodat de volgorde klopt met de werkelijkheid.
Ongebruikte takes bewaren|Materiaal dat niet in de film komt blijft vindbaar, zodat je het later alsnog kunt gebruiken.
Vertrouwelijke bronnen afschermen|Opnamen van anonieme bronnen zijn alleen voor de maker zichtbaar en niet voor anderen.
Toestemming per geïnterviewde|Per persoon wordt vastgelegd waarvoor het beeld wel en niet gebruikt mag worden.
Jaren aan materiaal ordenen|Ook materiaal van eerdere draaiperiodes blijft overzichtelijk en gekoppeld aan het project.
Voortgang per hoofdstuk|Je ziet per hoofdstuk hoeveel bruikbaar materiaal er al binnen is en wat nog ontbreekt.
Muziekrechten voor lange film|Een overzicht van welke muziek is gebruikt en welke rechten daarvoor zijn geregeld.
Archiefmateriaal invoegen|Historische beelden krijgen een eigen plek met bron en recht, zodat de herkomst klopt.
Selectie per onderwerp|Beeld wordt gesorteerd op thema in plaats van op datum, zodat de montage sneller gaat.
Kaarten per draaiperiode|Materiaal wordt per draaiperiode bewaard, zodat je bij het hermonteren precies weet waar iets vandaan komt.
Logboek van draaidagen|Per dag een korte aantekening van wat er is gefilmd, met wie en waar, als geheugensteun.
Proefvertoning organiseren|Een eerste ruwe versie kan aan een klein publiek worden getoond voordat de film definitief wordt.
Feedbackronde bijhouden|Opmerkingen uit een kijkronde staan gebundeld en gekoppeld aan de scène waar ze over gaan.
Levering in meerdere lengtes|Dezelfde film komt beschikbaar als festivalversie, omroepversie en korte versie, zonder opnieuw te beginnen.
"""),
    ("FT", "Series en terugkerende producties", """
Terugkerende mapstructuur|Elke aflevering krijgt dezelfde mappenopbouw, zodat je bij het tweede seizoen niets hoeft uit te leggen.
Sjabloon per aflevering|Een vast sjabloon waar elke nieuwe aflevering mee begint, met dezelfde onderdelen op dezelfde plek.
Vaste aftiteling per aflevering|De namen en functies van de aftiteling blijven gelijk en worden automatisch ingevuld.
Nummering per seizoen|Afleveringen worden automatisch genummerd per seizoen, zodat er geen dubbele nummers ontstaan.
Continuïteit tussen afleveringen|Een overzicht van wat er in eerdere afleveringen is gebeurd, zodat niets tegenstrijdig wordt.
Vaste camera-instellingen|Dezelfde opname-instellingen per aflevering, zodat de beelden ongemerkt op elkaar aansluiten.
Planning per aflevering|Per aflevering staat de draai- en montageperiode vast, zodat de reeks op schema blijft.
Leveringsafspraken per omroep|Per zender staan lengte, formaat en deadline vast, zodat een aflevering niet wordt afgekeurd.
Archief per seizoen|Al het materiaal van een seizoen blijft bij elkaar, zodat je bij vragen van de omroep direct kunt leveren.
Terugkerende ondertitelstijl|Dezelfde ondertitelopmaak in elke aflevering, zodat de reeks herkenbaar blijft.
Herbruikbare intro|De opening van de reeks wordt één keer gemaakt en daarna in elke aflevering hergebruikt.
Vaste exportinstellingen|Dezelfde exportinstellingen per aflevering, zodat de kwaliteit door de reeks heen gelijk blijft.
Terugkerende muziek|De vaste tune en achtergrondmuziek staan klaar en worden per aflevering opnieuw gebruikt.
Afleveringslengte bewaken|Je ziet meteen of een aflevering binnen de afgesproken speelduur past of nog ingekort moet worden.
Herbruikbare grafische elementen|Logo, titelkaarten en overgangen worden één keer vastgelegd en in elke aflevering ingezet.
Reeks in één overzicht|Alle afleveringen van een seizoen staan naast elkaar met hun status, zodat je de voortgang in één oogopslag ziet.
Vaste leverdata|Terugkerende levermomenten staan in de planning, zodat de omroep altijd op tijd krijgt.
Seizoensoverzicht maken|Een samenvatting per seizoen met draaidagen, kosten en opgeleverd materiaal voor de administratie.
Terugkerende kwaliteitscontrole|Elke aflevering gaat door dezelfde controle op beeld, geluid en ondertitels voordat hij de deur uitgaat.
Archief van eerdere seizoenen|Oudere seizoenen blijven doorzoekbaar, zodat je bij een jubileum of terugblik snel kunt putten uit eerder werk.
"""),
    ("FU", "Reclame en commercials", """
Versies in verschillende lengtes|Dezelfde spot komt beschikbaar in dertig, twintig en tien seconden, zonder dat de montage opnieuw begint.
Klantkeuring per versie|De klant keurt elke lengte apart goed, zodat een akkoord op de lange versie niet automatisch de korte dekt.
Kortere knipversie|Uit de volledige spot wordt automatisch een ingekorte variant gemaakt die de kern behoudt.
Ondertitelde spotversie|Een variant met ondertitels voor uitzendingen waar geluid niet altijd aanstaat.
Voice-over varianten|Meerdere stemmen of talen naast elkaar, zodat de klant kan kiezen zonder opnieuw te monteren.
Muziekvarianten testen|Enkele muziekopties onder dezelfde beelden, zodat de klant het verschil kan horen voor de keuze valt.
Merkkleuren bewaken|De kleuren van het logo en de huisstijl worden bewaakt, zodat ze in de spot exact kloppen.
Formaat per zender|Elke omroep vraagt zijn eigen formaat en lengte, wat automatisch wordt klaargezet bij levering.
Packshot op het eind|Het productbeeld aan het slot staat op de juiste plek en met de juiste duur in elke versie.
Wettelijke vermeldingen|Verplichte teksten zoals prijzen of voorwaarden komen leesbaar en lang genoeg in beeld.
Muzieklicentie voor uitzending|Per gebruikte muziek wordt de licentie voor uitzending geregeld, zodat de spot niet wordt teruggetrokken.
Regionale versies|Voor verschillende delen van het land een eigen eindkaart of aanbieding, zonder de hele spot opnieuw te maken.
Versies per tijdslot|Aparte versies voor dag en avond, zodat de toon en inhoud passen bij het moment van uitzending.
Productvarianten in beeld|Meerdere kleuren of modellen van het product wisselen op dezelfde plek in de spot.
Groen scherm vervangen|De achtergrond van de opname wordt vervangen door de gewenste omgeving, zonder zichtbare rand.
Meertalige spots|Dezelfde spot met verschillende voice-overs en ondertitels voor meerdere landen.
Spot voor bioscoop|Een versie met bioscoopformaat en -geluid, klaar om op het grote doek te draaien.
Spot voor online|Een lichtere versie die snel laadt en past bij korte kijkmomenten op het scherm.
A/B-versies naast elkaar|Twee varianten van dezelfde spot naast elkaar, zodat de klant de beste kan kiezen voor de campagne.
Eindversie vrijgeven|De definitieve spot wordt pas vrijgegeven nadat alle keuringen en licenties rond zijn.
"""),
    ("FV", "Particuliere klanten", """
Trouwerij als aparte productie|Een bruiloft krijgt een eigen, afgeschermde productie met eigen mappen, zodat privébeeld niet tussen ander werk raakt.
Emotionele momenten markeren|De momenten met de meeste lading worden tijdens het filmen al aangevinkt voor de film.
Familieportretten ordenen|De portretten per gezelschap komen geordend bij elkaar, zodat niemand hoeft te zoeken.
Toestemming voor publicatie|Per gast wordt vastgelegd of beeld wel of niet gedeeld mag worden, zodat niets ongewenst online komt.
Privélevering zonder delen|Het eindresultaat gaat rechtstreeks naar de familie en komt nergens openbaar te staan.
Trouwfilm in meerdere lengtes|Een korte film voor de gasten en een volledige voor het paar, beide uit hetzelfde materiaal.
Hoogtepunten voor de familie|Een selectie van de mooiste momenten die de familie snel kan terugkijken, zonder de hele dag te doorlopen.
Rustige montagestijl|Een ingetogen montage die recht doet aan de sfeer van de dag in plaats van een snelle clipreeks.
Persoonlijke aftiteling|De aftiteling noemt de namen van het paar en de datum, zodat de film echt van hen is.
Muziekkeuze met het paar|Het paar kiest samen de muziek, zodat de film past bij wat zij mooi vinden.
Extra exemplaren voor familie|Ouders en grootouders krijgen hun eigen exemplaar, zodat de film niet op één plek blijft.
Verrassingsfilm voor de gasten|Een korte film die tijdens het feest aan de gasten wordt getoond, gemaakt uit beelden van de dag zelf.
Bewaren voor later|Het materiaal wordt zo opgeslagen dat de familie het ook over jaren nog kan terugvragen.
Levering op eigen drager|Het eindresultaat komt op een stick of schijf die de familie zelf in huis houdt.
Fotoboek koppelen|Beelden uit de film worden gecombineerd met stilstaande beelden tot een boek om te bewaren.
Verjaardagsfeest vastleggen|Een feestelijke bijeenkomst wordt vastgelegd met oog voor de mensen die er het meest om geven.
Afscheid of herdenking|Een afscheid wordt met respect vastgelegd, met ruimte voor stille momenten naast de toespraken.
Sportwedstrijd van een kind|De wedstrijd van een kind wordt gefilmd met de nadruk op de speler en de supporters langs de lijn.
Verloving of aanzoek|Een bijzonder moment wordt vastgelegd zonder dat het de betrokkenen stoort op het beslissende ogenblik.
Nazorg en herinnering|Na de levering blijft de familie een aanspreekpunt voor vragen of een extra exemplaar.
"""),
    ("FW", "Bruikleen en verhuur van apparatuur", """
Uitleenregistratie per klant|Je ziet wie welk apparaat heeft, sinds wanneer en wanneer het terug moet, zodat niets zoekraakt.
Borgsom innen|Bij het uitlenen wordt een borg vastgelegd en bij nette teruggave weer vrijgegeven.
Verhuurcontract opstellen|Per uitlening komt er een korte overeenkomst met de afspraken, zodat beide partijen weten waar ze aan toe zijn.
Retourcontrole bij inname|Bij teruggave wordt gecontroleerd of alles compleet en werkend is voordat de klant weg is.
Schade vastleggen bij teruggave|Krasjes of defecten worden met een foto vastgelegd, zodat duidelijk is wie waarvoor opdraait.
Verhuurkalender bijhouden|Alle uitleningen staan op een kalender, zodat je ziet wanneer welk apparaat vrij is.
Beschikbaarheid per apparaat|Per toestel is te zien of het thuis is, uit is geleend of in onderhoud staat.
Reserveapparatuur achterhouden|Een deel van het materiaal blijft thuis als achtervang, zodat een uitlening je eigen draaidag niet blokkeert.
Accessoiresets compleet maken|Per apparaat hoort een vaste set kabels en onderdelen die samen mee- en teruggaan.
Koffers en labels|Elk toestel heeft een eigen koffer met label, zodat onderdelen niet verwisseld raken.
Verzekering van verhuurd materiaal|Voor uitleen aan derden wordt geregeld wie de schade of het verlies draagt.
Levering en ophalen|Afspraken over brengen en halen staan vast, zodat de klant niet voor een gesloten deur staat.
Verpakking voor verzending|Een stevige verpakking met vulmateriaal, zodat het materiaal heel aankomt bij verzending.
Verhuurprijs per dag|Een duidelijke dagprijs per toestel, zodat de klant vooraf weet wat het kost.
Week- en weekendtarief|Een voordeliger tarief voor langere uitleningen, zodat klanten niet per losse dag afrekenen.
Late teruggave melden|Als materiaal te laat terugkomt krijg je een signaal, zodat je de volgende uitlening kunt redden.
Gebruikshandleiding meegeven|Een korte handleiding per toestel gaat mee, zodat de klant het apparaat goed gebruikt.
Inwerktijd voor de huurder|Bij complexe apparatuur wordt tijd ingeruimd om de huurder vooraf wegwijs te maken.
Schadehistorie per klant|Je ziet welke klanten eerder schade hadden, zodat je bij uitlening een extra check kunt doen.
Vervangend materiaal regelen|Als een verhuurd toestel uitvalt, wordt een vervanger geregeld zodat de klant door kan draaien.
"""),
    ("FX", "Onderhoud van camera's en objectieven", """
Onderhoudshistorie per camera|Per toestel staat wanneer het voor het laatst is nagekeken en wat er is gedaan.
Objectieven controleren op stof|Je ziet welke objectieven stof of vuil hebben en schoonmaak nodig hebben voor de volgende draaidag.
Backfocus afstellen|Het scherpstelpunt wordt precies afgesteld, zodat het beeld scherp blijft bij inzoomen.
Sensoren reinigen|De sensor wordt stofvrij gemaakt, zodat er geen vlekken in het beeld ontstaan.
Firmware van de camera bijwerken|De nieuwste software staat op het toestel, zodat bekende fouten verdwijnen en nieuwe functies werken.
Beeldstabilisatie controleren|De stabilisatie wordt getest, zodat trillingen niet ongemerkt in het materiaal sluipen.
Lensmount smeren|De vatting tussen camera en objectief wordt onderhouden, zodat het objectief soepel vastklikt.
Batterijen testen op capaciteit|Oude batterijen die hun lading snel verliezen worden opgespoord voordat ze een draaidag bederven.
Kabelbreuk opsporen|Kabels met een breuk of slecht contact worden gevonden, zodat het signaal niet halverwege wegvalt.
Droogkast voor vocht|Apparatuur wordt droog bewaard, zodat vocht geen schimmel of corrosie veroorzaakt.
Schimmel in objectief opsporen|Begin van schimmel in de lenzen wordt vroeg gezien, zodat een objectief nog te redden is.
Zoeker kalibreren|De zoeker geeft weer wat de sensor vastlegt, zodat je op het scherm vertrouwt wat je ziet.
Kleurverschil tussen lenzen|Je ziet of objectieven onderling van kleur verschillen, zodat je ze kunt matchen voor een draaidag.
Bijstellen na val of stoot|Na een val wordt het toestel nagekeken, zodat een verborgen afwijking niet in het beeld sluipt.
Onderhoudsinterval instellen|Per toestel staat wanneer het weer aan de beurt is, zodat onderhoud niet wordt vergeten.
Onderhoudsbon bijhouden|Elke beurt krijgt een bon met datum en werkzaamheden, zodat de historie compleet blijft.
Reparatie uitbesteden|Als iets niet zelf te verhelpen is, wordt de reparatie overgedragen met een duidelijke omschrijving.
Testopname na onderhoud|Na elke beurt wordt kort getest of het toestel weer goed presteert voordat het de kast in gaat.
Afdichtingen controleren|Rubbers en afdichtingen tegen water en stof worden gecontroleerd voordat je buiten draait.
Keuring voor draaidag|Vlak voor een belangrijke opdracht wordt het materiaal nagelopen, zodat er op de set geen verrassingen zijn.
"""),
    ("FY", "Energie en duurzame productie", """
Energieverbruik per draaidag|Je ziet hoeveel stroom een draaidag heeft gekost, zodat je bewuster kunt plannen.
Aggregaat versus accu|Een afweging welke stroombron per locatie het zuinigst en stilste is.
Oplaadstation op zonne-energie|Een mobiele laadplek op zonne-energie, zodat je op afgelegen locaties zonder netstroom kunt werken.
Stille stroomvoorziening|Een stroombron zonder lawaai, zodat het geluid van de opname schoon blijft.
Batterijen delen tussen toestellen|Batterijen die op meerdere toestellen passen worden gedeeld, zodat je minder hoeft mee te slepen.
Verbruik in het dagrapport|Het stroomverbruik van de dag staat in het rapport, zodat de klant ziet wat er is gebruikt.
Uitstoot per productie|Een berekening van de uitstoot van een productie, zodat je die kunt verantwoorden.
Groene stroom inkopen|Voor de vaste locatie wordt stroom uit hernieuwbare bronnen betrokken.
Energiezuinige verlichting|Led-verlichting in plaats van zware lampen, zodat je minder stroom vraagt voor hetzelfde licht.
Laadschema voor batterijen|Een schema dat batterijen oplaadt op momenten dat stroom het minst kost of het groenst is.
Afval scheiden op locatie|Resten worden ter plekke gescheiden, zodat er minder afval wordt afgevoerd.
Herbruikbare bekers en borden|Voor de crew wordt herbruikbaar servies gebruikt in plaats van wegwerpartikelen.
Digitaal in plaats van papier|Draaiboeken en lijsten staan digitaal, zodat er minder wordt geprint op locatie.
Materiaal huren in plaats van kopen|Voor een enkele klus wordt materiaal gehuurd, zodat je niet onnodig nieuwe spullen aanschaft.
Trein boven vliegtuig|Voor kortere afstanden wordt de trein gekozen, zodat de reisuitstoot flink lager uitvalt.
Elektrisch vervoer op locatie|Vervoer en transport op de set gebeuren elektrisch, zodat er geen uitlaatgassen bij de opname komen.
Batterijen hergebruiken|Afgedankte batterijen worden ingezameld en gerecycled in plaats van weggegooid.
Energieplan per productie|Vooraf een plan hoeveel stroom nodig is en waar die vandaan komt, zodat je niet op het laatste moment hoeft te schakelen.
Compensatie van uitstoot|Voor de uitstoot die overblijft wordt een compensatie geregeld, zodat de productie klimaatneutraal afsluit.
Duurzame leveranciers kiezen|Bij de keuze van leveranciers wordt meegewogen of ze zelf duurzaam werken.
"""),
    ("FZ", "Certificering en aantoonbaarheid", """
Certificaat van veilige opslag|Een verklaring dat het materiaal op een beveiligde plek ligt, zodat de klant dat zwart op wit heeft.
Aantoonbaarheid van back-ups|Je kunt laten zien dat elke back-up is gemaakt en gecontroleerd, niet alleen dat het de bedoeling was.
Kwaliteitskeurmerk op leveringen|Elke levering krijgt een keurmerk dat aan de afgesproken kwaliteit is voldaan.
Auditspoor van bewerkingen|Van elke handeling blijft vast wie het deed en wanneer, zodat het naderhand te controleren is.
Tijdstempel per handeling|Elke stap krijgt een tijdstempel, zodat de volgorde van gebeurtenissen onweerlegbaar vastligt.
Steekproef op het archief|Een steekproef controleert of willekeurige bestanden in het archief werkelijk aanwezig en intact zijn.
Verklaring van echtheid|Bij het materiaal hoort een verklaring dat het ongewijzigd is sinds de opname.
Certificering van de werkwijze|De manier van werken wordt vastgelegd en getoetst, zodat je kunt aantonen dat je het beheerst.
Bewijs van versleuteling|Je kunt aantonen dat het materiaal onderweg en in opslag versleuteld is geweest.
Logboek voor de accountant|Een logboek dat laat zien dat materiaal aantoonbaar is bewaard en geleverd voor de controle.
Aantoonbaar bewaarbeleid|Voor elke klant is vastgelegd hoe lang materiaal wordt bewaard en hoe dat wordt nageleefd.
Certificaat voor archiefopslag|Een verklaring dat het archief aan de eisen voldoet, zodat de klant gerust is over de bewaring.
Ononderbroken bewaring aantonen|Je kunt aantonen dat het materiaal zonder gaten bewaard is gebleven sinds de opname.
Keuring door een externe partij|Een buitenstaander beoordeelt de werkwijze en legt de uitkomst vast in een rapport.
Bewijs van bestandsintegriteit|Je kunt laten zien dat bestanden niet zijn aangetast, met een controle die de klant zelf kan narekenen.
Duplicaatcontrole aantonen|Je toont aan dat er geen dubbele of verwisselde bestanden in het archief zitten.
Aantoonbare bewaartermijn|Per bestand is te zien tot wanneer het bewaard blijft en wanneer het wordt opgeruimd.
Documentatie voor de verzekeraar|Bij schade kun je met vastgelegde gegevens aantonen wat er in huis was.
Aantoonbaar hergebruik van materiaal|Je kunt laten zien welk materiaal opnieuw is gebruikt en waar, zodat niets dubbel wordt gefactureerd.
Verklaring van tijdige levering|Per levering is vastgelegd dat deze binnen de afgesproken termijn is aangekomen.
"""),
    ("GA", "Verzekering en schade", """
Dekking per productie|Toont per opdracht welke verzekeringen meelopen, zodat je vooraf ziet wat wel en niet gedekt is.
Materieelverzekering per klus|Legt vast welke camera's en lenzen onder de lopende polis vallen en welke je apart moet dekken.
Aansprakelijkheid tijdens opname|Maakt zichtbaar hoe ver de aansprakelijkheidsdekking reikt als er op locatie iets misgaat.
Schadeformulier op locatie|Vult het schadeformulier al op de set in met datum, tijdcode en betrokkenen, zodat niets vergeten wordt.
Eigen risico per geval|Rekent per schadegeval het eigen risico mee in de kosten, zodat je niet voor verrassingen komt te staan.
Fotoreeks van de schade|Bewaart de foto's van de schade bij de melding, zodat de verzekeraar sneller kan beoordelen.
Schade aan gehuurd materiaal|Houdt bij wat je huurde en wat daaraan stukging, zodat de verhuurder correct wordt vergoed.
Diefstal direct melden|Zet de stappen klaar om een gestolen camera binnen de aangiftetermijn te melden.
Vervanger bij uitval|Zoekt bij uitval een gelijkwaardige camera of lens, zodat de draaidag niet stil komt te liggen.
Dronevlucht verzekerd|Controleert of de dronevlucht onder een geldige polis valt voordat je opstijgt.
Letsel van crewleden|Houdt bij welke ongevallenverzekering voor de crewleden geldt tijdens de draaidag.
Locatieschade vergoeden|Legt vast welke schade aan de locatie is ontstaan en hoe die netjes wordt vergoed.
Weerverzekering buitenopname|Dekt een buitenopname die door aanhoudende regen niet door kan gaan.
Annulering door ziekte|Toont wat vergoed wordt als een draaidag op het laatste moment afgezegd moet worden.
Polisdekking per land|Geeft per land aan of de apparatuur en crew daar gedekt zijn tijdens een buitenlandse klus.
Doorlooptijd van een claim|Laat zien hoe lang een schademelding gemiddeld onderweg is en waar hij blijft hangen.
Schadehistorie per productie|Verzamelt alle schadegevallen van een productie op één plek voor de eindevaluatie.
Waardebewijs voor vervoer|Maakt een overzicht van de dagwaarde van het materiaal dat onderweg is naar de klus.
Verzekeringsbewijs voor de klant|Levert op verzoek een bewijs van dekking dat de klant aan zijn eigen opdrachtgever kan tonen.
Premie per draaidag|Rekent de verzekeringspremie toe aan elke draaidag, zodat de kostprijs klopt.
"""),
    ("GB", "Contracten en voorwaarden", """
Opdrachtbevestiging genereren|Maakt van een geaccepteerde prijsopgave automatisch een opdrachtbevestiging die beide partijen ondertekenen.
Leveringsvoorwaarden meesturen|Voegt de algemene voorwaarden automatisch toe aan elke bevestiging, zodat ze nooit ontbreken.
Auteursrecht per levering|Legt vast wie de gebruiksrechten krijgt en voor welke periode, zodat daar later geen discussie over is.
Afspraken uit een mail halen|Haalt de gemaakte afspraken uit de mailwissel en zet ze om in een kort contract.
Wijzigingen in een contract|Houdt bij welke versie van het contract is getekend en wat er daarna nog is veranderd.
Geheimhouding bij klanten|Laat een geheimhoudingsverklaring per productie tekenen als de klant dat eist.
Looptijd van een overeenkomst|Bewaakt wanneer een doorlopende overeenkomst afloopt en dat je op tijd kunt verlengen of opzeggen.
Onderaanneming vastleggen|Legt de afspraken met een ingehuurde freelancer op papier vast voordat de klus begint.
Meerwerk schriftelijk bevestigen|Zet extra opdrachten die tijdens het draaien opduiken om in een getekende aanvulling.
Opzegtermijn bewaken|Rekent uit tot welke datum je een opdracht nog kosteloos kunt afzeggen.
Modelcontract per klantsoort|Houdt per type klant een eigen modelcontract klaar, zodat je niet elke keer opnieuw begint.
Handtekening digitaal ophalen|Stuurt het contract digitaal ter ondertekening rond en bewaart de getekende versie.
Eigendom van het materiaal|Maakt duidelijk dat de ruwe bestanden eigendom blijven van Werdens Media tenzij anders afgesproken.
Exclusiviteit per regio|Legt vast of een klant exclusief recht krijgt in een bepaald gebied en voor hoe lang.
Boete bij te late levering|Maakt de gevolgen inzichtelijk als een levering door eigen toedoen te laat komt.
Afspraken rond archiefmateriaal|Regelt wat er met oud materiaal gebeurt als de samenwerking met een klant stopt.
Vertrouwelijkheid van beelden|Spreekt af welke beelden niet openbaar mogen worden gemaakt voordat de klant ze heeft gezien.
Verlenging van een raamcontract|Herinnert op tijd aan een raamovereenkomst die verlengd of herzien moet worden.
Algemene voorwaarden actualiseren|Meldt wanneer de eigen voorwaarden verouderd zijn en een revisie nodig hebben.
Contracten per klant terugvinden|Zoekt het actieve contract van een klant in seconden op, ook als er meerdere versies zijn.
"""),
    ("GC", "Prijsopgave en facturatie", """
Prijsopgave uit draaischema|Rekent het draaischema om in een prijsopgave met dagtarief, materiaal en reistijd per regel.
Staffel per dagtarief|Past een korting toe zodra het aantal draaidagen een afgesproken drempel overschrijdt.
Meerwerk los factureren|Zet extra werk dat buiten de opdracht viel op een aparte factuurregel met eigen omschrijving.
Deelfactuur bij tussenstap|Factureert een deel van het bedrag zodra een tussenstap is opgeleverd, nog voor de eindoplevering.
Betalingstermijn bewaken|Houdt per factuur bij hoeveel dagen de klant nog heeft om te betalen en seint je op tijd.
Herinnering voor openstaand bedrag|Stelt een vriendelijke herinnering op als een factuur de vervaldatum heeft gepasseerd.
Btw per land|Kiest het juiste btw-tarief of de verleggingsregel afhankelijk van het land van de klant.
Offerte naast factuur leggen|Vergelijkt wat je aanbood met wat je factureert, zodat er geen posten ontbreken of dubbel staan.
Kostprijs van een klus|Rekent materiaal, uren en reiskosten bij elkaar op zodat je de werkelijke kostprijs kent.
Marge per opdracht|Toont wat een klus opleverde nadat alle kosten eraf zijn, zodat je weet welke klanten lonen.
Vaste prijs of nacalculatie|Geeft aan of je een klus op vaste prijs of op nacalculatie hebt aangenomen en rekent het juiste af.
Factuur met tijdcode-overzicht|Voegt een overzicht van de geleverde bestanden met tijdcode toe aan de factuur.
Voorschot voor materiaalhuur|Vraagt een voorschot voor de huur van materiaal voordat je kosten maakt.
Valutafactuur in euro|Rekent een factuur in vreemde valuta om naar euro tegen de dagkoers.
Creditfactuur bij correctie|Maakt een creditfactuur aan als een eerdere factuur te hoog of fout was.
Prijsopgave in meerdere varianten|Levert twee of drie prijsvarianten met verschillend budget naast elkaar in één document.
Nakosten na de levering|Houdt werk bij dat na de oplevering nog is gedaan en dat op een volgende factuur komt.
Omschrijving per factuurregel|Schrijft elke regel zo uit dat de klant zonder uitleg begrijpt waar de kosten vandaan komen.
Verzamelde maandfactuur|Bundelt meerdere kleine klussen van één klant in één overzichtelijke maandfactuur.
Kortingsafspraak per klant|Onthoudt de afgesproken korting van een klant en past die automatisch toe bij nieuwe opdrachten.
"""),
    ("GD", "Urenregistratie en doorbelasten", """
Uren per persoon per klus|Schrijft per crewlid en per opdracht de gewerkte uren op, zodat doorbelasten achteraf zonder discussie gaat.
Klokken bij aankomst|Start de tijdmeting zodra een crewlid op locatie aankomt en stopt bij het vertrek.
Meeruren na middernacht|Telt uren na middernacht als overwerk mee tegen het afgesproken tarief.
Reisuren versus werkuren|Maakt onderscheid tussen reistijd en werktijd, zodat elk tegen het juiste tarief wordt doorbelast.
Wachttijd op locatie|Registreert wachttijd apart, zodat je kunt aantonen waarom een dag langer duurde dan gepland.
Doorbelasten per klant|Zet de geregistreerde uren om naar de klant die ervoor betaalt, met één klik op een overzicht.
Urenoverzicht per week|Vat alle gewerkte uren per week samen per persoon en per project.
Vergeten uren aanvullen|Waarschuwt als een dag geen uren heeft en laat ze alsnog eenvoudig invoeren.
Nacalculatie tegen offerte|Zet de gewerkte uren naast de begrote uren zodat je ziet waar de klus uitliep.
Freelancers laten invoeren|Laat ingehuurde krachten hun eigen uren invoeren die jij vervolgens goedkeurt.
Uren koppelen aan een factuur|Neemt goedgekeurde uren direct over op de factuur van de betreffende klant.
Overwerktarief na acht uur|Rekent vanaf een afgesproken grens een hoger tarief voor de gewerkte uren.
Productieve uren meten|Toont welk deel van de dag echt aan draaien en monteren is besteed en welk deel aan randzaken.
Uren per afdeling|Groepeert de geregistreerde uren per afdeling zodat je de inzet per team ziet.
Verlof en vrije dagen|Houdt naast werkuren ook vakantie en verlof bij zodat de totalen kloppen.
Urenstaat exporteren|Exporteert de uren per persoon naar een overzicht dat naar de loonadministratie kan.
Reiskosten per rit|Registreert de gereden kilometers en reiskosten per rit zodat ze doorbelast kunnen worden.
Doorbelasten van derden|Houdt bij welke kosten voor derden je voorschoot en aan welke klant ze toebehoren.
Budgetbewaking per klus|Waarschuwt zodra de geboekte uren het afgesproken budget van een klus naderen.
Uren goedkeuren voor facturatie|Laat een verantwoordelijke de uren controleren voordat ze op een factuur belanden.
"""),
    ("GE", "Planning van mensen en middelen", """
Crew bij elkaar zoeken|Stelt uit de beschikbare mensen een team samen dat past bij de aard en de duur van de klus.
Bezetting per camera|Toont welke camera op welke dag door wie wordt bediend en waar nog een gat zit.
Dubbele inzet voorkomen|Waarschuwt als iemand op twee klussen tegelijk is ingeplant.
Materiaal reserveren|Houdt bij welk materiaal op welke dag al vergeven is zodat je niet twee keer hetzelfde belooft.
Back-up voor een sleutelrol|Wijst standaard een vervanger aan voor de belangrijkste rol op een draaidag.
Beschikbaarheid van freelancers|Laat in één oogopslag zien welke freelancers in een bepaalde week nog vrij zijn.
Rijtijd tussen opnamelocaties|Rekent de rijtijd tussen twee opnamelocaties mee zodat de planning realistisch blijft.
Rusttijd tussen draaidagen|Bewaakt de verplichte rust tussen twee draaidagen zodat niemand overbelast raakt.
Materiaal naar de set rijden|Plant wie het materiaal ophaalt, wegbrengt en weer terugzet.
Weekoverzicht per teamlid|Toont elk teamlid in één week zijn eigen opdrachten, locaties en tijdstippen.
Piekmomenten vooruitzien|Markeert weken waarin te veel klussen samenkomen zodat je op tijd kunt schuiven.
Opnamelocatie toewijzen|Koppelt een locatie aan een dag en laat zien of die locatie al dubbel geboekt is.
Noodplan bij uitval|Houdt een korte lijst klaar van wie je kunt bellen als iemand op het laatste moment afhaakt.
Inzetbaarheid per vaardigheid|Filtert de crew op wie een bepaalde rol of techniek beheerst voordat je iemand inplant.
Materiaaltekort voorspellen|Waarschuwt als op een dag meer camera's nodig zijn dan er beschikbaar zijn.
Meerdere ploegen op één dag|Plant een ochtend- en een middagploeg naast elkaar op dezelfde productie.
Reisplanning voor de crew|Zet vertrektijden en verzamelplaatsen per draaidag op een rij voor het hele team.
Materiaal onderhoud inplannen|Reserveert tijd voor onderhoud zodat een camera niet op een draaidag ineens wegvalt.
Wissel van materiaal tussen klussen|Plant het moment waarop een lens of body van de ene naar de andere klus verhuist.
Drukte per maand bekijken|Toont per maand hoeveel mensen en camera's gemiddeld nodig zijn zodat je op tijd bijstuurt.
"""),
    ("GF", "Vaardigheden en bijscholing van het team", """
Vaardigheden per persoon|Legt per teamlid vast welke camera's, software en rollen diegene zelfstandig beheerst.
Opleidingsplan per jaar|Zet per teamlid op een rij welke cursus of training in het komende jaar past.
Bewijs van een training|Bewaart certificaten en bewijzen van gevolgde trainingen per persoon.
Wie mag de drone vliegen|Houdt bij wie de vereiste bevoegdheid heeft om een droneopname te mogen uitvoeren.
Nieuwe camera aanleren|Zet een korte leertaak klaar voor wie met een nieuw cameramodel moet leren werken.
Kennis delen binnen het team|Koppelt een ervaren kracht aan een beginner voor een dag meelopen op de set.
Vaardigheidsgraad per rol|Toont per rol hoe zelfstandig iemand werkt, van meekijken tot volledig zelfstandig.
Gaten in het team zien|Waarschuwt als een bepaalde vaardigheid maar bij één persoon aanwezig is.
Monteersoftware bijhouden|Houdt bij wie welke montagesoftware beheerst en wie nog bijgeschoold moet worden.
Feedback na een draaidag|Laat de ploeg na een klus kort noteren wat goed ging en wat beter kan.
Oefenopdracht voor beginners|Zet een eenvoudige oefenklus klaar waarmee een nieuwkomer ervaring opdoet.
Cursusbudget per teamlid|Houdt bij hoeveel ruimte er per persoon is voor scholing en wat daarvan al is gebruikt.
Specialisme in kaart brengen|Markeert wie uitblinkt in licht, geluid, kleur of montage zodat je gericht kunt inzetten.
Veiligheidscursus herinneren|Seint wanneer een verplichte veiligheidstraining of herhaling weer aan de orde is.
Talent van buiten aannemen|Houdt bij welke vaardigheden ontbreken zodat je gericht naar nieuwe mensen kunt zoeken.
Leerdoel per kwartaal|Koppelt een concreet leerdoel aan elk kwartaal zodat bijscholing niet blijft liggen.
Vaardigheid toetsen na de cursus|Controleert met een korte praktijkproef of een gevolgde cursus ook echt is blijven hangen.
Kennisdeling vastleggen|Bewaart de tips en werkwijzen die het team onderling deelt op één plek.
Doorgroei van een teamlid|Laat zien welke stappen iemand nog moet zetten om een zwaardere rol te mogen doen.
Vaardigheden naast de planning|Waarschuwt bij het inplannen als iemand wordt gevraagd iets te doen dat diegene nog niet beheerst.
"""),
    ("GG", "Veiligheid op de set", """
Veiligheidsbriefing vooraf|Geeft voor de draaidag een korte veiligheidsinstructie die het hele team moet kennen.
Risico's vooraf inventariseren|Zet voor elke locatie op een rij welke risico's er zijn en hoe je ze beperkt.
Kabelmatten op de set|Herinnert aan het afdekken van kabels zodat niemand struikelt over een stroomlijn.
Afzetting van het opnamevlak|Plant hoe het draaigebied wordt afgezet zodat publiek of verkeer op afstand blijft.
Verkeersregelaar aanvragen|Regelt op tijd een verkeersregelaar als er op of langs de weg wordt gedraaid.
Veiligheid op hoogte|Legt de afspraken vast voor het werken op een steiger, kraan of dak.
Veilig hijsen en tillen|Toont hoe zwaar materiaal veilig wordt getild of verplaatst om rugklachten te voorkomen.
Persoonlijke bescherming|Houdt bij wie beschermende kleding, schoenen of gehoorbescherming nodig heeft op de set.
Noodnummer op de set|Zet de dichtstbijzijnde hulpdiensten en contactpersonen op een kaart die iedereen ziet.
Rook en vuur vermijden|Spreekt af hoe je omgaat met rookmachines en vuurwerk zodat de brandweer niet nodig is.
Lawaai op de set beperken|Meet het geluidsniveau zodat de crew gehoorbescherming draagt waar het te hard wordt.
Nachtwerk veilig regelen|Zet extra verlichting en afspraken klaar voor opnames in het donker.
Eerste hulp op locatie|Houdt bij wie een EHBO-diploma heeft en waar de verbandtrommel staat.
Checklist voor het opbouwen|Loopt voor het draaien een vaste veiligheidschecklist langs voordat de camera aan gaat.
Werken in slecht weer|Geeft afspraken bij onweer, harde wind of gladheid zodat het draaien veilig stopt op tijd.
Gevaarlijke locaties markeren|Wijst op de set de plekken aan waar extra opgelet moet worden, zoals randen en putten.
Incident op de set vastleggen|Registreert een bijna-ongeval direct zodat je de oorzaak later kunt wegnemen.
Veiligheid bij publiek|Spreekt af hoe je met omstanders en figuranten omgaat zodat niemand in gevaar komt.
Batterijen veilig laden|Zet laadplekken neer waar brandgevaar en kortsluiting beperkt blijven.
Afsluitende veiligheidsronde|Loopt aan het eind van de dag alles na zodat de locatie veilig wordt achtergelaten.
"""),
    ("GH", "Reizen en werken in het buitenland", """
Documenten voor de reis|Houdt per crewlid bij welk paspoort, visum of werkvergunning nodig is voor het land van bestemming.
Aangifte van apparatuur|Maakt een lijst van de meegenomen camera's en lenzen die bij de douane aangifte vereisen.
Carnet voor tijdelijk gebruik|Regelt het document waarmee professioneel materiaal tijdelijk een land in en uit mag.
Invoerrechten voorzien|Rekent vooraf uit welke heffingen kunnen gelden als materiaal langer blijft dan toegestaan.
Lokale regels voor filmen|Zet per land op een rij of je een vergunning nodig hebt om op straat te draaien.
Stroom en stekkers|Geeft per bestemming welke stekker en spanning gelden zodat je materiaal niet uitvalt.
Tijdsverschil in de planning|Rekent het tijdsverschil mee zodat afspraken met het thuisfront kloppen.
Lokale crew inschakelen|Zoekt in het buitenland een betrouwbare ploeg die de taal en gewoonten kent.
Bagage bij de luchtvaart|Checkt de regels van de luchtvaartmaatschappij voor het vervoer van camera's en batterijen.
Noodcontact in het buitenland|Zet het adres en nummer van de ambassade en een lokale contactpersoon klaar.
Budget voor de buitenlandreis|Rekent vlucht, verblijf en dagvergoeding bij elkaar op voordat je de klus aanneemt.
Tolk ter plaatse regelen|Koppelt een tolk of contactpersoon aan de draaidagen in een anderstalig gebied.
Weersverwachting per regio|Toont het verwachte weer op de opnamelocatie zodat je materiaal en kleding aanpast.
Verzekering voor de reis|Controleert of de zakelijke reis en de apparatuur voor dit land gedekt zijn.
Materiaal vervoeren als vracht|Regelt het transport van zware apparatuur als vracht in plaats van als handbagage.
Tijdzone van de klant|Laat zien hoe laat het bij de klant is als jij belt of een bestand stuurt.
Verboden apparatuur checken|Waarschuwt voor zenders, drones of accu's die in een land niet zijn toegestaan.
Verblijf dicht bij de locatie|Zoekt een onderkomen op korte afstand van de opnamelocatie om reistijd te sparen.
Verklaring voor de douane|Vult een korte verklaring in dat het materiaal na de klus weer wordt meegenomen.
Terugreis ruim plannen|Houdt marge voor de terugreis zodat een vertraagde vlucht de montage niet in gevaar brengt.
"""),
    ("GI", "Meertaligheid en tolken", """
Tolk bij de briefing|Regelt een tolk bij de startbespreking zodat de ploeg de opdracht echt begrijpt.
Opdracht in twee talen|Levert de opdrachtomschrijving in de taal van de klant en in het Nederlands naast elkaar.
Interview in eigen taal|Laat een geïnterviewde in zijn eigen taal spreken en vertaalt dat later netjes na.
Tolk of stem voor de klant|Kiest tussen een live tolk en een ingesproken stem bij anderstalige klanten.
Twee talen in ondertitels|Maakt ondertitels in twee talen zodat dezelfde levering voor twee markten werkt.
Vertaling van de rapportage|Zet het klantverslag om naar de taal van de klant voordat het de deur uit gaat.
Tolk per dagdeel boeken|Houdt bij welke tolk op welk dagdeel aanwezig moet zijn en wat dat kost.
Vaktermen in het Engels|Geeft een korte lijst met de Engelse woorden voor de gebruikte techniek zodat de crew meepraat.
Klantgesprek in eigen taal|Bereidt een gesprek voor waarin je de klant in zijn eigen taal te woord staat.
Tolk bij de montage|Zet een tolk in bij de montage als de klant de ruwe beelden in een andere taal bespreekt.
Spraakbericht ondertitelen|Zet gesproken berichten van de klant om in leesbare tekst in het Nederlands.
Talenregister per klant|Onthoudt in welke taal elke klant wordt geholpen zodat je niet telkens opnieuw vraagt.
Meertalige setaanwijzingen|Geeft de belangrijkste aanwijzingen op de set kort in twee talen weer.
Vertaling voor het contract|Laat een contract of bevestiging vertalen voordat een anderstalige klant tekent.
Tolk met vakervaring|Zoekt bij voorkeur een tolk die de mediawereld kent zodat de vertaling klopt.
Taalwissel in de ondertitel|Toont in de ondertitel welke taal wordt gesproken als er meerdere talen door elkaar lopen.
Uitspraak van namen checken|Noteert hoe namen en plaatsen in de andere taal worden uitgesproken voor de voice-over.
Tolk nodig of niet|Geeft per opdracht aan of de klant genoeg heeft aan Engels of dat er echt een tolk nodig is.
Meertalige projectmap|Houdt de bestanden en mappen in de taal van de klant zodat die zelf kan terugzoeken.
Vertrouwelijke tolkafspraak|Laat een tolk een geheimhoudingsverklaring tekenen als er gevoelige gesprekken worden vertaald.
"""),
    ("GJ", "Meerdere vestigingen en vestigingsbrede afspraken", """
Afspraken voor alle vestigingen|Legt één werkwijze vast die op elke locatie hetzelfde werkt zodat niets per vestiging verschilt.
Materiaal tussen vestigingen|Houdt bij welk materiaal van de ene vestiging tijdelijk bij een andere staat.
Wie werkt waar|Toont welke medewerkers op welke vestiging zijn ingeroosterd en waar ruimte is.
Tarieven gelijk houden|Zorgt dat dezelfde klus bij elke vestiging tegen hetzelfde tarief wordt aangeboden.
Klant volgt de vestiging|Zorgt dat een klant bij elke vestiging dezelfde gegevens en geschiedenis ziet.
Voorraad over vestigingen|Toont hoeveel van een artikel op elke locatie ligt voordat je iets belooft.
Uitwisseling van personeel|Plant een medewerker tijdelijk op een andere vestiging zonder de uren te verliezen.
Eén planning voor alle locaties|Bundelt de draaischema's van alle vestigingen in één overzicht tegen dubbele boekingen.
Centrale inkoop|Koopt materiaal en verbruiksgoederen voor alle vestigingen samen in tegen een betere prijs.
Vestiging herkennen aan nummer|Geeft elke vestiging een eigen code zodat facturen en leveringen eenduidig te herleiden zijn.
Rapportage per locatie|Toont per vestiging het aantal klussen en de omzet zodat je ze kunt vergelijken.
Overdracht bij wisseling|Legt vast wat er wordt overgedragen als een klus van de ene naar de andere vestiging gaat.
Gedeelde klantendatabase|Laat alle vestigingen dezelfde klantgegevens gebruiken zonder dubbele of tegenstrijdige invoer.
Kwaliteit gelijk per vestiging|Toetst of elke locatie dezelfde kwaliteitseisen voor levering aanhoudt.
Contactpersoon per vestiging|Wijst per locatie een vaste aanspreekpersoon aan voor klanten en leveranciers.
Gedeelde voorraadlocaties|Maakt zichtbaar welke voorraad centraal staat en welke per vestiging apart ligt.
Transport tussen locaties|Plant het vervoer van materiaal en goederen tussen de vestigingen op vaste momenten.
Eén administratie voor allen|Voert de boekhouding van alle vestigingen samen zodat de cijfers optelbaar blijven.
Vestigingsbrede afspraken wijzigen|Past een regel in één keer aan voor alle locaties zodat niemand een oude versie gebruikt.
Openingstijden per locatie|Toont wanneer welke vestiging open is zodat klanten en crew op het juiste adres staan.
"""),
    ("GK", "Onderaannemers en ingeleend personeel", """
Freelancers inplannen|Zet beschikbare cameramensen en monteurs op een kalender, zodat je per draaidag direct ziet wie er vrij is.
Inhuur per dag registreren|Leg per losse kracht de gewerkte dagdelen vast, zodat de factuur aan het eind van de maand klopt.
Vergoeding per functie|Koppel een uurtarief aan elke functie, zodat inhuur automatisch het juiste bedrag oplevert.
Afspraken met ZZP vastleggen|Leg per opdracht de gemaakte afspraken met een freelancer vast, zodat er later geen discussie ontstaat.
Toegang voor externen beperken|Geef ingeleend personeel alleen toegang tot de mappen van hun eigen opdracht.
Ingehuurde monteur koppelen|Wijs een externe monteur aan een project toe, zodat zijn werkuren en leveringen bij dat project horen.
Onderaannemer per klant|Zet vaste onderaannemers bij een klant, zodat je weet wie het materiaal van die klant kent.
Beschikbaarheid doorgeven|Laat freelancers zelf hun vrije dagen opgeven, zodat je planning altijd actueel blijft.
Uurtarief historie|Bewaar oude tarieven per persoon, zodat je ziet welk tarief bij een oude factuur hoorde.
Inhuur begroten|Reken vooraf uit wat het huren van een ploeg voor een klus ongeveer kost.
Verklaring van opdracht|Genereer per inhuurkracht een opdrachtbevestiging die hij digitaal kan ondertekenen.
Vergunning en legitimatie|Houd bij welke losse krachten hun legitimatie en werkvergunning op orde hebben.
Pool vaste gezichten|Bewaar een lijst met vertrouwde freelancers die je met een klik opnieuw inzet.
Beoordeling na de klus|Laat de opdrachtgever na een draaidag kort beoordelen hoe de ingeleende kracht het deed.
Uitbetaling volgen|Toon per losse kracht wat al is uitbetaald en wat nog openstaat.
Vaste crews samenstellen|Stel vaste combinaties van cameraman en geluidsman samen die vaker samenwerken.
Inleen via uitzendbureau|Registreer welke krachten via een uitzendbureau komen, zodat je hun facturen herkent.
NDA digitaal ondertekenen|Laat externe krachten vooraf een geheimhoudingsverklaring digitaal ondertekenen.
Opzegtermijn van onderaannemers|Waarschuwt op tijd als de afgesproken opzegtermijn met een ingeleende kracht of onderaannemer bijna ingaat.
Ervaring per klant|Toon welke freelancers al eerder voor een klant hebben gewerkt.
"""),
    ("GL", "Koppelingen met agenda en mail", """
Draaidag in agenda zetten|Zet een geplande draaidag met een handeling in de agenda van het hele team.
Mail als opdracht inlezen|Lees een opdrachtbevestiging uit de mail en maak er direct een project van.
Agenda van de klant zien|Toon vrije momenten van de klant uit zijn agenda, zodat je meteen een datum prikt.
Leverdatum terug in mail|Stuur automatisch een mail zodra de levering van een project klaarstaat.
Afspraak koppelen aan project|Koppel een agendapunt aan een project, zodat notulen en bestanden bij elkaar staan.
Bevestiging per mail|Verstuur na het inplannen van een draaidag automatisch een bevestiging naar alle betrokkenen.
Herinnering voor de draaidag|Stuur de ploeg een dag voor de opname een mail met tijd, locatie en aandachtspunten.
Bijlagen uit mail bewaren|Haal bijlagen uit een inkomende mail en zet ze in de juiste projectmap.
Mailadres per klant|Bewaar per klant de juiste contactadressen, zodat leveringen nooit naar de verkeerde gaan.
Uitnodiging met locatie|Voeg bij een agenda-uitnodiging direct het adres en de contactpersoon van de locatie toe.
Terugkoppeling na levering|Vraag de klant per mail om een korte reactie nadat het materiaal is geleverd.
Mailtaken aanmaken|Verander een mail met een verzoek in een taak die op de juiste dag opduikt.
Agenda en planning gelijk|Houd de projectplanning en de agenda automatisch met elkaar in de pas.
Verzendlijst per productie|Beheer per productie wie de tussenstanden en leveringen per mail ontvangt.
Draaiboek als bijlage|Stuur het draaiboek automatisch mee met de uitnodiging voor de opnamedag.
Ongelezen opdrachten|Toon in een overzicht welke opdrachtmails nog geen project zijn geworden.
Antwoord met sjabloon|Beantwoord veelvoorkomende klantvragen met een kant-en-klaar mailtje.
Agenda delen met ploeg|Deel de draaiagenda met de hele ploeg, zodat iedereen zijn eigen dagen ziet.
Leveringsbewijs mailen|Mail de klant na de levering een overzicht met wat er precies is opgeleverd.
Feestdagen in planning|Houd rekening met feestdagen en sluitingsdagen bij het plannen van draaidagen.
"""),
    ("GM", "Automatisering en regels", """
Regel bij inname starten|Laat een vaste reeks stappen automatisch lopen zodra een kaart wordt ingelezen.
Voorwaarde per klant|Stel per klant in welke stappen altijd moeten gebeuren, zodat niemand ze vergeet.
Automatische mapnaam|Bouw de mapnaam van een project automatisch op uit datum, klant en opdracht.
Kaart leegmaken na kopie|Wis een kaart pas automatisch als de kopie volledig is gecontroleerd.
Werkstroom per opdrachttype|Kies een opdrachttype en laat de bijbehorende stappen automatisch klaarzetten.
Regel testen vooraf|Draai een nieuwe regel eerst op een kaart, zodat je ziet wat hij doet voor hij overal geldt.
Tijdgestuurde taken|Laat vaste klussen zoals back-ups op een vast tijdstip vanzelf beginnen.
Waarschuwing bij afwijking|Krijg bericht zodra een automatische stap niet volgens plan verloopt.
Regels tijdelijk uitzetten|Zet een automatische regel even uit zonder hem te verwijderen.
Meerdere regels combineren|Laat een reeks regels na elkaar lopen als een werkstroom.
Regel per bestandstype|Laat bepaalde bestanden automatisch een andere behandeling krijgen dan de rest.
Nieuwe kaart herkennen|Begin automatisch met inlezen zodra een onbekende kaart in de lezer verschijnt.
Standaardwaarden invullen|Vul velden zoals klant en cameraman automatisch in op basis van de opdracht.
Bestanden automatisch hernoemen|Hernoem bestanden volgens een vaste afspraak, zodat alles dezelfde naamgeving krijgt.
Regelgeschiedenis bekijken|Zie terug welke automatische stappen op een project zijn uitgevoerd.
Werkstroom kopiëren|Neem een bestaande werkstroom over voor een nieuwe klant en pas alleen de details aan.
Drempel voor actie|Laat een regel pas ingrijpen als iets een ingestelde grens overschrijdt.
Seizoensgebonden regels|Laat de software in drukke periodes automatisch andere standaardstappen kiezen.
Handmatige tussenstap|Voeg een moment in waarop iemand moet goedkeuren voor de regel verdergaat.
Automatisering per medewerker|Bepaal per medewerker welke automatische handelingen hij mag laten lopen.
"""),
    ("GN", "Meldingen en kanalen", """
Melding op de telefoon|Krijg een berichtje op je telefoon zodra een langdurige inname klaar is.
Kanaal per onderwerp|Stuur meldingen over leveringen naar een ander kanaal dan die over storingen.
Stille uren instellen|Zet meldingen buiten werktijd uit, zodat je in je vrije tijd niet gestoord wordt.
Melding bij vastloper|Krijg direct bericht als een kaart tijdens het inlezen niet verder komt.
Samenvatting per dag|Ontvang aan het eind van de dag een overzicht met alles wat is gebeurd.
Alarm bij schijf vol|Waarschuw ruim voordat een archiefschijf vol raakt.
Klant automatisch berichten|Laat de klant automatisch een berichtje krijgen als zijn materiaal klaar is.
Wie krijgt wat|Stel per melding in welke personen of groepen hem ontvangen.
Melding met knop|Voeg aan een melding een knop toe om de taak direct af te vinken.
Herinnering bij openstaand werk|Herinner de verantwoordelijke als een taak te lang blijft liggen.
Storing melden aan ICT|Stuur een melding naar de systeembeheerder zodra apparatuur uitvalt.
Meldingen bundelen|Groepeer losse berichten over hetzelfde project tot een melding.
Prioriteit in de melding|Geef een melding een kleur of label mee, zodat je ziet wat eerst moet.
Wekelijkse stand van zaken|Ontvang elke week een kort bericht met de voortgang van alle lopende projecten.
Melding bij goedkeuring|Krijg bericht zodra een klant een levering heeft goedgekeurd.
Eigen meldingsregel|Bepaal zelf bij welke gebeurtenis je een bericht wilt ontvangen.
Melding doorgestuurd|Stuur een melding automatisch door naar een collega als jij niet reageert.
Ontvangst laten bevestigen|Laat een melding terugmelden dat hij gezien is, zodat niemand iets mist.
Melding bij nieuwe opdracht|Krijg bericht zodra er een nieuwe opdracht via het portaal binnenkomt.
Kanaal testen|Stuur een testmelding om te controleren of een kanaal goed werkt.
"""),
    ("GO", "Stuurinformatie voor het management", """
Dashboard met kerncijfers|Toon op een scherm hoeveel kaarten, uren en leveringen er deze maand zijn.
Omzet per klant|Laat zien welke klanten het meeste omzet opleveren en welke achterblijven.
Doorlooptijd meten|Toon hoe lang een project gemiddeld duurt van inname tot levering.
Bezettingsgraad monteurs|Laat zien hoeveel van de beschikbare montagetijd daadwerkelijk is gevuld.
Openstaande facturen|Toon in een oogopslag welke facturen nog betaald moeten worden.
Groei per kwartaal|Vergelijk de omzet en het aantal opdrachten met het vorige kwartaal.
Marge per productie|Toont per productie wat er is gefactureerd en wat de kosten waren, zodat de leiding ziet waar het geld blijft.
Voorraad camerakaarten|Laat zien hoeveel vrije kaarten er nog zijn voor de komende draaidagen.
Drukte per maand|Toon in welke maanden het drukst wordt, zodat je op tijd personeel regelt.
Rendement per medewerker|Laat zien hoeveel werk iemand afrondt in verhouding tot de kosten.
Leveringen op tijd|Toon welk deel van de leveringen op tijd bij de klant was.
Kosten van inhuur|Laat zien hoeveel er per maand aan ingeleend personeel wordt uitgegeven.
Topklanten en risico|Wijs de klanten aan waar te veel omzet van afhankelijk is.
Uitgesplitst per dienst|Splits de cijfers uit naar inname, montage en levering.
Verloop van opdrachten|Toon hoeveel opdrachten er in elke fase van het traject zitten.
Klachten en herstelwerk|Laat zien hoeveel werk er nodig was om fouten te herstellen.
Export voor de boekhouding|Download de kerncijfers als bestand voor de boekhouder.
Doelen per jaar|Zet jaardoelen naast de werkelijke cijfers, zodat je ziet of je op koers ligt.
Kosten per geredde kaart|Toon wat het herstellen van beschadigde kaarten gemiddeld kost.
Signaal bij terugval|Waarschuw het management als een cijfer onverwacht daalt.
"""),
    ("GP", "Zoeken en terugvinden over alles", """
Zoeken over alle bestanden|Doorzoek in een keer alle projecten, kaarten en documenten op elk woord.
Filteren op tijdcode|Vindt een fragment terug aan de hand van de tijdcode die erbij hoorde, ook in een langere opname.
Zoeken op klant en datum|Filter alles van een klant binnen een periode met twee klikken.
Zoeken in ondertitels|Vind terug wat er in een gesprek gezegd is via de uitgeschreven tekst.
Zoeken op gezicht|Zoek beeldmateriaal terug waarin een bepaalde persoon voorkomt.
Filteren op opnamelocatie|Toont alleen de opnames die op dezelfde plek zijn gemaakt, met de naam van die plek erbij.
Zoeken in mail en notulen|Doorzoek ook de bijbehorende mails en notulen, niet alleen de bestanden.
Zoeken op camera|Vind alle opnames die met een bepaalde camera zijn gemaakt.
Laatste zoekopdrachten|Bewaart je laatste zoekopdrachten, zodat je een eerdere selectie met één klik opnieuw uitvoert.
Zoekresultaat verfijnen|Beperk een zoekresultaat stap voor stap tot je precies het juiste overhoudt.
Vinden in prullenbak|Zoek ook in verwijderde bestanden, zodat iets toch terug te halen is.
Zoeken op kaartnummer|Typ een kaartnummer en zie direct bij welk project die kaart hoort.
Zoeken op medewerker|Vind terug wie een bepaald project heeft ingelezen of gemonteerd.
Filteren op onderwerp|Zoekt op trefwoorden die aan materiaal zijn gehangen, ook als je de bestandsnaam niet meer weet.
Opgeslagen zoekopdracht|Bewaar een zoekopdracht die je vaak gebruikt als vast filter.
Zoeken in oude banden|Doorzoek de beschrijvingen van gearchiveerd bandmateriaal.
Zoeken op muziek|Vind fragmenten terug via de muziek die eronder zit.
Filteren op lengte|Filtert het materiaal op lengte, bijvoorbeeld alles onder een minuut of juist alleen de lange opnames.
Zoekgeschiedenis delen|Laat een collega jouw zoekresultaat openen met een link.
Zoeken zonder naam te weten|Vind materiaal terug ook als je de bestandsnaam niet meer weet.
"""),
    ("GQ", "Versies en geschiedenis van bestanden", """
Vorige versie terugzetten|Zet een eerdere versie van een bestand terug als de nieuwste niet goed is.
Wie wijzigde wat|Zie per bestand wie het voor het laatst heeft aangepast en wanneer.
Wijzigingen naast elkaar|Vergelijk twee versies van een montage zodat je ziet wat er is veranderd.
Versienummer per levering|Geef elke levering aan de klant een eigen versienummer mee.
Oude versie bewaren|Bewaar automatisch de vorige versie voordat een nieuwe wordt opgeslagen.
Tijdstempel per versie|Toon bij elke versie het exacte moment waarop hij is gemaakt.
Concept en definitief scheiden|Houd werkversies gescheiden van wat daadwerkelijk naar de klant gaat.
Versiegeschiedenis exporteren|Download de hele geschiedenis van een bestand als overzicht.
Terug naar een moment|Zet een heel project terug naar hoe het er op een eerdere datum uitzag.
Commentaar bij een versie|Laat de monteur bij een versie kort noteren wat er is aangepast.
Versie vergrendelen|Zet een goedgekeurde versie op slot zodat niemand er per ongeluk aan komt.
Automatisch versienummer|Verhoog het versienummer automatisch bij elke nieuwe opslag.
Verlopen versies opruimen|Verwijder oude tussenversies automatisch nadat ze een tijd bewaard zijn.
Versie per klant|Houd per klant bij welke versie van het materiaal bij hem in gebruik is.
Verschil in tijdcode|Toon welke stukken tussen twee montageversies zijn toegevoegd of weggehaald.
Versiegeschiedenis doorzoeken|Zoek in de geschiedenis naar het moment waarop iets is veranderd.
Goedkeuring per versie|Leg vast welke versie de klant heeft goedgekeurd.
Terugdraaien na fout|Draai een verkeerde wijziging in een stap terug naar de vorige versie.
Bewaartermijn instellen|Bepaal per project hoe lang oude versies bewaard blijven.
Versie in bestandsnaam|Zet het versienummer in de bestandsnaam zodat je in een oogopslag de juiste pakt.
"""),
    ("GR", "Hergebruik van materiaal", """
Eerder beeld hergebruiken|Vind eerder geschoten beeld van een klant terug om opnieuw te gebruiken.
Vaste leaders hergebruiken|Bewaar vaste leaders en logos op een plek voor elk project.
Sjabloon voor montage|Start een nieuwe montage vanaf een bestaand sjabloon met vaste opbouw.
Muziekbibliotheek hergebruiken|Houd goedgekeurde muziek bij elkaar zodat je niet steeds opnieuw zoekt.
Beeldbank per klant|Verzamel herbruikbaar beeld per klant op een vaste plek.
Intromuziek hergebruiken|Gebruik dezelfde intro voor terugkerende reeksen zonder opnieuw te beginnen.
Stilstaand beeld hergebruiken|Bewaar eerder gebruikte stilstaande beelden voor latere producties.
Tekst en ondertitel hergebruiken|Neem vaste teksten en ondertitels over in een nieuw project.
Kleurprofiel hergebruiken|Pas hetzelfde kleurprofiel toe als in eerdere afleveringen van een reeks.
Interviewfragmenten hergebruiken|Bewaar sterke interviewfragmenten apart voor later gebruik.
Drone-beelden hergebruiken|Houd eerder gevlogen luchtopnames bij elkaar voor hergebruik.
Effecten hergebruiken|Bewaar eerder gemaakte effecten als blokjes voor nieuwe montages.
Archiefmateriaal inzetten|Gebruik oud archiefmateriaal in een nieuwe productie.
Rechten van hergebruik|Toon bij elk stuk materiaal of het vrij te hergebruiken is.
Vaste aftiteling hergebruiken|Neem de vaste aftiteling over zonder hem telkens opnieuw te typen.
Sjabloon voor levering|Lever nieuwe projecten volgens een vaste mapstructuur.
Fragmenten met trefwoorden|Hang trefwoorden aan bruikbare fragmenten zodat je ze later terugvindt.
Hergebruik bijhouden|Registreer hoe vaak een fragment opnieuw is gebruikt.
Bumper hergebruiken|Zet een bestaande bumper voor een programma opnieuw in.
Projecten als basis kopiëren|Kopieer een oud project als startpunt voor een vergelijkbare klus.
"""),
    ("GS", "Kwaliteitscontrole van het eindproduct", """
Automatische eindcontrole|Loop voor de levering een vaste controlelijst langs en zie wat nog ontbreekt.
Zwarte frames opsporen|Signaleer zwarte of lege stukken in een montage voordat die naar de klant gaat.
Geluid controleren|Waarschuw als het geluid te zacht, te hard of wegvalt.
Ondertitels nakijken|Controleer of ondertitels compleet en op tijd in beeld staan.
Duur van de levering|Vergelijk de lengte van de levering met wat er is afgesproken.
Bestandsformaat controleren|Controleer of het geleverde bestand het afgesproken formaat en de juiste instellingen heeft.
Naamgeving van levering|Controleer of alle bestanden de afgesproken naamgeving volgen.
Beeldformaat bewaken|Waarschuw als het beeldformaat niet klopt met wat de klant verwacht.
Tweede paar ogen|Laat een collega de levering goedkeuren voordat hij de deur uit gaat.
Controlelijst per klant|Gebruik per klant een eigen controlelijst met zijn specifieke eisen.
Watermerk op voorbeeldversie|Zet een watermerk op de preview zodat die niet per ongeluk als eindproduct doorgaat.
Kleur afwijking melden|Waarschuw als de kleur afwijkt van wat eerder is afgesproken.
Audio- en beeld sync|Controleer of geluid en beeld over de hele lengte synchroon lopen.
Ontbrekende scènes melden|Waarschuw als een scène uit het draaiboek niet in de montage terugkomt.
Kwaliteitsrapport per levering|Maak bij elke levering een kort rapport van de uitgevoerde controles.
Eindproduct vrijgeven|Geef een levering pas vrij voor verzending als alle controles groen zijn.
Klantversie controleren|Kijk na of de klantversie geen interne namen of tijdcodes meer toont.
Contrast en helderheid|Signaleer beelden die te donker of te licht zijn voor de klant.
Klachten als controlepunt|Neem eerdere klachten op in de controlelijst zodat ze niet terugkomen.
Steekproef op leveringen|Laat een willekeurige levering extra worden nagekeken.
"""),
    ("GT", "Fouten opvangen en ongedaan maken", """
Laatste handeling terugdraaien|Draai met een knop de laatste handeling terug als je iets verkeerd deed.
Waarschuwing voor verwijderen|Vraag om bevestiging voordat iets definitief wordt weggegooid.
Prullenbak met termijn|Bewaar verwijderde bestanden een tijd in de prullenbak voor je ze echt wist.
Herstel na vastloper|Ga verder waar je gebleven was nadat het programma is vastgelopen.
Ongedaan maken bij inname|Draai een verkeerd ingelezen kaart terug zonder het hele project te verstoren.
Dubbele invoer melden|Waarschuw als hetzelfde bestand twee keer wordt ingelezen.
Terechte ongedaan-knop|Zorg dat ongedaan maken alleen de stap terugdraait die jij net deed.
Waarschuwing bij overschrijven|Meld het als een bestand een ander met dezelfde naam dreigt te overschrijven.
Werk tussentijds bewaren|Bewaar je werk tussentijds zodat een crash geen uren kost.
Fout van gebruiker herstellen|Herstel met een gerichte knop een veelgemaakte vergissing.
Onherroepelijke stap markeren|Maak duidelijk welke stappen niet meer terug te draaien zijn.
Back-up voor gevaarlijke actie|Maak automatisch een kopie voordat een ingrijpende handeling begint.
Foutmelding in gewone taal|Toon bij een fout een uitleg die een vakmens direct begrijpt.
Verwijderen ongedaan maken|Haal een per ongeluk verwijderd bestand terug uit de prullenbak.
Invoercontrole vooraf|Controleer invoer voordat iets wordt opgeslagen, zodat fouten vroeg opvallen.
Noodstop voor een reeks|Stop een lopende reeks automatische stappen met een knop.
Advies na een foutmelding|Krijg bij een fout meteen te zien wat de beste vervolgstap is.
Versie veiligstellen bij fout|Bewaar de laatste goede versie automatisch als er iets misgaat.
Foutenlogboek bijhouden|Leg vast welke fouten zijn opgetreden zodat je patronen herkent.
Bevestiging bij grote wijziging|Vraag om bevestiging voordat een handeling veel materiaal raakt.
"""),
]

TOP10: list[tuple[str, str, str]] = [
    ("EW", "Beste beelden voorstellen",
     "De volgende sprong: de computer kijkt mee en haalt de rommel eruit voordat de montage begint."),
    ("EX", "Scènes automatisch splitsen",
     "Materiaal dat zichzelf indeelt bespaart de monteur het doorworstelen van uren opnames."),
    ("FB", "Automatische trefwoorden",
     "Metadata die zichzelf invult is de enige metadata die betrouwbaar wordt ingevuld."),
    ("FJ", "Banden met inhoudsopgave",
     "Wat op de plank staat kan de deur uit, en dat is goedkoper dan schijven die blijven draaien."),
    ("FK", "Migratie naar nieuw medium",
     "Formaten verouderen sneller dan dragers; een migratieplan voorkomt een verrassing over tien jaar."),
    ("FN", "Eigen inlog voor de klant",
     "Klanten die zelf kunnen kijken bellen minder en zijn sneller tevreden."),
    ("FO", "Goedkeuring met één klik",
     "Een ronde zonder mailchaos houdt de planning overeind."),
    ("GD", "Uren per persoon per klus",
     "Wat niet wordt opgeschreven, wordt niet betaald."),
    ("GM", "Regel bij inname starten",
     "Kleine regels die zichzelf afvragen wat er moet gebeuren vervangen veel handwerk."),
    ("GN", "Melding op de telefoon",
     "Een melding op de juiste plek op het juiste moment is het halve werk."),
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
        rijen.append(f"<tr><td>{volgorde}</td><td>{naam} ({nummer}, groep {letter})</td>"
                     f"<td>{waarom}</td></tr>")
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
            rijen.append(f'<li><div class="nr">{nummer}</div><div><b>{naam}</b> — '
                         f'<span>{uitleg}</span></div></li>')
        eerste = nummer - len(items) + 1
        delen.append(f'<h2><span class="letter">{letter}</span>{titel} '
                     f'<small>({eerste}–{nummer})</small></h2>'
                     f'<ol class="opties">{"".join(rijen)}</ol>')
    return f"""<!doctype html><html lang="nl"><head><meta charset="utf-8">
<title>Werdens Media — Media Ingest | Optieboek 3001 tot en met 4000</title><style>{CSS}</style>
</head><body>
<section class="cover"><img src="werdens-media-logo.png">
<div class="pill">WERDENS MEDIA · MEDIA INGEST</div>
<h1>Optieboek<br><span>duizend opties over het werk na de inname</span></h1>
<p>Opties {START} tot en met {einde}, in vijftig groepen: kunstmatige intelligentie en
beeldherkenning, spraak en ondertiteling, zoeken en taggen, multicamera en virtuele productie, live
en audio, effecten, archief en langetermijnopslag, koppelingen met andere systemen, het klantportaal
en review, marketing en sociale formaten, de soorten producties, verhuur, onderhoud, energie en
certificering, verzekering en contracten, facturen en uren, planning en veiligheid, reizen en
meerdere vestigingen, automatisering en meldingen, stuurinformatie, zoeken en versies, hergebruik,
kwaliteitscontrole en het opvangen van fouten.</p>
<div class="bar"></div>
<p class="small">{totaal} opties in {len(groepen_lijst)} groepen ({START} tot en met {einde}), alles
in het Nederlands beschreven en per groep gesorteerd.</p>
<div class="foot">Eigen software voor Werdens Media · 18 december 2026</div></section>
<header><img src="werdens-media-logo.png"><div><b>WERDENS MEDIA</b>
<small>MEDIA INGEST · OPTIEBOEK 3001–4000</small></div></header>
<div class="notice"><b>Lees dit eerst.</b> Dit is het zevende optieboek en het nummert
door op het zesde: de nummers lopen van {START} tot en met {einde}. De groepen EW tot en met FF gaan
over kunstmatige intelligentie, beeld en geluid; FG tot en met FP over live, archief, koppelingen en
de klant; FQ tot en met FZ over soorten producties, apparatuur, energie en aantoonbaarheid; GA tot en
met GJ over het zakelijke en het menselijke rond de productie; en GK tot en met GT over het soepel
laten lopen van het geheel. Eerdere boeken blijven geldig: een nummer onder {START} hoort bij een van
die zes boeken.<br><br>
Dit is een catalogus om uit te kiezen, geen takenlijst: één optie per keer goed bouwen is meer waard
dan tien half af. Wat niet kan zonder materiaal of een dienst buiten deze software, staat in het boek
zelf met de reden erbij — een optie die iets belooft wat de software niet kan, hoort hier niet.</div>
{"".join(delen)}
<h2><span class="letter">✓</span>Als je maar tien dingen doet</h2>
<table><tr><th>Volgorde</th><th>Optie</th><th>Waarom</th></tr>
{top10_tabel()}
</table>
<footer>Werdens Media · Optieboek 3001–4000 bij Media Ingest · Dit document hoort bij de eigen
pilotsoftware en is geen Gravity Media-product.</footer>
</body></html>"""


def main() -> int:
    groepen_lijst = groepen()
    totaal = sum(len(items) for _, _, items in groepen_lijst)
    if totaal != 1000:
        raise SystemExit(f"Verwacht 1000 opties, gevonden {totaal}")
    nummers_per_naam()
    HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    HTML_PATH.write_text(build_html(), encoding="utf-8")
    print_pdf(HTML_PATH, PDF_PATH)
    data = PDF_PATH.read_bytes()
    if not data.startswith(b"%PDF"):
        raise SystemExit("Geen geldige PDF geschreven")
    paginas = data.count(b"/Type /Page") - data.count(b"/Type /Pages")
    if paginas < 25:
        raise SystemExit(f"Te weinig pagina's: {paginas}")
    print(json.dumps({"html": str(HTML_PATH), "pdf": str(PDF_PATH), "paginas": paginas,
                      "bytes": len(data), "opties": totaal, "groepen": len(groepen_lijst),
                      "eerste": START, "laatste": START + totaal - 1}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
