"""Sony-codecs in een MXF-kop: X-OCN (28) en XAVC (29).

`formaten.py` kijkt naar magic bytes, extensies en fourcc's; `cameraherkenning.py`
kijkt naar de mappenstructuur van de kaart. Deze module doet iets anders: hij leest
*wat er in de MXF-kop zelf staat* — het SMPTE-label (de ``UL``) van het beeldspoor —
en zegt dan welk formaat het is. Dat is het enige dat voor X-OCN en XAVC iets zegt;
een ``.mxf``-extensie vertelt niets, want Sony stopt X-OCN, Sony RAW, XAVC en MPEG-2
allemaal in dezelfde OP1a-container.

Wat je aan de echte kop kunt zien:

* **Het partitielabel** (de eerste ``KLV`` in het bestand). Daarin staan twee bytes
  die de bouw beschrijven: welke partitie het is (header/body/footer) en of die open
  of gesloten, compleet of onvolledig is.
* **Het operationeel patroon** (``OP1a`` of ``OP-Atom``). Dat staat als UL in de
  partitiewaarde. Voor de montage maakt dat uit: bij OP-Atom is één opname in stukken
  geknipt die met dezelfde stam in verschillende mappen bij elkaar horen.
* **De beeld-UL** uit de kopmetadata (de CDCI-essencebeschrijving van de eerste
  beeldtrack). Die UL noemt de codec. Elke UL begint met de vier bytes ``06 0E 2B 34``;
  daar is hij aan te herkennen.

Over ``UL``'s is één ding heilig: **verzin er nooit één**. Een verzonnen UL laat
materiaal verdwijnen. Daarom staat bij elk label in ``BEELD_LABELS`` in welke bron het
is nagekeken, en staat alles wat ik niet met zekerheid kon vaststellen in
``NOG_NA_TE_GAAN`` in plaats van in de tabel. XAVC is daar het duidelijkste voorbeeld
(optie 29): XAVC gebruikt dezelfde AVC-profiel-UL als H.264/AVC-Intra van andere merken.
Aan de codec-UL alleen is XAVC dus *niet* te herkennen; wél aan de Sony-kaartstructuur
(``XDROOT``/``M4ROOT``) samen met een AVC- of HEVC-sample-entry. Dat is wat
``xavc_uit_structuur()`` doet, en die functie zegt met zoveel woorden dat het op de
structuur berust en niet op de codec.

De nummers tussen haakjes zijn de opties uit het 500-boek.
"""
from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Constanten
# ---------------------------------------------------------------------------

#: Elke SMPTE Universal Label begint met deze vier bytes; dat is de handtekening.
UL_BEGIN = b"\x06\x0e\x2b\x34"

#: Zoveel van de kop lezen we hoogstens. De beeld-UL staat in de kopmetadata en
#: die staat vrijwel altijd ruim binnen het eerste stuk van het bestand.
KOP_LENGTE = 262144

#: Partitielabel: bytes 1-4 zijn ``06 0E 2B 34``, byte 5 is ``02`` (SMPTE-groups) en
#: bytes 9-12 zijn ``0D 01 02 01``. Byte 14 (index 13) zegt welke partitie het is en
#: byte 15 (index 14) de status. Bron: EBU QC 0063W "Partition Status" en de echte
#: Sony/IRT-analyse van ``Sony-00001.mxf`` (FFmpeg fate-suite).
PARTITIE_SOORT = {0x02: "header", 0x03: "body", 0x04: "footer"}
PARTITIE_STATUS = {
    0x01: "open, onvolledig",
    0x02: "gesloten, onvolledig",
    0x03: "open, compleet",
    0x04: "gesloten, compleet",
}

#: Operationeel patroon: bytes 1-13 vast. OP1a = "single item, single package" (wat
#: bijna elk echt bestand is); OP-Atom = elk spoor in een eigen bestand.
#: Bron: FFmpeg ``libavformat/mxf.c`` (OP1a en de OPAtom-muxer), de OP1a-dumps in
#: de FFmpeg-tickets (``060e2b34.04010101.0d010201.01010900``) en de OP-Atom-dump
#: ``060e2b34.04010102.0d010201.10030000``.
OP1A_PREFIX = bytes.fromhex("060e2b34040101010d01020101")
OP_ATOM_PREFIX = bytes.fromhex("060e2b34040101020d01020110")

