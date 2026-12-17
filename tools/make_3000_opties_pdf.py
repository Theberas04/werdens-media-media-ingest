#!/usr/bin/env python3
"""Bouwt het zesde optieboek (HTML + A4-PDF): duizend opties over de software zelf.

Het onderwerp is hetzelfde als het eerste boek (`opties-voor-de-software`): de innamesoftware zelf,
van innemen en veiligheid tot opslag, netwerk, rechten, rapportage, media, het werkproces op de set
en beheer. De nummering loopt door op het vijfde boek: dit boek begint bij 2001 en eindigt bij 3000,
in vijftig groepen van twintig (de letters CY tot en met EV). De opties staan per groep als regels
"naam|uitleg". Opmaak en PDF-printer komen uit tools/make_opties_pdf.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "/home/hermes/tools")

from make_opties_pdf import CSS, print_pdf  # noqa: E402

HTML_PATH = ROOT / "docs" / "opties-2001-3000.html"
PDF_PATH = ROOT / "docs" / "opties-2001-3000.pdf"
PER_GROEP = 20
START = 2001

RUWE_GROEPEN: list[tuple[str, str, str]] = [
    ("CY", "Ingestcontrole en verificatie", """
Verificatierapport na inname|Een controleverslag per kaart met per bestand of de inname compleet en leesbaar is, direct na het kopiëren.
Controle op ontbrekende frames|Vergelijkt het aantal frames in de bron met het aantal in de kopie en meldt een verschil per clip.
Frametelling per clip|Leest en toont het werkelijke framenummer per clip, zodat een afgekapt bestand meteen opvalt.
Bestandsaantal tegen verwachting|Vergelijkt het gevonden aantal bestanden met het verwachte aantal uit de camera en meldt afwijkingen.
Verwachte mapstructuur toetsen|Controleert of de mappenstructuur op de kaart overeenkomt met het profiel van de gebruikte camera.
Ingestgoedkeuring per kaart|Een kaart wordt pas als volledig afgerond gemarkeerd nadat alle controles zonder fout zijn doorlopen.
Volledigheidsmelding bij afronding|Een korte melding zodra de inname volledig en geverifieerd is, met het totale aantal bestanden erbij.
Steekproeftelling grote kaarten|Bij zeer veel bestanden wordt een instelbare steekproef geteld als aanvulling op de volledige controle.
Verificatie op bestandsniveau|Elk bestand wordt na het kopiëren opnieuw geopend en op waarde vergeleken met de bron.
Dubbele bestandsnamen detecteren|Signaleert bestanden met dezelfde naam binnen één inname voordat ze elkaar overschrijven.
Innameverklaring genereren|Maakt een ondertekende verklaring per inname met tijd, operator, kaart en resultaat van de controles.
Controlelijst na elke kaart|Een vaste lijst met controlepunten die na het innemen van elke kaart automatisch wordt afgevinkt.
Afwijkingenlijst bij inname|Bundelt alle geconstateerde afwijkingen van een draaidag op één overzichtelijke pagina.
Verwachte clips vergelijken|Vergelijkt de scènelijst uit het draaiboek met de werkelijk binnengekomen clips.
Ingeststatus per bestand|Toont in één lijst per bestand of het is gekopieerd, gelezen en goedgekeurd.
Melding bij onvolledige kaart|Waarschuwt extra duidelijk wanneer een kaart niet volledig of niet leesbaar bleek.
Controle op afgekapte bestanden|Detecteert bestanden die korter zijn dan verwacht, bijvoorbeeld door een volle kaart of accu.
Bestandsheader valideren|Leest de bestandsheader uit om te controleren of het bestand het juiste type en formaat heeft.
Mediaverkenning na inname|Laat de ingelezen bestanden kort afspelen zodat beeld en geluid zichtbaar intact zijn.
Verificatiedrempel instellen|Bepaalt per productie hoe streng de controle is, van alleen aantal tot volledige vergelijking.
"""),
    ("CZ", "Controlesommen en hashen", """
Hashberekening tijdens kopiëren|De controlesom wordt berekend terwijl het bestand wordt gekopieerd, zodat er geen extra leestraject nodig is.
Vergelijking bron en doel|Vergelijkt de controlesom van het bronbestand op de kaart met die van het gekopieerde bestand.
Hash per bestand opslaan|Elke controlesom wordt direct naast het bestand in een apart bestand vastgelegd.
Hashlijst in de levering|Voegt een volledige hashlijst toe aan elke levering als onderbouwing van de integriteit.
Controlesom bij herlezing|Herberekent de controlesom na een herstart om te controleren of bestanden onveranderd zijn.
Meerdere hash-algoritmes kiezen|Naast SHA-256 zijn ook SHA-512, BLAKE3 en XXH3 beschikbaar, elk met een eigen afweging.
Hashcontrole na herstart|Controleert na het hervatten van de inname of de al gekopieerde bestanden nog kloppen.
Controlesom losse bestanden|Berekent en toont de controlesom van losse bestanden of mappen buiten een volledige inname.
Hashtabel exporteren|Exporteert de volledige tabel met bestandsnamen en controlesommen als CSV of spreadsheet.
Controlesom hele kaart|Berekent één samenvattende controlesom over alle bestanden van een kaart als grove controle.
Snelle hash grote reeksen|Gebruikt een sneller algoritme voor enorme hoeveelheden bestanden, met een duidelijke waarschuwing erbij.
Hashwaarschuwing bij verschil|Een afwijkende controlesom wordt rood gemarkeerd en blokkeert het vrijgeven van de kaart.
Controlesom van de levering|Berekent één controlesom over de hele leveringsmap als eindcontrole voor de klant.
Hashvergelijking op blokniveau|Vergelijkt bij een afwijking op blokniveau om te bepalen welk deel van het bestand verschilt.
Controlesomlabel op behuizing|Drukt de samenvattende controlesom af op het label van de schijf of het archiefmedium.
Hashtijd bewaken|Meet en toont hoeveel tijd het berekenen van controlesommen per kaart kost.
Controlesom in dagrapport|Neemt de belangrijkste controlesommen op in het dagrapport van de draaidag.
Hashen zonder vertraging|De controlesom gebruikt vrije leesmomenten zodat het kopiëren zo min mogelijk wordt vertraagd.
Tweede hash als dubbelcheck|Berekent voor kritieke bestanden een tweede controlesom met een ander algoritme.
Controlesomintentie loggen|Legt vast met welk algoritme en welke instelling een controlesom is berekend.
"""),
    ("DA", "Foutherstel en herkansing", """
Automatisch opnieuw proberen|Bij een leesfout probeert het systeem het bestand een instelbaar aantal keren opnieuw te lezen.
Herkansing bij leesfout|Een mislukte leespoging wordt apart gezet en op een rustig moment automatisch opnieuw geprobeerd.
Wachtrij mislukte bestanden|Alle mislukte bestanden komen in een aparte wachtrij die je één voor één kunt afwerken.
Handmatige herkansing starten|Met één knop start je een nieuwe poging voor de bestanden die eerder niet lukten.
Aantal herkansingen instellen|Per productie bepaal je hoeveel keer een bestand opnieuw mag worden geprobeerd.
Overslaan en doorgaan|Je kunt een blijvend probleembestand overslaan zodat de rest van de inname doorloopt.
Hersteladvies bij fout|Bij een fout geeft de software een concrete tip, zoals een andere lezer of een kortere kabel.
Gedeeltelijke inname hervatten|Een inname die halverwege stopte wordt hervat zonder opnieuw alles te kopiëren.
Foutbestand apart zetten|Bestanden die niet te lezen zijn komen in een aparte map met een notitie erbij.
Herkansingslogboek bekijken|Een logboek toont welke bestanden zijn herkanst en met welk resultaat.
Beschadigde bestanden opnieuw lezen|Bij een vermoeden van beschadiging wordt het bestand opnieuw van de kaart gelezen.
Kaart opnieuw inlezen|Een volledige nieuwe leespoging van de kaart, bijvoorbeeld na het opnieuw insteken.
Nieuwe poging vanaf begin|Je kunt een inname volledig opnieuw starten als de eerste poging onbetrouwbaar bleek.
Blijvende fouten markeren|Bestanden die ook na meerdere pogingen niet lukken worden definitief als probleem gemarkeerd.
Foutmelding met stappenplan|Bij een hardnekkige fout verschijnt een kort stappenplan om het probleem zelf op te lossen.
Terugval naar vorige versie|Als een nieuwe lezer of instelling niet werkt, keer je met één klik terug naar de vorige.
Herstelrapport per draaidag|Een overzicht per draaidag van alle fouten, herkansingen en uiteindelijke resultaten.
Automatische pauze bij fouten|Bij veel fouten op rij pauzeert de inname automatisch om schade aan de kaart te voorkomen.
Controle na herstel|Na een herstelactie wordt het bestand opnieuw volledig geverifieerd voordat het wordt vrijgegeven.
Hersteladvies per kaarttype|Het systeem onthoudt welke lezer of instelling eerder goed werkte voor dit kaarttype.
"""),
    ("DB", "Kaartveiligheid en schrijfbeveiliging", """
Schrijfbeveiliging activeren|Zet de kaart na inname op alleen-lezen zodat er nooit per ongeluk naar wordt geschreven.
Beveiligingsschakelaar bewaken|Controleert of de schrijfbeveiligingsschakelaar van de kaartlezer goed staat voor de inname.
Schrijven naar kaart blokkeren|Voorkomt elke schrijfactie naar de bronkaart tijdens en na het innemen.
Kaart na inname vergrendelen|De kaart wordt softwarematig vergrendeld zolang deze nog niet is vrijgegeven door de operator.
Waarschuwen bij schrijfpoging|Elke poging om naar een bronkaart te schrijven wordt gelogd en geweigerd.
Kaart veilig uitwerpen|Na goedkeuring kan de kaart in één handeling veilig worden uitgeworpen zonder dataverlies.
Schrijfbeveiliging per kaarttype|Per kaarttype stel je in of schrijfbeveiliging standaard aan of uit moet staan.
Vergrendeling opheffen met reden|Het opheffen van de kaartvergrendeling vereist een reden en wordt in het logboek vastgelegd.
Beschermde bronkaart markeren|Bronkaarten krijgen een duidelijke status zodat ze niet als werkmedium worden gebruikt.
Kaartformattering voorkomen|De software weigert een formatteringsopdracht op een kaart waar nog niet eerder ingenomen materiaal op staat.
Formatteren pas na bevestiging|Een kaart mag pas worden geformatteerd nadat de inname en controle volledig zijn afgerond.
Formatteerbeveiliging per rol|Alleen beheerders kunnen een kaart formatteren; operators kunnen het niet per ongeluk.
Waarschuwing bij wissen|Bij een wis- of formatteeractie verschijnt een extra bevestiging met het aantal nog niet veiliggestelde bestanden.
Schrijfbeveiliging noteren|De status van de schrijfbeveiliging wordt per kaart in het logboek vastgelegd.
Kaart terug naar vrijgave|Een vergrendelde kaart kan pas terug naar de set nadat de inname is goedgekeurd.
Bron intact verklaren|Een verklaring dat de bronkaart ongewijzigd is gebleven, als bewijsstuk bij de levering.
Beveiliging bij wisselen|Bij het wisselen van kaarten blijft de schrijfbeveiliging actief tot de nieuwe kaart klaar is.
Vergrendeling bij volle kaart|Een volle kaart wordt automatisch vergrendeld om overschrijven van oud materiaal te voorkomen.
Onbedoeld wissen ongedaan|Een kort venster waarin een onbedoelde wisactie nog kan worden teruggedraaid.
Schrijfbeveiliging bij export|Tijdens het exporteren of leveren blijft de bronkaart schrijfbeveiligd zodat er niets naar teruggeschreven wordt.
"""),
    ("DC", "Logboek en audittrail", """
Tijdstempel bij handeling|Elke handeling krijgt een nauwkeurige tijdstempel, ook als de klok van de machine wordt aangepast.
Gebruikersnaam in logboek|Elke logboekregel vermeldt wie de handeling uitvoerde, met rol en machinenaam.
Onveranderlijk logboek server|Het logboek wordt direct naar een externe server geschreven, zodat het lokaal niet te wijzigen is.
Logboek per draaidag|Het logboek wordt automatisch per draaidag gegroepeerd en bewaard.
Filteren op gebeurtenis|Je kunt het logboek filteren op gebeurtenistype, gebruiker, kaart of tijdvak.
Logboek doorzoeken|Een zoekveld doorzoekt het volledige logboek op bestandsnaam, kaartnummer of tijdstip.
Logboek exporteren CSV|Het logboek is te exporteren als CSV of spreadsheet voor eigen administratie.
Auditspoor van inname|Een volledig auditspoor van de inname dat te tonen is bij een controle of geschil.
Logboek bij de levering|Een logboek als bijlage bij de levering, zodat de klant de herkomst kan nagaan.
Instellingenwijzigingen loggen|Elke wijziging van instellingen wordt vastgelegd met oude en nieuwe waarde.
Verwijderingen vastleggen|Het verwijderen van bestanden wordt gelogd, ook als het via een andere route gebeurt.
Aanmeldpogingen registreren|Geslaagde en mislukte aanmeldpogingen komen in een apart, extra beveiligd deel van het logboek.
Logboek externe server|Een tweede kopie van het logboek wordt realtime naar een externe logserver gestuurd.
Chain of custody in logboek|De keten van bewaring per kaart wordt stap voor stap in het logboek opgebouwd.
Logboek ondertekenen|Het logboek kan aan het einde van een draaidag worden ondertekend, digitaal of op papier.
Grafische tijdlijn van dag|Een visuele tijdlijn toont de gebeurtenissen van een draaidag in chronologische volgorde.
Logboekbewaring instellen|Per productie stel je in hoe lang het logboek bewaard blijft voordat het wordt opgeruimd.
Afdruk van logboek|Het logboek is als overzichtelijke afdruk of PDF beschikbaar voor het fysieke dossier.
Melding bij logprobleem|Als het wegschrijven van het logboek hapert, verschijnt direct een waarschuwing.
Controlesom van logboek|Het logboek krijgt een eigen controlesom, zodat achteraf te controleren is dat het niet is aangepast.
"""),
    ("DD", "Toegangsbeveiliging tijdens inname", """
Vergrendeling tijdens inname|Zodra een inname loopt, vergrendelt het scherm zich tegen ongewenste aanrakingen.
Schermslot tijdens kopiëren|Tijdens het kopiëren is het scherm vergrendeld zolang de operator niets hoeft te doen.
Pincode voor kritieke handelingen|Formatteer-, wis- en vrijgaveacties vragen een aparte pincode van een bevoegd persoon.
Sessie vergrendelen bij inactiviteit|De sessie wordt na een instelbaar aantal minuten inactiviteit automatisch vergrendeld.
Toegang alleen draaidag|Operators kunnen alleen binnen de ingestelde draaidagen en uren inloggen.
Machinerechten per operator|Per operator is instelbaar tot welke machines en kaarten deze toegang heeft.
Persoonlijke inlog per operator|Elke operator heeft een eigen inlog, zodat handelingen altijd aan een persoon zijn te koppelen.
Uitloggen na inactiviteit|Ongebruikte sessies worden beëindigd zodat een open machine geen toegang geeft.
Wachtwoord voor het archief|Het archiefgedeelte is met een apart wachtwoord beveiligd tegen inkijken.
Twee operators vereist|Kritieke vrijgave handelingen vereisen dat een tweede operator inlogt en goedkeurt.
Beveiligingsmodus op kiosk|Op een kiosk-opstelling is alleen de innamesoftware bereikbaar en niets anders.
Kioskvergrendeling bij inname|Tijdens de inname kan de kioskcomputers niet naar een ander venster of programma worden gehaald.
Toegangskaart voor inname|Toegang met een fysieke kaart of token als tweede laag naast het wachtwoord.
Vergrendeling van instellingen|Instellingen en paden zijn vergrendeld voor operators en alleen door beheerders te wijzigen.
Beschermde mappen tijdens inname|Bronmappen en logboekmappen zijn tijdens de inname extra beveiligd tegen wijziging.
Operator wisselen met inlog|Bij het wisselen van operator wordt een nieuwe sessie gestart en de oude netjes afgesloten.
Toegangsniveau per ploeg|Verschillende ploegen kunnen verschillende rechten krijgen, bijvoorbeeld wel of niet formatteren.
Blokkade bij veel pogingen|Na meerdere mislukte pincodes wordt de machine tijdelijk geblokkeerd.
Noodcode voor vergrendeling|Een beheerderscode waarmee een vergrendelde machine in noodgevallen snel kan worden vrijgegeven.
Vergrendeling op afstand opheffen|Een beheerder kan de vergrendeling op afstand opheffen zonder naar de set te komen.
"""),
    ("DE", "Besmetting en scan", """
