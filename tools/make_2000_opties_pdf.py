#!/usr/bin/env python3
"""Bouwt het vijfde optieboek (HTML + A4-PDF) met 1000 nieuwe opties.

De nummering loopt door op het vierde boek: dit boek begint bij 1001 en eindigt bij 2000.
De opties staan per groep als regels "naam|uitleg", zodat het document leesbaar blijft en het
aantal controleerbaar is. Opmaak en PDF-printer komen uit tools/make_opties_pdf.py. De inhoud is
geschreven op verzoek van Tom Werdens en gaat over de innamesoftware en de mediaworkflow eromheen.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "/home/hermes/tools")

from make_opties_pdf import CSS, print_pdf  # noqa: E402

HTML_PATH = ROOT / "docs" / "opties-1001-2000.html"
PDF_PATH = ROOT / "docs" / "opties-1001-2000.pdf"
PER_GROEP = 20
START = 1001

RUWE_GROEPEN: list[tuple[str, str, str]] = [
    ("BA", "ARRI-camera-ecosysteem", """
ARRIRAW-opname op ALEXA 35|De ALEXA 35 schrijft ARRIRAW in 4.6K met een eigen logcurve LogC4; het bestand eindigt op .ari en bevat per frame metadata die de grader nodig heeft.
ALEXA 35 Codex Compact Drive|De opname gaat naar een Codex Compact Drive die je met de Codex Reader uitleest; zonder die reader krijg je de .ari-segmenten niet van de kaart.
LogC4 en ARRI Look Library|De ARRI Look Library levert kant-en-klare looks die je als .cube-bestand in de camera of in de ARRI Reference Tool laadt voor een consistente set-look.
ARRI Reference Tool grading|De ARRI Reference Tool opent .ari en .mxf, past primaries en je look toe en exporteert naar ProRes of dpx voor de montage met behoud van de metadata.
ARRI Look File ALF2|Een ARRI Look File ALF2 bundelt kijkwaarde, primaries en CDL in een klein bestand dat je tussen camera's en de Reference Tool uitwisselt.
ALEXA Mini LF in ARRIRAW|De Mini LF schrijft ARRIRAW naar een Codex Compact Drive of naar CFexpress; de keuze bepaalt welke reader je op de DIT-tafel nodig hebt.
ARRI CFA-sensorformaat|Het CFA-formaat is de kleinste ARRIRAW-uitsnede met fotosites op ware grootte; daardoor kun je langer opnemen zonder aan resolutie te winnen.
ARRI UMC-4 en WCU-4|De UMC-4 vertaalt lensmetadata naar de camera en de WCU-4 laat de focus puller afstanden en scherptediepte op afstand bedienen.
ARRI Hi-5 handunit|De Hi-5 handunit stuurt lenzen met gemotoriseerde assen, onthoudt lensbestanden per lens en logt instellingen voor herhaalbaarheid per take.
ARRI Master Grips|Met de Master Grips bedien je zoom, iris en opname vanaf de grip; de toewijzing van knoppen sla je op in een eigen presetset.
ARRI Signature Prime lenzen|De Signature Primes gebruiken het LPL-vatting en geven lensmetadata door aan de camera, waarmee de DIT per take brandpunt en diafragma vastlegt.
ARRI SUP-firmware|Via een Software Update Package werk je ALEXA's bij; elke SUP heeft release notes waarin nieuwe codecs en functies per model staan.
ARRI Webgate leveringen|Webgate is het ARRI-platform waarop producties dagelijkse rushes en metadata delen; de grader pikt daar de goedgekeurde looks op.
ALEXA 65 grootformaat|De ALEXA 65 heeft een grotere sensor dan Super 35 en schrijft ARRIRAW op naam van de post; de bestanden zijn groot en vragen snelle opslag.
ARRI Wireless Video WVTX|De WVTX-zender stuurt het beeld draadloos naar regie en videodorp; de ontvanger bepaalt welke resolutie en welke LUT meekomen.
ARRI EL Zone-systeem|Met het EL Zone-systeem toont de camera blootstelling in zones op het beeld, wat de belichter helpt om highlights niet te laten clippen.
ARRI ECS-assen|Het Electronic Control System koppelt handunit, motor en camera tot een netwerk waarin elke as zijn eigen adres en bereik heeft.
ARRI CPF camera prep|De Camera Prep File legt de cameraconfiguratie van een specifiek toestel vast, zodat bij omwisselen dezelfde look en framerate terugkomen.
ARRI MXF-proxy naast ARRIRAW|De camera kan naast ARRIRAW een ProRes- of MXF-proxy wegschrijven; de montage knipt op de proxy en linkt later terug naar de .ari.
ARRI Codex SXR capture|De Codex SXR Capture Drive is een snelle SSD voor ARRIRAW en ProRes; na de shoot kloon je hem met de Codex en bewaar je het origineel apart.
"""),
    ("BB", "RED-camera-ecosysteem", """
REDCODE RAW en .r3d|RED-camera's schrijven REDCODE RAW in .r3d-bestanden met wavelet-compressie; elke opname houdt eigen raw-instellingen en kleurmetadata bij.
REDCINE-X PRO verwerking|In REDCINE-X PRO lees je .r3d, zet je ISO en witbalans goed en exporteer je naar ProRes of dpx met behoud van de RED-metadata.
RED IPP2 pipeline|De Image Processing Pipeline 2 behandelt kleur in log3G10 en REC709-uitvoer; je kiest een Output Tone Map en Highlight Roll-off per levering.
RED .rmd metadatabestand|Het .rmd-bestand hoort bij een .r3d en bewaart de kijk- en look-instellingen die de DIT heeft gemaakt, zodat de grading die niet opnieuw doet.
RED RSX-lookbestanden|Een .rsx-bestand is een RED-look met kleurcorrectie; je wisselt hem uit tussen REDCINE-X en de camera voor eenzelfde basislook.
RED KOMODO 6K|De KOMODO schrijft REDCODE naar CFast 2.0 of via een adapter naar een RED MINI-MAG; de globale sluiter laat je zonder rolling shutter flitsen.
RED V-RAPTOR 8K VV|De V-RAPTOR schrijft 8K REDCODE naar CFexpress Type B en ProRes naar dezelfde kaart; de Vista Vision-sensor geeft grootformaat kijkhoek.
RED MINI-MAG dragers|De MINI-MAG is de eigen SSD van RED die in DSMC2-huizen klikt; je formatteert hem in de camera en kloont hem met een RED Station.
RED DSMC2-huis|Het DSMC2-huis is modulair; afhankelijk van de module kies je CFast, MINI-MAG of grotere opslag voor je opname.
RED Line elementen|RED Line levert de accesoires rond de camera, van top handles tot kabels, met eigen artikelnummers die je in de RED-configurator vindt.
RED RCP2 camera-preset|Een RCP2-bestand bewaart de complete camerasetup, zodat je tussen toestellen exact dezelfde opname-instellingen terugzet.
RED ProRes-proxy naast raw|De camera kan ProRes 422 HQ naast REDCODE wegschrijven; de proxy is direct monteerbaar en houdt dezelfde timecode als de .r3d.
RED SDK in nabewerking|De RED SDK leest .r3d in eigen tools en plug-ins en zorgt dat kleur en debayer hetzelfde zijn als in REDCINE-X.
RED CFexpress Type B|Snelle CFexpress-kaarten ondersteunen de hoogste REDCODE-bitrates; trage kaarten dwingen de camera naar een lagere compressie of framerate.
RED HELIUM-sensor|De HELIUM 8K-sensor zit in oudere DSMC2-toestellen en schrijft REDCODE in een eigen kleurbereik; de look vraagt vaak een aparte transformatie.
RED GEMINI 5K-sensor|De GEMINI is een 5K-sensor met hoge ISO-eigenschappen; hij is gekozen voor beschikbaar licht en schrijft op dezelfde dragers als andere sensoren.
RED MONSTRO 8K VV|De MONSTRO is het 8K-grootformaat sensorblok; de .r3d-bestanden zijn groot en vragen snelle opslag en een krachtige grader.
RED kleurwetenschap|De kleurwetenschap van RED vertaalt log3G10 naar weergave, met per kleurruimte een transformatie; een verkeerde keuze geeft verschoven huidtinten.
RED KOMODO-X|De KOMODO-X is een compacte 6K-camera met een verbeterde sensor en framerates; hij deelt de CFexpress- en metadata-aanpak met de KOMODO.
RED Ranger en V-RAPTOR XL|De RED Ranger en V-RAPTOR XL zijn body's voor studio en set met geïntegreerde I/O; ze schrijven dezelfde REDCODE-bestanden met meer aansluitingen.
"""),
    ("BC", "Nikon-camera-ecosysteem", """
Nikon Z9 N-RAW|De Z9 schrijft N-RAW, het eigen raw-videoformaat van Nikon, naar CFexpress Type B; per clip bewaar je een .NEV-bestand met de raw-data.
Nikon .NEV raw-video|Het .NEV-bestand is de container voor N-RAW of ProRes RAW bij Nikon; de montage leest hem via de N-RAW-plug-in of een ondersteunende NLE.
Nikon N-RAW compressie|Nikon kent een hoge en een normale compressie voor N-RAW; de keuze bepaalt hoeveel data per seconde naar de CFexpress-kaart gaat.
Nikon N-Log profiel|N-Log is de logcurve van Nikon voor de Z-serie; de opname bewaart meer highlights en schaduwen, maar vraagt een transformatie voor weergave.
Nikon Z8 videocamera|De Z8 deelt de sensor en processor met de Z9 in een kleinere body; hij schrijft dezelfde N-RAW- en ProRes-formaten.
Nikon Z6 III|De Z6 III heeft een deels gestapelde sensor en schrijft N-RAW en ProRes; hij is licht, maar de interne opname is korter dan bij de Z9.
Nikon Z-vatting|Het Z-vatting heeft een korte registerafstand; lenzen van vreemde merken zijn via adapters te gebruiken, wat de lensmetadata beïnvloedt.
Nikon F-vatting via FTZ|Met de FTZ-adapter gebruik je oude F-lenzen op de Z-body; autofocus en stabilisatie werken, maar de camera kent de lensmetadata beperkt.
Nikon Z-lenzen S-lijn|De S-lenzen zijn de hoogste Nikon-lijn voor de Z-serie; ze dragen lensinfo door en zijn stil genoeg voor video met autofocus.
Nikon Picture Control|Picture Controls bepalen contrast en kleur voor de weergave; bij video kies je vaak een neutrale of vlakke stand en doe je de rest in de montage.
Nikon NX Tether|Met NX Tether bedien je de camera vanaf een laptop; je ziet het beeld live en slaat raws direct naar de computer op.
Nikon SnapBridge overdracht|SnapBridge werkt draadloos tussen camera en telefoon; geschikt voor ruwe previews en snelle levering, niet voor grote videobestanden.
Nikon NX Studio|NX Studio is het eigen programma van Nikon om .NEF en .NEV te bekijken en te corrigeren; het exporteert naar tiff of jpeg en leest de raw-instellingen.
Nikon .NEF-fotobestanden|Het .NEF-bestand is de raw van Nikon voor foto's; bij een hybride shoot met video en stills houd je de foto- en videolijn gescheiden.
Nikon ProRes RAW in Atomos|De Z-serie levert een schone HDMI-uitgang waarmee een Atomos-recorder ProRes RAW in .mov opneemt, met dezelfde timecode als de interne opname.
Nikon CFexpress Type B|De Z9 en Z8 gebruiken CFexpress Type B; de kaart moet de door de fabrikant genoemde minimale schrijfsnelheid halen voor de hoogste bitrates.
Nikon 12-bit N-RAW|N-RAW kent een 12-bit modus met meer niveaus; de bestanden zijn groter, maar de grader houdt meer speelruimte in de highlights.
Nikon verticale grip|De verticale grip van de Z9 en Z8 geeft extra accu's en knoppen; bij lange draaidagen houd je zo de opname stabiel en de accuwissel kort.
Nikon warmtehuishouding|Bij langdurig 8K-filmen begrenst de camera de opnametijd om oververhitting te voorkomen; zorg voor ventilatie of kortere takes.
Nikon firmware-updates|Nikon brengt firmware uit die codecs, framerates en functies toevoegt; lees de release notes en werk bij voor je met een nieuw formaat opneemt.
"""),
    ("BD", "Fujifilm-camera-ecosysteem", """
Fujifilm F-Log2|F-Log2 is de ruimere logcurve van de nieuwere X- en GFX-modellen; hij bewaart meer dan dertien stops en vraagt een transformatie bij weergave.
Fujifilm GFX100 II|De GFX100 II is een grootformaat-sensor met 100 megapixel; hij schrijft ProRes en externe raw en leent zich voor cinema-look met fotolenzen.
Fujifilm X-H2S|De X-H2S heeft een gestapelde sensor en schrijft ProRes intern naar CFexpress; hij is de videogerichte body in de X-lijn.
Fujifilm X-T5|De X-T5 is fotogericht met klassieke bediening; voor video schrijft hij wel ProRes en HEVC, maar met minder framerate dan de X-H2S.
Fujifilm X-Trans-sensor|De X-Trans-sensor heeft een eigen kleurenfilterpatroon; dat geeft een andere demosaicering en dus een eigen korrelstructuur in de nabewerking.
Fujifilm Eterna-filmprofiel|Eterna is een filmprofiel van Fujifilm met een vlak contrast en zachte kleuren; het is bruikbaar als basislook zonder aparte LUT.
Fujifilm filmprofielen|De camera's bieden klassieke filmprofielen die direct in het beeld zitten; bij video kies je F-Log2 voor ruimte of een profiel voor een directe look.
Fujinon MK-cineobjectieven|De Fujinon MK-serie is een cine-lenzenreeks met T-stop en tandwielringen; de lenzen zijn compact en bruikbaar met een follow focus.
Fujifilm GF-lenzen|De GF-lenzen dekken het grootformaat beeld van de GFX; ze zijn scherp over het hele vlak en dragen geen videostabilisatie, wat een statief vraagt.
Fujifilm .RAF-bestanden|Het .RAF-bestand is de raw van Fujifilm voor foto's; het heeft per model een eigen structuur, zodat oude software nieuwe bestanden soms niet leest.
Fujifilm HEVC 10-bit|Fujifilm schrijft HEVC in 10-bit 4:2:2 op de nieuwere modellen; dat geeft kleurruimte voor grading zonder de omvang van raw.
Fujifilm externe raw via HDMI|Een schone HDMI-uitgang laat een Atomos-recorder ProRes RAW of BRAW opnemen vanaf de GFX en X-H2S, handig voor wie raw wil zonder interne ondersteuning.
Fujifilm X Acquire|Met X Acquire breng je foto's en video draadloos of via USB over naar de computer en stel je de camera op afstand in.
Fujifilm draadloze tethering|De tethering-app van Fujifilm laat je op afstand scherpstellen en ontspannen; handig voor studio-opstellingen met de camera op een statief.
Fujifilm GFX100 II koeling|De GFX100 II heeft een ventilator-accessoire voor langere opnames; zonder koeling wordt de opnametijd in de hoogste standen begrensd.
Fujifilm CFexpress Type B|De videobodies gebruiken CFexpress Type B voor ProRes en de hoogste bitrates; SD-kaarten halen die snelheid niet en vallen terug op lagere standen.
Fujifilm lens-adapter|Met een adapter gebruik je Canon EF of PL-lenzen op de GFX; de vatting bepaalt de beeldcirkel en dus welke formaten volledig worden gedekt.
Fujifilm sensorvergrendeling|Bij het wisselen van lens op de GFX staat de sensor in een vergrendelde stand; dat voorkomt beweging van het grote sensorblok.
Fujifilm 4K 120p|De nieuwere X- en GFX-modellen halen 4K bij 120 beelden per seconde; bij die stand daalt de bitrate en verscherpt de sensoruitsnede.
Fujifilm bakencodering|Bij lange opnames verdeelt de camera het beeld in stukken om bestandsgroottes te beheersen; je plakt ze in de montage of laat de NLE dat doen.
"""),
    ("BE", "Leica, OM System en Pentax", """
Leica SL3|De SL3 schrijft in L-Log en DNG en levert 8K-video; hij gebruikt het L-vatting, dus je wisselt lenzen met Panasonic en Sigma.
Leica L-Log|L-Log is de logcurve van Leica voor de SL-serie; de opname bewaart ruimte in highlights, maar de transformatie naar weergave doe je zelf.
Leica L-vatting|Het L-vatting is een gezamenlijke standaard van Leica, Panasonic en Sigma; daardoor passen lenzen van de drie merken op elkaars body's.
Leica M11 en fotografie|De M11 is een meetzoeker-camera zonder video; hij schrijft DNG en gebruikt M-lenzen, wat een rustige, bewuste werkwijze vraagt.
Leica .DNG raw|Leica schrijft zijn raw als .DNG, een open formaat dat de meeste software direct leest zonder eigen decoder of plug-in.
Leica Summilux-C cine|De Summilux-C is een cine-lenzenreeks met PL-vatting; de lenzen zijn kleurmatig op elkaar afgestemd voor series met wisselende brandpunten.
Leica Thalia lenzen|De Thalia-reeks is grootformaat cine-glas van Leica; de lenzen dekken grotere sensoren en hebben een eigen, minder klinische tekenstijl.
Leica SL cine-adapter|Met een PL-adapter gebruik je cine-lenzen op de SL; de adapter geeft de lensmetadata soms niet door, dus log je die handmatig.
OM System OM-1|De OM-1 gebruikt een Micro Four Thirds-sensor en schrijft OM-Log en 4K 60p; hij is compact en geschikt voor documentaire met weinig licht.
OM System OM-Log400|OM-Log400 is de logcurve van OM System; hij geeft ruimte voor grading in een bestand dat klein blijft door de kleinere sensor.
Micro Four Thirds-vatting|Het Micro Four Thirds-vatting heeft een kleine beeldcirkel; lenzen zijn compact en goedkoop, maar de scherptediepte is groot.
Olympus M.Zuiko-lenzen|De M.Zuiko-lenzen horen bij het Micro Four Thirds-systeem; ze zijn licht en stil, wat ze bruikbaar maakt voor reportage en reis.
OM System OM-5|De OM-5 is een lichtere body uit hetzelfde systeem; hij schrijft dezelfde log-bestanden, maar met minder framerate dan de OM-1.
Pentax K-3 III|De K-3 III is een spiegelreflex met APS-C-sensor; hij schrijft .PEF en DNG en leent zich voor stille, robuuste fotografie in slecht weer.
Pentax 645Z|De 645Z is een middenformaat spiegelreflex met een grote sensor; hij schrijft DNG en .PEF en werkt met de oude 645-lenzen.
Pentax .PEF raw|Het .PEF-bestand is de eigen raw van Pentax naast DNG; niet elke versie van een NLE leest het, dus DNG is vaak de veiliger keuze.
Pentax D-FA lenzen|De D-FA-lenzen dekken het volledige kleinbeeld of middenformaat; ze zijn weerbestendig gebouwd en bedoeld voor buitengebruik.
Pentax weerbestendigheid|Pentax stond lang bekend om de waterafstotende body's; in regen en stof is dat op de set een echt voordeel boven gewone camera's.
OM System sensor-shift|Bij OM System verschuift de sensor voor stabilisatie; in de hoogste stand kan dat de beeldcirkel raken, dus let op vignettering.
Leica kleurprofielen|Leica levert kleurprofielen voor de SL en Q; ze beïnvloeden de weergave maar niet de raw, dus de grader kiest ze pas in de montage.
"""),
    ("BF", "Insta360 en 360-gradencamera's", """