#: De item-designator van een Sony X-OCN-beeld-UL: bytes 9-14 = ``0E 06 04 01 02 06``.
#: Alleen deze vaste kern is nagerekend; de twee sluitbytes verschillen per kwaliteit
#: (XT/ST/LT/C1/C2) en staan niet op één waarde. Daarom matchen we op de kern.
#: Bron: echte MediaInfo-uitvoer op een VENICE X-OCN-bestand (Codec ID
#: ``0E060D0302020100-0E06040102060501``, geciteerd op het Lightworks-forum) en het
#: SwiftMediaMetadata-project (``060e2b34.0401.0106.0e06.0401.0206.06xx``).
XOCN_KERN = bytes.fromhex("0e0604010206")
XOCN_NAAM = "Sony X-OCN (XT / ST / LT / C1 / C2)"
XOCN_BRON = ("MediaInfo-uitvoer op een Sony VENICE X-OCN .mxf (Codec ID "
             "0E060D0302020100-0E06040102060501; Lightworks-forum) en "
             "SwiftMediaMetadata README (060e2b34.0401.0106.0e06.0401.0206.06xx)")
XOCN_NOOT = ("Alleen de vaste kern 0E0604010206 (bytes 9-14) is nagerekend; de "
             "sluitbyte hangt af van de kwaliteit (XT/ST/LT/C1/C2) en staat niet vast.")

#: De Sony-kaartmappen waaraan XAVC (maar niet de codec!) te herkennen is.
XAVC_MAPPEN = ("xdroot", "m4root")
XAVC_BRON = ("Sony XAVC RDD 32:2014 (MXF/XDROOT) en Sony-ondersteuning voor "
             "XAVC S/HS in PRIVATE/M4ROOT; zie ook cameraherkenning.py")
AVC_SAMPLE_ENTRIES = (b"avc1", b"avc3")
HEVC_SAMPLE_ENTRIES = (b"hvc1", b"hev1")

#: Hoeveel bestanden we onder de kaartmappen hoogstens nakijken.
XAVC_MAX_BESTANDEN = 60


class Mxffout(ValueError):
    """Het bestand is leeg, afgekapt of geen MXF; de kop is niet te lezen."""


# ---------------------------------------------------------------------------
# De tabel met bekende beeld-UL's (optie 28)
# ---------------------------------------------------------------------------
#
# ``ul`` is de kop van de UL die we matchen (16 bytes, of een kortere vaste kop als
#   de bron zelf maar zoveel bytes vastlegt); ``lengte`` is het aantal bytes daarvan.
# Als meerdere labels passen, wint de langste (meest specifieke) match.
# Bij twijfel geldt: liever in ``NOG_NA_TE_GAAN`` dan een verzonnen toetsingswaarde.

