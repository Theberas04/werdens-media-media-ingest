"""GoPro- en actiecamera-ecosysteem: het 500-boek, groep AN (opties 761-780).

Actiecamera's schrijven anders dan filmcamera's. Een GoPro legt per opname een
**MP4-bestand** neer in ``DCIM/100GOPRO`` met een vaste naamgeving (``GOPR0001.MP4``,
of bij nieuwere toestellen ``GH010001.MP4``/``GX010001.MP4``). Naast elke clip staan
vaak een **duimnagel** (``.THM``) en een **lichte proxy** (``.LRV``); de 360-toestellen
schrijven ``.360``. In de MP4 zit een **GPMF-spoor** (GoPro Metadata Format) met de
meetgegevens van de opname (GPS, versnelling, gyroscoop). Deze module haalt uit die
bestanden wat je aan het *echte* materiaal kunt narekenen en zegt met zoveel woorden
waar iets níet uit af te leiden is.

Wat je aan een echte actiecamera-kaart kunt zien (en hoe het hier wordt nagerekend):

* **De bestandsnaam.** ``GOPR0001.MP4`` is een clip zonder hoofdstuknummer; ``GH010001
  .MP4`` is het eerste hoofdstuk (``01``) van clip ``0001``; ``GX`` duidt op HEVC en
  ``GL`` op de lichte proxy (``.LRV``). Zie ``_parse_gopro_naam()``.
* **De MP4-dozen.** De opnametijd staat in het ``mvhd``-vak van de ``moov`` (seconden
  sinds 1904-01-01, volgens de MP4-specificatie). De beeldbreedte en -hoogte staan in
  het ``tkhd``-vak van het videospoor (vast 16.16-komma). De codec staat in ``stsd``,
  de kleurcodering in een ``colr``-vak (CICP-codes) en de beeldsnelheid volgt uit
  ``mdhd`` (tijdschaal) en ``stts`` (monsterduur). Zie ``_beeldinfo()``.
* **Het GPMF-spoor.** Een actiecamera-telemetriespoor herken je aan de letters ``GPMF``
  of ``gpmd``; de meetgegevens zelf dragen vierletterige sleutels als ``GPS5``, ``GPSU``,
  ``STMP``, ``ACCL`` en ``GYRO``. We *vinden* die sleutels, maar het binaire GPMF-formaat
  volledig ontleden vereist de GoPro-GPMF-ontleder; daarom melden we de aanwezigheid en
  niet de waarde. Zie ``_gpmf_sleutels()``.

Wat je er *niet* aan kunt zien, en daarom eerlijk in ``NOG_NA_TE_GAAN`` staat: de
waterdicht-stand of een "onderwater"-markering (die staat niet op de kaart), de
beeldhoek-instelling (Wide/Medium/Narrow/SuperView) als los leesbaar veld, het
accuniveau per clip als kaartbestand, en de waarden van snelheid en hoogte zonder de
GPMF-ontleder. Er wordt hier **niets** verzonnen; alles wat niet nagerekend is, wordt
als zodanig gemeld.

De nummers tussen haakjes zijn de opties uit het 500-boek; de reeks 761-780 loopt door
waar de Blackmagic-groep (tot 760) ophoudt.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Constanten
# ---------------------------------------------------------------------------

#: Zoveel van een bestand lezen we hoogstens voor de losse koppen en de GPMF-scan.
KOP_LENGTE = 4 * 1024 * 1024

#: Zoveel van de moov-doos lezen we hoogstens; een moov met alle monsterlijsten is
#: groot, maar zoveel ruimte is altijd genoeg en begrenst het geheugengebruik.
MOOV_MAX = 64 * 1024 * 1024

#: De naamgeving van GoPro-bestanden. ``GOPR0001`` draagt geen hoofdstuknummer;
#: ``GH010001``/``GX010001``/``GL010001`` dragen een tweecijferig hoofdstuknummer
#: gevolgd door het viercijferige clipnummer. Bron: de GoPro-bestandsnaamgeving
#: (voorbeeld ``GH010001.MP4`` en de lichte proxy ``GL010001.LRV``).
GOPRO_NAAM = re.compile(
    r"^(?P<pre>GOPR|GH|GX|GL|GS)(?P<rest>\d{4}|\d{6})\.(?P<ext>mp4|lrv|thm|360)$",
    re.IGNORECASE)

#: De extensies waar GoPro mee werkt.
VIDEO_EXTENSIES = (".mp4", ".360")
PROXY_EXTENSIES = (".lrv",)
DUIMNAGEL_EXTENSIES = (".thm",)

#: De map waarin GoPro schrijft.
GOPRO_MAP = "100gopro"

#: De vierletterige sleutels die in het GoPro Metadata Format (GPMF) voorkomen. Bron:
#: de GPMF-specificatie van GoPro (documentatie van ``gpmf-parser``): onder meer GPS
#: (``GPS5``/``GPS9``/``GPSU``/``GPSF``/``GPSP``), tijdstempel (``STMP``), beweging
#: (``ACCL``/``GYRO``/``MAGN``/``GRAV``), sluiter en ISO (``SHUT``/``ISOG``),
#: witbalans (``WBAL``) en het cameraserienummer (``CASN``).
GPMF_SLEUTELS: tuple[str, ...] = (
    "GPS5", "GPS9", "GPSU", "GPSF", "GPSP", "GPSM",
    "STMP", "ACCL", "GYRO", "MAGN", "GRAV",
    "SHUT", "ISOG", "WBAL", "UNIF", "SCAL", "CORI",
    "TMPC", "YAVG", "HUES", "FWVS", "CASN", "MINF",
)

#: Waarmee een GPMF-spoor te herkennen is: de spoor-handler ``meta`` en het
#: monsterformaat ``gpmd`` (GoPro-telemetrie). Bron: GPMF-specificatie.
GPMF_MARKERS: tuple[bytes, ...] = (b"GPMF", b"gpmd")

#: De mappen die een GoPro-kaart kenmerken.
GOPRO_MAPPEN = ("dcim", "100gopro", "gopro")

#: Kleurcoderingen (CICP-codes) uit het ``colr``-vak, zoals vastgelegd in
#: ISO/IEC 14496-12 en ISO/IEC 23001-8. Alleen de gangbare codes zijn benoemd; een
#: onbekende code wordt als getal gemeld en niet geraden.
CICP_PRIMAIR: dict[int, str] = {
    1: "BT.709", 4: "BT.470M", 5: "BT.601 (PAL/SECAM)", 6: "BT.601 (NTSC)",
    7: "SMPTE 240M", 8: "Generic film", 9: "BT.2020", 10: "CIE XYZ",
    11: "DCI-P3", 12: "Display P3",
}
CICP_OVERDRACHT: dict[int, str] = {
    1: "BT.709", 4: "Gamma 2.2", 5: "Gamma 2.8", 6: "BT.601", 7: "SMPTE 240M",
    8: "Linear", 13: "sRGB", 14: "BT.2020 (10-bits)", 15: "BT.2020 (12-bits)",
    16: "PQ (ST 2084)", 18: "HLG",
}
CICP_MATRIX: dict[int, str] = {
    0: "Identity (GBR)", 1: "BT.709", 5: "BT.470BG", 6: "SMPTE 170M",
    7: "SMPTE 240M", 9: "BT.2020 (niet-constant)", 10: "BT.2020 (constant)",
}

#: De publieke modelnamen van GoPro en hun verwachte kaartindeling. Alleen de
#: naamgeving en de mapindeling zijn hier vastgelegd — dat zijn openbare feiten. De
#: firmwareversie en de menu-instellingen per model gaan naar NOG_NA_TE_GAAN; die zijn
#: aan de kaart niet narekenen.
GOPRO_PROFIELEN: tuple[dict, ...] = (
    {"model": "HERO3", "video": (".MP4",), "proxy": (), "mappen": ("DCIM", "100GOPRO")},
    {"model": "HERO3+", "video": (".MP4",), "proxy": (), "mappen": ("DCIM", "100GOPRO")},
    {"model": "HERO4", "video": (".MP4",), "proxy": (), "mappen": ("DCIM", "100GOPRO")},
    {"model": "HERO5 Black", "video": (".MP4",), "proxy": (".LRV",),
     "mappen": ("DCIM", "100GOPRO")},
    {"model": "HERO6 Black", "video": (".MP4",), "proxy": (".LRV",),
     "mappen": ("DCIM", "100GOPRO")},
    {"model": "HERO7 Black", "video": (".MP4",), "proxy": (".LRV",),
     "mappen": ("DCIM", "100GOPRO")},
    {"model": "HERO8 Black", "video": (".MP4",), "proxy": (".LRV",),
     "mappen": ("DCIM", "100GOPRO")},
    {"model": "HERO9 Black", "video": (".MP4",), "proxy": (".LRV",),
     "mappen": ("DCIM", "100GOPRO")},
    {"model": "HERO10 Black", "video": (".MP4",), "proxy": (".LRV",),
     "mappen": ("DCIM", "100GOPRO")},
    {"model": "HERO11 Black", "video": (".MP4",), "proxy": (".LRV",),
     "mappen": ("DCIM", "100GOPRO")},
    {"model": "HERO12 Black", "video": (".MP4",), "proxy": (".LRV",),
     "mappen": ("DCIM", "100GOPRO")},
    {"model": "MAX", "video": (".360",), "proxy": (".LRV",),
     "mappen": ("DCIM", "100GOPRO")},
    {"model": "Session", "video": (".MP4",), "proxy": (), "mappen": ("DCIM", "100GOPRO")},
)

#: De vaste controlelijst voor de waterdichte behuizing (optie 777). Dit zijn
#: algemene, breed gedragen controlestappen; ze bevatten geen verzonnen getal.
CONTROLELIJST_WATERDICHT: tuple[str, ...] = (
    "Controleer de rubberen afdichtring op scheurtjes en zand.",
    "Laat de behuizing 'klikken' op de sluiting; test met een duik voordat je gaat.",
    "Controleer of de lens niet bekrast is en geen vet heeft.",
    "Vervang vochtabsorberende stripjes voordat je afdaalt.",
    "Controleer de accuklep en de USB-klep op volledige sluiting.",
)

#: Standaard bewaartermijn (in jaren) voor het archiefprofiel (optie 780). De keuze
#: hangt van het contract af; deze waarde is een gebruikelijk uitgangspunt.
ARCHIEF_BEWAARTERMIJN_JAREN = 3

#: Het nulpunt van de MP4-tijd: seconden sinds 1904-01-01 (ISO/IEC 14496-12).
NULPUNT_1904 = datetime(1904, 1, 1)

#: Wat ik NIET durf vast te leggen, met de reden. Nooit gokken.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderwerp": "Een 'onderwater'-markering op de kaart",
     "waarom": ("GoPro schrijft geen vlag weg die zegt of de opname onder water is "
                "gemaakt. Aan de kaart is dat niet narekenen; daarom vraagt deze module "
                "de gebruiker om de markering in plaats van hem te gokken.")},
    {"onderwerp": "De beeldhoek-instelling (Wide/Medium/Narrow/SuperView)",
     "waarom": ("De gekozen beeldhoek van de lens staat niet als los leesbaar veld in "
                "de MP4; hij volgt uit de menu-instelling en de beelduitsnede en is "
                "zonder meer niet uit de kaart af te leiden. We melden daarom de "
                "gemeten beeldafmeting en niet de instelling.")},
    {"onderwerp": "Het accuniveau per clip als kaartbestand",
     "waarom": ("Het accupercentage wordt niet in het GPMF-spoor of de MP4 vastgelegd; "
                "het is alleen live in het toestel te zien. Dit wordt dus alleen "
                "overgenomen als de gebruiker het aanlevert.")},
    {"onderwerp": "De waarden van snelheid en hoogte uit het GPMF-spoor",
     "waarom": ("De GPMF-sleutels GPS5/GPS9/STMP zijn wel aanwezig, maar het binaire "
                "GPMF-formaat volledig ontleden vereist de GoPro-ontleder "
                "(gpmf-parser). Deze module meldt de aanwezigheid van het spoor en "
                "neemt de waarden alleen over als de gebruiker ze aanlevert.")},
    {"onderwerp": "De firmwareversie en de menu-instellingen per model",
     "waarom": ("GoPro schrijft de firmware en de menu-instellingen niet als leesbaar "
                "veld in de MP4. Alleen het toestel zelf of de GoPro-app kent ze; ze "
                "gaan daarom naar de gebruikersaanlevering.")},
    {"onderwerp": "Het cameraserienummer om meerdere toestellen te scheiden",
     "waarom": ("Het serienummer staat als GPMF-sleutel CASN in het telemetriespoor, "
                "maar is zonder volledige GPMF-ontleding niet te lezen. Twee toestellen "
                "van hetzelfde model zijn aan de bestandsnaam niet te onderscheiden; "
                "daarom scheiden we op opnametijd en niet op toestel.")},
)


class GoProFout(ValueError):
    """Een GoPro-handeling die niet kan — met uitleg, geen crash."""


# ---------------------------------------------------------------------------
# Hulpfuncties: bestandssysteem
# ---------------------------------------------------------------------------

def _scan_kaart(bron: str | Path, max_diepte: int = 5):
    """Loop een kaart door: mappen, extensies en bestandsnamen (begrensd)."""
    map_ = Path(bron).expanduser()
    if not map_.is_dir():
        raise GoProFout(f"Geen bestaande kaartmap: {map_}")
    basis = map_.resolve()
    mappen: list[str] = []
    extensies: list[str] = []
    namen: list[str] = []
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
        namen.append(pad.name)
        extensies.append(pad.suffix.lower())
    return mappen, extensies, namen


def _bestanden(bron: str | Path, extensies) -> list[Path]:
    """Alle bestanden onder een kaart (of één bestand) met een van de extensies."""
    map_ = Path(bron).expanduser()
    laag = tuple(e.lower() for e in extensies)
    if map_.is_file():
        return [map_] if map_.suffix.lower() in laag else []
    if not map_.is_dir():
        return []
    return sorted(p for p in map_.rglob("*") if p.is_file() and p.suffix.lower() in laag)


def _video_bestanden(bron: str | Path) -> list[Path]:
    """Alle videobestanden (.mp4/.360) onder een kaart, gesorteerd."""
    return _bestanden(bron, VIDEO_EXTENSIES)


def _lees_kop(pad: str | Path, lengte: int = KOP_LENGTE) -> bytes:
    """Lees het eerste stuk van een bestand; een onleesbaar bestand geeft leeg terug."""
    try:
        with Path(pad).open("rb") as bestand:
            return bestand.read(lengte)
    except OSError:
        return b""


def _parse_gopro_naam(naam: str) -> "dict | None":
    """Haal voorvoegsel, hoofdstuknummer en clipnummer uit een GoPro-bestandsnaam.

    ``GOPR0001`` levert geen hoofdstuknummer; ``GH010001`` levert hoofdstuk ``01`` en
    clipnummer ``0001``. Bestandsnamen buiten dit patroon geven niets terug — ze worden
    niet stilzwijgend aan een clip geplakt.
    """
    treffer = GOPRO_NAAM.match(Path(naam).name)
    if not treffer:
        return None
    rest = treffer.group("rest")
    hoofdstuk = rest[:2] if len(rest) == 6 else ""
    nummer = rest[2:] if len(rest) == 6 else rest
    return {"voorvoegsel": treffer.group("pre").upper(), "hoofdstuk": hoofdstuk,
            "nummer": nummer, "ext": treffer.group("ext").lower(),
            "volledig": treffer.group(0)}


def _gpmf_sleutels(pad: str | Path) -> dict:
    """Zoek de GPMF-markers en telemetrie-sleutels in het eerste stuk van een bestand.

    We *vinden* de sleutels (de vierletterige namen zijn opzoekbaar in het bestand),
    maar ontleden de binaire waarden niet — dat vereist de GoPro-GPMF-ontleder en staat
    in NOG_NA_TE_GAAN. Zo weet je wél of er telemetrie is om te koppelen.
    """
    kop = _lees_kop(pad)
    if not kop:
        return {"aanwezig": False, "sleutels": [], "bewijs": []}
    markers = [m.decode("ascii") for m in GPMF_MARKERS if m in kop]
    sleutels = sorted({s for s in GPMF_SLEUTELS if s.encode("ascii") in kop})
    bewijs = []
    if markers:
        bewijs.append("marker " + ", ".join(f"'{m}'" for m in markers) + " in het bestand")
    if sleutels:
        bewijs.append("GPMF-sleutels " + ", ".join(sleutels))
    return {"aanwezig": bool(markers) or bool(sleutels), "sleutels": sleutels,
            "bewijs": bewijs}


# ---------------------------------------------------------------------------
# Hulpfuncties: MP4-dozen lezen
# ---------------------------------------------------------------------------

def _dozen(buf: bytes, start: int = 0, end: "int | None" = None):
    """Loop de dozen (ISO-BMFF boxes) in een buffer langs: (type, start, einde, lading).

    Een doos begint met een 32-bits lengte en een vierletterig type; lengte 1 betekent
    een 64-bits lengte erachter, lengte 0 betekent 'tot het einde'. De MP4-specificatie
    (ISO/IEC 14496-12) legt dit vast.
    """
    end = len(buf) if end is None else end
    pos = start
    while pos + 8 <= end:
        grootte = int.from_bytes(buf[pos:pos + 4], "big")
        typ = buf[pos + 4:pos + 8]
        kop = 8
        if grootte == 1:
            if pos + 16 > end:
                break
            grootte = int.from_bytes(buf[pos + 8:pos + 16], "big")
            kop = 16
        elif grootte == 0:
            grootte = end - pos
        if grootte < kop or pos + grootte > end:
            break
        yield typ, pos, pos + grootte, pos + kop
        pos += grootte


#: Dozen die zelf weer dozen bevatten. ``meta`` draagt eerst vier bytes versie/vlaggen.
_CONTAINERS = {b"moov", b"trak", b"mdia", b"minf", b"stbl", b"udta", b"edts",
               b"dinf", b"mvex", b"ipro", b"meta"}


def _kind(buf: bytes, typ: bytes, start: int, end: int):
    """De eerste doos van dit type binnen een bereik: (lading_start, doos_einde)."""
    for t, _pos, doos_einde, lading in _dozen(buf, start, end):
        if t == typ:
            return lading, doos_einde
    return None


def _vind_diep(buf: bytes, typ: bytes, start: int, end: int) -> list:
    """Zoek dozen van een type, ook binnen containerdozen (diep, begrensd)."""
    uit: list = []
    for t, _pos, doos_einde, lading in _dozen(buf, start, end):
        if t == typ:
            uit.append((lading, doos_einde))
        if t in _CONTAINERS:
            binnen = lading + (4 if t == b"meta" else 0)
            uit += _vind_diep(buf, typ, binnen, doos_einde)
    return uit


def _top_dozen_bestand(pad: str | Path) -> "list[tuple[bytes, int, int]]":
    """De dozen op het hoogste niveau van een bestand, zonder het hele bestand te lezen."""
    dozen: list = []
    try:
        with Path(pad).open("rb") as bestand:
            bestand.seek(0, 2)
            einde = bestand.tell()
            pos = 0
            while pos + 8 <= einde:
                bestand.seek(pos)
                kop = bestand.read(8)
                if len(kop) < 8:
                    break
                grootte = int.from_bytes(kop[:4], "big")
                typ = kop[4:8]
                if grootte == 1:
                    extra = bestand.read(8)
                    if len(extra) < 8:
                        break
                    grootte = int.from_bytes(extra, "big")
                elif grootte == 0:
                    grootte = einde - pos
                if grootte < 8 or pos + grootte > einde:
                    break
                dozen.append((typ, pos, grootte))
                pos += grootte
    except OSError:
        return []
    return dozen


def _iso_uit_1904(seconden: int) -> str:
    """Zet MP4-tijd (seconden sinds 1904-01-01) om naar een leesbare UTC-aanduiding."""
    try:
        moment = NULPUNT_1904 + timedelta(seconds=int(seconden))
    except (OverflowError, ValueError):  # pragma: no cover - alleen bij kapotte waarden
        return ""
    return moment.strftime("%Y-%m-%d %H:%M:%S UTC")


def _beeldinfo(pad: str | Path) -> dict:
    """Lees de leesbare gegevens uit de MP4-dozen van één bestand.

    We halen de opnametijd (``mvhd``), de beeldafmeting (``tkhd``), de codecs (``stsd``),
    de kleurcodering (``colr``) en de beeldsnelheid (``mdhd``/``stts``) eruit. Alles wat
    ontbreekt blijft leeg; er wordt niets verzonnen.
    """
    info: dict = {
        "moov": False, "ftyp": "", "opname_tijd": "", "opname_seconden": None,
        "duur_s": None, "breedte": None, "hoogte": None, "codecs": [],
        "heeft_audio": False, "heeft_meta": False, "colr": None, "fps": None,
        "bewijs": [],
    }
    top = _top_dozen_bestand(pad)
    if not top:
        return info
    for typ, pos, grootte in top:
        if typ == b"ftyp":
            try:
                with Path(pad).open("rb") as bestand:
                    bestand.seek(pos + 8)
                    info["ftyp"] = bestand.read(4).decode("ascii", "replace").strip()
            except OSError:  # pragma: no cover
                pass
        if typ == b"moov":
            if grootte > MOOV_MAX:
                continue
            try:
                with Path(pad).open("rb") as bestand:
                    bestand.seek(pos + 8)
                    moov = bestand.read(grootte - 8)  # de lading, zonder de dooskop
            except OSError:  # pragma: no cover
                continue
            _ontleed_moov(moov, info)
    return info


def _ontleed_moov(moov: bytes, info: dict) -> None:
    """Vul het info-dict met wat in de ``moov``-doos te lezen is."""
    info["moov"] = True
    mvhd = _kind(moov, b"mvhd", 0, len(moov))
    if mvhd:
        ps, _e = mvhd
        versie = moov[ps]
        if versie == 1:
            ct = int.from_bytes(moov[ps + 4:ps + 12], "big")
            tijdschaal = int.from_bytes(moov[ps + 20:ps + 24], "big")
            duur = int.from_bytes(moov[ps + 24:ps + 32], "big")
        else:
            ct = int.from_bytes(moov[ps + 4:ps + 8], "big")
            tijdschaal = int.from_bytes(moov[ps + 12:ps + 16], "big")
            duur = int.from_bytes(moov[ps + 16:ps + 20], "big")
        if ct:
            info["opname_seconden"] = ct
            info["opname_tijd"] = _iso_uit_1904(ct)
            info["bewijs"].append(f"mvhd creation_time = {ct} ({info['opname_tijd']})")
        if tijdschaal and duur:
            info["duur_s"] = round(duur / tijdschaal, 3)
            info["bewijs"].append(f"mvhd duur {duur}/{tijdschaal} = {info['duur_s']} s")
    for typ, _pos, doos_einde, lading in _dozen(moov, 0, len(moov)):
        if typ != b"trak":
            continue
        hdl = _vind_diep(moov, b"hdlr", lading, doos_einde)
        handler = b""
        if hdl:
            ps, _e = hdl[0]
            handler = moov[ps + 8:ps + 12]
        if handler == b"soun":
            info["heeft_audio"] = True
        if handler == b"meta":
            info["heeft_meta"] = True
        tkhd = _kind(moov, b"tkhd", lading, doos_einde)
        if tkhd and handler == b"vide" and info["breedte"] is None:
            ps, _e = tkhd
            versie = moov[ps]
            off = 88 if versie == 1 else 76
            try:
                breedte = int.from_bytes(moov[ps + off:ps + off + 4], "big") / 65536
                hoogte = int.from_bytes(moov[ps + off + 4:ps + off + 8], "big") / 65536
            except IndexError:  # pragma: no cover
                breedte = hoogte = 0
            if breedte and hoogte:
                info["breedte"] = round(breedte)
                info["hoogte"] = round(hoogte)
                info["bewijs"].append(f"tkhd beeld {info['breedte']}×{info['hoogte']}")
        _ontleed_stsd(moov, lading, doos_einde, info)
        if handler == b"vide" and info["fps"] is None:
            _ontleed_fps(moov, lading, doos_einde, info)
    if info["codecs"]:
        info["codecs"] = sorted(set(info["codecs"]))


def _ontleed_stsd(moov: bytes, start: int, end: int, info: dict) -> None:
    """Lees de codecs (vierlettercodes) en een kleurvak uit het ``stsd`` van een spoor."""
    for ps, _e in _vind_diep(moov, b"stsd", start, end):
        teller = int.from_bytes(moov[ps + 4:ps + 8], "big")
        pos = ps + 8
        for _ in range(teller):
            if pos + 8 > len(moov):
                break
            grootte = int.from_bytes(moov[pos:pos + 4], "big")
            codec = moov[pos + 4:pos + 8].decode("ascii", "replace").strip()
            if codec:
                info["codecs"].append(codec)
            blok = moov[pos:pos + grootte]
            i = blok.find(b"colr")
            if i >= 0 and info["colr"] is None and i + 14 <= len(blok):
                subtype = blok[i + 4:i + 8].decode("ascii", "replace")
                pri = int.from_bytes(blok[i + 8:i + 10], "big")
                tra = int.from_bytes(blok[i + 10:i + 12], "big")
                mat = int.from_bytes(blok[i + 12:i + 14], "big")
                info["colr"] = {
                    "type": subtype,
                    "primair": CICP_PRIMAIR.get(pri, str(pri)),
                    "overdracht": CICP_OVERDRACHT.get(tra, str(tra)),
                    "matrix": CICP_MATRIX.get(mat, str(mat)),
                }
                info["bewijs"].append(
                    f"colr {subtype}: primair {info['colr']['primair']}, "
                    f"overdracht {info['colr']['overdracht']}")
            if grootte < 8:
                break
            pos += grootte


def _ontleed_fps(moov: bytes, start: int, end: int, info: dict) -> None:
    """Reken de beeldsnelheid uit de mediatijdschaal (``mdhd``) en de monsterduur (``stts``)."""
    mdhd = _vind_diep(moov, b"mdhd", start, end)
    stts = _vind_diep(moov, b"stts", start, end)
    if not mdhd or not stts:
        return
    mps, _e = mdhd[0]
    versie = moov[mps]
    tijdschaal = int.from_bytes(
        (moov[mps + 20:mps + 24] if versie == 1 else moov[mps + 12:mps + 16]), "big")
    if not tijdschaal:
        return
    sps, _e = stts[0]
    aantal = int.from_bytes(moov[sps + 4:sps + 8], "big")
    pos = sps + 8
    totaal, delta_som = 0, 0
    for _ in range(aantal):
        if pos + 8 > len(moov):
            break
        telling = int.from_bytes(moov[pos:pos + 4], "big")
        delta = int.from_bytes(moov[pos + 4:pos + 8], "big")
        totaal += telling
        delta_som += telling * delta
        pos += 8
    if totaal and delta_som:
        gemiddeld = delta_som / totaal
        if gemiddeld:
            info["fps"] = round(tijdschaal / gemiddeld, 3)
            info["bewijs"].append(
                f"stts {totaal} monsters, gemiddelde duur {gemiddeld:.1f} → fps {info['fps']}")


def _plus_jaren(datum: date, jaren: int) -> date:
    """Tel een aantal jaren bij een datum op; 29 februari schuift naar 28 februari."""
    try:
        return datum.replace(year=datum.year + jaren)
    except ValueError:
        return datum.replace(year=datum.year + jaren, day=28)


def _clip_info(pad: str | Path) -> dict:
    """Combineer de naam en de MP4-dozen van één bestand tot één clip-beschrijving."""
    naam = Path(pad).name
    ontleed = _parse_gopro_naam(naam) or {}
    info = _beeldinfo(pad)
    return {"bestand": naam, "pad": str(pad), "voorvoegsel": ontleed.get("voorvoegsel", ""),
            "hoofdstuk": ontleed.get("hoofdstuk", ""), "nummer": ontleed.get("nummer", ""),
            "info": info}


# ---------------------------------------------------------------------------
# 761: Meerdere actiecamera's op tijdcode samenvoegen
# ---------------------------------------------------------------------------

def meerdere_actiecamera(bron: str | Path) -> dict:
    """761 — Voeg beelden van meerdere actiecamera's op tijdcode samen.

    Wat je aan het echte materiaal kunt zien: de opnametijd van elke clip staat in het
    ``mvhd``-vak (seconden sinds 1904-01-01, UTC) en de bestandsnaam draagt het
    voorvoegsel en het clipnummer. We zetten de clips op die opnametijd op een rij en
    melden welke groepen in de tijd overlappen — die kun je op tijdcode samenvoegen.
    Welk *toestel* een clip maakte is niet aan de kaart te zien (twee toestellen van
    hetzelfde model schrijven hetzelfde voorvoegsel); daarom groeperen we op opnametijd
    en niet op toestel, en zeggen we dat het serienummer naar NOG_NA_TE_GAAN gaat.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "clips": [], "groepen": [], "bewijs": [],
                "reden": "Geen videobestanden (.mp4/.360) gevonden om samen te voegen.",
                "functie": "meerdere_actiecamera"}
    clips = []
    bewijs: list[str] = []
    for pad in bestanden:
        c = _clip_info(pad)
        info = c["info"]
        clips.append({"bestand": c["bestand"], "opname_tijd": info["opname_tijd"],
                      "opname_seconden": info["opname_seconden"]})
        if info["opname_seconden"] is not None:
            bewijs.append(f"{c['bestand']}: {info['opname_tijd']}")
    met_tijd = sorted([c for c in clips if c["opname_seconden"] is not None],
                      key=lambda c: c["opname_seconden"])
    if not met_tijd:
        return {"status": "onbekend", "clips": clips, "groepen": [], "bewijs": bewijs,
                "reden": ("Geen van de clips draagt een leesbare opnametijd in het "
                          "mvhd-vak; samenvoegen op tijdcode kan niet worden nagerekend."),
                "functie": "meerdere_actiecamera"}
    # Groepeer opeenvolgende clips waarvan de opnames binnen een halve minuut starten.
    groepen: list[list[str]] = []
    for clip in met_tijd:
        if groepen and clip["opname_seconden"] - 30 <= _laatste_tijd(met_tijd, groepen) :
            groepen[-1].append(clip["bestand"])
        else:
            groepen.append([clip["bestand"]])
    return {"status": "samengevoegd" if len(met_tijd) else "leeg",
            "clips": clips, "gesorteerd": [c["bestand"] for c in met_tijd],
            "groepen": groepen, "bewijs": bewijs,
            "reden": (f"{len(met_tijd)} clip(s) op opnametijd op een rij gezet in "
                      f"{len(groepen)} tijdgroep(en); het toestel zelf is niet uit de "
                      f"kaart af te leiden."),
            "functie": "meerdere_actiecamera"}