Insta360 X4 opname|De X4 legt 8K 360-gradenbeeld vast op twee sensoren; het bestand wordt als .insv bewaard en per lens gescheiden opgeslagen.
Insta360 .insv-bestand|Het .insv-bestand is het eigen 360-formaat van Insta360; de twee lenzen leveren elk hun eigen spoor dat software later tot een bol plakt.
Insta360 Studio|In Insta360 Studio lees je .insv, kies je het gezichtsveld en exporteer je naar mp4; daarna volgt reframing of een traditionele montage.
Insta360 FlowState-stabilisatie|FlowState rekent de beweging van de houder weg met de gyro-data; het resultaat is een rustig beeld zonder mechanische gimbal.
Insta360 reframing|Bij reframing kies je achteraf welk deel van de 360-bol je als normaal beeld exporteert; dat maakt een opname tot meerdere camerastanden.
Insta360 X3|De X3 is de voorganger van de X4 met 5.7K 360-video; hij deelt de .insv-aanpak en de Studio-software.
Insta360 ONE RS 1-inch|De ONE RS met 1-inch-sensormodule levert beter beeld bij weinig licht; de module wisselt en schrijft dezelfde .insv-bestanden.
Insta360 ONE RS Twin|De Twin-editie koppelt een 360-module aan een 4K-breedhoekmodule; je kiest per scène welke module je gebruikt binnen hetzelfde systeem.
Insta360 Pro 2|De Pro 2 is een professionele 360-camera met meerdere lenzen; hij schrijft per lens een spoor en een montagehandleiding voor de post.
Insta360 Titan|De Titan is de grote 360-camera van Insta360 met nog meer lenzen; hij is bedoeld voor hoge resoluties en professionele producties.
GoPro Max 360|De GoPro Max schrijft 360-video in een eigen .360-formaat; na verwerking met de software van GoPro wordt het een gewone mp4 voor montage.
GoPro .360-bestand|Het .360-bestand van GoPro werkt hetzelfde als .insv: een bol die door de eigen software eerst wordt omgerekend voor normaal gebruik.
360-graden stitchen|Stitchen plakt de beelden van meerdere lenzen tot een naadloze bol; de naad vraagt afstemming van kleur en belichting per lens.
Reframe plug-ins|Sommige monteerprogramma's hebben een reframe-plug-in die de 360-bol direct in de tijdlijn leest, zodat je geen tussenstap meer nodig hebt.
Insta360 Ace Pro|De Ace Pro is een actiecamera met 1/1.3-inch sensor en AI-functies; hij schrijft gewone mp4 en leent zich voor snelle, robuuste beelden.
360-graden nabewerking|Na het stitchen volgt het rechtzetten van de horizon en het kiezen van de kijkrichting; dat gebeurt op de computer, niet op de set.
360-graden metadata|In de bol zit de oriëntatie-info besloten; als de klant die nodig heeft, exporteer je naast het beeld ook de gyro- en richtingsdata.
Insta360 bullet-time|Met een draaiende houder maakt de camera een bullet-time-opname; de snelheid en het aantal frames bepalen hoe vloeiend de vertraging wordt.
360-graden statief|Bij 360-graden zie je het statief onder de camera; daarom gebruik je een dunne, lage houder of een paal die buiten de naad valt.
360-graden audio|Bij een 360-opname hoort ruimtelijke audio; de camera neemt meerdere microfoons op en de software verdeelt ze over de bolrichting.
"""),
    ("BG", "DJI en stabilisatoren", """
DJI Ronin 4D|De Ronin 4D is een volledige camera op een geïntegreerde gimbal met LiDAR-focus; hij schrijft ProRes en H.265 naar een vaste SSD in de body.
DJI RS 4|De RS 4 is een hand-gimbal voor spiegelreflex- en systeemcamera's; hij stabiliseert en levert focus- en opnamebesturing via kabel of Bluetooth.
DJI RS 3 Pro|De RS 3 Pro voegt een langere arm en snellere motoren toe; hij draagt zwaardere camera-lenscombinaties en koppelt met DJI Transmission.
DJI Ronin-S|De Ronin-S is een oudere hand-gimbal voor systeemcamera's; hij is nog bruikbaar, al ontbreken de nieuwere focus- en app-functies.
DJI Osmo Pocket 3|De Osmo Pocket 3 heeft een 1-inch-sensor op een kleine gimbal; hij schrijft 4K naar een sd-kaart en past in een jaszak.
DJI Osmo Action|De Osmo Action is de actiecamera van DJI met dubbele aanraakschermen; hij schrijft mp4 en concurreert met GoPro op formaat en robuustheid.
DJI Mavic 3 Cine|De Mavic 3 Cine heeft een ingebouwde SSD en schrijft ProRes 422 HQ naast H.265; hij is bedoeld voor wie dronelucht met betere kleur wil.
DJI Inspire 3|De Inspire 3 is een professionele drone met verwisselbare lens en full-frame sensor; hij schrijft naar een SSD en levert losse lens-opname.
DJI Zenmuse-camera's|De Zenmuse-camera's zijn verwisselbare gimbalcamera's voor DJI-drones; elke camera heeft eigen resoluties en een bijpassende metadata-set.
DJI LiDAR-focus|De LiDAR-focus op de Ronin 4D meet afstand met laser en stelt razendsnel scherp; dat maakt scherpstellen op een gimbal een stuk betrouwbaarder.
DJI Transmission|DJI Transmission stuurt beeld draadloos van camera naar monitor; de zender en ontvanger bepalen de resolutie en de vertraging op de set.
DJI Focus Pro|DJI Focus Pro is een lichttouw-focus-systeem met handwiel en motoren; je bedient er lenzen mee op afstand en slaat kalibraties op.
DJI D-Log M|D-Log M is de logcurve van DJI voor de Osmo-serie; hij bewaart meer highlights, maar je hebt een transformatie of LUT nodig voor weergave.
DJI Mimo-app|Met de Mimo-app bedien je de Osmo en pas je kleur en stabilisatie aan; de app exporteert rechtstreeks naar de telefoon.
DJI Ronin-app|De Ronin-app stelt de gimbal in, balanceert de assen en stelt krachten en deadbands af; de profielen bewaar je per camera.
DJI RS BG-accu|De BG-accu voor de RS-serie geeft langere looptijd en dient als contragewicht; hij weegt mee in de balans van de gimbal.
Zhiyun Crane|De Zhiyun Crane is een hand-gimbal van een ander merk dat dezelfde camera's draagt; hij concurreert met DJI op gewicht en prijs.
Gimbal balans|Een gimbal moet mechanisch in balans zijn voor de motoren aangaan; balanceren doe je per as, met de camera in de houder.
Gimbal follow-modus|In follow-modus draait de gimbal mee met de operator in gekozen assen; in lock-modus houdt hij de kijkrichting vast.
Hand-gimbal wissel|Bij een lange take met een hand-gimbal wissel je de accu en de houder zonder de camera te lossen; het beeld blijft in dezelfde kijkrichting.
"""),
    ("BH", "Z CAM, Kinefinity en eigenzinnige merken", """
Z CAM E2-F6|De E2-F6 is een full-frame camera die .ZRAW schrijft; hij gebruikt CFexpress en levert een compacte body voor gimbal en kraan.
Z CAM .ZRAW-formaat|Het .ZRAW-bestand is de eigen raw van Z CAM; het wordt verwerkt in hun eigen tool en de plug-in in de montage, niet in elke NLE.
Z CAM E2-S6|De E2-S6 is een Super 35-camera uit dezelfde lijn; hij schrijft dezelfde ZRAW en ProRes en deelt de accesoires met de F6.
Z CAM framerate-modi|Z CAM-camera's bieden hoge framerates in een beperkte uitsnede; de recorder verdeelt de opname in segmenten om bestandsgroottes te beheersen.
Z CAM ProRes-opname|Naast ZRAW schrijven de Z CAMs ProRes 422 in een .mov; dat bestand is direct monteerbaar en houdt timecode en metadata bij.
Kinefinity MAVO|De MAVO schrijft KineRAW naar een eigen SSD; hij is bedoeld voor wie raw wil in een compacte body met eenvoudige bediening.
Kinefinity EDGE|De EDGE is een kleinere Kinefinity met verwisselbare sensor; hij combineert eigen opslag met een lichte body voor gimbalwerk.
Kinefinity TERRA|De TERRA is een van de eerste Kinefinity-modellen; hij schrijft ProRes en KineRAW en kent eigen menu's en firmware.
Kinefinity KineRAW|KineRAW is het eigen opnameformaat van Kinefinity; het bestand eindigt op .krw en wordt in hun eigen programma of plug-in gelezen.
Kinefinity SSD-opslag|Kinefinity gebruikt een eigen SSD in een houder; na de shoot kloon je de schijf en bewaar je het origineel als back-up.
Freefly Wave|De Freefly Wave is een hogesnelheidscamera die honderden beelden per seconde haalt; de opname is kort en vraagt heel veel licht.
Phantom Flex hogesnelheid|De Phantom Flex is een high-speed camera voor extreem langzame bewegingen; de bestanden zijn groot en worden apart verwerkt voor montage.
Phantom Cine-formaat|Phantom schrijft een eigen cine-formaat dat eerst naar gewone beelden moet worden omgezet; dat gebeurt met de eigen software van het merk.
Panavision Millennium DXL|De DXL2 gebruikt een grootformaat sensor in een Panavision-behuizing; hij schrijft naar een eigen SSD en levert een filmische look.
Panavision Primo-lenzen|De Primo-lenzen horen bij het Panavision-systeem; ze zijn alleen via het merk te huren en dragen metadata die de camera vastlegt.
Z CAM lensvatting|Z CAM levert de camera met verwisselbare vattingen, zoals EF en PL; de vatting bepaalt welke lenzen en welke lensmetadata je krijgt.
Z CAM ventilator|De kleine Z CAM-bodies hebben een ventilator; bij warme sets kan het geluid in de audio-opname komen, dus plaats de microfoon ver weg.
Kinefinity lensmount|De Kinefinity-vatting wisselt tussen EF en PL; bij PL kun je de meeste cine-lenzen gebruiken met de juiste flensafstand.
Eigenzinnige opnamemenu's|Merken als Z CAM en Kinefinity hebben eigen menu's en gewoontes; bestudeer de handleiding voor je op de set, want fouten kosten takes.
Eigenzinnige SDK|Sommige kleine merken bieden een SDK of plug-in zodat de montage hun raw leest; zonder die plug-in blijft het bestand onbruikbaar.
"""),
    ("BI", "Smartphone- en pocketcamera's", """
iPhone ProRes-opname|De nieuwere iPhones schrijven ProRes direct naar de opslag; bij 4K 30 vraagt dat veel ruimte en dus een groot toestel.
iPhone Log-opname|Het Log-profiel van Apple geeft de smartphone ruimte voor grading; de stand wordt ondersteund door recente modellen en vraagt een transformatie.
ProRes RAW op externe opslag|Met een externe SSD en de juiste app schrijft een iPhone ProRes of ProRes RAW; de kabel en de schrijfsnelheid van de schijf zijn bepalend.
iPhone Cinematic-modus|De Cinematic-modus legt een scherptedieptekaart vast die je achteraf aanpast; dat werkt bij mensen, maar niet bij elk onderwerp even goed.
iPhone .HEIC-bestanden|Foto's worden als .HEIC bewaard met minder omvang dan jpeg; niet elke oude software leest het, dus converteren kan nodig zijn.
Blackmagic Camera-app|De Blackmagic Camera-app geeft handmatige bediening en timecode op de telefoon; hij schrijft in dezelfde BRAW- en ProRes-wereld als de camera's.
Samsung Galaxy-opname|Samsung-telefoons schrijven HEVC en bieden eigen pro-videostanden; de kleurwetenschap wijkt af van Apple, dus meng ze niet zomaar.
Google Pixel Video Boost|De Pixel verwerkt video met rekenkracht; de ruwe opname vraagt minder licht, maar de verwerkingstijd is een echte factor op de set.
Filmic Pro|Filmic Pro is een app met volledige handmatige besturing op de telefoon; hij ondersteunt hogere bitrates en log-achtige profielen op oudere toestellen.
Moment- en externe lenzen|Met een opzetlens verander je de kijkhoek van de telefoon; de kwaliteit wisselt sterk en vignettering is een bekend risico.
SmallRig telefoonkooi|Een kooi geeft de telefoon een statiefgat, handgrepen en klemmen voor een microfoon; zo wordt hij op de set een echte camera.
Smartphone gimbal|Een kleine gimbal stabiliseert de telefoon bij het lopen; hij weegt weinig en is sneller inzetbaar dan een groot systeem.
Sony RX100-serie|De RX100 is een compactcamera met 1-inch-sensor; hij schrijft S-Log en 4K en past in een jaszak, populair bij vlogs.
Canon PowerShot G-serie|De PowerShot G-serie is een compact met goede lenzen; hij schrijft gewone mp4 en leent zich voor reportage zonder veel omhaal.
Smartphone timecode|Met een timecode-app of een extern kastje houd je telefoon en camera synchroon; dat scheelt werk bij het samenvoegen in de montage.
Smartphone externe microfoon|Een microfoon op de telefoon, via usb-c of lightning, scheelt enorm in geluidskwaliteit; de ingebouwde microfoon is zelden genoeg.
Pocketcamera ND-filter|Een vast ND-filter voor een compactcamera laat je bij daglicht met een open diafragma werken; bij telefoons is dat niet in te stellen.
Smartphone opnamelimiet|De telefoon stopt de opname of de verwerking bij oververhitting; in de zon met 4K wordt dat een echte rem op de set.
Smartphone kleurwaarde|Telefoons rekenen beeld zwaar door voor een mooie directe look; voor grading gebruik je bij voorkeur een vlakke of log-stand.
Pocketcamera stabilisatie|Compacts stabiliseren met de beeldsensor of lens; bij lopen blijft handheld wat nodig, dus een statief of gimbal is verstandig.
"""),
    ("BJ", "Audio-ecosystemen (Sound Devices, Zoom, Sennheiser, Rode)", """
Sound Devices MixPre-10 II|De MixPre-10 II neemt tien sporen op in 32-bit float; hij schrijft wav met iXML-metadata en werkt ook als usb-interface.
Sound Devices 833|De 833 is een veldrecorder met acht kanalen en kanaalverwerking; hij schrijft naar sd en naar een aparte mixspoor op hetzelfde bestand.
Sound Devices 8-reeks|De 8-serie combineert mengpaneel en recorder; de bediening met faders en de interne routing maken hem geschikt voor drama.
Sound Devices A20|Het A20-systeem is een draadloos audio-netwerk voor zenders en ontvangers; je bedient gain en frequenties op afstand vanaf de recorder.
Zoom F6|De F6 is een veldrecorder met 32-bit float en zes kanalen; hij is licht en populair voor documentaire en kleinere drama's.
Zoom F8n Pro|De F8n Pro heeft acht kanalen, timecode en gain per spoor; hij schrijft naar sd en kan als usb-interface dienen bij een computeropname.
Zoom H6|De H6 is een handrecorder met verwisselbare capsules; hij is handig voor interviews, maar mist de uitbreiding van de grotere veldrecorders.
Sennheiser MKH 416|De MKH 416 is een richtmicrofoon met een nauwe bundel; hij is een standaard op de set voor dialoog en klinkt contrastrijk bij wind.
Sennheiser MKH 8060|De MKH 8060 is een kortere richtmicrofoon met een warmere toon; hij is licht en geschikt voor boomwerk in kleine ruimtes.
Sennheiser AVX|Het AVX-systeem is een draadloze set met automatische frequentie en accu; hij is bedoeld voor snel videowerk zonder frequentiegedoe.
Sennheiser EW-D|Het EW-D digitale draadloze systeem biedt meer kanalen naast elkaar en een stabieler signaal dan de oude analoge reeksen.
Rode Wireless GO II|De Wireless GO II bestaat uit twee zenders en een ontvanger; hij neemt intern op als back-up en levert een schoon signaal naar de camera.
Rode Wireless PRO|De Wireless PRO voegt 32-bit float en timecode toe; je kunt hem direct op de computer aansluiten en de interne opname gebruiken.
Rode NTG5|De NTG5 is een richtmicrofoon met hoge gevoeligheid en laag gewicht; hij is bedoeld voor het boomwerk op grotere afstand van de acteur.
32-bit float-opname|Bij 32-bit float kies je het niveau pas in de montage; zelfs een te harde piek is herstelbaar, wat een veilig vangnet op de set is.
Sanken COS-11 lavalier|De COS-11 is een kleine plakmicrofoon met sterke output; hij verdraagt kledingruis en wordt vaak in de verborgen montage gebruikt.
DPA 4060 lavalier|De DPA 4060 is een referentie-lavaliermicrofoon; hij klinkt neutraal en wordt op de set met zorg geplaatst vanwege zijn fijnheid.
Sound Devices wav en BWF|De recorder schrijft Broadcast Wave met een eigen chunk voor scène en take; die metadata maakt de montage later sneller en foutlozer.
iXML metadata|In de wav zet de recorder iXML met scène, take en opmerkingen; de montage leest die velden en vult daarmee automatisch de naamgeving.
Timecode Ambient Lockit|Een Ambient Lockit geeft een stabiel timecodesignaal aan recorder en camera; zoeken in de montage wordt daardoor een kwestie van seconden.
"""),
    ("BK", "Draadloze audiosystemen en frequenties", """
Lavalier met tieclip|Een klein omnidirectioneel microfoontje dat met een tieclip of plakband op kleding wordt bevestigd, meestal een DPA of Sanken COS-11 voor spraak bij interview en reportage.
Verborgen microfoonplaatsing|De lavalier wordt in een kraag, das of haarstukje weggewerkt met moltopren en textieltape, zodat kledingruis en wind op de microfooncap worden beperkt.
Antenne-diversiteit ontvanger|Ontvangers met twee antennes vergelijken continu het binnenkomende signaal en schakelen naar de sterkste tak, wat drop-outs bij reflecties op een set met veel metaal flink vermindert.
Frequentieblok per land|Zenders en ontvangers werken in vaste blokken binnen de vrije band; kies het blok dat in het land van opname is toegestaan en vermijd de DVB-T-gaten in het UHF-spectrum.
AES-256 op zender|Axient Digital van Shure zendt het audiosignaal versleuteld uit, zodat een meeluisteraar met een scanner geen bruikbaar geluid onderschept tijdens besloten producties.
Wisycom MTP60 bodypack|Deze zender met brede band en instelbaar zendvermogen levert betrouwbare lavaliers bij lange afstanden en drukke RF-omgevingen op festivals en drukke sets.
Shure Axient Digital ADX|Zenders van de ADX-serie bieden automatische frequentie-inhaalslag en ShowLink-afstandsbediening, zodat je zendvermogen en frequentie vanaf de mengtafel kunt bijstellen.
Sennheiser EW-D frequentiescan|De EW-D-ontvanger scant de omgeving en stelt vrije kanalen voor in de app, waarna je de zenders via Bluetooth koppelt zonder handmatig te hoeven zoeken.
Zaxcom NeverClip opname|Zenders met NeverClip nemen twee ADC-trappen op om zowel zachte als luide passages vast te leggen, zodat schreeuwen niet clipt en fluisteren niet wegvalt in de ruis.
MixPre als centrale audiobron|Een veldrecorder met acht voorversterkers, timecode-poort en 32-bit float opname, die als centrale audiobron dient bij meerkanalige dramaproducties.
Zoom F6 32-bit float|Deze compacte recorder legt op in 32-bit float, zodat je het niveau pas in de montage hoeft te zetten en niet meer hoeft te hopen dat een piek niet clipte.
Tascam DR-701D timecode|Een recorder met SMPTE-timecode-ingang die als goedkope B-cameraudio of sfeeropname kan meelopen met de hoofdrecorder via een LTC-verbinding.
Referentietoon 1 kHz|Zet voor elke opname een korte toon van 1 kHz op de kop van het bestand, zodat de monteur het niveau en de kanalen later eenduidig kan uitlijnen.
Comtek voor IFB|Zenders van Comtek leveren een eenvoudige draadloze mix aan regisseur en script bij kleine sets, met een bereik dat voldoende is voor een doorsnee decor.
IFB-oortje voor regisseur|Een klein oortje met een enkele oorschelp laat de regisseur regieaanwijzingen horen zonder dat de artiesten op de set die gesprekken kunnen volgen.
LTC blokgolf op audio|Linear timecode is een hoorbaar audiosignaal dat de tijdcode als blokgolf uitzendt; je koppelt het via kabel of zender aan recorders en camera's zonder TC-poort.
AES3 digitale audio|Een AES3-verbinding stuurt twee kanalen digitale audio over een 110-ohm kabel, wat ruisvrij en klokvast is bij korte afstanden tussen mengpaneel en recorder.
Slotantenne op camera|Een slotantenne die direct op de camerazijde klikt, houdt de ontvanger dichter bij de zender en beperkt signaalverlies door lange BNC-kabels op de rug.
50-ohm coax bekabeling|Gebruik coaxkabel met de juiste 50-ohm karakteristieke impedantie voor antenneleidingen, want een verkeerde impedantie geeft reflecties en verzwakt het RF-signaal.
Antenne splitter|Een actieve antennesplitter verdeelt het signaal van een antenne naar meerdere ontvangers zonder verlies, zodat je met een antennemast toch alle zenders ontvangt.
"""),
    ("BL", "Belichting en lichtsystemen", """