BEELD_LABELS: tuple[dict, ...] = (
    {
        "naam": "Apple ProRes 422 HQ",
        "ul": "060e2b340401010d0401020203060400", "lengte": 16,
        "bron": "SMPTE RDD 44:2022, tabel 5 (ProResPictureCoding422HQ)",
    },
    {
        "naam": "Apple ProRes 422",
        "ul": "060e2b340401010d0401020203060300", "lengte": 16,
        "bron": "SMPTE RDD 44:2022, tabel 5 (ProResPictureCoding422)",
    },
    {
        "naam": "Apple ProRes 422 LT",
        "ul": "060e2b340401010d0401020203060200", "lengte": 16,
        "bron": "SMPTE RDD 44:2022, tabel 5 (ProResPictureCoding422LT)",
    },
    {
        "naam": "Apple ProRes 422 Proxy",
        "ul": "060e2b340401010d0401020203060100", "lengte": 16,
        "bron": "SMPTE RDD 44:2022, tabel 5 (ProResPictureCoding422Proxy)",
    },
    {
        "naam": "Apple ProRes 4444",
        "ul": "060e2b340401010d0401020203060500", "lengte": 16,
        "bron": "SMPTE RDD 44:2022, tabel 5 (ProResPictureCoding4444)",
    },
    {
        "naam": "Apple ProRes (profiel niet vastgelegd in deze kop)",
        "ul": "060e2b340401010d040102020306", "lengte": 14,
        "bron": "FFmpeg libavformat/mxf.c (ff_mxf_codec_uls, AV_CODEC_ID_PRORES)",
    },
    {
        "naam": "H.264/AVC High 422 Intra RP2027 (XAVC-I én AVC-Intra; het label noemt "
                "geen merk)",
        "ul": "060e2b340401010a0401020201322101", "lengte": 16,
        "bron": "SMPTE RDD 32:2014 en ARD/ZDF HDF02b (H.264 High 422 Intra RP2027)",
    },
    {
        "naam": "H.264/AVC High 422 Intra (XAVC 4K-I én AVC-Intra; geen merkteken)",
        "ul": "060e2b340401010a0401020201323001", "lengte": 16,
        "bron": "SMPTE RDD 32:2014, tabel 3 (AVC High 422 Intra, XAVC 4K Intra)",
    },
    {
        "naam": "H.264/AVC High Profile (XAVC 4K; geen merkteken)",
        "ul": "060e2b340401010d0401020201314001", "lengte": 16,
        "bron": "SMPTE RDD 32:2014, tabel 5 (AVC High Profile, XAVC 4K)",
    },
    {
        "naam": "H.264/AVC High 422 Profile (geen merkteken)",
        "ul": "060e2b340401010d0401020201316001", "lengte": 16,
        "bron": "ARD/ZDF XDF-01 (AVC High 422 Profile Unconstrained Coding)",
    },
    {
        "naam": "H.264/AVC Intra (generiek)",
        "ul": "060e2b340401010a040102020132", "lengte": 14,
        "bron": "FFmpeg libavformat/mxf.c (H.264/MPEG-4 AVC Intra)",
    },
    {
        "naam": "H.264/AVC SPS/PPS in-band",
        "ul": "060e2b340401010a040102020131", "lengte": 14,
        "bron": "FFmpeg libavformat/mxf.c (AVC SPS/PPS in-band)",
    },
    {
        "naam": "SMPTE VC-3 / DNxHD",
        "ul": "060e2b34040101010401020271", "lengte": 13,
        "bron": "FFmpeg libavformat/mxf.c (SMPTE VC-3/DNxHD)",
    },
    {
        "naam": "SMPTE VC-3 / DNxHD",
        "ul": "060e2b3404010101040102020302", "lengte": 14,
        "bron": "FFmpeg libavformat/mxf.c (SMPTE VC-3/DNxHD)",
    },
    {
        "naam": "SMPTE VC-3 / DNxHD (legacy Avid Media Composer)",
        "ul": "060e2b34040101010e04020102040100", "lengte": 16,
        "bron": "FFmpeg libavformat/mxf.c (VC-3 legacy Avid)",
    },
    {
        "naam": "DNxUncompressed (SMPTE RDD 50)",
        "ul": "060e2b340401010d040102020307", "lengte": 14,
        "bron": "FFmpeg libavformat/mxf.c (AV_CODEC_ID_DNXUC)",
    },
    {
        "naam": "MPEG-2 422P@ML D-10 50Mbps",
        "ul": "060e2b34040101010401020201020101", "lengte": 16,
        "bron": "FFmpeg libavformat/mxf.c en mxf2raw (D-10 50Mbps)",
    },
    {
        "naam": "MPEG-2 MP@ML Long GoP",
        "ul": "060e2b34040101030401020201011100", "lengte": 16,
        "bron": "FFmpeg libavformat/mxf.c (MP@ML Long GoP)",
    },
    {
        "naam": "MPEG-2 MP@HL Long GoP",
        "ul": "060e2b34040101030401020201030300", "lengte": 16,
        "bron": "FFmpeg libavformat/mxf.c (MP@HL Long GoP)",
    },
    {
        "naam": "MPEG-2 422P@HL I-Frame",
        "ul": "060e2b34040101030401020201040200", "lengte": 16,
        "bron": "FFmpeg libavformat/mxf.c (422P@HL I-Frame)",
    },
    {
        "naam": "JPEG 2000 codestream",
        "ul": "060e2b34040101070401020203010100", "lengte": 16,
        "bron": "FFmpeg libavformat/mxf.c (JPEG 2000 code stream)",
    },
    {
        "naam": "Ongecomprimeerd beeld (uncompressed)",
        "ul": "060e2b3404010101040102017f", "lengte": 13,
        "bron": "FFmpeg libavformat/mxf.c (uncompressed)",
    },
    {
        "naam": "Ongecomprimeerd 422 8-bit",
        "ul": "060e2b340401010a04010201010201", "lengte": 15,
        "bron": "FFmpeg libavformat/mxf.c (uncompressed 422 8-bit)",
    },
    {
        "naam": "V210 (ongecomprimeerd 10-bit)",
        "ul": "060e2b340401010a0401020101020201", "lengte": 16,
        "bron": "FFmpeg libavformat/mxf.c (V210)",
    },
    {
        "naam": "ARRIRAW 12-bit",
        "ul": "060e2b340401010d0401020102010101", "lengte": 16,
        "bron": "SMPTE RDD 54:2022, tabel 3 (ARRIRAWCoding12bit)",
    },
    {
        "naam": "ARRIRAW 13-bit",
        "ul": "060e2b340401010d0401020102010103", "lengte": 16,
        "bron": "SMPTE RDD 54:2022, tabel 3 (ARRIRAWCoding13bit)",
    },
    {
        "naam": "ARRIRAW 12-bit High Density",
        "ul": "060e2b340401010d0401020102010201", "lengte": 16,
        "bron": "SMPTE RDD 54:2022, tabel 3 (ARRIRAWCodingHighDensity12bit)",
    },
    {
        "naam": "FFV1",
        "ul": "060e2b340401010d04010202030901", "lengte": 15,
        "bron": "FFmpeg libavformat/mxf.c (FFV1)",
    },
)

