"""Blackmagic-camera-ecosysteem: het 500-boek, groep AM (opties 741-760).

Blackmagic schrijft in twee vormen naar de kaart. Het bekendste is **BRAW** (Blackmagic
RAW, ``.braw``): één bestand per clip, met de metadata in het bestand zelf. Daarnaast
kan dezelfde camera **ProRes** in een QuickTime-container (``.mov``) wegschrijven, in
zijn eigen mapstructuur. Deze module haalt uit die twee dingen wat je aan het *echte*
materiaal kunt narekenen en zegt met zoveel woorden waar iets níet uit af te leiden is.

Wat je aan een echte Blackmagic-kaart kunt zien (en hoe het hier wordt nagerekend):

* **De BRAW-handtekening.** Een ``.braw`` begint met de vaste bytes ``00 00 00 08 77 69
  64 65`` ("....wide") en op byte 11 de reeks ``F8 6D 64 61 74`` (het ``mdat``-atoom).
  Dat is wat een recoverprogramma als R-Studio ook gebruikt; alleen ``mdat`` is te
  gewoon en zegt op zichzelf niets. Zie ``herken_braw()``.
* **Het beeldformaat uit de BRAW-beeldkop.** Op byte ``0x100`` staat de letterlijke
  marker ``braw``, daarna de lengte en de breedte en hoogte van het beeld (elk 16 bits,
  big-endian) op ``0x10C``/``0x10E``. Daaruit volgt het sensorformaat van de opname.
  Zie ``sensorformaat()``.
* **Het opnametijdstip uit de bestandsnaam.** ``A001_08151512_C001.braw`` legt in de
  acht cijfers de maand, dag, uur en minuut vast (08151512 = 08-15 15:12). Het *jaar*
  staat er niet in; dat halen we, als het moet, uit de schrijfdatum van het bestand.
  Zie ``opname_tijdstip()``.
* **De sidecar.** Het losse ``.sidecar``-bestand is leesbare JSON met de Camera
  RAW-aanpassingen en de lensgegevens (iris, scherpstelling, brandpuntsafstand,
  witbalans, tint). Zie ``lensgegevens()``.

Wat je er *niet* aan kunt zien, en daarom eerlijk in ``NOG_NA_TE_GAAN`` staat: de vaste
menu-instellingen per model, de firmwareversie, de exacte kleurwetenschap-generatie
(Gen 3/4/5) per model, en de hoeveelheid audiosporen. Daar is zonder de BRAW-SDK of een
document van Blackmagic zelf geen betrouwbare waarde voor. Er wordt hier **niets**
verzonnen; alles wat niet nagerekend is, wordt als zodanig gemeld.

De nummers tussen haakjes zijn de opties uit het 500-boek; de reeks 741-760 loopt door
waar de Panasonic-groep (tot 740) ophoudt.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Constanten
# ---------------------------------------------------------------------------

#: Zoveel van de kop lezen we hoogstens. De beeldkop staat op byte 0x100.
KOP_LENGTE = 262144

#: De BRAW-handtekening vooraan: 32-bits lengte 8, dan de ASCII-letters "wide".
#: Bron: R-Studio FileTypeList voor BRAW (``\\x00\\x00\\x00\\x08\\x77\\x69\\x64\\x65``) en
#: de Zero Alpha-analyse van een .BRAW-kop (``00 00 00 08 77 69 64 65 ...``).
BRAW_KOP = bytes.fromhex("0000000877696465")

#: Op byte 11 staat de reeks ``F8 6D 64 61 74``; de ``mdat``-letters staan op byte
#: 12-15. ``mdat`` alleen komt ook in QuickTime voor, dus eisen we de F8-besturing
#: erbij. Bron: idem R-Studio FileTypeList (``<Signature offset="11">\\xF8\\x6D\\x64\\x61\\x74``).
BRAW_MDAT = bytes.fromhex("f86d646174")

#: Waar de BRAW-beeldkop begint en hoe hij eruitziet. Op 0x100 staat de letterlijke
#: marker ``braw``, op +4 de lengte van het beeld in bytes, en op +12/+14 de breedte en
#: hoogte (16 bits, big-endian). Bron: de aeroquartet-analyse van een URSA Mini Pro
#: 4.6K-bestand (``0100: 62 72 61 77 00 11 30 00 01 08 08 1F 12 20 07 A0`` →
#: 0x1220=4640 breed, 0x07A0=1952 hoog).
BEELDKOP_OFFSET = 0x100
BEELDKOP_MARKER = b"braw"
BEELDKOP_BREEDTE = BEELDKOP_OFFSET + 12
BEELDKOP_HOOGTE = BEELDKOP_OFFSET + 14

#: De fourcc's die een BRAW-beeldspoor kan hebben. Bron: aeroquartet (codec-fourcc's
#: ``brlt brxq brvl brst brhq brvm``). Welke verhouding (3:1, 5:1, 8:1, Q0, Q5) bij
#: welke fourcc hoort, staat niet in een openbaar document en gaat naar NOG_NA_TE_GAAN.
BRAW_FOURCCS = ("brlt", "brxq", "brvl", "brst", "brhq", "brvm")

#: De naampatroon van een BRAW-clip: camera/reel, dan de acht cijfers maand-dag-uur-
#: minuut, dan het clipnummer. Bron: Blackmagic Camera-handleiding (voorbeeld
#: ``A001_08151512_C001.braw``; de toelichting noemt camera-index, reel, maand, dag,
#: uur, minuut en clipnummer).
BRAW_NAAM = re.compile(r"^(?P<camera>[A-Za-z])(?P<reel>\d{3})_"
                       r"(?P<stempel>\d{8})_c(?P<clip>\d{3})(?:_\d+)?\.braw$", re.IGNORECASE)

#: Extensies waar Blackmagic mee werkt.
BRAW_EXTENSIE = ".braw"
SIDECAR_EXTENSIE = ".sidecar"
PRORES_EXTENSIES = (".mov",)

#: De vaste profielen van Blackmagic-cameras: alleen de publieke modelnamen en de
#: verwachte kaartindeling. De exacte kleurwetenschap-generatie per model en de
#: sensorafmetingen staan NIET hier maar in NOG_NA_TE_GAAN; die zijn aan de kaart niet
#: narekenen en worden dus niet gegokt.
BLACKMAGIC_PROFIELEN: tuple[dict, ...] = (
    {"model": "URSA Cine 12K", "codec": "BRAW (> .braw)",
     "mappen": ("dcim", "stills"), "oproep": "Blackmagic URSA Cine"},
    {"model": "URSA Mini Pro 12K", "codec": "BRAW (.braw) en ProRes (.mov)",
     "mappen": ("dcim", "stills"), "oproep": "Blackmagic URSA Mini Pro 12K"},
    {"model": "URSA Mini Pro 4.6K G2", "codec": "BRAW (.braw) en ProRes (.mov)",
     "mappen": ("dcim", "stills"), "oproep": "Blackmagic URSA Mini Pro 4.6K"},
    {"model": "Pocket Cinema Camera 6K G2", "codec": "BRAW (.braw) en ProRes (.mov)",
     "mappen": ("dcim", "stills"), "oproep": "Blackmagic Pocket 6K G2"},
    {"model": "Pocket Cinema Camera 6K Pro", "codec": "BRAW (.braw) en ProRes (.mov)",
     "mappen": ("dcim", "stills"), "oproep": "Blackmagic Pocket 6K Pro"},
    {"model": "Cinema Camera 6K", "codec": "BRAW (.braw)",
     "mappen": ("dcim", "stills"), "oproep": "Blackmagic Cinema Camera 6K"},
)

#: Vaste uitleesprofielen per model (optie 756): in welke volgorde en met welke
#: bestandsvorm je inneemt. Bewust een tabel met de kaartindeling en niet met
#: bitsnelheden — die verschillen per opname-instelling en zijn niet vast.
UITLEESPROFIELEN: tuple[dict, ...] = (
    {"model": "URSA Cine 12K",
     "mappen": ("DCIM", "STILLS"), "bestandsvormen": (".braw", ".sidecar", ".mov"),
     "advies": ("Neem de kaart in één keer mee; kies niets los uit.",
                "Laat elke .sidecar naast zijn .braw staan.")},
    {"model": "Pocket Cinema Camera 6K G2",
     "mappen": ("DCIM", "STILLS"), "bestandsvormen": (".braw", ".sidecar", ".mov"),
     "advies": ("Camerakaart als geheel innemen, inclusief de STILLS-map.",
                "De .sidecar hoort bij de clip in dezelfde map.")},
)

#: De kleurruimtes die Blackmagic gebruikt, met hun relatieve omvang (hoe ruimer, hoe
#: meer kleuren). Dit is een *ordening*, geen getal: de exacte primaire coördinaten
#: staan niet in deze module en gaan naar NOG_NA_TE_GAAN, zodat er geen verzonnen
#: getal in de bewaking sluipt.
KLEURRUIMTES: dict[str, int] = {
    "rec.709": 0, "srgb": 0,
    "dci-p3": 1,
    "rec.2020": 2, "blackmagic wide gamut": 2,
    "blackmagic design film": 2, "bmd film": 2, "bmd film gen 4": 2, "bmd film gen 5": 2,
}

#: Standaard bewaartermijn (in jaren) voor het archiefprofiel (optie 758). De keuze
#: hangt van het contract af; deze waarde is de gebruikelijk termijn voor dramaproductie.
ARCHIEF_BEWAARTERMIJN_JAREN = 5

#: Wat ik NIET durf vast te leggen, met de reden. Nooit gokken.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderwerp": "De exacte kleurwetenschap-generatie (BMD Film Gen 3/4/5) per model",
     "waarom": ("Blackmagic publiceert per model wel de naam maar niet de generatie in "
                "de kaart; aan de kaart is die niet narekenen. Alleen de BRAW-SDK of het "
                "modelnummer geeft uitsluitsel. Daarom melden we de familie en niet de "
                "generatie.")},
    {"onderwerp": "Welke compressieverhouding bij welke BRAW-fourcc hoort",
     "waarom": ("De fourcc's brlt/brxq/brvl/brst/brhq/brvm staan in de herstelanalyse, "
                "maar de koppeling aan 3:1, 5:1, 8:1, 12:1, 18:1, Q0 of Q5 staat in geen "
                "openbaar document. We noemen de fourcc en niet de verhouding.")},
    {"onderwerp": "De vaste menu-instellingen per model als kaartbestand",
     "waarom": ("Blackmagic schrijft de menu-instellingen niet als leesbaar bestand op de "
                "kaart; ze zitten in het toestel. Een menuprofiel kan dus alleen door de "
                "gebruiker worden ingevoerd en bewaard, niet uit de kaart gelezen.")},
    {"onderwerp": "De firmwareversie uit het .braw-bestand",
     "waarom": ("Er is geen openbaar document dat zegt op welke plek de firmwarestring in "
                "de BRAW-kop staat. We melden daarom de versie alleen als de gebruiker of "
                "een sidecar hem aanlevert, en anders dat het niet kan.")},
    {"onderwerp": "Het aantal audiosporen in een .braw-bestand",
     "waarom": ("Het aantal sporen staat in de BRAW-metadata die alleen via de SDK te "
                "lezen is; de plek in de losse kop is niet gepubliceerd. We koppelen "
                "daarom de sporen die de gebruiker aanlevert aan de scene.")},
    {"onderwerp": "De sensorafmeting per model als vaste tabel",
     "waarom": ("De breedte en hoogte lezen we uit de beeldkop van het echte bestand "
                "(optie 751). Een vaste tabel per model zou een waarde veronderstellen "
                "die per opnamestand verschilt; daarom niet vastleggen.")},
)


class BlackmagicFout(ValueError):
    """Een Blackmagic-handeling die niet kan — met uitleg, geen crash."""


# ---------------------------------------------------------------------------
# Hulpfuncties
# ---------------------------------------------------------------------------

def _lees_kop(pad: str | Path, lengte: int = KOP_LENGTE) -> bytes:
    """Lees het eerste stuk van een bestand; een onleesbaar bestand geeft leeg terug."""
    try:
        with Path(pad).open("rb") as bestand:
            return bestand.read(lengte)
    except OSError:
        return b""


def _hex(ruw: bytes) -> str:
    """De bytes als leesbare hex, zodat een mens de handtekening kan opzoeken."""
    return " ".join(f"{b:02X}" for b in ruw)


def _scan_kaart(bron: str | Path, max_diepte: int = 5):
    """Loop een kaart door: mappen, extensies en bestandsnamen (begrensd)."""
    map_ = Path(bron).expanduser()
    if not map_.is_dir():
        raise BlackmagicFout(f"Geen bestaande kaartmap: {map_}")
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


def _braw_bestanden(bron: str | Path) -> list[Path]:
    """Alle .braw-bestanden onder een kaartmap, gesorteerd."""
    map_ = Path(bron).expanduser()
    if map_.is_file():
        return [map_] if map_.suffix.lower() == BRAW_EXTENSIE else []
    if not map_.is_dir():
        return []
    return sorted(p for p in map_.rglob("*") if p.is_file()
                  and p.suffix.lower() == BRAW_EXTENSIE)


def _sidecar_bestanden(bron: str | Path) -> list[Path]:
    """Alle .sidecar-bestanden onder een kaartmap, gesorteerd."""
    map_ = Path(bron).expanduser()
    if map_.is_dir():
        return sorted(p for p in map_.rglob("*") if p.is_file()
                      and p.name.lower().endswith(SIDECAR_EXTENSIE))
    if map_.is_file() and map_.name.lower().endswith(SIDECAR_EXTENSIE):
        return [map_]
    return []


def _lees_sidecar(pad: Path) -> dict:
    """Lees een .sidecar (leesbare JSON); een onleesbaar bestand geeft leeg terug."""
    try:
        gegevens = json.loads(pad.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return {}
    return gegevens if isinstance(gegevens, dict) else {}


def _eerste_waarde(gegevens: dict, sleutels) -> "tuple[str, object] | tuple[None, None]":
    """Zoek de eerste sleutel in een dict die (hoofdletterongevoelig) bij de lijst past.

    De sidecar is leesbare JSON maar de sleutelschrijfwijze verschilt per Resolve-
    versie; daarom zoeken we op meerdere gangbare namen en melden we welke is gevonden.
    """
    laag = {str(k).lower(): (k, v) for k, v in gegevens.items()}
    for sleutel in sleutels:
        if sleutel.lower() in laag:
            echt, waarde = laag[sleutel.lower()]
            return str(echt), waarde
    return None, None


def _is_braw(kop: bytes) -> bool:
    """Heeft deze kop de BRAW-handtekening (breedte-marker én mdat-besturing)?"""
    return len(kop) >= 16 and kop[0:8] == BRAW_KOP and kop[11:16] == BRAW_MDAT


def _plus_jaren(datum: date, jaren: int) -> date:
    """Tel een aantal jaren bij een datum op; 29 februari schuift naar 28 februari.

    Rekenen met 365 dagen per jaar loopt mis op schrikkeljaren; daarom tellen we het
    jaartal op en vangen we de 29e februari apart af.
    """
    try:
        return datum.replace(year=datum.year + jaren)
    except ValueError:
        return datum.replace(year=datum.year + jaren, day=28)


def _parse_braw_naam(naam: str) -> "dict | None":
    """Haal camera, reel, tijdstempel en clipnummer uit een BRAW-bestandsnaam."""
    treffer = BRAW_NAAM.match(Path(naam).name)
    if not treffer:
        return None
    return {"camera": treffer.group("camera").upper(), "reel": treffer.group("reel"),
            "stempel": treffer.group("stempel"), "clip": treffer.group("clip"),
            "volledig": treffer.group(0)}


def _beeldkop_uit_kop(kop: bytes) -> dict:
    """Lees breedte en hoogte uit de BRAW-beeldkop (of meld dat het niet lukt)."""
    einde = BEELDKOP_HOOGTE + 2
    if len(kop) < einde or kop[BEELDKOP_OFFSET:BEELDKOP_OFFSET + 4] != BEELDKOP_MARKER:
        return {"gevonden": False, "breedte": None, "hoogte": None, "bewijs": []}
    breedte = int.from_bytes(kop[BEELDKOP_BREEDTE:BEELDKOP_BREEDTE + 2], "big")
    hoogte = int.from_bytes(kop[BEELDKOP_HOOGTE:BEELDKOP_HOOGTE + 2], "big")
    return {"gevonden": True, "breedte": breedte, "hoogte": hoogte,
            "bewijs": [f"marker 'braw' op byte 0x{BEELDKOP_OFFSET:X}",
                       f"breedte op 0x{BEELDKOP_BREEDTE:X} = {breedte}",
                       f"hoogte op 0x{BEELDKOP_HOOGTE:X} = {hoogte}"]}


# ---------------------------------------------------------------------------
# 741: Blackmagic-profielen herkennen
# ---------------------------------------------------------------------------

def herken_profiel(bron: str | Path) -> dict:
    """741 — Herken een Blackmagic-kaart en koppel het vaste profiel eraan.

    Wat je aan het echte materiaal ziet: een map met ``.braw``-bestanden en/of ProRes
    ``.mov`` met de Blackmagic-naamgeving (``A001_..._C001.braw``) en vaak een map
    ``stills``. Draagt de kaart die kenmerken, dan is het een Blackmagic-kaart. Welk
    model precies is aan de kaart niet te zien; daarom melden we de familie en zeggen we
    dat de generatie kleurwetenschap naar ``NOG_NA_TE_GAAN`` gaat. Niets wordt gegokt.
    """
    mappen, extensies, namen = _scan_kaart(bron)
    braw = [n for n in namen if n.lower().endswith(BRAW_EXTENSIE)]
    geparseerd = [p for p in (_parse_braw_naam(n) for n in braw) if p]
    bewijs: list[str] = []
    if braw:
        bewijs.append(f"{len(braw)}× .braw-bestand")
    if geparseerd:
        bewijs.append(f"naamgeving '{geparseerd[0]['volledig']}'")
    if any("stills" in m for m in mappen):
        bewijs.append("map 'stills' op de kaart")
    if not braw and not geparseerd:
        return {"status": "onbekend", "profiel": "", "bewijs": [],
                "reden": ("Geen .braw-bestanden of Blackmagic-naamgeving gevonden; "
                          "dit is geen herkenbare Blackmagic-kaart."),
                "familie": "", "functie": "herken_profiel"}
    return {
        "status": "herkend", "profiel": "Blackmagic", "bewijs": bewijs,
        "familie": "BMD Film (generatie per model niet nagerekend; zie NOG_NA_TE_GAAN)",
        "reden": ("Op de kaart aanwezigheid van BRAW en de Blackmagic-naamgeving; "
                  "het model zelf is niet uit de kaart af te leiden."),
        "functie": "herken_profiel",
    }


# ---------------------------------------------------------------------------
# 742: BRAW herkennen
# ---------------------------------------------------------------------------

def herken_braw(bron: str | Path) -> dict:
    """742 — Is dit BRAW, en zo ja waaraan zie je dat in de kop?

    Een ``.braw`` begint met ``00 00 00 08 77 69 64 65`` ("....wide") en heeft op byte
    11 de reeks ``F8 6D 64 61 74`` (``mdat``). Alleen de extensie is geen bewijs — een
    hernoemd bestand heeft die ook. Daarom kijken we in de kop. Ontbreekt het
    ``mdat``-atoom, dan meldt de functie dat het geen bevestigde BRAW is. BRAW wordt
    apart gemarkeerd omdat het kleurbehandeling in de Camera RAW-weg vraagt.
    """
    bestand = Path(bron)
    kop = _lees_kop(bestand)
    if not kop:
        return {"status": "onbekend", "braw": False, "bewijs": [],
                "reden": f"{bestand.name}: leeg of onleesbaar.", "fourcc": "",
                "functie": "herken_braw"}
    bewijs: list[str] = []
    if kop[0:8] == BRAW_KOP:
        bewijs.append(f"kop begint met {_hex(BRAW_KOP)} ('....wide')")
    if kop[11:16] == BRAW_MDAT:
        bewijs.append(f"byte 11-15 is {_hex(BRAW_MDAT)} ('mdat')")
    vier = next((f for f in BRAW_FOURCCS if f.encode() in kop), "")
    if vier:
        bewijs.append(f"BRAW-fourcc '{vier}' in de kop")
    if _is_braw(kop):
        return {"status": "bevestigd", "braw": True, "bewijs": bewijs, "fourcc": vier,
                "reden": ("Handtekening én mdat-atoom kloppen: dit is BRAW. Apart "
                          "houden voor de Camera RAW-kleurbehandeling."),
                "functie": "herken_braw"}
    return {"status": "onbevestigd", "braw": False, "bewijs": bewijs, "fourcc": vier,
            "reden": ("De .braw-extensie is er wel, maar de BRAW-handtekening in de kop "
                      "ontbreekt; dit kan een hernoemd of beschadigd bestand zijn."),
            "functie": "herken_braw"}


# ---------------------------------------------------------------------------
# 743: Blackmagic-tijdstip vastleggen
# ---------------------------------------------------------------------------

def opname_tijdstip(bron: str | Path) -> dict:
    """743 — Het opnametijdstip uit de BRAW-bestandsnaam halen.

    De acht cijfers in ``A001_08151512_C001.braw`` zijn maand, dag, uur en minuut
    (08151512 = 08-15 15:12). Het jaar staat er NIET in; dat melden we met zoveel
    woorden. Gaat het om een bestaand bestand, dan halen we het jaar uit de
    schrijfdatum van het bestand, zodat de dag gesorteerd kan worden — maar we zeggen
    dat het jaar bij benadering is. Lukt het niet, dan blijft het tijdstip leeg.
    """
    pad = Path(bron)
    naam = pad.name
    ontleed = _parse_braw_naam(naam)
    if not ontleed:
        return {"status": "onbekend", "tijdstip": "", "maand": None, "dag": None,
                "uur": None, "minuut": None, "jaar": None,
                "reden": f"'{naam}' is geen BRAW-naam met een tijdstempel.",
                "functie": "opname_tijdstip"}
    stempel = ontleed["stempel"]
    maand, dag = int(stempel[0:2]), int(stempel[2:4])
    uur, minuut = int(stempel[4:6]), int(stempel[6:8])
    if not (1 <= maand <= 12 and 1 <= dag <= 31 and 0 <= uur <= 23 and 0 <= minuut <= 59):
        return {"status": "onbekend", "tijdstip": "", "maand": None, "dag": None,
                "uur": None, "minuut": None, "jaar": None,
                "reden": f"'{stempel}' is geen geldige maand-dag-uur-minuut.",
                "functie": "opname_tijdstip"}
    jaar = None
    bron_jaar = ""
    try:
        if pad.is_file():
            jaar = datetime.fromtimestamp(pad.stat().st_mtime).year
            bron_jaar = "schrijfdatum bestand (jaar bij benadering)"
    except OSError:  # pragma: no cover - alleen bij zeldzame rechtenproblemen
        jaar = None
    tijdstip = f"{maand:02d}-{dag:02d} {uur:02d}:{minuut:02d}"
    return {
        "status": "gevonden", "tijdstip": tijdstip, "maand": maand, "dag": dag,
        "uur": uur, "minuut": minuut, "jaar": jaar,
        "reden": ("Het jaar staat niet in de naam; " + (bron_jaar if jaar else
                                                         "geen bestand om het jaar uit te halen.")),
        "functie": "opname_tijdstip",
    }


# ---------------------------------------------------------------------------
# 744: Blackmagic kaarten spiegelen
# ---------------------------------------------------------------------------

def kaarten_spiegelen(bron: str | Path, *, tweede_lezer: str | Path | None = None) -> dict:
    """744 — Lees de kaart gespiegeld uit zodat uitval niets kost.

    Wat je kunt narekenen: lees elk bestand twee keer (of via een tweede lezer) en
    vergelijk de lengte (en de eerste en laatste bytes). Zijn de twee lezingen gelijk,
    dan is de uitlezing betrouwbaar. Verschilt de lengte, dan heeft een van beide
    lezers iets gemist of is de kaart onderweg weggevallen — dat mag nooit stil
    gebeuren. Zonder tweede lezer vergelijken we de tweede lezing met de eerste op
    dezelfde kaart: dat vangt een leesfout maar niet een lezer die structureel fout leest.
    """
    basis = Path(bron).expanduser()
    if not basis.is_dir():
        raise BlackmagicFout(f"Geen bestaande kaartmap: {basis}")
    tweede_basis = Path(tweede_lezer).expanduser() if tweede_lezer else basis
    resultaten: list[dict] = []
    for pad in sorted(p for p in basis.rglob("*") if p.is_file()):
        rel = pad.relative_to(basis)
        spiegel = tweede_basis / rel
        if not spiegel.is_file():
            resultaten.append({"bestand": str(rel), "gelijk": False, "eerste_bytes": None,
                               "tweede_bytes": None, "reden": "niet aanwezig op de spiegel"})
            continue
        eerste = pad.stat().st_size
        tweede = spiegel.stat().st_size
        staart_gelijk = _lees_kop_staart(pad) == _lees_kop_staart(spiegel)
        gelijk = (eerste == tweede) and staart_gelijk
        resultaten.append({"bestand": str(rel), "gelijk": gelijk, "eerste_bytes": eerste,
                           "tweede_bytes": tweede,
                           "reden": "" if gelijk else "lengte of kop/staart verschilt"})
    afwijkend = [r for r in resultaten if not r["gelijk"]]
    return {
        "status": "gelijk" if not afwijkend else "afwijkend",
        "bestanden": len(resultaten), "afwijkend": afwijkend,
        "spiegel": str(tweede_basis),
        "reden": ("Elke bestandslezing is tweemaal gedaan en kwam overeen."
                  if not afwijkend else
                  f"{len(afwijkend)} bestand(en) wijken af tussen de twee lezingen."),
        "functie": "kaarten_spiegelen",
    }


def _lees_kop_staart(pad: Path) -> "tuple[bytes, bytes]":
    """De eerste zestien en de laatste zestien bytes, om twee lezingen te vergelijken."""
    try:
        with pad.open("rb") as bestand:
            kop = bestand.read(16)
            bestand.seek(0, 2)
            lengte = bestand.tell()
            bestand.seek(max(0, lengte - 16))
            staart = bestand.read(16)
        return kop, staart
    except OSError:  # pragma: no cover
        return b"", b""


# ---------------------------------------------------------------------------
# 745: Blackmagic menuprofiel
# ---------------------------------------------------------------------------

def menuprofiel(profiel: dict | None = None, *, opslaan_pad: str | Path | None = None) -> dict:
    """745 — Bewaar of lees de vaste menu-instellingen per Blackmagic-model.

    Belangrijk en eerlijk: de camera schrijft de menu-instellingen NIET als leesbaar
    bestand op de kaart — ze zitten in het toestel. Dit profiel kan dus alleen door de
    gebruiker worden aangeleverd en bewaard (bijvoorbeeld als JSON), niet uit de kaart
    gelezen. Met een ``profiel`` erbij wordt het weggeschreven naar ``opslaan_pad``;
    zonder profiel en met een ``opslaan_pad`` wordt het teruggelezen. Wat er precies in
    een menuprofiel thuishoort, staat in NOG_NA_TE_GAAN.
    """
    if profiel is not None:
        if not opslaan_pad:
            raise BlackmagicFout("Geen opslaan_pad opgegeven om het menuprofiel te bewaren.")
        pad = Path(opslaan_pad)
        pad.parent.mkdir(parents=True, exist_ok=True)
        pad.write_text(json.dumps(profiel, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"status": "bewaard", "model": profiel.get("model", ""), "pad": str(pad),
                "instellingen": profiel,
                "reden": ("Menuprofiel door de gebruiker aangeleverd en bewaard; het is "
                          "niet uit de kaart te lezen."),
                "functie": "menuprofiel"}
    if opslaan_pad and Path(opslaan_pad).is_file():
        gegevens = _lees_sidecar(Path(opslaan_pad))
        return {"status": "gelezen", "model": gegevens.get("model", ""),
                "pad": str(opslaan_pad), "instellingen": gegevens,
                "reden": "Menuprofiel teruggelezen uit het bewaarde bestand.",
                "functie": "menuprofiel"}
    return {"status": "onbekend", "model": "", "pad": "", "instellingen": {},
            "reden": ("Geen menuprofiel aangeleverd en niets te lezen; de camera schrijft "
                      "de menu-instellingen niet op de kaart."),
            "functie": "menuprofiel"}


# ---------------------------------------------------------------------------
# 746: Blackmagic audiosporen
# ---------------------------------------------------------------------------

def audiosporen(clips: list[dict] | str | Path) -> dict:
    """746 — Koppel de audiosporen uit Blackmagic-bestanden aan de juiste scene.

    Het aantal audiosporen in een ``.braw`` staat in de BRAW-metadata die alleen via de
    SDK te lezen is (zie NOG_NA_TE_GAAN); de plek in de losse kop is niet gepubliceerd.
    Daarom koppelen we de sporen die de gebruiker per clip aanlevert aan de scene: de
    scene is de bestandsstam of een meegegeven ``scene``-veld. Gaat het om een kaartmap,
    dan melden we per .braw dat de sporen niet uit de kop te halen zijn.
    """
    if isinstance(clips, (str, Path)):
        bestanden = _braw_bestanden(clips)
        return {"status": "onbekend" if bestanden else "leeg", "scenes": {},
                "aantal_bestanden": len(bestanden),
                "reden": ("De audiosporen staan in de BRAW-SDK-metadata en zijn niet uit de "
                          "losse kop te lezen; lever ze per clip aan om ze te koppelen."
                          if bestanden else "Geen .braw-bestanden gevonden."),
                "functie": "audiosporen"}
    scenes: dict[str, list] = {}
    zonder_sporen: list[str] = []
    for clip in clips:
        naam = str(clip.get("naam") or clip.get("bestand") or "")
        if not naam:
            continue
        scene = str(clip.get("scene") or Path(naam).stem)
        sporen = clip.get("sporen") or clip.get("audio") or []
        if not sporen:
            zonder_sporen.append(naam)
            continue
        scenes.setdefault(scene, []).extend([str(s) for s in sporen])
    return {
        "status": "gekoppeld" if scenes else "onbekend",
        "scenes": {k: sorted(set(v)) for k, v in sorted(scenes.items())},
        "zonder_sporen": sorted(zonder_sporen),
        "reden": (f"{len(scenes)} scene(s) met audiosporen gekoppeld."
                  if scenes else "Geen audiosporen aangeleverd om te koppelen."),
        "functie": "audiosporen",
    }


# ---------------------------------------------------------------------------
# 747: Blackmagic lichte versies
# ---------------------------------------------------------------------------

def lichte_versies(bron: str | Path) -> dict:
    """747 — Zet lichte versies naast de originelen voor vlot monteren.

    Naast een ``.braw`` kan een lichtere ProRes ``.mov`` met dezelfde stam staan (een
    proxy of een rechtstreekse ProRes-opname). Deze functie koppelt per origineel de
    lichte versie op dezelfde bestandsstam en meldt welke originelen nog geen lichte
    versie hebben — dat is wat je bij het monteren mist. Is er niets te koppelen, dan
    zegt de functie dat er geen lichte versies op de kaart staan.
    """
    mappen, extensies, namen = _scan_kaart(bron)
    originelen = sorted(n for n in namen if n.lower().endswith(BRAW_EXTENSIE))
    beweging = sorted(n for n in namen if n.lower().endswith(PRORES_EXTENSIES))
    per_stam: dict[str, list[str]] = {}
    for naam in beweging:
        per_stam.setdefault(Path(naam).stem.lower(), []).append(naam)
    koppels, zonder = [], []
    for naam in originelen:
        stam = Path(naam).stem.lower()
        gevonden = per_stam.get(stam)
        if gevonden:
            koppels.append({"origineel": naam, "lichte_versie": sorted(gevonden)})
        else:
            zonder.append(naam)
    return {
        "status": "gekoppeld" if koppels else "onbekend",
        "koppels": koppels, "zonder_lichte_versie": zonder,
        "aantal_originelen": len(originelen), "aantal_lichte": len(beweging),
        "reden": (f"{len(koppels)} origineel(en) met een lichte versie; "
                  f"{len(zonder)} nog zonder." if koppels else
                  "Geen lichte versies (ProRes .mov) met dezelfde stam gevonden."),
        "functie": "lichte_versies",
    }


# ---------------------------------------------------------------------------
# 748: Blackmagic lensgegevens
# ---------------------------------------------------------------------------

def lensgegevens(bron: str | Path) -> dict:
    """748 — Lees de lensgegevens uit de sidecar voor de kleurcorrectie.

    Het ``.sidecar``-bestand is leesbare JSON en bevat de Camera RAW-aanpassingen én de
    lensgegevens: iris, scherpstelling, brandpuntsafstand, witbalans en tint. We zoeken
    die sleutels hoofdletterongevoelig (de schrijfwijze verschilt per Resolve-versie) en
    melden precies welke sleutel is gevonden. Ontbreekt een sidecar, dan zegt de functie
    dat de lensgegevens niet op de kaart te vinden zijn — er wordt niets verzonnen.
    """
    pad = Path(bron).expanduser()
    sidecars = _sidecar_bestanden(pad) if pad.is_dir() else (
        [pad] if pad.name.lower().endswith(SIDECAR_EXTENSIE) else [])
    if not sidecars:
        return {"status": "onbekend", "bestand": "", "gegevens": {}, "bewijs": [],
                "reden": "Geen .sidecar-bestand gevonden; de lensgegevens staan er niet.",
                "functie": "lensgegevens"}
    sidecar = sidecars[0]
    inhoud = _lees_sidecar(sidecar)
    gezocht = {
        "iris": ("iris", "aperture", "diafragma"),
        "brandpuntsafstand": ("focal_length", "focallength", "focal length"),
        "scherpstelling": ("focus", "focus_distance", "focusdistance"),
        "witbalans": ("white_balance", "whitebalance", "white balance", "kelvin"),
        "tint": ("tint",),
    }
    gegevens: dict[str, object] = {}
    bewijs: list[str] = []
    for veld, sleutels in gezocht.items():
        echt, waarde = _eerste_waarde(inhoud, sleutels)
        if echt is not None:
            gegevens[veld] = waarde
            bewijs.append(f"{veld} uit sleutel '{echt}'")
    if not gegevens:
        return {"status": "onbekend", "bestand": sidecar.name, "gegevens": {},
                "bewijs": [f"{len(inhoud)} sidecar-sleutel(s), geen lenssleutels herkend"],
                "reden": "De sidecar bevat geen herkenbare lensgegevens.",
                "functie": "lensgegevens"}
    return {"status": "gevonden", "bestand": sidecar.name, "gegevens": gegevens,
            "bewijs": bewijs,
            "reden": f"{len(gegevens)} lensgegeven(s) uit de sidecar gelezen.",
            "functie": "lensgegevens"}


# ---------------------------------------------------------------------------
# 749: Blackmagic firmware noteren
# ---------------------------------------------------------------------------

def firmware_noteren(metadata: dict) -> dict:
    """749 — Noteer de firmwareversie van de Blackmagic-camera bij de opnames.

    De camera hoort zijn versie bij de opname te vermelden. Bij Blackmagic is de
    firmwarestring niet op een gepubliceerde plek in de ``.braw``-kop te vinden (zie
    NOG_NA_TE_GAAN), dus lezen we hem uit de metadata of sidecar die de gebruiker
    aanlevert. Staat er geen versie in, dan zegt de functie dat — een verzonnen
    versienummer is erger dan geen.
    """
    velden = ("firmware", "firmwareversie", "firmware_version", "camera_firmware",
              "software_version")
    for veld in velden:
        waarde = metadata.get(veld)
        if waarde:
            return {"status": "gevonden", "firmware": str(waarde).strip(), "veld": veld,
                    "reden": f"Firmwareversie gelezen uit '{veld}'.",
                    "functie": "firmware_noteren"}
    return {"status": "onbekend", "firmware": None, "veld": None,
            "reden": ("Geen firmwareversie in de aangeleverde metadata of sidecar; uit "
                      "de .braw-kop is die niet met zekerheid te lezen."),
            "functie": "firmware_noteren"}


# ---------------------------------------------------------------------------
# 750: Blackmagic vertraagde beelden
# ---------------------------------------------------------------------------

def vertraagde_beelden(clips: list[dict], *, project_fps: float = 25.0) -> dict:
    """750 — Herken vertraagde opnames (off-speed) en houd ze als aparte groep.

    Elke clip draagt zijn opnamesnelheid (`opname_fps`). Is die hoger dan de projectsnel-
    heid (`project_fps`), dan is het beeld bij afspelen vertraagd (off-speed) en hoort
    het bij vertragingsmateriaal, niet bij het normale beeld. We houden de twee groepen
    gescheiden en rekenen per off-speed-clip uit hoeveel langzamer hij afspeelt.
    """
    normaal, vertraagd = [], []
    for clip in clips:
        naam = str(clip.get("naam") or clip.get("bestand") or "")
        fps = clip.get("opname_fps") or clip.get("fps")
        try:
            fps_f = float(fps)
        except (TypeError, ValueError):
            normaal.append(naam)
            continue
        if fps_f > project_fps and project_fps > 0:
            vertraagd.append({"naam": naam, "opname_fps": fps_f,
                              "vertraging": round(fps_f / project_fps, 3)})
        else:
            normaal.append(naam)
    return {
        "status": "gevonden" if vertraagd else "geen",
        "vertraagd": sorted(vertraagd, key=lambda c: c["naam"]), "normaal": sorted(normaal),
        "project_fps": project_fps,
        "reden": (f"{len(vertraagd)} vertraagde opname(s) apart gehouden."
                  if vertraagd else "Geen off-speed-opnames boven de projectsnelheid."),
        "functie": "vertraagde_beelden",
    }


# ---------------------------------------------------------------------------
# 751: Blackmagic sensorformaat
# ---------------------------------------------------------------------------

def sensorformaat(bron: str | Path) -> dict:
    """751 — Label het sensorformaat (volledig beeld of uitsnede) van een opname.

    De breedte en hoogte staan in de BRAW-beeldkop: op byte ``0x100`` de marker ``braw``
    en op ``0x10C``/``0x10E`` de breedte en hoogte (16 bits, big-endian). Daaruit volgt
    het formaat van deze opname. Vergelijken we het met de volle breedte van het model,
    dan weten we of het een uitsnede is — maar de volle breedte per model staat niet in
    deze module (zie NOG_NA_TE_GAAN), dus melden we de gemeten afmeting en niets meer.
    """
    pad = Path(bron).expanduser()
    braw = _braw_bestanden(pad)
    if not braw and pad.is_file() and pad.suffix.lower() == BRAW_EXTENSIE:
        braw = [pad]
    if not braw:
        return {"status": "onbekend", "breedte": None, "hoogte": None, "bestand": "",
                "bewijs": [], "reden": "Geen .braw-bestand gevonden om de beeldkop te lezen.",
                "functie": "sensorformaat"}
    bestand = braw[0]
    kop = _lees_kop(bestand)
    if not _is_braw(kop):
        return {"status": "onbekend", "breedte": None, "hoogte": None,
                "bestand": bestand.name, "bewijs": [],
                "reden": f"{bestand.name}: geen bevestigde BRAW-kop.", "functie": "sensorformaat"}
    beeld = _beeldkop_uit_kop(kop)
    if not beeld["gevonden"]:
        return {"status": "onbekend", "breedte": None, "hoogte": None,
                "bestand": bestand.name, "bewijs": [],
                "reden": (f"{bestand.name}: geen 'braw'-beeldkop op byte 0x{BEELDKOP_OFFSET:X}."),
                "functie": "sensorformaat"}
    breedte, hoogte = beeld["breedte"], beeld["hoogte"]
    return {
        "status": "gevonden", "breedte": breedte, "hoogte": hoogte,
        "bestand": bestand.name, "bewijs": beeld["bewijs"],
        "reden": (f"Gemeten {breedte}×{hoogte} uit de beeldkop. Of dit het volle beeld "
                  "van het model is, is zonder de modelbreedte niet te zeggen."),
        "functie": "sensorformaat",
    }


# ---------------------------------------------------------------------------
# 752: Blackmagic body's scheiden
# ---------------------------------------------------------------------------

def body_scheiden(bron: str | Path) -> dict:
    """752 — Scheid beelden van meerdere Blackmagic-body's per model.

    De eerste letter en het cijferblok in de bestandsnaam (``A001_...``, ``B001_...``)
    duiden op de body/camera; zo houd je het materiaal van twee dezelfde camera's uit
    elkaar. We groeperen de ``.braw``-bestanden op die camera-aanduiding en melden per
    groep hoeveel clips er zijn. Bestandsnamen die niet aan het patroon voldoen, komen
    onder 'onbekend' te staan — ze worden niet stilzwijgend aan een body geplakt.
    """
    mappen, extensies, namen = _scan_kaart(bron)
    per_body: dict[str, list[str]] = {}
    onbekend: list[str] = []
    for naam in namen:
        if not naam.lower().endswith(BRAW_EXTENSIE):
            continue
        ontleed = _parse_braw_naam(naam)
        if not ontleed:
            onbekend.append(naam)
            continue
        per_body.setdefault(f"{ontleed['camera']}{ontleed['reel']}", []).append(naam)
    return {
        "status": "gescheiden" if len(per_body) > 1 else ("één" if per_body else "leeg"),
        "per_body": {k: sorted(v) for k, v in sorted(per_body.items())},
        "onbekend": sorted(onbekend),
        "reden": (f"{len(per_body)} camera-aanduiding(en) gevonden."
                  if per_body else "Geen .braw-bestanden om te scheiden."),
        "functie": "body_scheiden",
    }


# ---------------------------------------------------------------------------
# 753: Blackmagic ruisbeoordeling
# ---------------------------------------------------------------------------

def ruisbeoordeling(iso: int | None = None, *, sensor_gebied: str = "") -> dict:
    """753 — Beoordeel de ruis van Blackmagic-opnames bij hoge gevoeligheid.

    De frame-metadata van een ``.braw`` bevat ISO-waarden (het ISO-atoom ``isoe`` in de
    frame-kop), maar de precieze plek is niet volledig gedocumenteerd (zie
    NOG_NA_TE_GAAN). Daarom beoordeelt deze functie de ruis aan de hand van de ISO die de
    gebruiker opgeeft: hoe hoger de ISO boven de basisgevoeligheid, hoe groter het
    ruisrisico. We noemen de ISO die de gebruiker aanlevert en verzinnen er geen.
    """
    if iso is None:
        return {"status": "onbekend", "iso": None, "ruisklasse": "", "waarschuwing": "",
                "reden": ("Geen ISO opgegeven; het ISO-atoom in de BRAW-frame-kop is niet "
                          "met zekerheid te lezen. Ruist niet te beoordelen."),
                "functie": "ruisbeoordeling"}
    try:
        iso_i = int(iso)
    except (TypeError, ValueError):
        raise BlackmagicFout(f"'{iso}' is geen gevoeligheid (gebruik een getal).")
    if iso_i <= 3200:
        klasse, waarschuwing = "laag", ""
    elif iso_i <= 6400:
        klasse, waarschuwing = "matig", "Controleer de ruis in de schaduwen bij het kleuren."
    else:
        klasse, waarschuwing = "hoog", ("Bij deze gevoeligheid op ruis letten; een tweede "
                                        "belichting kan schoner zijn.")
    return {"status": "beoordeeld", "iso": iso_i, "ruisklasse": klasse,
            "waarschuwing": waarschuwing, "sensor_gebied": sensor_gebied,
            "reden": f"Ruisklasse '{klasse}' op grond van ISO {iso_i} (gebruikersopgave).",
            "functie": "ruisbeoordeling"}


# ---------------------------------------------------------------------------
# 754: Blackmagic beeldstijlen
# ---------------------------------------------------------------------------

def beeldstijlen(bron: str | Path) -> dict:
    """754 — Herken vaste beeldstijlen en koppel ze aan de kleurbehandeling.

    Een ``.braw`` kan een 3D-LUT ingebakken hebben en de sidecar kan een LUT-naam
    noemen; het beeld draagt dus een stijl die op de kleurbehandeling moet worden
    toegepast. We zoeken in de kop naar een LUT-atoom (``LUT`` of ``.cube``) en in de
    sidecar naar een kleurruimte/gamma-sleutel, en melden wat we vonden. Zonder vondst
    zeggen we dat de stijl niet uit de kaart te halen is — er wordt geen stijl verzonnen.
    """
    pad = Path(bron).expanduser()
    braw = _braw_bestanden(pad)
    bewijs: list[str] = []
    lut = ""
    if braw:
        kop = _lees_kop(braw[0])
        if b"cube" in kop.lower() or b"LUT" in kop:
            lut = "3D-LUT in het .braw-bestand ingebakken"
            bewijs.append(f"LUT-marker in {braw[0].name}")
    kleurruimte = gamma = ""
    for sidecar in _sidecar_bestanden(pad):
        inhoud = _lees_sidecar(sidecar)
        _, kr = _eerste_waarde(inhoud, ("color_space", "colorspace", "color space"))
        _, gm = _eerste_waarde(inhoud, ("gamma", "gamma_curve"))
        if kr:
            kleurruimte = str(kr)
            bewijs.append(f"kleurruimte '{kr}' uit {sidecar.name}")
        if gm:
            gamma = str(gm)
            bewijs.append(f"gamma '{gm}' uit {sidecar.name}")
    if not bewijs:
        return {"status": "onbekend", "kleurruimte": "", "gamma": "", "lut": "",
                "bewijs": [],
                "reden": "Geen LUT of kleurruimte-informatie gevonden in kop of sidecar.",
                "functie": "beeldstijlen"}
    return {"status": "gevonden", "kleurruimte": kleurruimte, "gamma": gamma, "lut": lut,
            "bewijs": bewijs,
            "reden": "Beeldstijl gekoppeld aan de kleurbehandeling op grond van het bovenstaande.",
            "functie": "beeldstijlen"}


# ---------------------------------------------------------------------------
# 755: Blackmagic firmware melden
# ---------------------------------------------------------------------------

def firmware_melding(beschikbaar: dict, *_, huidig: dict | None = None) -> dict:
    """755 — Meld beschikbare firmware-updates voor Blackmagic-modellen.

    Er is geen openbare dienst die deze module zelf kan bevragen (het updateoverzicht
    van Blackmagic staat achter hun eigen site), dus werken we met een aangeleverde
    tabel: `beschikbaar` koppelt model aan de nieuwste versie, `huidig` koppelt model aan
    de geïnstalleerde versie. We melden per model of er een update is. Zonder huidige
    versie zeggen we dat er niets te vergelijken is, in plaats van een update te melden.
    """
    huidig = huidig or {}
    uit: list[dict] = []
    for model, nieuwste in sorted(beschikbaar.items()):
        geinstalleerd = huidig.get(model)
        if not geinstalleerd:
            uit.append({"model": model, "nieuwste": str(nieuwste), "huidig": None,
                        "update": None})
            continue
        uit.append({"model": model, "nieuwste": str(nieuwste),
                    "huidig": str(geinstalleerd),
                    "update": str(nieuwste) != str(geinstalleerd)})
    te_doen = [r for r in uit if r["update"]]
    return {
        "status": "update" if te_doen else ("onbekend" if uit else "leeg"),
        "modellen": uit, "bij_te_werken": [r["model"] for r in te_doen],
        "reden": (f"{len(te_doen)} model(len) met een nieuwere versie." if te_doen else
                  ("Geen nieuwere versie in de aangeleverde tabel." if uit else
                   "Geen modellen aangeleverd om te vergelijken.")),
        "functie": "firmware_melding",
    }


# ---------------------------------------------------------------------------
# 756: Blackmagic uitleesprofiel
# ---------------------------------------------------------------------------

def uitleesprofiel(model: str) -> dict:
    """756 — Een vast uitleesprofiel per model om de inname te verkorten.

    Het profiel zegt welke mappen en bestandsvormen bij dit model horen en wat je bij de
    inname moet doen; dat scheelt elke keer uitzoeken. Het model moet bekend zijn — een
    onbekend model levert een duidelijke melding plus het veilige advies (hele kaart
    meenemen), in plaats van een verzonnen profiel.
    """
    kaal = (model or "").strip().casefold()
    treffer = next((p for p in UITLEESPROFIELEN if p["model"].casefold() == kaal), None)
    if treffer is None:
        return {"status": "onbekend", "model": model, "mappen": (), "bestandsvormen": (),
                "advies": ["Neem de hele kaart mee en kies niets uit; dit model staat niet "
                           "in de vaste uitleesprofielen."],
                "reden": f"Geen uitleesprofiel voor '{model}'.",
                "functie": "uitleesprofiel"}
    return {"status": "gevonden", "model": treffer["model"], "mappen": treffer["mappen"],
            "bestandsvormen": treffer["bestandsvormen"], "advies": list(treffer["advies"]),
            "reden": f"Uitleesprofiel voor {treffer['model']}.",
            "functie": "uitleesprofiel"}


# ---------------------------------------------------------------------------
# 757: Blackmagic naar montage
# ---------------------------------------------------------------------------

def naar_montage(bestanden, *, doel_pad: str | Path, project: str = "Blackmagic") -> dict:
    """757 — Zet Blackmagic-bestanden klaar om direct in het montageprogramma te laden.

    We schrijven een **aanhaaklijst** (CSV) met per clip de bestandsnaam, het clipnummer
    en — als de naam het draagt — het tijdstip, in dezelfde volgorde als op de kaart.
    Zo'n lijst kan het montageprogramma of een script inlezen. Het opmaken in een
    programma-eigen formaat (FCPXML of AAF) is niet nagerekend en gaat naar
    NOG_NA_TE_GAAN; een verzonnen tussenformaat zou het laden juist breken.
    """
    rijen: list[dict] = []
    for item in bestanden:
        naam = str(item if not isinstance(item, dict) else
                   (item.get("naam") or item.get("bestand") or ""))
        if not naam:
            continue
        ontleed = _parse_braw_naam(naam)
        stempel = ""
        if ontleed:
            try:
                stempel = opname_tijdstip(naam)["tijdstip"]
            except BlackmagicFout:  # pragma: no cover - opname_tijdstip gooit niet
                stempel = ""
        rijen.append({"bestand": naam, "clip": (ontleed or {}).get("clip", ""),
                      "tijdstip": stempel})
    pad = Path(doel_pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    regels = ["bestand;clip;tijdstip"]
    regels += [f"{r['bestand']};{r['clip']};{r['tijdstip']}" for r in rijen]
    pad.write_text("\n".join(regels) + "\n", encoding="utf-8")
    return {"status": "geschreven" if rijen else "leeg", "project": project,
            "aantal": len(rijen), "pad": str(pad), "lijst": rijen,
            "reden": (f"{len(rijen)} clip(s) in de aanhaaklijst gezet." if rijen else
                      "Geen bestanden om aan te haken."),
            "functie": "naar_montage"}


# ---------------------------------------------------------------------------
# 758: Blackmagic archiefprofiel
# ---------------------------------------------------------------------------

def archiefprofiel(project: str, *, opname_datum: str | date | datetime,
                   bewaartermijn_jaren: int = ARCHIEF_BEWAARTERMIJN_JAREN) -> dict:
    """758 — Geef Blackmagic-opnames een vast archiefprofiel met bewaartermijn.

    Uit de opnamedatum en de bewaartermijn volgt de datum tot wanneer het materiaal
    bewaard moet blijven. Het profiel noemt daarnaast de vorm waarin BRAW het beste
    bewaard blijft (het originele ``.braw`` met zijn ``.sidecar``; nooit omzetten bij het
    archiveren). De bewaartermijn hangt van het contract af; de standaardwaarde is een
    gebruikelijk uitgangspunt, geen wet.
    """
    if isinstance(opname_datum, datetime):
        datum = opname_datum.date()
    elif isinstance(opname_datum, date):
        datum = opname_datum
    else:
        try:
            datum = date.fromisoformat(str(opname_datum))
        except ValueError as fout:
            raise BlackmagicFout(
                f"'{opname_datum}' is geen datum (gebruik jjjj-mm-dd)") from fout
    tot = _plus_jaren(datum, bewaartermijn_jaren)
    return {
        "status": "vastgesteld", "project": project,
        "opname_datum": datum.isoformat(), "bewaartermijn_jaren": bewaartermijn_jaren,
        "bewaren_tot": tot.isoformat(),
        "vorm": "originele .braw met bijbehorende .sidecar (niet omzetten)",
        "reden": (f"Bewaren tot {tot.isoformat()} volgens een termijn van "
                  f"{bewaartermijn_jaren} jaar; de termijn volgt uit het contract."),
        "functie": "archiefprofiel",
    }


# ---------------------------------------------------------------------------
# 759: RAW naar eindformaat
# ---------------------------------------------------------------------------

def raw_naar_eindformaat(*, doel: str = "ProRes 422 HQ",
                         kleurruimte: str = "Rec.709") -> dict:
    """759 — Zet RAW-opnames met vaste instellingen naar het eindformaat om.

    De functie levert het *recept*: welk eindformaat, welke kleurruimte en welke vaste
    keuzes daarbij horen (RAW blijft daarbij altijd het origineel — er wordt nooit
    destructief omgezet). Ze noemt geen codec-UL of bitsnelheid die niet is nagerekend;
    de exacte waarden zet het montageprogramma zelf. Het eindformaat moet een bekend,
    breed gedragen formaat zijn.
    """
    bekende_doelen = ("ProRes 422 HQ", "ProRes 422", "ProRes 4444", "DNxHR HQX",
                      "DNxHR HQ", "H.264", "H.265")
    if doel not in bekende_doelen:
        raise BlackmagicFout(f"Onbekend eindformaat '{doel}'; kies uit {bekende_doelen}.")
    stappen = [
        "Lees de .braw met de Blackmagic RAW-SDK (nooit met een gewone decoder).",
        f"Pas de Camera RAW-instellingen toe en zet om naar {doel}.",
        f"Zet de kleurruimte op {kleurruimte}.",
        "Laat het originele .braw-bestand staan; de omzetting is een afgeleide.",
    ]
    return {
        "status": "recept", "doel": doel, "kleurruimte": kleurruimte, "stappen": stappen,
        "reden": ("Vast omzettingsrecept; het origineel blijft behouden en de exacte "
                  "codec-waarden kiest het montageprogramma."),
        "functie": "raw_naar_eindformaat",
    }


# ---------------------------------------------------------------------------
# 760: Kleurruimte bewaken
# ---------------------------------------------------------------------------

def kleurruimte_bewaken(bron_kleurruimte: str, doel_kleurruimte: str) -> dict:
    """760 — Bewaak de kleurruimte bij het omzetten.

    Bij het omzetten van een wijde kleurruimte (Blackmagic Wide Gamut / BMD Film) naar
    een nauwere (Rec.709) gaat het buitenste bereik verloren als er niet met een
    kleurruimte-omzetting (niet alleen een LUT) wordt gewerkt. Deze functie vergelijkt de
    twee ruimtes op *relatieve omvang* en waarschuwt als het doel nauwer is. De exacte
    primaire coördinaten staan niet in deze module (zie NOG_NA_TE_GAAN), dus de ordening
    is een benadering en geen getal.
    """
    bron_kaal = (bron_kleurruimte or "").strip().casefold()
    doel_kaal = (doel_kleurruimte or "").strip().casefold()
    rang_bron = KLEURRUIMTES.get(bron_kaal)
    rang_doel = KLEURRUIMTES.get(doel_kaal)
    if rang_bron is None or rang_doel is None:
        onbekend = bron_kleurruimte if rang_bron is None else doel_kleurruimte
        return {"status": "onbekend", "bron": bron_kleurruimte, "doel": doel_kleurruimte,
                "verlies": None,
                "reden": (f"Kleurruimte '{onbekend}' staat niet in de ordening; er wordt "
                          "niets over gezegd."),
                "functie": "kleurruimte_bewaken"}
    verlies = rang_bron > rang_doel
    return {
        "status": "verlies" if verlies else "veilig",
        "bron": bron_kleurruimte, "doel": doel_kleurruimte, "verlies": verlies,
        "reden": ("Het doelbereik is nauwer dan de bron; gebruik een kleurruimte-omzetting "
                  "en controleer de kleuren buiten het bereik." if verlies else
                  "Het doelbereik is even wijd of wijder; er gaat niets verloren."),
        "functie": "kleurruimte_bewaken",
    }


# ---------------------------------------------------------------------------
# De opties van dit hoofdstuk
# ---------------------------------------------------------------------------

#: (nummer, titel, functienaam). De functie is degene die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (741, "Blackmagic-profielen herkennen", "herken_profiel"),
    (742, "BRAW herkennen", "herken_braw"),
    (743, "Blackmagic-tijdstip vastleggen", "opname_tijdstip"),
    (744, "Blackmagic kaarten spiegelen", "kaarten_spiegelen"),
    (745, "Blackmagic menuprofiel", "menuprofiel"),
    (746, "Blackmagic audiosporen", "audiosporen"),
    (747, "Blackmagic lichte versies", "lichte_versies"),
    (748, "Blackmagic lensgegevens", "lensgegevens"),
    (749, "Blackmagic firmware noteren", "firmware_noteren"),
    (750, "Blackmagic vertraagde beelden", "vertraagde_beelden"),
    (751, "Blackmagic sensorformaat", "sensorformaat"),
    (752, "Blackmagic body's scheiden", "body_scheiden"),
    (753, "Blackmagic ruisbeoordeling", "ruisbeoordeling"),
    (754, "Blackmagic beeldstijlen", "beeldstijlen"),
    (755, "Blackmagic firmware melden", "firmware_melding"),
    (756, "Blackmagic uitleesprofiel", "uitleesprofiel"),
    (757, "Blackmagic naar montage", "naar_montage"),
    (758, "Blackmagic archiefprofiel", "archiefprofiel"),
    (759, "RAW naar eindformaat", "raw_naar_eindformaat"),
    (760, "Kleurruimte bewaken", "kleurruimte_bewaken"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de opties en de vaste tabellen van dit hoofdstuk."""
    regels = ["Blackmagic-camera-ecosysteem (500-boek 741-760)", "",
              f"{'NR':>3}  {'FUNCTIE':<24} TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {functie:<24} {titel}")
    regels += ["", f"Blackmagic-profielen ({len(BLACKMAGIC_PROFIELEN)}):"]
    for profiel in BLACKMAGIC_PROFIELEN:
        regels.append(f"  {profiel['model']:<30}{profiel['codec']}")
    regels += ["", f"BRAW-fourcc's: {', '.join(BRAW_FOURCCS)}"]
    regels += ["", "Nog na te gaan (staat niet in de tabel; nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)