Scannen van de kaart|Voor de inname wordt de kaart automatisch gescand op onbekende of verdachte bestanden.
Virusscan voor inname|De gekopieerde bestanden worden direct na inname op virussen gecontroleerd.
Besmetting melden|Bij een gevonden bedreiging verschijnt een duidelijke melding en wordt de inname gestopt.
Scan externe schijven|Ook externe schijven die als bron worden gebruikt, worden voor gebruik gescand.
USB-poorten beperken|Alleen goedgekeurde apparaten mogen worden aangesloten; onbekende opslag wordt geweigerd.
Automatisch scannen na inname|De scan draait automatisch op de achtergrond direct nadat het kopiëren klaar is.
Quarantaine bij besmetting|Besmette bestanden gaan naar een afgesloten quarantainemap en blijven buiten de levering.
Verdachte bestanden isoleren|Onverwachte of verdachte bestanden worden apart gezet voor menselijke beoordeling.
Scanresultaat loggen|Het resultaat van elke scan wordt in het logboek vastgelegd, ook als alles schoon is.
Scannen zonder vertraging|De scan gebruikt vrije rekenkracht zodat het kopiëren niet onnodig wordt vertraagd.
Onbekende extensies weren|Bestanden met een onverwachte extensie op een camerakaart worden gemarkeerd.
Autorun uitschakelen|Het automatisch uitvoeren van programma's op aangesloten media is uitgeschakeld.
Script in bestand detecteren|Waarschuwt wanneer een schijnbaar mediabestand ook uitvoerbare inhoud bevat.
Scanvoorkeur per bron|Per bron stel je in of er streng, licht of niet wordt gescand.
Melding naar beheerder|Bij een besmetting gaat er direct een melding naar de IT-beheerder of verantwoordelijke.
Scanbewijs in levering|Een schone-scanverklaring kan als bewijsstuk aan de levering worden toegevoegd.
Netwerkbron scannen|Ook bestanden die van een netwerkshare komen worden op dezelfde manier gecontroleerd.
Handmatige scan starten|Een operator kan een volledige scan met één knop opnieuw starten op verzoek.
Scangeschiedenis bekijken|Een overzicht toont eerdere scans, met datum, bron en resultaat.
Eigen scanregels toevoegen|Er kunnen eigen regels worden toegevoegd voor bestandsnamen of patronen die geweigerd moeten worden.
"""),
    ("DF", "Netstroom en noodstop", """
Stroomloze herstart|Na een stroomonderbreking herstart de software veilig en controleert de al gekopieerde bestanden.
Accuvangnet korte uitval|Een kleine noodaccu overbrugt korte spanningsdips zodat de inname niet afbreekt.
Spanningsmeting op voeding|De software leest de voedingsspanning uit en waarschuwt bij een ongewone daling.
Noodstopknop op machine|Een duidelijke noodstopknop stopt de inname onmiddellijk en veilig.
Noodstop zonder dataverlies|Bij een noodstop blijven alle volledig gekopieerde bestanden behouden en controleerbaar.
Netstroom of aggregaat|De software meldt op welke stroombron de machine draait, netstroom of aggregaat.
Stroomuitval vastleggen|Een stroomuitval wordt met tijdstip en locatie in het logboek vastgelegd.
Herstart na netstroomval|Een vaste herstartprocedure na een stroomstoring brengt de machine in de juiste staat terug.
Waarschuwing bij spanningsdip|Korte spanningsdips worden gemeld voordat ze tot fouten of uitval leiden.
Noodstop in de app|Een noodstop is ook vanuit de software te bedienen, met een extra bevestiging.
Onmiddellijk stoppen|Met één handeling stopt de inname direct, waarna de openstaande bestanden worden gesloten.
Veilig afsluiten bij stop|Bij een noodstop worden lopende schrijfacties netjes afgerond en de kaart veilig losgekoppeld.
Statuslampje op voeding|Een statusindicator op het scherm toont of de voeding stabiel is.
Stroomverlies melden extern|Bij een stroomstoring gaat er een melding uit naar de beheerder of het thuisfront.
Herstartadvies na dip|Na een spanningsdip geeft de software een concreet advies voordat de inname wordt hervat.
Ononderbroken voeding testen|De software kan vooraf de werking van de noodvoeding testen en rapporteren.
Noodstop in het logboek|Elke noodstop wordt met reden en tijdstip in het logboek vastgelegd.
Noodstoptest uitvoeren|Een droogloop test de werking van de noodstop zonder echte bestanden te verwerken.
Stroombron in dagrapport|Het dagrapport vermeldt welke stroombron is gebruikt en of er storingen waren.
Veilige uitschakelprocedure|Een vaste procedure schakelt de machine netjes uit om dataschade te voorkomen.
"""),
    ("DG", "Noodscenario's en rampenplan", """
Rampenplan in de app|Een ingebouwd rampenplan beschrijft wat te doen bij brand, water of langdurige stroomuitval.
Noodprocedure per productie|Per productie stel je een eigen noodprocedure in met contactpersonen en stappen.
Brand bij de opslag|Een aparte procedure voor brand in de buurt van de opslag, met prioriteit voor de kaarten.
Waterschade protocol|Een vaste werkwijze om kaarten en schijven na waterschade zo goed mogelijk te redden.
Evacuatie van materiaal|Een checklist met de volgorde waarin materiaal bij ontruiming veilig wordt gesteld.
Noodcontacten in app|De belangrijkste noodcontacten staan direct in de app bij de hand.
Uitwijklocatie instellen|Een tweede locatie waar de inname kan worden hervat als de hoofdlocatie uitvalt.
Herstelplan na ramp|Een stappenplan om na een ramp zo snel mogelijk weer te kunnen innamen.
Back-upcrew inschakelen|Een vooraf aangewezen reservecrew kan worden opgeroepen bij uitval van het vaste team.
Mobiele noodunit|Een beschrijving hoe een mobiele innamemachine op een andere plek kan worden opgezet.
Draaiboek noodscenario|Een kort draaiboek dat per noodsituatie de eerste minuten beschrijft.
Prioriteiten bij ramp|Bepaalt welk materiaal bij een ramp als eerste veiliggesteld moet worden.
Offline noodmodus|Een modus waarin volledig offline kan worden ingenomen tot het netwerk terug is.
Samenkomen op noodlocatie|Afspraken over waar het team samenkomt als de set moet worden verlaten.
Kerngegevens mee naar buiten|Een compacte gegevensset die bij evacuatie als eerste mee naar buiten gaat.
Oefening vastleggen|Het houden van een noodoefering wordt in de software geregistreerd met datum en bevindingen.
Noodscenario per klant|Voor grote klanten kan een eigen noodscenario worden vastgelegd.
Contactboom bij calamiteit|Een vaste belvolgorde zodat bij een calamiteit iedereen snel wordt bereikt.
Herstel na brandschade|Werkwijze om de mate van schade aan kaarten en schijven vast te stellen en te documenteren.
Evaluatie na incident|Na elk incident wordt een korte evaluatie vastgelegd met verbeterpunten voor de volgende keer.
"""),
    ("DH", "Schijven en gezondheid", """
Gezondheid van SSD's meten|De software toont per schijf de gezondheid, temperatuur en het aantal resterende schrijfacties.
Schijftemperatuur bewaken|De temperatuur van elke schijf wordt continu gevolgd met een waarschuwing bij te hoge waarden.
Uren en leesvolume tonen|Per schijf is te zien hoeveel uur en hoeveel data er al mee is verwerkt.
Geschreven volume per schijf|Houdt bij hoeveel data naar elke schijf is geschreven, zodat slijtage voorspelbaar wordt.
Slijtage voorspellen|Op basis van gebruik schat de software wanneer een schijf aan vervanging toe is.
Voorspelde levensduur|Een schatting van de resterende levensduur per schijf op basis van het gebruik.
Waarschuwing bij einde leven|Tijdige waarschuwing voordat een schijf onbetrouwbaar wordt, met een vervangingsadvies.
Schijfvervanging plannen|Het systeem stelt voor wanneer een schijf het beste kan worden vervangen.
Beschikbare ruimte per schijf|Toont per schijf de vrije ruimte en waarschuwt ruim voordat een schijf vol loopt.
Groei per draaidag bewaken|Meet hoeveel ruimte een gemiddelde draaidag kost om opslag beter te plannen.
Belasting verdelen over schijven|Verdeelt de inname slim over meerdere schijven zodat geen enkele te zwaar wordt belast.
Twee schijven als paar|Twee schijven worden als paar behandeld, zodat er altijd een tweede kopie is.
Schijfstatus in één overzicht|Een dashboard toont in één blik de status van alle aangesloten schijven.
Leessnelheid testen|Een korte test meet de werkelijke leessnelheid van een schijf voor en na gebruik.
Schrijfsnelheid testen|Een korte test meet de werkelijke schrijfsnelheid om knelpunten vroeg te vinden.
Schijf losgeraakt melden|Als een schijf tijdens gebruik losraakt, verschijnt direct een melding met hersteladvies.
Herstel na schijfverlies|Werkwijze om een inname te herstellen als een van de doelschijven onverwacht uitvalt.
Twee schijven vergelijken|Vergelijkt de inhoud van twee doelschijven om te controleren of ze identiek zijn.
Kabel en poort controleren|Meet of de kabel en poort de verwachte snelheid halen en niet stilletjes vertragen.
Schijfwissel registreren|Het wisselen van een schijf wordt met tijdstip en reden in het logboek vastgelegd.
"""),
    ("DI", "RAID en redundantie", """
RAID-spiegel of stripe|Kies per volume tussen spiegel voor zekerheid of stripe voor snelheid, met een advies op basis van het gebruik.
Hot spare klaarzetten|Een reserve-schijf staat klaar en neemt automatisch een uitgevallen schijf over zonder tussenkomst.
Rebuild-voortgang volgen|Tijdens het herbouwen van een array zie je het percentage, de resterende tijd en de impact op de doorvoer.
Degraded-array waarschuwing|Zodra een array zonder reserve draait verschijnt een melding met de dringendheid ervan, ook per e-mail.
RAID-niveau per volume|Per volume stel je het gewenste redundantieniveau in, van geen tot dubbel, afhankelijk van het materiaal.
Write-hole melding|Waarschuwing wanneer de cache van een controller zonder stroomuitvalbescherming de redundantie tijdelijk ondermijnt.
Array-scrubbing plannen|Periodiek alle blokken van een array nalopen om zwakke plekken te vinden voordat ze een schijf kosten.
Dubbele controllers|Twee controllers op dezelfde schijven zodat een defecte controller de opslag niet meesleept.
Cache met batterijbackup|Een schrijfcache met eigen batterij die bij stroomverlies de nog niet weggeschreven gegevens veiligstelt.
Online volume vergroten|Een bestaand volume vergroten zonder de machine uit te zetten of de productie te onderbreken.
Bitrot-detectie op RAID|Periodieke controle op stille bitfouten zodat beschadigde blokken vroeg aan het licht komen.
N+1 redundantie toetsen|Vooraf berekenen of de opstelling nog een schijf mag verliezen zonder verlies van gegevens.
Schijfslijtage voorspellen|Op basis van schrijfacties en temperatuur wordt per schijf een restlevensduur geschat.
Array-opbouw overzetten|De RAID-opbouw van een bestaande machine overzetten naar een nieuwe zodat de configuratie gelijk blijft.
Losse schijf als risico|Losstaande schijven zonder redundantie apart tonen met een duidelijke waarschuwing over het risico.
Mirror naar tweede kast|De inhoud van een RAID-set continu naar een tweede kast spiegelen voor dubbele bescherming.
Signaal bij schijffalen|Bij een uitgevallen schijf klinkt een hoorbaar signaal en licht de betreffende lade op.
Voorraad reserve-schijven|Bijhouden hoeveel reserve-schijven van elk type op voorraad zijn voor snelle vervanging.
Firmware van controllers|De firmwareversies van RAID-controllers bewaken en verouderde versies melden.
Herstelprocedure oefenen|Een kleine testopstelling waarin je een schijf mag lostrekken om het herstel te oefenen.
"""),
    ("DJ", "Dragers en lezers", """
Lezer-doorvoer meten|Meet per kaartlezer de werkelijke lees- en schrijfsnelheid zodat je de traagste schakel kent.
Lezers naast elkaar zetten|Zet meerdere kaartlezers naast elkaar op doorvoer zodat je de beste voor het type kaart kiest.
Dragerpark registreren|Houd alle kaarten, SSD's en lezers met serienummer en aankoopdatum bij in een overzicht.
Drager als verlopen markeren|Geef een drager na een ingesteld aantal innames of jaren de status verlopen, met melding.
Lezerpoorten testen|Test bij opstart of elke lezerpoort werkt, zodat een dode poort niet pas op de set opvalt.
Vorige ingest bij drager tonen|Toon bij het inbrengen van een drager wat er de vorige keer mee gebeurde en met welk resultaat.
Warme lezer waarschuwen|Meld een lezer die warm wordt en adviseer een pauze of een andere poort.
Lezer wisselen zonder pauze|Een tweede lezer van hetzelfde type overnemen zonder de lopende taak te onderbreken.
Verkeerde drager herkennen|Waarschuw wanneer een kaart een ander type blijkt dan verwacht voordat de ingest begint.
Schoonmaak van lezers|Herinner aan het schoonmaken van lezers en contactpunten na een aantal innames.
Lezer per werkstation|Op elk werkstation vastleggen welke lezers standaard waarvoor worden gebruikt.
Dragerpool per productie|Binnen een productie bijhouden welke dragers zijn uitgegeven en weer ingenomen.
Vermiste drager melden|Een als vermist gemarkeerde drager blokkeert nieuwe innames tot hij terug is of wordt afgeschreven.
Drager-overdracht tussen sets|Dragers tussen twee sets overdragen met een overdrachtsbewijs en tijdstempel.
Stuurprogramma van lezers|Signaleer ontbrekende of verouderde stuurprogramma's die de leessnelheid drukken.
Nieuwe dragers keuren|Nieuwe kaarten en SSD's eerst een testronde laten doorlopen voordat ze in productie gaan.
Uitgiftelijst van dragers|Een uitgiftelijst met wie welke drager heeft zodat materiaal nooit zoekraakt.
Herkennen op serienummer|Herken dragers aan hun serienummer in plaats van aan het station, zelfs bij wisselen.
Lezerbuffer afstemmen|De bufferinstelling van een specifieke lezer afstemmen voor een stabielere doorvoer.
Einde levensduur drager|Waarschuw wanneer een drager zijn verwachte aantal schrijfcycli nadert.
"""),
    ("DK", "Kasten, racks en koeling", """
Rack-indeling vastleggen|Een plattegrond van het rack met units, schijven en bekabeling voor snelle montage.
Kabelbeheer met labels|Elke kabel krijgt een label volgens een vaste code zodat het zoeken bij een storing sneller gaat.
Luchtstroom meten|Temperatuursensoren voor en achter in het rack meten of de luchtstroom klopt.
Warme en koude gang|Een indeling in warme en koude gangen met een advies zodra de temperaturen te ver uiteenlopen.
Vloerbelasting bewaken|De draagkracht van de vloer per kast bijhouden voordat je nieuwe schijven plaatst.
Stroomverbruik per kast|Het verbruik per kast meten en naast het maximum van de stroomgroep leggen.
Noodstroom op de kast|Bij stroomuitval neemt een noodvoorziening de kast over zodat een ingest niet afbreekt.
Ruimte vrijhouden in rack|Gereserveerde ruimte in het rack markeren voor uitbreiding in de nabije toekomst.
Koelcapaciteit berekenen|Vooraf berekenen of de huidige koeling het warmtebudget van nieuwe schijven aankan.
Kastdeur vergrendelen|Kastdeuren met elektronisch slot vergrendelen zodat alleen bevoegden bij de schijven kunnen.
Trillingen dempen|Trillingsdempers onder de kast tegen schade aan draaiende schijven.
Filters vervangen melden|Een terugkerende herinnering voor het vervangen van stoffilters in de kast.
Luchtvochtigheid bewaken|Meld te hoge luchtvochtigheid in de ruimte, wat schijven en elektronica schaadt.
Temperatuur per lade|Houd per schijflade de temperatuur bij om hotspots in de kast te vinden.
Blindplaten plaatsen|Ongebruikte units met blindplaten afdekken tegen ongewenste luchtstromen.
Noodverlichting in de ruimte|Verlichting op noodstroom zodat herstel in het donker toch mogelijk blijft.
Inventaris per rack|Bijhouden welke apparatuur op welke hoogte is gemonteerd en met welk doel.
Branddetectie in de ruimte|Een rookmelder in de serverruimte die de beheerder waarschuwt bij brand of smeul.
Waterdetectie op de vloer|Meld water op de vloer onder de kast voordat het de apparatuur bereikt.
Onderhoudshistorie van kast|Noteer per kast wanneer filters, schijven of koelunits zijn vervangen.
"""),
    ("DL", "Werkplek en randapparatuur", """