HMI daglichtkop|Een HMI-lamp van 575 of 1200 watt geeft daglicht van 5600 K met hoge opbrengst, maar heeft een ballast en een opwarmtijd voor de boog stabiel brandt.
LED-paneel met DMX|LED-panelen zoals de ARRI SkyPanel stuur je via DMX of sACN aan, zodat je intensiteit, kleur en groen-magenta in scenes kunt vastleggen.
Astera buis in decor|Draadloze RGBWW-buizen van Astera kun je zonder kabels in een decor leggen en via een app of DMX in kleur en helderheid aansturen voor praktisch licht.
CRLS reflector systeem|Het CRLS-systeem gebruikt stoffen reflectoren met vaste kromming om een puntbron om te zetten in een grote zachte bron die je ver in het decor kunt zetten.
Book light opbouw|Een book light is een schuin opgezette reflector die licht van een bron naar een diffusor kaatst, wat een brede, zachte en richtbare sleutelbron geeft.
Diffusor full grid|Een full grid diffusor verstrooit licht breed en verzacht schaduwen, terwijl een quarter grid meer richting en contrast behoudt voor dramatische belichting.
Vlag voor lichtafscherming|Een zwarte vlag houdt licht weg van een deel van het beeld of van de lens, zodat strooilicht de zwarting en het contrast niet verpest.
Black wrap rond kop|Zwart aluminiumfolie rond de lamphouder beperkt strooilicht en houdt warmte tegen, wat helpt bij kleine decors en het richten van een spot.
Kleurtemperatuur 5600 K|Daglicht komt overeen met ongeveer 5600 K en kunstlicht met 3200 K; meng je ze, dan corrigeer je met gel om huidskleur natuurgetrouw te houden.
Groen-magenta correctie|LED-armaturen kunnen een groen- of magentazweem hebben; met plusgroen of minusgroen op de regeling of een gel breng je huidtinten weer in balans.
Flikker-vrije LED|Bij hoge framesnelheden moet een LED flikker-vrij zijn en op een constant stroompatroon werken, anders krijg je banden of knipperen in slow motion.
High-speed sync flits|HSS laat een flitser met korte sluitertijden synchroniseren door het licht als pulstrein te zenden, wat nodig is bij fel daglicht en een groot diafragma.
Praktisch licht in kader|Een lamp die zichtbaar in het beeld staat moet met dezelfde kleur en niveau als de rest meelopen, anders leest de kijker hem als fout element.
Lichtmeting met flitsmeter|Een flitsmeter meet de belichting bij de bron en bij het onderwerp, zodat je verhoudingen tussen sleutel, opvulling en achterlicht bewust kunt opzetten.
Schaduwrand met spot|Een fresnellens geeft een instelbare bundel met zachte rand en laat je de val van licht sturen zonder dat het decor direct fel wordt uitgelicht.
Zijlicht voor textuur|Zijlicht van ongeveer negentig graden legt textuur en vorm in gezicht en kleding bloot, terwijl frontaal licht die vorm juist afvlakt en verbergt.
Achtergrondlicht met gel|Met een gekleurde gel op een achtergrondspot creëer je scheiding tussen onderwerp en fond, wat diepte geeft en een kleurtoon aan het decor.
Bouncen op plafond|Door de bron op een wit plafond te richten krijg je een grote zachte opvulling, maar let op kleurverschuiving door een niet-neutraal plafond.
Armatuur aan dimmer|Een dimmer op de toevoer verandert de helderheid, maar HMI kan daar niet tegen; gebruik daarvoor de ballast of een geschikte LED-regeling.
Noodverlichting op set|Houd een kleine werklamp bij de hand voor als stroom of hoofdlicht uitvalt, zodat je veilig kunt afbouwen en materiaal terugvindt in het donker.
"""),
    ("BM", "Grip, statieven en rigs", """
C-stand met gripkop|Een Century stand met een verstelbare gripkop en een lange arm houdt vlaggen, diffusoren en kleine lampen vast, met de zware poot als contragewicht.
Zandzak aan statief|Een zandzak van 10 tot 15 kilo op de onderste poot of het contragewicht voorkomt dat een statief kantelt bij wind of een ongelukkige stoot.
Combo-statief met kom|Een stevig combo-statief met een kom van 100 mm laat een fluid head snel waterpas zetten, wat bij panning en lange lenzen het beeld stabiel houdt.
Fluid head met tegenwicht|Een fluid head met instelbaar tegenwicht compenseert het gewicht van camera en lens, zodat je vloeiend kunt pannen zonder terug te schieten.
Snelkoppelplaat op camera|Met een snelkoppelsysteem wissel je camera's of van statief naar rig in seconden, mits de plaat en de vergrendeling goed op elkaar zijn afgestemd.
Gimbal voor loopscènes|Een gemotoriseerde gimbal zoals een DJI Ronin of Freefly Movi stabiliseert de camera tijdens het lopen, mits je de assen zorgvuldig uitbalanceert.
Steadicam met vest|Een Steadicam draagt de camera via een heupvest en een veerarm, wat lange vloeiende trackingbewegingen mogelijk maakt met de hand van de operator.
Slider op statief|Een korte slider met een sleepweerstand geeft een rustige lineaire beweging over dertig tot honderd centimeter, vaak voor detail- of interviewshots.
Dolly op buizen|Een dolly op vastgelegde rails geeft een herhaalbare rechtlijnige beweging die met een motor of met de hand kan worden getrokken bij dialoogscènes.
Shoulder rig voor hand|Een schouderrig met schoudersteun en handvatten verdeelt het gewicht van camera en lens, wat lange handheldtakes minder vermoeiend maakt dan uit de hand.
Cage rond camera|Een cage met schroefgaten van een kwart duim geeft bevestigingspunten voor monitor, microfoonsteun, handvat en batterij zonder het toestel aan te tasten.
Top handle met klem|Een top handle die op een NATO-rail of klem schuift, laat je de rig makkelijk dragen en regelen, en geeft een plek voor een monitor of zender.
NATO-rail verbinding|Een NATO-rail geeft een stevige herhaalbare verbinding tussen onderdelen van een rig, zodat je accessoires snel kunt verschuiven of wisselen.
Magic arm accessoire|Een magic arm met kogelkop houdt een monitor of klein licht in elke hoek vast en laat zich met een enkele knop in alle gewrichten vergrendelen.
Superklem op buis|Een superklem bevestigt een arm of lamp op een buis, reling of plank en is een van de meest gebruikte gripverbindingen op set en locatie.
Hi-hat grondstatief|Een hi-hat zet de camera laag op de vloer voor kikvorsperspectief, zonder dat je een compleet statief in een krappe hoek hoeft op te stellen.
Low boy met poten|Een low boy heeft korte en verstelbare poten voor een lage camerapositie, zodat je een kind of voorwerp op ooghoogte in het beeld kunt zetten.
Statiefmat tegen slip|Een rubberen of antislip mat onder de poten dempt trillingen van een houten vloer, wat op lange brandpuntsafstanden onmisbaar is voor een scherp beeld.
Quick release bowl|Een kom met snelkoppeling houdt de camera waterpas en laat je bij een statiefwissel de instelling van de head overnemen, wat tijd op set bespaart.
Rigbalans afstellen|Zet het zwaartepunt van een rig precies boven de draaipunten door accessoires te wegen en te schuiven, zodat lopen en pannen niet vermoeiend worden.
"""),
    ("BN", "Lenzen en lensmetadata", """
Cine prime set|Een set vaste cinematografische lenzen met gelijke tandwielringen en T-stop geeft consistent beeld en laat je snel wisselen zonder de rig om te bouwen.
Parfocale zoom|Een parfocale lens behoudt het scherpstelpunt tijdens zoomen, wat essentieel is als je tijdens een take brandpuntsafstand wilt veranderen.
PL-mount verwisselen|Een PL-mount is een bajonet met positieve vergrendeling die zware cine-lenzen draagt en zich met een adapter aan veel elektronische camera's laat koppelen.
Lens-data in SDI|Cine-lenzen met een LDS- of /i-contactaansluiting zenden scherpstelafstand, brandpuntsafstand en T-stop mee in de lensdatastroom naar de recorder.
Cooke /i metadata|Cooke-lenzen met /i sturen de instellingen door naar de camera en recorder, zodat je in de montage precies weet met welke afstand en stop een shot is gemaakt.
ZEISS eXtended Data|ZEISS eXtended Data combineert lensmetadata met vervormingsgegevens, zodat nabewerking het beeld kan corrigeren en virtuele effecten precies kunnen uitlijnen.
ARRI LDS protocol|Het LDS-protocol van ARRI draagt lensgegevens over via contactpennen in de mount, maar de camera of recorder moet die gegevens wel ondersteunen om ze op te slaan.
T-stop versus f-stop|Een T-stop is de effectief doorgelaten hoeveelheid licht na verlies in het glas, wat preciezer is dan de geometrische f-stop bij het uitwisselen van lenzen.
Lens ademen vermijden|Lens ademen betekent dat de kaderhoek verandert tijdens scherpstellen; bij film streeft men naar ademloze lenzen voor een stabiele kadrering.
Follow focus tandwiel|Een follow focus met gemoduleerd tandwiel grijpt op de tandring van de lens en laat een assistent scherpstellen met vaste merkstreepjes en herhaalbare uitwijking.
Harde stops op trek|Met vaste stops op de scherpstelring kun je assen naar een gemarkeerd punt trekken, wat bij repetitieve takes en split focus onmisbaar is.
Anamorfe lens|Een anamorfe lens comprimeert een breed beeld optisch op de sensor, wat het bekende ovale bokeh en streepvormige flare oplevert bij het terugrekken in post.
Cine macro lens|Een macro-lens met een lange uitschuifbare tubus laat je dicht op het onderwerp scherpstellen voor detail- en insertshots van kleine voorwerpen.
Verdwijnende diopter|Een opzetdiopter verandert het dichtstbijzijnde scherpstelpunt zonder de lens te wisselen, handig voor close-ups bij een vaste hoofdlens.
Gelijke tandringhoogte|Cine-lenzen in een set hebben tandwielringen op gelijke hoogte, zodat je follow focus en motor niet bij elke wissel opnieuw hoeft af te stellen.
Flare-arme coating|Moderne multicoatinglenzen onderdrukken reflecties en houden contrast bij tegenlicht, wat belangrijk is bij ramen en sterke lichtbronnen in het kader.
Lichtsterkte bij zoom|Een lens met constante T-stop over het hele zoombereik handhaaft een gelijke belichting, terwijl een variabele lens bij inzoomen donkerder wordt.
Scherpstelafstand op ring|De afstandsmarkeringen in meters en feet op de scherpstelring laten de focus puller assen naar vaste punten in het decor lopen.
Lens-adapter met glas|Een adapter met correctieglas verandert de beeldhoek en kan de kwaliteit drukken, terwijl een glasloze adapter bij dezelfde mount trouw blijft aan het glas.
ND-filter in mattebox|Grijze filters in de mattebox houden het diafragma in het optimale bereik van de lens, zodat je ook bij fel licht een ondiepe scherptediepte kunt houden.
"""),
    ("BO", "Timecode- en sync-apparatuur", """
SMPTE-tijdcode bron|Een SMPTE-tijdcodeklok in uren, minuten, seconden en frames houdt alle camera's, recorders en geluidsapparatuur op dezelfde tijdas voor de montage.
Tentacle Sync E|Deze kleine tijdcode-generator met Bluetooth laat je via de app alle units gelijktijdig op een bron zetten en levert LTC op een draadloze en bekabelde uitgang.
Ambient Lockit|Een Lockit-box van Ambient genereert een stabiele tijdcode en kan optreden als master bij grotere sets met meerdere camera's en recorders.
Denecke SB-T|Deze compacte tijdcode-unit laat zich via een kabel of kabelvrij aansturen en is een werkpaard voor het gelijktrekken van de geluidsrecorder met de camera.
Jam sync uitvoeren|Bij een jam sync zet je een hulpmiddel kort op de masterklok, waarna het zelfstandig de tijdcode doortelt op een interne kwartsoscillator.
Timecode drift bewaken|Twee klokken lopen door temperatuur en veroudering millimeter uit elkaar; bij lange opnamedagen moet je daarom opnieuw jam-synchroniseren.
LTC audiotimecode|Linear timecode gaat als hoorbaar signaal over een audiokabel en is robuust over lange afstanden, maar kost een audiospoor of een aparte ingang.
MTC over MIDI|Midi timecode stuurt dezelfde tijdcode als een datastroom door een MIDI-kabel naar muziekapparatuur en software-sequencers in de studio.
VITC in uitblanking|Verticale interval-tijdcode zit in de onzichtbare regels van een videosignaal en overleeft het kopiëren van een band, waardoor het vroeger op mastering werd gebruikt.
Genlock voor multi-cam|Genlock zet de beeldsynchronisatie van meerdere camera's gelijk, zodat schakelen tussen camera's geen hapering in het beeld geeft.
Tri-level sync|Bij HD-apparatuur wordt genlock geleverd als driestanden-synchronisatiesignaal, omdat het eenvoudige zwart-wit-sync uit het SD-tijdperk daar niet werkt.
Blackburst sync|Een blackburst-signaal combineert synchronisatie met een zwart beeld en dient als referentie voor genlock in oudere en moderne studio-opstellingen.
Wordclock audio|Digitaal audio wordt op een aparte wordclock gelockt, zodat meerdere converters exact op hetzelfde sample-tijdstip klinken zonder tikken of klikken.
Timecode-ingang op recorder|Veel veldrecorders hebben een TC-poort die de SMPTE-tijdcode overneemt en in het opnamebestand wegschrijft, zodat de montage alles kan uitlijnen.
Timecode in BWF|Een BWF- of Broadcast Wave-bestand draagt de tijdcode en andere metagegevens in een chunk, zodat de montage audiosynchroon op beeld kan leggen.
Klapper met tijdcode|Een slim slate toont de draaiende tijdcode en klapt dicht voor een zichtbaar en hoorbaar synchronisatiepunt als referentie bij het monteren.
Audio sync-klapper|Zonder tijdcode klapt de assistent de klapper in beeld en geluid, waarna de monteur het scherpe klapgeluid handmatig aan het beeld koppelt.
Multi-cam schakelen|Met gelijkgetrokken tijdcode kan de regie live of in post tussen camera's schakelen en de bronnen later op dezelfde tijdlijn leggen.
Zender voor tijdcode|Een klein draadloos tijdcodezendertje geeft LTC aan camera's op afstand door, zodat je geen kabels over de set hoeft te leggen.
Klokken bij start take|Zet bij de eerste take alle tijdcode-apparatuur aan en controleer op het slate dat uren, minuten en frames op elke camera identiek zijn.
"""),
    ("BP", "Monitoren en uitzichtapparatuur", """
On-camera monitor|Een monitor bovenop de camera met scherpstelhulp laat de operator kadreren en scherpstellen, en kan via een LUT het log-beeld omzetten naar een normale look.
Referentiemonitor op set|Een groot gekalibreerd scherm op de monitorhoek toont de look en het contrast zoals bedoeld, zodat regisseur en dop hetzelfde beeld beoordelen.
Waveform op monitor|De waveform toont de luminantie per beeldkolom en laat precies zien waar wit clipt of zwart dichtloopt, wat bij log-materiaal cruciaal is.
Vectorscoop uitlezing|De vectorscoop toont de kleurverzadiging en de huidskleurlijn, zodat je huidtinten in de juiste hoek houdt en kleurzweem direct opvalt.
Focus peaking|Focus peaking zet een gekleurde rand op scherpe contouren en maakt het scherpstelpunt zichtbaar, mits je de drempel op het onderwerp afstelt.
Zebra patroon|Het zebra-patroon markeert pixels boven een ingesteld niveau, zodat je overbelichting in witte kleding of een tegelvloer vroeg ziet en kunt bijstellen.
False color weergave|False color kleurt het beeld per helderheidszone, waardoor je midden-grijs en clippunten in een oogopslag ziet zonder waveform te lezen.
LUT kijken op monitor|Een kijk-LUT op de monitor toont een benaderde eindlook, maar verandert niets aan het opgenomen log-materiaal en dient alleen voor beoordeling op set.
SDI versus HDMI|SDI is een vergrendelbare BNC-verbinding met lange kabelafstand en vaste norm, terwijl HDMI goedkoper is maar bij lange kabels gevoeliger voor uitval.
Teradek videozender|Draadloze zenders van Teradek sturen een SDI- of HDMI-beeld naar regie of video village, met instelbare latency en kwaliteit afhankelijk van de afstand.
NDI netwerkvideo|NDI stuurt beeld en geluid over een gewoon ethernet-netwerk, zodat een monitor of streampunt zonder speciale videobekabeling kan aansluiten.
Draadloze video-ontvanger|Een ontvanger bij de regie zet het draadloze signaal terug naar SDI en voedt meerdere monitoren via een verdeler met een schone en een vertraagde uitgang.
Regiemonitor op statief|Een grote monitor op een statief bij de regisseur toont een schakelbeeld of quad-split, zodat de hele crew hetzelfde referentiebeeld ziet.
Video assist opnemen|Een video assist kan het camerabeeld op een SSD opnemen als proxy of back-up, en toont direct het beeld met scopes voor controle.
Scope in recorder|Sommige recorders tonen waveform en vectormeter van het binnenkomende signaal, zodat je de belichting controleert zonder aparte meetapparatuur.
Waveform via SDI|Met een SDI-waveformbewerking in de monitor lees je het signaal digitaal uit, wat de belichting exact vastlegt zonder analoog verlies.
Zonnekap op monitor|Een zonnekap of kap om de monitor houdt omgevingslicht weg en houdt het contrast van het scherm leesbaar, wat de belichtingskeuze betrouwbaarder maakt.
HDMI 2.1 bandbreedte|HDMI 2.1 levert hogere bandbreedte voor 4K en 8K met hoge framesnelheden, maar vereist een goedgekeurde kabel om het signaal zonder storing door te geven.
LUT-box op monitor|Een externe LUT-box past een kijk-LUT toe tussen camera en monitor, zodat je het log-signaal intern kunt beoordelen zonder de opname te veranderen.
Hoofdtelefoon op monitor|Veel monitoren hebben een hoofdtelefoon-uitgang om het meegezonden audiosignaal te beluisteren, zodat je een losse aansluiting bij de camera uitspaart.
"""),
    ("BQ", "Batterijen en stroomvoorziening", """
