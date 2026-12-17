"""Het Panasonic-camera-ecosysteem: opties 721-740 uit het 500-boek.

Panasonic draait niet om één bestandsformaat maar om *twee* eigen werelden die je
bij de inname uit elkaar moet houden:

* **P2** (de professionele kaart). Daar staat één map ``CONTENTS`` met daarin zes
  vaste mappen — ``VIDEO``, ``AUDIO``, ``CLIP``, ``ICON``, ``PROXY`` en ``VOICE`` —
  plus een bestand ``LASTCLIP.TXT`` ernaast. Elk mediabestand draagt een eigen
  clipnummer van zes tekens (bijvoorbeeld ``0009E7``); alle bestanden van één clip
  delen dat nummer. Het beeld is OP-Atom MXF (beeld en elke geluidstrack in een eigen
  bestand), de clipbeschrijving staat als XML in ``CLIP``. Bron: Panasonic
  P2-handleiding (``handlingp2.pdf``), het Ingex-project (``P2_structure.html``) en de
  Apple Final Cut Pro-documentatie over P2.
* **Lumix** (de verbruikers- en hybridecamera's). Die schrijven foto's en films onder
  ``DCIM/<nummer>_PANA`` met namen als ``P1000001.JPG`` (``.RW2`` voor RAW, ``.MP4``
  of ``.MOV`` voor film). Bron: Panasonic Lumix-handleidingen en de
  ondersteuningspagina over het lezen van de kaart op een pc.

Wat deze module **wel** uit het echte materiaal haalt, is wat er in de kaartstructuur
en in de bestandskoppen staat: de zes P2-mappen, het gedeelde clipnummer, de XML-
velden in ``CLIP/*.XML`` (``Codec``, ``FrameRate``, ``StartTimecode``, ``ActiveLine``,
``ActivePixel``, ``ISOSensitivity``, ``CaptureGamma``, ``CaptureGamut``, ``ModelName``),
de kop van de mediabestanden en een ingebedde metadata-XML in Lumix MP4's.

Wat deze module **niet** doet: verzinnen. Panasonic heeft zijn eigen logcurve (V-Log /
V-Log L) en zijn eigen profielnamen, maar de *getallen* daarvan staan in Panasonic's
"V-Log/V-Gamut Reference Manual" en niet in de bestanden; die schrijven we dus niet
op. Waar een veldnaam niet met zekerheid vaststaat, of waar een gegeven (firmware-
updatelijst, exacte sensorgrootte) niet uit de kaart te halen is, zegt de functie dat
met zoveel woorden en staat het in :data:`NOG_NA_TE_GAAN` — nooit stil gokken.

De nummers tussen haakjes zijn de opties uit het 500-boek.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Constanten: de kennis waarop de functies steunen
# ---------------------------------------------------------------------------

#: De map waarin een P2-kaart alles zet, en de zes mappen daaronder.
P2_CONTENTS = "contents"
P2_MAPPEN = ("video", "audio", "clip", "icon", "proxy", "voice")
#: P2 legt een bestand met het laatst beschreven clipnummer naast CONTENTS.
P2_LAATSTE_CLIP = "lastclip.txt"

#: Elk mediabestand van één clip deelt de eerste zes tekens van zijn naam.
P2_CLIP_ID_LENGTE = 6

#: Lumix stopt alles onder DCIM in een genummerde map die eindigt op _PANA.
LUMIX_DCIM_MAP = "dcim"
LUMIX_MAP_ACHTERVOEGSEL = "_pana"
#: Lumix-namen: P (sRGB) of _ (AdobeRGB) + zeven cijfers + de vorm.
LUMIX_NAAM = re.compile(r"^[p_]\d{7}\.(jpg|jpeg|rw2|mp4|mov)$", re.IGNORECASE)

#: De codenaam in het ``Codec``-veld van een P2-clipXML begint met één van deze
#: stukken tekst; daaruit volgt de codcfamilie. De sleutel is het stuk tekst, de
#: waarde de leesbare naam, of het een long-GOP-vorm is (die kun je niet zonder
#: beeldverlies knippen) en de bron waar de benaming vandaan komt.
CODEC_FAMILIES: tuple[dict, ...] = (
    {"stuk": "AVC-I", "naam": "AVC-Intra", "long_gop": False,
     "bron": "Apple Final Cut Pro, Panasonic P2 Card Format Specifications (AVC-Intra)"},
    {"stuk": "AVC-Intra", "naam": "AVC-Intra", "long_gop": False,
     "bron": "Apple Final Cut Pro, Panasonic P2 Card Format Specifications (AVC-Intra)"},
    {"stuk": "AVC-LongG", "naam": "AVC-LongG", "long_gop": True,
     "bron": "Panasonic AG-serie handleidingen (AVC-LongG long-GOP)"},
    {"stuk": "DVCPRO HD", "naam": "DVCPRO HD", "long_gop": False,
     "bron": "Apple Final Cut Pro, Panasonic P2 Card Format Specifications (DVCPRO HD)"},
    {"stuk": "DVCPROHD", "naam": "DVCPRO HD", "long_gop": False,
     "bron": "Apple Final Cut Pro, Panasonic P2 Card Format Specifications (DVCPRO HD)"},
    {"stuk": "DVCPRO50", "naam": "DVCPRO 50", "long_gop": False,
     "bron": "Apple Final Cut Pro, Panasonic P2 Card Format Specifications (DVCPRO 50)"},
    {"stuk": "DVCPRO", "naam": "DVCPRO", "long_gop": False,
     "bron": "Apple Final Cut Pro, Panasonic P2 Card Format Specifications (DVCPRO)"},
    {"stuk": "H265", "naam": "H.265/HEVC (long-GOP)", "long_gop": True,
     "bron": "Panasonic Semi-Pro XML-voorbeeld (Codec H265_420_LongGOP)"},
    {"stuk": "HEVC", "naam": "H.265/HEVC (long-GOP)", "long_gop": True,
     "bron": "Panasonic Semi-Pro XML-voorbeeld (Codec H265_420_LongGOP)"},
    {"stuk": "AVC", "naam": "H.264/AVC", "long_gop": True,
     "bron": "Panasonic Semi-Pro XML-voorbeeld (AVC LongGOP)"},
    {"stuk": "DV", "naam": "DV", "long_gop": False,
     "bron": "Apple Final Cut Pro, Panasonic P2 Card Format Specifications (DV)"},
)

#: De V-Log-waarden die in het ``CaptureGamma``-veld kunnen staan. Panasonic schrijft
#: "V-Log" (VariCam en grote bodies) of "V-Log L" (12 stops op de kleinere). Beide
#: gebruiken dezelfde curve; het verschil zit in het aantal stops, niet in de vorm.
#: Bron: Panasonic V-Log/V-Gamut Reference Manual en de Lumix-handleidingen.
VLOG_WAARDEN = ("v-log", "v-logl", "v-log l", "vlog")

#: De rasters die uit het ``ActivePixel``×``ActiveLine``-veld volgen, met de leesbare
#: naam. Dit is het *beeldformaat*, niet de sensorgrootte: die laatste staat niet in
#: de kaart. Bron: velden uit het Panasonic Semi-Pro/P2 clipXML.
RASTERS: tuple[dict, ...] = (
    {"pixels": (4096, 2160), "naam": "4K DCI (4096×2160)"},
    {"pixels": (3840, 2160), "naam": "UHD 4K (3840×2160)"},
    {"pixels": (2048, 1080), "naam": "2K DCI (2048×1080)"},
    {"pixels": (1920, 1080), "naam": "Full HD (1920×1080)"},
    {"pixels": (1280, 720), "naam": "HD (1280×720)"},
    {"pixels": (1280, 960), "naam": "4:3 SD-verhouding (1280×960)"},
    {"pixels": (720, 576), "naam": "SD PAL (720×576)"},
    {"pixels": (720, 480), "naam": "SD NTSC (720×480)"},
)

#: Vanaf welke ISO het zin heeft de ruis bij inname te beoordelen. Panasonic schrijft
#: de gebruikte ISO in ``ISOSensitivity``. De drempel is een werkadvies, geen harde
#: grens; de reden staat erbij.
RUIS_ISO_DREMPEL = 3200

#: De vaste uitleesprofielen per model-familie. "mappen" zijn de P2-mappen die je in
#: deze volgorde leest; "volgtijdigheid" beschrijft waarom. Bron: de P2-indeling
#: (CONTENTS met zes mappen) en de praktijk dat CLIP de clipbeschrijving draagt en
#: VIDEO/AUDIO de essence — lees CLIP daarom eerst.
UITLEESPROFIELEN: tuple[dict, ...] = (
    {"familie": "P2 (professioneel: VariCam, AJ-, AG-serie)",
     "mappen": ("clip", "video", "audio", "voice", "icon", "proxy"),
     "kernen": ("contents",),
     "volgtijdigheid": "CLIP eerst: daar staat de clipbeschrijving waarmee je de "
                       "rest aan de juiste clip koppelt.",
     "bron": "Panasonic P2 handling guide (CONTENTS met zes vaste mappen)"},
    {"familie": "Lumix (hybride en verbruiker)",
     "mappen": ("dcim",),
     "kernen": ("dcim",),
     "volgtijdigheid": "Alles staat onder DCIM/<nummer>_PANA; lees in één keer.",
     "bron": "Panasonic Lumix-handleidingen (DCIM/100_PANA met P-namen)"},
)

#: De vaste archiefprofielen per kaartwereld. De bewaartermijn is een instelling van
#: het huis en geen eigenschap van het bestand; daarom is ze hier een vaste keuze met
#: de reden erbij en niet uit de kaart gelezen.
ARCHIEFPROFIELEN: tuple[dict, ...] = (
    {"naam": "P2 (OP-Atom MXF met clipXML)",
     "bewaar_jaren": 10,
     "waarom": "OP-Atom beeld en geluid staan in aparte bestanden; zonder de "
               "clipXML in CLIP is de samenhang zoek, dus bewaar de hele CONTENTS-map.",
     "bijzonderheid": "Nooit losse MXF's uit CONTENTS halen."},
    {"naam": "Lumix (MP4/MOV, DCIM)",
     "bewaar_jaren": 5,
     "waarom": "De film is één zelfstandig bestand; de mapstructuur is alleen de "
               "oorsprong en hoeft niet bewaard te blijven.",
     "bijzonderheid": "De .RW2-foto's horen bij dezelfde dag en blijven erbij."},
)

#: Wat ik niet in een tabel durf te zetten, met de reden. Nooit gokken: een verzonnen
#: curvewaarde of veldnaam laat materiaal verdwijnen of verkleuren.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderwerp": "De getallen van de V-Log- en V-Log L-curve",
     "waarom": "Die staan in Panasonic's 'V-Log/V-Gamut Reference Manual Rev.1.0' en "
               "niet in de bestanden. Uit de kaart is alleen de *naam* van de curve "
               "te halen (CaptureGamma), niet de curve zelf. Daarom melden we de naam "
               "en niet een code- of IRE-waarde."},
    {"onderwerp": "De exacte veldnaam van het firmwareversienummer in de clipXML",
     "waarom": "De Semi-Pro/P2-XML draagt een Device-blok met ModelName; een "
               "eenduidige, nagerekende veldnaam voor de firmwareversie heb ik niet in "
               "een bron gevonden. De functie probeert enkele voor de hand liggende "
               "namen en zegt eerlijk 'niet gevonden' als geen ervan bestaat."},
    {"onderwerp": "De exacte veldnaam van het beeldstijl-/PhotoStyle-veld",
     "waarom": "In de Semi-Pro-XML is CaptureGamma wél nagerekend; een los veld "
               "'PhotoStyle' met Panasonic's profielnamen (Cinelike D, Like709, ...) "
               "staat niet met zekerheid vast. We lezen CaptureGamma/CaptureGamut en "
               "vatten die als stijl op."},
    {"onderwerp": "De volledige firmware-updatelijst per Panasonic-model",
     "waarom": "Panasonic publiceert die niet als narekenbaar bestand in de kaart. De "
               "functie vergelijkt met een lijst die de aanroeper aanlevert; een "
               "ingebouwde lijst is er niet, en die wordt dus ook niet verzonnen."},
    {"onderwerp": "De fysieke sensorgrootte (Micro Four Thirds, full frame) uit de kaart",
     "waarom": "De clipXML noemt het actieve raster (ActivePixel×ActiveLine), niet de "
               "sensorafmeting. Volledig beeld en uitsnede zijn alleen als *raster* te "
               "onderscheiden, niet als sensorgrootte in millimeters."},
)


# ---------------------------------------------------------------------------
# Hulpfuncties: kaart lezen en velden uit de clipXML halen
# ---------------------------------------------------------------------------

def _lees_kop(pad: str | Path, lengte: int = 262144) -> bytes:
    """Lees het eerste stuk van een bestand; een onleesbaar bestand geeft leeg terug."""
    try:
        with Path(pad).open("rb") as bestand:
            return bestand.read(lengte)
    except OSError:
        return b""


def _scan_kaart(bron: str | Path, max_diepte: int = 6):
    """Loop de kaart door: mappen (klein, met '/' gescheiden), bestanden en extensies."""
    map_ = Path(bron)
    mappen: list[str] = []
    bestanden: list[Path] = []
    basis = map_.resolve()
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
        bestanden.append(pad)
    return mappen, bestanden


def _vind_contents(bron: Path) -> "Path | None":
    """Zoek de P2-map CONTENTS (hoofdletterongevoelig) op of onder de kaart."""
    if bron.is_dir() and bron.name.casefold() == P2_CONTENTS:
        return bron
    for deel in sorted(bron.rglob("*")):
        if deel.is_dir() and deel.name.casefold() == P2_CONTENTS:
            return deel
    return None


def _is_lumix_kaart(mappen: list[str]) -> bool:
    """Herkent een Lumix-kaart aan de DCIM/<nummer>_PANA-mapstructuur."""
    return any(deel.startswith(LUMIX_DCIM_MAP) for deel in mappen) and any(
        deel.split("/")[-1].endswith(LUMIX_MAP_ACHTERVOEGSEL) for deel in mappen)


def _is_panasonic_kaart(bron: Path) -> "tuple[bool, str, list[str]]":
    """Is dit (vermoedelijk) een Panasonic-kaart, en waaraan zie je dat?

    Geeft ``(waar, wereld, bewijs)``. ``wereld`` is ``'p2'`` of ``'lumix'``. Het bewijs
    is een lijst leesbare regels; de functie gokt niet op de merknaam in een bestand
    maar op de mappenstructuur die Panasonic voorschrijft.
    """
    mappen, _ = _scan_kaart(bron)
    bewijs: list[str] = []
    contents = _vind_contents(bron)
    if contents is not None:
        bewijs.append(f"map '{contents.name}' met een P2-indeling gevonden")
        aanwezig = {m.name.casefold() for m in contents.iterdir() if m.is_dir()}
        gevonden = [m for m in P2_MAPPEN if m in aanwezig]
        bewijs.append("P2-mappen: " + (", ".join(gevonden) if gevonden else "geen"))
        if (contents.parent / "LASTCLIP.TXT").is_file() or \
           (contents.parent / P2_LAATSTE_CLIP).is_file():
            bewijs.append("LASTCLIP.TXT naast CONTENTS")
        return True, "p2", bewijs
    if _is_lumix_kaart(mappen):
        bewijs.append("DCIM met een _PANA-map gevonden")
        return True, "lumix", bewijs
    return False, "", ["geen CONTENTS-map en geen DCIM/_PANA-map gevonden"]


#: Een eenvoudige XML-ontleder: elk blad-element ``<Tag>waarde</Tag>`` wordt een
#: sleutel/waarde-paar. We gebruiken geen XML-bibliotheek omdat de Panasonic-XML een
#: eigen naamruimte draagt en we alleen veldwaarden nodig hebben, geen boom.
_XML_VELD = re.compile(r"<([A-Za-z0-9_:\-]+)(?:\s[^>]*)?>([^<]*)</\1>")


def _xml_velden(tekst: str) -> dict[str, str]:
    """Haal alle bladvelden ``<Tag>waarde</Tag>`` uit een stuk XML-tekst.

    Bij gelijke tags wint de laatste; de waarde wordt van spaties ontdaan. Dit is
    genoeg voor de enkelvoudige velden die Panasonic in de clipbeschrijving zet.
    """
    velden: dict[str, str] = {}
    for tag, waarde in _XML_VELD.findall(tekst or ""):
        velden[tag] = waarde.strip()
    return velden


def _ingebedde_xml(kop: bytes) -> str:
    """Zoek een ingebedde clipmetadata-XML in een bestandskop (Lumix MP4/MOV).

    Lumix schrijft de Semi-Pro-metadata als platte XML-tekst *in* het bestand; in de
    kop is die als tekst terug te vinden aan de wortel ``<ClipMain``. Wordt niets
    gevonden, dan is er niets om te lezen — en dat zeggen we ook.
    """
    for wortel in (b"<ClipMain", b"<P2Main"):
        i = kop.find(wortel)
        if i >= 0:
            einde = kop.find(b"</ClipMain>", i)
            if einde < 0:
                einde = kop.find(b"</P2Main>", i)
            stuk = kop[i:einde + 32] if einde >= 0 else kop[i:]
            return stuk.decode("utf-8", "ignore")
    return ""


def _lees_clipbeschrijvingen(bron: Path) -> list[dict]:
    """Lees de clipbeschrijvingen van een kaart.

    Voor P2: elk ``CONTENTS/CLIP/*.XML``. Voor Lumix: de metadata die in de MP4/MOV-
    kop is ingebed. Elke beschrijving wordt ``{'bestand', 'clip_id', 'velden'}``.
    """
    uit: list[dict] = []
    _, bestanden = _scan_kaart(bron)
    for pad in bestanden:
        naam = pad.name.casefold()
        if naam.endswith(".xml") and pad.parent.name.casefold() == "clip":
            tekst = pad.read_text(encoding="utf-8", errors="ignore")
            uit.append({"bestand": pad.name, "clip_id": _clip_id(pad.name),
                        "velden": _xml_velden(tekst)})
        elif pad.suffix.casefold() in (".mp4", ".mov"):
            tekst = _ingebedde_xml(_lees_kop(pad))
            if tekst:
                uit.append({"bestand": pad.name, "clip_id": _clip_id(pad.name),
                            "velden": _xml_velden(tekst)})
    return uit


def _clip_id(naam: str) -> str:
    """Het gedeelde clipnummer (eerste zes tekens) van een P2-/Lumix-bestandsnaam."""
    stam = Path(str(naam)).stem
    return stam[:P2_CLIP_ID_LENGTE].upper() if len(stam) >= P2_CLIP_ID_LENGTE else stam.upper()


def _kies(velden: dict, *namen: str):
    """De eerste waarde die onder één van deze veldnamen bestaat, anders ``None``."""
    for naam in namen:
        waarde = velden.get(naam)
        if waarde not in (None, ""):
            return waarde
    return None


def _codecfamilie(codec: str) -> "dict | None":
    """Welke codcfamilie hoort bij dit ``Codec``-veld? Langste treffer wint."""
    boven = (codec or "").upper()
    treffers = [f for f in CODEC_FAMILIES if f["stuk"].upper() in boven]
    if not treffers:
        return None
    return max(treffers, key=lambda f: len(f["stuk"]))


def _per_clip(items: list[dict]) -> dict[str, list[dict]]:
    """Groepeer items op hun ``clip_id``."""
    uit: dict[str, list[dict]] = {}
    for item in items:
        uit.setdefault(item.get("clip_id", ""), []).append(item)
    return uit


# ---------------------------------------------------------------------------
# 721: Panasonic-profielen herkennen — model en beeldprofiel per clip koppelen
# ---------------------------------------------------------------------------

def herken_panasonic_profielen(bron: str | Path) -> dict:
    """721 — Herken de vaste beeldprofielen van Panasonic-camera's en koppel ze.

    Leest per clip het ``ModelName`` (welk toestel) en, als ze er staan, het gamma
    (``CaptureGamma``) en de kleurruimte (``CaptureGamut``). Die drie samen zijn het
    'beeldprofiel' dat bij de clip hoort en dat de kleurbehandeling bepaalt. Staat er
    geen bruikbare beschrijving, dan meldt de functie dat — een profiel verzinnen zou
    de kleurbehandeling bederven.
    """
    pad = Path(bron).expanduser()
    waar, wereld, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs,
                "reden": "Geen P2-CONTENTS-map en geen Lumix-DCIM/_PANA-map gevonden; "
                         "dit is met de kaartstructuur niet als Panasonic te herkennen.",
                "profielen": [], "functie": "herken_panasonic_profielen"}
    profielen: list[dict] = []
    for beschrijving in _lees_clipbeschrijvingen(pad):
        velden = beschrijving["velden"]
        model = _kies(velden, "ModelName")
        gamma = _kies(velden, "CaptureGamma")
        gamut = _kies(velden, "CaptureGamut")
        profielen.append({"clip_id": beschrijving["clip_id"], "model": model,
                          "gamma": gamma, "gamut": gamut,
                          "volledig": bool(model and (gamma or gamut))})
    compleet = [p for p in profielen if p["volledig"]]
    if compleet:
        tekst = (f"{len(compleet)} clip(s) met een volledig profiel (model + gamma/"
                 "kleurruimte).")
    elif profielen:
        tekst = ("Clipbeschrijvingen gevonden, maar zonder bruikbaar gamma- of "
                 "kleurruimteveld; het beeldprofiel is niet vast te stellen.")
    else:
        tekst = "Geen clipbeschrijvingen met profielvelden gevonden."
    return {"status": "herkend" if compleet else ("onbekend" if profielen else
                                                  "geen_beschrijving"),
            "wereld": wereld, "bewijs": bewijs, "profielen": profielen,
            "tekst": tekst, "functie": "herken_panasonic_profielen"}


# ---------------------------------------------------------------------------
# 722: V-Log herkennen — apart markeren voor de kleurbehandeling
# ---------------------------------------------------------------------------

def herken_vlog(bron: str | Path) -> dict:
    """722 — Markeer Panasonic-opnames in V-Log of V-Log L apart.

    Panasonic zet de gebruikte curve in het ``CaptureGamma``-veld van de clip-
    beschrijving. Staat daar "V-Log" of "V-Log L", dan moet die clip een eigen,
    logaritmische kleurbehandeling krijgen in plaats van de gewone. Alleen de *naam*
    van de curve komt uit het bestand; de curvegetallen staan in Panasonic's
    Reference Manual en worden hier niet verzonnen.
    """
    pad = Path(bron).expanduser()
    waar, _, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs,
                "reden": "Geen Panasonic-kaartstructuur; V-Log is hier niet te bepalen.",
                "vlog": [], "gewoon": [], "functie": "herken_vlog"}
    vlog, gewoon, onbekend = [], [], []
    for beschrijving in _lees_clipbeschrijvingen(pad):
        gamma = (_kies(beschrijving["velden"], "CaptureGamma") or "").strip()
        item = {"clip_id": beschrijving["clip_id"], "gamma": gamma or None}
        if not gamma:
            onbekend.append(item)
        elif gamma.casefold() in VLOG_WAARDEN:
            item["curve"] = ("V-Log L (12 stops)" if "l" in gamma.casefold().replace("-", "")
                             else "V-Log")
            vlog.append(item)
        else:
            gewoon.append(item)
    if vlog:
        tekst = (f"{len(vlog)} clip(s) in V-Log/V-Log L; apart houden voor de "
                 "logaritmische kleurbehandeling.")
    elif onbekend and not gewoon:
        tekst = ("Geen CaptureGamma-veld gevonden; V-Log is met deze bestanden niet "
                 "vast te stellen.")
    else:
        tekst = "Geen V-Log-opnames gevonden."
    return {"status": "vlog" if vlog else ("onbekend" if onbekend and not gewoon
                                           else "geen_vlog"),
            "vlog": vlog, "gewoon": gewoon, "onbekend": onbekend,
            "bewijs": bewijs, "tekst": tekst, "functie": "herken_vlog"}


# ---------------------------------------------------------------------------
# 723: Tijdcode bewaren — tijdcode en datum in de metadata
# ---------------------------------------------------------------------------

def bewaar_tijdcode(bron: str | Path) -> dict:
    """723 — Bewaar de tijdcode en datum uit de Panasonic-bestanden.

    De clipbeschrijving draagt ``StartTimecode`` (met ``TimecodeType``: drop of
    non-drop) en de opnamedatum (``StartDate``/``CreationDate``). Die horen bij het
    terugzoeken en bij het uitlijnen van los geluid. Ontbreekt een veld, dan blijft
    het leeg en wordt dat gezegd; er wordt geen tijdcode verzonnen.
    """
    pad = Path(bron).expanduser()
    waar, _, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs,
                "reden": "Geen Panasonic-kaartstructuur; tijdcode en datum zijn hier "
                         "niet te lezen.", "clips": [], "functie": "bewaar_tijdcode"}
    clips: list[dict] = []
    for beschrijving in _lees_clipbeschrijvingen(pad):
        velden = beschrijving["velden"]
        clips.append({"clip_id": beschrijving["clip_id"],
                      "start_tijdcode": _kies(velden, "StartTimecode"),
                      "tijdcode_soort": _kies(velden, "TimecodeType"),
                      "datum": _kies(velden, "StartDate", "CreationDate"),
                      "duur_frames": _kies(velden, "Duration")})
    met_tc = [c for c in clips if c["start_tijdcode"]]
    return {"status": "bewaard" if met_tc else "geen_tijdcode",
            "clips": clips, "aantal_met_tijdcode": len(met_tc), "bewijs": bewijs,
            "tekst": (f"{len(met_tc)} clip(s) met tijdcode en datum vastgelegd."
                      if met_tc else
                      "Geen StartTimecode-veld gevonden in de clipbeschrijvingen."),
            "functie": "bewaar_tijdcode"}


# ---------------------------------------------------------------------------
# 724: Panasonic kaarten spiegelen — twee kaarten naast elkaar leggen
# ---------------------------------------------------------------------------

def kaarten_spiegelen(kaart_a: list[str], kaart_b: list[str]) -> dict:
    """724 — Vergelijk twee gespiegelde kaarten en meld wat waar staat.

    Panasonic-camera's kunnen naar twee kaarten tegelijk schrijven (spiegelen) zodat
    bij uitval van één kaart niets verloren gaat. Deze functie vergelijkt twee
    inventarissen (lijsten clip-ID's of bestandsnamen): wat op beide staat is veilig
    gespiegeld, wat maar op één kaart staat verdient aandacht voordat de andere kaart
    wordt gewist.
    """
    set_a = {_clip_id(n) for n in kaart_a if str(n).strip()}
    set_b = {_clip_id(n) for n in kaart_b if str(n).strip()}
    beide = sorted(set_a & set_b)
    alleen_a = sorted(set_a - set_b)
    alleen_b = sorted(set_b - set_a)
    gespiegeld = bool(beide) and not alleen_a and not alleen_b
    if gespiegeld:
        tekst = f"Beide kaarten dragen dezelfde {len(beide)} clip(s); de spiegel klopt."
    elif alleen_a or alleen_b:
        tekst = (f"Verschil: {len(alleen_a)} clip(s) alleen op kaart A, "
                 f"{len(alleen_b)} alleen op kaart B. Wis geen kaart voordat dit klopt.")
    else:
        tekst = "Op geen van beide kaarten een clip gevonden."
    return {"status": "gespiegeld" if gespiegeld else "verschil",
            "beide": beide, "alleen_a": alleen_a, "alleen_b": alleen_b,
            "tekst": tekst, "functie": "kaarten_spiegelen"}


# ---------------------------------------------------------------------------
# 725: Menuprofiel bewaren — vaste menu-instellingen per model
# ---------------------------------------------------------------------------

def menuprofiel_bewaren(pad: str | Path, model: str, instellingen: dict) -> dict:
    """725 — Bewaar de vaste menu-instellingen van een model als profiel.

    Schrijft één JSON-regel per model weg in ``pad`` (een bestand). Zo is bij een
    volgende opname met hetzelfde model in één keer dezelfde beeldinstelling te
    herstellen. Een leeg model of zonder instellingen wordt geweigerd: dan zou er een
    leeg profiel ontstaan dat later een verkeerde look oplevert.
    """
    if not str(model).strip():
        return {"status": "geweigerd",
                "reden": "Geen model opgegeven; een profiel zonder model is niet terug "
                         "te vinden.", "functie": "menuprofiel_bewaren"}
    if not instellingen:
        return {"status": "geweigerd",
                "reden": "Geen instellingen opgegeven; een leeg profiel zou later een "
                         "verkeerde look geven.", "functie": "menuprofiel_bewaren"}
    bestand = Path(pad)
    bestand.parent.mkdir(parents=True, exist_ok=True)
    regel = {"model": str(model).strip(), "instellingen": dict(instellingen)}
    with bestand.open("a", encoding="utf-8") as uit:
        uit.write(json.dumps(regel, ensure_ascii=False) + "\n")
    return {"status": "bewaard", "model": regel["model"], "pad": str(bestand),
            "aantal_velden": len(instellingen), "functie": "menuprofiel_bewaren"}


def menuprofiel_lezen(pad: str | Path, model: str) -> dict:
    """725 — Lees het bewaarde menuprofiel van een model terug (laatste regel)."""
    bestand = Path(pad)
    kaal = str(model).strip().casefold()
    gevonden = None
    if bestand.is_file():
        for regel in bestand.read_text(encoding="utf-8").splitlines():
            if not regel.strip():
                continue
            try:
                record = json.loads(regel)
            except json.JSONDecodeError:
                continue
            if str(record.get("model", "")).casefold() == kaal:
                gevonden = record
    if gevonden is None:
        return {"status": "niet_gevonden", "model": model,
                "tekst": f"Voor model '{model}' is nog geen menuprofiel bewaard.",
                "functie": "menuprofiel_lezen"}
    return {"status": "gevonden", "model": gevonden["model"],
            "instellingen": gevonden["instellingen"], "functie": "menuprofiel_lezen"}


# ---------------------------------------------------------------------------
# 726: Audiosporen koppelen — meerdere geluidssporen aan de juiste clip
# ---------------------------------------------------------------------------

def audiosporen_koppelen(bron: str | Path) -> dict:
    """726 — Koppel de geluidssporen aan de juiste scene (clip).

    Op een P2-kaart staat elke geluidstrack in zijn eigen ``CONTENTS/AUDIO/*.MXF``; de
    bestanden van één clip delen het zes-tekens clipnummer. Deze functie groepeert ze
    per clipnummer, zodat de geluidssporen niet los van hun beeld raken. Zonder
    AUDIO-map zegt de functie dat er geen geluidssporen zijn.
    """
    pad = Path(bron).expanduser()
    _, bestanden = _scan_kaart(pad)
    audio = [b for b in bestanden
             if b.parent.name.casefold() == "audio" and b.suffix.casefold() == ".mxf"]
    per_clip = _per_clip([{"clip_id": _clip_id(b.name), "bestand": b.name} for b in audio])
    uit = {cid: sorted(item["bestand"] for item in items) for cid, items in per_clip.items()}
    return {"status": "gekoppeld" if uit else "geen_audio",
            "sporen_per_clip": dict(sorted(uit.items())),
            "aantal_sporen": len(audio), "aantal_clips": len(uit),
            "tekst": (f"{len(audio)} geluidsspoor(en) aan {len(uit)} clip(s) gekoppeld."
                      if uit else
                      "Geen CONTENTS/AUDIO-bestanden gevonden; er zijn geen losse "
                      "geluidssporen om te koppelen."),
            "functie": "audiosporen_koppelen"}


# ---------------------------------------------------------------------------
# 727: Panasonic lichte versies — proxy's naast de originelen
# ---------------------------------------------------------------------------

def lichte_versies(bron: str | Path) -> dict:
    """727 — Zet de lichte versies (proxy's) naast de originelen.

    Panasonic legt in ``CONTENTS/PROXY/*.MP4`` lichte MPEG-4-versies van de clips,
    met hetzelfde clipnummer als het origineel in ``CONTENTS/VIDEO``. Deze functie
    koppelt elke proxy aan zijn origineel, zodat een proxy nooit voor het origineel
    wordt aangezien en het snelle monteren niet ten koste gaat van het beeld.
    """
    pad = Path(bron).expanduser()
    _, bestanden = _scan_kaart(pad)
    proxy = [b for b in bestanden
             if b.parent.name.casefold() == "proxy" and b.suffix.casefold() == ".mp4"]
    origineel = {_clip_id(b.name) for b in bestanden
                 if b.parent.name.casefold() in ("video",) and b.suffix.casefold() == ".mxf"}
    koppels, zonder_origineel = [], []
    for p in sorted(proxy):
        cid = _clip_id(p.name)
        if cid in origineel:
            koppels.append({"clip_id": cid, "proxy": p.name})
        else:
            zonder_origineel.append(p.name)
    return {"status": "gekoppeld" if koppels else "geen_proxy",
            "koppels": koppels, "zonder_origineel": zonder_origineel,
            "aantal_proxy": len(proxy),
            "tekst": (f"{len(koppels)} lichte versie(s) aan een origineel gekoppeld."
                      if koppels else
                      "Geen CONTENTS/PROXY-bestanden gevonden; er zijn geen lichte "
                      "versies om te koppelen."),
            "functie": "lichte_versies"}


# ---------------------------------------------------------------------------
# 728: Panasonic lensgegevens — lenzen voor de kleurcorrectie
# ---------------------------------------------------------------------------

def lensgegevens(bron: str | Path) -> dict:
    """728 — Lees de gebruikte lenzen uit de bestanden, voor de kleurcorrectie.

    Een andere lens kan een andere kleurtekening geven; de kleurcorrectie is dus per
    lens net anders. Panasonic kan de lens in de clipmetadata vastleggen. Deze functie
    leest een lensveld als het er is en koppelt het aan de clip. Staat er geen
    lensinformatie, dan zegt de functie dat met zoveel woorden in plaats van een lens
    te verzinnen.
    """
    pad = Path(bron).expanduser()
    waar, _, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs, "lenzen": [],
                "reden": "Geen Panasonic-kaartstructuur; lensgegevens zijn hier niet te "
                         "lezen.", "functie": "lensgegevens"}
    lenzen: list[dict] = []
    for beschrijving in _lees_clipbeschrijvingen(pad):
        lens = _kies(beschrijving["velden"], "LensModel", "Lens", "LensName")
        lenzen.append({"clip_id": beschrijving["clip_id"], "lens": lens})
    met_lens = [l for l in lenzen if l["lens"]]
    return {"status": "gevonden" if met_lens else "niet_gevonden",
            "lenzen": lenzen, "bewijs": bewijs,
            "tekst": (f"{len(met_lens)} clip(s) met een lensvermelding."
                      if met_lens else
                      "Geen lensveld in de clipbeschrijvingen; de gebruikte lens is "
                      "met deze bestanden niet vast te stellen."),
            "functie": "lensgegevens"}


# ---------------------------------------------------------------------------
# 729: Firmware noteren — firmwareversie bij de opnames vastleggen
# ---------------------------------------------------------------------------

def firmware_noteren(bron: str | Path) -> dict:
    """729 — Leg de firmwareversie van de camera bij de opnames vast.

    De camera hoort zijn versie in de clipmetadata te zetten. Deze functie probeert de
    voor de hand liggende veldnamen en legt vast wat ze vindt. Vindt ze niets, dan
    meldt ze dat eerlijk: een verzonnen firmwareversie is erger dan geen.
    """
    pad = Path(bron).expanduser()
    waar, _, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs, "clips": [],
                "reden": "Geen Panasonic-kaartstructuur; de firmwareversie is hier niet "
                         "te lezen.", "functie": "firmware_noteren"}
    clips: list[dict] = []
    for beschrijving in _lees_clipbeschrijvingen(pad):
        versie = _kies(beschrijving["velden"],
                       "FirmwareVersion", "SoftwareVersion", "Version")
        clips.append({"clip_id": beschrijving["clip_id"], "firmware": versie})
    met_versie = [c for c in clips if c["firmware"]]
    return {"status": "vastgelegd" if met_versie else "niet_gevonden",
            "clips": clips, "bewijs": bewijs,
            "tekst": (f"{len(met_versie)} clip(s) met een firmwareversie."
                      if met_versie else
                      "Geen firmwareveld in de clipbeschrijvingen; de versie is met "
                      "deze bestanden niet vast te stellen."),
            "functie": "firmware_noteren"}


# ---------------------------------------------------------------------------
# 730: Panasonic vertraagde beelden — VFR/slow-motion apart houden
# ---------------------------------------------------------------------------

def vertraagde_beelden(bron: str | Path) -> dict:
    """730 — Herken opnames in vertraging (variabele framerate) en houd ze apart.

    Bij vertraagde beelden neemt de camera meer beelden op dan de tijdbasis waarin ze
    worden weggeschreven; het beeld gaat dan langzamer lopen. Panasonic legt in de
    clipbeschrijving de opnameframerate vast. Verschilt die van de weergaveframerate,
    dan is het een vertraagde of versnelde opname. Zonder dat verschil is er niets
    bijzonders en dat zegt de functie ook.
    """
    pad = Path(bron).expanduser()
    waar, _, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs, "vertraagd": [],
                "reden": "Geen Panasonic-kaartstructuur; vertraging is hier niet vast te "
                         "stellen.", "functie": "vertraagde_beelden"}
    vertraagd, gewoon, onbekend = [], [], []
    for beschrijving in _lees_clipbeschrijvingen(pad):
        velden = beschrijving["velden"]
        weergave = _kies(velden, "FrameRate")
        opname = _kies(velden, "RecordingFrameRate", "RecordFrameRate", "SensorFrameRate")
        item = {"clip_id": beschrijving["clip_id"], "weergave": weergave,
                "opname": opname}
        if not weergave:
            onbekend.append(item)
        elif opname and str(opname).casefold() != str(weergave).casefold():
            vertraagd.append(item)
        else:
            gewoon.append(item)
    if vertraagd:
        tekst = (f"{len(vertraagd)} clip(s) met een afwijkende opnameframerate; "
                 "vermoedelijk vertraagd/versneld — apart houden.")
    elif gewoon:
        tekst = "Geen vertraagde opnames gevonden; opname en weergave lopen gelijk."
    else:
        tekst = ("Geen framerate-veld in de clipbeschrijvingen; vertraging is met deze "
                 "bestanden niet vast te stellen.")
    return {"status": "vertraagd" if vertraagd else ("onbekend" if onbekend and not gewoon
                                                     else "geen_vertraging"),
            "vertraagd": vertraagd, "gewoon": gewoon, "onbekend": onbekend,
            "bewijs": bewijs, "tekst": tekst, "functie": "vertraagde_beelden"}


# ---------------------------------------------------------------------------
# 731: Sensorformaat labelen — volledig beeld en uitsneden
# ---------------------------------------------------------------------------

def sensorformaat_labelen(bron: str | Path) -> dict:
    """731 — Label volledig beeld en uitsneden op hun sensorformaat.

    Uit ``ActivePixel``×``ActiveLine`` volgt het werkelijke raster van elke clip; dat
    is het formaat waarop je uitsneden beoordeelt. Deze functie geeft het raster en de
    bijbehorende naam. De fysieke sensorgrootte (Micro Four Thirds, full frame) staat
    niet in de kaart en wordt dus niet gelabeld — dat zou gokken zijn.
    """
    pad = Path(bron).expanduser()
    waar, _, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs, "clips": [],
                "reden": "Geen Panasonic-kaartstructuur; het raster is hier niet te "
                         "lezen.", "functie": "sensorformaat_labelen"}
    clips: list[dict] = []
    for beschrijving in _lees_clipbeschrijvingen(pad):
        velden = beschrijving["velden"]
        pixel = _kies(velden, "ActivePixel")
        lijn = _kies(velden, "ActiveLine")
        naam = ""
        try:
            paar = (int(pixel), int(lijn))
            naam = next((r["naam"] for r in RASTERS if r["pixels"] == paar), "")
        except (TypeError, ValueError):
            paar = None
        clips.append({"clip_id": beschrijving["clip_id"], "active_pixel": pixel,
                      "active_line": lijn, "raster": naam,
                      "bijzonderheid": ("Bekend raster." if naam else
                                        ("Raster niet in de tabel." if paar else
                                         "Geen rasterveld."))})
    bekend = [c for c in clips if c["raster"]]
    return {"status": "gelabeld" if bekend else "niet_gevonden",
            "clips": clips, "bewijs": bewijs,
            "bijzonderheid": ("Alleen het raster is gelabeld, niet de fysieke "
                              "sensorgrootte; die staat niet in de kaart."),
            "tekst": (f"{len(bekend)} clip(s) op hun raster gelabeld."
                      if bekend else
                      "Geen ActivePixel/ActiveLine-veld gevonden; het raster is niet te "
                      "labelen."),
            "functie": "sensorformaat_labelen"}


# ---------------------------------------------------------------------------
# 732: Meerdere body's — beelden op model scheiden
# ---------------------------------------------------------------------------

def meerdere_bodies(bron: str | Path) -> dict:
    """732 — Scheid de beelden van meerdere Panasonic-body's op model.

    Werkt er meer dan één camera, dan hoort hun materiaal per model gescheiden te
    worden — een andere body kan een andere kleurtekening en een ander profiel hebben.
    Deze functie groepeert de clips op ``ModelName`` uit de clipbeschrijving.
    """
    pad = Path(bron).expanduser()
    waar, _, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs, "per_model": {},
                "reden": "Geen Panasonic-kaartstructuur; body's zijn hier niet te "
                         "scheiden.", "functie": "meerdere_bodies"}
    per_model: dict[str, list[str]] = {}
    onbekend: list[str] = []
    for beschrijving in _lees_clipbeschrijvingen(pad):
        model = _kies(beschrijving["velden"], "ModelName")
        if model:
            per_model.setdefault(model, []).append(beschrijving["clip_id"])
        else:
            onbekend.append(beschrijving["clip_id"])
    return {"status": "gescheiden" if len(per_model) > 1 else "een_body" if per_model
            else "niet_gevonden",
            "per_model": {k: sorted(v) for k, v in sorted(per_model.items())},
            "onbekend": onbekend, "bewijs": bewijs,
            "tekst": (f"{len(per_model)} model(len) gevonden; het materiaal is per body "
                      "gescheiden." if len(per_model) > 1 else
                      (f"Eén model gevonden: {next(iter(per_model))}." if per_model else
                       "Geen ModelName-veld in de clipbeschrijvingen.")),
            "functie": "meerdere_bodies"}


# ---------------------------------------------------------------------------
# 733: Panasonic ruisbeoordeling — bij hoge gevoeligheid
# ---------------------------------------------------------------------------

def ruisbeoordeling(bron: str | Path) -> dict:
    """733 — Beoordeel de ruis van Panasonic-opnames bij hoge gevoeligheid.

    Panasonic schrijft de gebruikte ISO in ``ISOSensitivity``. Boven een drempel
    (:data:`RUIS_ISO_DREMPEL`) is het verstandig de ruis bij inname te beoordelen, want
    hoge ISO gaat bij alle camera's ten koste van de ruis. De drempel is een werkadvies
    met de reden erbij, geen harde grens. Zonder ISO-veld zegt de functie dat.
    """
    pad = Path(bron).expanduser()
    waar, _, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs, "te_beoordelen": [],
                "reden": "Geen Panasonic-kaartstructuur; de ruis is hier niet te "
                         "beoordelen.", "functie": "ruisbeoordeling"}
    te_beoordelen, rustig, onbekend = [], [], []
    for beschrijving in _lees_clipbeschrijvingen(pad):
        iso = _kies(beschrijving["velden"], "ISOSensitivity", "ISO")
        item = {"clip_id": beschrijving["clip_id"], "iso": iso}
        try:
            iso_nr = int(str(iso).strip())
        except (TypeError, ValueError):
            iso_nr = None
        if iso_nr is None:
            onbekend.append(item)
        elif iso_nr >= RUIS_ISO_DREMPEL:
            te_beoordelen.append(item)
        else:
            rustig.append(item)
    return {"status": "te_beoordelen" if te_beoordelen else "rustig",
            "te_beoordelen": te_beoordelen, "rustig": rustig, "onbekend": onbekend,
            "drempel_iso": RUIS_ISO_DREMPEL, "bewijs": bewijs,
            "tekst": (f"{len(te_beoordelen)} clip(s) op of boven ISO "
                      f"{RUIS_ISO_DREMPEL}; beoordeel de ruis bij inname."
                      if te_beoordelen else
                      ("Geen hoge ISO gevonden." if rustig or onbekend else
                       "Geen ISOSensitivity-veld gevonden; de ruis is niet te beoordelen.")),
            "functie": "ruisbeoordeling"}


# ---------------------------------------------------------------------------
# 734: Beeldstijlen herkennen — koppelen aan de kleurbehandeling
# ---------------------------------------------------------------------------

def beeldstijlen_herkennen(bron: str | Path) -> dict:
    """734 — Herken de vaste beeldstijlen en koppel ze aan de kleurbehandeling.

    Panasonic legt zijn gamma en kleurruimte in ``CaptureGamma`` en ``CaptureGamut``
    vast. Daaruit volgt hoe een clip moet worden behandeld: gewoon (Rec.709),
    logaritmisch (V-Log/V-Log L) of iets anders. Deze functie groepeert de clips per
    stijl en geeft per stijl de behandeling. De precieze profielnamen (Cinelike D,
    Like709) staan niet met zekerheid in een nagerekend veld en worden dus niet
    verzonnen.
    """
    pad = Path(bron).expanduser()
    waar, _, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs, "per_stijl": {},
                "reden": "Geen Panasonic-kaartstructuur; beeldstijlen zijn hier niet te "
                         "herkennen.", "functie": "beeldstijlen_herkennen"}
    per_stijl: dict[str, dict] = {}
    bekend = False
    for beschrijving in _lees_clipbeschrijvingen(pad):
        velden = beschrijving["velden"]
        gamma = _kies(velden, "CaptureGamma")
        gamut = _kies(velden, "CaptureGamut")
        if gamma and gamma.strip().casefold() in VLOG_WAARDEN:
            behandeling = "logaritmisch: eerst normaliseren voor de kleurcorrectie"
            sleutel = (gamma.strip() or "log")
            bekend = True
        elif gamma:
            behandeling = "gewoon beeld: standaard kleurbehandeling"
            sleutel = gamma.strip()
            bekend = True
        else:
            behandeling = "onbekend: geen gamma-veld, niet om te zetten zonder gok"
            sleutel = "onbekend"
        vak = per_stijl.setdefault(sleutel, {"gamma": gamma, "gamut": gamut,
                                             "behandeling": behandeling, "clips": []})
        vak["clips"].append(beschrijving["clip_id"])
    return {"status": "herkend" if bekend else "niet_gevonden",
            "per_stijl": {k: {"gamma": v["gamma"], "gamut": v["gamut"],
                              "behandeling": v["behandeling"],
                              "clips": sorted(v["clips"])}
                          for k, v in sorted(per_stijl.items())},
            "bewijs": bewijs,
            "tekst": (f"{len(per_stijl)} beeldstijl(en) herkend en aan een behandeling "
                      "gekoppeld." if per_stijl else
                      "Geen gamma-/kleurruimteveld gevonden; geen beeldstijl te "
                      "herkennen."),
            "functie": "beeldstijlen_herkennen"}


# ---------------------------------------------------------------------------
# 735: Panasonic firmware melden — beschikbare updates
# ---------------------------------------------------------------------------

def firmware_updates_melden(model: str, huidige: str, beschikbaar) -> dict:
    """735 — Meld beschikbare firmware-updates voor een Panasonic-model.

    De beschikbare versies komen uit ``beschikbaar``: een lijst met versienummers (of
    dicts met een ``versie``-veld) die de aanroeper aanlevert. Er is *geen* ingebouwde
    updatelijst: Panasonic publiceert die niet in de kaart en we verzinnen hem niet.
    Zonder lijst meldt de functie dat er niets te vergelijken valt. ``huidige`` wordt
    op onderdelen vergeleken (1.10 is nieuwer dan 1.9).
    """
    def _delen(versie: str) -> "tuple[int, ...]":
        cijfers = re.findall(r"\d+", str(versie))
        return tuple(int(c) for c in cijfers)

    lijst = []
    for item in beschikbaar or []:
        versie = item.get("versie") if isinstance(item, dict) else item
        if versie:
            lijst.append(str(versie).strip())

    if not lijst:
        return {"status": "geen_lijst", "model": model, "huidige": huidige, "nieuwer": [],
                "reden": "Geen updatelijst aangeleverd; er is geen ingebouwde, "
                         "nagerekende lijst van Panasonic-firmwareversies. Niets te "
                         "melden zonder lijst.", "functie": "firmware_updates_melden"}

    nu = _delen(huidige)
    nieuwer = sorted((v for v in lijst if _delen(v) > nu), key=_delen)
    return {"status": "update_beschikbaar" if nieuwer else "bij",
            "model": model, "huidige": huidige, "nieuwer": nieuwer,
            "tekst": (f"{len(nieuwer)} nieuwere versie(s) voor {model}: "
                      f"{', '.join(nieuwer)}." if nieuwer else
                      f"{model} staat op de nieuwste bekende versie ({huidige})."),
            "functie": "firmware_updates_melden"}


# ---------------------------------------------------------------------------
# 736: Panasonic uitleesprofiel — vaste leesroute per model
# ---------------------------------------------------------------------------

def uitleesprofiel(model: str = "") -> dict:
    """736 — Geef het vaste uitleesprofiel per Panasonic-model.

    Welke mappen je in welke volgorde leest hangt van de kaartwereld af (P2 of Lumix),
    niet van het exacte model. Het model bepaalt alleen *welke* wereld: een P2-model
    (VariCam, AJ-, AG-serie) of een Lumix. Deze functie kiest het profiel en zegt bij
    welke woorden ze dat doet; is het model onbekend, dan geldt de veilige volgorde van
    de P2-indeling.
    """
    kaal = (model or "").strip().casefold()
    p2_woorden = ("varicam", "aj-", "aj_", "ag-", "ag_", "ak-", "ak_", "p2")
    lumix = any(k in kaal for k in ("lumix", "dc-", "dc_", "dmc", "gh", "s1", "s5",
                                    "g9", "g100", "gx"))
    if lumix:
        profiel = next(p for p in UITLEESPROFIELEN if p["familie"].startswith("Lumix"))
        gekozen = "lumix"
    elif any(k in kaal for k in p2_woorden):
        profiel = next(p for p in UITLEESPROFIELEN if p["familie"].startswith("P2"))
        gekozen = "p2"
    else:
        profiel = UITLEESPROFIELEN[0]
        gekozen = "onbekend (veilig: P2-indeling)"
    return {"status": "gekozen", "model": model, "wereld": gekozen,
            "familie": profiel["familie"], "mappen": profiel["mappen"],
            "volgtijdigheid": profiel["volgtijdigheid"], "bron": profiel["bron"],
            "tekst": (f"Uitleesprofiel voor '{model or 'onbekend'}': lees in deze "
                      f"volgorde {profiel['mappen']}. {profiel['volgtijdigheid']}"),
            "functie": "uitleesprofiel"}


# ---------------------------------------------------------------------------
# 737: Naar montage — de bestanden direct in de montagestructuur zetten
# ---------------------------------------------------------------------------

def naar_montage(bron: str | Path, doelmap: str | Path) -> dict:
    """737 — Zet de Panasonic-bestanden direct in de montagestructuur van de klant.

    De montage wil beeld, geluid en clipbeschrijving bij elkaar. Deze functie bouwt
    per clip de indeling die daarvoor nodig is: één map per clipnummer met het beeld,
    het geluid, de clipXML en de icon erin, en levert dat als *plan* (de paden die
    gemaakt zouden worden). Het plan wordt niet uitgevoerd; de aanroeper weet zo precies
    wat waar komt en kan niets kwijtraken.
    """
    pad = Path(bron).expanduser()
    _, bestanden = _scan_kaart(pad)
    inhoud = [b for b in bestanden
              if b.parent.name.casefold() in ("video", "audio", "clip", "icon", "proxy")]
    plan: list[dict] = []
    for b in sorted(inhoud, key=lambda p: (_clip_id(p.name), p.name)):
        sub = b.parent.name.casefold()
        plan.append({"clip_id": _clip_id(b.name), "soort": sub, "van": b.name,
                     "naar": str(Path(doelmap) / _clip_id(b.name) / b.name)})
    clips = sorted({p["clip_id"] for p in plan})
    return {"status": "plan" if plan else "leeg",
            "doelmap": str(doelmap), "plan": plan, "aantal_clips": len(clips),
            "tekst": (f"Plan voor {len(clips)} clip(s): elk in een eigen map onder "
                      f"{doelmap}." if plan else
                      "Geen mediabestanden gevonden; er is niets naar de montage te "
                      "zetten."),
            "functie": "naar_montage"}


# ---------------------------------------------------------------------------
# 738: Archiefprofiel — vast profiel met bewaartermijn
# ---------------------------------------------------------------------------

def archiefprofiel(bron: str | Path) -> dict:
    """738 — Geef het vaste archiefprofiel voor een Panasonic-kaart.

    Bepaalt de kaartwereld (P2 of Lumix) en geeft het bijbehorende archiefprofiel met
    de bewaartermijn en de reden. De bewaartermijn is een keuze van het huis en niet uit
    de kaart gelezen; ze staat daarom in de tabel met de motivatie erbij.
    """
    pad = Path(bron).expanduser()
    waar, wereld, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs,
                "reden": "Geen Panasonic-kaartstructuur; geen archiefprofiel te kiezen.",
                "functie": "archiefprofiel"}
    profiel = ARCHIEFPROFIELEN[0] if wereld == "p2" else ARCHIEFPROFIELEN[1]
    return {"status": "gekozen", "wereld": wereld, "profiel": profiel["naam"],
            "bewaar_jaren": profiel["bewaar_jaren"], "waarom": profiel["waarom"],
            "bijzonderheid": profiel["bijzonderheid"], "bewijs": bewijs,
            "tekst": (f"Archiefprofiel '{profiel['naam']}': bewaar "
                      f"{profiel['bewaar_jaren']} jaar. {profiel['waarom']}"),
            "functie": "archiefprofiel"}


# ---------------------------------------------------------------------------
# 739: Speciale opnamestanden — herkennen en apart houden
# ---------------------------------------------------------------------------

def speciale_opnamestanden(bron: str | Path) -> dict:
    """739 — Herken bijzondere opnamestanden en houd ze apart.

    Panasonic laat in de clipbeschrijving zien wát voor opname het is: een gewone
    opname (``DataSource`` 'SHOOTING'), een long-GOP-vorm die je niet zonder verlies
    kunt knippen, een proxy-only bestand, of een clip met losse spraakopname in VOICE.
    Deze functie kijkt naar het codec- en het databronveld en naar de mappen op de
    kaart, en zet de bijzondere gevallen apart in plaats van ze stil mee te nemen.
    """
    pad = Path(bron).expanduser()
    waar, _, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs, "bijzonder": [],
                "reden": "Geen Panasonic-kaartstructuur; opnamestanden zijn hier niet te "
                         "herkennen.", "functie": "speciale_opnamestanden"}
    mappen_lijst, _ = _scan_kaart(pad)
    mappen = {deel.split("/")[-1] for deel in mappen_lijst}
    bijzonder: list[dict] = []
    for beschrijving in _lees_clipbeschrijvingen(pad):
        velden = beschrijving["velden"]
        codec = _kies(velden, "Codec") or ""
        familie = _codecfamilie(codec)
        bron_veld = _kies(velden, "DataSource")
        redenen = []
        if familie and familie["long_gop"]:
            redenen.append("long-GOP: niet zonder beeldverlies te knippen")
        if bron_veld and bron_veld.strip().upper() not in ("SHOOTING", "RECORDING"):
            redenen.append(f"databron '{bron_veld}' in plaats van een gewone opname")
        if redenen:
            bijzonder.append({"clip_id": beschrijving["clip_id"], "codec": codec or None,
                              "redenen": redenen})
    if "voice" in mappen:
        bijzonder.append({"clip_id": "(kaart)", "redenen":
                          ["VOICE-map aanwezig: losse spraakopnames"]})
    if "proxy" in mappen and "video" not in mappen:
        bijzonder.append({"clip_id": "(kaart)", "redenen":
                          ["alleen PROXY, geen VIDEO: proxymateriaal zonder origineel"]})
    return {"status": "bijzonder" if bijzonder else "gewoon",
            "bijzonder": bijzonder, "bewijs": bewijs,
            "tekst": (f"{len(bijzonder)} bijzondere opnamestand(en) gevonden; apart "
                      "houden." if bijzonder else
                      "Geen bijzondere opnamestanden gevonden."),
            "functie": "speciale_opnamestanden"}


# ---------------------------------------------------------------------------
# 740: Wisselwerking met lenzen — het lensgebruik over de opnames volgen
# ---------------------------------------------------------------------------

def lenzen_wisselwerking(bron: str | Path) -> dict:
    """740 — Lees de gebruikte lenzen uit de bestanden en volg het lensgebruik.

    Waar 728 de lens per clip voor de kleurcorrectie vastlegt, kijkt deze functie naar
    het geheel: welke lenzen zijn gebruikt en in welke volgorde is gewisseld. Dat is van
    belang bij het gelijktrekken van kleur tussen lenzen. De functie leest het lensveld
    per clip en groepeert; zonder lensveld zegt ze dat ze niets kan volgen.
    """
    pad = Path(bron).expanduser()
    waar, _, bewijs = _is_panasonic_kaart(pad)
    if not waar:
        return {"status": "geen_panasonic", "bewijs": bewijs, "lenzen": {},
                "reden": "Geen Panasonic-kaartstructuur; het lensgebruik is hier niet te "
                         "volgen.", "functie": "lenzen_wisselwerking"}
    per_lens: dict[str, list[str]] = {}
    onbekend: list[str] = []
    for beschrijving in _lees_clipbeschrijvingen(pad):
        lens = _kies(beschrijving["velden"], "LensModel", "Lens", "LensName")
        if lens:
            per_lens.setdefault(lens, []).append(beschrijving["clip_id"])
        else:
            onbekend.append(beschrijving["clip_id"])
    return {"status": "gevolgd" if per_lens else "niet_gevonden",
            "lenzen": {k: sorted(v) for k, v in sorted(per_lens.items())},
            "onbekend": onbekend, "bewijs": bewijs,
            "tekst": (f"{len(per_lens)} lens(en) gebruikt over "
                      f"{sum(len(v) for v in per_lens.values())} clip(s)."
                      if per_lens else
                      "Geen lensveld in de clipbeschrijvingen; het lensgebruik is niet "
                      "te volgen."),
            "functie": "lenzen_wisselwerking"}


# ---------------------------------------------------------------------------
# Tabel en beschrijving
# ---------------------------------------------------------------------------

#: De twintig opties van groep AL met per rij de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (721, "Panasonic-profielen herkennen", "herken_panasonic_profielen"),
    (722, "V-log herkennen", "herken_vlog"),
    (723, "Tijdcode bewaren", "bewaar_tijdcode"),
    (724, "Panasonic kaarten spiegelen", "kaarten_spiegelen"),
    (725, "Menuprofiel bewaren", "menuprofiel_bewaren"),
    (726, "Audiosporen koppelen", "audiosporen_koppelen"),
    (727, "Panasonic lichte versies", "lichte_versies"),
    (728, "Panasonic lensgegevens", "lensgegevens"),
    (729, "Firmware noteren", "firmware_noteren"),
    (730, "Panasonic vertraagde beelden", "vertraagde_beelden"),
    (731, "Sensorformaat labelen", "sensorformaat_labelen"),
    (732, "Meerdere body's", "meerdere_bodies"),
    (733, "Panasonic ruisbeoordeling", "ruisbeoordeling"),
    (734, "Beeldstijlen herkennen", "beeldstijlen_herkennen"),
    (735, "Panasonic firmware melden", "firmware_updates_melden"),
    (736, "Panasonic uitleesprofiel", "uitleesprofiel"),
    (737, "Naar montage", "naar_montage"),
    (738, "Archiefprofiel", "archiefprofiel"),
    (739, "Speciale opnamestanden", "speciale_opnamestanden"),
    (740, "Wisselwerking met lenzen", "lenzen_wisselwerking"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de twintig opties van groep AL (721-740)."""
    regels = ["Panasonic-camera-ecosysteem (500-boek 721-740)", "",
              f"{'OPTIE':<7}{'ONDERDEEL':<34}FUNCTIE"]
    for optie, titel, functie in OPTIES:
        regels.append(f"{optie:<7}{titel:<34}{functie}")
    regels += ["", "P2-mappen (CONTENTS): " + ", ".join(P2_MAPPEN),
               "Lumix-indeling: DCIM/<nummer>_PANA met P-namen (.JPG/.RW2/.MP4)",
               "", "Nog na te gaan (staat niet in een tabel; nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)