#: Labels die ik NIET in de tabel durf te zetten, met de reden. Nooit gokken: een
#: verkeerde UL laat materiaal verdwijnen.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {
        "onderwerp": "De volledige 16-byte Sony X-OCN-UL",
        "waarom": ("Alleen de vaste kern 0E0604010206 is met twee bronnen nagerekend "
                   "(zie XOCN_KERN). De sluitbytes verschillen per kwaliteit en de "
                   "eerste acht bytes zijn maar uit één bron bekend; daarom matchen we "
                   "op de kern en niet op één 'echte' 16-byte waarde."),
    },
    {
        "onderwerp": "Sony RAW (F65/F55, 16-bit RAW in MXF)",
        "waarom": ("Geen openbaar register of document gevonden waarin dit label "
                   "narekenbaar staat; Sony publiceert dit niet vrij. Niet opnemen "
                   "zonder bron."),
    },
    {
        "onderwerp": "H.265/HEVC als losse MXF-beeld-UL",
        "waarom": ("Er is geen eenduidige, geverifieerde beeld-UL voor HEVC-in-MXF die "
                   "ik kan narekenen; de mapping verschilt per leverancier. Een .mxf "
                   "met HEVC levert hier dus 'onbekend' met de gevonden hex op."),
    },
    {
        "onderwerp": "De status- en soortvarianten van het partitielabel",
        "waarom": ("Alleen de vier header-, vier body- en twee footer-varianten uit EBU "
                   "QC 0063W zijn nagerekend; andere combinaties melden we als '?' in "
                   "plaats van ze te gokken."),
    },
)


# ---------------------------------------------------------------------------
# De opties van dit hoofdstuk
# ---------------------------------------------------------------------------

#: (nummer, titel, functienaam). De functie is degene die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (28, "UL van het beeldspoor uit de .mxf-kop lezen (X-OCN en verwante codecs)",
     "lees_mxf_codec"),
    (28, "OP1a of OP-Atom bepalen (van belang voor de montage)",
     "bepaal_operationeel_patroon"),
    (29, "XAVC uit de Sony-kaartstructuur halen (geen codec-bewijs)",
     "xavc_uit_structuur"),
)


# ---------------------------------------------------------------------------
# Hulpfuncties: bytes lezen en UL's herkennen
# ---------------------------------------------------------------------------

def _lees_kop(pad: str | Path, lengte: int = KOP_LENGTE) -> bytes:
    """Lees het eerste stuk van een bestand; een onleesbaar bestand geeft leeg terug."""
    try:
        with Path(pad).open("rb") as bestand:
            return bestand.read(lengte)
    except OSError:
        return b""