Indeling per taak bewaren|Elke taak opent het venster op de monitor waar je het verwacht.
Sneltoetsen per werkplek|Sneltoetsen en muisbediening per werkplek instellen voor een sneller werkritme.
Tweede plek voor de ingest|Een tweede scherm en bediening op een rustige plek om de ingest te volgen.
Labelaar op de tafel|Een printer of labelaar op de tafel om dragers direct te voorzien van een label.
Randapparatuur herkennen|Automatisch de aangesloten apparaten herkennen en de juiste profielen laden.
Werkplekcheck bij opstart|Een korte sleutel test of scherm, lezer, netwerk en schijven werken voordat je begint.
Kleur van de werkplek|Advies over de kleurtemperatuur van de werkplekverlichting voor het beoordelen van beeld.
Hubs met eigen voeding|Actieve hubs met eigen voeding registreren zodat dragers niet zonder stroom vallen.
Automatisch vergrendelen|De werkplek automatisch vergrendelen na een instelbare tijd zonder gebruik.
Tweede bedieningsset|Een compacte set van toetsenbord en muis voor de tweede plek naast de hoofdmachine.
Ergonoom-hulp op de tafel|Een herinnering aan houding en scherphoogte bij langdurige innames.
Oplaadplek voor toestellen|Een vaste plek om headset, tablet en telefoon op te laden tijdens de dag.
Bedraad of draadloos|Per toestel vastleggen of het bedraad of draadloos werkt, met de gevolgen voor het netwerk.
Noodplek inrichten|Een reservewerkplek die je snel kunt activeren als de hoofdplek uitvalt.
Profiel per gebruiker|Elke gebruiker krijgt eigen vensterindeling en voorkeuren op elke machine.
Noodaccu van de werkplek|Een accu onder de tafel zodat de werkplek kortstondige storingen overleeft.
Werkplek als instructiehouder|Een houder met de actuele werkinstructies direct bij de hand op de tafel.
Geluidsniveau meten|Het geluid van schijven en ventilatoren meten zodat bellers verstaanbaar blijven.
Kabels netjes wegwerken|Kabels netjes naar de tafel leiden om losraken en struikelen te voorkomen.
Werkplek tijdelijk uitlenen|Een werkplek tijdelijk aan een trekker of klant toewijzen met beperkte rechten.
"""),
    ("DM", "Opslagbudget en prognose", """
Budget per productie|Stel per productie een opslagbudget in en volg hoeveel er nog over is.
Prognose op opnametempo|Op basis van de gerealiseerde doorvoer wordt de eindgrootte van de dag voorspeld.
Groeicurve van de opslag|Toon de groei van het datavolume over maanden zodat je tijdig bijkoopt.
Drempel per schijf|Een waarschuwingsdrempel per schijf waarop je een melding krijgt voordat hij vol raakt.
Prijs per terabyte opslag|Reken de kosten per terabyte uit over dragers, stroom en onderhoud voor een reëler budget.
Levensduur van een volume|Schat op basis van groei wanneer het huidige volume te klein wordt.
Ruimte voor ruwe bestanden|Reserveer een deel van de opslag alleen voor de ruwe originelen.
Bewaartermijn meetellen|Reken de bewaartermijn mee in het budget zodat opslag niet eerder dan gepland volloopt.
Seizoenspieken voorspellen|Herken periodegebonden pieken en plan extra capaciteit vooraf in.
Kosten van koude opslag|Laat zien dat koude opslag per terabyte goedkoper is dan directe schijfruimte.
Budgetoverschrijding melden|Een melding zodra een productie zijn opslagbudget dreigt te overschrijden.
Ruimte vrijgeven op termijn|Geef verlopen ruimte vrij volgens een vaste termijn zodat schijven leeg blijven.
Besteld versus aanwezig|Vergelijk wat er aanwezig is met wat er is besteld zodat je weet wanneer het aankomt.
Dag van vollopping|Voorspel op welke dag een schijf vol raakt op basis van het huidige tempo.
Kosten per opname-uur|Reken uit wat een opname-uur aan opslag kost als hulpmiddel bij het tarief.
Noodreserve inbouwen|Houd een vaste noodreserve vrij die pas bij uitzondering wordt aangesproken.
Dagbudget op de set|Een daglimiet die waarschuwt als de ingest meer ruimte vraagt dan gepland.
Extra ruimte voor proxies|Laat zien hoeveel ruimte proxies of leverbestanden extra kosten.
Cloudopslag naast schijf|Zet de maandkosten van cloudopslag naast die van lokale schijven.
Meerjarenprognose opslag|Een meerjarenprognose met aanbevolen aankopen per jaar op basis van de verwachte groei.
"""),
    ("DN", "Netwerkinrichting", """
Vaste adreslijst beheren|Houd bij welke apparaten een vast netwerkadres hebben zodat adressen niet botsen.
VLAN per productie|Scheid het verkeer van verschillende producties in eigen netwerksegmenten.
Switchpoorten bewaken|Houd de bezetting van switchpoorten bij en meld wanneer er te weinig vrije poorten zijn.
Glasvezel of koper|Adviseer tussen glasvezel en koper op basis van afstand en benodigde snelheid.
Doorvoertest inbouwen|Meet de werkelijke doorvoer tussen twee punten met een vaste testroutine.
Linkaggregatie instellen|Meerdere netwerkkabels bundelen tot één snellere verbinding tussen schakelaars.
Grote pakketten aanzetten|Grote netwerkpakketten inschakelen voor hogere doorvoer bij het verplaatsen van grote bestanden.
Netwerk op de set|Een inrichting voor draadloos en bedraad netwerk op locatie met vaste adresreeksen.
Patchkast documenteren|Een actueel overzicht van de patchkast zodat elke poort terug te vinden is.
Poortlabels uitdraaien|Poortlabels genereren uit de documentatie voor een eenduidige montage.
Tweede route als vangnet|Een tweede verbinding die automatisch inkomt als de hoofdverbinding wegvalt.
Klantnetwerk scheiden|Klantapparatuur in een apart segment zodat ze niet bij de opslag kunnen.
Uploadsnelheid naar cloud|Meet de haalbare uploadsnelheid naar de cloud op verschillende momenten van de dag.
Firmware van schakelaars|Verouderde firmware van netwerkschakelaars signaleren voordat het een storing wordt.
Kabellengte controleren|Waarschuw bij kabels die de maximale lengte voor hun snelheid overschrijden.
Netwerkconfiguratie bewaren|Een kopie van de netwerkconfiguratie zodat herstel na vervanging snel gaat.
Gastnetwerk op locatie|Een gastnetwerk dat volledig los staat van de opslag en de bediening.
Routeprobleem opsporen|Een ingebouwde routecontrole om te zien waar netwerkverkeer blijft hangen.
Vast kanaalbeleid|Vaste kanalen toewijzen om storingen door kanaalbotsingen te voorkomen.
Aansluitpunten op maat|Genoeg netwerkaansluitpunten op de opnamelocatie volgens een vaste kaart.
"""),
    ("DO", "Clouddoelen", """
Opvolgende provider|Een tweede cloudprovider die klaarstaat om over te nemen als de eerste uitvalt.
Doel per productie|Wijs per productie een vaste cloudbestemming toe met eigen structuur en termijn.
Koude opslag als doel|Een goedkope opslaglaag voor materiaal dat zelden wordt opgevraagd.
Upload direct na ingest|Zodra de ingest klaar is begint de upload zonder dat je iets hoeft aan te zetten.
Regio van de opslag|Kies de opslagregio op basis van de klant of de geldende regelgeving.
Lokale opslag plus cloud|Zowel een lokale opslag als de cloud als bestemming in één stap wegschrijven.
Cloudarchief per klant|Elke klant krijgt een eigen cloudarchief met vaste bewerkingsrechten.
Tussenstation voor upload|Een tussenstation dat materiaal vasthoudt tot de cloud het heeft overgenomen.
Spiegelen naar twee clouds|Dezelfde bestanden naar twee providers spiegelen voor extra zekerheid.
Upload na klantgoedkeuring|Pas uploaden als de klant de levering heeft goedgekeurd, zodat er geen voorlopig materiaal naar buiten gaat.
Doel per bestandstype|Originelen naar het archief, proxies naar de reviewomgeving.
Terugroepen uit koud archief|Een knop om specifieke bestanden uit koude opslag terug te halen.
Cloud als derde exemplaar|De cloud dient als derde exemplaar naast de twee lokale kopieën voor maximale zekerheid.
Vaste versleuteling per doel|Elke bestemming gebruikt een vaste versleutelingsmethode en een vaste sleutelrol.
Wachten op een volle batch|Pas uploaden als er genoeg bestanden klaarstaan om de verbinding efficiënt te benutten.
Leveringsdoel voor klanten|Een aparte bestemming waar de klant het eindresultaat zelf ophaalt.
Vorige seizoenen verplaatsen|Materiaal van vorige seizoenen naar een goedkopere opslaglaag verplaatsen.
Nooddoel bij storing|Een reservebestemming die inkomt als de hoofdprovider onbereikbaar is.
Doelkeuze per camera|Materiaal van een bepaalde camera naar een specifieke bestemming sturen.
Bewaartermijn per doel|Per bestemming instellen hoe lang materiaal blijft staan voordat het wordt opgeruimd.
"""),
    ("DP", "Cloudbeheer en kosten", """
Maandkosten per productie|Reken de cloudkosten per productie uit zodat elke opdracht zijn eigen kosten draagt.
Verbruik tegen abonnement|Vergelijk het werkelijke verbruik met de limieten van het lopende abonnement.
Ophalen kost geld|Waarschuw dat het terughalen van koud materiaal geld kost voordat je het doet.
Kostenplafond instellen|Een maximumbedrag per maand waarboven de software waarschuwt.
Sleutels laten verlopen|Oude sleutels en tokens automatisch laten verlopen en opruimen.
Factuurcontrole per maand|Een maandoverzicht dat je naast de factuur van de provider legt.
Duplicaten opruimen|Dubbele bestanden in de cloud opsporen en verwijderen om kosten te drukken.
Kosten van losse versies|Meerdere versies van hetzelfde bestand tonen met de kosten van elke versie.
Budgetalarm per doel|Per bestemming een eigen budget met een eigen alarm bij overschrijding.
Tarieven actueel houden|Houd de tarieven van providers bij en reken met de actuele prijzen.
Verhuizen tussen providers|Een plan om de opslag naar een andere provider te verhuizen zonder verlies.
Verkeerskosten vermijden|Signaleer wanneer uploads en downloads kosten opleveren die je kunt vermijden.
Abonnement netjes stoppen|Een checklist om een abonnement op te zeggen zonder gegevens te verliezen.
Kosten per klant doorrekenen|Reken de cloudopslag per klant door in een overzicht voor de facturatie.
Wie beheert welke dienst|Houd bij wie namens het bedrijf toegang heeft tot welk cloudabonnement.
Aflopende proefperiode|Meld wanneer een proefperiode afloopt voordat er ongemerkt kosten ontstaan.
Kosten van onbeheer|Laat zien wat onbeheerde opslag op de lange termijn aan geld kost.
Limiet op cloudtaken|Beperk het aantal tegelijk lopende cloudtaken om kosten en drukte te beheersen.
Prijs per levering|Reken per levering de cloudkosten mee in de prijs van de opdracht.
Advies opslaglaag|Advies om materiaal naar een goedkopere opslaglaag te verplaatsen.
"""),
    ("DQ", "Beveiliging op de lijn", """
Verkeer versleutelen|Al het uitgaande verkeer naar externe opslag gaat versleuteld over de lijn.
Certificaat van de bestemming|Controleer of het certificaat van de bestemming geldig is voordat er iets wordt verstuurd.
Eigen beveiligde tunnel|Al het uitgaande verkeer van de innamesoftware loopt via een eigen beveiligde tunnel.
Persoonsgegevens apart|Persoonsgegevens worden gescheiden van het beeldmateriaal vervoerd.
Zwakke verbinding weigeren|Weiger een verbinding die een verouderd of zwak beveiligingsprotocol gebruikt.
Alleen vaste bestemmingen|Sta verbindingen alleen toe naar vooraf goedgekeurde adressen.
Bewijs van verzending|Bewaar per verzending het tijdstip, de bestemming en een controlesom als bewijs.
Sleutels op de lijn draaien|Draai sleutels periodiek en houd bij welke sleutel waar in gebruik is.
Verdacht certificaat melden|Meld een mogelijke afluisterpoging wanneer het certificaat plotseling verandert.
Aparte uploadkanalen|Uploads lopen via aparte kanalen die losstaan van het gewone verkeer.
Uitgaande verbindingen loggen|Houd een logboek bij van alle uitgaande verbindingen met tijd en bestemming.
Beperkt uitgaand verkeer|Alleen de nodige poorten en diensten staan open voor uitgaand verkeer.
Sleutel op tijd|Een deelbare sleutel die na een vaste tijd vanzelf verloopt.
Beveiligde doorstuurkoppeling|Een tussenliggende server die de verbinding beveiligt en ontlast.
Onversleuteld verkeer melden|Meld wanneer een verbinding zonder versleuteling dreigt te verlopen.
Bevestiging van aankomst|De ontvangende partij bevestigt met een controlesom dat alles is aangekomen.
Netwerkscan weigeren|Blokkeer verdachte netwerkscans en meld ze aan de beheerder.
Versleutelde back-up|Back-ups naar een extern doel gaan altijd versleuteld over de lijn.
Identiteit van de klant|Controleer de identiteit van de tegenpartij voordat materiaal vertrekt.
Sleutelrooster per klant|Elke klant of productie krijgt een eigen sleutelrooster voor de verbinding.
"""),
    ("DR", "Netwerkmonitoring", """
Beschikbaarheid meten|Meet doorlopend of de servers en de cloud bereikbaar zijn en meld uitval direct.
Doorvoer doorlopend volgen|Houd de netwerkdoorvoer continu in de gaten en toon afwijkingen ten opzichte van normaal.
Storingstijd registreren|Houd bij hoe lang verbindingen uitvielen en reken dat mee in het maandoverzicht.
Vertraging van de lijn|Meet de vertraging naar de cloud en meld pieken voordat uploads traag worden.
Verloren pakketten|Meet verlies van pakketten en meld een stijging voordat bestanden traag aankomen.
Verkeer per toepassing|Toon welk programma hoeveel netwerkverkeer gebruikt om knelpunten te vinden.
Levende netwerkgrafieken|Levende grafieken van verkeer en bezetting die je op een scherm in de ruimte kunt tonen.
Drempel op de doorvoer|Meld wanneer de gemeten netwerkdoorvoer onder een instelbare drempelwaarde zakt.
Onderhoudsvenster plannen|Plan netwerkonderhoud in een rustige periode met een melding vooraf aan gebruikers.
Logboek van storingen|Een doorzoekbaar logboek van netwerkstoringen met tijd, duur en oorzaak.
Meerdere locaties in beeld|Volg het netwerk op meerdere locaties samen in één overzicht.
Signaalsterkte draadloos|Toon de signaalsterkte van draadloze punten en meld zwakke plekken.
Ruis op draadloos net|Meet storing van andere netwerken en adviseer een kanaalwissel.
Onbekend apparaat melden|Meld wanneer een onbekend apparaat op het netwerk verschijnt.
Bandbreedte per gebruiker|Toon hoeveel bandbreedte elke gebruiker of elke lopende taak op het netwerk gebruikt.
Verbruikspieken terugkijken|Bekijk achteraf op welke momenten het netwerk zwaar belast was.
Wekelijks netwerkrapport|Een wekelijks rapport met beschikbaarheid, storingen en verbruik in één overzicht.
Meldingen koppelen|Verbind netwerkalarmen met de bestaande meldingskanalen van het team.
Storingen van providers|Volg de storingen van providers en verbind ze met je eigen verbinding.
Stille uitval detecteren|Ontdek een verbinding die traag verloopt voordat iemand het merkt.
"""),
    ("DS", "Samenwerking en delen", """
Gedeelde werklijst|Alle openstaande innames van een draaidag staan in één lijst die collega's tegelijk kunnen bekijken en bijwerken, zodat niemand werk dubbel doet.
Bespreking bij een clip|Bij een clip kunnen crewleden een korte opmerking achterlaten die aan de tijdcode hangt, zodat de monteur precies ziet welke seconde bedoeld wordt.
Commentaar op tijdcode|Een opmerking wordt vastgepind op het exacte tijdstip in het bestand en verschijnt later terug in de montage als marker.
Markering voor de monteur|Tijdens de inname zet je een markering op bruikbare stukken, zodat de monteur de goede takes direct terugvindt zonder alles door te kijken.
Taken toewijzen in de app|Je wijst een kaart of bestand aan een collega toe met een korte opdracht, zodat duidelijk is wie wat nog moet controleren.
Voortgangsbord per draaidag|Een bord toont per productie welke kaarten al binnen zijn, welke nog lopen en wat er nog gecontroleerd moet worden.
Meldingsvoorkeur per gebruiker|Elke gebruiker kiest zelf of hij meldingen via de app, per e-mail of helemaal niet wil ontvangen, zodat niemand overspoeld raakt.
Stille meldingen tijdens ingest|Meldingen kunnen dempen terwijl een grote ingest loopt, zodat het scherm rustig blijft en alleen echte fouten nog doorkomen.
Delen met externe partij|Je stuurt een selectie naar een externe partij zonder diegene toegang te geven tot de rest van de productie of de mapstructuur.
Tijdelijke deellink met vervaldatum|Een deellink verloopt automatisch na een instelbaar aantal dagen, zodat oude links niet blijven doorwerken.
Downloadlimiet op een deellink|Je bepaalt hoe vaak en hoe lang een deellink gebruikt mag worden, zodat een link niet eindeloos rondgaat.
Watermerk op gedeelde preview|Bestanden die je deelt krijgen een zichtbaar watermerk met de naam van de ontvanger, zodat lekken herleidbaar zijn.
Samen een selectie maken|Meerdere gebruikers bouwen tegelijk aan dezelfde selectie en zien elkaars keuzes direct verschijnen.
Notities bij een bestand|Aan elk bestand kun je een korte notitie hangen over inhoud of kwaliteit, die bewaard blijft bij het bestand.
Versiegeschiedenis van notities|Oudere versies van notities en markeringen blijven bewaard, zodat je kunt zien wie wat wanneer heeft aangepast.
Teamafspraken vastleggen|Vaste afspraken over mappen, naamgeving en levering worden één keer vastgelegd en gelden daarna voor het hele team.
Overdracht tussen shifts|Bij een ploegwissel neemt de volgende operator de openstaande taken over met een kort overdrachtsverslag in de app.
Live status voor de redactie|De redactie ziet in een rustige weergave welke draaidagen al binnen zijn en welke nog onderweg zijn.
Vermelding van een collega|Met een vermelding trek je iemand anders aandacht bij een bestand of taak, zodat niets blijft liggen.
Deelkanaal naar de klant|Per klant bestaat een eigen kanaal waarin leveringen en berichten samenkomen, gescheiden van andere klanten.
"""),
    ("DT", "Gebruikers en rollen", """