def _laatste_tijd(met_tijd: list, groepen: list) -> float:
    """De opnametijd van de laatst toegevoegde clip in de laatste groep."""
    laatste = groepen[-1][-1]
    for clip in met_tijd:
        if clip["bestand"] == laatste:
            return clip["opname_seconden"]
    return float("inf")


# ---------------------------------------------------------------------------
# 762: Sterke beweging stabiliseren
# ---------------------------------------------------------------------------

def sterke_beweging(bron: str | Path) -> dict:
    """762 — Bereid beelden met sterke beweging voor op stabilisatie.

    Wat je kunt narekenen: GoPro schrijft in het GPMF-spoor de beweging van het toestel
    (de sleutels ``ACCL`` voor versnelling en ``GYRO`` voor de gyroscoop). Die gegevens
    zijn precies wat stabilisatiesoftware (ReelSteady of de eigen stabilisatie) nodig
    heeft. We controleren per clip of dat spoor aanwezig is en melden het; ontbreekt
    het, dan is er niets om mee te stabiliseren en zeggen we dat. Hoe sterk de beweging
    werkelijk is, staat niet als los getal in de kaart en wordt niet gegokt.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "clips": [], "bewijs": [],
                "reden": "Geen videobestanden gevonden om op stabilisatie te beoordelen.",
                "functie": "sterke_beweging"}
    clips, bewijs = [], []
    for pad in bestanden:
        g = _gpmf_sleutels(pad)
        beweging = [s for s in g["sleutels"] if s in ("ACCL", "GYRO", "GRAV")]
        clips.append({"bestand": Path(pad).name, "bewegingsspoor": beweging})
        if beweging:
            bewijs.append(f"{Path(pad).name}: {', '.join(beweging)}")
    met = [c for c in clips if c["bewegingsspoor"]]
    return {"status": "klaar_voor_stabilisatie" if met else "onbekend",
            "clips": sorted(clips, key=lambda c: c["bestand"]), "bewijs": bewijs,
            "reden": (f"{len(met)} clip(s) dragen bewegingsgegevens (ACCL/GYRO) en zijn "
                      "klaar voor stabilisatie." if met else
                      "Geen bewegingsgegevens (ACCL/GYRO) in de bestanden gevonden."),
            "functie": "sterke_beweging"}


# ---------------------------------------------------------------------------
# 763: Onderwateropnames
# ---------------------------------------------------------------------------

def onderwateropnames(clips: list[dict]) -> dict:
    """763 — Herken onderwateropnames en houd ze apart voor kleur en geluid.

    Eerlijk vooraf: GoPro schrijft geen vlag weg die zegt of een opname onder water is
    gemaakt (zie NOG_NA_TE_GAAN). Daarom kan deze functie dat niet uit de kaart halen;
    ze neemt de markering van de gebruiker over (per clip een ``onderwater``-vlag) en
    houdt de onderwaterclips apart, want die vragen een eigen kleurbehandeling (rood
    wegtrekken) en een eigen geluidsaanpak. Zonder markering wordt er niets verzonnen.
    """
    onder, boven, zonder = [], [], []
    for clip in clips:
        naam = str(clip.get("naam") or clip.get("bestand") or "")
        vlag = clip.get("onderwater")
        if vlag is None:
            zonder.append(naam)
        elif vlag:
            onder.append(naam)
        else:
            boven.append(naam)
    return {"status": "gescheiden" if onder else "geen",
            "onderwater": sorted(onder), "boven_water": sorted(boven),
            "zonder_markering": sorted(zonder),
            "reden": (f"{len(onder)} onderwaterclip(s) apart gehouden voor kleur en geluid."
                      if onder else
                      "Geen clip als onderwater gemarkeerd; de kaart draagt die vlag niet."),
            "functie": "onderwateropnames"}


# ---------------------------------------------------------------------------
# 764: Groothoekvervorming
# ---------------------------------------------------------------------------

def groothoek_vervorming(bron: str | Path) -> dict:
    """764 — Herken de groothoekvervorming voor correctie in de montage.

    Actiecamera's hebben een sterke groothoeklens die het beeld tonen als een visoog. De
    *instelling* (Wide/Medium/Narrow/SuperView) staat niet als los leesbaar veld in de
    MP4 (zie NOG_NA_TE_GAAN), dus dat gokken we niet. Wat we wél kunnen narekenen is de
    gemeten beeldafmeting uit het ``tkhd``-vak: die bepaalt welk vervormingsprofiel bij
    de opname hoort. We melden de afmeting en dat de vervorming om een profiel vraagt.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "clips": [], "bewijs": [],
                "reden": "Geen videobestanden gevonden om de groothoek te beoordelen.",
                "functie": "groothoek_vervorming"}
    clips, bewijs = [], []
    for pad in bestanden:
        info = _beeldinfo(pad)
        clips.append({"bestand": Path(pad).name, "breedte": info["breedte"],
                      "hoogte": info["hoogte"]})
        if info["breedte"] and info["hoogte"]:
            bewijs.append(f"{Path(pad).name}: {info['breedte']}×{info['hoogte']}")
    met = [c for c in clips if c["breedte"]]
    return {"status": "gemeten" if met else "onbekend",
            "clips": sorted(clips, key=lambda c: c["bestand"]), "bewijs": bewijs,
            "reden": (f"{len(met)} opname(n) met gemeten beeldafmeting; kies het "
                      "vervormingsprofiel op die afmeting. De beeldhoek-instelling "
                      "staat niet op de kaart." if met else
                      "Geen beeldafmeting te lezen; groothoekvervorming niet vast te stellen."),
            "functie": "groothoek_vervorming"}