def _hex(ruw: bytes) -> str:
    """De bytes als leesbare hex, zodat een mens het label kan opzoeken."""
    return " ".join(f"{b:02X}" for b in ruw)


def _ul_begint(b: bytes) -> bool:
    return b[0:4] == UL_BEGIN


def _is_partitielabel(b: bytes) -> bool:
    """Hoort dit bij een partitielabel (header/body/footer)?"""
    return (b[0:4] == UL_BEGIN and b[4] == 0x02 and b[8:12] == bytes.fromhex("0d010201")
            and b[12] == 0x01 and b[13] in PARTITIE_SOORT)


def _is_beeld_ul(b: bytes) -> bool:
    """Lijkt dit op een beeld-UL (parametric / picture essence / picture coding)?"""
    return (b[0:4] == UL_BEGIN and b[4] == 0x04 and b[5] == 0x01
            and b[8] == 0x04 and b[9] == 0x01 and b[10] == 0x02)


def _is_xocn_ul(b: bytes) -> bool:
    """Heeft dit de nagerekende Sony X-OCN-kern?"""
    return b[0:4] == UL_BEGIN and b[8:14] == XOCN_KERN


def _ul_op(kop: bytes) -> "list[tuple[int, bytes]]":
    """Alle 16-byte UL's in de kop, met hun positie. Gebruikt ``bytes.find``."""
    uit: list[tuple[int, bytes]] = []
    start = 0
    while True:
        i = kop.find(UL_BEGIN, start)
        if i < 0 or i + 16 > len(kop):
            break
        uit.append((i, kop[i:i + 16]))
        start = i + 1
    return uit


# ---------------------------------------------------------------------------
# 28: de kop lezen — partitielabel, operationeel patroon en beeld-UL
# ---------------------------------------------------------------------------

def vind_partitielabel(kop: bytes) -> dict:
    """Zoek het partitielabel in de kop; de header-partitie hoort vooraan te staan.

    Geeft ``soort`` (header/body/footer) en ``status`` (open/gesloten, compleet/
    onvolledig) terug — dat zijn de bytes 14 en 15 van het partitielabel.
    """
    for i, b in _ul_op(kop):
        if _is_partitielabel(b):
            return {"gevonden": True, "positie": i, "label": _hex(b),
                    "soort": PARTITIE_SOORT.get(b[13], "?"),
                    "status": PARTITIE_STATUS.get(b[14], f"onbekend ({b[14]:02X})")}
    return {"gevonden": False, "positie": -1, "label": "", "soort": "", "status": ""}


def vind_operationeel_patroon(kop: bytes) -> dict:
    """Zoek het operationeel patroon (OP1a of OP-Atom) in de kopmetadata."""
    for i, b in _ul_op(kop):
        if b[0:13] == OP1A_PREFIX:
            return {"gevonden": True, "positie": i, "patroon": "OP1a", "label": _hex(b)}
        if b[0:13] == OP_ATOM_PREFIX:
            return {"gevonden": True, "positie": i, "patroon": "OP-Atom", "label": _hex(b)}
    return {"gevonden": False, "positie": -1, "patroon": "onbekend", "label": ""}


def vind_beeld_ul(kop: bytes) -> list[dict]:
    """Alle UL's in de kop die op een beeld-UL lijken, in volgorde van voorkomen.

    De eerste is de UL van de eerste beeldtrack. Het label wordt als hex meegenomen
    zodat een onbekende UL opzoekbaar blijft.
    """
    uit: list[dict] = []
    gezien: set[str] = set()
    for i, b in _ul_op(kop):
        soort = "xocn" if _is_xocn_ul(b) else ("beeld" if _is_beeld_ul(b) else "")
        if not soort:
            continue
        sleutel = b.hex()
        if sleutel in gezien:
            continue
        gezien.add(sleutel)
        uit.append({"positie": i, "soort": soort, "label": b.hex(), "hex": _hex(b)})
    return uit