Rollen per afdeling|Elke afdeling krijgt een eigen set rollen met bijbehorende rechten, zodat camera, montage en kantoor niet door elkaar lopen.
Rollen kopieren|Een bestaande rol wordt gekopieerd en aangepast, zodat je niet telkens vanaf nul een nieuwe rol hoeft op te bouwen.
Nieuwe gebruiker aanmaken|Een nieuwe medewerker wordt met naam, e-mail en standaardrol toegevoegd, waarna de toegang direct geregeld is.
Gebruiker deactiveren|Een account wordt gedeactiveerd zonder gegevens te verwijderen, zodat de geschiedenis bewaard blijft maar niemand meer kan inloggen.
Gebruiker tijdelijk schorsen|Een account wordt tijdelijk op slot gezet, bijvoorbeeld bij twijfel of afwezigheid, en later weer vrijgegeven.
Rollen toewijzen bij aanmelding|Bij de eerste aanmelding wordt de juiste rol automatisch voorgesteld op basis van het e-mailadres of de afdeling.
Standaardrol voor nieuwe accounts|Je stelt vast welke rol nieuwe gebruikers standaard krijgen, zodat niemand per ongeluk te veel rechten heeft.
Medewerkerslijst importeren|Een lijst met medewerkers wordt in één keer geïmporteerd, zodat je niet handmatig tientallen accounts hoeft te typen.
Koppeling met personeelsbestand|Nieuwe medewerkers komen automatisch binnen vanuit het personeelsbestand en vertrekkers gaan er automatisch weer uit.
Verantwoordelijke per rol|Per rol is vastgelegd wie de verantwoordelijke beheerder is, zodat duidelijk is wie rechten mag toekennen.
Rolwijziging met goedkeuring|Een wijziging in rechten wordt pas actief nadat een tweede beheerder die heeft goedgekeurd.
Rechten van een rol vergelijken|Je zet twee rollen naast elkaar en ziet precies welke rechten verschillen, handig bij het inrichten van nieuwe functies.
Eigen rechten inzien|Elke gebruiker kan opvragen wat hij zelf mag, zodat vragen daarover niet steeds bij de beheerder terechtkomen.
Machtiging aan een collega|Je geeft een collega tijdelijk je eigen rechten om waar te nemen tijdens vakantie of ziekte.
Waarneming bij afwezigheid|Bij afwezigheid neemt een vervanger de taken en rechten over, met een duidelijke einddatum eraan vast.
Dienstverband en toegang|De toegang hangt samen met het soort dienstverband, zodat uitzendkrachten andere rechten krijgen dan vaste medewerkers.
Uitdiensttreding verwerken|Bij vertrek wordt in één handeling de toegang ingetrokken en het account gearchiveerd voor de administratie.
Rollenmatrix exporteren|De volledige verdeling van rollen en rechten is als overzicht te exporteren voor controle of audit.
Rollen in een team|Binnen een team worden rollen gegroepeerd, zodat je rechten in één keer voor de hele ploeg kunt instellen.
Beheerder aanwijzen|Je wijst een beheerder aan die accounts en rollen mag onderhouden, zonder dat iedereen die macht krijgt.
"""),
    ("DU", "Rechten per productie", """
Rechten per draaidag|Per draaidag kun je apart instellen wie mag innemen, wie mag controleren en wie alleen mag meekijken.
Rechten per klant|Rechten worden per klant ingericht, zodat een medewerker van de ene klant nooit bij materiaal van een andere klant kan.
Alleen-lezen per productie|Voor sommige producties krijg je alleen leesrechten, zodat je kunt meekijken zonder iets te kunnen wijzigen.
Schrijfrechten per map|Welke mappen beschrijfbaar zijn, stel je per productie in, zodat bijvoorbeeld archiefmappen beschermd blijven.
Blokkeren van verwijderen|Binnen een productie kan het verwijderen van bestanden helemaal uitstaan, zodat niets per ongeluk verdwijnt.
Rechten op archiefmateriaal|Oud materiaal krijgt strengere rechten dan vers materiaal, zodat archief niet zomaar wordt aangepast.
Rechten op preview|Wie de previews mag bekijken is apart te regelen, los van wie de volledige bestanden mag downloaden.
Rechten op export|Het exporteren van bestanden of rapporten is een apart recht dat je per productie kunt toekennen of weigeren.
Rechten op de kaartlezer|Wie de kaartlezer mag bedienen is per productie vastgelegd, zodat alleen bevoegden kaarten inlezen.
Rechten op netwerkbestemming|Welke medewerkers naar welke netwerklocaties mogen schrijven, is per productie afgebakend.
Rechten op upload|Het versturen naar de cloud kan per productie worden beperkt tot een kleine groep vertrouwde gebruikers.
Productiegebonden rol|Een gebruiker kan binnen de ene productie meer mogen dan binnen de andere, afhankelijk van zijn rol daar.
Tijdelijke verruiming van rechten|Voor een drukke dag kun je iemand tijdelijk extra rechten geven, die automatisch weer verlopen.
Rechten intrekken na levering|Zodra een productie is geleverd, worden de rechten van de betrokken crew automatisch ingetrokken.
Rechten per projectfase|Inname, controle en levering hebben elk eigen rechten, zodat iemand niet in elke fase alles mag.
Overerven van rechten|Rechten van een bovenliggende map worden geërfd door onderliggende mappen, met de mogelijkheid per map af te wijken.
Rechten op metadata|Het bekijken en wijzigen van metadata is een apart recht, los van het recht op de bestanden zelf.
Rechten op het logboek|Wie het logboek mag inzien of aanvullen is per productie geregeld, zodat het spoor betrouwbaar blijft.
Bezoeker met beperkte rechten|Een externe bezoeker krijgt alleen de rechten die nodig zijn voor zijn taak en verder niets.
Rechten op cameragroep|Per cameragroep kun je instellen wie de bestanden van die camera's mag zien, handig bij gescheiden teams.
"""),
    ("DV", "Aanmelden en tweede factor", """
Aanmelden met pasje|Naast een wachtwoord kun je aanmelden met een bedrijfspasje dat op de werkplek wordt gelezen.
Tweede factor via app|Een code uit een mobiele app vormt de tweede stap bij het aanmelden, ook als het wachtwoord is onderschept.
Tweede factor via sms|Voor gebruikers zonder app kan een sms-code als tweede factor dienen, met een waarschuwing over de mindere veiligheid.
Herstelcodes bewaren|Bij het instellen van de tweede factor krijg je herstelcodes die je veilig bewaart voor als je toestel kwijtraakt.
Vertrouwd toestel onthouden|Een toestel dat je vertrouwt vraagt minder vaak om de tweede factor, terwijl nieuwe toestellen streng blijven.
Aanmelding vanaf nieuw toestel|Een onbekend toestel krijgt een extra controle voordat de aanmelding doorgaat, om diefstal te voorkomen.
Sessietijd instellen|Je bepaalt hoe lang een aanmelding geldig blijft voordat opnieuw inloggen nodig is.
Automatisch afmelden|Na een instelbare tijd zonder activiteit wordt je automatisch afgemeld, zodat een open scherm geen risico vormt.
Aanmeldpogingen beperken|Na een aantal mislukte pogingen wordt het account tijdelijk geblokkeerd, zodat raden onmogelijk wordt.
Verdachte aanmelding melden|Een aanmelding vanaf een onbekende plek of tijd wordt gemeld, zodat je zelf kunt ingrijpen.
Aanmeldgeschiedenis bekijken|Je ziet zelf waar en wanneer je account is gebruikt en kunt een onbekende sessie direct beëindigen.
Inloggen met bedrijfsaccount|Aanmelden gaat met het bestaande bedrijfsaccount, zodat er geen apart wachtwoord bijgehouden hoeft te worden.
Eenmalige inlogcode|Een code die maar één keer werkt en direct verloopt is een veilige manier om iemand tijdelijk toegang te geven.
Biometrie op de werkplek|Op ondersteunde machines kun je met vingerafdruk of gezichtsherkenning aanmelden in plaats van een wachtwoord.
Tweede factor verplichten per rol|Voor gevoelige rollen zoals beheerder is de tweede factor verplicht, voor andere rollen optioneel.
Noodcode voor beheerder|Een beheerder krijgt een aparte noodcode om in te grijpen als de normale tweede factor niet beschikbaar is.
Aanmeldmelding per e-mail|Bij elke nieuwe aanmelding ontvang je een bericht, zodat je een onbekende aanmelding meteen opmerkt.
Wachtwoordloos aanmelden|Aanmelden kan volledig zonder wachtwoord, met alleen een code of een sleutel op je toestel.
Pincode bij korte pauze|Als je het scherm kort verlaat, vergrendelt het met een pincode in plaats van een volledige afmelding.
Aanmelden op de set|Op de set kun je snel aanmelden met een korte code, terwijl dezelfde beveiliging als op kantoor blijft gelden.
"""),
    ("DW", "Sleutels en certificaten", """
Sleutel per productie|Elke productie krijgt een eigen sleutel waarmee bestanden en rapporten worden ondertekend.
Certificaat voor server|De server beschikt over een certificaat dat aantoont dat verbindingen met de juiste machine worden gemaakt.
Certificaatverloop bewaken|Het systeem waarschuwt ruim voordat een certificaat verloopt, zodat een storing wordt voorkomen.
Sleutel roteren|Sleutels worden periodiek vervangen, zodat een oude sleutel niet jarenlang zijn waarde behoudt.
Sleutel intrekken|Een verdachte of verlopen sleutel wordt direct ingetrokken en kan daarna niets meer ondertekenen.
Ondertekenen met een sleutel|Belangrijke bestanden en rapporten krijgen een digitale ondertekening die de herkomst bewijst.
Sleutel delen met de klant|Een klant krijgt een publieke sleutel waarmee hij onze ondertekening zelf kan controleren.
Sleuteloverdracht vastleggen|Wanneer een sleutel van persoon naar persoon gaat, wordt dat in het logboek vastgelegd.
Hardwaresleutel ondersteunen|Een fysieke beveiligingssleutel kan worden gebruikt voor aanmelding en voor het ondertekenen van rapporten.
Sleutelkluis voor crew|Sleutels van de crew worden in een afgeschermde kluis bewaard en alleen op verzoek uitgegeven.
Persoonlijke sleutel per gebruiker|Iedere gebruiker heeft een eigen sleutel, zodat ondertekende stukken altijd aan één persoon zijn te koppelen.
Certificaat van herkomst|Een certificaat vermeldt waar, wanneer en met welk systeem een bestand is gemaakt.
Ondertekende tijdlijn|De tijdlijn van een productie wordt ondertekend, zodat niet later aan de volgorde te tornen valt.
Vertrouwensketen opzetten|Er wordt een keten van vertrouwde partijen opgezet, zodat elke schakel de ondertekening van de vorige kan controleren.
Sleutelback-up maken|Van elke sleutel wordt een veilige reservekopie gemaakt, zodat verlies niet fataal is.
Sleutelgebruik inzien|Je kunt opvragen wanneer en waarvoor een sleutel is gebruikt, zodat misbruik opvalt.
Certificaat voor externe partij|Een externe partij ontvangt een certificaat waarmee onze leveringen als echt te herkennen zijn.
Sleutelbeleid per productie|Per productie is vastgelegd wie sleutels mag maken, gebruiken en intrekken.
Tijdelijke sleutel uitgeven|Voor een korte klus wordt een sleutel uitgegeven die vanzelf verloopt na de afgesproken tijd.
Intrekken bij vertrek|Zodra iemand het bedrijf verlaat, wordt zijn persoonlijke sleutel automatisch ingetrokken.
"""),
    ("DX", "Gasten en tijdelijke toegang", """
Gast uitnodigen|Je nodigt een gast per e-mail uit voor een productie, waarna die een beperkte eigen toegang krijgt.
Gastlink met pincode|Naast de uitnodiging is er een pincode nodig, zodat de gastlink niet zomaar door anderen te gebruiken is.
Gast alleen preview geven|Een gast ziet alleen de previews en krijgt geen toegang tot de volledige bestanden.
Gastronde beperken in tijd|De toegang van een gast is alleen geldig tijdens de afgesproken periode en daarbuiten niet.
Gastgoedkeuring door eigenaar|Een verzoek van een gast om meer te mogen zien moet door de eigenaar worden goedgekeurd.
Verlopen van gasttoegang|Gasttoegang verloopt automatisch, zodat je niet hoeft te onthouden wie nog toegang heeft.
Gast intrekken direct|Je kunt de toegang van een gast op elk moment met één handeling intrekken.
Gastenlijst per productie|Per productie staat een overzicht van alle gasten met hun rechten en einddatum.
Gast zonder account|Een gast hoeft geen account aan te maken en krijgt toch tijdelijke, gecontroleerde toegang.
Gast met eigen map|Elke gast krijgt een eigen map waarin hij kan uploaden, gescheiden van het productiemateriaal.
Gast feedback laten geven|Een gast kan in de app commentaar geven op beelden, zonder de bestanden zelf te kunnen wijzigen.
Gast ziet alleen eigen selectie|Een gast krijgt alleen de onderdelen te zien die voor hem bedoeld zijn, niet de hele productie.
Gastaccount verlengen|Loopt een gastronde af, dan kun je die met één klik verlengen in plaats van opnieuw uitnodigen.
Bezoekerspas koppelen|Een bezoekerspas op de set wordt gekoppeld aan de digitale gasttoegang.
Gastregistratie bij binnenkomst|Bij aankomst wordt een gast geregistreerd, zodat de lijst van aanwezigheid klopt.
Gasten tellen per draaidag|Het systeem houdt per draaidag bij hoeveel gasten er waren en wie dat waren.
Externe monteur uitnodigen|Een externe monteur krijgt tijdelijk toegang tot alleen de bestanden die bij zijn opdracht horen.
Klant als gast toevoegen|Een klant kan als gast worden toegevoegd om mee te kijken, met rechten die je zelf bepaalt.
Tijdelijke ploeg toevoegen|Een hele tijdelijke ploeg wordt in één keer toegevoegd met een vaste einddatum voor de toegang.
Gasttoegang tot het logboek|Een gast kan alleen de delen van het logboek zien die voor hem relevant zijn en niet de rest.
"""),
    ("DY", "Privacy en gegevensbescherming", """
Gegevens bewaren volgens termijn|Voor elk soort gegeven is vastgelegd hoelang het bewaard blijft, waarna het automatisch wordt opgeruimd.
Persoonsgegevens filteren|Het systeem herkent bestanden met persoonsgegevens en behandelt die met extra zorg.
Gezichtsblur voorstellen|Bij het exporteren wordt voorgesteld om herkenbare gezichten te vervagen wanneer dat nodig is.
Beeltenis checken voor levering|Voor een levering wordt gecontroleerd of er mensen in beeld staan die daar geen toestemming voor hebben.
Grondslag per bestand|Per bestand wordt vastgelegd op welke grondslag het wordt verwerkt, zodat dit later te verantwoorden is.
Verzoek tot verwijdering|Een verzoek van iemand om zijn beelden te verwijderen wordt in het systeem geregistreerd en afgehandeld.
Recht op inzage verwerken|Een verzoek om inzage wordt bijgehouden, zodat je kunt laten zien dat er tijdig op is gereageerd.
Anoniem exporteren|Bij het exporteren kunnen namen en herkenbare gegevens worden weggelaten.
Metadata schonen bij export|Bij het exporteren wordt overtollige metadata verwijderd die niets met de taak te maken heeft.
Locatie verbergen in rapport|In rapporten kan de opnamelocatie worden verborgen als die vertrouwelijk is.
Vertrouwelijke map afschermen|Mappen met gevoelig materiaal worden extra afgeschermd en alleen voor bevoegden zichtbaar.
Verwerkersregister bijhouden|Het register van verwerkers waarmee wordt samengewerkt wordt in de software bijgehouden.
Datalek melden|Bij een datalek ondersteunt de software het vastleggen en melden volgens de wettelijke termijn.
Eigen bewaartermijn instellen|Voor elke klant kan een eigen bewaartermijn gelden, afhankelijk van de afspraken.
Automatisch opschonen|Materiaal waarvan de termijn is verstreken wordt automatisch opgeschoond, met een melding vooraf.
Getekende toestemming bewaren|Een getekend toestemmingsformulier wordt aan de betreffende opname gekoppeld.
Privacyverklaring onder de aandacht|Bij het aanmaken van een productie wordt de geldende privacyverklaring getoond en bevestigd.
Gevoelige opnames markeren|Opnames die gevoelig liggen worden gemarkeerd, zodat er extra zorgvuldig mee wordt omgegaan.
Dataminimalisatie toepassen|Van elke registratie wordt alleen bijgehouden wat echt nodig is, niet meer.
Pseudo-anonieme bestandsnaam|Bij het delen kunnen bestandsnamen worden vervangen door een code die naar de echte naam verwijst.
"""),
    ("DZ", "Afleverbewijs en ondertekening", """