V-mount accu|Een V-mount blok van 90 tot 150 Wh klikt op een plaat en levert camera, monitor en accessoires via een D-tap of een uitgang op de plaat.
Gold mount accu|De Anton Bauer Gold Mount gebruikt een metalen vergrendeling en is in de uitzendwereld gangbaar, met een D-tap voor kleinere verbruikers.
Bebob accu|Bebob levert compacte lithiumblokken met geïntegreerde laadtoestand en meerdere uitgangen, geschikt voor camera's met een lage stroomvraag.
Batterij-inlaat op camera|Professionele camera's hebben een trekontlasting bij de stroomingang, zodat een ruk aan de kabel de connector niet beschadigt tijdens een take.
Ononderbroken stroom|Een UPS of een parallelle voeding houdt de camera en recorder draaiende als netstroom even wegvalt, wat herstart en dataverlies op een take voorkomt.
Dummy-batterij met kabel|Een dummy-accu in de vorm van een accu met een netkabel laat de camera op netstroom draaien tijdens lange statische opnamen zonder wisselen.
Powerstation op locatie|Een draagbaar powerstation met omvormer levert 230 volt op een afgelegen locatie voor laden, verlichting en het opbouwen van de monitorhoek.
Accu warm houden|Lithium-ion verliest capaciteit in de kou; houd reserveblokken in een binnenzak of een verwarmde tas zodat ze op het beslissende moment nog vol zijn.
Laadcyclus bewaken|Noteer bij elke accu een nummer en de laatste laadsessie, zodat je zwakke blokken herkent voordat ze midden in een opname leegraken.
Li-ion transport klasse|Lithium-ion accu's boven een bepaalde capaciteit vallen onder gevaarlijke-goederenregels en moeten bij vervoer apart en volgens voorschrift worden vervoerd.
Accu in de cabine|Losse lithiumblokken horen in de handbagage en niet in het ruim, met de polen afgeplakt en de lading beperkt volgens de luchtvaartvoorschriften.
Lader met laadstatus|Een tafelmodel lader laadt meerdere blokken en toont per blok de laadtoestand, zodat je weet welke accu's klaar zijn voor de volgende draaidag.
DC naar camera|Een geschakelde gelijkspanningsomvormer brengt een accuspanning naar de exacte ingangsspanning van de camera, zodat je niet over de tolerantie heen gaat.
D-tap accessoire|Een D-tap-uitgang op de accuplaat voedt een monitor, zender of klein licht, maar let op dat je het totale stroomverbruik niet overschrijdt.
USB-C PD voeding|USB Power Delivery met onderhandelde spanning kan camera's en monitoren van stroom voorzien via een geschikte kabel, mits het protocol de juiste wattage doorgeeft.
Batterijstatus in metadata|Sommige camera's schrijven het accupercentage en de spanning in de metagegevens, zodat je in de montage ziet wanneer een shot bijna leeg raakte.
Hot-swap plaat|Een plaat met twee accusloten laat je tijdens het draaien van blok wisselen zonder de camera te onderbreken, wat op lange takes tijd scheelt.
Noodaggregaat op set|Een stille aggregaat levert stroom op afgelegen locaties, maar de kwaliteit moet stabiel zijn omdat camera's en laders gevoelig zijn voor spanningsdips.
Stroomverdeler op statief|Een verdeelblok met overspanningsbeveiliging bij de monitorhoek houdt kabels geordend en voorkomt dat accessoires in serie uitvallen.
Kabelhaspel lengte|Houd de haspel afgerold bij gebruik, want een opgerolde haspel met stroom erop kan warm worden en de isolatie of de zekering belasten.
"""),
    ("BR", "Media en dragers in opkomst", """
CFexpress Type B|Deze kaart met PCIe-interface haalt hoge schrijfsnelheden voor 8K en hoge bitrate en is kleiner en robuuster dan een losse SSD op de camera.
CFexpress Type A|Type A is compacter en kleiner in capaciteit maar past in kleinere behuizingen, met snelheden die voor 4K en 6K ruim voldoende zijn.
SD UHS-II kaart|Een SD-kaart met een tweede rij contacten haalt hogere snelheden dan UHS-I en dient vaak als proxy- of vangnetkaart naast de hoofddrager.
CFast 2.0 kaart|CFast gebruikt een SATA-interface en is in oudere cine-camera's gangbaar, met goede doorvoer maar een andere vormfactor dan CFexpress.
NVMe-SSD recorder|Een recorder met een NVMe-schijf in een magazijn schrijft hoogwaardig ruw materiaal weg en laat een verwisselbaar magazijn aan de camera klikken.
USB-C SSD opname|Recorders met een USB-C-uitgang schrijven naar een externe SSD via een vaste kabel en een beugel, zodat de schijf niet los aan de poort hangt.
RAID met spiegeling|Een RAID-1 spiegelt elke schijf naar een tweede, zodat een defecte drager tijdens het kopiëren geen materiaalverlies oplevert op de ingest.
JBOD zonder pariteit|Een JBOD voegt losse schijven samen zonder pariteit en is snel voor werkschijven, maar biedt geen bescherming tegen verlies van een enkele schijf.
LTO-band als archief|Een LTO-band schrijft een groot volume tegen lage kosten per gigabyte en is een bewezen archiefmedium bij studio's met lange bewaartermijnen.
Codex magazijn recorder|Codex-magazijnen en -recorders schrijven hoogwaardig onbewerkt beeld van grote camera's en leveren de gegevens met een vaste set metagegevens aan post.
RED MINI-MAG|Het verwisselbare opslagmedium van RED schrijft in REDCODE en laat zich via een reader in een kaartlezer aan de ingestcomputer koppelen.
Sony AXS-geheugen|De AXS-kaarten en -reader van Sony dragen ruw beeld van hoge bitrates en gebruiken een specifieke lezer voor het inlezen op de kopieerstraat.
Blackmagic media|Blackmagic-camera's schrijven naar standaard SSD's of CFexpress, wat het nalezen eenvoudig maakt en veel aparte kaartlezers overbodig maakt.
Proxy naast ruw|Sommige camera's schrijven tegelijk een kleine proxy op een gewone kaart, zodat de monteur snel kan kijken terwijl het ruwe materiaal apart blijft.
Dual-kaart opnemen|Met twee gelijktijdige opnames in een camera kun je een vangnet draaien, zodat een defecte drager nooit het complete dagresultaat kost.
Kaart formatteren op camera|Formatteer elke kaart in het toestel waarmee je opneemt, omdat een op de computer geformatteerde kaart het bestandssysteem van de camera kan missen.
Verschil kaarttypen|De kaarttypen verschillen in vormfactor en interface, dus kies de drager die de camera ondersteunt en niet alleen de snelste op papier.
Sorteerbakjes per drager|Bewaar volle en lege kaarten in aparte, duidelijk gemarkeerde vakjes, zodat op de set niemand per ongeluk een beschreven kaart opnieuw formatteert.
Schrijfbeveiligingslip op kaart|Schuif de lip op een SD-kaart naar de beveiligde stand voordat je hem vervoert, zodat de drager niet per ongeluk wordt gewist op een ingestcomputer.
Warmte van snelle kaarten|Snelle dragers worden warm bij hoge bitrate; laat ze tussen takes afkoelen in een houder en lees ze niet meteen heet uit, om leesfouten te voorkomen.
"""),
    ("BS", "Codecs en containers in de praktijk", """
ProRes 422 HQ|Apple ProRes 422 HQ is een intraframe-codec met hoge bitrate en goede bewerkbaarheid, en dient als gangbaar meesterbestand voor montage en uitwisseling.
ProRes RAW|ProRes RAW bewaart de ruwe sensorgegevens maar hult ze in een ProRes-container, zodat nabewerking witbalans en ISO ruim kan bijstellen.
DNxHR HQX|De HR-variant van Avid DNxHR levert een intraframe tussenformaat voor hogere resoluties en past goed in een Avid- of Adobe-workflow.
H.264 Long-GOP|H.264 met Long-GOP comprimeert over meerdere frames en haalt lage bitrates, maar kost bij het monteren meer rekenkracht voor het decoderen.
H.265 HEVC|HEVC bereikt eenzelfde kwaliteit bij ongeveer de helft van de bitrate van H.264, waardoor 4K en HDR in kleinere bestanden passen.
All-Intra tegenover Long-GOP|Een All-Intra-codec schrijft elk frame los en is robuust voor montage, terwijl Long-GOP alleen sleutelframes volledig opslaat en de rest voorspelt.
Bitrate en bits per pixel|De echte kwaliteit hangt af van bits per pixel en niet alleen van de bitrate, dus een hogere resolutie vraagt bij gelijke kwaliteit een hogere datastroom.
Container versus codec|De container zoals MOV of MXF bepaalt de verpakking en metagegevens, terwijl de codec bepaalt hoe de beeldgegevens worden gecomprimeerd.
MXF OP1a container|MXF OP1a verpakt beeld, geluid en metagegevens in een enkel bestand met een gestructureerde klok, wat in de uitzendwereld als uitwisselformaat geldt.
MP4 versus MOV|MP4 en MOV zijn beide ISO-varianten, maar MOV draagt vaker ProRes en tijdcode, terwijl MP4 breder wordt geaccepteerd bij consumentensoftware.
ProRes Proxy|ProRes Proxy is een lichtgewicht versie voor snelle montage op zwakkere machines, waarna je voor de eindgrading teruggaat naar het ruwe bestand.
Blackmagic RAW|Blackmagic RAW koppelt de ruwe gegevens aan een klein metadatabestand en laat je ISO en witbalans in de nabewerking nog aanpassen.
Sony XAVC-I codec|Sony XAVC-I is een intraframe-variant met hoge bitrate, bedoeld voor professionele montage, terwijl XAVC-L een lichte Long-GOP-versie is.
Canon XF-AVC|Canon XF-AVC verpakt de beeldgegevens in een MXF-achtige structuur met ondersteuning voor tijdcode en meerdere datastromen.
AVCHD als erfenis|AVCHD is een oudere H.264-variant met een beperkt kleurbereik en een vaste mapstructuur, wat bij moderne montage vaak conversie vraagt.
4:2:2 kleursampling|Bij 4:2:2 wordt de kleurinformatie per twee pixels horizontaal bemonsterd, wat meer ruimte voor kleurcorrectie geeft dan 4:2:0.
4:2:0 en banding|4:2:0 bemonstert kleur in blokken van twee bij twee, wat bij sterke correctie sneller banding en kleurverlies in huidtinten oplevert.
8- tegen 10-bitskleur|Tien bits per kanaal geeft vier keer zoveel tinten als acht bits, wat vooral in luchten en bij kleurcorrectie zichtbaar minder banding geeft.
GOP-lengte instellen|Een korte GOP met veel sleutelframes geeft betere bewerkbaarheid en minder fouten bij afspelen, maar kost meer datastroom op de drager.
Intraframe voor chromakey|Kies een intraframe-codec met 4:2:2 voor groen scherm, omdat losse frames en meer kleurinformatie het vrijstellen van de sleutel betrouwbaar maken.
"""),
    ("BT", "HDR, log en kleurruimtes", """
Log-gamma opnemen|Log-gamma verdeelt de toonwaarden gelijkmatig over de bits en houdt veel hooglichtinformatie over voor de correctie in de nabewerking.
Sony S-Log3 gamma|Sony S-Log3 benadert de Cineon-curve met ruimte voor ongeveer veertien stops en vraagt een correctie-LUT om naar Rec.709 of HDR te komen.
ARRI Log C|ARRI Log C is afgestemd op de sensor van de Alexa en laat zich met een reeks LUT's naar verschillende uitvoerruimtes omzetten zonder kleurverloop.
V-Log van Panasonic|Panasonic V-Log legt een groot dynamisch bereik vast met een vlakke weergave en wordt op set vaak via een kijk-LUT naar een normale look gebracht.
HLG voor uitzending|Hybrid Log-Gamma combineert een standaardbereik met een hooglichtdeel en is gekozen voor HDR-uitzending omdat oudere schermen het signaal toch kunnen tonen.
PQ HDR-curve|De Perceptual Quantizer-curve volgt de gevoeligheid van het oog en wordt gebruikt voor HDR-streaming en schijven met een vaste maximale luminantie.
Rec.709 referentie|Rec.709 is de klassieke HD-kleurruimte met gamma en primairen voor standaardbereik, en blijft de referentie voor gewone televisie-uitzending.
Rec.2020 ruimte|Rec.2020 beschrijft een veel wijder kleurbereik voor UHD en HDR en omvat meer verzadigde groenen en roden dan Rec.709 kan weergeven.
ACES kleurworkflow|ACES beheert kleur met een scenereferentie in het midden, zodat materiaal van verschillende camera's via vaste transformaties eenduidig uitkomt.
P3-D65 kleurruimte|DCI-P3 met D65-witpunt is de kleurruimte van de bioscoop en van veel thuisbioscopen, kleiner dan Rec.2020 maar groter dan Rec.709.
Base LUT toepassen|Een base-LUT zet het log-signaal om naar de gewenste uitvoerruimte en dient als vast vertrekpunt voordat de grader per scène bijstelt.
Show-LUT versus kijk-LUT|De show-LUT is de afgesproken look op set, terwijl de kijk-LUT alleen op de monitor werkt en niets aan het opgenomen log-materiaal verandert.
Exposure index bij log|Bij log kies je een EI die het midden-grijs op de juiste plaats legt; een lagere EI houdt meer hooglichtinformatie maar verplaatst het midden.
Waveform bij log|Op log-beeld schuift midden-grijs naar een andere positie op de waveform, dus lees de waarden met een schaal die bij het specifieke log-formaat hoort.
Ruis bij log-gamma|Log-gamma tilt de schaduwen op, waardoor sensorruis zichtbaar wordt; een lichte overbelichting en nabewerking drukken die ruis weer terug.
Kleurruimte conversie|Bij conversie van materiaal tussen ruimtes gebruik je een transformatie die op primairen en gamma is gebaseerd, anders verschuift de kleur of het contrast.
IDT en ODT in ACES|De inputtransformatie brengt de camera in de ACES-wereldruimte, en de outputtransformatie zet die weer om naar het uiteindelijke display.
HDR-mastering op set|Bij HDR-mastering worden gewone schermen en HDR-schermen apart afgestemd, waarbij het hooglichtbereik en de gemiddelde helderheid per scène worden bepaald.
Luminantie max bij HDR|Bij HDR werk je naar een piek van duizend of vierduizend candela per vierkante meter, afhankelijk van de afspraak met de zender of het platform.
Dolby Vision dynamische metadata|Dolby Vision voegt per scène metadata toe die elke weergave aanstuurt, zodat donkere en lichte delen op elk scherm zo goed mogelijk uitkomen.
"""),
    ("BU", "Broadcast en live-registratie", """
Meerkanaals live-opname|Tijdens een live-uitzending worden meerdere SDI-kanalen tegelijk opgenomen en per bron gescheiden op de bestemming gezet.
NDI-stream inlezen|Een binnenkomende NDI-stream van een netwerkcamera wordt bij inname als apart bestand vastgelegd met de netwerktijdcode erbij.
SMPTE 2110 opvangen|Beeld en geluid dat via SMPTE 2110 over IP binnenkomt wordt op basis van de losse streams gescheiden en opgeslagen.
Terugkijkbuffer bewaren|Een korte buffer van de meest recente minuten blijft bewaard zodat een gemiste scène toch terug te halen is.
Timecode-herkenning LTC|Inkomende LTC-tijdcode wordt uitgelezen en aan elk bestand gekoppeld voor snelle uitlijning in de montage.
Uitzendingmarkers koppelen|Tijdens de uitzending geplaatste markers uit de regiekamer worden aan de tijdlijn van de opname gekoppeld.
Reclameblokken splitsen|Pauzes en reclameblokken worden op tijdstip afgesplitst zodat alleen het programma schoon bewaard blijft.
Ondertitel live inlezen|Live-ondertiteling wordt als los tekstbestand meegenomen zodat deze later aan de opname te koppelen is.
Genlock-controle uitvoeren|Tijdens inname wordt gecontroleerd of alle bronnen op dezelfde genlock en tijdbasis lopen voor synchronisatie.
Commentaarkanaal apart bewaren|Het commentaarkanaal wordt als los audiospoor bewaard, gescheiden van het studiogeluid.
Wedstrijdregie koppelen|Regieaanwijzingen en camera-indeling van een wedstrijd worden aan de clips gekoppeld voor snelle nabewerking.
Studiosignaal monitoren|Bij inname wordt het eindsignaal apart vastgelegd als controlekopie naast de ruwe bronnen.
Noodopname bij uitval|Bij wegvallen van een bron wordt automatisch een noodkopie van de laatste seconden bewaard.
SDI-foutmelding loggen|Signaalfouten in de SDI-keten worden tijdens inname gelogd zodat de bron van de storing snel te vinden is.
Programma en preview|Zowel het programmasignaal als de preview worden opgeslagen zodat ook de regiekeuze later terug te kijken is.
Kerkdienst-uitzending vastleggen|Een uitzending van een dienst wordt als één geheel bewaard met een koppeling naar de orde van dienst.
Politiek debat opnemen|Lange uitzendingen worden in blokken bewaard met een koppeling naar sprekers en agendapunten.
Weerbericht-segmenten scheiden|Segmenten van een vast weerprogramma worden per item gescheiden bewaard voor hergebruik.
HDMI-bron opvangen|Een bron die via HDMI binnenkomt wordt bij inname omgezet en met tijdcode opgeslagen.
Uitzending doorzoekbaar bewaren|Het volledige uitzendarchief wordt per datum en programma doorzoekbaar opgeslagen.
"""),
    ("BV", "Studio en multicam-opnames", """
Camerahoeken uitlijnen|De opnames van alle studiohoeken worden op tijdcode gesynchroniseerd zodat de regisseur direct kan wisselen.
Multicam-sync via XML|Een multicam-sequentie wordt als XML uitgevoerd die in de montagesoftware direct als gesplitst beeld opent.
Tally-log koppelen|Welke camera op welk moment in beeld was, wordt uit het regiesysteem gelezen en aan de tijdlijn gekoppeld.
Balans per hoek|Belichting en witbalans per camera worden vastgelegd zodat de hoeken in de montage op elkaar aansluiten.
Studiogesprek ondertitelen|De volledige gesprekstranscriptie wordt bij inname gemaakt en aan de studioklok gekoppeld.
Publieksgeluid mengen|Applaus en publieksgeluid worden als apart spoor bewaard voor een natuurlijke mix in de nabewerking.
Klapbord herkennen|Een klapbord in beeld wordt herkend en de bijbehorende take wordt automatisch gemarkeerd.
Vaste-set profiel|Voor een vaste studiowerkt een opgeslagen profiel met dezelfde mappen, namen en instellingen.
Cameranummers in aftiteling|De cameranummers uit de aftiteling worden aan de juiste hoekbestanden gekoppeld.
Promptertekst bewaren|De tekst van de autocue wordt bij de opname bewaard voor controle van de uitspraak.
Interviews per gast knippen|Elke gast wordt met tijdcode gemarkeerd zodat per gast een eigen selectie te maken is.
Regie-notities importeren|Notities uit de regiekamer worden ingelezen en aan de juiste tijdstippen gekoppeld.
Groen scherm registreren|Opnames tegen een groen scherm worden apart gemarkeerd voor keying in de nabewerking.
Herkansing markeren|Mislukte takes worden gemarkeerd zodat alleen de goede versies de montage in gaan.
Studioklok meelezen|De studioklok wordt uitgelezen en als referentie aan alle hoeken gekoppeld.
Make-upcontinuiteit bewaken|Notities over uiterlijk en kleding per opnamedag worden aan de clips gekoppeld.
Meerdere afleveringen|Opnames van meerdere afleveringen op een dag worden per aflevering netjes gescheiden.
Presentatieduo koppelen|Beelden van een presentatieduo worden per persoon gelabeld voor snelle selectie.
Gastenbord opnemen|Het namenbord van gasten wordt gefotografeerd en aan de betreffende scène gekoppeld.
Studioopname overdragen|De volledige studio-opname wordt met alle sporen en notities aan de monteur overgedragen.
"""),
    ("BW", "Virtuele productie en LED-walls", """