# ---------------------------------------------------------------------------
# 765: Accu en opnamestatus
# ---------------------------------------------------------------------------

def accu_en_status(bron: str | Path, *, accu: "dict | None" = None) -> dict:
    """765 — Lees, waar mogelijk, de opnamestatus en de accu per clip.

    Wat je aan het echte materiaal kunt zien: of een opname **netjes is afgesloten**. Een
    goed afgesloten MP4 heeft een ``moov``-doos; een opname die door een lege accu of het
    lostrekken van de kaart is afgebroken, mist die doos en is niet af te spelen zonder
    herstel. Dat is de opnamestatus die we écht kunnen lezen. Het accupercentage staat
    niet als kaartbestand in het GPMF-spoor (zie NOG_NA_TE_GAAN); de meegegeven ``accu``
    per bestand wordt alleen overgenomen en verder niets verzonnen.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "clips": [], "bewijs": [],
                "reden": "Geen videobestanden gevonden om de status te lezen.",
                "functie": "accu_en_status"}
    accu = accu or {}
    clips, bewijs = [], []
    for pad in bestanden:
        info = _beeldinfo(pad)
        afgesloten = bool(info["moov"])
        niveau = accu.get(Path(pad).name)
        clips.append({"bestand": Path(pad).name, "afgesloten": afgesloten,
                      "accu": niveau})
        bewijs.append(f"{Path(pad).name}: {'afgesloten' if afgesloten else 'afgebroken'}"
                      + (f", accu {niveau}%" if niveau is not None else ""))
    afgebroken = [c["bestand"] for c in clips if not c["afgesloten"]]
    return {"status": "afgebroken" if afgebroken else "gelezen",
            "clips": sorted(clips, key=lambda c: c["bestand"]),
            "afgebroken": sorted(afgebroken), "bewijs": bewijs,
            "reden": (f"{len(afgebroken)} clip(s) missen de moov-doos en zijn afgebroken "
                      "opgenomen (herstel nodig)." if afgebroken else
                      "Alle clips hebben een moov-doos en zijn netjes afgesloten. Het "
                      "accupercentage staat niet op de kaart."),
            "functie": "accu_en_status"}


# ---------------------------------------------------------------------------
# 766: Opnames met hoge snelheid (off-speed)
# ---------------------------------------------------------------------------

def hoge_snelheid(bron: str | Path, *, project_fps: float = 25.0) -> dict:
    """766 — Herken vertraagde opnames (off-speed) en houd ze als aparte groep.

    Wat je kunt narekenen: de beeldsnelheid van een clip volgt uit de mediatijdschaal
    (``mdhd``) en de gemiddelde monsterduur (``stts``) in de MP4. Is die snelheid hoger
    dan de projectsnelheid, dan speelt het beeld bij de projectsnelheid vertraagd af
    (off-speed) en hoort het bij het vertragingsmateriaal. We rekenen per clip de
    vertragingsfactor uit en houden de twee groepen gescheiden.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "vertraagd": [], "normaal": [], "bewijs": [],
                "reden": "Geen videobestanden gevonden om de snelheid te beoordelen.",
                "functie": "hoge_snelheid"}
    vertraagd, normaal, onbekend, bewijs = [], [], [], []
    for pad in bestanden:
        info = _beeldinfo(pad)
        fps = info["fps"]
        if fps is None:
            onbekend.append(Path(pad).name)
            continue
        if project_fps > 0 and fps > project_fps:
            vertraagd.append({"bestand": Path(pad).name, "opname_fps": fps,
                              "vertraging": round(fps / project_fps, 3)})
        else:
            normaal.append(Path(pad).name)
        bewijs.append(f"{Path(pad).name}: {fps} fps")
    return {"status": "gevonden" if vertraagd else ("onbekend" if not bewijs else "geen"),
            "vertraagd": sorted(vertraagd, key=lambda c: c["bestand"]),
            "normaal": sorted(normaal), "zonder_snelheid": sorted(onbekend),
            "project_fps": project_fps, "bewijs": bewijs,
            "reden": (f"{len(vertraagd)} off-speed-opname(s) apart gehouden."
                      if vertraagd else
                      ("Geen vertraagde opnames boven de projectsnelheid."
                       if bewijs else
                       "Geen beeldsnelheid uit de dozen te lezen; niets beoordeeld.")),
            "functie": "hoge_snelheid"}