Digitale handtekening vragen|Bij de levering zet de ontvanger een digitale handtekening, waarmee de ontvangst vastligt.
Ontvangstbevestiging vastleggen|Het moment waarop de klant de levering ontvangt wordt automatisch vastgelegd en bewaard.
Afleverformulier genereren|Een formulier met alle afgeleverde bestanden wordt automatisch gemaakt bij het leveren.
Ondertekend pakket|Het geleverde pakket wordt voorzien van een ondertekende verklaring met datum en inhoud.
Tijdstempel op aflevering|Aan de aflevering wordt een betrouwbare tijdstempel gehangen, zodat het moment vaststaat.
Getuige bij overdracht|Bij een belangrijke overdracht kan een tweede persoon als getuige meetekenen.
Afleververslag per klant|Per klant wordt een verslag gemaakt van wat wanneer is geleverd en wie het aannam.
Leveringsbevestiging per e-mail|De klant ontvangt een bevestiging per e-mail met een verwijzing naar het afleverbewijs.
Handtekening op tablet|De ontvanger tekent direct op een tablet, waarna de handtekening aan de levering wordt gehangen.
Handtekening met pincode|Naast de handtekening bevestigt de ontvanger met zijn pincode dat hij het pakket heeft aangenomen.
Ondertekening combineren|Handtekening, tijdstempel en inhoud worden samen tot één ondertekend bewijsstuk.
Afleverbon met foto|Aan de afleverbon kan een foto van het overhandigde pakket worden toegevoegd.
Ontvangst per productie|Per productie wordt bijgehouden wie de levering heeft aangenomen en wanneer.
Afleverdatum registreren|De afleverdatum wordt vastgelegd en gekoppeld aan de betreffende productie en klant.
Pakbon voor de post|Wordt materiaal per post verstuurd, dan hoort daar een pakbon met inhoud en verzendwijze bij.
Bewijs bij koerier|Bij overdracht aan een koerier wordt een bewijs met naam en tijd gegenereerd.
Weigeringsbewijs vastleggen|Weigert een ontvanger de levering, dan wordt dat met reden en tijdstip vastgelegd.
Naschrift bij aflevering|Later toegevoegde opmerkingen bij een levering blijven zichtbaar naast het oorspronkelijke bewijs.
Ondertekende hashverklaring|Een verklaring met de hashes van de geleverde bestanden wordt ondertekend, zodat de inhoud vaststaat.
Archiveren van afleverbewijzen|Alle afleverbewijzen worden overzichtelijk gearchiveerd en blijven opvraagbaar.
"""),
    ("EA", "Hashlijsten en controlebewijs", """
Hashlijst bij levering|Bij elke levering hoort een lijst met de hashes van alle bestanden, zodat de klant kan controleren.
Controlesom bij overdracht|Op het moment van overdracht worden de controlesommen berekend en vastgelegd.
Hash opnieuw berekenen|Je kunt de hash van een bestand later opnieuw laten berekenen om te zien of het nog klopt.
Vergelijk twee hashlijsten|Twee hashlijsten worden naast elkaar gelegd, zodat je ziet welke bestanden afwijken.
Merkle-boom opstellen|Voor grote hoeveelheden wordt een boom van hashes opgesteld, zodat je een heel pakket met één waarde kunt controleren.
Handtekening bij hashlijst|De hashlijst zelf wordt ondertekend, zodat niet later aan de lijst te sleutelen valt.
Hashlijst per productie|Per productie wordt een eigen hashlijst bewaard, gescheiden van andere opdrachten.
Verklaring van gelijkheid|Een korte verklaring stelt vast dat de levering en het origineel exact gelijk zijn.
Controlesom op de kaart|De controlesom wordt al bij het inlezen van de kaart berekend, zodat vroeg duidelijk is of alles klopt.
Controlesom na inname|Direct na de inname wordt de controlesom van de kopie opnieuw berekend en vergeleken.
Onafhankelijke controle|Een tweede partij of systeem herhaalt de controle, zodat het bewijs niet van één moment afhangt.
Steekproefsgewijze controle|Bij grote pakketten wordt een deel van de bestanden gecontroleerd, met een duidelijke rapportage van de uitkomst.
Controlemelding bij afwijking|Wijkt een controlesom af, dan komt er direct een melding met het bestand erbij.
Bewaar hashbewijs apart|Het hashbewijs wordt op een aparte, veilige plek bewaard, los van het materiaal zelf.
Hashvergelijking op afstand|Een klant op afstand kan zijn eigen hashes insturen, waarna het systeem ze automatisch vergelijkt.
Controlesom in het rapport|In elk rapport wordt de controlesom van de betrokken bestanden meegenomen.
Tweede controlesom methode|Naast de standaardmethode kan een tweede rekenwijze worden gebruikt, zodat een fout in één methode opvalt.
Controledossier samenstellen|Alle controlesommen, meldingen en uitkomsten worden gebundeld tot één controledossier.
Controlebewijs voor de klant|De klant ontvangt een overzichtelijk bewijs dat zijn materiaal compleet en onbeschadigd is overgekomen.
Historisch controlespoor|Alle eerdere controles blijven bewaard, zodat je de geschiedenis van een bestand kunt volgen.
"""),
    ("EB", "Dag- en weekrapportage", """
Dagrapport van de ingest|Aan het einde van de dag wordt automatisch een rapport gemaakt van alles wat er is ingenomen.
Weekoverzicht per klant|Per klant wordt een weekoverzicht gemaakt met de geleverde draaidagen en de hoeveelheid materiaal.
Maandrapport opstellen|Aan het einde van de maand wordt een overzichtsrapport gemaakt met de belangrijkste cijfers.
Rapportuna per draaidag|Het moment waarop het dagrapport automatisch wordt gemaakt is per productie in te stellen.
Export van het dagrapport|Het dagrapport is te exporteren en direct naar de leiding of klant te sturen.
Rapportage per operator|Per operator wordt bijgehouden hoeveel en wat er is ingenomen, voor overzicht en eerlijke verdeling.
Urenoverzicht per productie|De gewerkte uren per productie worden bijgehouden, zodat de administratie klopt.
Productievoortgang in cijfers|Een grafiek toont hoe ver een productie is, van inname tot levering.
Bestandsstatistieken per dag|Per dag wordt getoond hoeveel bestanden, van welk formaat en welke omvang er binnenkwamen.
Foutstatistieken per week|Per week wordt bijgehouden welke fouten en waarschuwingen er waren, zodat patronen opvallen.
Snelheidsrapport per schijf|Het rapport toont per schijf hoe snel er is geschreven, zodat een trage schijf opvalt.
Rapportage naar de leiding|De leiding ontvangt een beknopt overzicht met de belangrijkste gebeurtenissen en cijfers.
Grafiek van de week|Een eenvoudige grafiek vat de week samen, zodat trends in één oogopslag te zien zijn.
Automatisch dagverslag|Zonder handwerk wordt aan het einde van elke draaidag een kort verslag opgesteld.
Verslag per team|Elk team krijgt een eigen verslag met de onderdelen die voor dat team van belang zijn.
Verzamelrapport per maand|Alle dagrapporten worden gebundeld tot één maandoverzicht per afdeling.
Klantvriendelijk weekrapport|Het weekrapport voor de klant is begrijpelijk geschreven en bevat alleen wat de klant aangaat.
Rapportage op vaste tijden|Je kunt instellen op welke vaste tijden de rapporten automatisch worden gemaakt en verstuurd.
Vergelijk dag met dag|De cijfers van twee dagen worden naast elkaar gezet, zodat afwijkingen direct opvallen.
Jaaroverzicht van opdrachten|Een jaaroverzicht toont alle opdrachten en hun omvang, handig voor de planning van volgend jaar.
"""),
    ("EC", "Storingen en incidenten vastleggen", """
Storingsticket per kaart|Bij een leesfout of hapering maakt de software direct een ticket aan met kaart, tijdstip en omschrijving.
Foutcode bij inname|Elke afwijking krijgt een vaste code met uitleg, zodat support of de dienstdoende persoon meteen weet wat er speelt.
Escalatieladder bij storing|Een storing wordt na een instelbare tijd automatisch doorgeschoven naar de volgende verantwoordelijke persoon.
Incidenttijdlijn opbouwen|Alle gebeurtenissen rond een storing worden op een tijdlijn gezet van eerste melding tot oplossing.
Lezerstoring herkennen|De software merkt dat een kaartlezer wegvalt en meldt dat apart in plaats van alleen een mislukte kopie.
Schijffout doorgeven|Een schrijffout of slechte sector op een SSD wordt als incident gelogd met het betrokken bestand erbij.
Stroomuitval herstartlog|Na een stroomonderbreking legt de software vast waar de ingest stond en hoe die is hervat.
Netwerkstoring melden|Een onbereikbare server of afgebroken verbinding wordt als apart incident geregistreerd met de duur.
Storingen ordenen op soort|Incidenten worden ingedeeld in kaartlezer, schijf, netwerk en software, zodat patronen zichtbaar worden.
Ernstniveau per incident|Elk incident krijgt een niveau van hinderlijk tot kritiek, zodat de belangrijkste gevallen bovenaan staan.
Herstelactie vastleggen|Wat er is gedaan om een storing op te lossen wordt als notitie aan het incident toegevoegd.
Reproduceerstappen bewaren|Bij een terugkerend probleem worden de stappen om het te reproduceren bijgehouden voor de volgende keer.
Storingsmelding per bericht|Een kritieke storing gaat direct als bericht naar de dienstdoende persoon in plaats van alleen op het scherm.
Dashboard voor incidenten|Eén overzicht met alle openstaande en afgehandelde storingen per machine en per dag.
Wekelijks storingsoverzicht|Een kort weekrapport met het aantal incidenten, de oorzaken en de gemiddelde hersteltijd.
Onderhoudsmelding koppelen|Een storing die om onderhoud vraagt wordt aan een onderhoudsmelding gekoppeld in plaats van los gelaten.
Storing aan de klant melden|Bij vertraging door een storing kan de klant of de set een korte melding met de verwachte extra tijd ontvangen.
Storingsrapport genereren|Alle incidenten van een periode komen in één deelbaar rapport met oorzaak en oplossing.
Handmatige storingsnotitie|Een operator kan zelf een incident vastleggen dat de software niet automatisch ziet.
Storingshistorie per machine|Per werkstation is te zien welke storingen zich eerder voordeden en hoe vaak.
"""),
    ("ED", "Klantrapportage op maat", """
Rapportsjabloon per klant|Voor elke klant is een eigen sjabloon met vaste velden, volgorde en benaming van het rapport bewaard.
Eigen huisstijl in het rapport|Kleuren, logo en lettertype van Werdens Media of van de klant worden in het rapport gebruikt.
Rapportvelden zelf kiezen|Per klant is in te stellen welke informatie wel en niet in het rapport terechtkomt.
Samenvattingskaart maken|Een compacte kaart met de kerncijfers van een levering, geschikt om snel door te sturen.
Klantlogo invoegen|Het logo van de opdrachtgever wordt automatisch op het voorblad van het rapport geplaatst.
Meertalige klantrapportage|Het rapport is in het Nederlands en het Engels op te maken voor internationale opdrachtgevers.
Grafieken in het rapport|Aantallen bestanden, volumes en verwerkte tijd worden als eenvoudige grafiek getoond.
Totalen per productie|Per productie staan de aantallen, duur en omvang overzichtelijk bij elkaar.
Rapportperiode instellen|Kies of het rapport een dag, een week of een maand beslaat en welke periode precies.
Automatische rapportverzending|Het rapport gaat volgens schema vanzelf naar de opgegeven klantcontacten.
Rapportplanning per klant|Per klant is te kiezen op welke dag en welk tijdstip het overzicht wordt verstuurd.
Klantspecifieke samenvatting|De samenvatting gebruikt de begrippen en scènenamen die deze klant gewend is.
Rapport als PDF en spreadsheet|Hetzelfde overzicht komt beschikbaar als leesbaar document en als rekenblad.
Rapportnummer toekennen|Elk rapport krijgt een eigen nummer, zodat later naar het juiste exemplaar is te verwijzen.
Goedkeuringsstempel op rapport|Een rapport kan na controle van een stempel met naam en datum worden voorzien.
Vertrouwelijkheid markeren|Op verzoek wordt het rapport voorzien van een zichtbare vertrouwelijkheidsvermelding.
Rapportvoorbeeld bekijken|Voor het versturen is een voorbeeld van het rapport te bekijken en zo nodig aan te passen.
Archief van verstuurde rapporten|Alles wat eerder naar een klant is gegaan blijft terug te vinden in een eigen archief.
Rapport klaarzetten in portaal|Het rapport wordt klaargezet in een beveiligde omgeving waar de klant het zelf kan ophalen.
Reactie van klant verwerken|Korte terugkoppeling van de klant op een rapport is vast te leggen bij dat rapport.
"""),
    ("EE", "Archivering van bewijs", """
Bewijskluis per productie|Alle bewijsstukken van één productie worden op één afgeschermde plek bij elkaar bewaard.
Onveranderlijke bewijsmap|Een eenmaal vastgelegde bewijsmap kan alleen worden aangevuld en niet meer gewijzigd.
Tijdstempel bij archivering|Op het moment van archiveren wordt een vertrouwde tijdstempel aan het bewijs toegevoegd.
Bewaarperiode instellen|Per klant of productie is vast te leggen hoe lang het bewijs bewaard moet blijven.
Bewijshash vastleggen|Van elk gearchiveerd bewijsstuk wordt een controlesom bewaard om later wijziging te kunnen aantonen.
Bewijskaart genereren|Een korte kaart met de kerngegevens van het bewijs, geschikt om mee te sturen of af te drukken.
Notarisattest koppelen|Een extern attest of verklaring kan als extra bewijsstuk aan de productie worden gehangen.
Bewijsindex doorzoeken|Alle bewijsstukken zijn doorzoekbaar op productie, klant, datum en soort stuk.
Bewijs digitaal ondertekenen|Een bewijsstuk kan van een digitale ondertekening worden voorzien voordat het wordt gearchiveerd.
Bewaarbeleid bewaken|De software waarschuwt wanneer bewijs binnenkort volgens het beleid verwijderd zou worden.
Bewijsuitvoer voor juridisch|Een compleet, netjes gebundeld bewijspakket is op te leveren voor een juridische kwestie.
Bewijsketen bewaken|Wie het bewijs heeft aangemaakt, bekeken en gewijzigd wordt in een vaste keten vastgelegd.
Versleutelde bewijsbewaring|Bewijsstukken worden versleuteld opgeslagen, met de sleutel apart onder beheer.
Ophaalverzoek voor bewijs|Een verzoek om een bewijsstuk op te halen wordt gelogd en aan de juiste persoon gekoppeld.
Bewijshistorie per bestand|Per bewijsstuk is te zien wanneer het is toegevoegd, bekeken en gearchiveerd.
Verwijderbewijs vastleggen|Als een bewijsstuk wordt verwijderd, blijft vastgelegd wie dat deed en met welke reden.
Bewijs bundelen als PDF|Losse bewijsstukken worden met één handeling tot één PDF-bundel samengevoegd.
Externe bewijsopslag|Bewijs kan naast de eigen schijf ook op een externe of cloudlocatie worden bewaard.
Jaarlijkse bewijscontrole|Een geplande controle verifieert dat alle bewijsstukken nog aanwezig en leesbaar zijn.
Bewijs overdragen bij verkoop|Bij overdracht van apparatuur of bedrijf is het bijbehorende bewijs netjes over te dragen.
"""),
    ("EF", "Preview en proxy's", """