LED-wall tile-mapping|De indeling van de LED-tegels wordt vastgelegd zodat het virtuele beeld en de fysieke wand exact op elkaar passen.
Frustum vastleggen|De camerapositie en kijkhoek worden bij inname vastgelegd als frustum voor correcte nabewerking.
Lensdata opslaan|Brandpuntsafstand en lensvervorming worden per opname bewaard voor uitlijning met de virtuele omgeving.
Tracking in Unreal|De cameratracking uit de game-engine wordt als logbestand bij de opname bewaard.
Genlock LED en camera|De led-wand en de camera worden op dezelfde genlock gezet om rollend beeld te voorkomen.
Kleurcorrectie in-camera|De correctie die op de led-wand is toegepast wordt vastgelegd zodat de nabewerking dezelfde basis gebruikt.
Virtuele scène-versie|Welke versie van de virtuele omgeving draaide wordt genoteerd voor herhaalbaarheid van de scène.
MoCo-beweging bewaren|Bewegingen van een motion-control-robot worden als padbestand naast de opname opgeslagen.
Parallax-controle uitvoeren|Bij inname wordt gecontroleerd of de parallax tussen wand en camera klopt voor een geloofwaardig beeld.
Trackingmarkers herkennen|Markers op de wand worden herkend en aan de virtuele ruimte gekoppeld.
Multicam virtueel|Meerdere camera's in dezelfde virtuele set worden samen op tijdcode gesynchroniseerd opgeslagen.
NDI naar LED-server|De virtuele beelden die via NDI naar de LED-server gaan, worden apart bewaard als referentie.
Lichtopstelling importeren|De lichtopstelling uit de virtuele scène wordt ingelezen zodat het echte licht erop aansluit.
Reflectie vastleggen|Reflecties in de led-wand worden vastgelegd voor een geloofwaardige nabewerking.
Scène-overgang markeren|Overgangen tussen virtuele scènes worden gemarkeerd zodat de montage ze terugvindt.
EXR-uitslag bewaren|De EXR-uitslag van de virtuele omgeving wordt bij de opname opgeslagen voor de compositie.
Kleurprofiel wand|Het kleurprofiel van de led-wand wordt bewaard zodat de opname in de juiste kleurruimte blijft.
Setwissel voorbereiden|Een virtuele setwissel wordt vooraf als bestand klaargezet zodat op de dag zelf niets verloren gaat.
Live publiek in virtueel|Beelden voor het publiek op de wand worden als extra laag opgeslagen naast de eindopname.
Virtuele dagrapportage|Een kort rapport van de virtuele opnamedag wordt automatisch aan de bestanden toegevoegd.
"""),
    ("BX", "VFX- en trackinggegevens", """
Alembic-gegevens importeren|Bewegende modellen als Alembic-bestanden worden bij inname aan de clips gekoppeld voor het effectenwerk.
Camera-tracking exporteren|De tracking van de opname wordt als bestand uitgevoerd dat direct in de effectensoftware te gebruiken is.
Lens-vervorming toepassen|Het lensvervormingsprofiel wordt bij de opname gezocht en aan de clips gekoppeld voor onvervormd werk.
F-track punten bewaren|Gebruikte trackingpunten worden als F-track-bestand bewaard zodat de tracking herhaalbaar blijft.
Chroma-key voorbereiden|Opnames tegen groen of blauw worden gemarkeerd en met de key-informatie erbij opgeslagen.
Reference-plate koppelen|Een schone plaat zonder acteurs wordt aan de scène gekoppeld voor het uitsnijden.
HDRI-omgeving koppelen|Een HDRI-opname van de locatie wordt aan de clips gekoppeld voor correcte belichting in de compositie.
Kleurchecker fotograferen|Een kleurenkaart in beeld wordt herkend en gebruikt om de kleur in de compositie te ijken.
Trackingmarkers verwijderen|Gezette markers worden gelogd zodat ze in de compositie gericht verwijderd kunnen worden.
Multi-layer EXR|Opnames worden als meerlaags EXR uitgevoerd met aparte lagen voor kleur en diepte.
Dieptekaart bewaren|Een dieptekaart van de opname wordt bij het materiaal opgeslagen voor het scherptewerk.
Set-uitbreiding voorbereiden|Opnames van een groen scherm worden gemarkeerd zodat de set later uit te breiden is.
Roto-hulp leveren|Contouren van onderwerpen worden bij inname voorbereid als hulp voor het uitsnijden.
Tracking met voorloop|Trackinggegevens worden met een vast aantal frames voorloop en uitloop opgeslagen.
Koppeling naar trackingpunten|Verwijzingen naar de gebruikte trackingpunten in de scène worden als lijst bij de opname bewaard.
Stabiele referentie kiezen|Een stabiel kader uit de opname wordt als referentiepunt voor de tracking vastgelegd.
VFX-opnamebon per scène|Per scène wordt een bon met afspraken over de effecten aan de bestanden gekoppeld.
Nuke-script voorbereiden|Een eerste compositiescript wordt aan de opname gekoppeld als start voor het effectenwerk.
Layered tracking export|Tracking wordt per laag uitgevoerd zodat voorwerpen onafhankelijk van elkaar te bewegen zijn.
Chromakey-kwaliteit checken|De kwaliteit van de key wordt bij inname beoordeeld met een korte testuitslag.
"""),
    ("BY", "Animaties en motion graphics", """
Storyboard koppelen|De tekeningen van het storyboard worden aan de scènes gekoppeld zodat het verloop te volgen is.
Frame-reeksen importeren|Uitgerenderde beeldreeksen worden als doorlopende sequentie ingelezen en op de juiste tijd gezet.
OpenTimelineIO-tijdlijn importeren|Een tijdlijn wordt als OpenTimelineIO uitgewisseld zodat montage en animatie naadloos aansluiten.
Layer per personage|Elk geanimeerd personage krijgt een eigen laag zodat aanpassingen per figuur mogelijk blijven.
Kleurpalet per scène|Het kleurpalet van een animatie wordt per scène vastgelegd voor een consistent beeld.
Animatietiming exporteren|De timing van bewegingen wordt als bestand uitgevoerd voor gebruik in de montage.
Geluidsspoor lipsync|Het stemgeluid wordt aan de mondbeweging gekoppeld voor correcte lipsynchronisatie.
Vectorbron bewaren|Vectorbestanden van figuren worden naast de uitslag bewaard voor later aanpassen.
Sprite-volgorde beheren|De volgorde van beelden in een sprite wordt bij inname als een geheel herkend en bewaard.
Render-laag per pass|Renderlagen zoals schaduw en glans worden apart opgeslagen voor het samenstellen.
Loop-animatie markeren|Herhalende bewegingen worden als loop gemarkeerd zodat ze vloeiend doorlopen.
Ondertitel per frame|Tekst die per frame verschilt wordt aan de animatie gekoppeld voor een vaste weergave.
Asset-bibliotheek opbouwen|Veelgebruikte figuren en achtergronden komen in een herbruikbare bibliotheek.
Frame-snelheid bewaken|De framesnelheid van de animatie wordt bij inname bewaakt om horten te voorkomen.
Bewegingspad exporteren|De paden waarlangs figuren bewegen worden als bestand uitgevoerd voor latere aanpassing.
Kleurcorrectie per scène|Kleurcorrectie van de animatie wordt per scène toegepast voor een eenheid in beeld.
Overgang ontwerpen|Overgangen tussen scènes worden als eigen element voorbereid en apart bewaard.
Stijlreferentie koppelen|Een stijlreferentie uit eerdere films wordt aan het nieuwe project gekoppeld.
Versionering van renders|Elke renderversie wordt genummerd bewaard zodat oudere versies terug te kijken zijn.
Eindcontrole animatie|Vóór levering wordt de animatie op ontbrekende frames en haperingen gecontroleerd.
"""),
    ("BZ", "Mode en fashion", """
Lookbook per lijn|De beelden van een modelijn worden per look gegroepeerd bewaard voor het lookbook.
Catwalk volgorde|De volgorde van de catwalk wordt uit de looplijst gelezen en aan de clips gekoppeld.
Modellenkaart koppelen|De gegevens en foto's van modellen worden aan hun clips gekoppeld voor snelle herkenning.
Stof-close-ups bewaren|Detailopnames van stoffen worden apart bewaard voor gebruik in de verkoop.
Kleurprofiel kleding|Het exacte kleurprofiel van de kleding wordt vastgelegd zodat de kleur klopt in de uiting.
Seizoen- en collectienaam|Het seizoen en de collectienaam worden standaard in de metadata gezet voor doorzoekbaarheid.
Hair- en make-upnotities|Notities van haar en make-up worden per model bewaard voor continuiteit op de set.
Sfeer op de set|Achter-de-schermebeelden worden apart bewaard voor sociale media.
Maten en pasvorm|Notities over maten en pasvorm worden aan de kledingstukken gekoppeld.
Verticale mode-uitsnedes|Naast liggend beeld worden direct verticale uitsnedes voor sociale kanalen voorbereid.
Accessoire-lijst bijhouden|De gebruikte accessoires worden per look genoteerd en aan de beelden gekoppeld.
Locatie per look|Bij elke look wordt de opnamelocatie vastgelegd zodat terugzoeken mogelijk is.
Schoenen en tassen|Losse producten zoals schoenen en tassen krijgen eigen mappen voor de webshop.
Mode-campagneversies voorbereiden|Van een campagne worden meerdere lengtes en formaten voorbereid voor verschillende media.
Stylist-notities koppelen|Aanwijzingen van de stylist worden aan de betreffende clips gekoppeld.
Model-vrijgave bewaren|Getekende vrijgaves van modellen worden aan hun beelden gekoppeld.
Kleuridee per campagne|Het kleuridee van de campagne wordt als correctieprofiel in .cube bewaard.
Terugblik detailbeelden|Detailbeelden van naden en stiksels worden apart gehouden voor kwaliteitsuitingen.
Webwinkel selectie|De beelden die voor de webshop nodig zijn worden apart gemarkeerd.
Mode-overzicht per seizoen|Elk seizoen krijgt een eigen doorzoekbaar overzicht voor hergebruik in latere campagnes.
"""),
    ("CA", "Voedsel en horeca", """
Receptvideo per gerecht|Een kookopname wordt per gerecht gegroepeerd, van bereiding tot het moment van serveren.
Menu-fotografie per gang|Beelden van menugerechten worden per gang geordend voor de menukaart en de website.
Overhead kookhoek|De opname vanaf boven van een kooktafel wordt als aparte hoek bewaard naast het tafelbeeld.
Horeca-opening vastleggen|De beelden van een opening of proeverij worden per aanwezig gezelschap geordend.
Voedselkleur bewaken|Bij inname wordt de kleur van het eten gecontroleerd zodat het lekker blijft ogen.
Wijn-spijs koppelen|Beelden van gerechten worden aan de bijpassende wijnen gekoppeld voor de kaart.
Leverancier per gerecht|Per gerecht wordt de leverancier vastgelegd voor traceerbaarheid en promotie.
Smaaknotities bewaren|Korte notities over smaak en bereiding worden bij de beelden vastgelegd.
Bereidingstijd markeren|De duur van bereidingen wordt gemarkeerd zodat een vlot tempo in de montage ontstaat.
Portret van de kok|Beelden van de kok worden apart bewaard voor interviews en promotiemateriaal.
Snelkook-uitsnedes maken|Van langere kookvideo's worden korte uitsnedes voor sociale media voorbereid.
Seizoensproducten labelen|Beelden met seizoensproducten krijgen labels voor jaarlijks hergebruik.
Menueenheid per gang|Elke gang van een menu wordt als eigen geheel bewaard voor flexibele presentatie.
Tekstbord met prijskaart|Een prijskaart of bord in beeld wordt gelezen en aan het gerecht gekoppeld.
Keukenachtergrond bewaren|Sfeerbeelden van de keuken worden apart gehouden voor het verhaal achter het eten.
Dieet- en allergie|Aan een gerecht wordt genoteerd of het geschikt is bij bepaalde diëten of allergieën.
Proeverijvolgorde bewaken|De volgorde van een proeverij wordt uit de kaart gelezen en aan de beelden gekoppeld.
Horecacampagneversies maken|Van een horecacampagne worden meerdere lengtes voorbereid voor diverse kanalen.
Tafelopname vanaf statief|Vaste tafelopnames worden op tijdcode gesynchroniseerd met de losse camerabeelden.
Lunch- en dinerservice|Opnames van lunch en diner worden per service netjes gescheiden bewaard.
"""),
    ("CB", "Muziek en podium", """
Concert-meerkanaals opnemen|Meerdere microfoonsporen van een concert worden bij inname op tijdcode samengevoegd.
FOH-opname koppelen|De mengtafelopname wordt aan de camerabeelden gekoppeld voor een complete mix.
Setlist volgorde|De volgorde van nummers uit de setlist wordt aan de clips gekoppeld voor een vlot verloop.
Podium-camera-cues vastleggen|De regieaanwijzingen van het podium worden aan de tijdlijn van de opname gekoppeld.
Lichtshow-log bewaren|Het logbestand van de lichtshow wordt bewaard zodat de montage de juiste momenten kent.
Muzikant per nummer|Beelden worden per muzikant en per nummer gelabeld voor snelle selectie.
Luidruchtige zaal dempen|Het zaalgeluid wordt als los spoor bewaard zodat het naar wens te mengen is.
Songtekst ondertitelen|De songtekst wordt uitgeschreven en als ondertitel bij de opname bewaard.
Stemming en toonsoort|Per nummer worden stemming en toonsoort genoteerd voor de muzikale nabewerking.
Solopassages markeren|Solomomenten worden gemarkeerd voor gebruik in hoogtepuntenfilmpjes.
Onemanshow opnemen|Een optreden van één artiest wordt als geheel bewaard met een koppeling aan de setlist.
Festival-dagindeling bewaken|Opnames van een festival worden per dag en per podium gescheiden bewaard.
Akoestiek-notitie maken|Notities over de zaalakoestiek worden bij de opname bewaard voor de mix.
Lichtfragmenten labelen|Beelden met een opvallende lichtshow worden gelabeld voor promotiemateriaal.
Tempo en maat|De opname wordt op maat gemarkeerd zodat een ritmische montage mogelijk wordt.
Bandfoto en credits|Beelden van de band en de credits worden aan het project gekoppeld.
Repetitie-opnames bewaren|Opnames van repetities worden apart gehouden van de concertbeelden.
Merchandise selectie|Beelden die voor merchandise bruikbaar zijn worden apart gemarkeerd.
Songversies vergelijken|Meerdere uitvoeringen van hetzelfde nummer worden naast elkaar gelegd.
Concert nabewerking|Het volledige concert wordt met alle sporen aan de nabewerking overgedragen.
"""),
    ("CC", "Automotive en mobiliteit", """
Rijopname voertuig|Beelden vanuit en rond een voertuig worden per rit en per hoek opgeslagen.
Testbaan-gegevens koppelen|Beelden van een testbaan worden aan de gereden rondetijden gekoppeld.
Auto-close-ups groeperen|Detailopnames van een voertuig worden per onderdeel gegroepeerd voor promotie.
Lagestandaard-hoeken synchroniseren|Vaste lage camerastanden langs de baan worden op tijdcode gesynchroniseerd.
Drone-volgbeeld combineren|Het volgbeeld van een drone wordt met de vaste camera's op tijd gecombineerd.
Kleur per uitvoering|De kleur en het model van elk voertuig worden in de metadata vastgelegd.
Interieur-beelden bewaren|Beelden van het interieur worden apart gehouden van het exterieur op de set.
Motor- en uitlaatgeluid|Geluid van motor en uitlaat wordt als los spoor bewaard voor de mix.
Personenauto of zwaar|Aan de beelden wordt genoteerd om welk type voertuig het gaat.
Circuit-GPS-log koppelen|Het GPS-logboek van een ronde wordt aan de beelden gekoppeld voor snelheidsgrafieken.
Showroom-opname maken|Opnames in de showroom worden per model geordend voor de verkoop.
Bandenwissel vastleggen|Snel wisselwerk zoals bandenwissels wordt in slow motion voorbereid.
Motorrijder-hoofdbeeld bewaren|Beelden van een helmcamera worden apart bewaard en gestabiliseerd.
Weg-testritten groeperen|Beelden van proefritten op de weg worden per route gegroepeerd.
Autosporterijder labelen|Beelden worden per coureur gelabeld voor snelle selectie in de samenvatting.
Elektrisch rijden|Ritbeelden van een elektrisch voertuig worden met laadgegevens gekoppeld.
Beelden van een vrachtwagenvloot|Beelden van meerdere voertuigen van een vloot worden per kenteken gescheiden.
Klantpresentatie voorbereiden|Een selectie geschikte beelden wordt voor de klantpresentatie apart gezet.
Beurs-opstelling ordenen|Beelden van een autobeurs worden per stand en per merk geordend.
Mobiele testritten|Opnames van meerdaagse testritten worden per dag en etappe bewaard.
"""),
    ("CD", "Bouw en techniek", """
Overzicht van de bouwplaats|Beelden van een bouwplaats worden per locatie en per bouwfase geordend.
Tijdreeks voortgang|Opnames van dezelfde standplaats worden tot een voortgangsreeks gerangschikt.
Hijswerk vastleggen|Opnames van hijswerk met de kraan worden apart gehouden voor de veiligheidsregistratie.
Machinepark-labels koppelen|Elke machine krijgt een label zodat beelden aan het juiste materieel te koppelen zijn.
Montage-instructie opnemen|Beelden van een montage-instructie worden per stap gemarkeerd.
Veiligheidsrondgang vastleggen|Beelden van een veiligheidsronde worden met datum en locatie vastgelegd.
BIM-uitwisseling koppelen|Modellen worden via een BIM-uitwisselbestand aan de locatiebeelden gekoppeld.
As-built vastleggen|De eindtoestand van een bouwwerk wordt als as-built reeks bewaard.
Terrein-drone per vlucht|Dronebeelden van het terrein worden per meetvlucht en datum opgeslagen.
Technische keuring|Beelden van een keuring worden aan het keuringsrapport gekoppeld.
Leidingen in beeld|Ondergrondse leidingen worden voor het uitgraven gefotografeerd en aan de kaart gekoppeld.
Steigerstappen vastleggen|Fasen van de steigerbouw worden per verdieping vastgelegd voor het dossier.
Betonstort-log koppelen|Beelden van een betonstorting worden aan het stortlog gekoppeld.
Storing aan installatie|Beelden van een storing aan een installatie worden voor de monteur bewaard.
Kraanlogboek koppelen|Het logboek van de kraan wordt aan de opnames van die dag gekoppeld.
Oplevering-wandeling vastleggen|Beelden van de opleveringsronde worden per ruimte geordend en bewaard.
Meetgegevens koppelen|Meetgegevens van het terrein worden aan de locatieclips gekoppeld.
Fundering-fasen bewaren|Stappen van de fundering worden als reeks bewaard voor het dossier.
Infrastructuur-inspectie uitvoeren|Inspectiebeelden van bruggen en wegen worden per traject opgeslagen.
Bouwdossier opleveren|Het volledige beelddossier van een project wordt bij oplevering overgedragen.
"""),
    ("CE", "Zorg en medisch", """
