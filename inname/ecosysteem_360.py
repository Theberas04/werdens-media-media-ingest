"""Het 360-graden- en immersieve ecosysteem bij de inname (500-boek, groep AP: opties 801-820).

Anders dan bij een gewone camera draait het bij een bolcamera niet om één beeld maar
om *meerdere lenzen* die samen een bol vormen, of om een bestand dat al tot een bol
("equirectangulair") is gestikt. Deze module kijkt naar wat er in het echte materiaal
staat:

* **De bolmetagegevens in de MP4/MOV-kop.** Een gestikte bol draagt de zogeheten
  *Spherical Video*-metagegevens. In de MP4-structuur (ISO BMFF, de doosjes met
  grootteteken en vier-letterige naam) staan daarvoor drie dozen: ``st3d`` met daarin
  ``sthd`` (de stereo-stand: mono, boven/onder of links/rechts), ``sv3d`` met daarin
  ``proj``, en in ``proj`` de ``prhd`` (de stand: yaw, pitch, roll als 16.16
  vast-kommagetal) plus één projectiedoos: ``equi`` (equirectangulair), ``cbmp``
  (kubuskaart) of ``mshp`` (net). Dit is de *Spherical Video V2*-standaard; de oudere
  V1 zette dezelfde gegevens in een XMP-blok (``GSpherical:*``,
  ``InitialViewHeadingDegrees``). De functies lezen de dozen uit de kop met
  ``int.from_bytes`` en lopen de doosstructuur af; ze verzinnen niets.
* **De stereostand.** Uit ``sthd`` komt de stereo-stand als een klein getal
  (0 = mono, 1 = boven/onder, 2 = links/rechts), zoals de Spherical Video V2-standaard
  het vastlegt. Die afbeelding van getal naar naam staat als tabel in deze module.
* **Ruimtelijk geluid.** Een ruimtelijk geluidsspoor draagt in de geluidsdoos de
  ``SA3D``-doos (Spatial Audio); anders is het aantal kanalen het enige houvast.
* **De eigen indelingen van de merken.** Insta360 schrijft ongestikte dual-lens-
  bestanden met de extensie ``.insv`` (twee lenzen per clip, ``_00_`` en ``_10_`` in de
  naam); GoPro Max schrijft ``.360`` in een ``100GOPRO``-map; Ricoh Theta en de
  gestikte export van Insta360 zijn gewone MP4's met bolmetagegevens.

Over onzekere feiten geldt hier dezelfde regel als in de andere ecosysteem-modules:
wat ik niet met zekerheid kon narekenen, zet ik in :data:`NOG_NA_TE_GAAN` met de reden
en nooit in een tabel. Ontbreken de gegevens in het materiaal, dan zegt de functie met
zoveel woorden dat iets *niet vast te stellen* is, met de reden erbij — er wordt nooit
een codecwaarde, SMPTE-UL of bitrate verzonnen.

De nummers tussen haakjes zijn de opties uit het 500-boek.
"""
from __future__ import annotations

import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Constanten: de standaardgegevens waar we op mogen bouwen
# ---------------------------------------------------------------------------

#: De mediabestandsvormen van een bolcamera en de standaard-mediabestanden die een bol
#: kunnen bevatten. ``.insv`` is Insta360 (ongestikt, dual-lens), ``.360`` is GoPro Max;
#: ``.mp4``/``.mov`` zijn de gestikte of geëxporteerde bollen. Bron: de handleidingen
#: van Insta360 (INSV-formaat), GoPro Max (.360) en Ricoh Theta.
BOL_MEDIA_EXTENSIES = (".insv", ".insp", ".360", ".mp4", ".mov")

#: De merken en hun eigen indeling, met de extensie of map waaraan je ze herkent en of
#: ze twee lenzen per clip wegschrijven (dan moet er nog gestikt worden). Bron: de
#: eigen documentatie van elk merk.
BOL_FORMATEN: tuple[dict, ...] = (
    {"naam": "Insta360 (ongestikt dual-lens, .insv)", "extensies": (".insv", ".insp"),
     "mappen": ("camera01", "dcim"), "twee_lenzen": True},
    {"naam": "GoPro Max (.360)", "extensies": (".360",), "mappen": ("100gopro",),
     "twee_lenzen": True},
    {"naam": "Gestikte bol (MP4/MOV met bolmetagegevens)", "extensies": (".mp4", ".mov"),
     "mappen": (), "twee_lenzen": False},
)

#: De dozen (ISO BMFF) die zelf weer dozen bevatten en die we dus inlopen. De sleutel is
#: de vier-letterige naam; de waarde is het aantal vaste bytes vóór de eerste kinddoos
#: (0 voor een gewone container, 4 voor een volledige doos met versie en flags, 78 voor
#: een visuele beeldingdoos, 28 voor een geluidsdoos). Bron: de Spherical Video
#: V2-standaard en de ISO BMFF-specificatie (de opbouw van visuele en geluidsdozen).
DOOS_CONTAINERS: dict[str, int] = {
    "moov": 0, "trak": 0, "mdia": 0, "minf": 0, "stbl": 0, "dinf": 0, "edts": 0,
    "udta": 0, "mvex": 0, "moof": 0, "traf": 0, "sv3d": 0, "proj": 0, "st3d": 0,
    "stsd": 8, "meta": 4,
    "avc1": 78, "avc3": 78, "hev1": 78, "hvc1": 78, "vp09": 78, "av01": 78,
    "mp4v": 78, "encv": 78,
    "mp4a": 28, "ac-3": 28, "ec-3": 28, "opus": 28, "alac": 28, "enca": 28,
}

#: De visuele beeldingdozen waarin de breedte en hoogte op vaste plaatsen staan (byte
#: 24 en 26 in de doosinhoud). Bron: ISO BMFF, ``VisualSampleEntry``.
VISUELE_DOZEN = ("avc1", "avc3", "hev1", "hvc1", "vp09", "av01", "mp4v", "encv")

#: De geluidsdozen waarin het kanaalaantal op vaste plaats staat (byte 16 in de
#: doosinhoud). Bron: ISO BMFF, ``AudioSampleEntry``.
GELUIDSDOZEN = ("mp4a", "ac-3", "ec-3", "opus", "alac", "enca")

#: De stereostand uit ``sthd`` naar een leesbare naam. De getallen zijn die van de
#: Spherical Video V2-standaard (0 mono, 1 boven/onder, 2 links/rechts).
STEREO_STANDEN: dict[int, str] = {
    0: "mono", 1: "boven/onder stereo", 2: "links/rechts stereo",
}

#: De projectie uit ``proj`` naar een leesbare naam. Bron: Spherical Video V2.
PROJECTIE_NAMEN: dict[str, str] = {
    "equi": "equirectangulair (bol)", "cbmp": "kubuskaart (cubemap)",
    "mshp": "netprojectie (mesh)",
}

#: Hoeveel bytes we hoogstens uit de kop van een mediabestand lezen. Genoeg voor de
#: doosstructuur van een clip; grotere bestanden worden niet helemaal ingelezen.
KOP_MAX = 4 * 1024 * 1024

#: De drempel voor "hoog" in pixels per graad; een natte vinger, geen norm. Wordt alleen
#: gebruikt als de klant geen eis meegeeft (zie ``bewaak_bolresolutie``).
RICHTHOEK_PIXELDREMPEL = 8


class BolEcosysteemFout(ValueError):
    """Een bol-handeling die niet kan — met een leesbare uitleg, geen crash."""


#: Feiten die ik niet met zekerheid kon narekenen. Ze staan hier met de reden en niet in
#: een tabel; een verzonnen waarde zou het materiaal verkeerd behandelen.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {
        "onderwerp": "De plaats en de kwaliteit van de naden tussen de lenzen",
        "waarom": ("Waar de naad tussen twee lenzen valt, volgt uit de lensopstelling "
                   "van het model en niet uit de bestanden. Hoe zichtbaar de naad is, "
                   "zie je aan de beeldpixels. 'beoordeel_naden' kan alleen de "
                   "projectie lezen en zegt eerlijk dat de naad zelf niet uit de "
                   "metagegevens vast te stellen is."),
    },
    {
        "onderwerp": "Of de opname al in de camera gestabiliseerd is",
        "waarom": ("Of een bolcamera zijn beweging met de ingebouwde sensor (gyroscoop) "
                   "al heeft gladgestreken, staat niet als vast veld in het bestand. "
                   "'stabiliseer_in_bol' kan alleen nagaan of er een spoor met "
                   "sensor-/gyrogegevens is om later mee te stabiliseren; of het al "
                   "gebeurde, is niet vast te stellen."),
    },
    {
        "onderwerp": "Of het statief (of de nabije objecten) zichtbaar in de bol staat",
        "waarom": ("Het statief onder de camera en voorwerpen dichtbij laten zich niet "
                   "uit de metagegevens aflezen; dat vraagt een blik op de onderkant en "
                   "de randen van de bol. 'markeer_statiefafdruk' en "
                   "'markeer_nabije_objecten' wijzen alleen het gebied aan."),
    },
    {
        "onderwerp": "De gelijkmatigheid van kleur en belichting rondom de bol",
        "waarom": ("Verschillen in kleur en belichting tussen de lenzen meet je aan de "
                   "beeldpixels, niet aan de metagegevens. 'trek_kleur_gelijk' kan "
                   "alleen meedelen welke kleurinformatie er is; het gelijktrekken zelf "
                   "vraagt een blik op het beeld."),
    },
    {
        "onderwerp": "De vereiste resolutie voor een bepaald vertoonmiddel",
        "waarom": ("Hoeveel pixels per graad een kijkbril of een scherm nodig heeft, "
                   "hangt af van het toestel en staat niet in het bestand. "
                   "'bewaak_bolresolutie' rekent de resolutie wel uit, maar meldt dat de "
                   "eis per toestel moet worden meegegeven en niet uit het materiaal "
                   "volgt."),
    },
    {
        "onderwerp": "De bewaartermijn voor het archief",
        "waarom": ("Een bewaartermijn is een afspraak met de klant of een wettelijke "
                   "plicht, geen eigenschap van het materiaal. Zonder meegegeven termijn "
                   "is die niet vast te stellen."),
    },
)


