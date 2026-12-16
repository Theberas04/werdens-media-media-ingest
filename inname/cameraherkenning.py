"""Herkenning van camerakaarten: welk merk, welk formaat, en wat je dan moet meenemen.

Veel kaarten zien er in een bestandslijst hetzelfde uit, maar niet elke kaart mag
hetzelfde behandeld worden. Een RED-kaart bestaat uit R3D-segmenten met een RMD
naast zich; haal je zo'n segment of dat metadata-bestand eruit, dan is de clip
kort of het beeld weg. Een GoPro-kaart heeft juist .LRV- en .THM-bestanden die je
prima kunt overslaan. Deze module herkent de structuur aan de mappen, de
bestandsextensies en de naamgeving, en zegt dan wat je vooral niet moet weglaten.

Elke regel in ``STRUCTUREN`` heeft een ``bron``: de documentatie waar de mappen en
extensies vandaan komen. Staat een merk er niet in, dan zegt de herkenning dat ze
het niet weet en geldt het veilige advies: neem de hele kaart mee, niets uitkiezen.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

MAX_DIEPTE = 5


@dataclass(frozen=True)
class Structuur:
    """Eén kaartstructuur: waar je hem aan herkent en wat je dan moet weten."""

    naam: str
    soort: str
    mappen: tuple[str, ...] = ()
    extensies: tuple[str, ...] = ()
    # Extensies die alleen dit merk gebruikt (KineRAW, Cine RAW, ARRI RAW, BRAW). Die zijn op
    # zichzelf al bewijs: een .krw komt niet van een andere camera. Losse extensies als .mov en
    # .wav zeggen niets en horen hier dus niet te staan.
    eigen_extensies: tuple[str, ...] = ()
    naampatronen: tuple[str, ...] = ()
    bijzonderheid: str = ""
    advies: tuple[str, ...] = ()
    nooit_overslaan: tuple[str, ...] = ()
    bron: str = ""


STRUCTUREN: tuple[Structuur, ...] = (
    Structuur(
        naam="Sony (XAVC S / XAVC HS, spiegelreflex en cinema)",
        soort="merk",
        mappen=("private/m4root", "m4root/clip", "private/m4root/sub", "mp_root"),
        extensies=(".mp4", ".xml"),
        naampatronen=(r"^c\d{4}(m\d{2})?\.xml$",),
        bijzonderheid="Beeld staat in PRIVATE/M4ROOT/CLIP (XAVC S); de bijbehorende "
                      "XML-bestanden horen per clip bij het beeld. Proxy's staan in SUB.",
        advies=("Neem PRIVATE/M4ROOT in zijn geheel mee.",
                "Laat de .XML naast elke clip staan: daar zit de metadata in.",
                "De map THMBNL mag je overslaan; dat zijn alleen voorbeelden."),
        nooit_overslaan=(".xml",),
        bron="https://sony.com/electronics/support/articles/00345863, "
             "https://helpguide.sony.net/ilc/2540/v1/en/contents/252h_import_pc.html",
    ),
    Structuur(
        naam="Sony (XAVC / XDCAM, MXF in XDROOT)",
        soort="merk",
        mappen=("xdroot/clip", "xdroot/edit", "bpx/"),
        extensies=(".mxf", ".xml", ".bim", ".smi"),
        naampatronen=(r"^cueup\.xml$", r"^discmeta\.xml$", r"^mediapro\.xml$"),
        bijzonderheid="Clips staan als .MXF in XDROOT/Clip met losse XML-bestanden "
                      "ernaast (DISCMETA.XML, MEDIAPRO.XML, CUEUP.XML).",
        advies=("Neem XDROOT in zijn geheel mee, inclusief de XML-bestanden.",
                "Sla het montageprogramma te lijf met de hele structuur, niet met losse MXF's."),
        nooit_overslaan=(".xml", ".bim", ".smi", ".mxf"),
        bron="https://helpguide.sony.net/di-app/cb/v1/en/Content/Supported_devices.htm",
    ),
    Structuur(
        naam="Sony (XDCAM EX, BPAV)",
        soort="merk",
        mappen=("bpav/clpr", "bpav/take", "bpav/general"),
        extensies=(".mp4", ".xml", ".smi"),
        bijzonderheid="XDCAM EX zet de clips in BPAV/CLPR met de bijbehorende "
                      "metadatabestanden in BPAV/GENERAL.",
        advies=("Neem de map BPAV als geheel mee; zonder de metadata is het materiaal "
                "niet meer te koppelen."),
        nooit_overslaan=(".xml", ".smi"),
        bron="https://www.telestream.net/pdfs/app-notes/app_Camera_Ingest.pdf",
    ),
    Structuur(
        naam="ARRI ALEXA (reel-map met MXF/ProRes en ALE)",
        soort="merk",
        mappen=("arri", "alexa"),
        extensies=(".mxf", ".mov", ".ale", ".xml", ".ari"),
        naampatronen=(r"^[a-z]\d{3}[cr]\d{3}_\d{6}_[a-z0-9]{4}\.(mxf|mov)$",),
        bijzonderheid="De camera maakt per reel een map met de reelnaam (bijvoorbeeld "
                      "A016R1K4) met daarin de MXF- of QuickTime-bestanden plus een "
                      "XML-lijst en een ALE-bestand voor Avid.",
        advies=("Neem de reel-map in zijn geheel mee, met de .ALE en .XML erbij.",
                "ARRI-bestandsnamen nooit wijzigen; daarin zit het kaartnummer en de datum."),
        nooit_overslaan=(".ale", ".xml", ".mxf", ".ari"),
        bron="https://arri.com/resource/blob/31906/5041b6a03f1200b16e8815d1c7384f89/"
             "arri-mxf-dnxhd-white-paper-for-alexa-sup9-0-data.pdf",
    ),
    Structuur(
        naam="RED (RDM met RDC-mappen, R3D-segmenten)",
        soort="merk",
        mappen=(".rdm", ".rdc"),
        extensies=(".r3d", ".rmd", ".rdm"),
        naampatronen=(r"^[a-z]\d{3}_c\d{3}_\d{5}.+\.r3d$",),
        bijzonderheid="Een lange opname is in stukken van ongeveer 4 GB geknipt, die in "
                      "één .RDC-map bij elkaar horen; pas samen vormen ze één clip. De "
                      ".RMD ernaast bevat de aanpassingen aan ISO, witbalans en look.",
        advies=("Neem de hele .RDM-map mee, met alle .RDC-mappen erin.",
                "Nooit losse R3D-segmenten uitkiezen en nooit R3D's hernoemen.",
                "Zonder de .RMD vervalt het beeld naar de standaardinstellingen."),
        nooit_overslaan=(".r3d", ".rmd"),
        bron="https://docs.red.com/955-0047/MediaOperationGuide/Content/6_Offload_Media/"
             "Offload_Data_From_Media_to_Your_Computer.htm",
    ),
    Structuur(
        naam="Blackmagic (BRAW met sidecar)",
        soort="merk",
        mappen=("stills",),
        extensies=(".braw", ".sidecar", ".mov"),
        naampatronen=(r"^[a-z]\d{3}_\d{8}_c\d{3}(_\d+)?\.braw$",),
        bijzonderheid="Elke clip is één .braw-bestand. Daarnaast kan een .sidecar-bestand "
                      "staan met de Camera RAW-aanpassingen; verhuist dat bestand, dan "
                      "opent de clip weer zoals gefilmd.",
        advies=("Neem de hele kaartmap mee, inclusief de .sidecar-bestanden.",
                "Nooit clips hernoemen; de naam bevat camera, reel, datum en clipnummer."),
        nooit_overslaan=(".braw", ".sidecar"),
        bron="https://documents.blackmagicdesign.com/UserManuals/BlackmagicCinemaCameraManual.pdf",
    ),
    Structuur(
        naam="Canon EOS (XF-AVC S en XF-HEVC S, Cinema RAW Light)",
        soort="merk",
        mappen=("xfvc", "crm", "xfd", "contents"),
        extensies=(".mp4", ".crm", ".mxf", ".xml"),
        naampatronen=(r"^reel_\d{4}$",),
        bijzonderheid="Films staan in XFVC/REEL_xxxx (.MP4) en RAW-films in "
                      "CRM/REEL_xxxx (.CRM). Staat 'nieuwsmetadata' aan, dan schrijft de "
                      "camera een XML naast de film.",
        advies=("Neem DCIM, XFVC en CRM samen mee; laat geen van de drie achter.",
                "De XML naast een film hoort bij die film."),
        nooit_overslaan=(".crm", ".xml"),
        bron="https://cam.start.canon/en/C022/manual/html/UG-08_Set-up_0030.html",
    ),
    Structuur(
        naam="Panasonic en AVCHD (BDMV met MTS)",
        soort="merk",
        mappen=("private/avchd/bdmv", "avchd/bdmv", "private/pana_grp"),
        extensies=(".mts", ".m2ts", ".cpi", ".mpl", ".bdm"),
        bijzonderheid="De clips staan in AVCHD/BDMV/STREAM als .MTS. CLIPINF en PLAYLIST "
                      "beschrijven welke stukken bij elkaar horen; een lange opname is in "
                      "stukken geknipt.",
        advies=("Neem de hele AVCHD-map mee, niet alleen STREAM.",
                "Zonder CLIPINF en PLAYLIST is niet meer te zien welke stukken één opname vormen."),
        nooit_overslaan=(".mts", ".m2ts", ".cpi", ".mpl", ".bdm"),
        bron="https://clipmerge.com/blog/camcorder-avchd-files-explained",
    ),
    Structuur(
        naam="Nikon Z (DCIM met NCZ-map, NEF en MOV)",
        soort="merk",
        mappen=("nikon", "100ncz", "101ncz", "102ncz", "100nikon"),
        extensies=(".nef", ".mov", ".mp4", ".nev"),
        naampatronen=(r"^_?dsc\d{4}\.(nef|mov|mp4)$", r"^nc_fllst\.dat$"),
        bijzonderheid="Films staan in dezelfde DCIM-map als de foto's; N-RAW komt als "
                      ".NEV. Het bestand NC_FLLST.DAT hoort bij het importeren van films.",
        advies=("Neem DCIM en de map NIKON samen mee, inclusief NC_FLLST.DAT.",
                "Laat de NEF's naast de films staan; die horen bij dezelfde opname."),
        nooit_overslaan=(".nef", ".nev", ".mov", "nc_fllst.dat"),
        bron="https://onlinemanual.nikonimglib.com/z7_z6/en/09_menu_guide_03_02.html",
    ),
    Structuur(
        naam="Fujifilm (DCIM met 100_FUJI, RAF en MOV)",
        soort="merk",
        mappen=("100_fuji", "_fuji"),
        extensies=(".raf", ".mov", ".jpg"),
        naampatronen=(r"^_?dsf\d{4}\.(raf|mov|jpg)$",),
        bijzonderheid="Foto's en films staan in dezelfde map (DCIM/100_FUJI of een eigen "
                      "naam na de drie cijfers). RAF is het raw-formaat.",
        advies=("De hele map onder DCIM meenemen; foto's en films horen bij elkaar.",
                "Een eigen mapnaam na de drie cijfers is normaal en geen fout."),
        nooit_overslaan=(".raf", ".mov"),
        bron="https://pal2tech.com/guides/camera/fujifilm-camera-file-and-folder-naming-setup",
    ),
    Structuur(
        naam="DJI (DJI_0001 in DCIM/100MEDIA)",
        soort="merk",
        mappen=("dji_001", "dji_002"),
        extensies=(".mp4", ".srt", ".lrf", ".dng"),
        naampatronen=(r"^dji_\d{4}\.mp4$", r"^dji_\d{14}_\d{4}_[a-z]\.mp4$"),
        bijzonderheid="Bij de oudere naamgeving loopt de teller per map: na 0999 begint de "
                      "camera in 101MEDIA opnieuw bij DJI_0001. Een nieuwer bestand kan dus "
                      "in een oudere map staan.",
        advies=("Nooit alleen de laatste map meenemen: kijk in elke map op datum.",
                "Neem de .SRT-meetgegevens en de .LRF-voorbeeldbestanden mee als de klant "
                "die wil; ze horen bij de opname."),
        nooit_overslaan=(".mp4",),
        bron="https://forum.dji.com/thread-277539-1-1.html, "
             "https://allmycameras.com/dji-drone-file-names-explained",
    ),
    Structuur(
        naam="GoPro (DCIM met 100GOPRO, GH/GX en GOPR)",
        soort="merk",
        mappen=("100gopro", "101gopro", "102gopro"),
        extensies=(".mp4", ".lrv", ".thm", ".360"),
        naampatronen=(r"^(gx|gh|gl|gopr|gp\d{2})\d{4}\.(mp4|lrv|thm)$",),
        bijzonderheid="Een lange opname is in hoofdstukken geknipt: GH010042, GH020042 en "
                      "GH030042 zijn samen één film. Op de kaart staan ook .LRV "
                      "(lage resolutie-voorbeeld) en .THM (beeldje).",
        advies=("Hoofdstukken bij elkaar houden; sorteer op de laatste vier cijfers, niet op naam.",
                "De .LRV- en .THM-bestanden mogen weg als de klant alleen het beeld nodig heeft — "
                "zeg dat wel voordat je ze overslaat."),
        nooit_overslaan=(),
        bron="https://clipmerge.com/blog/gopro-file-names-and-chapters",
    ),
    Structuur(
        naam="Insta360 (200-graden, .insv met .lrv en .pb)",
        soort="merk",
        mappen=("camera01", "camera02", "misc/camera01"),
        extensies=(".insv", ".insp", ".lrv", ".pb"),
        naampatronen=(r"^(vid|lrv|img)_\d{8}_\d{6}_\d{2}_\d{3}\.(insv|lrv)$",),
        bijzonderheid="Een opname van de X5 en X4 zit in één .insv met beide lenzen; de X3 "
                      "schreef één bestand per lens (_00_ en _10_). Bij elk mediabestand hoort "
                      "een .pb-bestand in MISC/Camera01 met de calibratie en de sensorgegevens.",
        advies=("Neem DCIM én MISC mee; zonder de .pb-bestanden is niet meer te stabiliseren "
                "of te kalibreren.",
                "Nooit hernoemen: in de bestandskop staat het oorspronkelijke kaartpad."),
        nooit_overslaan=(".insv", ".pb", ".lrv"),
        bron="https://github.com/Schabo/orbis-reframe/blob/main/docs/formats/insta360-x5.md",
    ),
    Structuur(
        naam="Leica (DCIM met 100LEICA, DNG-reeksen)",
        soort="merk",
        mappen=("100leica", "101leica", "102leica"),
        extensies=(".dng", ".jpg", ".mov"),
        naampatronen=(r"^[lsq]\d{7}\.(dng|jpg|mov)$",),
        bijzonderheid="Leica nummert per map van 100LEICA op; de bestandsnaam begint met de "
                      "mapnummer-variant (L100, S101, Q102). Na 9999 foto's gaat de teller in "
                      "een nieuwe map weer op 0001 verder.",
        advies=("Alle DCIM-mappen met een LEICA-naam meenemen, niet alleen de nieuwste.",
                "DNG's zijn het negatief; nooit omzetten bij het innemen."),
        nooit_overslaan=(".dng",),
        bron="https://manua.ls/leica/sl3-s/manual?p=116",
    ),
    Structuur(
        naam="Atomos-recorder (SCENE/SHOT/TAKE met ProRes)",
        soort="merk",
        mappen=("scene/shot/take", "scene", "take"),
        extensies=(".mov",),
        naampatronen=(r"^[a-z0-9]{1,8}_s\d{3}_s\d{3}_t\d{3}(_\d+)?\.mov$", r"^00\d\.mov$"),
        bijzonderheid="Een FAT32-schijf krijgt de mappen SCENE/SHOT/TAKE; elk bestand heet "
                      "000.mov en verder. Bij een langdurige opname staan er meerdere stukken "
                      "van ongeveer 4 minuten in één TAKE-map.",
        advies=("Neem de hele SCENE-map mee; de stukken in één TAKE-map horen bij elkaar.",
                "Ook meerdere SCENE-mappen meenemen als de recorder opnieuw is gestart."),
        nooit_overslaan=(),
        bron="https://manuals.plus/m/ed55f3e2cf1b4dd931f6f26bc706803d47b9ca47d37befdb5d2c4ed84b1c3371.pdf",
    ),
    Structuur(
        naam="Sound Devices (dagmap met WAV en iXML)",
        soort="merk",
        mappen=("sounddev",),
        extensies=(".wav", ".sda", ".txt", ".mp3", ".flac"),
        naampatronen=(r"^s\d{3}t\d{2}(_\d+)?\.wav$", r"^\d{2}y\d{2}m\d{2}-\d{3}\.wav$",
                      r"^reel-", r"^sdinfo\.txt$"),
        bijzonderheid="De recorder maakt per dag een eigen map (bijvoorbeeld 09Y10M15) met "
                      "daarin de WAV-bestanden. Tijdens het opnemen staat er een .SDA-bestand "
                      "dat pas bij het stoppen een WAV wordt; dat bestand is nog te redden als "
                      "de opname is afgebroken. In de kop van elk WAV-bestand staat de iXML- en "
                      "BEXT-informatie met tijdcode en scène.",
        advies=("Alle dagmappen meenemen, ook de oudste op de kaart.",
                "Laat .SDA-bestanden staan; die zijn nog te herstellen en horen niet weggegooid.",
                "De bestanden niet omzetten: de iXML- en BEXT-gegevens zijn dan weg."),
        nooit_overslaan=(".wav", ".sda", ".flac", ".txt"),
        bron="https://sounddevices.com/wp-content/uploads/2019/01/552_en-UserGuide.pdf, "
             "https://cdn.sounddevices.com/wp-content/uploads/2019/01/970-UG-v233-web-1.pdf",
    ),

    Structuur(
        naam="Z CAM (E2-serie)",
        soort="merk",
        mappen=("misc/profile",),
        extensies=(".mov", ".mp4"),
        bijzonderheid="Z CAM schrijft het beeld in DCIM/<nummer>MEDIA (100MEDIA, 101MEDIA) en "
                      "bewaart de camera-instellingen en profielen in /MISC/profile. De bestanden "
                      "zijn MOV of MP4 met H.265 of H.264.",
        advies=("Neem de hele kaart mee, ook de map MISC met de instellingen daarin.",
                "De opname is MOV of MP4 (H.265): met dezelfde kopie is het bestand compleet, dus "
                "niet omzetten.",
                "Zonder de profielmap is de opname niet met dezelfde look opnieuw te maken."),
        nooit_overslaan=(".mov", ".mp4", ".profile"),
        bron="https://z-cam.com/wp-content/uploads/2019/10/Z-CAM-E2-User-Manual-draft-v0.6-FW0.89-.pdf, "
             "https://raw.githubusercontent.com/imaginevision/Z-Camera-Doc/master/E1/http.md",
    ),
    Structuur(
        naam="Kinefinity (MAVO, TERRA)",
        soort="merk",
        extensies=(".dng", ".mov"),
        eigen_extensies=(".krw",),
        bijzonderheid="Kinefinity schrijft KineRAW (.krw) of CinemaDNG (.dng) en kan ook ProRes "
                      "422HQ of 4444 in de camera wegschrijven. De LUT die bij de opname hoort, "
                      "wordt in de clipmap gezet.",
        advies=("Geef de clipmap in zijn geheel mee: de LUT die bij die opname hoort staat erin.",
                "KineRAW en CinemaDNG zijn de oorspronkelijke gegevens: niet omzetten naar ProRes, "
                "dat kan altijd nog.",
                "De KineStation-software zet de opname om; laat de oorspronkelijke bestanden "
                "daarbij staan."),
        nooit_overslaan=(".krw", ".dng"),
        bron="https://kinefinity.com/faq-kinestation, https://kinefinity.com/en/firmware-kineos4",
    ),
    Structuur(
        naam="Vision Research (Phantom)",
        soort="merk",
        extensies=(".cin",),
        eigen_extensies=(".cine",),
        bijzonderheid="Phantom-camera's van Vision Research schrijven Cine RAW (.cine) op een "
                      "CineMag; naast Cine RAW kan er ook ProRes 422HQ op dezelfde magazijnschijf "
                      "staan. De opnamen zijn kort en per seconde extreem groot.",
        advies=("Reken op honderden gigabytes per opgenomen minuut: begin vroeg en neem de "
                "CineMag-lezer mee.",
                "Het materiaal staat in het geheugen van de camera: niets uitzetten of loskoppelen "
                "voordat er gekopieerd is.",
                "Herhaal de kopie en vergelijk de hashes, ook als dat lang duurt: aan dit materiaal "
                "kun je niet opnieuw komen."),
        nooit_overslaan=(".cine", ".cin"),
        bron="https://phantomhighspeed.com/ (Vision Research, handleidingen Phantom Flex4K en "
             "C-serie: Cine RAW en CineMag)",
    ),
    Structuur(
        naam="Aaton (Cantar geluidsrecorder)",
        soort="merk",
        extensies=(".wav",),
        naampatronen=(r"^[^=]{2,12}=[^=]{2,24}=_?\d{2}\.wav$",
                      r"^[^_]{2,12}_[^_]{2,24}__\d{2}\.wav$"),
        bijzonderheid="De Cantar sorteert niet op partities maar in een Project-map met per "
                      "werkdag een map eronder; elke track wordt een eigen mono-iso WAV-BWF "
                      "bestand met de naam XXnnnn==SSSSSSSStNN==_TT.wav: de FileTag, een "
                      "scheidingsteken, de scene en take, en het tracknummer.",
        advies=("De hele Project-map bewaren: het werkdagmateriaal van dezelfde dag hoort bij "
                "elkaar.",
                "De bestandsnaam is de administratie: hernoem niets, want de montage zoekt op de "
                "scene, de take en het tracknummer.",
                "De Cantar kan op vier dragers tegelijk opnemen (interne SSD, twee SD-kaarten en "
                "USB); laat die reservekopie staan tot de ingest klaar is."),
        nooit_overslaan=(".wav", ".txt", ".csv"),
        bron="https://docs.visono.se/aaton_cantar_mini_man.pdf",
    ),
)

# Wat altijd moet blijven staan, wat het merk ook is: dit zijn geen mediabestanden maar
# de administratie van de kaart eromheen.
ALTIJD_MEENEMEN = (".xml", ".ale", ".rmd", ".sidecar", ".pb", ".dat", ".bim", ".smi",
                   ".cpi", ".mpl", ".bdm", ".crm")

VEILIG_ADVIES = (
    "Neem de hele kaart mee en kies niets uit; deze structuur is niet met zekerheid te herkennen.",
    "Controleer handmatig of er naast het beeld nog metadata- of meetgegevensbestanden staan.",
)


def _bestanden(bron: Path, max_diepte: int = MAX_DIEPTE) -> tuple[list[str], list[str], list[str]]:
    """Loop de kaart door: mappen, extensies en bestandsnamen (begrensd)."""
    mappen: list[str] = []
    extensies: list[str] = []
    namen: list[str] = []
    basis = bron.resolve()
    for pad in basis.rglob("*"):
        try:
            rel = pad.relative_to(basis)
        except ValueError:  # pragma: no cover - kan niet voorkomen met rglob
            continue
        if len(rel.parts) > max_diepte:
            continue
        if pad.is_dir():
            mappen.append(rel.as_posix().lower())
            continue
        namen.append(pad.name.lower())
        extensies.append(pad.suffix.lower())
    return mappen, extensies, namen


def herken(bron: str | Path) -> dict:
    """Herken de kaartstructuur en geef het advies dat erbij hoort.

    Geeft ``treffers`` (met bewijs per structuur), de beste ``beste`` en het
    ``advies``. Wordt er niets met zekerheid herkend, dan blijft ``beste`` leeg en
    geldt het veilige advies: alles meenemen.
    """
    map_ = Path(bron).expanduser()
    if not map_.is_dir():
        raise ValueError(f"Geen bestaande kaartmap: {map_}")
    mappen, extensies, namen = _bestanden(map_)
    map_set = set(mappen)
    ext_telling: dict[str, int] = {}
    for ext in extensies:
        ext_telling[ext] = ext_telling.get(ext, 0) + 1

    treffers = []
    for structuur in STRUCTUREN:
        bewijs: list[str] = []
        punten = 0
        sterk = False
        for deel in structuur.mappen:
            if any(deel in map_naam for map_naam in map_set):
                punten += 3
                sterk = True
                bewijs.append(f"map met '{deel}'")
        for ext in structuur.extensies:
            if ext_telling.get(ext):
                punten += 2
                bewijs.append(f"{ext_telling[ext]}× {ext}")
        for ext in structuur.eigen_extensies:
            if ext_telling.get(ext):
                # Een eigen bestandsvorm is net zo sterk als een mapnaam: .krw komt alleen van
                # Kinefinity, .cine alleen van een Phantom.
                punten += 4
                sterk = True
                bewijs.append(f"{ext_telling[ext]}× {ext} (eigen bestandsvorm)")
        for patroon in structuur.naampatronen:
            if any(re.match(patroon, naam) for naam in namen):
                punten += 2
                sterk = True
                bewijs.append(f"naamgeving '{patroon}'")
                break
        if punten:
            treffers.append({"naam": structuur.naam, "soort": structuur.soort,
                             "punten": punten, "sterk": sterk, "bewijs": bewijs,
                             "bijzonderheid": structuur.bijzonderheid,
                             "advies": list(structuur.advies),
                             "nooit_overslaan": list(structuur.nooit_overslaan),
                             "bron": structuur.bron})
    treffers.sort(key=lambda treffer: (-treffer["punten"], treffer["naam"]))
    # Alleen een mapnaam of een herkenbare bestandsnaam telt als bewijs; losse
    # extensies als .mov en .xml komen bij te veel merken voor om iets te bewijzen.
    beste = treffers[0] if treffers and treffers[0]["sterk"] and treffers[0]["punten"] >= 4 else None
    if beste:
        advies = list(beste["advies"])
        zekerheid = "herkend"
    else:
        advies = list(VEILIG_ADVIES)
        zekerheid = "onbekend"
    ontbrekend = [ext for ext in ALTIJD_MEENEMEN if ext_telling.get(ext)]
    # Welke formaten staan er werkelijk op de kaart? Dat blijkt uit de kop van de
    # bestanden (fourcc, magic bytes) en uit de mappen, niet uit het merk.
    try:
        from formaten.formaten import formaten_op_kaart

        formaten = formaten_op_kaart(map_)
    except Exception as fout:  # pragma: no cover - mag de herkenning nooit laten vallen
        formaten = [{"formaat": "", "aantal": 0, "zekerheid": "onbekend", "bewijs": [str(fout)],
                     "advies": [], "nooit_overslaan": [], "bijzonderheid": "", "optie": 0,
                     "bron": "", "voorbeeld": ""}]
    return {
        "map": str(map_),
        "formaten": formaten,
        "zekerheid": zekerheid,
        "naam": beste["naam"] if beste else "",
        "soort": beste["soort"] if beste else "",
        "bijzonderheid": beste["bijzonderheid"] if beste else "",
        "advies": advies,
        "bron": beste["bron"] if beste else "",
        "treffers": treffers,
        "aantal_bestanden": len(namen),
        "extensies": dict(sorted(ext_telling.items(), key=lambda kv: (-kv[1], kv[0]))),
        "bijzondere_bestanden": sorted(set(ontbrekend)),
        "nooit_overslaan": sorted({ext for ext in (beste["nooit_overslaan"] if beste else [])}
                                  | set(ALTIJD_MEENEMEN)),
    }


def waarschuw_voor_filter(herkenning: dict, patronen: list[str] | tuple[str, ...]) -> list[str]:
    """Meld het als een filter bestanden zou weglaten die juist mee moeten.

    Een oversla-filter is bedoeld voor systeembestanden en rommel. Raakt hij een
    sidecar of een segment dat bij het beeld hoort, dan moet dat gezegd worden —
    stil overslaan is precies de fout die deze software moet voorkomen.
    """
    waarschuwingen: list[str] = []
    for patroon in patronen:
        laag = str(patroon).lower().strip()
        if not laag:
            continue
        for ext in herkenning.get("nooit_overslaan", []):
            if ext in laag or (ext.lstrip(".") and ext.lstrip(".") in laag):
                waarschuwingen.append(
                    f"Filter '{patroon}' raakt {ext}-bestanden die bij het beeld horen; "
                    "die horen mee te gaan.")
    return waarschuwingen