NEN 7510-profiel per instelling|Leg per zorginstelling vast welke NEN 7510-maatregelen gelden bij media-inname en toon dit als controleerbaar profiel in de app.
DICOM-controle voor PACS|Controleer of beelden die naar het PACS gaan aan de DICOM-standaard voldoen voordat de camerakaart wordt gewist.
Patientgegevens maskeren|Vervang patientnamen en geboortedata in bestandsnamen door een pseudoniem voordat de media wordt gekopieerd.
AVG-grondslag per opname|Registreer bij elke opname welke AVG-grondslag geldt, zoals toestemming of de behandelingsovereenkomst.
Toestemmingsformulier koppelen|Koppel een gescand toestemmingsformulier als bijlage aan de map met operatiebeelden.
Bewaartermijn medische beelden|Stel per vakgebied de wettelijke bewaartermijn in en laat de app waarschuwen voordat die verstrijkt.
WGBO-dossier opbouwen|Bouw per patientdossier een vaste mappenstructuur op volgens de WGBO, met datum en behandelaar.
Encryptie van camerakaarten|Versleutel camerakaarten met patientgegevens direct na inname met AES-256.
Logboek voor dossierinzage|Leg vast wie beelden inkeek, wijzigde of verwijderde, zodat dossierinzage achteraf te reconstrueren is.
Verwerkersovereenkomst checken|Controleer of de opdrachtgever een verwerkersovereenkomst heeft voordat media wordt geupload.
Endoscopie-opname sorteren|Sorteer endoscopiebeelden op patientnummer en onderzoekdatum voor overdracht aan de afdeling.
Echografie-export naar poli|Exporteer echografieopnames naar de polimap met een vast tijdstempel en een apparaat-ID.
Rontgenarchief leveren|Lever rontgenopnames aan in een DICOM-map met compleet patientnummer en onderzoekcode.
Advies van de FG|Laat de functionaris gegevensbescherming een inname vooraf beoordelen wanneer patientgegevens op een gedeelde kaart staan.
Anonimiseren voor onderwijs|Anonimiseer patientbeelden voor onderwijs met zwarte balken over herkenbare kenmerken.
Kaart wisselen tussen afdelingen|Wissel een camerakaart veilig tussen afdelingen zonder gegevens van de vorige patient te laten staan.
Patient-ID als mappensleutel|Gebruik het patient-ID in plaats van de naam als unieke mapnaam om verwisseling van dossiers te voorkomen.
Mobiele triage-opname|Verwerk opnames van een mobiele triagepost met tijdzone en locatie in het manifest.
Auditspoor voor de IGJ|Lever een auditspoor dat een inspectie van de IGJ over beeldopslag kan doorstaan.
Noodmodus zonder netwerk|Blijf beelden innemen bij netwerkstoring en synchroniseer de hashcontrole zodra de verbinding terug is.
"""),
    ("CF", "Wetenschap en onderzoek", """
Onderzoeksdata volgens FAIR|Sla ruwe meetdata op volgens de FAIR-principes met beschrijvende metadata en een persistente identifier.
Labjournaal met tijdstempel|Koppel elke inname aan een labjournaalregel met tijdstempel, onderzoeker en gebruikte apparatuur.
Metingen van sensoren|Neem meetreeksen van sensoren in bulk op en controleer de bestandshash per reeks.
Proefdierverslag vastleggen|Leg beeldmateriaal van dierproeven vast met vergunningnummer en dagboeknummer.
Data scheiden per onderzoeksvraag|Scheid data per onderzoeksvraag in eigen mappen zodat latere analyse niet vermengd raakt.
Metadata volgens Dublin Core|Vul bij elke dataset Dublin Core-velden in voor titel, maker, datum en rechten.
Embargo op datasets|Markeer datasets met een embargo tot de publicatiedatum en blokkeer vervroegde inzage.
Herhaalbaarheid waarborgen|Bewaar ook mislukte runs, zodat resultaten reproduceerbaar blijven voor collega-onderzoekers.
Grootbeeldmicroscopie inladen|Laad stapelbeelden van microscopen met correcte schaal en pixelgrootte in het archief.
Cryo-EM-reeksen ordenen|Orden cryo-EM-reeksen per tilt-serie en per apparaat voor latere reconstructie.
Seismische ruwe data|Neem continue seismische stromen op met een vast monsternametempo en kanaalnummer.
Veldnotities scannen|Scan papieren veldnotities en koppel ze aan de bijbehorende meetcampagne.
Data-akkoord per consortium|Leg vast welke licenties en datadeelafspraken gelden binnen een onderzoeksconsortium.
Pseudonimisering proefpersonen|Vervang namen van proefpersonen door codes en bewaar de sleutellijst strikt gescheiden.
Dossier van de METC|Zorg dat het dossier van de medisch-ethische toetsingscommissie compleet met de data wordt opgeslagen.
Ruw en afgeleid scheiden|Houd ruwe data en bewerkte data in aparte, onveranderlijke mappen.
Apparatuur uitwisselen|Wissel opslagmedia tussen laboratoria uit met een overdrachtsformulier en een hashcontrole.
Bewijs voor subsidieronde|Bewaar bewijsstukken per subsidieronde om verantwoording aan de financier te kunnen voeren.
Open access kopie|Maak na publicatie een open access kopie los van de vertrouwelijke ruwe data.
Versiebeheer van datasets|Voorzie elke datasetversie van een nummer en een changelog voor latere referentie.
"""),
    ("CG", "Overheid en openbare orde", """
Woo-verzoek voorbereiden|Zoek en lever documenten voor een Woo-verzoek met een dekkingsrapport van wat is vrijgegeven.
Selectielijst Archiefwet|Pas de selectielijst van de Archiefwet toe en markeer wat vernietigd of bewaard wordt.
Burgerservicenummer verbergen|Verberg burgerservicenummers in bestandsnamen en metadata voordat media wordt gedeeld.
Handhavingsfoto's opslaan|Bewaar handhavingsfoto's met locatie, datum en dienstnummer in een vastgestelde structuur.
Gemeentelijke bouwdossiers|Digitaliseer bouwdossiers per perceel en koppel ze aan het zaaksysteem.
Raadsstukken publiceren|Bereid raadsstukken voor met vaste naamgeving voordat ze naar het publicatieportaal gaan.
Dossier omgevingsvergunning|Bouw een dossier rond een omgevingsvergunning met alle bijlagen op de juiste plek.
Bodycam buitendienst|Deponeer bodycambeelden van de buitendienst met tijdstempel en een keten van bewaring.
Verkiezingsproces vastleggen|Leg het proces rond verkiezingen vast met telformulieren en verzegelde uitslagen.
Reconstructie van incidenten|Reconstrueer een incident uit losse camerabeelden en leg de tijdlijn vast.
Koepeloverleg documenteren|Documenteer bestuurlijk overleg met agenda, deelnemers en een besluitenlijst.
Subsidieaanvraag bewaren|Bewaar ingediende subsidieaanvragen met bijlagen voor latere controle.
Bijlagen met persoonsgegevens|Markeer bijlagen met persoonsgegevens zodat ze niet onbedoeld openbaar worden.
Leges en bewijsstukken|Koppel legesbewijzen aan het vergunningdossier voor een sluitende administratie.
Dienstorder vastleggen|Leg dienstorders en briefingdocumenten vast volgens de interne informatiehuishouding.
Openbaarheidstoets uitvoeren|Voer een openbaarheidstoets uit en leg per document de weigeringsgrond vast.
Melding via vertrouwelijk kanaal|Bewaar klokkenluidersmeldingen via een vertrouwelijk kanaal met versleuteling en beperkte toegang.
Bestemmingsplan met bijlagen|Voeg kaarten en bijlagen bij een bestemmingsplan samen tot een compleet dossier.
Notulen en besluitenlijst|Splits notulen en besluitenlijst en voorzie ze van vergadernummer en datum.
Overdracht aan archiefbewaarplaats|Draag dossiers volgens een specificatie over aan de archiefbewaarplaats.
"""),
    ("CH", "Juridisch en bewijsmateriaal", """
Keten van bewaring|Registreer elke overdracht van bewijs met tijdstip, naam en handtekening in een keten van bewaring.
Hash als bewijswaarde|Leg de SHA-256-hash van elk bewijsstuk vast zodat latere wijziging aantoonbaar is.
Forensische bitcopy|Maak een bit-exacte kopie van een drager en werk alleen op de kopie, niet op het origineel.
Processtukken ordenen|Orden processtukken per zaaknummer en rol met een inhoudsopgave voor de rechtbank.
Getuigenverklaring koppelen|Koppel audio en video van verhoren aan de bijbehorende getuigenverklaring.
E-mails als bewijs|Exporteer e-mails met behoud van headers, bijlagen en tijdstempel voor bewijsdoeleinden.
Chatgesprekken exporteren|Verzamel chatgesprekken met broninformatie zodat de authenticiteit te controleren is.
Camerabeeld beveiligen|Beveilig het originele camerabeeld tegen overschrijven en bewaar alleen gecontroleerde kopieen.
Deskundigenrapport opnemen|Neem rapporten van deskundigen op met versienummer en ondertekeningsdatum.
Griffierecht bewaren|Bewaar betalingsbewijzen van griffierecht als onderdeel van het zaakdossier.
Bewaarplicht per zaaktype|Pas de bewaartermijn per zaaktype toe en voorkom te vroeg vernietigen van stukken.
Conflictcheck vastleggen|Leg vast welke partijen en belangen zijn gecontroleerd voordat een zaak wordt aangenomen.
Notarieel protocol|Voer het protocol van een notaris volgens een vaste structuur aan met aktenummer.
Bewijsmiddelen scheiden|Scheid vertrouwelijke en openbare bewijsstukken zodat geheimhouding blijft gewaarborgd.
Tijdlijn van de zaak|Bouw een tijdlijn van de zaak uit berichten, beelden en logboeken.
Executoriale verkoop|Leg bescheiden rond een executoriale verkoop vast met veilingstukken en notulen.
Dossier per getuige|Bundel per getuige een dossier met verklaring, identificatie en gemaakte afspraken.
Verzegeld materiaal bewaren|Bewaar verzegeld materiaal op een afgesloten locatie met een logboek van openen en sluiten.
Roljournaal bijhouden|Houd een roljournaal bij van alle zittingen en proceshandelingen per zaak.
Levering aan de rechtbank|Lever digitale stukken aan volgens het beveiligde kanaal van de rechtbank.
"""),
    ("CI", "Verzekering en schade", """
Eerste schademelding|Leg de eerste schademelding vast met datum, tijd en de woorden van de melder.
Schadevaststelling met foto's|Neem schadefoto's met meetlat en een overzichtsfoto op in een vaste volgorde.
Polisnummer koppelen|Koppel alle schademedia aan het polisnummer en het schadenummer.
Expertiseverslag met foto|Voeg foto's bij het expertiseverslag en voorzie ze van de opnamelocatie.
Aangifte van politie|Bewaar de aangifte van de politie samen met de schadeopname.
Storm- en hagelschade|Registreer storm- en hagelschade met tijdstip om dekking te kunnen beoordelen.
Brandschade inventariseren|Inventariseer verbrande en beschadigde goederen met foto en omschrijving per post.
Waterschade traceren|Traceer de bron van waterschade met beelden van leidingen en vochtmeters.
Inboedel vastleggen|Leg de inboedel vast met serienummers voor een nauwkeurige waardebepaling.
Aansprakelijkheid bij auto|Documenteer voertuigschade met kenteken, chassisnummer en schadebeeld.
Letselschadedossier opbouwen|Bouw een letselschadedossier op met medische stukken en een tijdlijn van het ongeval.
Fraudeonderzoek met media|Verzamel media voor een fraudeonderzoek met behoud van metadata en herkomst.
Herstelkosten onderbouwen|Onderbouw herstelkosten met facturen, foto's en een vergelijking van offertes.
Oorzaak en gevolg|Beschrijf oorzaak en gevolg van de schade zodat het verband aantoonbaar is.
Verzekerde waarde bepalen|Bepaal de verzekerde waarde met een dagwaarde- of vervangingswaarde-opname.
Verhaal op de tegenpartij|Verzamel bewijs voor verhaal op de tegenpartij met alle bijbehorende stukken.
Bezoek van de expert|Leg het bezoek van de expert vast met tijdstempel en de genomen foto's.
Bewijs van noodreparatie|Bewaar bewijs van noodreparaties die zijn uitgevoerd om verdere schade te beperken.
Digitale schade vaststellen|Stel digitale schade vast met logs en bewijs van ongeoorloofde toegang.
Polisvoorwaarden toetsen|Toets de schade aan de polisvoorwaarden en leg de dekking per post vast.
"""),
    ("CJ", "Agrarisch en natuur", """
RTK-metingen vastleggen|Neem RTK-gps-metingen op met een vaste correctiedienst voor perceelsgrenzen en bodemmonsters.
Perceelskaart bijwerken|Werk de perceelskaart bij met nieuwe grenzen en koppel metingen aan het perceel-ID.
Gewasmonitoring met drone|Verwerk dronebeelden tot een gewasindex en koppel ze aan perceel en datum.
Bodemmonsters ordenen|Orden bodemmonsters per perceel en diepte met monsternummer en analyse-uitslag.
Mestboekhouding onderbouwen|Onderbouw de mestboekhouding met bewijs van aanvoer, afvoer en opslag.
Foto's van dieren registreren|Koppel foto's van dieren aan hun registratie in het systeem van de veehouderij.
Geo-informatie agrarisch|Sla geo-informatie op in gestandaardiseerde lagen met het juiste coordinaatstelsel.
Monitoring van natuur|Leg natuurmonitoring vast met telpunten, soorten en waarnemingsdatum.
Waargenomen soorten|Leg vast welke soorten op een locatie zijn waargenomen met tijd en plaats.
Kavelruil documenteren|Documenteer een kavelruil met oude en nieuwe grenzen en de betrokken partijen.
Bewijs van beregening|Bewaar bewijs van beregening met tijdstip en waterbron als onderdeel van de administratie.
Voedselveiligheid in de keten|Leg de voedselveiligheid vast met partijnummers van zaad tot oogst.
Beelden van wildcamera's|Verwerk beelden van wildcamera's met datum en locatie voor onderzoek en beheer.
Analyse van grondmonsters|Koppel analyse-uitslagen van grondmonsters aan de juiste bemonsteringsronde.
Plattelandsontwikkeling bewijs|Bewaar bewijs voor plattelandsontwikkeling dat aansluit op de ingediende aanvraag.
Aanvoer en afvoer gewas|Leg aanvoer en afvoer van gewassen vast met weegbonnen en vervoersbewijzen.
Erfbeplanting vastleggen|Documenteer erfbeplanting en landschapselementen met opname en locatie.
Weidegang registreren|Registreer weidegang en beweiding met tijdstip per perceel en diergroep.
Metingen rond de stal|Leg metingen rondom de stal vast om aan de milieueisen te voldoen.
Oogstverzekering onderbouwen|Onderbouw een oogstverzekeringsclaim met beelden van de schade per perceel.
"""),
    ("CK", "Toerisme en recreatie", """
Evenementen vastleggen|Leg een evenement vast met plattegrond, podia en tijdstippen in een vaste structuur.
Toeristische route maken|Maak een bewegwijzerde route met gps-tracks en rustpunten als kaartlaag.
Sfeerbeelden van camping|Koppel sfeerbeelden van een camping aan het seizoen en de accommodatie.
Attractiebeelden ordenen|Orden beelden van een attractie per dag en drukte om bezoekersstromen te analyseren.
Recreatiegebied in kaart|Breng een recreatiegebied in kaart met paden, voorzieningen en parkeerplaatsen.
Fietsknooppunten opnemen|Neem fietsknooppunten op met nummer en ligging voor de opbouw van routes.
Vaarroutes en aanlegplaatsen|Leg vaarroutes en aanlegplaatsen vast met dieptes en openingstijden.
Folders digitaliseren|Digitaliseer toeristische folders en koppel ze aan locatie en seizoen.
Bezoekersfoto's verzamelen|Verzamel bezoekersfoto's met toestemming en koppel ze aan de juiste locatie.
Evenementenkalender vullen|Vul een evenementenkalender met datum, locatie en verwachte bezoekers.
Ticketcontrole bij evenement|Onderbouw ticketcontrole bij een evenement met scanners en vaste tijdstippen.
Analyse van bezoekersstromen|Analyseer bezoekersstromen met telgegevens en camerabeelden per uur.
Plattegrond van recreatiepark|Werk een plattegrond van een recreatiepark bij met nieuwe attracties en voorzieningen.
Opening en sluiting seizoen|Leg de opening en sluiting van een seizoen vast met beelden en datum.
Online reviews beheren|Beheer online reviews met bewijs van de geboden oplossing per klacht.
Groepsreservering vastleggen|Leg groepsreserveringen vast met het deelnemersaantal en de wensen.
Parkeerterrein beheren|Beheer een parkeerterrein met telgegevens en de drukte op piekmomenten.
Natuurcamping combineren|Combineer natuurbeleving en kamperen met een opname van plekken en voorzieningen.
Materiaal voor ambassadeurs|Lever fotomateriaal aan toeristische ambassadeurs met vastgelegde gebruiksrechten.
Toeristenbelasting onderbouwen|Onderbouw de toeristenbelasting met verblijfsgegevens en overnachtingen.
"""),
    ("CL", "Kunst en erfgoed", """
Collectieregistratie bijhouden|Registreer de collectie met inventarisnummer, herkomst en een conditierapport.
Restauratie vastleggen|Leg een restauratie vast met voor- en nabeelden en de gebruikte materialen.
Bruikleen administreren|Administreer bruiklenen met een bruikleenovereenkomst en de transportconditie.
Herkomst van een werk|Documenteer de herkomst en eigendomshistorie van een kunstwerk.
Opname in het depot|Leg de toestand in het depot vast met klimaatgegevens en standplaats.
Depot digitaal in kaart|Digitaliseer het depot met een plattegrond en standplaats per object.
3D-scan van een object|Maak een 3D-scan van een erfgoedobject voor restauratie en onderzoek.
Monumentaal pand inmeten|Meet een monumentaal pand in met een puntenwolk en bouwtekeningen.
Wandschilderingen vastleggen|Leg wandschilderingen vast met een hoge resolutie en een kleurmeting.
Museale presentatie bouwen|Bouw een presentatie op met zaalteksten en bijbehorende objectnummers.
Verplaatsing van objecten|Registreer verplaatsingen van objecten tussen zalen, depots en bruikleengevers.
Publiek domein bepalen|Bepaal of een werk in het publieke domein valt voordat het wordt gepubliceerd.
Auteursrecht van erfgoed|Leg vast wie de auteursrechten heeft van gedigitaliseerd erfgoed.
Beeldbank voor erfgoed|Bouw een beeldbank met doorzoekbare metadata en gebruiksrechten per beeld.
Archeologische vondst|Documenteer een archeologische vondst met vondstnummer en context.
Conservering van vondsten|Leg de conserveringsbehoefte van een bodemvondst vast met foto en omschrijving.
Glas-in-lood digitaliseren|Digitaliseer glas-in-lood met een hoge resolutie en een loodlijnkaart.
Historische instrumenten|Neem historische instrumenten op met geluid, beeld en een beschrijving van de staat.
Historische luchtfoto's|Verwerk historische luchtfoto's met datum en de locatie die erop te zien is.
Erfgoed voor het onderwijs|Maak een educatieve set van erfgoedbeelden met toelichting voor scholen.
"""),
    ("CM", "Beveiliging en toezicht", """