# ---------------------------------------------------------------------------
# 767: Geluid vervangen
# ---------------------------------------------------------------------------

def geluid_vervangen(bron: str | Path) -> dict:
    """767 — Markeer het zwakke geluid voor vervanging in de montage.

    Actiecamera's nemen geluid op met een klein, ingebouwd microfoontje dat door wind en
    de behuizing doorgaans zwak klinkt. Of het geluid in een clip *zwak* is, is niet uit
    de kaart af te leiden — dat hoor je. Wat we wél kunnen narekenen: of er een
    geluidsspoor is (het ``soun``-spoor in de MP4) en uit welke codec het bestaat. We
    melden dat per clip en markeren elke clip met geluid als kandidaat voor vervanging.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "clips": [], "bewijs": [],
                "reden": "Geen videobestanden gevonden om het geluid te beoordelen.",
                "functie": "geluid_vervangen"}
    clips, bewijs = [], []
    for pad in bestanden:
        info = _beeldinfo(pad)
        audiocodecs = [c for c in info["codecs"] if c in ("mp4a", "ac-3", "alac", "Opus")]
        clips.append({"bestand": Path(pad).name, "heeft_geluid": info["heeft_audio"],
                      "audiocodecs": audiocodecs})
        if info["heeft_audio"]:
            bewijs.append(f"{Path(pad).name}: geluidsspoor ({', '.join(audiocodecs) or 'codec onbekend'})")
    met = [c for c in clips if c["heeft_geluid"]]
    return {"status": "markeren" if met else "geen",
            "clips": sorted(clips, key=lambda c: c["bestand"]),
            "te_vervangen": sorted(c["bestand"] for c in met), "bewijs": bewijs,
            "reden": (f"{len(met)} clip(s) met een eigen geluidsspoor gemarkeerd voor "
                      "vervanging; de geluidskwaliteit zelf is niet uit de kaart te halen."
                      if met else
                      "Geen clip met een geluidsspoor gevonden; niets te vervangen."),
            "functie": "geluid_vervangen"}


# ---------------------------------------------------------------------------
# 768: Bevestigingsstand
# ---------------------------------------------------------------------------

def bevestigingsstand(clips: list[dict]) -> dict:
    """768 — Lees, waar mogelijk, de stand van de bevestiging (mountstand).

    De hoek waaronder de camera op het harnas, de helm of het stuur is bevestigd, staat
    niet als leesbaar veld in de MP4 (zie NOG_NA_TE_GAAN). Deze functie kan dat dus niet
    uit de kaart halen; ze neemt een meegegeven ``stand`` per clip over (bijvoorbeeld
    'helm', 'borst', 'stuur') en groepeert de beelden daarop, zodat de montage ze per
    stand kan behandelen. Zonder opgave wordt er niets verzonnen.
    """
    per_stand: dict[str, list[str]] = {}
    zonder: list[str] = []
    for clip in clips:
        naam = str(clip.get("naam") or clip.get("bestand") or "")
        stand = clip.get("stand")
        if stand:
            per_stand.setdefault(str(stand), []).append(naam)
        else:
            zonder.append(naam)
    return {"status": "gegroepeerd" if per_stand else "onbekend",
            "per_stand": {k: sorted(v) for k, v in sorted(per_stand.items())},
            "zonder_stand": sorted(zonder),
            "reden": (f"{len(per_stand)} bevestigingsstand(en) gegroepeerd."
                      if per_stand else
                      "Geen bevestigingsstand aangeleverd; die staat niet op de kaart."),
            "functie": "bevestigingsstand"}


# ---------------------------------------------------------------------------
# 769: Datum en tijd gelijk
# ---------------------------------------------------------------------------

def datum_en_tijd_gelijk(bron: str | Path) -> dict:
    """769 — Zet de klok van alle actiecamera's gelijk om de tijden te laten kloppen.

    Wat je aan het echte materiaal kunt narekenen: de opnametijd van elke clip staat in
    het ``mvhd``-vak (seconden sinds 1904-01-01, UTC). We zetten de eerste opnametijd van
    elke camera naast elkaar en rekenen het verschil (de klokafwijking) uit. Is dat
    verschil groter dan een halve seconde, dan liepen de klokken uiteen en moeten de
    tijden worden gelijkgezet voordat je op tijdcode monteert. We melden de afwijking en
    verzinnen geen correctie.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "klokken": [], "bewijs": [],
                "reden": "Geen videobestanden gevonden om de klokken te vergelijken.",
                "functie": "datum_en_tijd_gelijk"}
    eerste_per_camera: dict[str, dict] = {}
    bewijs: list[str] = []
    for pad in bestanden:
        c = _clip_info(pad)
        info = c["info"]
        if info["opname_seconden"] is None:
            continue
        sleutel = c["voorvoegsel"] or "?"
        vorige = eerste_per_camera.get(sleutel)
        if vorige is None or info["opname_seconden"] < vorige["seconden"]:
            eerste_per_camera[sleutel] = {"bestand": c["bestand"],
                                          "seconden": info["opname_seconden"],
                                          "tijd": info["opname_tijd"]}
        bewijs.append(f"{c['bestand']}: {info['opname_tijd']}")
    if len(eerste_per_camera) < 2:
        return {"status": "onbekend" if eerste_per_camera else "leeg",
                "klokken": [v | {"voorvoegsel": k} for k, v in eerste_per_camera.items()],
                "bewijs": bewijs, "afwijking_s": None,
                "reden": ("Minder dan twee camera-voorvoegsels met een leesbare tijd; "
                          "gelijkzetten is niet na te rekenen."),
                "functie": "datum_en_tijd_gelijk"}
    seconden = [v["seconden"] for v in eerste_per_camera.values()]
    afwijking = max(seconden) - min(seconden)
    klokken = [{"voorvoegsel": k, **v} for k, v in sorted(eerste_per_camera.items())]
    return {"status": "gelijk" if afwijking <= 0.5 else "gelijk_te_zetten",
            "klokken": klokken, "afwijking_s": afwijking, "bewijs": bewijs,
            "reden": (f"De eerste opnametijden liggen {afwijking} s uiteen; "
                      + ("de klokken lopen gelijk." if afwijking <= 0.5 else
                         "zet de klokken gelijk voordat je op tijdcode monteert.")),
            "functie": "datum_en_tijd_gelijk"}