def _zoek_label(ruw: bytes, soort: str) -> "dict | None":
    """Zoek deze UL in de tabel; de langste (meest specifieke) match wint."""
    if soort == "xocn":
        return {"naam": XOCN_NAAM, "bron": XOCN_BRON, "noot": XOCN_NOOT,
                "zekerheid": "zeker (op de nagerekende kern)"}
    hex_waarde = ruw.hex()
    treffers = [lbl for lbl in BEELD_LABELS
                if hex_waarde[: lbl["lengte"] * 2] == lbl["ul"]]
    if not treffers:
        return None
    return max(treffers, key=lambda lbl: lbl["lengte"])


def lees_mxf_codec(pad: str | Path) -> dict:
    """28 — Welk formaat staat er in de kop van dit .mxf-bestand?

    Leest het partitielabel, het operationeel patroon en de beeld-UL, en vergelijkt de
    gevonden UL met ``BEELD_LABELS``. Een leeg, afgekapt of niet-MXF-bestand geeft een
    ``Mxffout`` met een duidelijke melding — geen crash. Staat de UL niet in de tabel,
    dan meldt de uitkomst ``onbekend`` met het gevonden label in hex erbij, zodat een
    mens het kan opzoeken; er wordt nooit geraden.
    """
    bestand = Path(pad)
    kop = _lees_kop(bestand)
    if len(kop) < 16 or kop[0:4] != UL_BEGIN:
        raise Mxffout(
            f"{bestand.name or str(bestand)}: leeg, afgekapt of geen MXF — de kop "
            "begint niet met 06 0E 2B 34 en is niet te lezen.")
    partitie = vind_partitielabel(kop)
    if not partitie["gevonden"]:
        raise Mxffout(
            f"{bestand.name or str(bestand)}: geen partitielabel in de kop gevonden; "
            "dit is geen leesbare MXF-kop.")
    op = vind_operationeel_patroon(kop)
    kandidaten = vind_beeld_ul(kop)
    bewijs = [f"kop begint met {_hex(UL_BEGIN)} (SMPTE Universal Label)",
              f"partitielabel: {partitie['soort']} — {partitie['status']}"]
    if op["gevonden"]:
        bewijs.append(f"operationeel patroon: {op['patroon']}")
    if not kandidaten:
        return {
            "bestand": bestand.name, "formaat": "", "zekerheid": "onbekend",
            "patroon": op["patroon"], "label_gevonden": "", "bewijs": bewijs,
            "bijzonderheid": "De kop bevat geen UL die op een beeldspoor lijkt.",
            "bron": "", "functie": "lees_mxf_codec",
        }
    eerste = kandidaten[0]
    treffer = _zoek_label(bytes.fromhex(eerste["label"]), eerste["soort"])
    if treffer is None:
        bewijs.append(f"beeld-UL {eerste['hex']} staat niet in de tabel")
        return {
            "bestand": bestand.name, "formaat": "", "zekerheid": "onbekend",
            "patroon": op["patroon"], "label_gevonden": eerste["hex"], "bewijs": bewijs,
            "bijzonderheid": ("Label onbekend; zoek de hex op in een SMPTE-register "
                              "voordat je iets weglaat of omzet."),
            "bron": "", "functie": "lees_mxf_codec",
        }
    bewijs.append(f"beeld-UL {eerste['hex']}")
    if len(kandidaten) > 1:
        bewijs.append(f"nog {len(kandidaten) - 1} beeld-UL(s) in de kop gevonden")
    return {
        "bestand": bestand.name,
        "formaat": treffer["naam"],
        "zekerheid": treffer.get("zekerheid", "zeker"),
        "patroon": op["patroon"],
        "label_gevonden": eerste["hex"],
        "bewijs": bewijs,
        "bijzonderheid": treffer.get("noot", ""),
        "bron": treffer["bron"],
        "functie": "lees_mxf_codec",
    }


# ---------------------------------------------------------------------------
# 28 (acces): OP1a of OP-Atom — van belang voor de montage
# ---------------------------------------------------------------------------