# ---------------------------------------------------------------------------
# Hulpfuncties: paden lezen
# ---------------------------------------------------------------------------

def _paden(bron) -> list[Path]:
    """Alle bestanden onder een ingang, of de losse bestandspaden uit een lijst.

    De ingang mag een kaartmap zijn (dan lopen we hem door), één bestandspad, of een
    lijst met bestandspaden. Zo kan elke functie zowel een echte bolkaart als een losse
    selectie bestanden aan.
    """
    if bron is None:
        return []
    if isinstance(bron, (str, Path)):
        pad = Path(bron).expanduser()
        if pad.is_dir():
            return sorted(p for p in pad.rglob("*") if p.is_file())
        return [pad]
    return sorted(Path(p).expanduser() for p in bron)


def _media_paden(bron) -> list[Path]:
    """De mediabestanden (bollen) onder de ingang, op hun extensie gekozen."""
    return [p for p in _paden(bron) if p.suffix.lower() in BOL_MEDIA_EXTENSIES]


def _lees_kop(pad: Path) -> bytes:
    """Lees de kop van een mediabestand (hoogstens ``KOP_MAX`` bytes); leeg bij fout."""
    try:
        with pad.open("rb") as bestand:
            return bestand.read(KOP_MAX)
    except OSError:
        return b""


# ---------------------------------------------------------------------------
# Hulpfuncties: de MP4-doosstructuur uitlezen (Spherical Video V2)
# ---------------------------------------------------------------------------

def _ontleed_dozen(kop: bytes) -> list[tuple[str, int, int, int, int]]:
    """Loop de MP4-doosstructuur af en geef elke doos terug.

    Elke doos heeft vier bytes grootte en vier bytes naam. Een grootte van 1 betekent een
    grootte van 64 bits die daarna komt; een grootte van 0 betekent: tot het einde. Van
    elke doos bewaren we de naam, waar de doos begint, waar de inhoud begint (na de
    kop en, bij een volledige doos, na versie en flags) en waar de inhoud eindigt.
    Containers (``moov``, ``trak``, ``stsd``, ``sv3d``, ``st3d`` en de beeld- en
    geluidsdozen) worden met hun eigen vaste kop ingelopen. Bron: ISO BMFF en de
    Spherical Video V2-standaard.
    """
    dozen: list[tuple[str, int, int, int, int]] = []

    def loop(start: int, einde: int, diepte: int) -> None:
        i = start
        while i + 8 <= einde:
            grootte = int.from_bytes(kop[i:i + 4], "big")
            naam = kop[i + 4:i + 8].decode("latin-1")
            kop_lengte = 8
            if grootte == 1:
                if i + 16 > einde:
                    return
                grootte = int.from_bytes(kop[i + 8:i + 16], "big")
                kop_lengte = 16
            elif grootte == 0:
                grootte = einde - i
            if grootte < kop_lengte or i + grootte > einde:
                return
            inhoud_start = i + kop_lengte
            inhoud_eind = i + grootte
            dozen.append((naam, i, inhoud_start, inhoud_eind, diepte))
            vast = DOOS_CONTAINERS.get(naam)
            if vast is not None:
                loop(min(inhoud_start + vast, inhoud_eind), inhoud_eind, diepte + 1)
            i += grootte

    loop(0, len(kop), 0)
    return dozen


def _vast1616(ruw: bytes) -> float:
    """Een 16.16 vast-kommagetal (zoals de stand in ``prhd``) naar graden."""
    return int.from_bytes(ruw, "big", signed=True) / 65536.0


def _vast3232(ruw: bytes) -> float:
    """Een 32.32 vast-kommagetal (zoals de grenzen in ``equi``) naar een getal."""
    return int.from_bytes(ruw, "big", signed=False) / float(2 ** 32)


def _xmp_velden(kop: bytes) -> dict:
    """Lees de Spherical-Video-V1-velden uit een XMP-blok in de kop (indien aanwezig).

    De oudere standaard zette de stand in tekstvelden zoals
    ``GSpherical:InitialViewHeadingDegrees``. We zoeken die met een bevraging op de
    tekst; wordt er niets gevonden, dan blijft het resultaat leeg (nooit gokken).
    """
    tekst = kop.decode("latin-1")
    uit: dict = {}
    velden = (("InitialViewHeadingDegrees", "heading"),
              ("InitialViewPitchDegrees", "pitch"),
              ("InitialViewRollDegrees", "roll"))
    for naam, sleutel in velden:
        m = re.search(naam + r'["\s:=]+(-?\d+(?:\.\d+)?)', tekst, re.IGNORECASE)
        if m:
            uit[sleutel] = float(m.group(1))
    if re.search(r"equirectangular", tekst, re.IGNORECASE):
        uit["projectie"] = "equi"
    return uit


def _bol_velden(pad: Path) -> dict:
    """Lees alle bolmetagegevens van één mediabestand.

    Leest de dozen uit de kop (projectie, stereostand, stand, kanaalaantal, ruimtelijk
    geluid) en vult aan met de XMP-velden van de oudere standaard. Wat er niet staat,
    blijft leeg — er wordt niets aangenomen.
    """
    kop = _lees_kop(pad)
    dozen = _ontleed_dozen(kop)
    uit: dict = {
        "bestand": pad.name, "pad": str(pad), "extensie": pad.suffix.lower(),
        "projectie": "", "projectie_ruw": "", "stereo": "", "stereo_ruw": None,
        "stand": None, "grenzen": None, "kijkrichting": None,
        "breedte": None, "hoogte": None, "kanalen": None,
        "spatial_audio": False, "formaat": "", "twee_lenzen": False,
        "gewrichten": [], "bron": [],
    }
    # Het formaat/merk op de extensie en de mappen.
    delen = [deel.lower() for deel in pad.parts]
    for formaat in BOL_FORMATEN:
        if (pad.suffix.lower() in formaat["extensies"]
                or any(m in delen for m in formaat["mappen"])):
            uit["formaat"] = formaat["naam"]
            uit["twee_lenzen"] = formaat["twee_lenzen"]
            break
    # De dozen zelf.
    for naam, _start, inhoud, eind, _diepte in dozen:
        if naam == "equi":
            uit["projectie"] = "equirectangulair (bol)"
            uit["projectie_ruw"] = "equi"
            if inhoud + 4 + 32 <= eind:
                grenzen = {
                    "boven": _vast3232(kop[inhoud + 4:inhoud + 12]),
                    "onder": _vast3232(kop[inhoud + 12:inhoud + 20]),
                    "links": _vast3232(kop[inhoud + 20:inhoud + 28]),
                    "rechts": _vast3232(kop[inhoud + 28:inhoud + 36]),
                }
                uit["grenzen"] = grenzen
            uit["bron"].append("doos equi in de MP4-kop")
        elif naam == "cbmp":
            uit["projectie"] = PROJECTIE_NAMEN["cbmp"]
            uit["projectie_ruw"] = "cbmp"
            uit["bron"].append("doos cbmp in de MP4-kop")
        elif naam == "mshp":
            uit["projectie"] = PROJECTIE_NAMEN["mshp"]
            uit["projectie_ruw"] = "mshp"
            uit["bron"].append("doos mshp in de MP4-kop")
        elif naam == "sthd" and inhoud + 5 <= eind:
            modus = kop[inhoud + 4]
            uit["stereo_ruw"] = modus
            uit["stereo"] = STEREO_STANDEN.get(modus, f"onbekende stand ({modus})")
            uit["bron"].append("doos sthd in de MP4-kop")
        elif naam == "prhd" and inhoud + 4 + 12 <= eind:
            uit["stand"] = {
                "yaw": _vast1616(kop[inhoud + 4:inhoud + 8]),
                "pitch": _vast1616(kop[inhoud + 8:inhoud + 12]),
                "roll": _vast1616(kop[inhoud + 12:inhoud + 16]),
            }
            uit["bron"].append("doos prhd in de MP4-kop")
        elif naam == "SA3D":
            uit["spatial_audio"] = True
            uit["bron"].append("doos SA3D (ruimtelijk geluid) in de geluidsdoos")
        elif naam in VISUELE_DOZEN and inhoud + 28 <= eind:
            br = int.from_bytes(kop[inhoud + 24:inhoud + 26], "big")
            hg = int.from_bytes(kop[inhoud + 26:inhoud + 28], "big")
            if br and hg and uit["breedte"] is None:
                uit["breedte"], uit["hoogte"] = br, hg
                uit["bron"].append(f"beeldafmetingen uit doos {naam}")
        elif naam in GELUIDSDOZEN and inhoud + 18 <= eind:
            kan = int.from_bytes(kop[inhoud + 16:inhoud + 18], "big")
            if uit["kanalen"] is None and kan:
                uit["kanalen"] = kan
    # De oudere standaard (XMP).
    xmp = _xmp_velden(kop)
    if xmp:
        if not uit["projectie"] and xmp.get("projectie"):
            uit["projectie"] = PROJECTIE_NAMEN["equi"]
            uit["projectie_ruw"] = "equi"
            uit["bron"].append("XMP-veld equirectangular (Spherical Video V1)")
        if not uit["stand"] and any(k in xmp for k in ("heading", "pitch", "roll")):
            uit["stand"] = {"yaw": xmp.get("heading", 0.0),
                            "pitch": xmp.get("pitch", 0.0),
                            "roll": xmp.get("roll", 0.0)}
            uit["bron"].append("XMP-velden InitialView* (Spherical Video V1)")
    # De kijkrichting: de stand uit de metagegevens, of de V1-stand.
    uit["kijkrichting"] = uit["stand"]
    return uit