# ---------------------------------------------------------------------------
# 770: Snelle clip voor social media
# ---------------------------------------------------------------------------

def snelle_clips(bron: str | Path, *, max_seconden: float = 30.0) -> dict:
    """770 — Zet korte actieclips direct klaar voor de kanalen van social media.

    Wat je kunt narekenen: de lengte van een clip volgt uit de duur (``mvhd``) gedeeld
    door de tijdschaal. Clips die kort genoeg zijn (standaard 30 s) zijn geschikt om
    direct naar de socials te gaan. We selecteren die clips op hun echte lengte en
    zetten ze in een korte lijst; langere clips laten we met rust. De korte clips zijn
    daarmee klaar om uit te nemen of te knippen — er wordt geen inhoud beoordeeld.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "korte_clips": [], "bewijs": [],
                "reden": "Geen videobestanden gevonden om korte clips te kiezen.",
                "functie": "snelle_clips"}
    korte, lange, bewijs = [], [], []
    for pad in bestanden:
        info = _beeldinfo(pad)
        duur = info["duur_s"]
        if duur is None:
            continue
        bewijs.append(f"{Path(pad).name}: {duur} s")
        (korte if duur <= max_seconden else lange).append(
            {"bestand": Path(pad).name, "duur_s": duur})
    return {"status": "gevonden" if korte else ("onbekend" if not bewijs else "geen"),
            "korte_clips": sorted(korte, key=lambda c: c["bestand"]),
            "lange_clips": sorted(c["bestand"] for c in lange),
            "max_seconden": max_seconden, "bewijs": bewijs,
            "reden": (f"{len(korte)} clip(s) van {max_seconden} s of korter klaargezet "
                      "voor de socials." if korte else
                      ("Geen clip kort genoeg voor directe plaatsing."
                       if bewijs else "Geen cliplengte uit de dozen te lezen.")),
            "functie": "snelle_clips"}


# ---------------------------------------------------------------------------
# 771: Kleurcorrectie actie
# ---------------------------------------------------------------------------

def kleurcorrectie(bron: str | Path) -> dict:
    """771 — Geef beelden van actiecamera's een eigen kleurbehandeling.

    Wat je aan het echte materiaal kunt narekenen: of de MP4 een ``colr``-vak draagt en
    welke kleurcodering (CICP-codes voor primair, overdracht en matrix) daarin staat. Die
    codering vertelt hoe het beeld bedoeld is en welke omzetting de kleurbehandeling moet
    toepassen. We melden de gevonden codering per clip. Welke 'flat'- of 'GoPro'-kleur-
    instelling in het toestel stond, staat niet in de MP4 (zie NOG_NA_TE_GAAN) en wordt
    niet gegokt.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "clips": [], "bewijs": [],
                "reden": "Geen videobestanden gevonden om de kleur te beoordelen.",
                "functie": "kleurcorrectie"}
    clips, bewijs = [], []
    for pad in bestanden:
        info = _beeldinfo(pad)
        clips.append({"bestand": Path(pad).name, "kleurcodering": info["colr"]})
        if info["colr"]:
            bewijs.append(f"{Path(pad).name}: {info['colr']}")
    met = [c for c in clips if c["kleurcodering"]]
    return {"status": "gevonden" if met else "onbekend",
            "clips": sorted(clips, key=lambda c: c["bestand"]), "bewijs": bewijs,
            "reden": (f"{len(met)} clip(s) dragen een colr-vak met de kleurcodering; pas "
                      "daarop de kleurbehandeling toe." if met else
                      "Geen colr-vak met kleurcodering gevonden; er wordt niets aangenomen."),
            "functie": "kleurcorrectie"}