Grondslag cameratoezicht|Leg de grondslag van cameratoezicht vast en beperk de opslag tot de toegestane termijn.
Draagbare camera bij toezicht|Bewaar beelden van een draagbare camera met tijdstempel en een keten van bewaring.
Winkelbeelden bij diefstal|Verzamel winkelbeelden van een diefstal met tijdcode en kassabon voor de aangifte.
Toegangslog koppelen|Koppel camerabeelden aan het toegangslog om te zien wie wanneer binnenkwam.
Incidentmelding bij toezicht|Leg een incident vast met tijd, plaats, betrokken personen en de gevolgde procedure.
Beveiliging van een evenement|Bereid de beveiliging van een evenement voor met plattegrond en postenoverzicht.
Haventoezicht monitoren|Monitor de haven met camera's en registreer scheepsbewegingen en kades.
Beveiliging op het station|Ondersteun treinbeveiliging met camerabeelden per station en perron.
Winkelcamera's beheren|Beheer winkelcamera's met een zichtbare melding en een korte bewaartermijn.
Nachtcontrole vastleggen|Leg nachtcontroles vast met camerabeelden en een logboek per ronde.
Verkeerstoezicht verwerken|Verwerk beelden van verkeerstoezicht met kentekens en het tijdstip.
Handhaving van parkeren|Onderbouw een parkeerboete met een foto en het tijdstip van de overtreding.
Opvolging van een alarm|Leg de opvolging van een alarm vast met de melding en de reactie ter plaatse.
Ongeval op priveterrein|Documenteer een ongeval op priveterrein met beelden en getuigenverslagen.
Sleutelregister bijhouden|Leg vast wie toegang had tot een beveiligd object via het sleutelregister.
Beveiligde transporten|Registreer beveiligde transporten met route, tijdstip en overdrachtsmomenten.
Dronevlucht vastleggen|Leg een dronevlucht vast met vluchtplan, tijdstip en het vlieggebied.
Bewijs van een cyberincident|Bewaar bewijs van een cyberincident met logs en de vastgelegde netwerkstroom.
Toezicht openbare ruimte|Leg toezicht in de openbare ruimte vast met posten, tijden en bijzonderheden.
Beveiligingsaudit opstellen|Stel een beveiligingsaudit op met bevindingen, foto's en hersteltermijnen.
"""),
    ("CN", "Luchtvaart en spoor", """
Onderhoud aan een vliegtuig|Leg onderhoud aan een vliegtuig vast met de werkorder, het tijdstip en de uitgevoerde handeling.
Onderdelen met serienummer|Koppel onderdelen met serienummer aan het onderhoudsdossier van het toestel.
Vluchtvoorbereiding documenteren|Documenteer de vluchtvoorbereiding met weerbericht, belading en brandstof.
Opname uit de cockpit|Ondersteun onderzoek naar incidenten met opnamen uit de cockpit en radiocommunicatie.
Schade aan een toestel|Leg schade aan een toestel vast met foto's en een technisch rapport.
Inspectie van de spoorbaan|Leg een spoorbaaninspectie vast met kilometerpaal, datum en geconstateerde afwijking.
Onderhoud aan wissels|Documenteer onderhoud aan wissels met locatie, tijdstip en meetwaarden.
Reconstructie van treinincident|Reconstrueer een treinincident uit sein-, camera- en ritregistratiegegevens.
Rangeerbewegingen vastleggen|Leg rangeerbewegingen vast met tijdstip en de betrokken sporen.
Onderhoud spoorvoertuig|Documenteer periodiek onderhoud van spoorvoertuigen met kilometerstand en keuring.
Veiligheid op het emplacement|Leg veiligheidsrondes op een emplacement vast met tijdstip en geconstateerde punten.
Luchtvaartvergunning bewaren|Bewaar de vergunning en bijbehorende eisen samen met de operationele documenten.
Seinstoring registreren|Registreer een seinstoring met tijd, plaats en het effect op de treindienst.
Onbemand luchtvaartuig|Leg gegevens van onbemande luchtvaartuigen vast met vluchtplan en operator.
Luchtverkeersleiding ondersteunen|Ondersteun de luchtverkeersleiding met vluchtgegevens en tijdstippen.
Incident op overweg|Leg een incident bij een spoorwegovergang vast met camera en tijdstip.
Wielstel en remmen|Documenteer metingen aan wielstellen en remmen bij een periodieke keuring.
Waarneming van drones|Leg waarnemingen van drones vast met positie, tijd en eventueel beeld.
Cabinebeelden bewaren|Bewaar cabinebeelden met de geldende bewaartermijn en een toegangsbeperking.
Luchthaventerrein beheren|Hou het luchthaventerrein bij met camera's, voertuigbewegingen en tijdstippen.
"""),
    ("CO", "Maritiem en offshore", """
Offshore veiligheidsinductie|Voor elke opname op een platform of schip volgt de crew eerst een verplichte offshore-inductie met reddingsmiddelen, helikopterveiligheid en noodprocedures.
BOSIET offshore certificaat|Basic Offshore Safety Induction and Emergency Training is verplicht voor offshore-werk; de app bewaart de geldigheidsdatum per crewlid.
HUET helikoptertraining|Helicopter Underwater Escape Training is nodig voor wie per helikopter naar een platform vliegt, dus registreer de herhalingsdatum.
Zeemansboekje controleren|Voor werk op schepen wordt het monsterboekje of zeemansboekje gecontroleerd en wordt de opname vastgelegd in het scheepsjournaal.
Havenpas en toegang|Voor havengebieden zoals Rotterdam en Antwerpen is een havenpas of toegangsbewijs nodig, aangevraagd via de terminalexploitant.
ISPS toegangscontrole|International Ship and Port Facility Security vereist aanmelding vooraf en een geldige legitimatie bij de poort van de terminal.
Maritiem weerbericht|Bij offshore-opnames worden het weerbericht en de golfhoogte gevolgd; bij windkracht boven de grens gaat de opname niet door.
Weersvenster bewaken|Het weersvenster bepaalt het tijdstip van laden en lossen op zee; de planning schuift mee met de verwachting van het KNMI of een scheepsmeteoroloog.
Rollen op een schip|Bij pitch en rollen op een schip wordt apparatuur vastgezet en blijft materiaal in waterdichte kisten bewaard tegen zout en vocht.
Bescherming tegen zoutwater|Zout water en zoute lucht tasten lenzen en contacten aan, dus gebruik afsluitbare hoezen en spoel kabels achteraf schoon.
Windmolenpark op zee|Voor opnames bij een offshore windpark wordt samengewerkt met de scheepseigenaar en de turbinefabrikant voor een veiligheidsbriefing.
Hoogtewerk op platform|Op kraanplatforms en masten geldt een valbeveiliging met harnas en dubbele veiligheidslijn; de app noteert de inspectiedatum van het materiaal.
Pijpleidinginspectie opnemen|Bij inspecties van pijpleidingen worden onderwaterdrones ingezet; de beeldbestanden krijgen een locatie- en tijdstempel mee.
Onderwaterdrones inzetten|Voor ROV-opnames onder water worden de ruwe beelden direct gekopieerd voordat de drone wordt geborgen en schoongemaakt.
Marifoon en communicatie|Aan boord wordt gewerkt met marifoonkanalen en een noodprotocol; de crew stemt de communicatie af met de kapitein.
Schip als werklocatie|Op een schip worden opnames ingepland rond de wachtindeling van de bemanning zodat draaien de rusttijd niet verstoort.
Bemanningsverblijf regelen|Voor meerdaagse opnames wordt het verblijf aan boord geregeld met de reder; de app legt hutindeling en maaltijden vast.
LNG terminal veiligheid|Bij een LNG-terminal gelden strikte zones en gasdetectie; camera's en lampen moeten explosieveilig of vonkvrij zijn.
Explosieveilig materieel|In explosieve zones wordt alleen intrinsiek veilig materieel gebruikt dat een Ex-keurmerk heeft en periodiek wordt gekeurd.
Offshore medische keuring|De offshore medische keuring is verplicht voor platformwerk en moet binnen de geldigheidstermijn blijven tijdens de opnameperiode.
"""),
    ("CP", "Energie en industrie", """
Hoogspanningsstation opnemen|Bij opnames in een hoogspanningsstation wordt een schakelverbod aangevraagd en blijft de crew buiten de elektrische velden.
Windturbine beklimmen|Voor een beklimming van een windturbine zijn een klimcertificaat en een veiligheidsharnas vereist; de opname wordt vooraf met de operator afgestemd.
Zonnepark inspectie|In een zonnepark worden opnames gepland buiten de piekuren om de panelen en de omvormers in bedrijf te laten blijven.
Biomassacentrale bezoeken|Bij een biomassacentrale wordt rekening gehouden met stof en geur; beschermende kleding en mondmaskers zijn verplicht.
Kerncentrale bezoek|Voor een bezoek aan een kerncentrale geldt een screening vooraf, een stralingsdosismeter en strikte begeleiding door de operator.
Stralingsdosimeter dragen|In stralingszones draagt ieder crewlid een dosismeter; de app registreert de begin- en eindstand van de stralingsdosis.
Explosieveilige zone|In ATEX-zones wordt alleen goedgekeurd materieel gebruikt en laat de crew de vonkvrije zone niet zonder vergunning verlaten.
Gasdetectie op locatie|Voor de ingang van een installatie worden persoonlijke gasdetectoren uitgedeeld; de app noteert serienummer en alarmgrenzen.
Hogedruk stoomleiding|Rond hogedruk stoomleidingen wordt een veiligheidsafstand aangehouden en draagt de crew gehoorbescherming en warmtewerende kleding.
Raffinaderij terrein|Op een raffinaderijterrein is een terreinpas en een veiligheidsinstructie verplicht; filmen gebeurt alleen met toestemming van de veiligheidsdienst.
Fabriekshal veiligheid|In een productiehal worden looproutes en gevaarzones gerespecteerd; statieven en kabels worden gemarkeerd tegen struikelen.
Machineveiligheid op set|Bij draaiende machines wordt de noodstop getest en blijft de camera buiten de bewegende delen; de productieleider geeft de aftelbevestiging.
Werkvergunning petrochemie|Voor werk in een petrochemische fabriek is een werkvergunning nodig; de app houdt de geldigheid en de ondertekening per dag bij.
Werkvergunning bijhouden|Per werkzaamheid wordt een werkvergunning aangevraagd en geregistreerd met tijdvak, locatie en verantwoordelijke uitvoerder.
VCA certificaat crew|Bij industriele opdrachten beschikt de crew over een geldig VCA-basis of VCA-VOL certificaat; de app bewaart de bewijzen.
Sloopwerk begeleiden|Bij sloopwerkzaamheden draagt de crew stofmasker, veiligheidsbril en helm en blijft op veilige afstand van het vallende materiaal.
Gereedschap keuren|Elektrisch gereedschap wordt voor gebruik visueel gekeurd op beschadiging; afgekeurd materieel gaat direct uit de gereedschapskist.
Veldteam briefing|Bij aanvang van een industriele opname volgt een toolboxmeeting met de laatste gevaren en de gemaakte afspraken over de dagindeling.
Energiecentrale logboek|In een energiecentrale wordt de opname vastgelegd in het bezoekers- en storingslogboek met tijdstip en reden van het verblijf.
Arbocatalogus industrie|De afspraken uit de arbocatalogus voor de sector worden nageleefd en de app koppelt de opname aan de juiste risicocategorie.
"""),
    ("CQ", "Vaste crews en freelancers", """
Vaste crew samenstellen|Voor elke opname wordt een vaste kern van regisseur, geluid en data gekozen zodat de werkwijze en de overdracht herkenbaar blijven.
Freelance inhuur|Freelancers worden per dagdeel of per dag ingehuurd met een overeenkomst van opdracht en een vooraf afgesproken dagtarief.
Modelovereenkomst gebruiken|Met freelancers wordt gewerkt volgens een modelovereenkomst van de Belastingdienst om schijnzelfstandigheid te voorkomen.
Wet DBA naleven|Opdrachten worden getoetst aan de Wet DBA; de app bewaart de opdrachtbevestiging en de afspraken over gezag en verantwoordelijkheid.
Crewagenda delen|De opnameplanning staat in een gedeelde agenda zodat vaste crew en freelancers hun beschikbaarheid direct kunnen bijwerken.
Back-up crew|Voor elke functie wordt een reserve ingepland die bij ziekte of vertraging binnen de afgesproken tijd kan instappen.
Onboarding nieuwe crew|Nieuwe crewleden krijgen een korte onboarding met de werkinstructies, de mappenstructuur en de veiligheidsafspraken van de app.
Dagrapport per crewlid|Elk crewlid vult na de dag een kort dagrapport in met gewerkte uren, materiaalgebruik en bijzonderheden voor de facturatie.
Urenregistratie crew|Gewerkte uren worden per dag geregistreerd en gecontroleerd tegen de opdrachtbevestiging voordat de factuur wordt opgemaakt.
Overwerktarief afspreken|Werk buiten de afgesproken venstertijden wordt als overwerk gefactureerd tegen het vooraf vastgelegde tarief.
Stille uren declareren|Stille uren, zoals wachten op een vergunning of op weer, worden apart geregistreerd en volgens contract doorbelast of gecrediteerd.
Reiskosten vergoeden|Reis- en verblijfkosten van freelancers worden volgens de afspraak vergoed met bonnen of een vast bedrag per kilometer.
Kilometervergoeding zakelijk|Voor zakelijke ritten geldt de wettelijke kilometervergoeding; de app berekent het bedrag op basis van de gereden afstand.
Crewbriefing vooraf|Voor de opname krijgt de crew een briefing met locatie, contactpersonen, kledingvoorschriften en de verwachte opnametijden.
Vaste contactpersoon|Per productie wordt een vaste productieleider aangewezen die vragen van de crew en de klant opvangt en doorgeeft.
Kennisoverdracht crew|Na een grote klus wordt de opgedane kennis in een korte sessie gedeeld zodat de hele crew dezelfde werkwijze volgt.
Freelance evaluatie|Na elke opdracht vult de productieleider een korte beoordeling in over vakmanschap, samenwerking en naleving van afspraken.
Vaste leveranciers|Voor geluid, licht en data wordt gewerkt met een vaste lijst van leveranciers die de app en de beveiligingsafspraken kennen.
Onderaanneming regelen|Bij onderaanneming wordt een aparte overeenkomst opgesteld met afspraken over aansprakelijkheid, verzekering en vertrouwelijkheid.
Crewverzekering controleren|De aansprakelijkheids- en ongevallenverzekering van vaste crew en freelancers wordt per opdracht gecontroleerd voor de start.
"""),
    ("CR", "Projectadministratie en facturatie", """
Projectnummer aanmaken|Elke opdracht krijgt een uniek projectnummer dat de opname, de back-up en de factuur aan elkaar koppelt.
Factuurnummer reeks|Factuurnummers worden doorlopend en zonder gaten toegekend volgens de eisen van de Belastingdienst.
BTW tarief bepalen|Per opdracht wordt het juiste BTW-tarief bepaald; voor de meeste mediawerkzaamheden geldt het algemene tarief van 21 procent.
BTW verleggen klant|Bij werk voor een buitenlandse zakelijke klant wordt de BTW verlegd naar de afnemer met vermelding van het btw-identificatienummer.
Factuur opstellen|De factuur bevat de volledige gegevens van opdrachtgever en opdrachtnemer, het projectnummer, de omschrijving en de vervaldatum.
Betalingstermijn afspreken|Voor grote producties wordt een betalingstermijn en een aanbetalingsschema in de opdrachtbevestiging vastgelegd.
Aanbetaling factureren|Bij meerdaagse opdrachten wordt een aanbetaling gefactureerd die bij de eindfactuur weer wordt verrekend.
Meerwerk doorbelasten|Meerwerk, zoals extra opname-uren of een extra back-updoel, wordt na goedkeuring van de klant apart gefactureerd.
Nacalculatie opdracht|Na afloop worden de gemaakte uren en kosten tegen de begroting gelegd en worden de verschillen met de klant besproken.
Urenregistratie in app|De urenregistratie van de crew wordt automatisch aan het project gekoppeld zodat de facturatie geen losse briefjes nodig heeft.
Kostenplaats per locatie|Kosten worden per locatie of per productiedag geboekt zodat de marge per onderdeel zichtbaar wordt.
Debiteurenbeheer voeren|Openstaande facturen worden wekelijks beoordeeld en na de vervaldatum volgt een herinnering of een aanmaning.
Creditfactuur opstellen|Bij een correctie wordt een creditfactuur met verwijzing naar het originele factuurnummer opgesteld en toegelicht.
Budgethouder aanwijzen|Per project wordt een budgethouder aangewezen die uitgaven boven het afgesproken bedrag moet goedkeuren.
Inkoopfacturen matchen|Inkoopfacturen worden gekoppeld aan het project en de opdrachtbevestiging voordat ze worden betaald.
Kilometeradministratie bijhouden|Zakelijke kilometers worden in een ritregistratie bijgehouden als onderbouwing van de kilometervergoeding.
Bewaarplicht administratie|De administratie wordt zeven jaar bewaard volgens de fiscale bewaarplicht; de app bewaart de stukken digitaal en doorzoekbaar.
Jaaroverzicht omzet|Aan het einde van het jaar wordt de omzet per klant en per branche opgesteld als basis voor de jaarrekening.
Offertesjabloon gebruiken|Een vast offertesjabloon met tarieven per dagdeel, uurtarief en reiskosten versnelt het uitbrengen van een voorstel.
Opdrachtbevestiging sturen|Voor de start van de opname wordt een opdrachtbevestiging ondertekend met de scope, het budget en de leverdata.
"""),
    ("CS", "Vergunningen, locaties en toestemming", """
Opnamelocatie aanvragen|Voor elke locatie wordt vooraf toestemming gevraagd bij de eigenaar of beheerder en wordt de afspraak schriftelijk bevestigd.
Dronevergunning regelen|Voor drone-opnames gelden de regels van de luchtvaartautoriteit; de piloot heeft een vliegbewijs en de zone wordt vooraf gecontroleerd.
Vliegverbod controle|Voor het vliegen wordt gecontroleerd of de locatie in een no-flyzone of een tijdelijke beperking ligt.
Gemeente melding|Voor opnames in de openbare ruimte wordt soms een melding of vergunning bij de gemeente gevraagd, zeker bij verkeer of publiek.
Filmen op straat|Bij filmen op straat wordt rekening gehouden met omwonenden en worden kabels en statieven zo geplaatst dat de doorgang vrij blijft.
Evenementenvergunning checken|Bij opnames rond een evenement wordt de vergunning van de organisator opgevraagd en de toegang via de organisatie geregeld.
Natuurvergunning aanvragen|In natuurgebieden en Natura 2000-gebieden gelden beperkingen; de gebruiksregels en het broedseizoen worden vooraf gecheckt.
Spoorwegtoestemming vragen|Voor opnames langs of op het spoor is toestemming van de spoorbeheerder nodig en blijft de crew buiten de veiligheidszone.
Luchthaven toegang|Op een luchthaven is een toegangspas en een veiligheidsonderzoek nodig; opnames worden met de luchthavenautoriteit afgestemd.
Havenautoriteit melden|In een havengebied wordt de opname gemeld bij de havenautoriteit die toegang en tijdvak goedkeurt.
Publiek op de set|Bij publiek op de set worden afspraken gemaakt over looproutes, geluid en het filmen van herkenbare personen.
Toestemming geportretteerden|Van herkenbare personen wordt vooraf een toestemmingsformulier voor het gebruik van het beeld ondertekend.
Locatiecheck vooraf|Een locatiebezoek vooraf brengt stroomvoorziening, lichtinval, geluid en vluchtroutes in kaart.
Locatiecontract sluiten|Met de locatie-eigenaar wordt een contract gesloten met de data, de vergoeding en de voorwaarden voor herstel van schade.
Verzekering locatieschade|Voor de opnamedagen is een aansprakelijkheidsverzekering actief die schade aan de locatie dekt.
Politie melding|Bij opnames die het verkeer of de openbare orde raken wordt de politie vooraf geinformeerd over tijd en plaats.
Sleutelbeheer locatie|Voor de toegang tot een locatie worden sleutels of codes vastgelegd en na de laatste opnamedag weer teruggegeven.
Afval meenemen|Na de opname wordt de locatie schoon opgeleverd; afval en materiaalresten worden meegenomen en afgevoerd.
Verlichting beperken|Om overlast te voorkomen wordt de buitenverlichting beperkt en na de opname volledig uitgeschakeld.
Hersteloplevering locatie|Na de opname wordt de locatie gecontroleerd op schade en waar nodig hersteld voordat de sleutel wordt ingeleverd.
"""),
    ("CT", "Reizen en buitenlandse opdrachten", """