Proxyresolutie kiezen|Per productie is in te stellen op welke resolutie en kwaliteit de proxy's worden gemaakt.
Halve resolutie preview|Een lichte voorvertoning op halve resolutie maakt snel door de opnames bladeren mogelijk.
Snelle scrubproxy|Een extra lichte proxy zodat vlot spoelen en zoeken in een lange draaidag soepel blijft.
Preview zonder omzetten|Waar het kan wordt het origineel direct afgespeeld, zonder eerst een proxy te hoeven maken.
Meerdere proxyformaten|Naast één standaardproxy zijn ook zwaardere en lichtere varianten beschikbaar per gebruik.
Proxy naar de cloud zetten|De lichte bestanden gaan naar een cloudlocatie terwijl de originelen lokaal blijven.
Reviewlink genereren|Een beveiligde link naar de preview is met één handeling te maken en te delen.
Watermerk op de preview|Het reviewmateriaal krijgt een zichtbaar merkteken om doorsturen tegen te gaan.
Preview op een tablet|De voorvertoning is prettig te bekijken op een tablet of telefoon, ook op de set.
Proxies per scène|Proxies worden per scène gegroepeerd zodat je per opnameonderdeel kunt terugkijken.
Lichte montageversie|Een direct te monteren lichte versie van het materiaal voor een eerste ruwe cut.
Proxycache beheren|De software houdt bij hoeveel ruimte de proxy's innemen en ruimt oude exemplaren op.
Tijdcode in de preview|In de voorvertoning zijn tijdcode en clipnaam zichtbaar voor snelle verwijzing.
Voorvertoning op de set|Het resultaat van de ingest is al op de set te bekijken zonder naar de montagekamer te gaan.
Directe proxy bij inname|De proxy wordt al tijdens het innemen gemaakt, zodat er daarna niets meer te wachten is.
Proxykleur behouden|De lichte versie houdt de kleurgetrouwheid van het origineel zo goed als nodig is.
Soepele previewbuffering|De voorvertoning speelt vloeiend af ook bij langzaam netwerk of een externe schijf.
Proxy opruimen na montage|Na afronding van de montage kunnen de zware proxy's volgens beleid worden verwijderd.
Referentiepreview delen|Een vaste referentieversie van de preview is te delen met de klant of de eindregie.
Preview op afstand bekijken|De voorvertoning kan op een andere locatie worden bekeken via een beveiligde verbinding.
"""),
    ("EG", "Contactsheets en thumbnails", """
Contactsheet per draaidag|Eén vel met thumbnails van alles wat die dag is ingenomen, zodat je in één oogopslag ziet wat er is.
Thumbnail-raster maken|De thumbnails worden in een instelbaar raster van rijen en kolommen naast elkaar gezet.
Contactsheet als PDF|Het overzicht komt beschikbaar als net afdrukbare PDF met vaste indeling.
Contactsheet langs de tijdlijn|De thumbnails worden op tijdcode geordend tot een strook die het verloop van de dag laat zien.
Thumbnails met tijdcode|Onder elke thumbnail staat de bijbehorende tijdcode en clipnaam voor snelle verwijzing.
Contactsheet van de selectie|Alleen de gemarkeerde of gekozen clips komen op een apart contactsheet terecht.
Contactsheet op A4|Het overzicht wordt zo opgemaakt dat het precies op een A4 past om af te drukken.
Meerdere frames per clip|Uit één clip worden een paar frames naast elkaar gezet in plaats van alleen het eerste beeld.
Kleuraccent in het raster|Het contactsheet gebruikt de huisstijl van Werdens Media voor een verzorgde indruk.
Contactsheet per scène|Elke scène krijgt een eigen overzicht, zodat je per opnameonderdeel kunt beoordelen.
Thumbnailresolutie instellen|De grootte en kwaliteit van de thumbnails zijn per gebruik aan te passen.
Watermerk op het contactsheet|Een zichtbaar merkteken voorkomt dat het overzicht ongewenst wordt doorgegeven.
Contactsheet met index|Naast de beelden komt een genummerde lijst met de bijbehorende bestandsnamen erbij.
Automatische posterframe|De software kiest zelf een representatief beeld per clip als beginpunt van de thumbnail.
Thumbnails per uur|De beelden van een lange dag worden per uur gegroepeerd voor overzicht en orde.
Contactsheet met logo|Op het overzicht staat het logo van de productie of de klant voor herkenbaarheid.
Snel contactsheet maken|Met één handeling wordt het overzicht gemaakt zonder handmatig beelden te selecteren.
Contactsheet exporteren|Het overzicht is naar een gewenste map of locatie te exporteren voor verdere verspreiding.
Thumbnails in het rapport|De kleine beelden worden aan het leveringsrapport toegevoegd als visuele samenvatting.
Slimme thumbnailkeuze|De software vermijdt lege of onscherpe beelden en kiest een bruikbaar frame per clip.
"""),
    ("EH", "Metadata en tijdcode", """
Tijdcode normaliseren|Alle tijdcode wordt naar één vaste vorm omgezet, zodat verschillen tussen camera's verdwijnen.
Vrijloop of externe tijdcode|De software herkent of tijdcode vrij liep of van buitenaf werd aangeleverd en meldt dat.
Metadatasjabloon invullen|Vaste velden zoals klant, productie en locatie worden automatisch ingevuld bij inname.
Tijdcode-offset corrigeren|Als een camera een verkeerde tijdcode had, is het verschil later alsnog te corrigeren.
Clipmetadata bewerken|Na de ingest kunnen velden van een clip worden aangevuld of rechtgezet zonder het bestand zelf te wijzigen.
Tijdcode uit audiobestand|De tijdcode wordt ook uit losse audiobestanden gelezen zodat beeld en geluid te koppelen zijn.
Metadata-export als CSV|Alle metadata komt als rekenblad beschikbaar voor administratie of verdere verwerking.
Camerametadata behouden|De oorspronkelijke velden van de camera blijven ongewijzigd naast de aanvullingen staan.
Tijdcodeverschil melden|Loopt de tijdcode van een camera af ten opzichte van de rest, dan wordt dat direct gemeld.
Metadata controleren|Bij inname wordt gecontroleerd of verplichte velden aanwezig en logisch zijn.
Trefwoorden aan clips hangen|Aan clips kunnen trefwoorden worden gehangen voor sneller terugvinden in de montage.
Projectmetadata koppelen|Alle clips van een productie delen dezelfde projectgegevens in de metadata.
Tijdcode op 24 uur|De weergave van tijdcode is in te stellen op een etmaal in plaats van oplopend door de dag heen.
Metadata uit nevenbestand|Gegevens uit losse camera- of geluidsbestanden worden aan de clip gekoppeld.
Locatiegegevens vastleggen|Waar de opname is gemaakt wordt in de metadata bewaard voor later overzicht.
Doorzoeken op metadata|Al het ingenomen materiaal is te doorzoeken op tijdcode, clipnaam, klant en datum.
Aanloop-tijdcode bewaren|De tweede tijdcode die sommige camera's meesturen wordt apart bewaard voor het synchroniseren.
Meerdere tijdcodes tonen|Verschillende tijdcodevarianten naast elkaar in het overzicht, met het verschil erbij.
Metadata in het beeld|Tijdcode en clipnaam kunnen in de voorvertoning over het beeld worden gelegd.
Tijdcode-kwaliteit meten|De software controleert of de tijdcode van een opname stabiel en betrouwbaar verloopt.
"""),
    ("EI", "Kleur en LUT's", """
LUT automatisch toepassen|Per productie wordt een vaste LUT meteen op de preview toegepast voor een bruikbaar beeld.
Camera-LUT herkennen|De software leest uit de metadata welke LUT of look bij de opname hoort en gebruikt die.
LUT-bibliotheek beheren|Alle gebruikte LUT's worden op één plek bewaard, met een naam en notitie per stuk.
Look per productie|Elke productie heeft een eigen vastgelegde look die bij inname al wordt toegepast.
Kleurcheck met testkaart|Wordt er met een kleurenkaart gewerkt, dan wordt die bij inname herkend en als referentie bewaard.
Log naar Rec709-preview|Het logmateriaal wordt voor de voorvertoning omgezet naar een normaal uitziend beeld.
LUT op preview toepassen|De gekozen look is te zien in de lichte versie zonder het origineel aan te tasten.
Kleurruimte detecteren|De software leest welke kleurruimte een bestand gebruikt en meldt afwijkingen.
Witbalansnotitie bewaren|Opmerkingen over licht en witbalans van de set worden bij het materiaal bewaard.
Kleurversie naast origineel|Een ingekleurde versie blijft naast het origineel staan zodat niets verloren gaat.
LUT naar montage exporteren|De gebruikte LUT's worden met het project meegeleverd zodat de montage hetzelfde beeld houdt.
HDR naar SDR-preview|HDR-materiaal wordt voor de voorvertoning naar een gewone weergave omgezet.
Kleurprofiel per camera|Elke camera krijgt een vast kleurprofiel binnen de productie voor consistente beelden.
Referentiebeeld inkleuren|Een gekozen referentieframe wordt ingekleurd als voorbeeld voor de verdere afwerking.
Waarschuwing bij kleurafwijking|Wijkt één camera duidelijk af in kleur, dan wordt dat bij inname gemeld.
CDL-bestand meenemen|Kleurcorrecties in CDL-vorm worden met het materiaal bewaard voor gebruik in de montage.
Kleurconsistente previews|Alle lichte versies binnen een productie zien er hetzelfde uit in kleur.
Versiegeschiedenis van LUT's|Wanneer een LUT is gewijzigd en welke versie is gebruikt blijft vastgelegd.
Kleurmatch tussen camera's|Beelden van verschillende camera's binnen één scène worden op kleur op elkaar afgestemd.
ACES-workflow voorbereiden|Materiaal wordt klaargezet voor een vaste kleurpijplijn volgens de ACES-standaard.
"""),
    ("EJ", "Audio en sync", """
Audiosporen uitlijnen|Beeld en geluid van verschillende bronnen worden op tijdcode automatisch op elkaar gezet.
Externe audiorecorder koppelen|Losse audiorecorders worden als bron ingelezen en aan de juiste clips gekoppeld.
Audiosync op tijdcode|Bij ontbrekende klapper wordt het geluid op tijdcode aan het beeld gekoppeld.
Klapper automatisch herkennen|De software herkent een klap op de klapper en lijn geluid en beeld daarop uit.
Markeringsmoment voor sync|Ook zonder klapper wordt een duidelijk moment gekozen om beeld en geluid op te lijnen.
Meerdere audiosporen mengen|Meerdere geluidssporen van één opname worden bij elkaar gehouden voor de montage.
Audio-offset corrigeren|Een vaste afwijking in het geluid wordt met één instelling rechtgezet.
Ontbrekend geluid melden|Een clip zonder geluidsspoor wordt meteen gemarkeerd zodat het op de set nog opvalt.
Referentietoon toevoegen|Aan het begin van een opname wordt een vaste toon gezet voor niveaucontrole.
Spraak voorbereiden|Het geluid wordt klaargezet voor verdere bewerking zoals transcriptie of nasynchronisatie.
Audioniveau normaliseren|De geluidssterkte van het materiaal wordt op een vast niveau gebracht voor het luisteren.
Klokverschil meten|Het verschil tussen de klok van de geluidsrecorder en de camera wordt gemeten en gemeld.
Ambientspoor scheiden|Een apart opgenomen omgevingsgeluid wordt losgehouden van de spraak.
Audiosporen benoemen|Sporen krijgen duidelijke namen zoals dialoog en ambiente in plaats van nummers.
Sync bij meerdere camera's|Bij meerdere camerastandpunten wordt het geluid aan al die beelden gekoppeld.
Waarschuwing bij start|Als bij inname blijkt dat een geluidsspoor mist, verschijnt direct een melding.
Achtergrondgeluid labelen|Storend achtergrondgeluid of storing wordt in de metadata gelabeld voor de nabewerking.
Synchronisatie controleren|Na het koppelen wordt automatisch gecontroleerd of beeld en geluid echt gelijk lopen.
Rapport na het synchroniseren|Een kort overzicht laat per clip zien of en hoe het geluid is gesynchroniseerd.
Audiopreview maken|Een lichte geluidsversie om snel te kunnen beluisteren zonder het origineel te openen.
"""),
    ("EK", "Transcoderen en leverformaten", """
Leverprofiel per klant|Voor elke klant is een vast profiel met formaat, resolutie en benaming van de levering bewaard.
Formaten naast elkaar maken|Uit hetzelfde materiaal worden in één handeling meerdere leverformaten gemaakt.
Lichte leverversie maken|Naast het origineel wordt een lichtere versie gemaakt voor wie geen zwaar bestand nodig heeft.
ProRes als leverbestand|Een ProRes-versie voor montage of archief wordt met vaste instellingen gemaakt.
Levermap per kanaal|De leveringen worden per kanaal of per bestemming in eigen mappen gezet.
Omzetten naar MXF|Materiaal wordt naar MXF omgezet voor omroepen of systemen die dat formaat vragen.
Generator voor webvideo|Een direct online te plaatsen versie wordt met de juiste instellingen gemaakt.
Thumbnail uit de levering|Bij het omzetten wordt meteen een passend beeld voor de levering gemaakt.
Formaat per omroep|Vaste omzetsjablonen voor omroepen met hun eigen eisen aan formaat en naamgeving.
Leverpakket bundelen|Alle bestanden van een levering worden tot één net pakket met inhoudsopgave samengevoegd.
Wachtrij voor transcoderen|Om te zetten opdrachten staan in een wachtrij met voortgang en voorrang per opdracht.
Omzetten op de achtergrond|Transcoderen loopt door terwijl aan andere taken op de machine gewerkt kan worden.
Resolutie schalen bij levering|Het materiaal wordt naar de gewenste resolutie geschaald zonder het origineel te wijzigen.
Framerate aanpassen|Bij levering is de framerate naar de eisen van de bestemming om te zetten.
Ondertiteling inleveren|Een ondertitelspoor wordt aan de levering toegevoegd waar dat nodig is.
HDR-leverbestand maken|Voor moderne schermen wordt een HDR-versie van de levering gemaakt.
Leverformaat controleren|Na het omzetten wordt gecontroleerd of het bestand aan de afspraken voldoet.
Transcode herstarten|Een mislukte omzetting wordt zonder dataverlies opnieuw opgepakt.
Leverbestand valideren|Afspelen en meten controleren of het geleverde bestand echt in orde is.
Omzetsjabloon beheren|Alle omzetprofielen zijn op één plek te beheren, aan te passen en te hergebruiken.
"""),
    ("EL", "Werkbonnen en kaartregistratie", """
Digitale werkbon per kaart|Elke kaart die binnenkomt krijgt een digitale werkbon met wie, welke camera en welke scène.
Kaartregistratie bij inname|Het moment van afgifte en inname van een kaart wordt in een vast register bijgehouden.
Aftekenen van kaartafgifte|Wie de kaart afgeeft en wie hem aanneemt tekenen dit digitaal af.
Werkbon naar de klant|De werkbon is te delen met de klant als overzicht van wat er is ingenomen.
Kaartnummer uitgeven|De software geeft kaartnummers uit volgens een vaste reeks zodat er geen verwarring ontstaat.
Kaartstatus bijhouden|Van elke kaart is te zien of hij binnen is, wordt ingelezen, klaar is of terug naar de set gaat.
Barcode op de werkbon|Een streepjescode op de werkbon maakt snel en foutloos terugvinden mogelijk.
Handtekening op werkbon|De afgifte kan met een digitale handtekening worden bekrachtigd.
Werkbon als PDF|De werkbon komt beschikbaar als net afdrukbaar document voor de administratie.
Kaartterugname registreren|Het moment waarop een kaart weer wordt teruggegeven wordt apart vastgelegd.
Kaartverantwoordelijke vastleggen|Per kaart staat wie er op dat moment verantwoordelijk voor is.
Werkboncorrectie met reden|Een fout op een werkbon wordt rechtgezet, met vermelding van reden en wie het deed.
Kaartbijlage fotograferen|Een foto van de kaart of het label wordt als bijlage aan de werkbon gehangen.
Archief van werkbonnen|Alle werkbonnen blijven doorzoekbaar bewaard voor later terugvinden en controle.
Automatische werkbonopmaak|De werkbon wordt grotendeels automatisch gevuld uit de gegevens van de ingest.
Kaartlocatie volgen|Van elke kaart is te zien op welke locatie of bij wie hij zich bevindt.
Meerdere kaarten per werkbon|Kaarten die bij elkaar horen worden op één werkbon afgehandeld.
Werkbon per draaidag|Alle kaarten van één draaidag komen samen op één overzichtelijke werkbon.
Kaartterugmelding naar set|Zodra een kaart veilig is ingenomen krijgt de set daar automatisch bericht van.
Reeks werkbonnummers|Werkbonnen krijgen een doorlopend nummer volgens een vaste reeks per jaar.
"""),
    ("EM", "Draaidagplanning", """