# ---------------------------------------------------------------------------
# 772: Waterdruppels markeren
# ---------------------------------------------------------------------------

def waterdruppels(clips: list[dict]) -> dict:
    """772 — Markeer clips met waterdruppels op de lens voor hercontrole.

    Waterdruppels op de lens zijn aan het bestand niet te zien — het is een beeld- en
    beoordelingskwestie, niet iets wat de camera wegschrijft (zie NOG_NA_TE_GAAN). Deze
    functie neemt de markering van de gebruiker over: per clip een ``druppels``-vlag of
    een lijst tijdstippen waarop de lens nat was. Ze houdt die clips apart zodat ze
    opnieuw bekeken kunnen worden. Zonder markering wordt er niets verzonnen.
    """
    gemarkeerd, schoon, zonder = [], [], []
    for clip in clips:
        naam = str(clip.get("naam") or clip.get("bestand") or "")
        vlag = clip.get("druppels")
        momenten = clip.get("tijdstippen") or []
        if vlag is None and not momenten:
            zonder.append(naam)
            continue
        if vlag or momenten:
            gemarkeerd.append({"bestand": naam, "tijdstippen": sorted(momenten)})
        else:
            schoon.append(naam)
    return {"status": "gemarkeerd" if gemarkeerd else "geen",
            "te_hercontroleren": gemarkeerd, "schoon": sorted(schoon),
            "zonder_markering": sorted(zonder),
            "reden": (f"{len(gemarkeerd)} clip(s) met waterdruppels gemarkeerd voor "
                      "hercontrole." if gemarkeerd else
                      "Geen clip gemarkeerd; waterdruppels zijn niet uit de kaart te lezen."),
            "functie": "waterdruppels"}


# ---------------------------------------------------------------------------
# 773: Meerdere resoluties scheiden
# ---------------------------------------------------------------------------