def _overzicht(bron) -> list[dict]:
    """De bolvelden van elk mediabestand onder de ingang."""
    return [_bol_velden(pad) for pad in _media_paden(bron)]


def _niet_vast_te_stellen(functie: str, reden: str, bewijs: list[str] | None = None) -> dict:
    """De eerlijke uitkomst als de gegevens ontbreken."""
    return {"status": "niet vast te stellen", "reden": reden,
            "bewijs": bewijs or [], "functie": functie}


def _geen_materiaal(uitkomst: dict) -> bool:
    """Is de uitkomst van een meting leeg (geen bol gevonden)?"""
    return uitkomst["status"] == "niet vast te stellen"


def _heeft_bol(velden: dict) -> bool:
    """Draagt dit bestand bolmetagegevens (een gestikte of als bol gemarkeerde clip)?"""
    return bool(velden["projectie"])


def _vlakke_uitsnede(breedte: int | None, hoogte: int | None,
                     fov_graden: float = 90.0) -> dict | None:
    """Reken het pixelvenster van een vlakke uitsnede uit een equirectangulaire bol.

    Een vlakke (rechtlijnige) uitsnede met een horizontale kijkhoek van ``fov_graden``
    beslaat op de evenaar ``fov_graden`` van de 360 graden breedte, dus
    ``breedte * fov_graden / 360`` pixels. De hoogte volgt de verhouding van een gewoon
    scherm (16 op 9). Dit is een benadering van een uitsnede die in het midden op de
    evenaar kijkt; het echte uitknippen vraagt het montageprogramma. Zonder afmetingen is
    er niets uit te rekenen.
    """
    if not breedte or not hoogte:
        return None
    b = max(1, round(breedte * min(fov_graden, 360.0) / 360.0))
    h = max(1, round(b * 9 / 16))
    return {"breedte": b, "hoogte": h, "fov_graden": fov_graden,
            "verhouding": "16:9 (gewone schermverhouding)"}


def _stik_groepen(bron) -> dict[str, list[dict]]:
    """Groepeer de ongestikte dual-lens-bestanden van één clip bij elkaar.

    Insta360 zet twee lenzen per clip weg met ``_00_`` en ``_10_`` in de naam; GoPro Max
    splitst de twee lenzen in het ``.360``-bestand zelf. We nemen de naam zonder de
    lensaanduiding als groepsleutel, zodat de twee (of meer) lenzen van één opname
    samenkomen.
    """
    groepen: dict[str, list[dict]] = {}
    for pad in _media_paden(bron):
        if pad.suffix.lower() not in (".insv", ".insp", ".360"):
            continue
        stam = pad.stem
        m = re.search(r"[_-](00|10|11|01)(_[0-9]+)?$", stam)
        sleutel = stam[:m.start()].lower() if m else stam.lower()
        lens = m.group(1) if m else "onbekend"
        groepen.setdefault(sleutel, []).append({"bestand": pad.name, "lens": lens})
    return groepen


# ---------------------------------------------------------------------------
# 801: Beeldbol samenvoegen
# ---------------------------------------------------------------------------