Draaidagkalender importeren|Haal de draaidagen en locaties uit de agenda van het productieteam binnen, zodat de ingest-software weet wanneer en waar het werk plaatsvindt.
Ingestplan per draaidag|Maak per draaidag een plan met de verwachte kaarten, camera's en bestemmingen, zodat niemand op de set hoeft te bedenken wat er ingenomen moet worden.
Verwachte kaartenlijst|Zet vooraf op een lijst welke kaarten en bronnen op een dag binnenkomen, en vink ze tijdens de ingest af zodra ze daadwerkelijk verwerkt zijn.
Tijdvenster per productie|Ken aan elke productie een tijdvak toe waarbinnen de ingest hoort te lopen, zodat het systeem kan melden wanneer iets te laat begint of eindigt.
Automatische dagindeling|Laat de software zelf een haalbare indeling voorstellen op basis van kaartgrootte, lezersnelheid en de beschikbare tijd op de dag.
Buffertijd inplannen|Houd standaard ruimte vrij tussen twee innames, zodat een tegenvallende kaart of een trage lezer de rest van het schema niet ontregelt.
Meerdere ploegen plannen|Ondersteun draaidagen die in ploegen verlopen, met eigen taken en eigen voortgang per ploeg in plaats van één gedeelde lijst.
Ploegwissel markeren|Leg het moment van een ploegwissel vast, zodat duidelijk is welke ploeg welke kaarten heeft ingenomen en waar een volgende ploeg verdergaat.
Pauzemomenten vastleggen|Noteer de pauzes van de dag in de planning, zodat de ingest niet precies tijdens een pauze om aandacht of een handeling vraagt.
Reserveblok inroosteren|Plan bewust een leeg blok in voor onvoorzien werk, zoals een extra kaart, een hercontrole of een levering die later binnenkomt.
Herinnering voor ingest|Stuur een herinnering naar de verantwoordelijke voordat een geplande ingest begint, zodat de lezer en de schijven op tijd klaarstaan.
Taken toewijzen per dag|Wijs per draaidag concrete taken toe aan mensen, van kaart ophalen tot en met het vrijgeven van de schijf, met een duidelijke eigenaar.
Voortgang per draaidag|Toon per dag hoeveel van het geplande materiaal al is ingenomen en wat er nog openstaat, zonder dat iemand een apart overzicht hoeft te maken.
Uitloop van een dag|Meld het wanneer de ingest langer duurt dan gepland, met een schatting hoeveel tijd er nog nodig is voordat de dag afgerond kan worden.
Planning van een nachtdraai|Ondersteun draaidagen die 's nachts plaatsvinden, met eigen tijdzones, eigen vensters en een aangepast schema voor de ingest.
Locaties in de planning|Koppel elke draaidag aan een of meer locaties, zodat duidelijk is waar het materiaal vandaan komt en waar het naartoe gaat.
Reistijd tussen locaties|Houd rekening met reistijd tussen locaties op één dag, zodat de planning realistisch blijft als kaarten pas laat op een volgende plek aankomen.
Dagafsluiting forceren|Laat de software een draaidag pas afsluiten als alle geplande kaarten zijn ingenomen of bewust als openstaand zijn gemarkeerd.
Planning exporteren naar agenda|Zet het ingestplan als afspraken in een gedeelde agenda, zodat het hele team dezelfde tijden en verantwoordelijkheden ziet.
Draaidag vergelijken met werkelijkheid|Zet de planning naast wat er echt is gebeurd, zodat duidelijk wordt waar de inschatting structureel te ruim of te krap was.
"""),
    ("EN", "Communicatie met de set", """
Setmeldingen versturen|Stuur korte berichten naar de set over de voortgang van de ingest, zodat de productie niet telkens hoeft te vragen hoe ver het is.
Bericht bij ingest gereed|Meld automatisch wanneer een kaart volledig is ingenomen en geverifieerd, zodat de kaart veilig vrijgegeven kan worden.
Waarschuwing bij achterstand|Geef een waarschuwing zodra de ingest achterloopt op het schema, met de reden erbij zodat de set kan bijsturen.
Kanaal per productie|Geef elke productie een eigen communicatiekanaal, zodat meldingen van verschillende sets niet door elkaar lopen.
SMS bij noodgeval|Stuur bij een ernstige fout een sms naar een aangewezen persoon, voor het geval niemand naar het scherm of de app kijkt.
E-mail naar productieleiding|Stuur een samenvatting per e-mail naar de productieleiding, met daarin wat er is ingenomen en wat nog openstaat.
Statusbord bij de walkietalkie|Toon de actuele status op een scherm bij de walkietalkie, zodat de set in één oogopslag ziet hoe de ingest ervoor staat.
Grote statusdisplay|Zet een groot, goed leesbaar statusscherm bij de ingestpost, zodat de voortgang van veraf zichtbaar is zonder op een laptop te kijken.
Geluidssignaal bij fout|Laat een duidelijk geluid klinken wanneer iets misgaat, zodat een operator die met zijn rug naar het scherm staat het toch opmerkt.
Kleurcodering op het scherm|Gebruik vaste kleuren voor goed, bezig, wachtend en fout, zodat de status zonder lezen te begrijpen is voor iedereen op de set.
Pushbericht naar de app|Stuur een pushmelding naar de telefoon van de verantwoordelijke wanneer zijn handeling nodig is of iets klaar is.
Chat-koppeling met de set|Koppel de software aan de chat die de set al gebruikt, zodat meldingen op de plek komen waar het team toch al leest.
Vooraf ingestelde tekstberichten|Gebruik vaste, korte standaardberichten voor de meest voorkomende situaties, zodat niemand een melding hoeft te typen.
Melding aan de DIT|Bereik de digital imaging technician rechtstreeks met de meldingen die voor hem bedoeld zijn, los van de algemene setcommunicatie.
Meldroute bij storing|Wie waarschuwt wie staat per productie vast; de meldroute legt naam, rol en tijdstip van elke melding vast in het logboek.
Stille modus tijdens opname|Zet alle geluids- en schermmeldingen stil zolang er wordt opgenomen, zodat de ingest de opname niet verstoort.
Bevestiging vragen op afstand|Laat iemand op afstand een handeling bevestigen voordat de ingest doorgaat, handig wanneer de verantwoordelijke niet naast het systeem staat.
Meertalige setmeldingen|Toon meldingen in de taal die de set spreekt, zodat internationale ploegen de status even goed begrijpen als het vaste team.
Statuslink voor de set|Deel een beveiligde link waarop de set de voortgang live kan volgen, zonder in te loggen op het volledige systeem.
Samenvatting aan einde dag|Stuur aan het einde van de draaidag automatisch een kort overzicht van alles wat is ingenomen en wat nog openstaat.
"""),
    ("EO", "Productiesjablonen", """
Sjabloon per productietype|Maak een apart sjabloon voor elk soort productie, zodat een commercial, documentaire of evenement elk zijn eigen vaste aanpak krijgt.
Sjabloon voor de mapstructuur|Leg de gewenste mappenstructuur vast in een sjabloon, zodat elke productie op dezelfde manier op de schijven en in de cloud terechtkomt.
Sjabloon voor de naamconventie|Bewaar per productietype de regels voor bestandsnamen, zodat nieuwe medewerkers automatisch dezelfde naamgeving aanhouden.
Sjabloon met vaste metadata|Vul standaardvelden zoals klant, project en cameraman in een sjabloon, zodat die niet per ingest opnieuw worden ingevoerd.
Sjabloon kopieren|Dupliceer een bestaand sjabloon en pas het aan voor een nieuwe klant of een nieuwe reeks, in plaats van alles vanaf nul op te bouwen.
Sjabloon delen met team|Laat sjablonen binnen het team gedeeld worden, zodat een goede aanpak niet op één laptop blijft staan maar voor iedereen beschikbaar is.
Sjabloon versiebeheer|Houd bij welke versie van een sjabloon in gebruik is en wat er tussen versies is veranderd, zodat oude producties reproduceerbaar blijven.
Standaard ingestprofiel|Koppel een vast ingestprofiel aan een sjabloon, met de controles, mappen en meldingen die bij dat type werk horen.
Sjabloon voor documentaire|Een sjabloon voor langdurige documentaires, met veel ruwe bestanden, lange draaidagen en een uitgebreide bewaarperiode.
Sjabloon voor commercial|Een sjabloon voor korte commercialproducties, met strakke leverdata, vaste naamgeving en snelle goedkeuring door de klant.
Sjabloon voor trouwerij|Een sjabloon voor trouwdagen, met meerdere camera's, losse audiosporen en een levering die vaak binnen enkele dagen wordt verwacht.
Sjabloon voor evenement|Een sjabloon voor evenementen, met veel kaarten op één dag, meerdere operators en een snelle eerste controle op de dag zelf.
Sjabloon importeren|Importeer een sjabloon dat een collega of een andere vestiging heeft gemaakt, zodat een beproefde aanpak meteen te gebruiken is.
Sjabloon exporteren|Exporteer een sjabloon als bestand om het te bewaren, te delen of op een andere machine in gebruik te nemen.
Sjabloon vergrendelen|Vergrendel een sjabloon dat klaar en goedgekeurd is, zodat het niet per ongeluk wordt aangepast tijdens een drukke draaidag.
Sjabloon met vooraf ingestelde meldingen|Neem in een sjabloon meteen de gewenste meldingen op, zodat de set bij een nieuw project vanaf minuut één op de hoogte blijft.
Sjabloon voor vaste opdrachtgever|Bewaar een vast sjabloon per terugkerende opdrachtgever, zodat elke nieuwe opdracht met dezelfde afspraken en structuur begint.
Sjabloon-variabelen invullen|Laat bij het starten van een productie alleen de variabele velden zoals datum en klantnaam invullen, terwijl de rest vaststaat.
Sjabloonvoorbeelden bekijken|Toon een paar ingevulde voorbeelden van elk sjabloon, zodat duidelijk is hoe een goed ingerichte productie eruitziet.
Fout in sjabloon signaleren|Waarschuw wanneer een sjabloon ontbrekende of tegenstrijdige instellingen bevat, zodat een fout pas opvalt voordat de ingest begint.
"""),
    ("EP", "Materiaal van derden", """
Materiaal van derden innemen|Neem kaarten en schijven van andere bedrijven of freelancers op dezelfde zorgvuldige manier in als het eigen materiaal.
Externe levering registreren|Leg vast wie welk materiaal heeft geleverd, wanneer het binnenkwam en met welke afspraken, zodat de herkomst altijd terug te vinden is.
Kaart van een ander bedrijf|Lees kaarten van een ander merk of formaat in zonder dat de operator eerst hoeft uit te zoeken hoe ze in elkaar zitten.
Droneleverancier-materiaal innemen|Verwerk het materiaal dat een droneleverancier aanlevert, met de afwijkende mapstructuur en bestandsnamen die daarbij horen.
Materiaal uit het buitenland|Ondersteun leveringen uit het buitenland, met andere tijdzones, naamgeving en soms een ander bestandssysteem.
Onbekende camera behandelen|Herken een camera die de software nog niet kent en leid de mapstructuur zelf af, zodat nieuw materiaal niet blijft liggen.
Externe harde schijf innemen|Neem een losse externe schijf van een derde veilig in, met dezelfde controles en hetzelfde bewijs als bij een eigen kaart.
USB-stick verwerken|Verwerk kleine leveringen via een usb-stick, met een aparte controle omdat zulke sticks vaker onvolledig of beschadigd zijn.
WeTransfer-bijlage innemen|Haal een levering via WeTransfer of een vergelijkbare dienst binnen en registreer die als externe bron in de productie.
Materiaal van een tweede unit|Voeg het materiaal van een tweede opname-eenheid samen met het eigen werk, zodat de productie weer één geheel wordt.
Kleurprofiel van derden|Neem het kleurprofiel of de LUT die een andere partij meelevert over, zodat het beeld consistent blijft in de nabewerking.
Verplichte leveringscheck|Controleer een externe levering op volledigheid en leesbaarheid voordat het materiaal de eigen opslag in mag.
Bronherkomst vastleggen|Leg per bestand vast van welke bron het komt, zodat later altijd te herleiden is welk materiaal bij wie vandaan kwam.
Leveringsbewijs genereren|Maak automatisch een bewijs van ontvangst voor de leverancier, met tijdstip, omvang en een controlesom per bestand.
Externe bestanden hernoemen|Hernoem aangeleverde bestanden volgens de eigen conventie, terwijl de oorspronkelijke naam bewaard blijft voor de herkomst.
Materiaal quarantaine plaatsen|Zet verdacht of onvolledig materiaal apart in een quarantainemap, zodat het niet per ongeluk in de productie belandt.
Onbekende codec accepteren|Toon welk bestandsformaat een levering gebruikt en of de eigen software het kan lezen, voordat er iets wordt weggegooid.
Leveringsafwijking melden|Meld het wanneer een levering afwijkt van wat is afgesproken, zoals een ontbrekende kaart of een ander formaat dan verwacht.
Vertrouwde leverancierslijst|Houd een lijst bij van leveranciers waarvan materiaal zonder extra controle kan worden aangenomen, met de mogelijkheid die aan te passen.
Materiaal van derden archiveren|Archiveer extern materiaal samen met het eigen werk, maar met een aparte markering zodat de herkomst bewaard blijft.
"""),
    ("EQ", "Klantafstemming op locatie", """
Klantprofiel op locatie|Toon op locatie meteen het profiel van de klant, met de afspraken over naamgeving, levering en bewaartermijn.
Voorkeuren per klant|Onthoud per klant wat die prettig vindt, zoals een bepaald leverformaat of een vaste contactpersoon voor vragen.
Klantkeur op locatie|Laat de klant ter plekke het ingenomen materiaal bekijken en goedkeuren, zodat onduidelijkheid later wordt voorkomen.
Snelle preview voor klant|Genereer tijdens de draaidag een lichte preview die de klant direct kan bekijken, zonder te wachten op de volledige nabewerking.
Goedkeuring op locatie|Leg vast dat de klant het materiaal ter plekke heeft gezien en goedgekeurd, met tijd en naam erbij als bewijs.
Klantvragen vastleggen|Noteer vragen en opmerkingen van de klant tijdens de draaidag, zodat ze niet in een gesprek verloren gaan.
Leveringsafspraak bevestigen|Bevestig op locatie wanneer en hoe het materiaal wordt geleverd, zodat beide partijen hetzelfde verwachten.
Naamgeving voor de klant|Pas de naamgeving van bestanden en mappen aan op wat de klant gewend is, zodat het materiaal direct herkenbaar is.
Klantwachtwoord instellen|Beveilig de productie van een klant met een eigen wachtwoord, zodat alleen betrokkenen bij het materiaal kunnen.
Klantspecifieke mapstructuur|Gebruik de mappenstructuur die de klant zelf aanhoudt, zodat het materiaal zonder omwegen in hun systeem past.
Terugkoppeling klant noteren|Leg de reactie van de klant op de eerste beelden vast, zodat de nabewerking weet waar op gelet moet worden.
Klant ziet voortgang|Geef de klant een eigen, beperkte weergave van de voortgang, zodat die weet hoe ver de ingest is zonder de set te storen.
Wijzigingsverzoek klant|Registreer een verzoek tot aanpassing van het materiaal meteen op locatie, zodat het later niet als verrassing komt.
Levermoment afstemmen|Spreek samen met de klant het exacte levermoment af en laat de software daarop plannen en waarschuwen.
Klanttekst op het scherm|Toon op het ingestscherm een korte notitie van de klant, zodat de operator weet waar deze dag extra op moet letten.
Meerdere contactpersonen klant|Leg voor een klant meerdere contactpersonen vast, met per persoon waarvoor hij mag worden benaderd.
Klantvoorkeur onthouden|Onthoud wat een klant bij eerdere producties prettig vond en stel dat bij een nieuwe opdracht opnieuw voor.
Klantspecifieke rapportage|Maak een rapport in de vorm die de klant gewend is, met precies de gegevens die voor hem van belang zijn.
Klantgoedkeuring intrekken|Laat een eerdere goedkeuring netjes intrekken als later blijkt dat er iets is veranderd, met de reden erbij.
Klantafstemming exporteren|Exporteer alle afspraken met de klant als overzicht, zodat ze bij de productieadministratie bewaard blijven.
"""),
    ("ER", "Updates en terugrollen", """
Automatische updates|Haal nieuwe versies van de software automatisch op, zodat elke machine binnen het team op dezelfde recente versie werkt.
Handmatige update starten|Geef de beheerder de mogelijkheid een update bewust op een rustig moment te starten in plaats van midden op een draaidag.
Updatekanaal kiezen|Laat kiezen tussen een stabiel kanaal en een kanaal met nieuwe functies, zodat niet elke machine hetzelfde risico loopt.
Beta-versie installeren|Installeer een testversie op één machine om nieuwe functies eerst te proberen voordat ze breed worden uitgerold.
Update uitstellen|Stel een aangeboden update uit tot een geschikt moment, zodat een draaidag niet wordt onderbroken door een herstart.
Terugrollen naar vorige versie|Zet een machine in één handeling terug naar de vorige werkende versie als een update problemen geeft.
Versiegeschiedenis bekijken|Toon welke versies op een machine hebben gestaan en wanneer, zodat een probleem aan een specifieke update te koppelen is.
Wijzigingslijst tonen|Laat voor een nieuwe versie zien wat er is veranderd, zodat de beheerder weet wat hij kan verwachten.
Update op afstand uitrollen|Plaats een update op alle machines van het team tegelijk, zonder dat elke machine apart hoeft te worden bezocht.
Gefaseerde uitrol|Rol een update eerst uit naar een paar machines en pas daarna naar de rest, zodat een fout snel te beperken is.
Update-venster instellen|Leg vast binnen welke uren een update mag worden geïnstalleerd, zodat het nooit tijdens productiewerk gebeurt.
Update forceren tijdens pauze|Installeer een noodzakelijke update in een natuurlijke pauze van de draaidag, zodat de vertraging zo klein mogelijk blijft.
Controle voor de update|Voer voor het installeren een korte controle uit om te zorgen dat de machine klaar is en geen ingest wordt onderbroken.
Herstel na mislukte update|Herstel een machine automatisch als een update halverwege afbreekt, en meld wat er is hersteld.
Back-up voor update|Maak voor een grote update een veilige kopie van de instellingen, zodat er altijd iets is om op terug te vallen.
Versieverschil tussen machines|Meld het wanneer machines in het team verschillende versies gebruiken, zodat uitwisseling van bestanden niet misgaat.
Noodpatch installeren|Installeer een kleine, gerichte reparatie buiten de normale update om wanneer er iets dringends is opgelost.
Update-uitrol pauzeren|Pauzeer een uitrol die al loopt wanneer tijdens de installatie iets onverwachts opduikt.
Updatebewijs bewaren|Leg per machine vast welke update wanneer is geïnstalleerd, zodat dit bij een storing of controle terug te vinden is.
Verouderde versie waarschuwen|Waarschuw wanneer een machine zo ver achterloopt dat uitwisseling met de rest van het team niet meer betrouwbaar is.
"""),
    ("ES", "Instellingen en overdracht", """
