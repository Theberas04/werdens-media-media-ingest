"""Het Canon-camera-ecosysteem bij de inname: van kaartstructuur tot archiefprofiel.

Canon schrijft zijn kaarten anders dan Sony, en dat merk je zodra je een kaart
openmaakt. Waar Sony met ``XDROOT``/``M4ROOT`` werkt, heeft Canon twee generaties:

* **De oudere Cinema EOS en de XF-serie** zetten alles onder één ``CONTENTS``-map.
  Daarin staat ``CLIPS001`` met per clip een map (of los bestand) ``.MXF`` en daar
  naast de begeleidende bestanden: ``.XML`` (met de codecgegevens en het
  serienummer), ``.SIF``, ``.CIF`` (de clipinformatie), ``.CPF`` en ``.THM``. Het
  hart van die administratie is ``INDEX.MIF`` in ``CONTENTS/CLIPS001``; zonder dat
  bestand ziet Canon-software de kaart niet meer als één geheel.
* **De nieuwere EOS R- en Cinema EOS-body's** splitsen het beeld over ``DCIM``
  (foto's), ``XFVC/REEL_xxxx`` (gewone film, ``.MP4`` — XF-AVC S of XF-HEVC S) en
  ``CRM/REEL_xxxx`` (Cinema RAW Light, ``.CRM``), met ``MISC`` voor de
  camera-instellingen. Elke ``REEL_xxxx``-map houdt tot 999 bestanden; de clip krijgt
  het nummer ``C001``–``C999`` en na 999 wordt de letter een ``D``.

Wat je aan het **echte materiaal** kunt narekenen en wat niet:

* Aan de **bestandskop** van een ``.crm`` is het Cinema RAW Light wél te zien. Een
  CRM is een ISO-basismediablebestand (net als MP4/MOV) dat begint met een ``ftyp``-
  box met het merk ``crx `` (bytes 4–11: ``66 74 79 70 63 72 78 20``). Foto's (``.CR3``)
  gebruiken **hetzelfde** merk, dus het merk alleen zegt niets; het is de privé-
  ``uuid``-box binnen ``moov`` met daarin ``CNCV`` (Canon Compressor Version) die het
  verschil maakt: die begint met ``CanonCRM`` bij een film en met ``CanonCR3`` bij een
  foto. Het beeldspoor gebruikt de fourcc ``CRAW``.
* De **mapstructuur** is narekenbaar: ``CONTENTS/CLIPS001`` met ``INDEX.MIF`` en de
  ``.CIF``/``.CPF``-begeleiders, of ``CRM``/``XFVC`` met ``REEL_xxxx``.
* Wat **niet** narekenbaar is, staat in ``NOG_NA_TE_GAAN`` met de reden erbij. Het
  binnenste van ``INDEX.MIF`` en ``.CIF`` is niet gepubliceerd; de vaste Canon-
  menuprofielen en beeldstijlen zijn niet als bytes op de kaart te herkennen; en de
  ruisdrempels zijn een ervaringsregel, geen meting.

Deze module rekent met de standaardbibliotheek; er komt geen pakket bij. Waar een
bestand wordt gelezen, gebeurt dat alleen-lezen; er wordt niets weggeschreven buiten
de map die de aanroeper aanwijst. De nummers tussen haakjes zijn de opties uit het
1000-boek (701–720).
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

# ---------------------------------------------------------------------------
# Constanten: wat de kaart verraadt (met de bron erbij)
# ---------------------------------------------------------------------------

#: Zoveel van een bestandskop lezen we hoogstens. De CMS-merktekens van een .crm
#: staan ruim binnen de eerste kilobytes.
KOP_LENGTE = 262144

#: Een CRM-bestand begint met een ``ftyp``-box waarvan het merk ``crx `` is. Dat is
#: dezelfde box als een CR3-foto; alleen de ``CNCV``-versieregel eronder maakt het
#: verschil (zie hierna). Bron: lclevy/canon_cr3 (``00000:ftyp: major_brand=b'crx '``,
#: ``00018:moov ... CNCV: b'CanonCRM0001/02.09.00/00.00.00'``).
FTYP_BOX = b"ftyp"
CANON_MERK = b"crx "                 # bytes 8–11 van de kop
CRAW_FOURCC = b"CRAW"                # fourcc van het Cinema-RAW-Light-beeldspoor
CNCV_FILM = b"CanonCRM"              # CNCV-versieregel van een film (.crm)
CNCV_FOTO = b"CanonCR3"              # CNCV-versieregel van een foto (.cr3)

#: De mappen waarin Canon zijn materiaal zet. Klein geschreven voor het vergelijken;
#: ``reel_`` is geen vaste map maar het voorvoegsel van de opnamemap (``REEL_0001``).
CANON_TOP_MAPPEN = ("dcim", "crm", "xfvc", "contents", "misc")
CANON_RAW_MAP = "crm"               # CRM/REEL_xxxx/*.CRM
CANON_AVC_MAP = "xfvc"              # XFVC/REEL_xxxx/*.MP4
CANON_FOTO_MAP = "dcim"            # DCIM/100CANON/*.CR3, *.JPG
CANON_INSTEL_MAP = "misc"          # MISC/ met de menu-instellingen
REEL_PATROON = re.compile(r"^reel_\d{4}$", re.IGNORECASE)

#: De begeleidende bestanden van de oudere Canon XF-structuur (CONTENTS/CLIPS001).
#: Bron: shotgrab.net "Canon XF Card Folder Structure" en het Canon-supportartikel
#: over de bestanden op de SD-kaart van de XF300/XF305 (ART107068), plus PRONOM
#: fmt/1749 (INDEX.MIF) en fmt/1750 (.CIF).
XF_SIDECARS = (".xml", ".sif", ".cif", ".cpf", ".thm")
XF_INDEX = "index.mif"
XF_CLIPINDEX_MAP = "clips001"
XF_STRUCTUUR_MAP = "contents"

#: De beeld- en geluidsbestandsvormen die op een Canon-kaart voorkomen.
CANON_RAW_EXT = (".crm",)
CANON_FILM_EXT = (".mp4", ".mxf", ".mov")
CANON_FOTO_EXT = (".cr3", ".jpg", ".jpeg", ".hif", ".heif")
CANON_GELUID_EXT = (".wav", ".bwf")

# ---------------------------------------------------------------------------
# Tabellen: de vaste Canon-kennis (per model) — met bron
# ---------------------------------------------------------------------------

#: Het vaste opnameprofiel per Canon-model: welk sensorformaat, welke logcurve, welk
#: kleurbereik en welke codecs. Dit zijn openbare specificaties uit de
#: producthandleidingen; het zijn geen bytes die op de kaart staan. Bron:
#: https://cam.start.canon (de handleidingen per model; EOS C70 C022, EOS R5 C C017)
#: en de technische gegevensbladen van Canon.
CANON_PROFIELEN: tuple[dict, ...] = (
    {"model": "EOS C70", "sensor": "Super 35 DGO", "crop": False,
     "log": "Canon Log 3 / Canon Log 2", "gamut": "Cinema Gamut",
     "codecs": ("XF-AVC", "Cinema RAW Light"), "dual_gain": True,
     "montage": "Canon XF-AVC + RAW (CRM)",
     "bron": "https://cam.start.canon/en/C022/ (EOS C70)"},
    {"model": "EOS C300 Mark III", "sensor": "Super 35 DGO", "crop": False,
     "log": "Canon Log 3 / Canon Log 2", "gamut": "Cinema Gamut",
     "codecs": ("XF-AVC", "Cinema RAW Light"), "dual_gain": True,
     "montage": "Canon XF-AVC + RAW (CRM)",
     "bron": "https://cam.start.canon (EOS C300 Mark III)"},
    {"model": "EOS C500 Mark II", "sensor": "full frame", "crop": False,
     "log": "Canon Log 3 / Canon Log 2", "gamut": "Cinema Gamut",
     "codecs": ("XF-AVC", "Cinema RAW Light"), "dual_gain": False,
     "montage": "Canon XF-AVC + RAW (CRM)",
     "bron": "https://cam.start.canon (EOS C500 Mark II)"},
    {"model": "EOS C200", "sensor": "Super 35", "crop": False,
     "log": "Canon Log 3", "gamut": "Cinema Gamut",
     "codecs": ("Cinema RAW Light", "XF-AVC"), "dual_gain": False,
     "montage": "Cinema RAW Development + XF-AVC",
     "bron": "https://learn.usa.canon.com (EOS C200 post-production brief)"},
    {"model": "EOS R5 C", "sensor": "full frame", "crop": False,
     "log": "Canon Log 3", "gamut": "Cinema Gamut",
     "codecs": ("Cinema RAW Light", "XF-AVC", "XF-HEVC"), "dual_gain": False,
     "montage": "Canon RAW (CRM) + MP4",
     "bron": "https://cam.start.canon/en/C017/ (EOS R5 C)"},
    {"model": "EOS R5 Mark II", "sensor": "full frame", "crop": False,
     "log": "Canon Log 3", "gamut": "Cinema Gamut / BT.2020",
     "codecs": ("XF-HEVC S", "XF-AVC S", "Cinema RAW Light"), "dual_gain": False,
     "montage": "MP4 (XF-AVC S/HEVC S) + RAW (CRM)",
     "bron": "https://canon.us/R5MIISpecs"},
)

#: De vaste menu-instellingen per model: de stand die de camera hoort te hebben als
#: hij goed is afgesteld voor onze werkwijze. Bron: de handleidingen per model.
CANON_MENUPROFIELEN: tuple[dict, ...] = (
    {"model": "EOS C70", "basis_iso": 800, "snelheid": "25 fps",
     "kleurtemperatuur": 5600, "sluiterhoek": "180°",
     "bijzonderheid": "Dual Gain Output: 800 en 3200 als basisgevoeligheid."},
    {"model": "EOS C300 Mark III", "basis_iso": 800, "snelheid": "25 fps",
     "kleurtemperatuur": 5600, "sluiterhoek": "180°",
     "bijzonderheid": "DGO geeft twee uitlezingen per beeld voor meer ruimte."},
    {"model": "EOS R5 C", "basis_iso": 800, "snelheid": "25 fps",
     "kleurtemperatuur": 5600, "sluiterhoek": "180°",
     "bijzonderheid": "Foto's via EOS-menu; film via het Cinema EOS-menu."},
)

#: De gereedschappen van de klant waar het materiaal naartoe gaat, per model. Dit is
#: het uitleesprofiel (optie 718): welke mappen en begeleiders horen mee te gaan.
CANON_UITLEESPROFIELEN: tuple[dict, ...] = (
    {"model": "EOS C70", "mappen": ("crm", "xfvc", "dcim", "misc"),
     "begeleiders": (".xml",), "montage": "DaVinci Resolve of Premiere Pro (CRM + MP4)"},
    {"model": "EOS C300 Mark III", "mappen": ("contents", "xfvc", "crm", "dcim", "misc"),
     "begeleiders": (".xml", ".cif", ".cpf", "index.mif"),
     "montage": "Canon XF Utility voor de MXF; montage leest de CRM direct."},
    {"model": "EOS C500 Mark II", "mappen": ("contents", "crm", "xfvc", "dcim", "misc"),
     "begeleiders": (".xml", ".cif", ".cpf", "index.mif"),
     "montage": "Canon XF Utility / montage met Canon RAW-plug-in."},
    {"model": "EOS R5 C", "mappen": ("crm", "xfvc", "dcim", "misc"),
     "begeleiders": (".xml",), "montage": "Premiere Pro / Resolve met Canon RAW."},
    {"model": "EOS R5 Mark II", "mappen": ("crm", "xfvc", "dcim", "misc"),
     "begeleiders": (".xml",), "montage": "Premiere Pro / Resolve met Canon RAW."},
)

#: De Canon-beeldstijlen (Picture Styles) en hoe ze aan de kleurbehandeling hangen.
#: Bron: het Canon-beeldstijloverzicht (Standard/Neutral/Faithful en de C-Log-curves).
BEELDSTIJLEN: dict[str, str] = {
    "standard": "gewoon beeld met extra scherpte en verzadiging; direct te gebruiken",
    "neutral": "vlakst mogelijke gewone stijl; ruimte om te corrigeren",
    "faithful": "kleurgetrouw onder daglicht (5200K); niet voor gemengd licht",
    "landscape": "extra groen en blauw; voor landschap, niet voor mensen",
    "portrait": "zachter huidportret; niet voor productiewerk",
    "monochrome": "zwart-wit in de camera; niet meer naar kleur terug te rekenen",
    "cinema": "C-Log-curve met vlakke toon; bedoeld om te corrigeren",
}

#: Canon Log-curves: het gamma waarmee het beeld vlak wordt opgenomen. Bron: Canon
#: Log 2/Log 3 white papers en de handleidingen.
CANON_LOG_CURVES = ("canon log", "canon log 2", "canon log 3", "c-log", "clog",
                    "c-log2", "c-log3")

#: De ruisdrempels zijn een **ervaringsregel**, geen meting — de echte curve is niet
#: publiek en niet uit de kaart te halen. Zie ``NOG_NA_TE_GAAN``.
RUIS_DREMPELS: tuple[tuple[int, str], ...] = (
    (400, "gering"), (1600, "matig"), (6400, "merkbaar"), (10 ** 9, "sterk"),
)

#: Vaste bewaartermijnen per archiefsoort (optie 720). Bron: gebruikelijk beleid
#: binnen onze eigen workflow; geen cameraspecifieke waarde.
ARCHIEF_TERMIJNEN: dict[str, int] = {
    "ruw": 10,             # het oorspronkelijke materiaal: tien jaar
    "master": 20,          # de montage-master: twintig jaar
    "eindproduct": 10,     # het geleverde eindproduct: tien jaar
}

#: Wat ik NIET durf vast te leggen, met de reden. Nooit gokken: een verkeerde
#: aanname over Canon-materiaal laat beeld verdwijnen of bederft de kleur.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderwerp": "Het binnenste van INDEX.MIF en de .CIF-clipinformatie",
     "waarom": ("Canon heeft het formaat van de clipindex en de clipinformatie niet "
                "gepubliceerd; alleen dat INDEX.MIF in CONTENTS/CLIPS001 hoort en dat "
                ".CIF het type, serienummer en de versie bevat (PRONOM fmt/1749, "
                "fmt/1750). We herkennen de bestanden aan hun naam en plek, niet aan "
                "hun inhoud.")},
    {"onderwerp": "Het menuprofiel en de beeldstijl als bytes op de kaart",
     "waarom": ("De vaste menu-instellingen en Picture Styles zijn niet als een "
                "nagelezen bytepatroon op de kaart te vinden; ze komen uit de "
                "handleiding en horen bij het model, niet bij het bestand. Daarom "
                "vraagt optie 705/716 het model en zegt ze het met zoveel woorden als "
                "dat onbekend is.")},
    {"onderwerp": "De exacte ruiscurve per Canon-model",
     "waarom": ("Canon publiceert de ruis bij een gegeven ISO niet als een curve die "
                "ik kan narekenen. De indeling in RUIS_DREMPELS is een "
                "ervaringsregel en wordt ook zo gemeld.")},
    {"onderwerp": "Canon Log versus een eigen gamma uit de bestandskop",
     "waarom": ("De logcurve staat niet als een los merkteken in de eerste bytes van "
                "een .crm of .mp4; het is een metadata-veld. Als dat veld ontbreekt, "
                "zegt optie 706 dat de log niet vast te stellen is in plaats van hem "
                "te gokken.")},
)


class Canonfout(ValueError):
    """Een Canon-handeling die niet kan — met een uitleg die te verantwoorden is."""


# ---------------------------------------------------------------------------
# Hulpfuncties: bestanden en mappen lezen (alleen-lezen)
# ---------------------------------------------------------------------------

def _lees_kop(pad: str | Path, lengte: int = KOP_LENGTE) -> bytes:
    """Lees het eerste stuk van een bestand; onleesbaar geeft leeg terug."""
    try:
        with Path(pad).open("rb") as bestand:
            return bestand.read(lengte)
    except OSError:
        return b""


def _scan_kaart(bron: str | Path, max_diepte: int = 6) -> tuple[list[str], list[Path]]:
    """Loop een kaart door en geef de mapnamen (klein) en alle bestandspaden terug.

    De mapnamen zijn relatieve paden met '/' als scheiding en kleine letters, zodat
    ``CRM/REEL_0001`` als ``crm/reel_0001`` te vergelijken is.
    """
    basis = Path(bron).resolve()
    mappen: list[str] = []
    bestanden: list[Path] = []
    for pad in basis.rglob("*"):
        try:
            rel = pad.relative_to(basis)
        except ValueError:  # pragma: no cover - kan niet met rglob voorkomen
            continue
        if len(rel.parts) > max_diepte:
            continue
        if pad.is_dir():
            mappen.append(rel.as_posix().lower())
        else:
            bestanden.append(pad)
    return mappen, bestanden


def is_cinema_raw(kop: bytes) -> tuple[bool, str]:
    """Is deze bestandskop een Cinema RAW Light (.crm)? — met het bewijs erbij.

    Een CRM begint met een ``ftyp``-box met het merk ``crx ``. Dat merk heeft een
    CR3-foto óók, dus pas de privé-``uuid``-box met ``CNCV`` maakt het verschil: die
    begint met ``CanonCRM`` bij een film en met ``CanonCR3`` bij een foto.
    """
    if len(kop) < 12 or kop[4:8] != FTYP_BOX:
        return False, "geen ftyp-box; geen Canon-film"
    if kop[8:12] != CANON_MERK:
        return False, f"ftyp met merk {kop[8:12]!r}; geen Canon-merk 'crx '"
    if CNCV_FILM in kop:
        return True, "ftyp-merk 'crx ' + CNCV 'CanonCRM' (Cinema RAW Light)"
    if CNCV_FOTO in kop:
        return False, "ftyp-merk 'crx ' + CNCV 'CanonCR3' — dit is een foto (.CR3)"
    return False, "ftyp-merk 'crx ' zonder CNCV-versieregel in de kop"


def _lees_metadata_xml(pad: str | Path) -> dict:
    """Lees de eenvoudige velden uit een Canon-XML (news metadata / user memo).

    De XML-structuur verschilt per model, dus we zoeken op veldnaam, niet op pad.
    Dit is geen volledige parser maar een tolerant uitlezen van de tags die we
    nodig hebben; onbekende tags laten we staan.
    """
    tekst = ""
    try:
        tekst = Path(pad).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return {}
    velden: dict[str, str] = {}
    probeer = ("model", "cameramodel", "camera_model", "firmware", "firmwareversion",
               "firmware_version", "serialnumber", "serial_number", "serienummer",
               "timecode", "tijdcode", "datetime", "datum", "gamma", "pictureprofile",
               "picture_style", "bildstijl", "beeldstijl", "iso", "iso_sensitivity",
               "sensitivity", "lensmodel", "lens_model", "objectief", "focallength",
               "focal_length", "aperture", "fnumber", "f_number", "shutterspeed",
               "shutter_speed", "exposurecompensation", "reelnumber", "reel_number",
               "clipnumber", "clip_number", "framerate", "fps", "recordmode",
               "speed", "recordingmode")
    naamset = {p.lower() for p in probeer}
    try:
        wortel = ET.fromstring(tekst)
        for element in wortel.iter():
            sleutel = element.tag.split("}")[-1].lower()
            if sleutel in naamset and element.text and element.text.strip():
                velden.setdefault(sleutel, element.text.strip())
    except ET.ParseError:
        # Geen geldige XML: lees de tags met een eenvoudige zoekopdracht, zodat een
        # half geschreven XML de inname niet stopt.
        for treffer in re.finditer(r"<([A-Za-z0-9_]+)>([^<>]+)</\1>", tekst):
            sleutel = treffer.group(1).lower()
            if sleutel in naamset:
                velden.setdefault(sleutel, treffer.group(2).strip())
    return velden


def lees_canon_kaart(bron: str | Path) -> dict:
    """Lees de Canon-kaart: mappen, mediacategorieën, begeleiders en XML-velden.

    Dit is de gedeelde lezer waarop vrijwel alle opties steunen. Hij herkent de
    twee generaties: de ``CONTENTS``-structuur (met ``CLIPS001`` en ``INDEX.MIF``)
    en de ``CRM``/``XFVC``-boom met ``REEL_xxxx``. De XML-velden komen uit het
    eerste ``.xml`` dat hij vindt.
    """
    map_ = Path(bron).expanduser()
    if not map_.is_dir():
        raise Canonfout(f"Geen bestaande Canon-kaartmap: {map_}")
    mappen, bestanden = _scan_kaart(map_)
    map_set = set(mappen)

    crm, mp4, mxf, mov, foto, geluid, sidecars, index = [], [], [], [], [], [], [], []
    for pad in bestanden:
        staart = pad.suffix.lower()
        rel = pad.relative_to(map_.resolve()).as_posix()
        if staart == ".crm":
            crm.append(rel)
        elif staart == ".mp4":
            mp4.append(rel)
        elif staart == ".mxf":
            mxf.append(rel)
        elif staart == ".mov":
            mov.append(rel)
        elif staart in CANON_FOTO_EXT:
            foto.append(rel)
        elif staart in CANON_GELUID_EXT:
            geluid.append(rel)
        if staart in XF_SIDECARS or pad.name.lower() == XF_INDEX:
            sidecars.append(rel)
        if pad.name.lower() == XF_INDEX:
            index.append(rel)

    xml_pad = next((p for p in bestanden if p.suffix.lower() == ".xml"), None)
    xml_velden = _lees_metadata_xml(xml_pad) if xml_pad else {}

    heeft_contents = any(m.startswith(XF_STRUCTUUR_MAP) for m in map_set)
    heeft_clips = any(XF_CLIPINDEX_MAP in m for m in map_set)
    heeft_reel = any(REEL_PATROON.match(Path(m).name) for m in map_set)

    if heeft_contents and (heeft_clips or index):
        structuur = "Canon XF (CONTENTS/CLIPS001 met INDEX.MIF)"
    elif crm or any(m.startswith(CANON_RAW_MAP) for m in map_set):
        structuur = "Canon EOS R / Cinema EOS (CRM/REEL_xxxx)"
    elif mp4 and any(m.startswith(CANON_AVC_MAP) for m in map_set):
        structuur = "Canon EOS R (XFVC/REEL_xxxx)"
    elif map_set & set(CANON_TOP_MAPPEN):
        structuur = "Canon-kaart (topmappen aanwezig, nog geen beeld gevonden)"
    else:
        structuur = "geen Canon-structuur herkend"

    return {
        "map": str(map_),
        "structuur": structuur,
        "mappen": sorted(mappen),
        "crm": sorted(crm), "mp4": sorted(mp4), "mxf": sorted(mxf), "mov": sorted(mov),
        "foto": sorted(foto), "geluid": sorted(geluid),
        "sidecars": sorted(sidecars), "index": sorted(index),
        "xml_velden": xml_velden,
        "heeft_contents": heeft_contents, "heeft_reel": heeft_reel,
        "functie": "lees_canon_kaart",
    }


# ---------------------------------------------------------------------------
# 701: Canon-profielen herkennen
# ---------------------------------------------------------------------------

def canon_profiel(model: str = "", *, bron: str | Path | None = None) -> dict:
    """701 — Het vaste Canon-opnameprofiel van een model, of dat van de kaart.

    Geef je een ``model`` ('EOS C70'), dan komt het profiel uit ``CANON_PROFIELEN``:
    sensorformaat, logcurve, kleurbereik en de codecs waarin dat model opneemt. Geef
    je alleen een ``bron`` (een kaartmap), dan wordt eerst het model uit de XML
    gezocht. Is het model onbekend, dan zegt de functie dat met zoveel woorden in
    plaats van een profiel te verzinnen — een verkeerd profiel bederft de kleur.

    Dit is een modelprofiel uit de handleiding, geen bytepatroon op de kaart; het
    wordt aan het project gekoppeld op grond van het model.
    """
    gezocht = (model or "").strip()
    herkomst = "opgegeven model"
    if not gezocht and bron is not None:
        velden = lees_canon_kaart(bron)["xml_velden"]
        gezocht = (velden.get("model") or velden.get("cameramodel")
                   or velden.get("camera_model") or "").strip()
        herkomst = "model uit de XML op de kaart"
    if not gezocht:
        return {"model": "", "gevonden": False, "profiel": None, "bewijs": [],
                "reden": "Geen model opgegeven en geen model in de XML gevonden.",
                "tekst": ("Geen Canon-model bekend; het opnameprofiel is niet vast te "
                          "stellen."), "functie": "canon_profiel"}
    kaal = gezocht.casefold()
    treffer = next((p for p in CANON_PROFIELEN if p["model"].casefold() == kaal), None)
    if treffer is None:
        return {"model": gezocht, "gevonden": False, "profiel": None, "bewijs": [],
                "reden": f"'{gezocht}' staat niet in de Canon-profieltabel.",
                "tekst": (f"'{gezocht}' is geen bekend Canon-model; geen profiel "
                          "verzonnen."), "functie": "canon_profiel"}
    bewijs = [f"model {treffer['model']} ({herkomst})",
              f"sensor {treffer['sensor']}", f"log {treffer['log']}",
              f"codecs: {', '.join(treffer['codecs'])}"]
    return {"model": treffer["model"], "gevonden": True, "profiel": dict(treffer),
            "bewijs": bewijs, "reden": "",
            "tekst": (f"{treffer['model']}: {treffer['sensor']}, {treffer['log']}, "
                      f"{treffer['gamut']}."),
            "bron": treffer["bron"], "functie": "canon_profiel"}


# ---------------------------------------------------------------------------
# 702: Cinema RAW herkennen
# ---------------------------------------------------------------------------

def canon_cinema_raw(bron: str | Path) -> dict:
    """702 — Herken Cinema RAW Light (.crm) op de kaart en markeer het voor de kleur.

    De functie leest de kop van elk ``.crm`` op de kaart en toetst hem aan
    ``is_cinema_raw``: ``ftyp``-merk ``crx `` plus de ``CNCV``-regel ``CanonCRM``.
    Een ``.crm`` waarvan de kop een ``CR3``-foto blijkt te zijn (CNCV ``CanonCR3``)
    wordt juist *niet* als RAW-film geteld — dat is precies wat er aan de kop te
    zien is. Zonder CRM-bestanden zegt de functie dat er geen Cinema RAW op deze
    kaart staat.
    """
    kaart = lees_canon_kaart(bron)
    gevonden, afgekeurd = [], []
    for rel in kaart["crm"]:
        pad = Path(kaart["map"]) / rel
        echt, bewijs = is_cinema_raw(_lees_kop(pad))
        if echt:
            gevonden.append({"bestand": rel, "bewijs": bewijs,
                             "kop": _lees_kop(pad, 64).hex(" ")})
        else:
            afgekeurd.append({"bestand": rel, "bewijs": bewijs})
    if not kaart["crm"]:
        return {"raw": [], "aantal": 0, "afgekeurd": [], "structuur": kaart["structuur"],
                "tekst": "Geen .crm-bestanden op deze kaart; geen Cinema RAW Light.",
                "functie": "canon_cinema_raw"}
    return {
        "raw": gevonden, "aantal": len(gevonden), "afgekeurd": afgekeurd,
        "structuur": kaart["structuur"],
        "tekst": (f"{len(gevonden)} Cinema RAW Light-bestand(en) herkend aan de "
                  f"ftyp/CNCV-kop" +
                  (f"; {len(afgekeurd)} .crm dat geen film bleek." if afgekeurd else ".")),
        "functie": "canon_cinema_raw",
    }


# ---------------------------------------------------------------------------
# 703: Canon-tijdcode bewaren
# ---------------------------------------------------------------------------

def canon_tijdcode(metadata: dict) -> dict:
    """703 — Bewaar de tijdcode en datum uit Canon-metadata.

    De tijdcode en de opnamedatum zitten in de metadata van het bestand (in een CRM
    in het tijdcodespoor, in de XML als ``TimeCode``/``DateTime``). Ze worden
    overgenomen zoals ze er staan; ontbreken ze, dan zegt de functie dat en wordt er
    geen tijd verzonnen.
    """
    velden = {str(k).lower(): v for k, v in (metadata or {}).items()}
    tc = velden.get("timecode") or velden.get("tijdcode") or velden.get("start_tc")
    datum = velden.get("datetime") or velden.get("datum") or velden.get("date")
    if tc is None and datum is None:
        return {"tijdcode": None, "datum": None, "compleet": False,
                "tekst": "Geen tijdcode of datum in de metadata; niets vastgelegd.",
                "functie": "canon_tijdcode"}
    bewijs = []
    if tc is not None:
        bewijs.append(f"tijdcode {tc}")
    if datum is not None:
        bewijs.append(f"datum {datum}")
    return {"tijdcode": str(tc) if tc is not None else None,
            "datum": str(datum) if datum is not None else None,
            "compleet": tc is not None and datum is not None,
            "bewijs": bewijs,
            "tekst": "Vastgelegd: " + " van ".join(bewijs) + ".",
            "functie": "canon_tijdcode"}


# ---------------------------------------------------------------------------
# 704: Dubbele kaarten uitlezen
# ---------------------------------------------------------------------------

def _clipnamen(kaart) -> set[str]:
    """Haal de clipnamen uit een kaartbeschrijving (lijst of dict met 'clips')."""
    if isinstance(kaart, dict):
        kaart = kaart.get("clips") or kaart.get("bestanden") or []
    return {str(c) for c in kaart}


def canon_dubbele_kaarten(kaart_a, kaart_b) -> dict:
    """704 — Vergelijk de twee kaarten van een Canon-camera en vul alleen aan.

    Canon-body's kunnen tegelijk naar twee kaarten schrijven. De functie vergelijkt
    de clipnamen op beide kaarten: wat alleen op de ene staat, is het materiaal om
    aan te vullen; wat op beide staat, is dubbel en hoeft maar één keer. Dat
    voorkomt dubbel werk en houdt de innamemap schoon.
    """
    namen_a = _clipnamen(kaart_a)
    namen_b = _clipnamen(kaart_b)
    alleen_a = sorted(namen_a - namen_b)
    alleen_b = sorted(namen_b - namen_a)
    beide = sorted(namen_a & namen_b)
    aanvullen = alleen_a + alleen_b
    return {
        "alleen_op_a": alleen_a, "alleen_op_b": alleen_b, "beide": beide,
        "aanvullen": aanvullen, "dubbel": len(beide),
        "tekst": (f"{len(beide)} clip(s) op beide kaarten; {len(aanvullen)} nog aan te "
                  f"vullen ({len(alleen_a)} van de ene, {len(alleen_b)} van de andere)."
                  if namen_a or namen_b else
                  "Geen clips opgegeven; niets te vergelijken."),
        "functie": "canon_dubbele_kaarten",
    }


# ---------------------------------------------------------------------------
# 705: Canon-menu profiel
# ---------------------------------------------------------------------------

def canon_menuprofiel(model: str) -> dict:
    """705 — De vaste menu-instellingen van een Canon-model.

    De stand waarin de camera hoort te staan voor onze werkwijze: basisgevoeligheid,
    beeldsnelheid, kleurtemperatuur en sluiterhoek. Dit komt uit de handleiding en
    is niet als bytes op de kaart te herkennen; een onbekend model levert daarom een
    eerlijke 'onbekend' op in plaats van een verzonnen stand.
    """
    kaal = (model or "").strip().casefold()
    treffer = next((p for p in CANON_MENUPROFIELEN if p["model"].casefold() == kaal), None)
    if treffer is None:
        return {"model": model, "gevonden": False, "profiel": None,
                "tekst": (f"'{model}' staat niet in de Canon-menutabel; geen "
                          "menuprofiel bekend."), "functie": "canon_menuprofiel"}
    return {"model": treffer["model"], "gevonden": True, "profiel": dict(treffer),
            "tekst": (f"{treffer['model']}: basis-ISO {treffer['basis_iso']}, "
                      f"{treffer['snelheid']}, {treffer['sluiterhoek']}, "
                      f"{treffer['kleurtemperatuur']}K."),
            "functie": "canon_menuprofiel"}


# ---------------------------------------------------------------------------
# 706: Clog-opnames markeren
# ---------------------------------------------------------------------------

def canon_clog(items) -> dict:
    """706 — Markeer Canon Log-opnames apart voor de kleurcorrectie.

    ``items`` is een lijst met per opname een dict met ``naam`` en een ``gamma`` of
    ``beeldprofiel``. Wat een Canon Log-curve als gamma heeft (Log/Log 2/Log 3), is
    vlak opgenomen en hoort gecorrigeerd te worden; gewone stijlen niet. Ontbreekt
    het gammaveld, dan wordt de opname als 'onbekend' gemeld, niet als log.
    """
    log, gewoon, onbekend = [], [], []
    for item in items:
        naam = str(item.get("naam") or item.get("bestand") or "?")
        gamma = str(item.get("gamma") or item.get("beeldprofiel") or "").strip().lower()
        if not gamma:
            onbekend.append(naam)
        elif any(curve in gamma for curve in CANON_LOG_CURVES):
            log.append({"naam": naam, "gamma": gamma, "advies": "vlak; corrigeren"})
        else:
            gewoon.append(naam)
    return {"log": log, "gewoon": gewoon, "onbekend": onbekend,
            "aantal_log": len(log),
            "tekst": (f"{len(log)} Canon Log-opname(s) gemarkeerd voor kleurcorrectie."
                      if log else
                      "Geen Canon Log-opnames herkend" +
                      (f"; {len(onbekend)} zonder gammaveld." if onbekend else ".")),
            "functie": "canon_clog"}


# ---------------------------------------------------------------------------
# 707: Canon-audiosporen
# ---------------------------------------------------------------------------

def canon_audiosporen(sporen) -> dict:
    """707 — Koppel de audiosporen van een Canon-camera aan de juiste scene.

    ``sporen`` is een lijst met per spoor ``naam`` of ``track``, ``scene`` en
    optioneel ``kanalen`` en ``bytes``. De audio van een Canon-camera zit in het
    filmbestand zelf (2 of 4 sporen); de functie groepeert de sporen per scene zodat
    de montage ze bij het beeld vindt. Zonder scenenaam belanden ze onder 'onbekend'.
    """
    per_scene: dict[str, list[dict]] = {}
    for spoor in sporen:
        scene = str(spoor.get("scene") or "onbekend")
        per_scene.setdefault(scene, []).append({
            "naam": str(spoor.get("naam") or spoor.get("track") or "?"),
            "kanalen": int(spoor.get("kanalen", 0) or 0),
            "bytes": int(spoor.get("bytes", 0) or 0)})
    totaal = sum(len(v) for v in per_scene.values())
    return {"per_scene": per_scene, "aantal_scenes": len(per_scene), "aantal_sporen": totaal,
            "tekst": (f"{totaal} audiospoor(en) over {len(per_scene)} scene(s) gekoppeld."
                      if per_scene else "Geen audiosporen opgegeven."),
            "functie": "canon_audiosporen"}


# ---------------------------------------------------------------------------
# 708: Canon-lichtmeting uitlezen
# ---------------------------------------------------------------------------

_LICHT_VELDEN = ("iso", "iso_sensitivity", "aperture", "fnumber", "f_number",
                 "shutterspeed", "shutter_speed", "nd", "nd_filter", "exposurecompensation")


def canon_lichtmeting(metadata: dict) -> dict:
    """708 — Bewaar de belichtingskeuzes en lichtmeting uit Canon-metadata.

    Gevoeligheid, diafragma, sluitertijd en ND-filter komen uit de metadata en worden
    voor nabespreking en correctie bewaard. Ontbreekt een veld, dan wordt het
    weggelaten in plaats van ingevuld; zonder enige belichtingswaarde zegt de functie
    dat er niets te bewaren valt.
    """
    velden = {str(k).lower(): v for k, v in (metadata or {}).items()}
    gevonden = {k: velden[k] for k in _LICHT_VELDEN if k in velden and velden[k] not in (None, "")}
    if not gevonden:
        return {"belichting": {}, "gevonden": False,
                "tekst": "Geen belichtingsgegevens in de metadata.", "functie": "canon_lichtmeting"}
    bewijs = [f"{k}={v}" for k, v in gevonden.items()]
    return {"belichting": gevonden, "gevonden": True, "bewijs": bewijs,
            "tekst": "Belichting bewaard: " + ", ".join(bewijs) + ".",
            "functie": "canon_lichtmeting"}


# ---------------------------------------------------------------------------
# 709: Objectiefgegevens
# ---------------------------------------------------------------------------

_OBJECTIEF_VELDEN = ("lensmodel", "lens_model", "objectief", "focallength",
                     "focal_length", "aperture", "fnumber", "f_number")


def canon_objectiefgegevens(metadata: dict) -> dict:
    """709 — Bewaar de objectiefgegevens uit Canon-metadata voor latere correctie.

    Het objectief (RF- of EF-mount) en de gebruikte brandpuntsafstand en het
    diafragma zitten in de metadata en zijn nodig voor latere correctie. Wat er niet
    in staat, wordt niet verzonnen; staan er geen objectiefgegevens in, dan zegt de
    functie dat.
    """
    velden = {str(k).lower(): v for k, v in (metadata or {}).items()}
    gevonden = {k: velden[k] for k in _OBJECTIEF_VELDEN
                if k in velden and velden[k] not in (None, "")}
    if not gevonden:
        return {"objectief": {}, "gevonden": False,
                "tekst": "Geen objectiefgegevens in de metadata.", "functie": "canon_objectiefgegevens"}
    bewijs = [f"{k}={v}" for k, v in gevonden.items()]
    return {"objectief": gevonden, "gevonden": True, "bewijs": bewijs,
            "tekst": "Objectiefgegevens bewaard: " + ", ".join(bewijs) + ".",
            "functie": "canon_objectiefgegevens"}


# ---------------------------------------------------------------------------
# 710: Canon-firmware noteren
# ---------------------------------------------------------------------------

def canon_firmware(metadata: dict) -> dict:
    """710 — Noteer de firmwareversie van de Canon-camera bij de opnames.

    De versie komt uit een metadataveld of uit een van de XML-bestanden op de kaart.
    Staat die er niet in, dan wordt geen versienummer verzonnen — een verzonnen
    versie is erger dan geen.
    """
    velden = {str(k).lower(): v for k, v in (metadata or {}).items()}
    for veld in ("firmware", "firmwareversion", "firmware_version",
                 "software_versie", "camera_firmware"):
        waarde = velden.get(veld)
        if waarde:
            return {"firmware": str(waarde).strip(), "veld": veld,
                    "tekst": f"Canon-firmware {waarde} (uit '{veld}').",
                    "functie": "canon_firmware"}
    return {"firmware": None, "veld": None,
            "tekst": "Geen Canon-firmware in de metadata; niet vast te stellen.",
            "functie": "canon_firmware"}


# ---------------------------------------------------------------------------
# 711: Dual Gain herkennen
# ---------------------------------------------------------------------------

def canon_dual_gain(clips) -> dict:
    """711 — Scheid Canon-opnames met verschillende gevoeligheden (Dual Gain).

    De DGO-body's (C70, C300 Mark III) lezen het beeld bij twee gevoeligheden
    tegelijk uit, met 800 en 3200 als vaste basisgevoeligheid. Opnames met een
    verschillende basis-ISO horen bij de kleurbehandeling apart te blijven. De functie
    groepeert per basisgevoeligheid; laat een clip die waarde weg, dan gaat hij naar
    'onbekend' in plaats van naar een gok.
    """
    per_basis: dict[str, list[str]] = {}
    onbekend: list[str] = []
    for clip in clips:
        naam = str(clip.get("naam") or clip.get("bestand") or "?")
        basis = clip.get("basis_iso", clip.get("base_iso", clip.get("iso")))
        if basis in (None, ""):
            onbekend.append(naam)
            continue
        per_basis.setdefault(str(basis), []).append(naam)
    return {"per_basis_iso": {k: sorted(v) for k, v in sorted(per_basis.items())},
            "onbekend": sorted(onbekend), "aantal_groepen": len(per_basis),
            "tekst": (f"{len(per_basis)} gevoeligheidsgroep(en) gescheiden."
                      if per_basis else "Geen basisgevoeligheid per clip opgegeven."),
            "functie": "canon_dual_gain"}


# ---------------------------------------------------------------------------
# 712: Canon-sensorformaat
# ---------------------------------------------------------------------------

_SENSOR_NORM: dict[str, str] = {
    "full frame": "volledig beeld (full frame)", "fullframe": "volledig beeld (full frame)",
    "ff": "volledig beeld (full frame)", "35mm": "volledig beeld (full frame)",
    "vista vision": "volledig beeld (full frame)",
    "super 35": "Super 35 (S35)", "s35": "Super 35 (S35)", "super35": "Super 35 (S35)",
    "super 16": "Super 16 (S16)", "s16": "Super 16 (S16)",
    "aps-c": "APS-C (uitsnede)", "apsc": "APS-C (uitsnede)", "crop": "APS-C (uitsnede)",
}


def canon_sensorformaat(metadata: dict | None = None, *, model: str = "") -> dict:
    """712 — Label het sensorformaat: volledig beeld of een uitsnede.

    Het formaat komt uit een metadataveld (``sensorformaat``) en anders uit het
    model in ``CANON_PROFIELEN``. Het wordt naar een vaste aanduiding genormaliseerd
    (volledig beeld, Super 35, Super 16, APS-C). Is er geen veld en is het model
    onbekend, dan zegt de functie dat — een verkeerd formaatlabel zet de uitsnede
    verkeerd in de montage.
    """
    velden = {str(k).lower(): v for k, v in (metadata or {}).items()}
    ruw = str(velden.get("sensorformaat") or velden.get("sensor") or
              velden.get("sensor_format") or "").strip()
    herkomst = "metadataveld sensorformaat"
    if not ruw and model:
        treffer = next((p for p in CANON_PROFIELEN if p["model"].casefold() == model.strip().casefold()), None)
        if treffer:
            ruw = treffer["sensor"]
            herkomst = f"modelprofiel {treffer['model']}"
    if not ruw:
        return {"sensorformaat": "", "gelabeld": False,
                "tekst": "Geen sensorformaat in de metadata en geen bekend model.",
                "functie": "canon_sensorformaat"}
    genormaliseerd = _SENSOR_NORM.get(ruw.casefold(), ruw)
    uitsnede = "uitsnede" in genormaliseerd.casefold() or "aps-c" in genormaliseerd.casefold()
    return {"sensorformaat": genormaliseerd, "ruw": ruw, "uitsnede": uitsnede,
            "gelabeld": True, "bewijs": [f"{ruw} ({herkomst})"],
            "tekst": f"Sensorformaat: {genormaliseerd}" + (" (uitsnede)." if uitsnede else "."),
            "functie": "canon_sensorformaat"}


# ---------------------------------------------------------------------------
# 713: Meerdere Canon-body's
# ---------------------------------------------------------------------------

def canon_bodies(clips) -> dict:
    """713 — Scheid de beelden van meerdere Canon-body's op model.

    Elke clip draagt het model (of de cameranaam) in de metadata. De functie
    groepeert de clips per model, zodat het materiaal van een C70 en een C300 Mark III
    niet door elkaar loopt. Zonder modelveld belandt een clip onder 'onbekend'.
    """
    per_model: dict[str, list[str]] = {}
    for clip in clips:
        naam = str(clip.get("naam") or clip.get("bestand") or "?")
        model = str(clip.get("model") or clip.get("camera") or clip.get("cameramodel")
                    or "onbekend").strip() or "onbekend"
        per_model.setdefault(model, []).append(naam)
    return {"per_model": {k: sorted(v) for k, v in sorted(per_model.items())},
            "aantal_modellen": len(per_model),
            "tekst": (f"{len(per_model)} Canon-model(len) gescheiden."
                      if per_model else "Geen clips opgegeven."),
            "functie": "canon_bodies"}


# ---------------------------------------------------------------------------
# 714: Snelheid herkennen
# ---------------------------------------------------------------------------

def canon_vertraagd(clips, *, project_fps: int = 25) -> dict:
    """714 — Herken opnames in vertraging (overcrank) en houd ze apart.

    Een clip met een opnamesnelheid boven de projectbeeldsnelheid is in vertraging
    opgenomen: ``fps`` groter dan ``project_fps`` betekent langzamer in de montage.
    De functie groepeert de vertraagde clips en meldt de factor, zodat ze bij de
    montage als aparte groep te vinden zijn. Zonder beeldsnelheid gaat de clip naar
    'onbekend'.
    """
    vertraagd, normaal, onbekend = [], [], []
    for clip in clips:
        naam = str(clip.get("naam") or clip.get("bestand") or "?")
        fps = clip.get("fps", clip.get("framerate"))
        if fps in (None, ""):
            onbekend.append(naam)
            continue
        try:
            fps_f = float(fps)
        except (TypeError, ValueError):
            onbekend.append(naam)
            continue
        if fps_f > project_fps:
            vertraagd.append({"naam": naam, "fps": fps_f,
                              "factor": round(fps_f / project_fps, 3)})
        else:
            normaal.append(naam)
    return {"vertraagd": sorted(vertraagd, key=lambda d: d["naam"]), "normaal": sorted(normaal),
            "onbekend": sorted(onbekend),
            "tekst": (f"{len(vertraagd)} opname(s) in vertraging gevonden."
                      if vertraagd else "Geen opnames in vertraging gevonden."),
            "functie": "canon_vertraagd"}


# ---------------------------------------------------------------------------
# 715: Ruisbeoordeling
# ---------------------------------------------------------------------------

def canon_ruisbeoordeling(iso) -> dict:
    """715 — Beoordeel de ruis bij een hoge Canon-gevoeligheid.

    De indeling is een **ervaringsregel** (``RUIS_DREMPELS``), geen meting: Canon
    publiceert de echte ruiscurve niet en die is niet uit de kaart te halen. Daarom
    meldt de functie de band en zegt ze dat het een regel is. Is de gevoeligheid geen
    getal, dan is er niets te beoordelen.
    """
    try:
        iso_f = float(iso)
    except (TypeError, ValueError):
        return {"iso": iso, "band": "", "beoordeeld": False,
                "tekst": f"'{iso}' is geen bruikbare gevoeligheid.", "functie": "canon_ruisbeoordeling"}
    band = RUIS_DREMPELS[-1][1]
    for grens, naam in RUIS_DREMPELS:
        if iso_f <= grens:
            band = naam
            break
    return {"iso": iso_f, "band": band, "beoordeeld": True, "ervaringsregel": True,
            "tekst": (f"ISO {iso_f:g}: ruis naar ervaringsregel '{band}' "
                      "(geen gemeten curve)."),
            "functie": "canon_ruisbeoordeling"}


# ---------------------------------------------------------------------------
# 716: Canon-beeldstijlen
# ---------------------------------------------------------------------------

def canon_beeldstijlen(items) -> dict:
    """716 — Herken de vaste Canon-beeldstijlen en koppel ze aan de kleurbehandeling.

    ``items`` is een lijst met per opname ``naam`` en ``beeldstijl``/``picture_style``.
    De stijl bepaalt hoe het beeld in de camera is bewerkt (Standard, Neutral,
    Faithful, Landscape, Portrait, Monochrome, Cinema). Een onbekende of ontbrekende
    stijl wordt als 'onbekend' gemeld in plaats van gegokt.
    """
    per_stijl: dict[str, list[str]] = {}
    onbekend: list[str] = []
    for item in items:
        naam = str(item.get("naam") or item.get("bestand") or "?")
        stijl = str(item.get("beeldstijl") or item.get("picture_style") or "").strip().lower()
        if not stijl:
            onbekend.append(naam)
            continue
        sleutel = stijl if stijl in BEELDSTIJLEN else f"onbekend ({stijl})"
        per_stijl.setdefault(sleutel, []).append(naam)
    return {"per_stijl": {k: sorted(v) for k, v in sorted(per_stijl.items())},
            "uitleg": {k: BEELDSTIJLEN[k] for k in per_stijl if k in BEELDSTIJLEN},
            "onbekend": sorted(onbekend),
            "tekst": (f"{len(per_stijl)} beeldstijl(en) herkend."
                      if per_stijl else "Geen beeldstijlen opgegeven."),
            "functie": "canon_beeldstijlen"}


# ---------------------------------------------------------------------------
# 717: Updates signaleren
# ---------------------------------------------------------------------------

def canon_updates(huidige: dict, beschikbaar: dict) -> dict:
    """717 — Meld beschikbare Canon-firmware-updates voor de gebruikte modellen.

    ``huidige`` koppelt een model aan de versie op de camera, ``beschikbaar`` aan de
    nieuwste bekende versie. De functie vergelijkt op getal (``1.0.1`` > ``1.0.0``)
    en meldt waar een update klaarstaat. Ontbreekt de nieuwste versie voor een model,
    dan blijft dat model staan zonder melding — er wordt geen update verzonnen.
    """
    def _sleutel(versie: str) -> tuple:
        """Zet '1.0.10' om in een vergelijkbare reeks getallen."""
        return tuple(int(deel) for deel in re.findall(r"\d+", str(versie)) or [0])

    updates, actueel, onbekend = [], [], []
    for model, op_camera in huidige.items():
        nieuwste = beschikbaar.get(model)
        if nieuwste is None:
            onbekend.append(model)
            continue
        if _sleutel(nieuwste) > _sleutel(op_camera):
            updates.append({"model": model, "op_camera": str(op_camera),
                            "nieuwste": str(nieuwste)})
        else:
            actueel.append(model)
    return {"updates": sorted(updates, key=lambda u: u["model"]), "actueel": sorted(actueel),
            "onbekend": sorted(onbekend),
            "tekst": (f"{len(updates)} model(len) met een beschikbare firmware-update."
                      if updates else "Geen beschikbare firmware-updates gevonden."),
            "functie": "canon_updates"}


# ---------------------------------------------------------------------------
# 718: Uitleesprofiel
# ---------------------------------------------------------------------------

def canon_uitleesprofiel(model: str) -> dict:
    """718 — Het vaste uitleesprofiel per Canon-model.

    Welke mappen en begeleidende bestanden horen mee te gaan, en welk montagegereed-
    schap past. Een onbekend model levert het veilige profiel: alles meenemen, geen
    map overslaan. Dat is geen fout maar het eerlijke antwoord als het model niet
    bekend is.
    """
    kaal = (model or "").strip().casefold()
    treffer = next((p for p in CANON_UITLEESPROFIELEN if p["model"].casefold() == kaal), None)
    if treffer is None:
        return {"model": model, "gevonden": False, "mappen": (), "begeleiders": (),
                "veilig": True,
                "tekst": (f"'{model}' staat niet in de Canon-uitleesprofielen; neem de "
                          "hele kaart mee en sla niets over."),
                "functie": "canon_uitleesprofiel"}
    return {"model": treffer["model"], "gevonden": True,
            "mappen": tuple(treffer["mappen"]), "begeleiders": tuple(treffer["begeleiders"]),
            "montage": treffer["montage"], "veilig": False,
            "tekst": (f"{treffer['model']}: neem {', '.join(treffer['mappen'])} mee met "
                      f"de begeleiders {', '.join(treffer['begeleiders'])}."),
            "functie": "canon_uitleesprofiel"}


# ---------------------------------------------------------------------------
# 719: Canon naar montage
# ---------------------------------------------------------------------------

def canon_naar_montage(bron: str | Path) -> dict:
    """719 — Zet het Canon-materiaal klaar voor het montageprogramma van de klant.

    De functie kijkt wat er op de kaart staat en bepaalt wat mee moet en wat mag
    blijven: de beeldmappen (``CRM``, ``XFVC``, ``CONTENTS``, ``DCIM``) gaan mee, de
    begeleidende bestanden (``.XML``, ``.CIF``, ``.CPF``, ``INDEX.MIF``) mogen nooit
    achterblijven, en ``MISC`` met de menu-instellingen gaat mee voor herhaalbaarheid.
    Wat niet narekenbaar is (het binnenste van de indexbestanden) wordt met zoveel
    woorden gezegd.
    """
    kaart = lees_canon_kaart(bron)
    mee, overslaan = [], []
    for rel in kaart["crm"] + kaart["mp4"] + kaart["mxf"] + kaart["foto"] + kaart["geluid"]:
        mee.append(rel)
    for rel in kaart["sidecars"]:
        mee.append(rel)
    for naam in kaart["index"]:
        mee.append(naam)
    # De topmappen zijn het kader waarin het materiaal thuishoort.
    kader = [m for m in CANON_TOP_MAPPEN if any(x == m or x.startswith(m + "/")
                                                for x in kaart["mappen"])]
    if not mee:
        return {"structuur": kaart["structuur"], "mee": [], "kader": kader,
                "overslaan": [], "montage": "",
                "tekst": ("Geen Canon-beeldbestanden op deze kaart om naar de montage "
                          "te zetten."), "functie": "canon_naar_montage"}
    montage = ("Premiere Pro / DaVinci Resolve: lees de CRM- en MXF-bestanden zoals ze "
               "zijn, met de .XML ernaast voor de metadata.")
    if kaart["structuur"].startswith("Canon XF"):
        montage = ("Canon XF Utility voor de MXF, of de montage rechtstreeks op de "
                   "CONTENTS-structuur; laat INDEX.MIF en de .CIF/.CPF staan.")
    return {"structuur": kaart["structuur"], "mee": sorted(mee), "kader": kader,
            "overslaan": [], "montage": montage,
            "tekst": (f"{len(mee)} bestand(en) mee naar de montage in de structuur "
                      f"{kaart['structuur']}; sla de begeleiders niet over."),
            "functie": "canon_naar_montage"}


# ---------------------------------------------------------------------------
# 720: Canon-archief
# ---------------------------------------------------------------------------

def canon_archief(productie: str, datum: str, *, soort: str = "ruw") -> dict:
    """720 — Het vaste archiefprofiel voor Canon-opnames, met bewaartermijn.

    Ruw materiaal, de master en het eindproduct krijgen elk hun eigen bewaartermijn
    (``ARCHIEF_TERMIJNEN``). De functie levert het archiefpad en de termijn, zodat het
    Canon-materiaal net als Sony-materiaal op één plek met één termijn terug te vinden
    is. Een onbekende soort wordt geweigerd in plaats van stilzwijgend het ruwe
    profiel te kiezen.
    """
    kaal = (soort or "").strip().casefold()
    if kaal not in ARCHIEF_TERMIJNEN:
        raise Canonfout(f"'{soort}' is geen archiefsoort (kies uit "
                        f"{', '.join(sorted(ARCHIEF_TERMIJNEN))}).")
    jaren = ARCHIEF_TERMIJNEN[kaal]
    pad = f"archief/{productie}/{datum}/{kaal}"
    return {"productie": productie, "datum": datum, "soort": kaal,
            "bewaartermijn_jaren": jaren, "pad": pad,
            "tekst": (f"Canon-archief {productie}/{datum}: soort '{kaal}', "
                      f"{jaren} jaar bewaren onder {pad}."),
            "functie": "canon_archief"}


# ---------------------------------------------------------------------------
# De twintig opties van groep AK
# ---------------------------------------------------------------------------

#: (nummer, titel, functienaam). De functie is degene die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (701, "Canon-profielen herkennen", "canon_profiel"),
    (702, "Cinema RAW herkennen", "canon_cinema_raw"),
    (703, "Canon-tijdcode bewaren", "canon_tijdcode"),
    (704, "Dubbele kaarten uitlezen", "canon_dubbele_kaarten"),
    (705, "Canon-menu profiel", "canon_menuprofiel"),
    (706, "Clog-opnames markeren", "canon_clog"),
    (707, "Canon-audiosporen", "canon_audiosporen"),
    (708, "Canon-lichtmeting uitlezen", "canon_lichtmeting"),
    (709, "Objectiefgegevens", "canon_objectiefgegevens"),
    (710, "Canon-firmware noteren", "canon_firmware"),
    (711, "Dual Gain herkennen", "canon_dual_gain"),
    (712, "Canon-sensorformaat", "canon_sensorformaat"),
    (713, "Meerdere Canon-body's", "canon_bodies"),
    (714, "Snelheid herkennen", "canon_vertraagd"),
    (715, "Ruisbeoordeling", "canon_ruisbeoordeling"),
    (716, "Canon-beeldstijlen", "canon_beeldstijlen"),
    (717, "Updates signaleren", "canon_updates"),
    (718, "Uitleesprofiel", "canon_uitleesprofiel"),
    (719, "Canon naar montage", "canon_naar_montage"),
    (720, "Canon-archief", "canon_archief"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de opties, de modellen en wat nog nagegaan moet worden."""
    regels = ["Het Canon-camera-ecosysteem (1000-boek 701-720)", "",
              f"{'NR':>4}  {'FUNCTIE':<26} TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>4}  {functie:<26} {titel}")
    regels += ["", f"Canon-modellen met profiel ({len(CANON_PROFIELEN)}):"]
    for profiel in CANON_PROFIELEN:
        regels.append(f"  {profiel['model']:<18}{profiel['sensor']:<18}{profiel['log']}")
    regels += ["", "Nog na te gaan (staat niet in een tabel; nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)