Visum regelen|Voor opnames buiten de EU wordt tijdig een visum of werkvergunning aangevraagd; de app bewaart de geldigheidsduur per crewlid.
Paspoort geldigheid|Voor vertrek wordt gecontroleerd dat het paspoort nog minimaal zes maanden geldig is na de terugreis.
ESTA aanvragen|Voor de Verenigde Staten wordt vooraf een ESTA-reistoestemming aangevraagd en de goedkeuring digitaal bewaard.
Vaccinaties checken|Voor tropische bestemmingen worden de vereiste vaccinaties en malariaprofylaxe met de reiziger doorgenomen.
Reisdocumenten kopiëren|Van paspoorten en visa worden versleutelde kopieën bewaard zodat bij verlies snel gehandeld kan worden.
Douane en invoer|Bij grensoverschrijdend transport worden apparatuurlijsten voor de douane opgesteld om invoerrechten te voorkomen.
ATA carnet|Voor tijdelijke invoer van professioneel materieel wordt een ATA-carnet gebruikt zodat het zonder heffing weer uitvoert.
Buitenlandse klant|Bij een buitenlandse klant worden taal, tijdzone en contactpersoon vooraf vastgelegd in de opdrachtbevestiging.
Tijdzone planning|De planning wordt in de lokale tijd van de bestemming gezet en de crew krijgt de tijdsverschillen vooraf door.
Valuta en betaling|Betalingen in het buitenland worden in de afgesproken valuta gedaan; koersverschillen worden in de administratie verwerkt.
Reiskosten declareren|Reis-, verblijf- en maaltijdkosten worden met bonnen gedeclareerd volgens het geldende declaratiereglement.
Bagage apparatuur|Apparatuur reist in stevige vluchtkoffers en wordt waar mogelijk als handbagage meegenomen om beschadiging te voorkomen.
Batterijen vervoeren|Losse lithiumbatterijen worden volgens de luchtvaartregels vervoerd en de lading wordt vooraf bij de luchtvaartmaatschappij gemeld.
Lokale crew inhuren|Voor buitenlandse producties wordt lokale crew ingehuurd die de taal, de gebruiken en de lokale regelgeving kent.
Tolken regelen|Bij een taalbarrière wordt een tolk geregeld en de afspraken worden in het Engels of de lokale taal vastgelegd.
Locatieverkenning reis|Voor vertrek worden vervoer, verblijf en de bereikbaarheid van de locatie in kaart gebracht.
Noodcontactpersoon aanwijzen|Per reis wordt een noodcontactpersoon aangewezen die bereikbaar is bij vertraging, ziekte of een ongeval.
Reisverzekering zakelijk|Voor de reis wordt een zakelijke reis- en annuleringsverzekering afgesloten die ook het materiaal dekt.
Lokale stroomvoorziening|Het verschil in netspanning en stekkers wordt vooraf gecheckt; omvormers en verloopstekkers gaan mee in de koffer.
Schenkeldocument meenemen|Een document met de omschrijving en het doel van de apparatuur wordt meegenomen voor de douane bij de grens.
"""),
    ("CU", "Veiligheid op de set", """
RI&E opstellen|Voor de opname wordt een risico-inventarisatie en -evaluatie opgesteld met de grootste gevaren en de maatregelen daartegen.
Plan van aanpak|Uit de RI&E volgt een plan van aanpak met maatregelen, verantwoordelijken en een datum waarop ze klaar moeten zijn.
Toolboxmeeting houden|Aan het begin van elke opnamedag houdt de ploeg een korte toolboxmeeting over de gevaren van die specifieke dag.
PBM verstrekken|Persoonlijke beschermingsmiddelen zoals helm, veiligheidsschoenen en gehoorbescherming worden gratis verstrekt en gedragen.
Veiligheidsschoenen dragen|Op industriele en bouwlocaties zijn veiligheidsschoenen met stalen neus en antislipzool verplicht voor de hele ploeg.
Helm en hesje|In zones met vallend materiaal of rijdend verkeer zijn een veiligheidshelm en een reflecterend hesje verplicht.
Gehoorbescherming dragen|Boven de tachtig decibel draagt de crew gehoorbescherming; de geluidsniveaus worden met een meter gecontroleerd.
Kabelgoten plaatsen|Over kabels en leidingen op looproutes worden kabelgoten of matten gelegd om struikelen en schade te voorkomen.
Vluchtroutes vrijhouden|Vluchtroutes en nooduitgangen blijven te allen tijde vrij van statieven, kisten en andere obstakels.
Blusmiddelen controleren|Voor de start wordt gecontroleerd of blusmiddelen aanwezig en gekeurd zijn en of de crew weet waar ze hangen.
EHBO op locatie|Er is altijd een crewlid met een geldig EHBO-diploma aanwezig met een volledig gevulde verbandtrommel.
Aed en reanimatie|De locatie wordt gescreend op een AED-toestel en de vaste crew volgt een cursus reanimatie.
Werken op hoogte|Voor werk op hoogte wordt een harnas met dubbele lijn gebruikt en worden de ankerpunten vooraf gecontroleerd.
Klimcertificaat dragen|Wie klimt of hoog werkt heeft een geldig certificaat en toont dat op verzoek aan de veiligheidscoordinator.
Verkeersregelaar inzetten|Bij opnames langs een weg wordt een verkeersregelaar ingezet met een geldig diploma en de juiste veiligheidskleding.
Laden en lossen|Bij het laden en lossen wordt een tilhulp gebruikt en draagt de crew veiligheidsschoenen en werkhandschoenen.
Ongeval melden|Een ongeval of bijna-ongeval wordt direct gemeld en in een ongevalregister vastgelegd met tijd, plaats en toedracht.
BHV op de set|De bedrijfshulpverlening is geregeld met voldoende BHV'ers per ploeg en een actueel ontruimingsplan voor de locatie.
Noodnummer op zak|Elk crewlid heeft het Europese noodnummer 112 en het interne noodnummer op de telefoon en in de app staan.
Veiligheidscoordinator aanwijzen|Bij grote producties wordt een veiligheidscoordinator aangewezen die de naleving van alle afspraken bewaakt.
"""),
    ("CV", "Duurzaamheid en energieverbruik", """
Energieverbruik meten|Het stroomverbruik van lampen, accu's en computers wordt per opnamedag gemeten om het verbruik gericht te verlagen.
Ledverlichting kiezen|Er wordt gekozen voor ledverlichting die minder stroom gebruikt en minder warmte afgeeft op de set.
Accu's slim opladen|Accu's worden centraal en tijdens daluren opgeladen zodat geen onnodige energie wordt verspild.
Aggregaat of netstroom|Waar mogelijk wordt netstroom gebruikt; een aggregaat wordt alleen ingezet als er geen vaste aansluiting is.
Zonnepaneel op locatie|Voor afgelegen locaties kan een mobiel zonnepaneel de accu's bijladen zonder brandstof te gebruiken.
Fossiele brandstof beperken|Het gebruik van generatoren en vervoer op diesel wordt beperkt door taken te bundelen en korte ritten te combineren.
Carpoolen naar locatie|Crewleden reizen waar mogelijk samen naar de locatie om brandstof en parkeerdruk te beperken.
Openbaar vervoer stimuleren|Voor binnenstedelijke opdrachten wordt het openbaar vervoer gestimuleerd met een aantrekkelijke reiskostenregeling.
Digitale levering|Bestanden worden digitaal geleverd in plaats van op schijf of tape om materiaal en transport te besparen.
Oude dragers wissen|Na de bewaartermijn worden oude dragers gewist en hergebruikt of verantwoord ingeleverd bij de fabrikant.
E-waste inzamelen|Afgedankte kabels, accu's en apparatuur worden gescheiden ingezameld en via een erkende verwerker afgevoerd.
Apparatuur langer gebruiken|Apparatuur wordt gerepareerd en langer gebruikt; vervanging gebeurt pas als reparatie niet meer loont.
Slaapstand en afsluiten|Apparatuur staat in slaapstand bij pauzes en wordt aan het einde van de dag volledig afgesloten.
Koele en warme opslag|Voor de opslag van archiefmateriaal worden temperatuur en luchtvochtigheid gecontroleerd om energie te besparen.
Papier verminderen|Documenten zoals briefings en lijsten worden digitaal gedeeld om papier en printverbruik te verminderen.
Herbruikbare bekers|Op de set worden herbruikbare bekers en watertanks gebruikt in plaats van wegwerpflesjes en karton.
Afvalscheiding op set|Afval op de set wordt gescheiden in rest, papier, plastic en glas en aan het einde van de dag afgevoerd.
Duurzame leveranciers|Bij de keuze van leveranciers wordt gelet op hun duurzaamheidsbeleid en de herkomst van energie en materialen.
CO2-uitstoot bijhouden|De uitstoot van vervoer en stroom wordt per project bijgehouden als onderdeel van het duurzaamheidsverslag.
Duurzaamheidsverslag maken|Jaarlijks wordt een kort duurzaamheidsverslag opgesteld met het verbruik, de besparingen en de doelen voor het jaar.
"""),
    ("CW", "Toegankelijkheid en meertaligheid", """
Ondertiteling toevoegen|Video's krijgen ondertiteling in de taal van de klant zodat slechthorenden en anderstaligen de inhoud kunnen volgen.
Meertalige metadata|Metadata zoals titel en omschrijving worden in meerdere talen ingevuld zodat de bestanden internationaal vindbaar zijn.
Bestandsnamen zonder accenten|Bestandsnamen worden zonder accenten en speciale tekens opgeslagen om problemen op andere systemen te voorkomen.
Unicode in paden|Paden en bestandsnamen worden in UTF-8 opgeslagen zodat namen in het Nederlands, Engels en andere talen correct blijven.
Taalkeuze in app|De app ondersteunt Nederlands en Engels en onthoudt de taalkeuze per gebruiker voor de volgende keer.
Vertaling werkbeschrijving|Belangrijke werkbeschrijvingen worden naar het Engels vertaald zodat internationale crew de instructies begrijpen.
Tolk bij briefing|Bij een meertalige ploeg wordt de briefing in het Engels gehouden of er wordt een tolk ingezet.
Cultuurverschillen uitleggen|In een briefing wordt aandacht besteed aan lokale gebruiken en verwachtingen bij buitenlandse opdrachten.
Groot lettertype optie|De app biedt een groot lettertype en hoog contrast voor gebruikers met een verminderd gezichtsvermogen.
Contrast en kleur|Kleuren in de app worden gekozen met voldoende contrast zodat informatie ook bij kleurenblindheid leesbaar blijft.
Bediening met toetsenbord|Belangrijke functies zijn met het toetsenbord te bedienen zodat muisgebruik niet verplicht is.
Spraak als alternatief|Waar mogelijk wordt spraak gebruikt als alternatief voor typen, bijvoorbeeld bij het inspreken van notities.
Leesbare rapportage|Rapporten worden in duidelijke taal geschreven met korte zinnen en zonder onnodig jargon.
Symbolen met tekst|Pictogrammen gaan altijd samen met een tekstlabel zodat de betekenis zonder kleur of icoon duidelijk is.
Handleiding in twee talen|De gebruikershandleiding bestaat in het Nederlands en het Engels met dezelfde structuur en voorbeelden.
Klanttaal kiezen|In de communicatie met de klant wordt de taal gekozen waarin de klant zich het beste kan uitdrukken.
Doofvriendelijke melding|Belangrijke meldingen worden ook visueel getoond en niet alleen met een geluidssignaal gegeven.
Vertaalgeheugen beheren|Een vertaalgeheugen met vaste termen zorgt dat namen en begrippen in elke taal consistent worden weergegeven.
Toegankelijke kleurcodes|Statussen in de app worden naast kleur ook met tekst en vorm aangeduid voor een brede groep gebruikers.
Begrijpelijke foutmelding|Foutmeldingen leggen in gewone taal uit wat er misging en wat de gebruiker kan doen om het op te lossen.
"""),
    ("CX", "Groei, partners en doorverkoop", """
Partnerovereenkomst sluiten|Met vaste partners wordt een overeenkomst gesloten met afspraken over provisie, exclusiviteit en vertrouwelijkheid.
Doorverkoopvergoeding afspreken|Wie een klant doorverwijst ontvangt een vooraf afgesproken doorverkoopvergoeding na ontvangst van de eerste factuur.
Wedeverkooplicentie verstrekken|Resellers krijgen een licentie om de software onder eigen naam door te verkopen met een vaste korting op de prijslijst.
Kanaalpartner worden|Een kanaalpartner volgt een korte training over de app en de bijbehorende diensten voordat hij klanten mag bedienen.
Demo-omgeving delen|Een demo-omgeving met voorbeelddata laat een potentiele klant de werkwijze zien zonder de eigen gegevens prijs te geven.
Leadregistratie bijhouden|Binnengekomen leads worden geregistreerd en verdeeld zodat geen potentiele klant tussen wal en schip valt.
Verwijzing uit netwerk|Bij een opdracht die buiten het eigen vakgebied valt wordt doorverwezen naar een bevriende vakgenoot.
Samenwerking opdracht|Bij een grote opdracht werken meerdere partijen samen met een duidelijke rolverdeling en een gezamenlijke facturatie.
Abonnement voor beheer|Een jaarlijks abonnement dekt onderhoud, updates en ondersteuning en zorgt voor voorspelbare omzet.
Groeidoelstelling bepalen|Per jaar worden groeidoelen voor omzet, klanten en regio vastgesteld en elk kwartaal geevalueerd.
Klantverwijzing vragen|Tevreden klanten wordt gevraagd het product aan te bevelen bij relaties in hun eigen branche.
Branchegericht aanbod|Voor elke branche zoals maritiem, energie en industrie wordt een passend aanbod met voorbeelden opgesteld.
Proefproject starten|Een proefproject met een klein aantal opnamen laat de klant de werking ervaren voordat een groot contract wordt gesloten.
Verlengcontract aanbieden|Bestaande klanten krijgen tijdig een voorstel om het contract te verlengen met een meerjarenkorting.
Marktplaats vermelding|Het product wordt op een professionele marktplaats vermeld zodat nieuwe klanten het zelf kunnen vinden.
Training partner|Partners krijgen een terugkerende training over nieuwe functies en de beste werkwijze bij de klant.
Supportafspraken maken|Met partners worden reactietijden en escalatieafspraken vastgelegd voor vragen van klanten.
Omzetdoel partner|Met elke partner wordt een omzetdoel per jaar afgesproken en de voortgang wordt per kwartaal besproken.
Netwerkevent bezoeken|Vakbeurzen en netwerkbijeenkomsten in de sector worden bezocht om nieuwe klanten en partners te ontmoeten.
Klantcase publiceren|Een klantcase met toestemming van de klant laat zien hoe de software in de praktijk wordt gebruikt.
"""),
]


TOP10: list[tuple[str, str, str]] = [
    ("BA", "ARRIRAW-opname op ALEXA 35", "ARRI-materiaal komt met LogC4 en .ari binnen; de grader is er het meest bij gebaat."),
    ("BB", "REDCODE RAW en .r3d", "REDCODE RAW houdt de ruwe instellingen per opname bij; dat scheelt herwerk."),
    ("BF", "Insta360 X4 opname", "360-opnames vragen een eigen weg bij het innemen; juist de losse bronbestanden tellen."),
    ("BI", "iPhone ProRes-opname", "Steeds vaker komt een deel van de dag van een telefoon of een klein toestel."),
    ("BJ", "Sound Devices MixPre-10 II", "Geluid heeft eigen dragers en eigen metadata; los inlezen kost onnodig tijd."),
    ("BO", "SMPTE-tijdcode bron", "Goede tijdcode bij de inname is de goedkoopste versnelling van de montage."),
    ("BR", "CFexpress Type B", "Nieuwe dragers vragen eigen leesregels en een eigen waarschuwing bij traag lezen."),
    ("BS", "ProRes 422 HQ", "De codec bepaalt de doorvoer, niet de extensie van het bestand."),
    ("CE", "NEN 7510-profiel per instelling", "In de zorg gelden eigen regels voor bewaren en delen van beeld."),
    ("CX", "Partnerovereenkomst sluiten", "Vaste partners leveren terugkerend werk; de software hoort dat te kennen."),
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
<title>Werdens Media — Media Ingest | Optieboek 1001 tot en met 2000</title><style>{CSS}</style>
</head><body>
<section class="cover"><img src="werdens-media-logo.png">
<div class="pill">WERDENS MEDIA · MEDIA INGEST</div>
<h1>Optieboek<br><span>duizend nieuwe opties</span></h1>
<p>Nieuwe opties 1001 tot en met 2000, in vijftig groepen die nog niet in de vier eerdere boeken
zaten: de ecosystemen van de apparatuur zelf, de techniek en het toebehoren eromheen, meer
productievormen, twintig branches met elk hun eigen eisen, en de bedrijfsvoering rond de opname.</p>
<div class="bar"></div>
<p class="small">{totaal} opties in {len(groepen_lijst)} groepen ({START} tot en met {einde}), alles
in het Nederlands beschreven en per groep gesorteerd.</p>
<div class="foot">Eigen software voor Werdens Media · 17 december 2026</div></section>
<header><img src="werdens-media-logo.png"><div><b>WERDENS MEDIA</b>
<small>MEDIA INGEST · OPTIEBOEK 1001–2000</small></div></header>
<div class="notice"><b>Lees dit eerst.</b> Dit is het vijfde optieboek en het nummert door op het
vierde: de nummers lopen van {START} tot en met {einde}. De groepen BA tot en met BJ gaan over de
ecosystemen van de apparatuur zelf, BK tot en met BT over de techniek en het toebehoren eromheen
(geluid, licht, grip, lenzen, tijdcode, stroom, dragers, codecs en kleur), BU tot en met BY over
nieuwe productievormen, BZ tot en met CN over eenentwintig branches met elk hun eigen eisen, en CQ
tot en met CX over de bedrijfsvoering rond de opname. Eerdere boeken blijven geldig: een nummer
onder 1001 hoort bij een van die vier boeken, een nummer vanaf {START} bij dit boek.<br><br>
Dit is een catalogus om uit te kiezen, geen takenlijst: één optie per keer goed bouwen is meer
waard dan tien half af. Er zit bewust geen functie in die het materiaal zelf in gevaar brengt — de
bronkaart formatteren vanuit deze software, of de enige SSD-kopie automatisch opruimen. De tweede
kopie is je vangnet.</div>
{"".join(delen)}
<h2><span class="letter">✓</span>Als je maar tien dingen doet</h2>
<table><tr><th>Volgorde</th><th>Optie</th><th>Waarom</th></tr>
{top10_tabel()}
</table>
<footer>Werdens Media · Optieboek 1001–2000 bij Media Ingest · Dit document hoort bij de eigen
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