def bepaal_operationeel_patroon(pad: str | Path) -> dict:
    """28 — Is dit .mxf-bestand OP1a of OP-Atom?

    OP1a is één zelfstandige clip in één bestand. OP-Atom is één opname die in stukken
    is geknipt: beeld, geluid en data staan in aparte .mxf-bestanden met dezelfde stam,
    vaak in verschillende mappen. Voor de montage maakt dat uit — je mag zo'n bestand
    nooit los kopiëren. Een leeg/afgekapt bestand geeft een ``Mxffout``.
    """
    bestand = Path(pad)
    kop = _lees_kop(bestand)
    if len(kop) < 16 or kop[0:4] != UL_BEGIN:
        raise Mxffout(
            f"{bestand.name or str(bestand)}: leeg, afgekapt of geen MXF — het "
            "operationeel patroon is niet te lezen.")
    op = vind_operationeel_patroon(kop)
    if not op["gevonden"]:
        return {"bestand": bestand.name, "patroon": "onbekend", "label": "", "bron": "",
                "tekst": ("Geen operationeel patroon in de kop gevonden; OP1a of OP-Atom "
                          "is niet vast te stellen."),
                "functie": "bepaal_operationeel_patroon"}
    if op["patroon"] == "OP1a":
        tekst = ("OP1a: één zelfstandige clip in dit ene bestand; dit bestand is de "
                 "hele opname.")
    else:
        tekst = ("OP-Atom: dit is één stuk van een opname. De .mxf-bestanden met "
                 "dezelfde stam (beeld, geluid, data) horen bij elkaar — ook als ze in "
                 "verschillende mappen staan. Kopieer dit bestand nooit los.")
    return {
        "bestand": bestand.name, "patroon": op["patroon"], "label": op["label"],
        "bron": ("FFmpeg libavformat/mxf.c en de OP1a/OPAtom-UL's uit de FFmpeg-tickets "
                 "(060e2b34.04010101... en 060e2b34.04010102...100x0000)"),
        "tekst": tekst, "functie": "bepaal_operationeel_patroon",
    }


def op_atom_stamgroep(paden: list[str | Path]) -> dict:
    """Groepeer .mxf-bestanden op stam; bestanden met dezelfde stam horen bij elkaar.

    Meerdere .mxf met dezelfde bestandsnaam in verschillende mappen zijn één
    OP-Atom-opname (beeld, geluid, data) en mogen niet gesplitst worden.
    """
    per_stam: dict[str, list[dict]] = {}
    for pad in paden:
        pad = Path(pad)
        try:
            patroon = bepaal_operationeel_patroon(pad)["patroon"]
        except Mxffout:
            patroon = "onleesbaar"
        per_stam.setdefault(pad.stem.casefold(), []).append(
            {"pad": str(pad), "patroon": patroon})
    groepen = {stam: leden for stam, leden in sorted(per_stam.items()) if len(leden) > 1}
    return {
        "per_stam": per_stam,
        "stamgroepen": groepen,
        "tekst": ("Meerdere bestanden met dezelfde stam horen bij elkaar (OP-Atom); "
                  "kopieer ze nooit los." if groepen else
                  "Geen .mxf-bestanden met dezelfde stam gevonden."),
        "functie": "op_atom_stamgroep",
    }


# ---------------------------------------------------------------------------
# 29: XAVC uit de kaartstructuur — géén codec-bewijs
# ---------------------------------------------------------------------------

def _beeld_bewijs_in(bestand: Path) -> str:
    """Kijk of dit .mp4/.mxf-bestand een AVC- of HEVC-sample-entry/UL heeft."""
    ext = bestand.suffix.lower()
    if ext in (".mp4", ".m4v", ".mov"):
        kop = _lees_kop(bestand, 65536)
        if any(s in kop for s in AVC_SAMPLE_ENTRIES):
            return "AVC-sample-entry (avc1/avc3) in de .mp4-kop"
        if any(s in kop for s in HEVC_SAMPLE_ENTRIES):
            return "HEVC-sample-entry (hvc1/hev1) in de .mp4-kop"
        return ""
    if ext == ".mxf":
        kop = _lees_kop(bestand)
        for _, b in _ul_op(kop):
            # Een AVC-beeld-UL: het AVC-familie-vak (byte 14) is 0x31 of 0x32.
            if _is_beeld_ul(b) and b[13] in (0x31, 0x32):
                return f"AVC-beeld-UL {_hex(b)} in de .mxf-kop"
        return ""
    return ""