def meerdere_resoluties(bron: str | Path) -> dict:
    """773 — Houd verschillende resoluties binnen één shoot gescheiden.

    Wat je aan het echte materiaal kunt narekenen: de beeldafmeting van elke clip staat
    in het ``tkhd``-vak van het videospoor. We groeperen de clips op die afmeting, zodat
    de opnames van verschillende resoluties niet door elkaar raken in de montage. Elke
    groep noemt de afmeting en de clips erin; een clip zonder leesbare afmeting komt
    apart te staan en wordt niet stilzwijgend aan een groep geplakt.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "per_resolutie": {}, "bewijs": [],
                "reden": "Geen videobestanden gevonden om te scheiden.",
                "functie": "meerdere_resoluties"}
    per: dict[str, list[str]] = {}
    onbekend, bewijs = [], []
    for pad in bestanden:
        info = _beeldinfo(pad)
        if info["breedte"] and info["hoogte"]:
            sleutel = f"{info['breedte']}x{info['hoogte']}"
            per.setdefault(sleutel, []).append(Path(pad).name)
            bewijs.append(f"{Path(pad).name}: {sleutel}")
        else:
            onbekend.append(Path(pad).name)
    return {"status": "gescheiden" if len(per) > 1 else ("één" if per else "onbekend"),
            "per_resolutie": {k: sorted(v) for k, v in sorted(per.items())},
            "onbekend": sorted(onbekend), "bewijs": bewijs,
            "reden": (f"{len(per)} resolutie(s) gevonden en gescheiden."
                      if per else "Geen beeldafmeting te lezen; niets te scheiden."),
            "functie": "meerdere_resoluties"}


# ---------------------------------------------------------------------------
# 774: Meta-gegevens (snelheid en hoogte) lezen
# ---------------------------------------------------------------------------

def meta_gegevens(bron: str | Path, *, telemetrie: "dict | None" = None) -> dict:
    """774 — Leg, waar mogelijk, de snelheid en de hoogte uit de bestanden vast.

    Wat je aan het echte materiaal kunt zien: of een clip een GPMF-spoor draagt en welke
    meetsleutels daarin staan (``GPS5``/``GPS9`` voor positie, snelheid en hoogte,
    ``STMP`` voor de tijdstempel, ``ACCL``/``GYRO`` voor de beweging). Die sleutels
    *vinden* we; de binaire waarden volledig ontleden vereist de GPMF-ontleder (zie
    NOG_NA_TE_GAAN). Daarom melden we de aanwezigheid van het spoor per clip en nemen we
    de uitgelezen snelheid en hoogte alleen over als de gebruiker die aanlevert.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "clips": [], "bewijs": [],
                "reden": "Geen videobestanden gevonden om de metagegevens te lezen.",
                "functie": "meta_gegevens"}
    telemetrie = telemetrie or {}
    clips, bewijs = [], []
    for pad in bestanden:
        g = _gpmf_sleutels(pad)
        naam = Path(pad).name
        eigen = telemetrie.get(naam, {})
        clips.append({"bestand": naam, "gpmf": g["aanwezig"], "sleutels": g["sleutels"],
                      "snelheid": eigen.get("snelheid"), "hoogte": eigen.get("hoogte")})
        if g["aanwezig"]:
            bewijs.append(f"{naam}: GPMF-spoor ({', '.join(g['sleutels']) or 'sleutels niet herkend'})")
    met_gpmf = [c for c in clips if c["gpmf"]]
    met_waarde = [c for c in clips if c["snelheid"] is not None or c["hoogte"] is not None]
    return {"status": "gevonden" if met_waarde else ("telemetrie_aanwezig" if met_gpmf
                                                     else "onbekend"),
            "clips": sorted(clips, key=lambda c: c["bestand"]), "bewijs": bewijs,
            "reden": (f"{len(met_waarde)} clip(s) met aangeleverde snelheid/hoogte."
                      if met_waarde else
                      (f"{len(met_gpmf)} clip(s) dragen een GPMF-spoor; de waarden zelf "
                       "vereisen de GPMF-ontleder en zijn niet los gelezen."
                       if met_gpmf else
                       "Geen GPMF-spoor gevonden; geen metagegevens om vast te leggen.")),
            "functie": "meta_gegevens"}


# ---------------------------------------------------------------------------
# 775: Snel knippen op markers
# ---------------------------------------------------------------------------

def snel_knippen(markers: list[dict], *, marge_s: float = 2.0) -> dict:
    """775 — Knip pakkende momenten op marker snel uit tot korte clips.

    De 'pakkende momenten' zelf zijn een beoordeling; die staan niet in de kaart. Wat we
    kunnen doen is de door de gebruiker gezette markers verwerken: we zetten elke marker
    met een tijdstip om naar een kort uitknipvenster (standaard rond de marker) dat de
    montage direct kan gebruiken. We melden per marker het venster en sorteren de
    momenten op tijd. Zonder markers is er niets uit te knippen.
    """
    uit, zonder = [], []
    for marker in markers:
        naam = str(marker.get("bestand") or marker.get("naam") or "")
        moment = marker.get("tijdstip") or marker.get("tijd")
        try:
            seconden = float(moment)
        except (TypeError, ValueError):
            zonder.append({"bestand": naam, "marker": moment})
            continue
        uit.append({"bestand": naam, "marker_s": round(seconden, 3),
                    "van_s": round(max(0.0, seconden - marge_s), 3),
                    "tot_s": round(seconden + marge_s, 3)})
    uit.sort(key=lambda m: (m["bestand"], m["marker_s"]))
    return {"status": "geknipt" if uit else "leeg",
            "vensters": uit, "zonder_tijdstip": zonder, "marge_s": marge_s,
            "reden": (f"{len(uit)} marker(s) omgezet naar een uitknipvenster."
                      if uit else
                      "Geen markers met een geldig tijdstip om uit te knippen."),
            "functie": "snel_knippen"}


# ---------------------------------------------------------------------------
# 776: Bestandsgrootte bewaken
# ---------------------------------------------------------------------------

def bestandsgrootte_bewaken(bron: str | Path, *, drempel_gb: float = 32.0) -> dict:
    """776 — Bewaak de bestandsgrootte van hoge resoluties voor de opslagplanning.

    Wat je kunt narekenen: de werkelijke grootte van elk bestand op de kaart (in bytes).
    We tellen het totaal op en sorteren de grootste clips vooraan, zodat je weet wat de
    opnames aan opslag vragen. Komt het totaal boven de drempel (standaard 32 GB), dan
    waarschuwen we, want dan past een volgende kaart of het projectarchief er misschien
    niet meer naast. De bitrate wordt niet berekend — die volgt uit grootte én duur en
    zou bij ontbrekende duur een gok worden.
    """
    bestanden = _video_bestanden(bron)
    if not bestanden:
        return {"status": "leeg", "totaal_bytes": 0, "clips": [], "bewijs": [],
                "reden": "Geen videobestanden gevonden om de grootte te bewaken.",
                "functie": "bestandsgrootte_bewaken"}
    clips, totaal = [], 0
    for pad in bestanden:
        try:
            grootte = pad.stat().st_size
        except OSError:  # pragma: no cover
            continue
        totaal += grootte
        clips.append({"bestand": Path(pad).name, "bytes": grootte})
    totaal_gb = round(totaal / (1024 ** 3), 3)
    te_groot = totaal > drempel_gb * (1024 ** 3)
    return {"status": "waarschuwing" if te_groot else "in_orde",
            "totaal_bytes": totaal, "totaal_gb": totaal_gb, "drempel_gb": drempel_gb,
            "clips": sorted(clips, key=lambda c: (-c["bytes"], c["bestand"])),
            "bewijs": [f"{c['bestand']} = {c['bytes']} bytes" for c in clips],
            "reden": (f"Totaal {totaal_gb} GB komt boven de drempel van {drempel_gb} GB; "
                      "plan extra opslag." if te_groot else
                      f"Totaal {totaal_gb} GB blijft onder de drempel van {drempel_gb} GB."),
            "functie": "bestandsgrootte_bewaken"}


# ---------------------------------------------------------------------------
# 777: Waterdicht controleren
# ---------------------------------------------------------------------------

def waterdicht_controleren(project: str, *, items: "list[str] | None" = None,
                           opslaan_pad: str | Path | None = None) -> dict:
    """777 — Koppel een controlelijst voor de waterdichte behuizing aan het project.

    De controle of een behuizing waterdicht is, gebeurt aan de kist en het toestel, niet
    op de kaart. Daarom levert deze functie een vaste, algemene controlelijst (zie
    ``CONTROLELIJST_WATERDICHT``) die aan het project wordt gekoppeld. Met ``opslaan_pad``
    wordt de lijst als leesbaar bestand bewaard en met de eigen ``items`` kan een ploeg
    de lijst aanvullen; zonder eigen items geldt de vaste lijst. Er wordt geen
    waterdicht-stand gelezen of verzonnen.
    """
    lijst = list(items) if items else list(CONTROLELIJST_WATERDICHT)
    uit = {"status": "gekoppeld", "project": project, "controlelijst": lijst,
           "pad": str(opslaan_pad) if opslaan_pad else "",
           "reden": ("Vaste controlelijst aan het project gekoppeld; de waterdicht-stand "
                     "zelf is niet uit de kaart te lezen."),
           "functie": "waterdicht_controleren"}
    if opslaan_pad:
        pad = Path(opslaan_pad)
        pad.parent.mkdir(parents=True, exist_ok=True)
        pad.write_text(json.dumps({"project": project, "controlelijst": lijst},
                                  ensure_ascii=False, indent=2), encoding="utf-8")
        uit["status"] = "bewaard"
    return uit