Profielinstellingen exporteren|Exporteer alle instellingen van een machine als bestand, zodat ze bewaard, gedeeld of op een andere machine teruggezet kunnen worden.
Instellingen importeren|Lees een eerder geëxporteerd instellingenbestand in, zodat een nieuwe machine in één handeling hetzelfde werkt als de oude.
Instellingen per machine|Bewaar per machine welke instellingen er gelden, zodat een laptop en een vaste ingestpost elk hun eigen aanpassingen kunnen houden.
Standaardinstellingen herstellen|Zet de instellingen terug naar de veilige standaardwaarde, bijvoorbeeld nadat er te veel is aangepast en niemand meer weet wat hoort.
Instellingen vergrendelen|Vergrendel de belangrijkste instellingen met een beheerdersslot, zodat ze niet per ongeluk worden veranderd tijdens een draaidag.
Wijziging van instellingen loggen|Leg vast wie welke instelling wanneer heeft veranderd, zodat een plotseling ander gedrag te herleiden is.
Overdracht tussen machines|Draag een complete werkomgeving over naar een andere machine, met instellingen, sjablonen en rechten in één keer.
Overdrachtsprofiel maken|Stel een overdrachtsprofiel samen dat precies bepaalt wat bij een overdracht wordt meegenomen en wat niet.
Instellingen overzetten naar nieuw systeem|Zet een lopende productie-installatie over naar nieuwe hardware zonder dat de operator de weg kwijtraakt in het menu.
Beheerdersinstellingen apart|Houd instellingen die alleen een beheerder mag wijzigen apart van de dagelijkse bediening, met een eigen beveiliging.
Fabrieksinstellingen terugzetten|Zet een machine helemaal terug naar de toestand waarin hij uit de doos kwam, voor een schone herstart of voor verkoop.
Instellingen synchroniseren|Houd instellingen tussen machines automatisch gelijk, met de mogelijkheid lokaal toch iets af te wijken.
Persoonlijke versus algemene instelling|Maak onderscheid tussen instellingen die voor iedereen gelden en instellingen die alleen bij één gebruiker horen.
Instellingen op afstand wijzigen|Pas instellingen van een machine op afstand aan, zodat een kleine correctie niet meteen een bezoek aan de set vraagt.
Waarden vergelijken tussen machines|Zet de instellingen van twee machines naast elkaar en toon de verschillen, zodat een afwijking snel te vinden is.
Overdracht van rechten|Draag gebruikers en hun rechten over wanneer iemand het team verlaat of van rol verandert, zonder rechten te vergeten.
Machinenaam instellen|Geef elke machine een duidelijke eigen naam, zodat in logboeken en meldingen meteen te zien is om welke machine het gaat.
Tijdzone instellen|Stel de juiste tijdzone in voor de locatie waar gewerkt wordt, zodat tijdstippen in rapporten en bestandsnamen kloppen.
Taal van de software kiezen|Laat de bedieningstaal van de software kiezen, zodat een internationale ploeg in de eigen taal kan werken.
Instellingen documenteren|Leg de gekozen instellingen en de reden erachter vast, zodat een opvolger begrijpt waarom iets zo is ingesteld.
"""),
    ("ET", "Diagnose en support", """
Diagnosepakket maken|Verzamel in één handeling alle relevante logboeken, instellingen en statusgegevens tot een pakket dat naar de support kan worden gestuurd.
Logboeken downloaden|Laat de technische logboeken van de software downloaden, zodat een probleem buiten de set kan worden onderzocht.
Foutcode opzoeken|Zoek een foutcode direct op in een ingebouwde lijst met uitleg en een mogelijke oplossing erbij.
Externe hulp op afstand|Laat een ondersteuner veilig op afstand meekijken op de machine, zonder dat hij het werk op de set verstoort.
Scherm delen met support|Deel het scherm met de support zodat beiden hetzelfde zien terwijl een probleem stap voor stap wordt doorgelopen.
Automatische foutmelding|Meld een fout automatisch aan de support met de context erbij, nog voordat de operator zelf om hulp heeft gevraagd.
Crashrapport versturen|Stuur na een onverwachte afsluiting automatisch een crashrapport, zodat de oorzaak ook zonder getuige te vinden is.
Zelfdiagnose bij opstarten|Controleer bij het opstarten automatisch of schijven, netwerk en rechten in orde zijn en meld wat er ontbreekt.
Netwerkdiagnose uitvoeren|Test de verbinding naar de server en de cloud en toon waar het misgaat als de ingest daarop vastloopt.
Schijfdiagnose starten|Lees de gezondheid van de schijven uit en toon bijtijds of een schijf zwak begint te worden.
Prestatieprofiel meten|Meet hoe snel kaarten en schijven werken en leg vast waar de doorvoer wordt beperkt tijdens trage innames.
Fout reproduceren|Herhaal een eerdere handeling stap voor stap met dezelfde invoer om te zien of dezelfde fout terugkomt.
Interne statuspagina|Toon op één pagina de actuele toestand van het systeem, van schijven en netwerk tot de wachtrijen en de laatste fouten.
Onderhoudsmodus inschakelen|Zet de software in onderhoudsmodus zodat er veilig reparaties en controles kunnen plaatsvinden zonder dat iemand midden in een ingest belandt.
Veilige modus starten|Start de software met alleen de basisvoorzieningen, om te bepalen of een probleem door een instelling of een uitbreiding komt.
Technische samenvatting sturen|Stuur een korte, technische samenvatting van een probleem mee met een supportverzoek, zodat er niet om ontbrekende gegevens hoeft te worden gevraagd.
Supportticket aanmaken|Maak vanuit de software een supportticket aan, met het diagnosepakket en een korte omschrijving eraan gekoppeld.
Terugkerende fout herkennen|Herken een fout die al eerder is gemeld en toon wat er toen aan de hand was en of de oplossing nog geldt.
Verbinding testen met de server|Test op verzoek of de server, de cloud en de gedeelde mappen bereikbaar zijn en meld het resultaat in begrijpelijke taal.
Op afstand meekijken|Laat een beheerder op afstand het scherm en de logboeken volgen tijdens een live probleem, zonder zelf te hoeven ingrijpen.
"""),
    ("EU", "Documentatie en opleiding", """
Ingebouwde uitleg|Geef bij elk scherm en elke knop een korte uitleg die met één klik op te roepen is, zodat niemand naar een apart boekwerk hoeft te zoeken.
Interactieve rondleiding|Leid een nieuwe gebruiker stap voor stap door de belangrijkste handelingen heen, met aanwijzingen op het scherm zelf.
Video-uitleg per taak|Koppel aan elke veelvoorkomende taak een korte videouitleg, zodat de uitleg altijd op de juiste plek klaarstaat.
Overzicht van sneltoetsen|Toon een overzicht van alle sneltoetsen, zodat een ervaren operator sneller kan werken zonder in menu's te zoeken.
Oefenmodus zonder camera|Laat een nieuwe medewerker de ingest oefenen met voorbeeldmateriaal, zodat fouten tijdens de opleiding geen echte kaarten raken.
Cursus voor nieuwe medewerkers|Bied een vaste cursusreeks aan voor mensen die nieuw in het team beginnen, met een duidelijke volgorde en afronding.
Kennisbank in de software|Bouw een doorzoekbare kennisbank in de software zelf, met uitleg, tips en oplossingen voor bekende situaties.
Vragenbank in de software|Verzamel de meest gestelde vragen met antwoorden op één plek, zodat steeds terugkerende vragen niet telkens opnieuw worden gesteld.
Handleiding genereren|Maak automatisch een handleiding op basis van de instellingen en sjablonen van de eigen machine, zodat die precies op de eigen werkwijze past.
Documentatie per versie|Houd de uitleg per softwareversie bij, zodat een gebruiker altijd de documentatie ziet die bij zijn versie hoort.
Kleine tips bij het opstarten|Toon bij het opstarten af en toe een korte tip over een handigheid, zodat gebruikers gaandeweg meer van de software leren gebruiken.
Nieuwe functies uitgelicht|Zet na een update kort op een rij wat er nieuw is en hoe het gebruikt wordt, zodat nieuwe functies niet ongemerkt blijven liggen.
Toets na de opleiding|Laat een nieuwe gebruiker een korte praktijktest afleggen en leg de uitslag vast, zodat duidelijk is of hij zelfstandig verder kan.
Oefendraaidag naspelen|Speel een echte draaidag na in de oefenmodus, inclusief tegenslagen, zodat een nieuwe operator leert hoe hij dan moet handelen.
Naslagwerk op de telefoon|Geef een compacte versie van de uitleg mee op de telefoon, zodat de operator op de set altijd iets kan opzoeken.
Scenariohulp bij storingen|Bied stap-voor-stap-hulp bij veelvoorkomende storingen, zodat een operator zelf al een oplossing kan proberen voordat hij iemand belt.
Nieuwsbericht binnen de software|Plaats een kort nieuwsbericht in de software met teamafspraken of aandachtspunten, zodat iedereen hetzelfde weet.
Helpfunctie doorzoeken|Laat de volledige uitleg en kennisbank in één keer doorzoeken, zodat een antwoord binnen enkele seconden te vinden is.
Kortere uitleg bij foutmelding|Toon bij een foutmelding een korte, begrijpelijke uitleg met de meest waarschijnlijke oplossing er direct bij.
Opleidingsvoortgang bijhouden|Houd bij welke onderdelen van de opleiding iemand al heeft gedaan, zodat een teamleider de voortgang kan volgen.
"""),
    ("EV", "Doorontwikkeling en wensen", """
Wensenlijst in de software|Geef gebruikers de mogelijkheid hun wensen voor nieuwe functies direct in de software achter te laten, op de plek waar ze het tekortkomen.
Stemmen op een wens|Laat teamleden op ingediende wensen stemmen, zodat duidelijk wordt welke verbeteringen het meest worden gemist in het dagelijks werk.
Status van een wens|Toon per wens of hij in overweging is, gepland staat of al is uitgevoerd, zodat gebruikers weten wat er met hun idee gebeurt.
Terugkoppeling op een wens|Reageer op een ingediende wens met een korte uitleg, zodat een gebruiker begrijpt waarom iets wel of niet wordt gedaan.
Wens toevoegen tijdens gebruik|Voeg een wens toe met één knop terwijl men gewoon aan het werk is, zodat een idee niet verdwijnt voordat het is opgeschreven.
Fout of wens melden|Laat een gebruiker in één handeling kiezen of iets een fout is of een wens voor een nieuwe functie, met de juiste afhandeling erbij.
Roadmap bekijken|Toon een globale planning van wat er de komende tijd aan de software wordt gewerkt, zodat gebruikers weten wat ze kunnen verwachten.
Proefversie van nieuwe functie|Laat een nieuwe functie eerst op één machine uitproberen, zodat er in de praktijk feedback komt voordat het breed wordt uitgerold.
Gebruikstatistieken delen|Deel met de gebruikers hoe vaak welke functie wordt gebruikt, zodat duidelijk wordt wat waarde toevoegt en wat kan worden vereenvoudigd.
Pilotfunctie inschakelen|Zet een functie bewust alleen aan bij een kleine groep, zodat het effect te meten is voordat het de standaardkeuze wordt.
Wens omzetten in optie|Zet een veelgevraagde wens om in een concreet voorstel, zodat een idee een echte keuze wordt in plaats van een losse opmerking.
Feedbackronde organiseren|Plan regelmatig een moment waarop gebruikers hun ervaringen en wensen kunnen delen, zodat verbeteringen niet pas na klachten komen.
Prioriteit van wensen|Geef wensen een rangorde op basis van nut en hoe vaak ze worden genoemd, zodat de belangrijkste verbeteringen eerst komen.
Wensen van het team bundelen|Voeg gelijksoortige wensen van verschillende gebruikers samen, zodat één goed voorstel niet in tien losse meldingen verdwijnt.
Nieuwe functie uitproberen|Geef een gebruiker de ruimte een nieuwe functie vrijblijvend te proberen, zonder dat dit het normale werk in de weg zit.
Resultaat van een wens melden|Meld actief wanneer een ingediende wens is doorgevoerd, zodat gebruikers merken dat meedenken echt effect heeft gehad.
Ongebruikte functie signaleren|Wijs functies aan die nauwelijks worden gebruikt, zodat de bediening eenvoudiger kan worden gemaakt of iets anders kan worden toegevoegd.
Wens op de planning zetten|Neem een wens die het vaakst wordt gemist op in de planning voor de volgende versie, met een verwachte periode erbij.
Meedenkgroep van gebruikers|Stel een kleine vaste groep gebruikers samen die meedenkt over de richting van de software, als klankbord voor grotere keuzes.
Verzoek van een klant doorgeven|Geef een wens of eis van een klant door aan de software, zodat een klantverzoek niet tussen wal en schip raakt.
"""),
]


TOP10: list[tuple[str, str, str]] = [
    ("CY", "Verificatierapport na inname", "De kern van het innemen: hier hangt de betrouwbaarheid van de hele dag aan."),
    ("CZ", "Hashberekening tijdens kopiëren", "Een controlesom is het goedkoopste bewijs dat een kopie echt gelijk is."),
    ("DB", "Schrijfbeveiliging activeren", "De bronkaart mag nooit in gevaar komen; dit is de rem die dat afdwingt."),
    ("DH", "Gezondheid van SSD's meten", "Een schijf die opvalt voordat hij stukgaat bespaart je een verloren draaidag."),
    ("DN", "Vaste adreslijst beheren", "Zonder goed netwerk staat de innametafel te wachten in plaats van te werken."),
    ("DT", "Rollen per afdeling", "Wie wat mag, is de vraag die elke productie opnieuw stelt."),
    ("DZ", "Digitale handtekening vragen", "Wat de klant ondertekent is uiteindelijk het bewijs van de levering."),
    ("EF", "Proxyresolutie kiezen", "Een snelle preview houdt de montage aan het werk terwijl de kopie loopt."),
    ("EL", "Digitale werkbon per kaart", "Een kaart zonder bon is een kaart waar niemand meer iets van weet."),
    ("ER", "Automatische updates", "Bijwerken zonder terugrolpad is een risico dat je één keer neemt."),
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
<title>Werdens Media — Media Ingest | Optieboek 2001 tot en met 3000</title><style>{CSS}</style>
</head><body>
<section class="cover"><img src="werdens-media-logo.png">
<div class="pill">WERDENS MEDIA · MEDIA INGEST</div>
<h1>Optieboek<br><span>duizend opties over de software zelf</span></h1>
<p>Opties {START} tot en met {einde}, in vijftig groepen: innemen en veiligheid, opslag en hardware,
netwerk en cloud, accounts en rechten, rapportage en bewijs, media en preview, het werkproces op de
set, en beheer en onderhoud. Hetzelfde onderwerp als het eerste boek, maar dan duizend opties
diep.</p>
<div class="bar"></div>
<p class="small">{totaal} opties in {len(groepen_lijst)} groepen ({START} tot en met {einde}), alles
in het Nederlands beschreven en per groep gesorteerd.</p>
<div class="foot">Eigen software voor Werdens Media · 17 december 2026</div></section>
<header><img src="werdens-media-logo.png"><div><b>WERDENS MEDIA</b>
<small>MEDIA INGEST · OPTIEBOEK 2001–3000</small></div></header>
<div class="notice"><b>Lees dit eerst.</b> Dit is het zesde optieboek en het nummert door op het
vijfde: de nummers lopen van {START} tot en met {einde}. De groepen CY tot en met DG gaan over
innemen en veiligheid, DH tot en met DM over opslag en hardware, DN tot en met DS over netwerk en
cloud, DT tot en met DY over accounts, rechten en privacy, DZ tot en met EE over rapportage en
bewijs, EF tot en met EK over media en preview, EL tot en met EQ over het werkproces op de set, en
ER tot en met EV over beheer en onderhoud. Eerdere boeken blijven geldig: een nummer onder {START}
hoort bij een van die vijf boeken.<br><br>
Dit is een catalogus om uit te kiezen, geen takenlijst: één optie per keer goed bouwen is meer
waard dan tien half af. Er zit bewust geen functie in die het materiaal zelf in gevaar brengt — de
bronkaart formatteren vanuit deze software, of de enige SSD-kopie automatisch opruimen. De tweede
kopie is je vangnet.</div>
{"".join(delen)}
<h2><span class="letter">✓</span>Als je maar tien dingen doet</h2>
<table><tr><th>Volgorde</th><th>Optie</th><th>Waarom</th></tr>
{top10_tabel()}
</table>
<footer>Werdens Media · Optieboek 2001–3000 bij Media Ingest · Dit document hoort bij de eigen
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