def voeg_beeldbol_samen(bron) -> dict:
    """801 — Voeg de losse lenzen tot één beeldbol samen.

    Insta360 schrijft ongestikte dual-lens-bestanden (``.insv``, twee lenzen per clip);
    die moeten tot één bol worden gestikt voordat je kunt monteren. Deze functie zoekt
    de lenzen per clip bij elkaar en meldt welke reeksen compleet zijn (twee lenzen) en
    welke niet. Is een bestand al een gestikte bol (het draagt bolmetagegevens), dan is
    samenvoegen niet meer nodig en zegt de functie dat. Het stikken zelf doet de
    camera-app van het merk; dat staat niet in de bestanden, dus daar wordt niets over
    aangenomen.
    """
    paden = _media_paden(bron)
    if not paden:
        return _niet_vast_te_stellen(
            "voeg_beeldbol_samen",
            "Geen mediabestand (.insv/.360/.mp4/.mov) onder de ingang; er valt geen "
            "beeldbol samen te voegen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    groepen = _stik_groepen(bron)
    al_bol, bewijs = [], []
    for pad in paden:
        velden = _bol_velden(pad)
        if _heeft_bol(velden):
            al_bol.append(pad.name)
            bewijs.append(f"{pad.name}: al gestikte bol ({velden['projectie']})")
    reeksen = []
    te_stikken = []
    for sleutel, lenzen in sorted(groepen.items()):
        aantal = len(lenzen)
        compleet = len({l["lens"] for l in lenzen}) >= 2
        reeksen.append({"reeks": sleutel, "lenzen": aantal, "compleet": compleet,
                        "bestanden": [l["bestand"] for l in lenzen]})
        bewijs.append(f"{sleutel}: {aantal} lens(en), "
                      + ("compleet" if compleet else "onvolledig"))
        if not compleet or aantal >= 2:
            te_stikken.append(sleutel)
    if not reeksen and not al_bol:
        return _niet_vast_te_stellen(
            "voeg_beeldbol_samen",
            "Geen ongestikte dual-lens-bestanden gevonden; er is niets samen te voegen.",
            bewijs)
    return {
        "status": "gevonden" if (reeksen or al_bol) else "niet vast te stellen",
        "reeksen": reeksen,
        "al_bol": sorted(al_bol),
        "te_stikken": sorted(te_stikken),
        "reden": "" if reeksen else
                  "Alle gevonden bollen zijn al gestikt; samenvoegen is niet meer nodig.",
        "let_op": ("Het stikken gebeurt in de camera-app van het merk; de "
                   "stik-instellingen staan niet in de bestanden en worden niet "
                   "aangenomen."),
        "bewijs": bewijs,
        "bron": "Insta360 INSV-formaat (twee lenzen per clip) en de bolmetagegevens",
        "functie": "voeg_beeldbol_samen",
    }


# ---------------------------------------------------------------------------
# 802: Naden verbergen
# ---------------------------------------------------------------------------

def beoordeel_naden(bron) -> dict:
    """802 — Beoordeel de naden tussen de lenzen en verzacht ze waar nodig.

    De naad tussen twee lenzen valt op een vaste hoogte of lengtegraad die uit de
    lensopstelling van het model volgt — en die staat niet in de bestanden. Deze functie
    leest wat *wel* te lezen is: of de clip al gestikt is en tot welke projectie. Of een
    naad zichtbaar is en hoe erg, bepaalt de blik op het beeld (anders zou er een waarde
    verzonnen worden). Zonder materiaal is er niets te beoordelen.
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "beoordeel_naden",
            "Geen bolbestand onder de ingang; er zijn geen naden te beoordelen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        gestikt = _heeft_bol(clip)
        bewijs.append(f"{clip['bestand']}: projectie="
                      f"{clip['projectie'] or 'geen bolmetagegevens'}")
        per_clip.append({
            "bestand": clip["bestand"],
            "gestikt": gestikt,
            "projectie": clip["projectie"] or None,
            "aandachtspunt": ("naad tussen de lenzen" if not gestikt
                              else "stiklijn in de gestikte bol"),
            "naad_zichtbaar": "niet vast te stellen",
        })
    return {
        "status": "gevonden" if any(c["gestikt"] for c in per_clip) else "niet vast te stellen",
        "clips": per_clip,
        "reden": ("De naad valt volgens de lensopstelling en is alleen aan de "
                  "beeldpixels te beoordelen; uit de metagegevens is niet vast te "
                  "stellen hoe zichtbaar hij is."
                  if any(c["gestikt"] for c in per_clip) else
                  "Geen van de bestanden draagt bolmetagegevens; of er een naad is, is "
                  "niet vast te stellen."),
        "let_op": ("Waar de stiklijn valt, volgt uit de lensopstelling van het model en "
                   "niet uit het bestand; bekijk het beeld."),
        "bewijs": bewijs,
        "bron": "de bolmetagegevens (projectie) en de lensopstelling per model",
        "functie": "beoordeel_naden",
    }


# ---------------------------------------------------------------------------
# 803: Beeldstand van kijker
# ---------------------------------------------------------------------------

def bewaar_kijkrichting(bron) -> dict:
    """803 — Leg een standaard kijkrichting vast voor de montage.

    Een gestikte bol kan de beginkijkrichting (de stand waarin de kijker begint) in zijn
    metagegevens dragen: in de doos ``prhd`` als yaw, pitch en roll (16.16
    vast-kommagetal), of in de oudere standaard als XMP-veld
    ``InitialViewHeadingDegrees``. Deze functie leest die stand en bewaart hem per clip.
    Staat er geen stand, dan is de kijkrichting niet vast te stellen en wordt er geen
    richting aangenomen (standaard is 'in het midden vooruit' pas nadat de montage dat
    kiest).
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "bewaar_kijkrichting",
            "Geen bolbestand onder de ingang; de kijkrichting staat niet in de "
            "bestandsnamen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        stand = clip["kijkrichting"]
        bewijs.append(f"{clip['bestand']}: stand="
                      + (f"yaw {stand['yaw']}°, pitch {stand['pitch']}°, roll "
                         f"{stand['roll']}°" if stand else "-"))
        per_clip.append({"bestand": clip["bestand"],
                         "kijkrichting": stand,
                         "kijkrichting_tekst": (
                             f"yaw {stand['yaw']}°, pitch {stand['pitch']}°, "
                             f"roll {stand['roll']}°" if stand else None)})
    zonder = [c["bestand"] for c in per_clip if not c["kijkrichting"]]
    return {
        "status": "gevonden" if len(zonder) < len(per_clip) else "niet vast te stellen",
        "clips": per_clip,
        "zonder_kijkrichting": zonder,
        "reden": ("In de bolmetagegevens staat geen stand (prhd of InitialView*); de "
                  "standaard kijkrichting is niet vast te stellen."
                  if len(zonder) == len(per_clip) else ""),
        "bewijs": bewijs,
        "bron": "Spherical Video V2 (prhd: yaw/pitch/roll) en V1 (InitialView*)",
        "functie": "bewaar_kijkrichting",
    }


# ---------------------------------------------------------------------------
# 804: Boven en onder
# ---------------------------------------------------------------------------

def beoordeel_boven_onder(bron) -> dict:
    """804 — Beoordeel de boven- en onderkant van de beeldbol apart.

    De boven- en onderkant van een equirectangulaire bol zijn de poolstreken: de
    bovenste en onderste beeldrijen. Of daar beeld staat (of een lege dop) zie je aan de
    pixels, maar deze functie leest wel de stereostand uit ``sthd`` en de
    beeldafmetingen: bij boven/onder-stereo liggen de twee ogen in de bovenste en
    onderste helft, wat de poolstreken raakt. Zonder afmetingen is er niets te beoordelen.
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "beoordeel_boven_onder",
            "Geen bolbestand onder de ingang; de boven- en onderkant zijn niet vast te "
            "stellen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        boven = onder = None
        if clip["breedte"] and clip["hoogte"]:
            derde = round(clip["hoogte"] / 6)
            boven = f"rijen 0-{derde}"
            onder = f"rijen {clip['hoogte'] - derde}-{clip['hoogte']}"
        bewijs.append(f"{clip['bestand']}: stereo={clip['stereo'] or '-'}, "
                      f"{clip['breedte']}×{clip['hoogte']}"
                      if clip["breedte"] else f"{clip['bestand']}: geen afmetingen")
        per_clip.append({"bestand": clip["bestand"],
                         "stereo": clip["stereo"] or None,
                         "poolstreken": {"boven": boven, "onder": onder},
                         "gevuld": "niet vast te stellen"})
    zonder = [c["bestand"] for c in per_clip if not c["poolstreken"]["boven"]]
    return {
        "status": "gevonden" if len(zonder) < len(per_clip) else "niet vast te stellen",
        "clips": per_clip,
        "zonder_afmetingen": zonder,
        "reden": ("De beeldafmetingen ontbreken in de kop; de poolstreken zijn niet aan "
                  "te wijzen." if len(zonder) == len(per_clip) else
                  "Of de poolstreken met beeld gevuld zijn, vraagt een blik op de "
                  "boven- en onderkant."),
        "bewijs": bewijs,
        "bron": "Spherical Video V2 (sthd: stereostand) en de beeldafmetingen",
        "functie": "beoordeel_boven_onder",
    }


# ---------------------------------------------------------------------------
# 805: Geluid ruimtelijk
# ---------------------------------------------------------------------------

def koppel_ruimtelijk_geluid(bron) -> dict:
    """805 — Koppel ruimtelijk geluid aan de beelden.

    Ruimtelijk (meeslepend) geluid draagt in de geluidsdoos een eigen merkteken: de doos
    ``SA3D`` (Spatial Audio). Is die aanwezig, dan is het spoor ruimtelijk te koppelen.
    Ontbreekt de doos, dan is het aantal kanalen het enige houvast: meer dan twee kanalen
    wijst op een ruimtelijk spoor, maar of het werkelijk ruimtelijk is, is dan niet met
    zekerheid vast te stellen. Twee kanalen en geen merkteken betekent: gewoon stereo,
    niet ruimtelijk.
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "koppel_ruimtelijk_geluid",
            "Geen bolbestand onder de ingang; ruimtelijk geluid is niet vast te stellen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        ruimtelijk = clip["spatial_audio"] or (clip["kanalen"] or 0) > 2
        bewijs.append(f"{clip['bestand']}: kanalen={clip['kanalen'] or '-'}, "
                      f"SA3D={'ja' if clip['spatial_audio'] else 'nee'}")
        per_clip.append({"bestand": clip["bestand"],
                         "kanalen": clip["kanalen"],
                         "ruimtelijk_gemeld": clip["spatial_audio"],
                         "ruimtelijk": ruimtelijk})
    ruimtelijke = [c["bestand"] for c in per_clip if c["ruimtelijk"]]
    return {
        "status": "gevonden" if ruimtelijke else "niet vast te stellen",
        "clips": per_clip,
        "ruimtelijk": ruimtelijke,
        "reden": ("" if ruimtelijke else
                  "Geen SA3D-doos en niet meer dan twee kanalen gevonden; of het geluid "
                  "ruimtelijk is, is niet vast te stellen."),
        "bewijs": bewijs,
        "bron": ("Spherical Video/geluidsspecificatie (doos SA3D) en het "
                 "kanaalaantal in de geluidsdoos"),
        "functie": "koppel_ruimtelijk_geluid",
    }


# ---------------------------------------------------------------------------
# 806: Vertoning op bril
# ---------------------------------------------------------------------------

def bereid_bril_export_voor(bron) -> dict:
    """806 — Bereid naast de gewone versie een export voor een kijkbril voor.

    Een kijkbril wil een bol met de juiste projectie en, voor diepte, een stereospoor.
    Deze functie leest uit de metagegevens welke projectie en welke stereostand er zijn
    en meldt of een bril-export mogelijk is. Welke instellingen een bepaald toestel
    wil (beeldverhouding, oogafstand) staat niet in het bestand; die moeten worden
    meegegeven. Draagt een bestand geen bolmetagegevens, dan is een bril-export niet
    vast te stellen.
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "bereid_bril_export_voor",
            "Geen bolbestand onder de ingang; er is geen versie voor een kijkbril voor "
            "te bereiden.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        bol = _heeft_bol(clip)
        stereo = clip["stereo"] or ""
        bewijs.append(f"{clip['bestand']}: projectie={clip['projectie'] or '-'}, "
                      f"stereo={stereo or '-'}")
        per_clip.append({
            "bestand": clip["bestand"],
            "geschikt": bol,
            "projectie": clip["projectie"] or None,
            "stereo": stereo or None,
            "let_op": ("" if "stereo" in stereo or "mono" not in stereo and stereo else
                       "bron is mono; de meeste kijkbrillen willen stereo, dus dit "
                       "vraagt een keuze.") if stereo else "",
        })
    geschikt = [c["bestand"] for c in per_clip if c["geschikt"]]
    return {
        "status": "gevonden" if geschikt else "niet vast te stellen",
        "clips": per_clip,
        "geschikt": geschikt,
        "reden": ("" if geschikt else
                  "Geen van de bestanden draagt bolmetagegevens; een export voor een "
                  "kijkbril is niet vast te stellen."),
        "let_op": ("De instellingen voor een bepaald toestel (beeldverhouding, "
                   "oogafstand) staan niet in het bestand; geef die mee."),
        "bewijs": bewijs,
        "bron": "de bolmetagegevens (projectie en stereostand)",
        "functie": "bereid_bril_export_voor",
    }


# ---------------------------------------------------------------------------
# 807: Nabijheid van objecten
# ---------------------------------------------------------------------------

def markeer_nabije_objecten(bron) -> dict:
    """807 — Markeer de objecten dicht bij de camera voor afstandcorrectie.

    Wat dicht bij de camera staat, laat zich niet uit de metagegevens aflezen; dat
    vraagt een blik op het beeld. Wat deze functie wel doet, is het gebied aanwijzen
    waar zulke objecten in een equirectangulaire bol terechtkomen (de randen en de
    onderkant, waar de nabije ruimte in uitwaaiert) en per clip de projectie melden,
    zodat de monteur gericht kan kijken. Zonder bol is er niets aan te wijzen.
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "markeer_nabije_objecten",
            "Geen bolbestand onder de ingang; er zijn geen nabije objecten aan te wijzen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        gebieden = []
        if clip["projectie_ruw"] == "equi":
            gebieden = ["onderste poolstreek (onderkant statief)",
                        "beeldranden links en rechts (rond de 180°-lijn)"]
        bewijs.append(f"{clip['bestand']}: {clip['projectie'] or 'geen bol'}")
        per_clip.append({"bestand": clip["bestand"],
                         "projectie": clip["projectie"] or None,
                         "aandachtsgebieden": gebieden,
                         "objecten": "niet vast te stellen"})
    met_bol = [c for c in per_clip if c["projectie"]]
    return {
        "status": "gevonden" if met_bol else "niet vast te stellen",
        "clips": per_clip,
        "reden": ("" if met_bol else
                  "Geen van de bestanden draagt bolmetagegevens; de nabije objecten zijn "
                  "niet aan te wijzen."),
        "let_op": ("Welke objecten werkelijk dichtbij staan, is alleen aan de "
                   "beeldpixels te zien; uit de metagegevens is dat niet vast te stellen."),
        "bewijs": bewijs,
        "bron": "de bolmetagegevens (equirectangulaire projectie)",
        "functie": "markeer_nabije_objecten",
    }


# ---------------------------------------------------------------------------
# 808: Stabilisatie in de bol
# ---------------------------------------------------------------------------

def stabiliseer_in_bol(bron) -> dict:
    """808 — Stabiliseer de beweging van de camera in de bol.

    Of een opname al in de camera gestabiliseerd is, staat niet als vast veld in het
    bestand. Wat wel te vinden is, is een spoor met sensor- of gyrogegevens (bij GoPro
    een GPMF-spoor met de naam ``gpmd``, bij Insta360 in het bestand zelf). Deze functie
    zoekt zo'n spoor: is het er, dan is er grond om later in de montage te stabiliseren.
    Ontbreekt het, dan is niet vast te stellen of stabilisatie nodig of al gebeurd is.
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "stabiliseer_in_bol",
            "Geen bolbestand onder de ingang; stabilisatie is niet vast te stellen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        pad = Path(clip["pad"])
        kop = _lees_kop(pad)
        heeft_gyro = (b"gpmd" in kop or pad.suffix.lower() == ".360"
                      or (pad.with_suffix(".gyro").exists()))
        bewijs.append(f"{clip['bestand']}: 'gpmd'/gyrospoor="
                      + ("ja" if heeft_gyro else "nee"))
        per_clip.append({"bestand": clip["bestand"],
                         "sensor_spoor": heeft_gyro,
                         "al_gestabiliseerd": "niet vast te stellen"})
    met_spoor = [c["bestand"] for c in per_clip if c["sensor_spoor"]]
    return {
        "status": "gevonden" if met_spoor else "niet vast te stellen",
        "clips": per_clip,
        "met_sensor_spoor": met_spoor,
        "reden": ("" if met_spoor else
                  "Geen sensor- of gyrospoor gevonden; of de opname al gestabiliseerd is "
                  "of stabilisatie nodig heeft, is niet vast te stellen."),
        "let_op": ("Of het beeld al in de camera is gladgestreken, staat niet in het "
                   "bestand; dat zie je aan het beeld."),
        "bewijs": bewijs,
        "bron": "GoPro GPMF-spoor ('gpmd') en de eigen sensorgegevens van het merk",
        "functie": "stabiliseer_in_bol",
    }


# ---------------------------------------------------------------------------
# 809: Statiefafdruk
# ---------------------------------------------------------------------------

def markeer_statiefafdruk(bron) -> dict:
    """809 — Markeer de afdruk van het statief in de bol voor correctie.

    Het statief onder de camera verschijnt in een equirectangulaire bol in de onderste
    poolstreek. Of het er werkelijk staat en hoe groot het is, zie je aan het beeld;
    deze functie wijst de onderste strook aan (de onderste zesde deel van de rijen, waar
    de pool samenkomt) zodat de monteur gericht kan kijken en een nadop kan plaatsen.
    Zonder afmetingen is er geen strook aan te wijzen.
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "markeer_statiefafdruk",
            "Geen bolbestand onder de ingang; er is geen statiefafdruk aan te wijzen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        strook = None
        if clip["breedte"] and clip["hoogte"]:
            derde = round(clip["hoogte"] / 6)
            strook = f"rijen {clip['hoogte'] - derde}-{clip['hoogte']}"
        bewijs.append(f"{clip['bestand']}: onderste strook={strook or '-'}")
        per_clip.append({"bestand": clip["bestand"],
                         "onderkant": strook,
                         "statiefafdruk": "niet vast te stellen"})
    zonder = [c["bestand"] for c in per_clip if not c["onderkant"]]
    return {
        "status": "gevonden" if len(zonder) < len(per_clip) else "niet vast te stellen",
        "clips": per_clip,
        "zonder_afmetingen": zonder,
        "reden": ("De beeldafmetingen ontbreken; de onderste strook is niet aan te "
                  "wijzen." if len(zonder) == len(per_clip) else
                  "Of het statief werkelijk in beeld staat, vraagt een blik op de "
                  "onderkant."),
        "bewijs": bewijs,
        "bron": "de bolmetagegevens (equirectangulaire poolstreek) en de beeldafmetingen",
        "functie": "markeer_statiefafdruk",
    }


# ---------------------------------------------------------------------------
# 810: Kleine schermversies
# ---------------------------------------------------------------------------

def maak_kleine_schermversies(bron, fov_graden: float = 90.0) -> dict:
    """810 — Bereid korte uitsneden van de bol voor gewone schermen voor.

    Een gewoon scherm kan een bol niet tonen; je knipt er een vlakke (rechtlijnige)
    uitsnede uit. Deze functie rekent per clip het pixelvenster van zo'n uitsnede uit de
    beeldafmetingen en de meegegeven kijkhoek uit: een uitsnede met een kijkhoek van
    ``fov_graden`` beslaat op de evenaar ``fov_graden`` van de 360 graden breedte. Hoe
    kort de uitsnede moet zijn en waar hij precies begint, is een montagekeuze en wordt
    niet aangenomen. Zonder afmetingen of zonder bol is er niets uit te rekenen.
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "maak_kleine_schermversies",
            "Geen bolbestand onder de ingang; er zijn geen uitsneden te bereiden.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        uitsnede = None
        if _heeft_bol(clip):
            uitsnede = _vlakke_uitsnede(clip["breedte"], clip["hoogte"], fov_graden)
        bewijs.append(f"{clip['bestand']}: "
                      + (f"uitsnede {uitsnede['breedte']}×{uitsnede['hoogte']}"
                         if uitsnede else "geen bol of geen afmetingen"))
        per_clip.append({"bestand": clip["bestand"],
                         "projectie": clip["projectie"] or None,
                         "uitsnede": uitsnede,
                         "duur": "montagekeuze (niet aangenomen)"})
    met_uitsnede = [c for c in per_clip if c["uitsnede"]]
    return {
        "status": "gevonden" if met_uitsnede else "niet vast te stellen",
        "clips": per_clip,
        "reden": ("" if met_uitsnede else
                  "Geen gestikte bol met afmetingen gevonden; er is geen uitsnede uit te "
                  "rekenen."),
        "let_op": ("Het venster gaat uit van een uitsnede in het midden op de evenaar; "
                   "het echte uitknippen en de lengte zijn montagekeuzes."),
        "bewijs": bewijs,
        "bron": ("de bolmetagegevens en de beeldafmetingen; de rekenregel "
                 "pixels = breedte × kijkhoek / 360"),
        "functie": "maak_kleine_schermversies",
    }


# ---------------------------------------------------------------------------
# 811: Kleurcorrectie rondom
# ---------------------------------------------------------------------------

def trek_kleur_gelijk(bron) -> dict:
    """811 — Trek kleur en belichting rondom de bol gelijk.

    Twee lenzen zien het licht net anders, waardoor er rond de bol een kleur- of
    helderheidsverschil kan zitten. Dat verschil meet je aan de beeldpixels; deze functie
    leest alleen welke kleurinformatie er in het bestand staat (de projectie en, als die
    er is, de kleurdoos ``colr``) en meldt dat het gelijktrekken zelf een blik op het
    beeld vraagt. Zonder materiaal is er niets te melden.
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "trek_kleur_gelijk",
            "Geen bolbestand onder de ingang; kleur en belichting zijn niet te "
            "beoordelen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        pad = Path(clip["pad"])
        kop = _lees_kop(pad)
        heeft_colr = b"colr" in kop
        bewijs.append(f"{clip['bestand']}: projectie={clip['projectie'] or '-'}, "
                      f"kleurdoos={'ja' if heeft_colr else 'nee'}")
        per_clip.append({"bestand": clip["bestand"],
                         "projectie": clip["projectie"] or None,
                         "kleurinformatie": heeft_colr,
                         "gelijkmatigheid": "niet vast te stellen"})
    met_bol = [c for c in per_clip if c["projectie"]]
    return {
        "status": "gevonden" if met_bol else "niet vast te stellen",
        "clips": per_clip,
        "reden": ("" if met_bol else
                  "Geen van de bestanden draagt bolmetagegevens; er is niets om gelijk "
                  "te trekken."),
        "let_op": ("Het kleur- en helderheidsverschil tussen de lenzen meet je aan de "
                   "beeldpixels; uit de metagegevens is het niet vast te stellen."),
        "bewijs": bewijs,
        "bron": "de bolmetagegevens en de kleurdoos colr in de MP4-kop",
        "functie": "trek_kleur_gelijk",
    }


# ---------------------------------------------------------------------------
# 812: Meelezen van kijker
# ---------------------------------------------------------------------------

def registreer_kijkgedrag(bron, metingen: dict | None = None) -> dict:
    """812 — Leg de kijkrichtingen van proefkijkers vast voor verbetering.

    Waar proefkijkers tijdens het kijken naartoe keken, is meettelemetrie uit een
    kijkprogramma of een bril; die staat niet in het bolbestand zelf. Deze functie neemt
    een meegegeven ``metingen``-dict over (bijvoorbeeld per clip een lijst met
    kijkrichtingen in graden) en legt dat naast de clips. Is er geen meting meegegeven en
    bevat het materiaal die ook niet, dan is het kijkgedrag niet vast te stellen — er
    wordt geen richting verzonnen.
    """
    velden = _overzicht(bron)
    metingen = {str(k): v for k, v in (metingen or {}).items()}
    if not velden and not metingen:
        return _niet_vast_te_stellen(
            "registreer_kijkgedrag",
            "Geen bolbestand en geen metingen meegegeven; het kijkgedrag staat niet in "
            "de bestanden en is dus niet vast te stellen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    if not metingen:
        return _niet_vast_te_stellen(
            "registreer_kijkgedrag",
            "Geen metingen meegegeven; kijkrichtingen van kijkers komen uit een "
            "kijkprogramma of bril en staan niet in het bolbestand.",
            [c["bestand"] for c in velden])
    gekoppeld = []
    for clip in velden:
        naam = clip["bestand"]
        gekoppeld.append({"bestand": naam,
                          "metingen": metingen.get(naam, metingen.get("alle", []))})
    return {
        "status": "gevonden",
        "clips": gekoppeld,
        "herkomst": "aangeleverde metingen",
        "aantal_metingen": len(metingen),
        "reden": "",
        "bewijs": [f"{sleutel}: {waarde}" for sleutel, waarde in sorted(metingen.items())],
        "bron": "een meegegeven meetbestand uit een kijkprogramma of bril (niet in het "
                "bolbestand zelf)",
        "functie": "registreer_kijkgedrag",
    }


# ---------------------------------------------------------------------------
# 813: Bolresolutie bewaken
# ---------------------------------------------------------------------------

def bewaak_bolresolutie(bron, vereiste_per_graad: float | None = None) -> dict:
    """813 — Bewaak de resolutie van de bol voor het beoogde vertoon.

    Uit de beeldafmetingen volgt hoeveel pixels er per lengtegraad zijn
    (``breedte / 360``); dat is de fijnheid waarmee de bol getoond kan worden. Deze
    functie rekent dat per clip uit en, als er een vereist aantal pixels per graad is
    meegegeven, vergelijkt het ermee. Zonder eis wordt er geen norm aangenomen: hoeveel
    pixels een bepaald toestel nodig heeft, staat niet in het bestand.
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "bewaak_bolresolutie",
            "Geen bolbestand onder de ingang; de resolutie is niet vast te stellen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        per_graad = None
        if clip["breedte"]:
            per_graad = round(clip["breedte"] / 360.0, 3)
        voldoet = None
        if per_graad is not None and vereiste_per_graad:
            voldoet = per_graad >= vereiste_per_graad
        bewijs.append(f"{clip['bestand']}: {clip['breedte']}×{clip['hoogte']}, "
                      f"{per_graad or '-'} px/°")
        per_clip.append({"bestand": clip["bestand"], "breedte": clip["breedte"],
                         "hoogte": clip["hoogte"], "pixels_per_graad": per_graad,
                         "voldoet_aan_eis": voldoet})
    zonder = [c["bestand"] for c in per_clip if not c["breedte"]]
    kan_vergelijken = vereiste_per_graad is not None and len(zonder) < len(per_clip)
    return {
        "status": "gevonden" if len(zonder) < len(per_clip) else "niet vast te stellen",
        "clips": per_clip,
        "zonder_afmetingen": zonder,
        "vereiste_per_graad": vereiste_per_graad,
        "voldoet": ([c["bestand"] for c in per_clip if c["voldoet_aan_eis"]]
                    if kan_vergelijken else None),
        "reden": ("De beeldafmetingen ontbreken; de resolutie is niet vast te stellen."
                  if len(zonder) == len(per_clip) else
                  ("" if kan_vergelijken else
                   "Geen vereiste per graad meegegeven; of de resolutie genoeg is voor "
                   "het beoogde vertoon, is niet vast te stellen (hangt af van het "
                   "toestel).")),
        "let_op": ("Hoeveel pixels per graad een toestel nodig heeft, staat niet in het "
                   "bestand; geef die eis mee."),
        "bewijs": bewijs,
        "bron": "de beeldafmetingen (pixels per graad = breedte / 360)",
        "functie": "bewaak_bolresolutie",
    }


# ---------------------------------------------------------------------------
# 814: Overgangen in de bol
# ---------------------------------------------------------------------------

def bereid_bolovergangen_voor(bron) -> dict:
    """814 — Bereid vloeiende overgangen tussen bolopnames voor.

    Een overgang tussen twee bolopnames begint in de ene opname en eindigt in de andere;
    de lengte en de kijkrichting van zo'n overgang zijn montagekeuzes. Wat deze functie
    wel doet, is de bolopnames op naam en stand in de juiste volgorde zetten en per paar
    de beginkijkrichting melden, zodat de monteur de overgang gericht kan leggen. Zonder
    opnames is er geen reeks om overgangen tussen te maken.
    """
    velden = _overzicht(bron)
    opnames = [c for c in velden if _heeft_bol(c)]
    if not opnames:
        return _niet_vast_te_stellen(
            "bereid_bolovergangen_voor",
            "Geen bolopname onder de ingang; er zijn geen overgangen tussen te maken.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    opnames.sort(key=lambda c: c["bestand"].lower())
    paren, bewijs = [], []
    for eerste, tweede in zip(opnames, opnames[1:]):
        paren.append({"van": eerste["bestand"], "naar": tweede["bestand"],
                      "kijkrichting_van": eerste["kijkrichting"],
                      "kijkrichting_naar": tweede["kijkrichting"]})
        bewijs.append(f"{eerste['bestand']} → {tweede['bestand']}")
    return {
        "status": "gevonden",
        "opnames": [c["bestand"] for c in opnames],
        "overgangen": paren,
        "reden": "",
        "let_op": ("De lengte en de vorm van de overgang zijn montagekeuzes en worden "
                   "niet aangenomen; de stand helpt alleen de richting te kiezen."),
        "bewijs": bewijs,
        "bron": "de bolmetagegevens (de stand per opname)",
        "functie": "bereid_bolovergangen_voor",
    }


# ---------------------------------------------------------------------------
# 815: Meerdere standpunten
# ---------------------------------------------------------------------------

def koppel_standpunten(bron) -> dict:
    """815 — Koppel verschillende standpunten in de ruimte aan een rondleiding.

    Elk(e) bolopname kijkt in een bepaalde richting; die beginkijkrichting is het
    'standpunt' van de opname. Deze functie leest die standpunten en koppelt de opnames
    tot een rondleiding: gelijke kijkrichtingen komen bij elkaar, de reeks wordt op naam
    geordend. Ontbreekt de stand, dan is het standpunt onbekend en wordt het als zodanig
    gemeld; er wordt geen richting aangenomen.
    """
    opnames = [c for c in _overzicht(bron) if _heeft_bol(c)]
    if not opnames:
        return _niet_vast_te_stellen(
            "koppel_standpunten",
            "Geen bolopname onder de ingang; er zijn geen standpunten te koppelen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    opnames.sort(key=lambda c: c["bestand"].lower())
    standpunten: dict[str, list[str]] = {}
    zonder, bewijs = [], []
    for clip in opnames:
        stand = clip["kijkrichting"]
        if stand:
            sleutel = f"yaw {round(stand['yaw'])}°, pitch {round(stand['pitch'])}°"
        else:
            sleutel = "onbekend standpunt"
            zonder.append(clip["bestand"])
        standpunten.setdefault(sleutel, []).append(clip["bestand"])
        bewijs.append(f"{clip['bestand']}: {sleutel}")
    return {
        "status": "gevonden",
        "rondleiding": [c["bestand"] for c in opnames],
        "standpunten": {k: v for k, v in sorted(standpunten.items())},
        "onbekend_standpunt": zonder,
        "reden": ("" if len(zonder) < len(opnames) else
                  "Geen van de opnames draagt een stand; de standpunten zijn niet vast te "
                  "stellen."),
        "bewijs": bewijs,
        "bron": "de bolmetagegevens (de stand per opname als standpunt)",
        "functie": "koppel_standpunten",
    }


# ---------------------------------------------------------------------------
# 816: Bolcamera uitleesprofiel
# ---------------------------------------------------------------------------

def bolcamera_uitleesprofiel(bron=None, model: str = "") -> dict:
    """816 — Een vast uitleesprofiel per bolcameramodel om het innemen te versnellen.

    Het profiel zegt welke mappen en bestandsvormen je van dit model verwacht, zodat de
    inname meteen de juiste bestanden meeneemt. Is er een kaart of bestandslijst
    meegegeven (``bron``), dan leiden we het profiel af uit wat er werkelijk staat — dat
    is het betrouwbaarste bewijs. Anders wordt het model aan een merk gekoppeld (Insta360
    bij ``.insv``, GoPro Max bij ``.360``). Een onbekend model zonder kaart is niet vast
    te stellen.
    """
    paden = _paden(bron)
    if paden:
        extensies = sorted({p.suffix.lower() for p in paden if p.suffix})
        gevonden = [f["naam"] for f in BOL_FORMATEN
                    if any(e in f["extensies"] for e in extensies)]
        heeft_bol = any(_heeft_bol(_bol_velden(p)) for p in _media_paden(bron))
        if gevonden or heeft_bol:
            if heeft_bol and not gevonden:
                gevonden = [BOL_FORMATEN[2]["naam"]]
            return {
                "status": "gevonden",
                "model": model or None,
                "formaten": gevonden,
                "extensies": extensies,
                "twee_lenzen": any(f["twee_lenzen"] for f in BOL_FORMATEN
                                   if f["naam"] in gevonden),
                "herkomst": "uit de kaart",
                "reden": "",
                "bewijs": ([f"bestandsvorm {e}" for e in extensies]
                           + [f"formaat: {n}" for n in gevonden]),
                "bron": "de eigen indeling van elk merk (.insv/.360/.mp4) en de "
                        "bolmetagegevens",
                "functie": "bolcamera_uitleesprofiel",
            }
    kaal = (model or "").strip().lower()
    formaat = None
    if kaal:
        if "insta" in kaal or "insv" in kaal or "one x" in kaal or "x3" in kaal:
            formaat = BOL_FORMATEN[0]
        elif "gopro" in kaal or "max" in kaal:
            formaat = BOL_FORMATEN[1]
        elif "theta" in kaal or "ricoh" in kaal:
            formaat = BOL_FORMATEN[2]
    if formaat is None:
        return _niet_vast_te_stellen(
            "bolcamera_uitleesprofiel",
            "Geen kaart meegegeven en het model niet aan een bolcameramerk te koppelen; "
            "het uitleesprofiel is niet vast te stellen.",
            [f"model '{model}'" if model else "geen model en geen kaart"])
    return {
        "status": "gevonden",
        "model": model,
        "formaten": [formaat["naam"]],
        "extensies": list(formaat["extensies"]),
        "twee_lenzen": formaat["twee_lenzen"],
        "herkomst": "uit het model",
        "reden": "",
        "bewijs": [f"model '{model}' gekoppeld aan {formaat['naam']}"],
        "bron": "de eigen indeling van elk merk (.insv/.360/.mp4)",
        "functie": "bolcamera_uitleesprofiel",
    }


# ---------------------------------------------------------------------------
# 817: Bolbeelden naar montage
# ---------------------------------------------------------------------------

#: De stappen om bolmateriaal in een montageprogramma te laden. De sleutels zijn de
#: programma's die de klant kan gebruiken; de waarde is de werkwijze. Bron: de eigen
#: importmogelijkheden van elk programma.
MONTAGE_STAPPEN: tuple[tuple[str, str], ...] = (
    ("premiere", "Importeer de bolbestanden via Media Browser; Premiere leest de "
                 "bolmetagegevens en toont het beeld als bol in een VR-reeks."),
    ("avid", "Bolmateriaal eerst naar een platte of equirectangulaire tussenversie "
             "brengen; Avid monteert bolbeelden niet native."),
    ("resolve", "Sleep de bestanden in de Media Pool; Resolve herkent de bolprojectie "
                "en toont het beeld als bol in een VR-scherm."),
    ("davinci", "Sleep de bestanden in de Media Pool; Resolve herkent de bolprojectie "
                "en toont het beeld als bol in een VR-scherm."),
    ("fcp", "Importeer de bolbestanden; Final Cut leest de bolmetagegevens en toont het "
            "beeld als bol."),
)


def bolbeelden_naar_montage(bron, programma: str = "") -> dict:
    """817 — Laad de bolbeelden direct in het montageprogramma van de klant.

    Verzamelt de mediabestanden en geeft per montageprogramma de stappen om ze te laden,
    met inachtneming van de eigenaardigheden van bolmateriaal (de projectie moet bekend
    zijn, anders toont het programma een platgerekt beeld). Is het programma niet bekend
    of meegegeven, dan wordt de algemene werkwijze gegeven en gezegd dat de specifieke
    stappen dan niet vast te stellen zijn.
    """
    media = _media_paden(bron)
    if not media:
        return _niet_vast_te_stellen(
            "bolbeelden_naar_montage",
            "Geen mediabestand onder de ingang; er valt niets in te laden.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    kaal = (programma or "").strip().lower()
    stap = next((tekst for naam, tekst in MONTAGE_STAPPEN if naam == kaal), "")
    if not stap:
        stap = ("Laad de hele bolmap in het montageprogramma en controleer dat de "
                "bolprojectie herkend wordt; zonder die herkenning toont het beeld "
                "platgerekt.")
    heeft_bol = any(_heeft_bol(_bol_velden(p)) for p in media)
    return {
        "status": "gevonden",
        "programma": programma or None,
        "clips": sorted(p.name for p in media),
        "aantal": len(media),
        "stappen": [stap],
        "bolprojectie_bekend": heeft_bol,
        "reden": ("" if kaal in {naam for naam, _ in MONTAGE_STAPPEN} else
                  "Het programma is niet bekend; alleen de algemene werkwijze is te "
                  "geven."),
        "let_op": ("" if heeft_bol else
                   "Geen van de bestanden draagt bolmetagegevens; het programma kan het "
                   "beeld dan platgerekt tonen."),
        "bewijs": [f"{len(media)} mediabestand(en)"] + [f"bijv. {media[0].name}"],
        "bron": "de eigen importmogelijkheden van elk montageprogramma",
        "functie": "bolbeelden_naar_montage",
    }


# ---------------------------------------------------------------------------
# 818: Kleine bestandsversies
# ---------------------------------------------------------------------------

def bewaar_kleine_bestandsversie(bron) -> dict:
    """818 — Houd lichtere versies naast de originelen voor snelle montage.

    Naast het originele bolbestand kan een lichtere versie staan (een proxy in een
    ``proxy``-map, of een bestand met ``_proxy``/``_lr`` in de naam en dezelfde stam).
    Deze functie zoekt die lichtere versies en koppelt ze aan het origineel met dezelfde
    stam, zodat een monteur met de lichte versie kan werken terwijl het origineel
    onaangeroerd blijft. Wordt er geen lichte versie gevonden, dan meldt de functie dat;
    de indeling verschilt per merk en wordt niet aangenomen.
    """
    paden = _paden(bron)
    if not paden:
        return _niet_vast_te_stellen(
            "bewaar_kleine_bestandsversie",
            "Geen bestand onder de ingang; er zijn geen originelen om een lichte versie "
            "naast te houden.",
            [])
    lichte_mappen = {"proxy", "proxy's", "lowres", "preview"}
    lichte_markeringen = ("_proxy", "_lr", "_low", "_preview")
    originelen, lichte = [], []
    for pad in _media_paden(bron):
        delen = [deel.lower() for deel in pad.parts]
        naam = pad.stem.lower()
        is_licht = (any(m in delen for m in lichte_mappen)
                    or any(naam.endswith(m) or m in naam for m in lichte_markeringen))
        (lichte if is_licht else originelen).append(pad)
    op_stam = {p.stem.lower(): p.name for p in lichte}
    koppels, zonder = [], []
    for origineel in originelen:
        stam = origineel.stem.lower()
        treffer = op_stam.get(stam) or next(
            (naam for s, naam in op_stam.items() if s.startswith(stam)), None)
        if treffer:
            koppels.append({"origineel": origineel.name, "lichte_versie": treffer})
        else:
            zonder.append(origineel.name)
    if not originelen and not lichte:
        return _niet_vast_te_stellen(
            "bewaar_kleine_bestandsversie",
            "Geen mediabestand onder de ingang; er zijn geen originelen om een lichte "
            "versie naast te houden.",
            [f"{len(paden)} bestand(en) bekeken"])
    return {
        "status": "gevonden" if lichte else "niet vast te stellen",
        "koppels": koppels,
        "zonder_lichte_versie": sorted(zonder),
        "aantal_lichte": len(lichte),
        "reden": ("" if lichte else
                  "Geen proxy-map of lichte versie gevonden; deze opnames hebben geen "
                  "(herkenbare) lichte versie."),
        "bewijs": ([f"{p.name} in lichte map" for p in lichte]
                   + [f"{o} zonder lichte versie" for o in sorted(zonder)]),
        "bron": "de eigen proxy-indeling van elk merk en de naamgeving (_proxy/_lr)",
        "functie": "bewaar_kleine_bestandsversie",
    }


# ---------------------------------------------------------------------------
# 819: Bolarchief
# ---------------------------------------------------------------------------

def bol_archiefprofiel(bron, bewaartermijn: str | None = None) -> dict:
    """819 — Geef bolopnames een vast archiefprofiel met bewaartermijn.

    Stelt het archiefprofiel samen uit de bestandsvormen die op de kaart staan, samen met
    de bolprojectie (die hoort bij het materiaal) en het advies om de originelen én de
    bolmetagegevens bij elkaar te bewaren en van een controlesom te voorzien. De
    bewaartermijn is een afspraak met de klant, geen eigenschap van het materiaal (zie
    ``NOG_NA_TE_GAAN``); is er geen termijn meegegeven, dan is die niet vast te stellen.
    """
    paden = _paden(bron)
    if not paden:
        return _niet_vast_te_stellen(
            "bol_archiefprofiel",
            "Geen bestand onder de ingang; er is geen materiaal om een archiefprofiel "
            "voor te maken.",
            [])
    extensies = sorted({p.suffix.lower() for p in paden if p.suffix})
    projecties = sorted({v["projectie"] for v in _overzicht(bron) if v["projectie"]})
    return {
        "status": "gevonden",
        "bestandsvormen": extensies,
        "projecties": projecties,
        "bewaartermijn": bewaartermijn if bewaartermijn else None,
        "advies": ("Bewaar de originele bolbestanden samen met hun bolmetagegevens; die "
                   "horen bij elkaar.",
                   "Maak van elk bestand een controlesom (bijvoorbeeld SHA-256) en "
                   "bewaar die bij het archief.",
                   "Zet de bewaartermijn vast met de klant voordat je iets opruimt."),
        "reden": ("" if bewaartermijn else
                  "Geen bewaartermijn meegegeven; die is een klantafspraak en niet uit "
                  "het materiaal vast te stellen."),
        "bewijs": [f"{len(paden)} bestand(en)"] + [f"vorm {e}" for e in extensies]
                  + [f"projectie {p}" for p in projecties],
        "bron": "archiefbeleid (bewaartermijn) en de bolmetagegevens (projectie)",
        "functie": "bol_archiefprofiel",
    }


# ---------------------------------------------------------------------------
# 820: Toegankelijkheid
# ---------------------------------------------------------------------------

def bereid_toegankelijke_versie_voor(bron, fov_graden: float = 90.0) -> dict:
    """820 — Bereid een gewone schermversie voor wie geen bril gebruikt.

    Wie geen kijkbril heeft, ziet een bol platgerekt; daarom maak je een gewone,
    vlakke schermversie. Deze functie rekent per bolopname het pixelvenster van die
    vlakke versie uit (in het midden op de evenaar) en meldt dat het bijschrift en de
    gesproken beschrijving apart moeten worden aangeleverd — die staan niet in het
    beeld. Zonder afmetingen of zonder bol is er niets te bereiden.
    """
    velden = _overzicht(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "bereid_toegankelijke_versie_voor",
            "Geen bolbestand onder de ingang; er is geen toegankelijke versie voor te "
            "bereiden.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        uitsnede = None
        if _heeft_bol(clip):
            uitsnede = _vlakke_uitsnede(clip["breedte"], clip["hoogte"], fov_graden)
        bewijs.append(f"{clip['bestand']}: "
                      + (f"vlakke versie {uitsnede['breedte']}×{uitsnede['hoogte']}"
                         if uitsnede else "geen bol of geen afmetingen"))
        per_clip.append({"bestand": clip["bestand"],
                         "projectie": clip["projectie"] or None,
                         "vlakke_versie": uitsnede,
                         "bijschrift": "apart aan te leveren (niet in het beeld)",
                         "gesproken_beschrijving": "apart aan te leveren (niet in het "
                                                   "beeld)"})
    met_versie = [c for c in per_clip if c["vlakke_versie"]]
    return {
        "status": "gevonden" if met_versie else "niet vast te stellen",
        "clips": per_clip,
        "reden": ("" if met_versie else
                  "Geen gestikte bol met afmetingen gevonden; er is geen gewone "
                  "schermversie uit te rekenen."),
        "let_op": ("Bijschrift en gesproken beschrijving staan niet in het beeld en "
                   "moeten apart worden aangeleverd."),
        "bewijs": bewijs,
        "bron": "de bolmetagegevens en de beeldafmetingen",
        "functie": "bereid_toegankelijke_versie_voor",
    }


# ---------------------------------------------------------------------------
# De optietabel en weergave
# ---------------------------------------------------------------------------

#: De twintig opties van groep AP met per rij de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (801, "Beeldbol samenvoegen", "voeg_beeldbol_samen"),
    (802, "Naden verbergen", "beoordeel_naden"),
    (803, "Beeldstand van kijker", "bewaar_kijkrichting"),
    (804, "Boven en onder", "beoordeel_boven_onder"),
    (805, "Geluid ruimtelijk", "koppel_ruimtelijk_geluid"),
    (806, "Vertoning op bril", "bereid_bril_export_voor"),
    (807, "Nabijheid van objecten", "markeer_nabije_objecten"),
    (808, "Stabilisatie in de bol", "stabiliseer_in_bol"),
    (809, "Statiefafdruk", "markeer_statiefafdruk"),
    (810, "Kleine schermversies", "maak_kleine_schermversies"),
    (811, "Kleurcorrectie rondom", "trek_kleur_gelijk"),
    (812, "Meelezen van kijker", "registreer_kijkgedrag"),
    (813, "Bolresolutie bewaken", "bewaak_bolresolutie"),
    (814, "Overgangen in de bol", "bereid_bolovergangen_voor"),
    (815, "Meerdere standpunten", "koppel_standpunten"),
    (816, "Bolcamera uitleesprofiel", "bolcamera_uitleesprofiel"),
    (817, "Bolbeelden naar montage", "bolbeelden_naar_montage"),
    (818, "Kleine bestandsversies", "bewaar_kleine_bestandsversie"),
    (819, "Bolarchief", "bol_archiefprofiel"),
    (820, "Toegankelijkheid", "bereid_toegankelijke_versie_voor"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de opties van groep AP."""
    regels = ["360-graden- en immersief ecosysteem (500-boek 801-820)", "",
              f"{'NR':>3}  {'FUNCTIE':<34} TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {functie:<34} {titel}")
    regels += ["", "Bolformaten:"]
    for formaat in BOL_FORMATEN:
        regels.append(f"  {formaat['naam']}")
    regels += ["", "Nog na te gaan (staat niet in een tabel; nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)