def xavc_uit_structuur(bron: str | Path) -> dict:
    """29 — Is dit XAVC? Alleen te zeggen uit de Sony-kaartstructuur, niet uit de codec.

    XAVC gebruikt voor zijn beeld dezelfde AVC-profiel-UL als gewone H.264/AVC-Intra
    van andere merken; op de codec-UL alleen is XAVC dus *niet* te onderscheiden van
    gewone H.264 of H.265. Wat wél kan: de Sony-kaartstructuur (``XDROOT`` of
    ``M4ROOT``) samen met een AVC- of HEVC-sample-entry in de bestanden eronder. Deze
    functie zegt met zoveel woorden dat de uitkomst op de structuur berust en niet op
    de codec. Is er geen Sony-kaartstructuur, dan is de eerlijke uitkomst
    ``container, geen codec-bewijs``.
    """
    pad = Path(bron).expanduser()
    basis = pad if pad.is_dir() else pad.parent
    mappen: list[Path] = []
    if basis.is_dir():
        for deel in sorted(basis.rglob("*")):
            if deel.is_dir() and deel.name.casefold() in XAVC_MAPPEN:
                mappen.append(deel)
    if not mappen:
        return {
            "structuur": False, "naam": "", "zekerheid": "onbekend",
            "codec_bewijs": "", "bewijs": ["geen XDROOT- of M4ROOT-map gevonden"],
            "tekst": "container, geen codec-bewijs",
            "bijzonderheid": ("Zonder de Sony-kaartstructuur is XAVC niet van gewone "
                              "H.264 of H.265 te onderscheiden."),
            "bron": XAVC_BRON, "functie": "xavc_uit_structuur",
        }
    bewijs = [f"kaartmap '{m.name}' gevonden" for m in mappen[:3]]
    codec_bewijs = ""
    gekeken = 0
    for m in mappen:
        for bestand in sorted(m.rglob("*")):
            if not bestand.is_file():
                continue
            if bestand.suffix.lower() not in (".mp4", ".m4v", ".mov", ".mxf"):
                continue
            gekeken += 1
            if gekeken > XAVC_MAX_BESTANDEN:
                break
            codec_bewijs = _beeld_bewijs_in(bestand)
            if codec_bewijs:
                bewijs.append(f"{bestand.name}: {codec_bewijs}")
                break
        if codec_bewijs:
            break
    if codec_bewijs:
        tekst = ("Sony XAVC op grond van de kaartstructuur (XDROOT/M4ROOT) samen met "
                 "een AVC-/HEVC-sample-entry. Let op: dit berust op de structuur en "
                 "niet op de codec — XAVC is op de codec-UL niet van gewone H.264 of "
                 "H.265 te onderscheiden, en hier wordt geen merkteken verzonnen.")
    else:
        tekst = ("Sony-kaartstructuur (XDROOT/M4ROOT) gevonden, maar nog geen AVC- of "
                 "HEVC-sample-entry; dat is geen codec-bewijs.")
        bewijs.append("geen AVC-/HEVC-sample-entry in de bekeken bestanden")
    return {
        "structuur": True,
        "naam": "Sony XAVC (op de kaartstructuur, niet op de codec)",
        "zekerheid": "mapstructuur",
        "codec_bewijs": codec_bewijs,
        "bewijs": bewijs,
        "tekst": tekst,
        "bijzonderheid": ("XAVC-I is intra-frame, XAVC-L en XAVC S zijn long-GOP; een "
                          "long-GOP-bestand is niet in stukken te knippen."),
        "bron": XAVC_BRON, "functie": "xavc_uit_structuur",
    }


# ---------------------------------------------------------------------------
# Weergave op de opdrachtregel
# ---------------------------------------------------------------------------

def beschrijf() -> str:
    """Een leesbare tabel met de opties en de nagerekende labels."""
    regels = ["Sony-codecs in een MXF-kop (500-boek 28-29)", "",
              f"{'NR':>3}  {'FUNCTIE':<28} TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {functie:<28} {titel}")
    regels += ["", f"Nagerekende beeld-UL's ({len(BEELD_LABELS)}):"]
    for lbl in BEELD_LABELS:
        regels.append(f"  {lbl['ul']:<32} {lbl['naam']}")
    regels.append(f"  {'0E0604010206 (kern)':<32} {XOCN_NAAM}")
    regels += ["", "Nog na te gaan (staat niet in de tabel; nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)
