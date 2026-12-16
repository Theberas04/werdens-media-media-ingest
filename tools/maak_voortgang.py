#!/usr/bin/env python3
"""Maakt docs/voortgang.md: de stand van zaken per geselecteerde optie.

De geselecteerde opties zijn de keuzes die Tom in de chat heeft aangevinkt:
35 nummers uit het 50-boek, 150 nummers uit het 250-boek, de groepen F en M uit
het 250-boek, en uit het 500-boek 50 losse nummers plus 19 hele groepen (A tot en
met H, J tot en met M, O, P, R tot en met U en W). De status komt uit een
expliciete tabel; alles wat daar niet in staat is 'open'. Nooit een optie als af
melden zonder onderbouwing.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from make_250_opties_pdf import GROUPS as G250  # noqa: E402
from make_500_opties_pdf import groepen as groepen500  # noqa: E402
from make_opties_pdf import GROUPS as G50  # noqa: E402

UIT = ROOT / "docs" / "voortgang.md"

KEUZE50 = [2, 4, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 21, 22, 23, 24, 25, 30, 31, 32, 33, 34, 35,
           36, 37, 38, 39, 40, 41, 44, 45, 47, 48, 49, 50]
KEUZE250 = [1, 2, 3, 4, 5, 7, 10, 11, 12, 13, 16, 18, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 31,
            32, 33, 34, 35, 36, 40, 41, 42, 43, 44, 45, 46, 47, 48, 50, 51, 52, 53, 54, 55, 56,
            57, 58, 59, 60, 61, 62, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 75, 77, 81, 82, 84,
            85, 86, 104, 105, 106, 107, 108, 109, 110, 111, 112, 116, 117, 118, 119, 120, 121,
            122, 123, 124, 125, 126, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139,
            140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 151, 152, 153, 158, 159, 160, 165,
            171, 176, 177, 178, 179, 180, 188, 189, 190, 192, 193, 194, 195, 196, 197, 198, 200,
            201, 202, 203, 223, 228, 229, 230, 232, 233, 236, 237, 238, 239, 240, 246, 249, 250]
GROEPEN250 = ("F", "M")
KEUZE500 = [162, 163, 168, 170, 171, 174, 175, 176, 177, 178, 179, 180, 268, 277,
            322, 323, 324, 325, 327, 328, 330, 331, 333, 339, 340,
            422, 432, 433, 434, 437, 438, 439, 440,
            464, 476, 477, 478, 485, 486, 487, 488, 489, 490, 491, 494, 496, 497, 498, 499, 500]
GROEPEN500 = ("A", "B", "C", "D", "E", "F", "G", "H", "J", "K", "L", "M", "O", "P", "R", "S",
              "T", "U", "W")

STATUS: dict[tuple[str, int], tuple[str, str]] = {
    ("500", 61): ("af", 'Adobe Premiere Pro: montage — `--postproductie-post` zet de indeling (01_Beeld, 02_Geluid, 03_Project, 04_Uitvoer) en het overdrachtsbestand materiaal.otio (OpenTimelineIO (.otio)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 62): ("af", 'DaVinci Resolve: montage — `--postproductie-post` zet de indeling (01_Media, 02_Project, 03_Grade, 04_Uitvoer) en het overdrachtsbestand materiaal.otio (OpenTimelineIO (.otio)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 63): ("af", 'Avid Media Composer: montage — `--postproductie-post` zet de indeling (Avid MediaFiles/MXF/1, Avid MediaFiles/MXF/2, Avid Project) en het overdrachtsbestand materiaal.ale (Avid Log Exchange (.ale)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 64): ("af", 'Final Cut Pro: montage — `--postproductie-post` zet de indeling (Bibliotheek, Originelen, Opleveren) en het overdrachtsbestand materiaal.otio (OpenTimelineIO (.otio)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 65): ("af", 'Adobe After Effects: effectwerk — `--postproductie-post` zet de indeling (Beeldreeksen, Projecten, Uitvoer) en het overdrachtsbestand beeldreeksen.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 66): ("af", 'Baselight: gradatie — `--postproductie-post` zet de indeling (Gradatie, Referenties, Scenes) en het overdrachtsbestand gradatie.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 67): ("af", 'Nuke: effectwerk — `--postproductie-post` zet de indeling (plates, renders, scripts, elements) en het overdrachtsbestand plates.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 68): ("af", 'Silverstack: overdracht — `--postproductie-post` zet de indeling (Rapporten, Bronnen, Referenties) en het overdrachtsbestand controle.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 69): ("af", 'YoYotta: overdracht — `--postproductie-post` zet de indeling (Rapporten, Bronnen, Logboeken) en het overdrachtsbestand controle.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 70): ("af", 'Hedge OffShoot: overdracht — `--postproductie-post` zet de indeling (Hedge, Offload, Rapporten) en het overdrachtsbestand controle.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 71): ("af", 'ShotPut Pro: overdracht — `--postproductie-post` zet de indeling (Rapporten, Bronnen, Logboeken) en het overdrachtsbestand controle.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 72): ("af", 'Pomfort Livegrade: gradatie — `--postproductie-post` zet de indeling (Kleur, Referenties, Scenes) en het overdrachtsbestand kleur-per-clip.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media. De kleurinformatie per clip komt uit de lookbestanden die naast de clip liggen, niet uit een aanname.'),
    ("500", 73): ("af", 'Frame.io: beoordeling — `--postproductie-post` zet de indeling (Beoordeling, Previews, Referenties) en het overdrachtsbestand beoordeling.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 74): ("gedeeltelijk", "Vimeo: de map en de upload.json met titel, omschrijving, zichtbaarheid en bestandenlijst worden klaargezet (map 'Uploads'/'Previews'), maar het uploaden zelf doet de software niet — dat vraagt een account en een sleutel van Tom. Daarom staat deze optie op gedeeltelijk."),
    ("500", 75): ("gedeeltelijk", "YouTube: de map en de upload.json met titel, omschrijving, zichtbaarheid en bestandenlijst worden klaargezet (map 'Uploads'/'Previews'), maar het uploaden zelf doet de software niet — dat vraagt een account en een sleutel van Tom. Daarom staat deze optie op gedeeltelijk."),
    ("500", 76): ("af", 'ShotGrid: productiebeheer — `--postproductie-post` zet de indeling (Project/Sequence/Shot, Verwerken) en het overdrachtsbestand shotgrid.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 77): ("af", 'ftrack: productiebeheer — `--postproductie-post` zet de indeling (Project/Shot, Verwerken) en het overdrachtsbestand ftrack.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 78): ("af", 'Celtx: draaiboek — `--postproductie-post` zet de indeling (Draaiboek, Scenes) en het overdrachtsbestand scenarios.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media. Met `--script` leest hij een draaiboek in Fountain-indeling en zet de scènekoppen naast het materiaal.'),
    ("500", 79): ("af", 'StudioBinder: draaiboek — `--postproductie-post` zet de indeling (Shotlist, Planning) en het overdrachtsbestand shotlist.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 80): ("af", 'Movie Magic Scheduling: draaiboek — `--postproductie-post` zet de indeling (Planning, Breakdown) en het overdrachtsbestand breakdown.csv (inventaris (.csv)) neer vanuit het manifest van de gecontroleerde kopie, met het advies en de grens in LEESMIJ.TXT. Wat er niet in staat (tijdcode, duur, beeldsnelheid) staat er met de reden bij: die leest de software niet uit de media.'),
    ("500", 121): ("af", 'Windows 11 Pro: de innamemachine op de set — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.'),
    ("500", 122): ("af", 'Windows 10: oudere machines die nog meelopen — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.'),
    ("500", 123): ("af", 'Windows Server: een machine in een beheerd netwerk — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.'),
    ("500", 124): ("gedeeltelijk", 'macOS Intel: de matrixregel staat er (rol, python, gegevensmap, kaartpad, padregels, scherm, advies en grens) maar deze machine is niet nagegaan. Op een Mac kun je materiaal verkennen, hashen en controleren; de opdrachtregel werkt met dezelfde vlaggen, dus een Mac kan de tweede kopie natrekken. Er is geen kant-en-klare Mac-versie: er moet een eigen Python zijn met tkinter. Het dashboard op een Mac is daarom voor verkennen bedoeld, niet voor het innemen zelf.'),
    ("500", 125): ("gedeeltelijk", "macOS Apple Silicon: de matrixregel staat er (rol, python, gegevensmap, kaartpad, padregels, scherm, advies en grens) maar deze machine is niet nagegaan. Hetzelfde als hierboven, maar met de snelle arm-processor: hashen van grote kaarten gaat op zo'n machine vlotter dan op een oude Intel-laptop. Sommige oudere gereedschappen met een Intel-only bouwsel vragen Rosetta; de opdrachtregel van deze software is zuivere Python en heeft dat niet nodig."),
    ("500", 126): ("af", 'Ubuntu LTS: de stabiele Linux-versie — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.'),
    ("500", 127): ("af", 'Debian: Linux met lange ondersteuning — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.'),
    ("500", 128): ("af", 'Rocky Linux: RHEL-compatibel voor bedrijven — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.'),
    ("500", 129): ("af", 'Red Hat Enterprise Linux: beheerde zakelijke Linux — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.'),
    ("500", 130): ("af", 'Proxmox VE: draaien als virtuele machine op een server — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.'),
    ("500", 131): ("af", 'TrueNAS: opslagsysteem als bestemming — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.'),
    ("500", 132): ("af", 'Unraid: flexibele opslagopstelling — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.'),
    ("500", 133): ("gedeeltelijk", 'Docker-container: de matrixregel staat er (rol, python, gegevensmap, kaartpad, padregels, scherm, advies en grens) maar deze machine is niet nagegaan. De opdrachtregel is één Python-programma zonder eigen systeemafhankelijkheden: dat loopt in een container met de kaart of de map erin gemonteerd. Het dashboard vraagt een scherm en de container is er nu nog niet: er zit geen Dockerfile in het project. Een container zonder de kaart erin is zinloos werk.'),
    ("500", 134): ("af", 'Windows Subsystem for Linux: draaien binnen Windows — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.'),
    ("500", 135): ("af", 'Windows in een virtuele machine: scheiding van de werkomgeving — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.'),
    ("500", 136): ("af", 'Linux in een virtuele machine: draaien op een server — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; dezelfde familie als de machine waarop de reeks loopt.'),
    ("500", 137): ("gedeeltelijk", 'Raspberry Pi: de matrixregel staat er (rol, python, gegevensmap, kaartpad, padregels, scherm, advies en grens) maar deze machine is niet nagegaan. Op een Pi kun je materiaal laten hashen of een schijf laten leeghalen op een klein stroombudget; de opdrachtregel is zuivere Python. Er is geen arm-bouwsel van deze software: er moet een eigen Python met tkinter op. Het dashboard vraagt bovendien een scherm dat een Pi op een set zelden heeft.'),
    ("500", 138): ("af", 'Intel NUC: compacte innamemachine — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.'),
    ("500", 139): ("af", 'Mini-pc: voordelige compacte machine — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.'),
    ("500", 140): ("af", 'Laptop op de set: mobiele innamemachine — matrixregel met de eisen (python, gegevensmap, kaartpad, padregels, scherm) en `--platform-controle` toetst de machine waarop je draait (pythonversie, scherm, gegevensmap, hoofdlettergevoeligheid, ruimte, opstartgereedschap) en meldt eerlijk wat niet te controleren viel; nagegaan in de pijplijn, op een echte Windows-machine.'),
    ("500", 13): ("af", 'Z CAM: de kaartstructuur wordt herkend aan de merkeigen map MISC/profile (het beeld staat in DCIM/<nummer>MEDIA), met het advies de profielmap mee te nemen omdat daar de look in staat; een gewone DCIM/100MEDIA-kaart wordt juist níet als Z CAM gezien'),
    ("500", 14): ("af", 'Kinefinity: KineRAW (.krw) en CinemaDNG (.dng) worden als eigen bestandsvorm herkend, met de ProRes-variant en het advies de clipmap met de LUT erin in zijn geheel mee te geven en niet om te zetten'),
    ("500", 15): ("gedeeltelijk", 'Panavision: de software weet dat de DXL2 R3D schrijft (de RED-herkenning dekt dat materiaal) en dat de Millennium een filmcamera zonder kaart is, maar er is geen eigen kaartstructuur van Panavision om aan te herkennen; dat staat er ook zo bij'),
    ("500", 16): ("af", 'Vision Research: Cine RAW (.cine) van een Phantom wordt aan de eigen bestandsvorm herkend, met het highspeed-advies (CineMag-lezer mee, niets loskoppelen voordat er gekopieerd is, twee keer kopiëren en de hashes vergelijken)'),
    ("500", 17): ("gedeeltelijk", "Ikegami: de software weet dat de Editcam-camera's op een FieldPak schrijven (een eigen verwijderbare schijf) en niet op een gewone kaart, en zegt dat de houder of de camera zelf nodig is; er is geen standaard kaartstructuur om automatisch te herkennen"),
    ("500", 18): ("af", 'Aaton: de Cantar wordt aan de bestandsnaam herkend (XXnnnn==SSSSSSSStNN==_TT.wav, met = of _ als scheidingsteken) en de Project/werkdag-map met de WAV-BWF-bestanden eronder, met het advies niets te hernoemen omdat de montage op die namen zoekt'),
    ("500", 41): ("af", "Microsoft OneDrive: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: De map OneDrive staat in de eigen map van de gebruiker"),
    ("500", 42): ("af", "SharePoint: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Synchroniseer alleen de bibliotheek die je nodig hebt: een hele site synchroniseren op een innamemachine loopt vol."),
    ("500", 43): ("af", "Microsoft Teams: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Wat in een kanaal staat, staat in SharePoint: hetzelfde bestand, twee ingangen. Beide synchroniseren verdubbelt het werk."),
    ("500", 44): ("af", "Google Drive: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Gedeelde mappen van iemand anders blijven synchroniseren zolang die persoon de map deelt"),
    ("500", 45): ("af", "Dropbox: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Dropbox is streng op namen met vreemde tekens"),
    ("500", 46): ("af", "Box: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Box is vaak streng beveiligd (watermerk, geen download)"),
    ("500", 52): ("af", "iCloud Drive: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Op Windows is iCloud Drive traag met grote bestanden"),
    ("500", 53): ("af", "Synology C2: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Draait het beste naast een Synology-NAS"),
    ("500", 54): ("af", "pCloud: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: pCloud Drive is geen gewone map maar een schijf"),
    ("500", 55): ("af", "MEGA: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Versleuteling kost rekenkracht: reken op minder doorvoer dan de specificatie van de schijf."),
    ("500", 56): ("af", "Nextcloud: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: De eigen server is meestal het lek: gebruik een gedeeld account, niet een persoonlijk account."),
    ("500", 57): ("af", "ownCloud: als synchronisatiemap in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Zelfde afweging als Nextcloud: de server en het account zijn de zwakke plek."),
    ("500", 58): ("af", "NAS via SMB: als netwerkshare in de naslag — de software weet hoe de map heet, waar je op moet letten en controleert met `--cloud controle` of de map echt schrijfbaar is en of er een synchronisatiespoor in staat; zonder zo'n spoor zegt hij dat de bestemming op een gewone map lijkt: Schrijven naar een share is zo snel als het netwerk: doe dit naast de eigen schijf, nooit in plaats van de tweede kopie."),
    ("500", 49): ("af", 'Amazon S3: de software zet bestanden zelf in de opslag met een eigen S3-client die verzoeken ondertekent (AWS Signature v4, zonder extra pakketten); `--cloud s3-upload` verstuurt één bestand en `--cloud-test` schrijft een proefbestand heen en leest het terug. De ondertekening is tegen een nagebouwde server getest met de toetsingswaarde uit de AWS-documentatie. De software ondertekent elk verzoek zelf'),
    ("500", 47): ("af", 'Backblaze B2: de software zet bestanden zelf in de opslag met een eigen S3-client die verzoeken ondertekent (AWS Signature v4, zonder extra pakketten); `--cloud s3-upload` verstuurt één bestand en `--cloud-test` schrijft een proefbestand heen en leest het terug. De ondertekening is tegen een nagebouwde server getest met de toetsingswaarde uit de AWS-documentatie. Voor archief: zet de levensregel in de bucket en gooi niets weg via de software.'),
    ("500", 48): ("af", 'Wasabi: de software zet bestanden zelf in de opslag met een eigen S3-client die verzoeken ondertekent (AWS Signature v4, zonder extra pakketten); `--cloud s3-upload` verstuurt één bestand en `--cloud-test` schrijft een proefbestand heen en leest het terug. De ondertekening is tegen een nagebouwde server getest met de toetsingswaarde uit de AWS-documentatie. Wasabi heeft een minimale bewaartermijn'),
    ("500", 60): ("af", 'MinIO: de software zet bestanden zelf in de opslag met een eigen S3-client die verzoeken ondertekent (AWS Signature v4, zonder extra pakketten); `--cloud s3-upload` verstuurt één bestand en `--cloud-test` schrijft een proefbestand heen en leest het terug. De ondertekening is tegen een nagebouwde server getest met de toetsingswaarde uit de AWS-documentatie. MinIO op locatie is een tweede kopie in hetzelfde gebouw: houd er een kopie buiten het pand bij.'),
    ("500", 51): ("af", 'Google Cloud Storage: de software zet bestanden zelf in de opslag met een eigen S3-client die verzoeken ondertekent (AWS Signature v4, zonder extra pakketten); `--cloud s3-upload` verstuurt één bestand en `--cloud-test` schrijft een proefbestand heen en leest het terug. De ondertekening is tegen een nagebouwde server getest met de toetsingswaarde uit de AWS-documentatie. Voor het S3-koppelvlak van Google is een eigen toegangssleutel nodig (interoperabiliteit)'),
    ("500", 50): ("gedeeltelijk", 'Azure Blob: Azure ondertekent verzoeken anders dan S3 en dat koppelvlak is er nog niet; de software zegt dat eerlijk en verwijst naar een synchronisatiemap in dezelfde omgeving'),
    ("500", 59): ("gedeeltelijk", 'Eigen FTP- of SFTP-server: FTP is onversleuteld en voor SFTP is een eigen bibliotheek nodig; de software heeft dat koppelvlak nog niet en zegt dat, met het advies de klant een synchronisatiemap of een S3-bucket te laten gebruiken'),
    ("500", 101): ("af", 'CFexpress Type A: kaart met een nominale doorvoer van 800 MB/s in de naslag, met het advies "Erg compact: raak de contacten niet aan en bewaar hem in het hoesje" en de bron https://www.compactflash.org/; `--kaartsoort "CFexpress Type A"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 102): ("af", 'CFexpress Type B: kaart met een nominale doorvoer van 1.5 GB/s in de naslag, met het advies "Deze kaart vraagt een lezer op USB 3.2 of sneller" en de bron https://www.compactflash.org/; `--kaartsoort "CFexpress Type B"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 103): ("af", 'SD UHS-I: kaart met een nominale doorvoer van 104 MB/s in de naslag, met het advies "104 MB/s is de bovengrens van de hele weg: gebruik een UHS-II-lezer en kaart, anders duurt een volle kaart uren." en de bron https://www.sdcard.org/developers/sd-standard-overview/speed-class/; `--kaartsoort "SD UHS-I"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 104): ("af", 'SD UHS-II: kaart met een nominale doorvoer van 312 MB/s in de naslag, met het advies "Alleen sneller met een UHS-II-lezer: kijk naar de tweede rij contacten." en de bron https://www.sdcard.org/developers/sd-standard-overview/speed-class/; `--kaartsoort "SD UHS-II"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 105): ("af", 'SD Express: kaart met een nominale doorvoer van 985 MB/s in de naslag, met het advies "Nieuwe generatie: controleer of de lezer SD Express aankan, anders valt hij terug op UHS-I." en de bron https://www.sdcard.org/developers/sd-standard-overview/; `--kaartsoort "SD Express"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 106): ("af", 'microSD: kaart met een nominale doorvoer van 104 MB/s in de naslag, met het advies "Werkt alleen in een adapter" en de bron https://www.sdcard.org/developers/sd-standard-overview/; `--kaartsoort "microSD"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 107): ("af", 'CFast 2.0: kaart met een nominale doorvoer van 600 MB/s in de naslag, met het advies "SATA doorvoer: prima, maar de kaart wordt niet meer overal geleverd — houd hem apart." en de bron https://www.compactflash.org/; `--kaartsoort "CFast 2.0"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 108): ("af", 'XQD: kaart met een nominale doorvoer van 1.0 GB/s in de naslag, met het advies "Een XQD-lezer leest geen CFexpress Type B en omgekeerd" en de bron https://en.wikipedia.org/wiki/XQD_(memory_card); `--kaartsoort "XQD"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 109): ("af", 'SxS: kaart met een nominale doorvoer van 440 MB/s in de naslag, met het advies "De aanduiding SxS PRO+ gaat tot circa 440 MB/s" en de bron https://en.wikipedia.org/wiki/SxS; `--kaartsoort "SxS"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 110): ("af", 'RED MINI-MAG: kaart met een nominale doorvoer van 300 MB/s in de naslag, met het advies "Eigendom van de camera: gebruik de RED-lezer en bewaar de kaart in de houder." en de bron https://en.wikipedia.org/wiki/RED_Digital_Cinema; `--kaartsoort "RED MINI-MAG"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 111): ("af", 'Codex Compact Drive: kaart met een nominale doorvoer van 1.0 GB/s in de naslag, met het advies "Dezelfde kaart in verschillende camera\'s: laat de kaart leeg aan de camera-eigenaar terug." en de bron https://en.wikipedia.org/wiki/Codex_Digital; `--kaartsoort "Codex Compact Drive"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 112): ("af", 'ARRI Codex: kaart met een nominale doorvoer van 1.0 GB/s in de naslag, met het advies "De ARRI-bestandsnamen bevatten de rol en de clip: verander er niets aan, dan blijft de koppeling heel." en de bron https://www.arri.com/; `--kaartsoort "ARRI Codex"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 113): ("af", 'Atomos SSD: ssd met een nominale doorvoer van 550 MB/s in de naslag, met het advies "Let op de houder: de SSD moet hetzelfde bestandssysteem hebben als de opnemer verwacht." en de bron https://en.wikipedia.org/wiki/Atomos_(company); `--kaartsoort "Atomos SSD"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 114): ("af", 'NVMe SSD: ssd met een nominale doorvoer van 3.0 GB/s in de naslag, met het advies "Reken op de helft van de piek zolang de schijf warm is" en de bron https://nvmexpress.org/; `--kaartsoort "NVMe SSD"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 115): ("af", 'SATA SSD: ssd met een nominale doorvoer van 550 MB/s in de naslag, met het advies "De 550 MB/s is de bovengrens van de aansluiting" en de bron https://sata-io.org/; `--kaartsoort "SATA SSD"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 116): ("af", 'Harddisk: schijf met een nominale doorvoer van 150 MB/s in de naslag, met het advies "Een kaart naar een harde schijf kopiëren is traag: gebruik niet meer dan één bestand tegelijk en geen stromen." en de bron https://sata-io.org/; `--kaartsoort "Harddisk"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 117): ("af", 'LTO-9: tape met een nominale doorvoer van 400 MB/s in de naslag, met het advies "Lint is geen werkschijf: archiveer op volgorde en houd de index bij de hand." en de bron https://www.lto.org/; `--kaartsoort "LTO-9"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 118): ("af", 'LTO-8: tape met een nominale doorvoer van 360 MB/s in de naslag, met het advies "Een LTO-8-lint is niet in een LTO-7-speler te lezen" en de bron https://www.lto.org/; `--kaartsoort "LTO-8"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 119): ("af", 'USB-stick: stick met een nominale doorvoer van 100 MB/s in de naslag, met het advies "Niet voor een productieopname die je maar één keer kunt maken" en de bron https://www.usb.org/; `--kaartsoort "USB-stick"` geeft de verwachte leestijd voor de kaart die wordt ingelezen en waarschuwt als er ver onder de specificatie wordt gelezen'),
    ("500", 120): ("af", 'Losse camerakaart met eigen formattering: geen nominale doorvoer te noemen zonder te gokken, dus meet de software de snelheid zelf en zegt dat in plaats van te rekenen; het advies ("Formattering zegt niets over de bestanden: neem de hele kaart mee en laat de software de snelheid meten in plaats van gokken.") staat er met de bron bij'),
    ("500", 81): ("af", 'Producent: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Kijkt het afleverbewijs na en tekent, maar raakt het materiaal niet aan.")'),
    ("500", 82): ("af", 'Productieleider: functietitel in de naslag met de rol die er in het dashboard bij hoort (beheerder); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Mag de planning en de kaarten in het systeem zetten; het materiaal alleen laten staan.")'),
    ("500", 83): ("af", 'Productieassistent: functietitel in de naslag met de rol die er in het dashboard bij hoort (operator); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Doet de ingest; mag niets weggooien en geen instellingen veranderen.")'),
    ("500", 84): ("af", 'Digital Imaging Technician: functietitel in de naslag met de rol die er in het dashboard bij hoort (operator); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Doet de ingest, controleert de kopie en meldt een afwijking meteen.")'),
    ("500", 85): ("af", 'Datawranger: functietitel in de naslag met de rol die er in het dashboard bij hoort (operator); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Doet de ingest en de controle; is degene die het afleverbewijs opmaakt.")'),
    ("500", 86): ("af", 'Editor: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Haalt de gecontroleerde kopie op; hoeft geen rechten op de kaarten.")'),
    ("500", 87): ("af", 'Assistent-editor: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Werkt in dezelfde mapstructuur; mag niets hernoemen.")'),
    ("500", 88): ("af", 'Kleurist: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Heeft het oorspronkelijke materiaal nodig, niet de omgezette versie: gebruik de gecontroleerde kopie.")'),
    ("500", 89): ("af", 'Geluidsman: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Levert losse geluidsbestanden met dezelfde tijdcode als het beeld.")'),
    ("500", 90): ("af", 'Mixage: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Heeft de geluidssporen en de tijdcode nodig; laat de beelden er niet voor omzetten.")'),
    ("500", 91): ("af", 'Regisseur: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Kijkt het materiaal na; hoeft niets te kunnen aanpassen.")'),
    ("500", 92): ("af", 'Director of Photography: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Wil de opname precies zoals hij uit de camera komt, inclusief de metagegevens.")'),
    ("500", 93): ("af", 'Camera-assistent: functietitel in de naslag met de rol die er in het dashboard bij hoort (operator); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Doet de ingest; krijgt het kaartnummer te zien en meldt een volle kaart.")'),
    ("500", 94): ("af", 'Script: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Controleert of alle opnamen uit het script er zijn; leest, schrijft niet.")'),
    ("500", 95): ("af", 'Klant: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Krijgt het klantportaal en het afleverbewijs in gewone taal.")'),
    ("500", 96): ("af", 'Eindredacteur: functietitel in de naslag met de rol die er in het dashboard bij hoort (controleur); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Controleert de kopie en het afleverbewijs en mag een afkeuring vastleggen.")'),
    ("500", 97): ("af", 'Omroeptechnicus: functietitel in de naslag met de rol die er in het dashboard bij hoort (controleur); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Controleert specificaties en tijdcode; mag controle uitvoeren maar niet innemen.")'),
    ("500", 98): ("af", 'IT-beheerder: functietitel in de naslag met de rol die er in het dashboard bij hoort (beheerder); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Beheert gebruikers en instellingen; neemt zelf geen kaarten in.")'),
    ("500", 99): ("af", 'Stagiair: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Alleen lezen: geen ingest, geen gebruikersbeheer.")'),
    ("500", 100): ("af", 'Externe leverancier: functietitel in de naslag met de rol die er in het dashboard bij hoort (kijker); te kiezen bij het aanmaken van een gebruiker en later te wijzigen, met de eigen rol op het scherm van de gebruikers en in het logboek ("Mag alleen de eigen map zien; geen toegang tot andere producties.")'),
    ("500", 241): ("af", 'Omroep: branche in de naslag met wat er gevraagd wordt (beeldformaat, beeldverhouding en tijdcode volgens de zenderspecificatie; leveringsnota erbij); met `--branche "Omroep"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://www.npo.nl/'),
    ("500", 242): ("af", 'Nieuws: branche in de naslag met wat er gevraagd wordt (vandaag geleverd, vaak ruw materiaal); met `--branche "Nieuws"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Omroep'),
    ("500", 243): ("af", 'Sport: branche in de naslag met wat er gevraagd wordt (meerdere camera\'s, lange opnamen, tijdcode onderling gelijk); met `--branche "Sport"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Sportjournalistiek'),
    ("500", 244): ("af", 'Documentaire: branche in de naslag met wat er gevraagd wordt (alles bewaren, ook wat niet gebruikt wordt); met `--branche "Documentaire"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Documentaire'),
    ("500", 245): ("af", 'Commercieel: branche in de naslag met wat er gevraagd wordt (hoge resolutie en kleurruimte, weinig speelruimte); met `--branche "Commercieel"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Reclame'),
    ("500", 246): ("af", 'Corporate: branche in de naslag met wat er gevraagd wordt (overdraagbaar bestand, afspraken over hergebruik); met `--branche "Corporate"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Corporate_film'),
    ("500", 247): ("af", 'Bruiloft: branche in de naslag met wat er gevraagd wordt (nooit een opname kwijtraken, tweede kopie verplicht); met `--branche "Bruiloft"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Bruiloft'),
    ("500", 248): ("af", 'Muziekvideo: branche in de naslag met wat er gevraagd wordt (kleurruimte en framerate volgens afspraak, projectbestanden erbij); met `--branche "Muziekvideo"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Muziekvideo'),
    ("500", 249): ("af", 'Speelfilm: branche in de naslag met wat er gevraagd wordt (tijdcode gelijk tussen camera\'s en geluid, vaste naamgeving); met `--branche "Speelfilm"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Speelfilm'),
    ("500", 250): ("af", 'Serie: branche in de naslag met wat er gevraagd wordt (dezelfde mapstructuur per aflevering); met `--branche "Serie"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Televisieserie'),
    ("500", 251): ("af", 'Animatie: branche in de naslag met wat er gevraagd wordt (beeldreeksen aaneengesloten, geen gaten in de nummering); met `--branche "Animatie"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Animatie'),
    ("500", 252): ("af", 'Fashion: branche in de naslag met wat er gevraagd wordt (hoge resolutie, korte oplevertijd); met `--branche "Fashion"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Mode'),
    ("500", 253): ("af", 'Vastgoed: branche in de naslag met wat er gevraagd wordt (veel kleine bestanden, vaste mappen per woning); met `--branche "Vastgoed"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Vastgoed'),
    ("500", 254): ("af", 'Overheid: branche in de naslag met wat er gevraagd wordt (geen openbare cloud, aantoonbare herkomst en bewaring); met `--branche "Overheid"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://www.rijksoverheid.nl/'),
    ("500", 255): ("af", 'Onderwijs: branche in de naslag met wat er gevraagd wordt (geen persoonsgegevens in bestandsnamen, zorgvuldige bewaring); met `--branche "Onderwijs"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://www.autoriteitpersoonsgegevens.nl/'),
    ("500", 256): ("af", 'Zorg: branche in de naslag met wat er gevraagd wordt (geen persoonsgegevens, geen cloud zonder afspraak); met `--branche "Zorg"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://www.autoriteitpersoonsgegevens.nl/'),
    ("500", 257): ("af", 'Sportclub: branche in de naslag met wat er gevraagd wordt (eenvoudige bediening, duidelijke knoppen); met `--branche "Sportclub"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Sportclub'),
    ("500", 258): ("af", 'Kerkgenootschap: branche in de naslag met wat er gevraagd wordt (opname en uitzending tegelijk, vaste tijden); met `--branche "Kerkgenootschap"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Kerkdienst'),
    ("500", 259): ("af", 'Evenement: branche in de naslag met wat er gevraagd wordt (dezelfde dag veiligstellen, oplevering \'s ochtends); met `--branche "Evenement"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Evenement'),
    ("500", 260): ("af", 'Livestream: branche in de naslag met wat er gevraagd wordt (opname lokaal, tijdcode voor het terugzoeken); met `--branche "Livestream"` komen de eisen en het advies in het resultaat en de branche in het manifest, met de bron https://nl.wikipedia.org/wiki/Livestream'),
    ("500", 21): ("af", 'ARRIRAW: .ari en .arx worden herkend met het advies de hele clipmap mee te nemen en nooit losse beeldjes te kiezen; het formaat staat in `--formaten` en in de herkenning van de kaart'),
    ("500", 22): ("af", 'REDCODE: .r3d wordt herkend, met de waarschuwing dat de segmenten en de .RMD bij elkaar horen'),
    ("500", 23): ("af", 'Blackmagic RAW: .braw wordt als één ondeelbaar bestand herkend, met de .sidecar ernaast'),
    ("500", 24): ("af", "ProRes 422: de fourcc's in de kop (apch/apcn/apcs/apco = HQ/422/LT/Proxy) worden gelezen, met het advies het bestand heel te laten en niet om te zetten"),
    ("500", 25): ("af", 'ProRes 4444: ap4h en ap4x worden herkend; het advies noemt het alfakanaal dat je met omzetten weggooit'),
    ("500", 26): ("af", 'ProRes RAW: aprn en aprh worden herkend als RAW in een .mov-container'),
    ("500", 27): ("af", "DNxHR: de fourcc 'AVdn' in de kop wordt gelezen, met de specificatie van Avid als bron"),
    ("500", 28): ("gedeeltelijk", 'X-OCN: alleen te herkennen als MXF OP1a met de Sony-kaartstructuur; het codeclabel in de kop van het .mxf-bestand wordt nog niet gelezen'),
    ("500", 29): ("gedeeltelijk", 'XAVC: uit de mapstructuur (XDROOT, M4ROOT) te herkennen; de codec zelf is niet van gewone H.264 of H.265 te onderscheiden en dat zegt de software ook'),
    ("500", 30): ("af", 'AVCHD: .mts en .m2ts plus de map AVCHD/BDMV/STREAM worden herkend, met het advies de hele BDMV-map mee te nemen en de .CPI en .MPL te laten staan'),
    ("500", 31): ("af", 'H.264: de fourcc avc1/avc3 in de container wordt gelezen, met de long-GOP-waarschuwing: niet in stukken knippen'),
    ("500", 32): ("af", 'H.265/HEVC: hvc1 en hev1 worden gelezen, met dezelfde waarschuwing plus de opmerking over oudere software'),
    ("500", 33): ("af", 'AV1: av01 wordt gelezen, met de opmerking dat niet elk montageprogramma het kan lezen'),
    ("500", 34): ("af", 'MXF OP1a: de magic 0D0D0DFA en 060E2B34 worden gelezen; één bestand is de hele clip, met de XML en .bim ernaast'),
    ("500", 35): ("af", 'MXF OP-Atom: meerdere .mxf-bestanden met dezelfde naam in verschillende mappen worden als één opname gezien, met het advies nooit één bestand los te kopiëren'),
    ("500", 36): ("af", 'MOV en MP4: de container wordt herkend en de fourcc in de kop bepaalt welk beeld erin zit; noemt de kop niets, dan zegt de software dat in plaats van te gokken'),
    ("500", 37): ("af", 'WAV en Broadcast Wave: RIFF/WAVE wordt gelezen en het bext-blok wordt apart gemeld, met het advies de tijdcode niet weg te gooien en niet om te zetten'),
    ("500", 38): ("af", 'AIFF: FORM/AIFF en AIFF-C worden herkend'),
    ("500", 39): ("af", 'DPX en OpenEXR: SDPX/XPDS en de OpenEXR-magic worden gelezen, met het advies de reeks aaneengesloten te houden'),
    ("500", 40): ("af", 'TIFF- en JPEG-reeksen: II*, MM* en FFD8FF worden gelezen, met hetzelfde advies plus de .xmp- en .dop-zijbestanden'),
    ("50", 25): ("gedeeltelijk", "eigen werkruimtes per rol: een beheerder maakt in het scherm Gebruikers een werkruimte (naam, soort scherm, en bij innemen een bron- en bestemmingsmap), vinkt aan welke rollen hem mogen gebruiken en ziet het resultaat meteen in de navigatie; de vaste rechtensets van de vier rollen zelf zijn nog niet los samen te stellen"),
    ("50", 31): ("gedeeltelijk", "mappen per werkruimte worden afgedwongen: hoort er een bron- of bestemmingsmap bij een werkruimte van de rol, dan weigert het dashboard een ingest buiten die mappen (`Store.mag_pad`); de uploadbevoegdheid zelf is nog rolbreed en niet per productie te beperken"),
    ("500", 186): ("af", "maandrapport: `--rapport maand --rapport-map MAP --maand jjjj-mm` telt per maand de opleveringen, bestanden, omvang, kaarten en klanten uit de manifesteren en zet ze in een tabel; naar het scherm of naar een bestand"),
    ("500", 187): ("af", "jaarrapport: `--rapport jaar` groepeert per jaar en telt per jaar de opleveringen en de omvang"),
    ("500", 188): ("af", "klantrapport: `--rapport klant --rapport-waarde \"Naam\"` laat alleen de opleveringen van die klant zien, met de totalen van die klant; de klantnaam komt sinds deze versie uit het manifest (`--opdrachtgever`), en een manifest zonder klant blijft eerlijk onder \"zonder klant\" staan"),
    ("500", 189): ("af", "productierapport: `--rapport productie` zet alles van één productie bij elkaar met de kaarten en de omvang"),
    ("500", 190): ("af", "kaartrapport: `--rapport kaart` laat per kaartnummer zien wat erop stond, wanneer het is ingenomen en waar het nu staat (het pad naar de gecontroleerde kopie)"),
    ("500", 1): ("af", "Sony: herkent XAVC S/HS (PRIVATE/M4ROOT/CLIP met de XML per clip, proxy's in SUB), XAVC/XDCAM (XDROOT/Clip met DISCMETA/MEDIAPRO/CUEUP-XML) en XDCAM EX (BPAV/CLPR) aan de mappen en de naamgeving; de XML-bestanden horen bij het beeld en mogen niet weg"),
    ("500", 2): ("af", "ARRI Alexa: herkent de reel-map (bijvoorbeeld A016R1K4) met de MXF- of QuickTime-bestanden plus het .ALE-bestand voor Avid en de XML-lijst; bestandsnamen worden nooit gewijzigd"),
    ("500", 3): ("af", "RED: herkent de .RDM-kaartmap met .RDC-mappen erin; meldt dat een lange opname uit R3D-segmenten van ongeveer 4 GB bestaat die alleen samen één clip vormen en dat de .RMD de look bevat"),
    ("500", 4): ("af", "Blackmagic: herkent .braw-clips met de naamgeving A001_datum_C001 en het .sidecar-bestand dat de Camera RAW-aanpassingen bevat; verhuist dat bestand, dan is de aanpassing weg"),
    ("500", 5): ("af", "Canon C-serie en EOS: herkent XFVC/REEL_xxxx (.MP4), CRM/REEL_xxxx (.CRM, Cinema RAW Light) en de XML die naast een film kan staan"),
    ("500", 6): ("af", "Panasonic: herkent AVCHD (PRIVATE/AVCHD/BDMV/STREAM met .MTS plus CLIPINF en PLAYLIST) en de Lumix-indeling; zonder CLIPINF en PLAYLIST is niet meer te zien welke stukken één opname zijn"),
    ("500", 7): ("af", "Nikon: herkent DCIM/1xxNCZ_x (en 100NIKON), .NEF voor foto's, .MOV/.MP4 en .NEV voor films, plus NC_FLLST.DAT dat bij het importeren hoort"),
    ("500", 8): ("af", "Fujifilm: herkent DCIM/100_FUJI (of een eigen naam na de drie cijfers) met .RAF en .MOV door elkaar in dezelfde map"),
    ("500", 9): ("af", "Leica: herkent DCIM/1xxLEICA met de DNG-reeksen en de bestandsnaam die met het mapnummer begint (L100/S101/Q102); alle LEICA-mappen horen mee, niet alleen de nieuwste"),
    ("500", 10): ("af", "DJI: herkent DCIM/100MEDIA en DJI_001 met de oude teller-naamgeving en de nieuwe datum-naamgeving; meldt dat de teller per map opnieuw begint en dat je dus in elke map moet kijken in plaats van alleen de laatste"),
    ("500", 11): ("af", "GoPro: herkent DCIM/100GOPRO met de hoofdstuk-nummering (GH/GX/GOPR/GP) en de .LRV- en .THM-bestanden; zegt dat hoofdstukken bij elkaar horen en dat de kleine bestanden weg mogen als de klant alleen beeld nodig heeft"),
    ("500", 12): ("af", "Insta360: herkent DCIM/Camera01 met .insv (X5/X4 in één bestand, X3 één per lens) en de .pb-bestanden in MISC/Camera01 met calibratie en sensorgegevens; zonder die .pb-bestanden is stabiliseren niet meer te doen"),
    ("500", 19): ("af", "Atomos-recorders: herkent de SCENE/SHOT/TAKE-mappen met ProRes-clips (000.mov en verder) en meldt dat de stukken in één TAKE-map bij elkaar horen en dat meerdere SCENE-mappen allemaal mee moeten"),
    ("500", 20): ("af", "Sound Devices: herkent de dagmappen (09Y10M15) met WAV-bestanden, de SOUNDDEV-map met SDINFO.TXT en de .SDA-bestanden van een nog niet afgesloten opname; die .SDA-bestanden blijven staan omdat ze te herstellen zijn"),
    ("500", 191): ("af", "uploadbewijs: `--uploadbewijs WACHTRIJ` bevestigt per afgeronde upload waar de kopie in de cloud staat, hoeveel mediabestanden er zijn en of die kopie nu nog gelijk is aan het manifest; een ontbrekende of gewijzigde kopie wordt met zoveel woorden gemeld in plaats van stil goedgekeurd"),
    ("500", 192): ("af", "verzendrapport: `--verzendrapport WACHTRIJ` zet elke upload op een rij met klant, productie, kaart, doelpad, omvang, tijdstip en de uitkomst van de controle, plus de mislukte taken met hun fout en het aantal pogingen"),
    ("500", 346): ("af", "meertalig: `--taal nl|en|beide` op rapporten, het uploadbewijs en het verzendrapport; bij beide staan Nederlands en Engels naast elkaar (\"Datum / Date\"), alle teksten staan in taal.py en een test bewaakt dat geen enkele tekst maar in één taal bestaat"),
    ("250", 124): ("af", "meertalig rapport: het rapport van de klant, de maand, het jaar, de productie en de kaart kan in het Nederlands, in het Engels of in beide talen naast elkaar; ook de opsomming, de tabelkoppen en de waarschuwingen zijn dan tweetalig"),
    ("500", 500): ("af", "buitenlandse uitbreiding: meerdere talen (nl/en/beide) en bedragen in euro én dollar — `--koers` of \"usd_koers\" in tarieven.json rekent de prijslijst, de kostenberekening en de CSV om; is er geen koers, dan zegt de software dat er geen koers is in plaats van er een te verzinnen"),
    ("250", 129): ("af", "klantoverzicht: `--klantoverzicht --rapport-map MAP` laat per klant per maand zien wat er is geleverd (opleveringen, kaarten, terabytes) en wat het kost, met subtotaal, btw en totaal; met `--koers` er ook in dollars"),
    ("250", 180): ("af", "klaarzetten voor facturatie: `--facturatie-csv BESTAND` schrijft de regels per klant per maand weg als CSV (puntkomma, UTF-8 met BOM) zodat de administratie ze direct kan inlezen"),
    ("250", 228): ("af", "boekhouding: `--boekhouding BESTAND` levert één regel per factuurpost met klant, periode, omschrijving, aantal, eenheid, tarief, bedrag, btw-tarief, btw-bedrag, totaal en betaaltermijn, plus een totaalregel per klant en maand"),
    ("250", 246): ("af", "facturatie-overzicht: wat er per maand aan wie is geleverd staat in het klantoverzicht en in de CSV; de bedragen komen uit het tarievenbestand, niet uit een aparte lijst"),
    ("500", 371): ("af", "facturatie-overzicht per maand: het klantoverzicht groepeert per klant en per maand, met de terabytes en de bedragen die daarbij horen"),
    ("500", 377): ("af", "betalingsvoorwaarden: de betaaltermijn staat in tarieven.json (\"betaaltermijn_dagen\", standaard 14) en is met `--betaaltermijn DAGEN` te overschrijven; hij staat in het overzicht en als kolom in beide CSV's"),
    ("500", 494): ("af", "koppeling met facturatie: het boekhoudbestand is één regel per post met vaste kolommen, dus te importeren zonder op te schonen; wat niet in het manifest staat (uren op locatie, voorrijkosten) wordt met zoveel woorden als handwerk gemeld"),
    ("500", 497): ("af", "webportaal: één zelfstandige pagina per oplevering die de klant zonder software opent — bestanden, groottes, controlewaarden, opnieuw nagekeken of niet, een uitleg om zelf te controleren en een akkoordblok om af te drukken; zonder internet, javascript of externe bestanden en met alle namen veilig overgenomen"),
    ("500", 361): ("af", "prijslijst per dienst: innemen, archiveren en uploaden per terabyte, uren op locatie, voorrijkosten en de btw, met een eigen tarievenbestand naast de app"),
    ("500", 362): ("af", "kostenberekening per draaidag: --kosten --tb 2 --uren 4 --voorrijkosten geeft een indicatie met losse posten, korting, btw en totaal, en kan als CSV naar de boekhouding"),
    ("500", 363): ("af", "pakketten: een vaste combinatie voor een kleine (tot 2 TB en 4 uur) of grote productie (tot 8 TB en 10 uur), met de inhoud op de regel en een weigering als de draaidag buiten het pakket valt"),
    ("50", 2): ("af", "leesfoutenrapport per bestand; de rest wordt wel overgezet en gecontroleerd"),
    ("50", 4): ("af", "systeembestanden, thumbnails en tijdelijke bestanden worden overgeslagen, met eigen patronen"),
    ("50", 8): ("af", "klein-eerst staat standaard aan, zodat een preview in de montage snel compleet is; ook groot-eerst en de volgorde van de kaart kunnen"),
    ("50", 11): ("af", "schijfcontrole vóór de ingest: gezondheid, slijtage, draaiuren en temperatuur, met een waarschuwing en vervangingsadvies"),
    ("50", 32): ("af", "afleverbewijs als PDF met kaart, productie, bestemmingen, controlelijst en een veld voor de handtekening"),
    ("50", 33): ("af", "hashlijst als CSV per draaidag (puntkomma en UTF-8 met BOM, zodat Excel het direct goed opent)"),
    ("50", 34): ("af", "het resultaatscherm wordt als afbeelding in het afleverbewijs gezet; lukt dat niet, dan staat dat er met de reden"),
    ("250", 24): ("af", "temperatuurbewaking tijdens de ingest met een instelbare grens en een melding per schijf"),
    ("250", 41): ("af", "vervangingsadvies op basis van slijtage, draaiuren, temperatuur en de gezondheidsmelding van het systeem"),
    ("50", 35): ("af", "logboek met filters op gebruiker, actie, kaart of productie en op periode, met een teller van het aantal getoonde regels"),
    ("50", 36): ("af", "melding bij een mislukte controle of een ingest met leesfouten: via een webhook of per sms (CheapConnect), nooit stil"),
    ("50", 37): ("af", "weekoverzicht uit de ingestgeschiedenis: kaarten, bestanden, verwerkte terabytes, mislukte innames en mislukte uploads"),
    ("250", 20): ("af", "parallelle stromen: een tot acht bestanden tegelijk, instelbaar per machine en met --stromen op de opdrachtregel"),
    ("250", 21): ("af", "buffergrootte instelbaar van 64 kB tot 64 MB (0 = automatisch), op de opdrachtregel met --buffer"),
    ("250", 27): ("af", "bestandsvolgorde per machine instelbaar: klein-eerst, groot-eerst of de volgorde van de kaart"),
    ("50", 9): ("af", "onderbrekingspunt met journaal per bestemming; opnieuw starten gaat verder"),
    ("50", 10): ("af", "rust tussen bestanden en een doorvoerplafond in MB/s"),
    ("50", 17): ("af", "ruimteprognose per bestemming, ook los te bekijken zonder te kopiëren"),
    ("50", 21): ("af", "de wachtrij toont per taak de status, de pogingen en hoe lang de taak al wacht; de lijst staat op leeftijd, oudste eerst (ook nieuwste-eerst en op kaartnummer)"),
    ("50", 23): ("af", "de cloudmap is per machine én met een padsjabloon per klant, productie, kaart, datum, jaar en maand in te delen; ontbrekende waarden krijgen een nette plaatsvervanger in plaats van een lege mapnaam"),
    ("250", 15): ("af", "uitsluitlijsten en eigen filters, inclusief de reden per overgeslagen bestand"),
    ("250", 23): ("af", "doorvoer over de hele ingest én per bestemming apart, met het aantal bestanden en de gemeten tijd per schijf; bij te weinig data blijft de snelheid leeg in plaats van verzonnen"),
    ("250", 25): ("af", "pauzeren, doorgaan en stoppen; de tussenstand blijft bewaard"),
    ("250", 28): ("af", "vooraf inventariseren: bestandslijst, totale omvang en ruimteprognose voor het kopiëren"),
    ("250", 29): ("af", "tussenstand bewaren in een journaal per bestemming"),
    ("250", 32): ("af", "elke schrijfactie wordt geforceerd naar de schijf en met --direct-schrijven wordt de schrijfsysteemcache overgeslagen, zodat ook bij stroomuitval de tussenstand op de schijf staat"),
    ("250", 33): ("af", "waarschuwing als de overdracht onder de twintig MB/s blijft"),
    ("250", 34): ("af", "doorvoerplafond in MB/s"),
    ("250", 35): ("af", "tellers in het resultaat én een eigen tellerweergave tijdens de ingest: aantal bestanden, omvang gedaan van totaal, tempo in MB/s, verstreken tijd en het aantal leesfouten, elke 120 ms bijgewerkt zonder de werkdraad aan het venster te laten komen"),
    ("250", 36): ("af", "herstel zonder dataverlies: niets wordt overschreven en de tussenstand blijft staan"),
    ("250", 51): ("af", "ruimte begroten per draaidag: nodig, vrij en welk deel van de schijf"),
    ("250", 92): ("af", "PBKDF2-HMAC-SHA256 met eigen salt en blokkade na vijf pogingen, plus een wachtwoordbeleid: na 365 dagen moet het vervangen worden en de laatste vijf wachtwoorden mogen niet terugkomen"),
    ("250", 93): ("af", "aanmeldingen staan in het logboek én gaan naar buiten: een mislukte aanmelding wordt altijd gemeld (met de reden en de machinenaam), een geslaagde aanmelding alleen als de beheerder dat zelf aanzet"),
    ("250", 99): ("af", "een geweigerde handeling staat als 'geweigerd' in het logboek en gaat als bericht naar de beheerder, met wie het probeerde, zijn rol en wat hij wilde; uit te zetten in de instellingen"),
    ("250", 101): ("af", "meerdere beheerders kunnen bestaan, de laatste beheerder is beschermd en er kan één reservebeheerder worden aangewezen die de taak kan overnemen; die is tegen verwijderen en uitzetten beschermd"),
    ("250", 104): ("af", "elke logregel krijgt een eigen zegel in een ketting (SHA-256 over de regel plus het zegel ervoor, met plaatsnummer); het dashboard toont of de ketting klopt en bij welke regel het misgaat"),
    ("250", 120): ("af", "verify_manifest rekent een kopie na en de software zoekt zelf uit welke kopieën aan hercontrole toe zijn (--verificatieplanning MAP --dagen N, oudste eerst)"),
}

VOLGENDE_BLOK = [
    "Formaten herkennen: ARRIRAW, R3D, BRAW, ProRes, DNxHR, X-OCN, XAVC, AVCHD, H.264/265, MXF en beeldreeksen (500-boek 21–40), elk met de bron erbij in `cameraherkenning.py`.",
    "De groepen van het 250-boek die nog openstaan — eerst de controle- en rapportagegroepen (250-boek 41–60).",
    "De rest van het 500-boek in groepen van twintig, te beginnen bij de opslag- en schijfopties.",
    "Twee kaartlezers tegelijk: echt meten op de hardware van Tom voordat dit als af geldt (50-boek 12).",
]


def titel_per_boek() -> dict[tuple[str, int], tuple[str, str]]:
    uit: dict[tuple[str, int], tuple[str, str]] = {}
    for boek, groepen in (("50", G50), ("250", G250), ("500", groepen500())):
        nummer = 0
        for _letter, _titel, items in groepen:
            for naam, uitleg in items:
                nummer += 1
                uit[(boek, nummer)] = (naam, uitleg)
    return uit


def groepsnummers(boek_letter: str, boek: str = "250") -> list[int]:
    groepen = G250 if boek == "250" else groepen500() if boek == "500" else G50
    nummer = 0
    uit = []
    for letter, _titel, items in groepen:
        for _naam, _uitleg in items:
            nummer += 1
            if letter == boek_letter:
                uit.append(nummer)
    return uit


def bouw() -> str:
    titels = titel_per_boek()
    keuze = [("50", n) for n in KEUZE50]
    keuze += [("250", n) for n in KEUZE250]
    keuze += [("250", n) for letter in GROEPEN250 for n in groepsnummers(letter, "250")]
    keuze += [("500", n) for n in KEUZE500]
    keuze += [("500", n) for letter in GROEPEN500 for n in groepsnummers(letter, "500")]
    keuze = sorted(set(keuze), key=lambda p: ({"50": 0, "250": 1, "500": 2}[p[0]], p[1]))

    af = [k for k in keuze if STATUS.get(k, ("open", ""))[0] == "af"]
    deel = [k for k in keuze if STATUS.get(k, ("open", ""))[0] == "gedeeltelijk"]
    open_ = [k for k in keuze if STATUS.get(k, ("open", ""))[0] == "open"]

    regels = [
        "# Voortgang media ingest",
        "",
        "Deze lijst volgt de opties die in de chat zijn aangevinkt. Alleen een optie die echt in de",
        "software zit staat op af; twijfel telt als open.",
        "",
        "## Stand van zaken",
        "",
        f"- Aangevinkt: **{len(keuze)}** opties — {len(KEUZE50)} uit het 50-boek, "
        f"{len(set(KEUZE250) | {n for letter in GROEPEN250 for n in groepsnummers(letter, '250')})} "
        f"uit het 250-boek (losse nummers plus de groepen {' en '.join(GROEPEN250)}), en "
        f"{len(set(KEUZE500) | {n for letter in GROEPEN500 for n in groepsnummers(letter, '500')})} "
        f"uit het 500-boek (losse nummers plus {len(GROEPEN500)} hele groepen).",
        f"- Af: **{len(af)}**.",
        f"- Gedeeltelijk: **{len(deel)}**.",
        f"- Open: **{len(open_)}**.",
        "",
        "> Naast deze lijst staat de fundering die eerder apart is gevraagd — aanmelden, vier rollen met",
        "> rechten, gebruikersbeheer en de OneDrive-uploadwachtrij — als versie 0.3.0, het",
        "> robuustheidsblok als versie 0.4.0 en de bootbare schijf als versie 0.5.0 in de release.",
        "",
        "## Af",
        "",
    ]
    for sleutel in af:
        naam, _uitleg = titels[sleutel]
        _status, reden = STATUS[sleutel]
        regels.append(f"- **{naam}** ({sleutel[0]}-boek {sleutel[1]}) — {reden}")

    regels += [
        "",
        "## Gedeeltelijk af",
        "",
    ]
    for sleutel in deel:
        naam, _uitleg = titels[sleutel]
        _status, reden = STATUS[sleutel]
        regels.append(f"- **{naam}** ({sleutel[0]}-boek {sleutel[1]}) — {reden}")

    regels += ["", "## Als eerste aan de beurt", ""]
    regels += [f"{i}. {punt}" for i, punt in enumerate(VOLGENDE_BLOK, start=1)]

    for boek, kop in (("50", "50-boek"), ("250", "250-boek"), ("500", "500-boek")):
        regels += ["", f"## {kop}", "", "| Nr | Optie | Status |", "| --- | --- | --- |"]
        for sleutel in [k for k in keuze if k[0] == boek]:
            naam, _uitleg = titels[sleutel]
            status = STATUS.get(sleutel, ("open", ""))[0]
            regels.append(f"| {sleutel[1]} | {naam} | {status} |")

    regels += ["", "---", "",
               "Deze lijst wordt met `tools/maak_voortgang.py` opnieuw opgebouwd zodra er werk is",
               "afgerond; de status staat in dat script, niet in dit bestand.", ""]
    return "\n".join(regels)


def main() -> int:
    tekst = bouw()
    UIT.write_text(tekst, encoding="utf-8")
    kop = [r for r in tekst.splitlines() if r.startswith("- Aangevinkt") or r.startswith("- Af:")
           or r.startswith("- Gedeeltelijk") or r.startswith("- Open")]
    print(UIT)
    print("\n".join(kop))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