# ---------------------------------------------------------------------------
# 778: GoPro uitleesprofiel
# ---------------------------------------------------------------------------

def uitleesprofiel(model: str) -> dict:
    """778 — Een vast uitleesprofiel per actiecameramodel versnelt het innemen.

    Het profiel zegt welke mappen en bestandsvormen bij dit model horen en wat je bij de
    inname moet doen; dat scheelt elke keer uitzoeken. Alleen de modelnaam en de
    mapindeling zijn openbare feiten die hier worden vastgelegd. Het model moet bekend
    zijn — een onbekend model levert een duidelijke melding plus het veilige advies
    (hele kaart meenemen) in plaats van een verzonnen profiel.
    """
    kaal = (model or "").strip().casefold()
    treffer = next((p for p in GOPRO_PROFIELEN if p["model"].casefold() == kaal), None)
    if treffer is None:
        return {"status": "onbekend", "model": model, "mappen": (), "video": (),
                "proxy": (),
                "advies": ["Neem de hele kaart mee en kies niets uit; dit model staat "
                           "niet in de vaste uitleesprofielen."],
                "reden": f"Geen uitleesprofiel voor '{model}'.",
                "functie": "uitleesprofiel"}
    advies = [f"Lees de map {'/'.join(treffer['mappen'])} als geheel uit.",
              "Neem de duimnagels (.THM) mee; ze horen bij de clips."]
    if treffer["proxy"]:
        advies.append(f"Neem de lichte proxy's ({', '.join(treffer['proxy'])}) mee voor "
                      "vlot monteren.")
    return {"status": "gevonden", "model": treffer["model"], "mappen": treffer["mappen"],
            "video": treffer["video"], "proxy": treffer["proxy"], "advies": advies,
            "reden": f"Uitleesprofiel voor {treffer['model']}.",
            "functie": "uitleesprofiel"}


# ---------------------------------------------------------------------------
# 779: Actiebeelden naar montage
# ---------------------------------------------------------------------------

def naar_montage(bestanden, *, doel_pad: str | Path, project: str = "Actie") -> dict:
    """779 — Laad beelden van actiecamera's direct in het montageprogramma van de klant.

    We schrijven een **aanhaaklijst** (CSV) met per clip de bestandsnaam, het clipnummer,
    het hoofdstuknummer en — als de MP4 het draagt — de opnametijd, in de volgorde van
    de kaart. Zo'n lijst kan het montageprogramma of een script inlezen. Het opmaken in
    een programma-eigen formaat (FCPXML of AAF) is niet nagerekend en gaat naar
    NOG_NA_TE_GAAN; een verzonnen tussenformaat zou het laden juist breken.
    """
    rijen: list[dict] = []
    for item in bestanden:
        naam = str(item if not isinstance(item, dict) else
                   (item.get("naam") or item.get("bestand") or ""))
        if not naam:
            continue
        ontleed = _parse_gopro_naam(naam) or {}
        opnametijd = ""
        pad = item.get("pad") if isinstance(item, dict) else None
        if pad and Path(pad).is_file():
            opnametijd = _beeldinfo(pad)["opname_tijd"]
        rijen.append({"bestand": naam, "clip": ontleed.get("nummer", ""),
                      "hoofdstuk": ontleed.get("hoofdstuk", ""), "opnametijd": opnametijd})
    pad_uit = Path(doel_pad)
    pad_uit.parent.mkdir(parents=True, exist_ok=True)
    regels = ["bestand;clip;hoofdstuk;opnametijd"]
    regels += [f"{r['bestand']};{r['clip']};{r['hoofdstuk']};{r['opnametijd']}"
               for r in rijen]
    pad_uit.write_text("\n".join(regels) + "\n", encoding="utf-8")
    return {"status": "geschreven" if rijen else "leeg", "project": project,
            "aantal": len(rijen), "pad": str(pad_uit), "lijst": rijen,
            "reden": (f"{len(rijen)} clip(s) in de aanhaaklijst gezet." if rijen else
                      "Geen bestanden om aan te haken."),
            "functie": "naar_montage"}


# ---------------------------------------------------------------------------
# 780: Actiearchief
# ---------------------------------------------------------------------------

def archiefprofiel(project: str, *, opname_datum: str | date | datetime,
                   bewaartermijn_jaren: int = ARCHIEF_BEWAARTERMIJN_JAREN) -> dict:
    """780 — Geef actieopnames een vast archiefprofiel met bewaartermijn.

    Uit de opnamedatum en de bewaartermijn volgt de datum tot wanneer het materiaal
    bewaard moet blijven. Het profiel noemt daarnaast de vorm waarin actiebeelden het
    beste bewaard blijven (het originele MP4-bestand met zijn duimnagel en proxy; nooit
    omzetten bij het archiveren zolang dat niet nodig is). De bewaartermijn hangt van het
    contract af; de standaardwaarde is een gebruikelijk uitgangspunt, geen wet.
    """
    if isinstance(opname_datum, datetime):
        datum = opname_datum.date()
    elif isinstance(opname_datum, date):
        datum = opname_datum
    else:
        try:
            datum = date.fromisoformat(str(opname_datum))
        except ValueError as fout:
            raise GoProFout(
                f"'{opname_datum}' is geen datum (gebruik jjjj-mm-dd)") from fout
    tot = _plus_jaren(datum, bewaartermijn_jaren)
    return {"status": "vastgesteld", "project": project,
            "opname_datum": datum.isoformat(), "bewaartermijn_jaren": bewaartermijn_jaren,
            "bewaren_tot": tot.isoformat(),
            "vorm": ("originele MP4 met bijbehorende .THM en .LRV (niet omzetten)"),
            "reden": (f"Bewaren tot {tot.isoformat()} volgens een termijn van "
                      f"{bewaartermijn_jaren} jaar; de termijn volgt uit het contract."),
            "functie": "archiefprofiel"}


# ---------------------------------------------------------------------------
# De opties van dit hoofdstuk
# ---------------------------------------------------------------------------

#: (nummer, titel, functienaam). De functie is degene die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (761, "Meerdere actiecamera's", "meerdere_actiecamera"),
    (762, "Sterke beweging stabiliseren", "sterke_beweging"),
    (763, "Onderwateropnames", "onderwateropnames"),
    (764, "Groothoek vervorming", "groothoek_vervorming"),
    (765, "Accu en opnamestatus", "accu_en_status"),
    (766, "Opnames met hoge snelheid", "hoge_snelheid"),
    (767, "Geluid vervangen", "geluid_vervangen"),
    (768, "Bevestigingsstand", "bevestigingsstand"),
    (769, "Datum en tijd gelijk", "datum_en_tijd_gelijk"),
    (770, "Snelle clip voor social media", "snelle_clips"),
    (771, "Kleurcorrectie actie", "kleurcorrectie"),
    (772, "Waterdruppels markeren", "waterdruppels"),
    (773, "Meerdere resoluties", "meerdere_resoluties"),
    (774, "Meta gegevens lezen", "meta_gegevens"),
    (775, "Snel knippen", "snel_knippen"),
    (776, "Bestandsgrootte bewaken", "bestandsgrootte_bewaken"),
    (777, "Waterdicht controleren", "waterdicht_controleren"),
    (778, "GoPro uitleesprofiel", "uitleesprofiel"),
    (779, "Actiebeelden naar montage", "naar_montage"),
    (780, "Actiearchief", "archiefprofiel"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de opties en de vaste tabellen van dit hoofdstuk."""
    regels = ["GoPro- en actiecamera-ecosysteem (500-boek 761-780)", "",
              f"{'NR':>3}  {'FUNCTIE':<26} TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {functie:<26} {titel}")
    regels += ["", f"GoPro-profielen ({len(GOPRO_PROFIELEN)}):"]
    for profiel in GOPRO_PROFIELEN:
        regels.append(f"  {profiel['model']:<16}{', '.join(profiel['video'])}"
                      + (f" + proxy {', '.join(profiel['proxy'])}" if profiel["proxy"] else ""))
    regels += ["", f"GPMF-sleutels: {', '.join(GPMF_SLEUTELS)}"]
    regels += ["", "Nog na te gaan (staat niet in de tabel; nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)
