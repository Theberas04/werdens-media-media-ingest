"""Het Sony-camera-ecosysteem bij de inname (500-boek, groep AJ: opties 681-700).

Deze module behandelt het tweede deel van het 500-boek dat over Sony gaat. Waar
``formaten/formaten_sony.py`` in de *container* kijkt (de MXF-kop) en
``inname/cameraherkenning.py`` naar de *kaartstructuur* kijkt, kijkt deze module naar
wat de camera zelf in en naast zijn beeldbestanden heeft geschreven: de clip-XML
(``NonRealTimeMeta``) in ``XDROOT/CLIP``, ``PRIVATE/M4ROOT/CLIP`` of ``BPAV/CLPR``,
de bestandsnamen, en de mappen die het merk eigen zijn.

Wat je aan het echte materiaal kunt zien en hoe je het narekent:

* **De clip-XML naast de clip.** Sony schrijft bij elke XAVC- of XDCAM-clip een
  ``*.XML`` met een ``<NonRealTimeMeta>``-wortel. Daarin staan onder meer
  ``<CreationDate>``, ``<Duration>``, ``<Device manufacturer=.. modelName=..
  serialNo=.. firmwareVersion=..>``, een ``<Lens>``-blok en een
  ``<AcquisitionRecord><Group name="CameraUnitMetadataSet">`` met ``<Item
  name=".." value="..">``-paren (bijvoorbeeld ``CaptureGammaEquation`` =
  ``S-Log3`` en ``CaptureColorPrimaries`` = ``S-Gamut3.Cine``). De functies lezen
  die boom met ``xml.etree.ElementTree`` uit de standaardbibliotheek. De naamruimte
  van Sony's schema's wordt weggehaald, zodat een versieverschil in de ``xmlns``
  geen verschil maakt.
* **De kaartstructuur.** ``XDROOT`` (XDCAM/XAVC-I in MXF), ``PRIVATE/M4ROOT``
  (XAVC S/HS in MP4) en ``BPAV`` (XDCAM EX) zijn de drie families die Sony
  gebruikt; die indeling staat in ``cameraherkenning.py`` met de bron erbij.
* **De bestandsnamen.** ``C0001``-clips, ``...M01.XML``-metadatabestanden en de
  ``SUB``-map met proxy's zijn Sony-eigen en dus bruikbaar als bewijs.

Over onzekere feiten geldt hier dezelfde regel als in ``formaten_sony.py``: wat ik
niet met zekerheid kon narekenen, zet ik in ``NOG_NA_TE_GAAN`` met de reden en
nooit in een tabel. Ontbreken de gegevens in het materiaal, dan zegt de functie met
zoveel woorden dat iets *niet vast te stellen* is, met de reden erbij — er wordt
nooit een waarde verzonnen.

De nummers tussen haakjes zijn de opties uit het 500-boek.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

# ---------------------------------------------------------------------------
# Constanten: waar Sony zijn materiaal neerzet
# ---------------------------------------------------------------------------

#: De drie Sony-kaartfamilies, met de map waaraan je ze herkent en waarvoor ze
#: dienen. Bron: ``inname/cameraherkenning.py`` (de Sony-structuren), die op zijn
#: beurt naar de Sony-ondersteuningspagina's verwijst.
SONY_KAARTFAMILIES: tuple[dict, ...] = (
    {"naam": "XDCAM / XAVC-I (MXF in XDROOT)", "mappen": ("xdroot",),
     "extensies": (".mxf", ".xml", ".smi", ".bim")},
    {"naam": "XAVC S / XAVC HS (MP4 in PRIVATE/M4ROOT)", "mappen": ("m4root",),
     "extensies": (".mp4", ".xml")},
    {"naam": "XDCAM EX (MP4 in BPAV)", "mappen": ("bpav",),
     "extensies": (".mp4", ".xml", ".smi")},
)

#: De wortelnaam van een Sony-clip-XML. Andere XML's (DISCMETA, MEDIAPRO, CUEUP)
#: hebben een andere wortel en horen niet in de clipvelden thuis.
SONY_XML_WORTELS = ("NonRealTimeMeta",)

#: De veldnamen die we in de clip-XML opzoeken. Sony zet hetzelfde gegeven soms als
#: los element met een ``value``-attribuut en soms als ``<Item name=".." value="..">``
#: binnen een ``<Group>``; beide vormen worden doorzocht. De namen zijn de
#: gedocumenteerde ``CameraUnitMetadataSet``-namen en de vaste elementnamen uit het
#: ``NonRealTimeMeta``-schema.
VELD_GAMMA = ("CaptureGammaEquation", "GammaEquation", "Gamma")
VELD_PRIMAIRES = ("CaptureColorPrimaries", "ColorPrimaries", "ColorSpace")
VELD_FABRIKANT = ("manufacturer", "Manufacturer")
VELD_MODEL = ("modelName", "ModelName", "Model")
VELD_SERIE = ("serialNo", "SerialNo", "SerialNumber")
VELD_FIRMWARE = ("firmwareVersion", "FirmwareVersion", "buildNumber")
VELD_DATUM = ("CreationDate", "creationDate", "CreateDate")
VELD_TIJDCODE = ("Timecode", "TimeCode", "LtcTimecode", "StartTimecode")
VELD_BREEDTE = ("CaptureWidth", "Width", "ImageWidth")
VELD_HOOGTE = ("CaptureHeight", "Height", "ImageHeight")
VELD_ISO = ("ISOSensitivity", "ISO", "ExposureIndex", "BaseISO")
VELD_GAIN = ("Gain", "GainValue", "MasterGain")
VELD_LENS_NAAM = ("LensModelName", "LensModel", "LensName")
VELD_LENS_SERIE = ("LensSerialNumber", "LensSerialNo")
VELD_BRANDW = ("FocalLength", "FocalLengthValue")
VELD_PP = ("PictureProfile", "CreativeStyle", "PictureEffect")
VELD_SCENE = ("SceneNo", "Scene", "SceneNumber")
VELD_AUDIOKANALEN = ("AudioNumChannels", "NumAudioChannels", "AudioChannelCount")
VELD_VERTRAGING = ("SlowAndQuickMode", "SAndQMode", "SlowMotion", "SlowMotionFrameRate",
                   "RecordingFrameRate")

#: Nagerekende Sony-gamma's en kleurruimtes. Per rij de tekst waaraan we matchen
#: (kleine letters) en de leesbare naam. De specifiekere regel staat vooraan, zodat
#: ``s-log3`` vóór ``s-log`` matcht. Bron: Sony ``S-Log3``-techniekdocument en de
#: ``CaptureGammaEquation``-namen uit het ``NonRealTimeMeta``-schema.
SONY_GAMMA_TABEL: tuple[tuple[str, str], ...] = (
    ("s-log3", "S-Log3"),
    ("s-log2", "S-Log2"),
    ("s-log", "S-Log"),
    ("hlg", "HLG (Hybrid Log-Gamma)"),
    ("st2084", "PQ (SMPTE ST 2084)"),
    ("bt.709", "BT.709 (standaard)"),
    ("itu-r bt.709", "BT.709 (standaard)"),
)
SONY_PRIMAIRES_TABEL: tuple[tuple[str, str], ...] = (
    ("s-gamut3.cine", "S-Gamut3.Cine"),
    ("s-gamut3", "S-Gamut3"),
    ("s-gamut", "S-Gamut"),
    ("bt.2020", "BT.2020"),
    ("bt.709", "BT.709"),
)

#: Gamma's die als log-opname gelden en dus kleurbehandeling vragen.
LOG_GAMMA_NAMEN = ("S-Log", "S-Log2", "S-Log3")

#: De drempel waarboven een ISO als 'hoog' geldt. Bewust een eenvoudige grens: de
#: ruis zelf is niet uit de metadata te meten (zie ``beoordeel_ruis``).
HOGE_ISO = 3200

#: De sample-entries in een MP4/MOV-kop die het videospoor verraden. Sony zet XAVC S
#: als AVC en XAVC HS als HEVC weg.
AVC_SAMPLE_ENTRIES = (b"avc1", b"avc3")
HEVC_SAMPLE_ENTRIES = (b"hvc1", b"hev1")

#: Hoeveel bytes van een mediabestand we hoogstens lezen om de sample-entry te vinden.
KOP_LENGTE = 65536

#: Waar Sony zijn proxy's neerzet. In XAVC S/HS staat de lichte proxy in de SUB-map
#: naast CLIP; ``.prx`` komt bij sommige modellen voor. Bron:
#: ``cameraherkenning.py`` (Sony-structuur: 'Proxy's staan in SUB').
PROXY_MAPPEN = ("sub",)
PROXY_EXTENSIES = (".prx",)


class SonyEcosysteemFout(ValueError):
    """Een Sony-handeling die niet kan — met een leesbare uitleg, geen crash."""


#: Feiten die ik niet met zekerheid kon narekenen. Ze staan hier met de reden en
#: niet in een tabel; een verzonnen waarde zou het materiaal verkeerd behandelen.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {
        "onderwerp": "De actuele firmwareversie per Sony-model",
        "waarom": ("Sony publiceert de nieuwste versies per model op losse "
                   "ondersteuningspagina's die met de tijd veranderen; er is geen "
                   "narekenbare tabel die ik hier kan vastleggen. Daarom meldt "
                   "'signaleer_updates' alleen dat de vergelijking niet te maken is "
                   "zonder een zelf ingebrachte nieuwste-versietabel."),
    },
    {
        "onderwerp": "De exacte sensorafmetingen per Sony-model",
        "waarom": ("De volledige beeldbreedte per sensor (nodig om 'volledig beeld' van "
                   "'uitsnede' te onderscheiden) staat per model in losse specificaties "
                   "en is niet met één bron vast te leggen. 'label_sensorformaat' meldt "
                   "daarom de opnamebreedte en -hoogte en zegt eerlijk dat volledig of "
                   "uitsnede niet vast te stellen is."),
    },
    {
        "onderwerp": "De betekenis van de S&Q- en vertragingsvelden per firmware",
        "waarom": ("Of 'vertraging' in een Sony-clip-XML in een apart veld staat en hoe "
                   "dat veld heet, verschilt per model en firmware. Wordt het veld niet "
                   "gevonden, dan is de vertraging niet vast te stellen; er wordt geen "
                   "waarde aangenomen."),
    },
    {
        "onderwerp": "Het werkelijke ruisniveau bij een hoge ISO",
        "waarom": ("Ruis meet je aan de beeldpixels, niet aan de metadata. "
                   "'beoordeel_ruis' kan alleen de gevoeligheid (ISO/gain) lezen en "
                   "waarschuwen; het echte ruisniveau vraagt een blik op het beeld."),
    },
    {
        "onderwerp": "Bewaartermijnen voor het archief",
        "waarom": ("Een bewaartermijn is een afspraak met de klant of een wettelijke "
                   "plicht, geen eigenschap van het materiaal. Zonder meegegeven termijn "
                   "is die niet vast te stellen."),
    },
)


# ---------------------------------------------------------------------------
# Hulpfuncties: paden, XML lezen en velden opzoeken
# ---------------------------------------------------------------------------

def _paden(bron) -> list[Path]:
    """Alle bestanden onder een ingang, of de losse bestandspaden uit een lijst.

    De ingang mag een kaartmap zijn (dan lopen we hem door), één bestandspad, of een
    lijst met bestandspaden. Zo kan elke functie zowel een echte Sony-kaart als een
    losse selectie bestanden aan.
    """
    if bron is None:
        return []
    if isinstance(bron, (str, Path)):
        pad = Path(bron).expanduser()
        if pad.is_dir():
            return sorted(p for p in pad.rglob("*") if p.is_file())
        return [pad]
    return sorted(Path(p).expanduser() for p in bron)


def _lees_xml(pad: Path):
    """Lees een XML-bestand; een onleesbaar of kapot bestand geeft ``None``."""
    try:
        return ET.parse(pad).getroot()
    except (ET.ParseError, OSError):
        return None


def _lokale_naam(tag: str) -> str:
    """De naam zonder naamruimte: ``{ns}Device`` wordt ``Device``."""
    return tag.rsplit("}", 1)[-1]


def _is_sony_clip_xml(root) -> bool:
    """Is dit een Sony-clip-XML (``NonRealTimeMeta``) en niet een andere XML?"""
    if _lokale_naam(root.tag) in SONY_XML_WORTELS:
        return True
    return any(_lokale_naam(el.tag) == "Device" for el in root.iter())


def _clip_xmls(bron) -> list[tuple[Path, object]]:
    """De Sony-clip-XML's onder de ingang, met hun pad en hun XML-boom."""
    uit: list[tuple[Path, object]] = []
    for pad in _paden(bron):
        if pad.suffix.lower() != ".xml":
            continue
        root = _lees_xml(pad)
        if root is None or not _is_sony_clip_xml(root):
            continue
        uit.append((pad, root))
    return uit


def _zoek_waarde(root, namen: tuple[str, ...]) -> str:
    """Zoek een waarde in de XML-boom op veldnaam.

    Hetzelfde gegeven staat bij Sony soms als los element met een ``value``-attribuut
    (``<CreationDate value="..">``) en soms als ``<Item name=".." value="..">`` binnen
    een ``<Group>``. Beide vormen worden gevonden, in documentvolgorde.
    """
    namen_laag = {n.lower() for n in namen}
    for el in root.iter():
        lokale = _lokale_naam(el.tag)
        # Element als <Item name="CaptureGammaEquation" value="S-Log3"/>.
        if lokale == "Item" and (el.get("name") or "").lower() in namen_laag:
            waarde = (el.get("value") or el.text or "").strip()
            if waarde:
                return waarde
        # Element als <CreationDate value=".."/>, of een attribuut op <Device ..>.
        for sleutel, waarde in el.attrib.items():
            if _lokale_naam(sleutel).lower() in namen_laag and waarde.strip():
                return waarde.strip()
        if lokale.lower() in namen_laag:
            waarde = (el.get("value") or el.text or "").strip()
            if waarde:
                return waarde
    return ""


def _clip_velden(root) -> dict:
    """Lees de vaste velden uit één clip-XML. Lege waarden blijven leeg (nooit gokken)."""
    return {
        "fabrikant": _zoek_waarde(root, VELD_FABRIKANT),
        "model": _zoek_waarde(root, VELD_MODEL),
        "serie": _zoek_waarde(root, VELD_SERIE),
        "firmware": _zoek_waarde(root, VELD_FIRMWARE),
        "gamma": _zoek_waarde(root, VELD_GAMMA),
        "primaires": _zoek_waarde(root, VELD_PRIMAIRES),
        "datum": _zoek_waarde(root, VELD_DATUM),
        "tijdcode": _zoek_waarde(root, VELD_TIJDCODE),
        "breedte": _zoek_waarde(root, VELD_BREEDTE),
        "hoogte": _zoek_waarde(root, VELD_HOOGTE),
        "iso": _zoek_waarde(root, VELD_ISO),
        "gain": _zoek_waarde(root, VELD_GAIN),
        "lens": _zoek_waarde(root, VELD_LENS_NAAM),
        "lens_serie": _zoek_waarde(root, VELD_LENS_SERIE),
        "brandpuntsafstand": _zoek_waarde(root, VELD_BRANDW),
        "beeldstijl": _zoek_waarde(root, VELD_PP),
        "scene": _zoek_waarde(root, VELD_SCENE),
        "audiokanalen": _zoek_waarde(root, VELD_AUDIOKANALEN),
        "vertraging": _zoek_waarde(root, VELD_VERTRAGING),
    }


def _velden_van(bron) -> list[dict]:
    """De velden van elke clip-XML, met de bestandsnaam erbij."""
    return [{"bestand": pad.name, "pad": str(pad), **_clip_velden(root)}
            for pad, root in _clip_xmls(bron)]


def _herken_uit_tabel(waarde: str, tabel: tuple[tuple[str, str], ...]) -> str:
    """Zoek de leesbare naam bij een ruwe Sony-waarde; onbekend blijft leeg."""
    laag = (waarde or "").strip().lower()
    if not laag:
        return ""
    for sleutel, naam in tabel:
        if sleutel in laag:
            return naam
    return ""


def _niet_vast_te_stellen(functie: str, reden: str, bewijs: list[str] | None = None) -> dict:
    """De eerlijke uitkomst als de gegevens ontbreken."""
    return {"status": "niet vast te stellen", "reden": reden,
            "bewijs": bewijs or [], "functie": functie}


def _sample_entry(pad: Path) -> str:
    """Lees de sample-entry (avc1/hvc1/..) uit de kop van een MP4/MOV; leeg als geen."""
    try:
        with pad.open("rb") as bestand:
            kop = bestand.read(KOP_LENGTE)
    except OSError:
        return ""
    for entry in AVC_SAMPLE_ENTRIES:
        if entry in kop:
            return entry.decode("latin-1")
    for entry in HEVC_SAMPLE_ENTRIES:
        if entry in kop:
            return entry.decode("latin-1")
    return ""


# ---------------------------------------------------------------------------
# 681: Sony-profielen herkennen
# ---------------------------------------------------------------------------

def herken_sony_profielen(bron) -> dict:
    """681 — Herken de vaste kleurprofielen van Sony en koppel ze aan het project.

    Leest uit elke clip-XML de ``CaptureGammaEquation`` (gamma) en de
    ``CaptureColorPrimaries`` (kleurruimte). Samen vormen die het profiel waarmee de
    opname is gemaakt (bijvoorbeeld S-Log3 / S-Gamut3.Cine). Staat een van beide niet
    in de XML, dan is het profiel niet vast te stellen en zegt de functie dat; er
    wordt geen gamma aangenomen.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "herken_sony_profielen",
            "Geen Sony-clip-XML (NonRealTimeMeta) gevonden; het kleurprofiel staat niet "
            "in de bestandsnamen of mappen en is dus niet vast te stellen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        gamma = _herken_uit_tabel(clip["gamma"], SONY_GAMMA_TABEL) or clip["gamma"]
        primaires = (_herken_uit_tabel(clip["primaires"], SONY_PRIMAIRES_TABEL)
                     or clip["primaires"])
        profiel = " / ".join(deel for deel in (gamma, primaires) if deel)
        bewijs.append(f"{clip['bestand']}: gamma={clip['gamma'] or '-'}, "
                      f"primaires={clip['primaires'] or '-'}")
        per_clip.append({"bestand": clip["bestand"], "gamma": gamma,
                         "kleurruimte": primaires, "profiel": profiel})
    zonder = [c["bestand"] for c in per_clip if not c["profiel"]]
    return {
        "status": "gevonden" if any(c["profiel"] for c in per_clip) else "niet vast te stellen",
        "profielen": per_clip,
        "zonder_profiel": zonder,
        "reden": ("In deze clip-XML('s) staat geen gamma- of kleurruimteveld."
                  if zonder and len(zonder) == len(per_clip) else ""),
        "bewijs": bewijs,
        "bron": ("Sony NonRealTimeMeta-schema (CameraUnitMetadataSet: "
                 "CaptureGammaEquation, CaptureColorPrimaries) en het Sony S-Log3-"
                 "techniekdocument"),
        "functie": "herken_sony_profielen",
    }


# ---------------------------------------------------------------------------
# 682: XAVC-formaten splitsen
# ---------------------------------------------------------------------------

def _xavc_variant(pad: Path) -> tuple[str, str]:
    """Bepaal de XAVC-variant van één mediabestand met het bewijs dat erbij hoort."""
    delen = [deel.lower() for deel in pad.parts]
    ext = pad.suffix.lower()
    in_xdroot = "xdroot" in delen
    in_m4root = "m4root" in delen
    if ext == ".mxf" and in_xdroot:
        return ("XAVC (MXF in XDROOT; I- of L-variant niet te scheiden zonder "
                "codec-bewijs)", "map xdroot + .mxf")
    if ext in (".mp4", ".mov") and in_m4root:
        entry = _sample_entry(pad)
        if entry in ("hvc1", "hev1"):
            return ("XAVC HS (H.265 in MP4)", f"map m4root + sample-entry {entry}")
        if entry in ("avc1", "avc3"):
            return ("XAVC S (H.264 in MP4)", f"map m4root + sample-entry {entry}")
        return ("XAVC (MP4 in M4ROOT; codec niet in de kop gevonden)",
                "map m4root, geen sample-entry in de kop")
    if ext in (".mp4", ".mov", ".mxf"):
        return "", "geen Sony-kaartmap (geen XDROOT/M4ROOT)"
    return "", "geen mediabestand"


def splits_xavc_formaten(bron) -> dict:
    """682 — Scheid de XAVC-varianten bij de inname en label ze.

    Sony stopt meerdere varianten onder dezelfde naam 'XAVC': XAVC-I (intra in MXF),
    XAVC-L (long-GOP in MXF), XAVC S (H.264 in MP4) en XAVC HS (H.265 in MP4). De
    variant blijkt uit de map (XDROOT of M4ROOT), de extensie en — bij MP4 — de
    sample-entry in de kop. Waar die gegevens geen uitsluitsel geven (I tegenover L in
    MXF), meldt de functie dat de variant niet vast te stellen is.
    """
    paden = _paden(bron)
    per_variant: dict[str, list[str]] = {}
    onbekend: list[str] = []
    bewijs: list[str] = []
    for pad in paden:
        if pad.suffix.lower() not in (".mp4", ".mov", ".mxf"):
            continue
        variant, waarom = _xavc_variant(pad)
        bewijs.append(f"{pad.name}: {waarom}")
        if variant:
            per_variant.setdefault(variant, []).append(pad.name)
        else:
            onbekend.append(pad.name)
    if not per_variant and not onbekend:
        return _niet_vast_te_stellen(
            "splits_xavc_formaten",
            "Geen mediabestand (.mp4/.mov/.mxf) onder de ingang; er valt niets te splitsen.",
            bewijs)
    return {
        "status": "gevonden" if per_variant else "niet vast te stellen",
        "varianten": {naam: sorted(best) for naam, best in sorted(per_variant.items())},
        "onbekend": sorted(onbekend),
        "reden": ("Geen enkel bestand kon aan een Sony-kaartmap en codec gekoppeld worden."
                  if not per_variant else ""),
        "bewijs": bewijs,
        "bron": ("Sony XAVC RDD 32:2014 (XAVC-I/L in MXF) en Sony-ondersteuning voor "
                 "XAVC S/HS in PRIVATE/M4ROOT; sample-entries avc1/avc3 en hvc1/hev1"),
        "functie": "splits_xavc_formaten",
    }


# ---------------------------------------------------------------------------
# 683: twee kaartslots uitlezen
# ---------------------------------------------------------------------------

def twee_kaartslots(slot_a, slot_b) -> dict:
    """683 — Lees beide kaartslots van een Sony-camera naast elkaar en vergelijk ze.

    Sony-camera's met twee slots kunnen gelijktijdig (hetzelfde op beide kaarten) of
    na elkaar (doorlopend) wegschrijven. Deze functie vergelijkt de bestandslijsten
    van beide slots op relatieve naam en grootte. Alles op beide kaarten is normaal
    bij gelijktijdig schrijven; bestanden die maar op één slot staan, wijzen op
    doorlopend schrijven of op een kaart die nog niet alle clips heeft.
    """
    bestanden_a = _relatieve_bestanden(slot_a)
    bestanden_b = _relatieve_bestanden(slot_b)
    alleen_a = sorted(set(bestanden_a) - set(bestanden_b))
    alleen_b = sorted(set(bestanden_b) - set(bestanden_a))
    return {
        "status": "gevonden" if (bestanden_a or bestanden_b) else "niet vast te stellen",
        "slot_a": len(bestanden_a),
        "slot_b": len(bestanden_b),
        "alleen_in_a": alleen_a,
        "alleen_in_b": alleen_b,
        "gelijk": not alleen_a and not alleen_b,
        "reden": ("Geen van beide slots bevat bestanden; er valt niets te vergelijken."
                  if not (bestanden_a or bestanden_b) else ""),
        "tekst": ("Beide slots bevatten dezelfde bestanden (gelijktijdig geschreven)."
                  if bestanden_a and not alleen_a and not alleen_b else
                  f"Alleen op slot A: {len(alleen_a)}, alleen op slot B: "
                  f"{len(alleen_b)} bestand(en)."),
        "bewijs": [f"slot A: {len(bestanden_a)} bestand(en)", f"slot B: {len(bestanden_b)}"],
        "bron": "Sony-ondersteuning voor tweeslotig opnemen (relay en gelijktijdig)",
        "functie": "twee_kaartslots",
    }


def _relatieve_bestanden(bron) -> dict[str, int]:
    """Bestanden onder een slot met hun grootte, met relatieve naam als sleutel.

    Is ``bron`` een bestaande map, dan is de sleutel de naam ten opzichte van die map
    (Sony gebruikt dezelfde relatieve structuur op beide slots). Is het een lijst met
    paden, dan is de sleutel de bestandsnaam.
    """
    uit: dict[str, int] = {}
    if isinstance(bron, (str, Path)):
        pad = Path(bron).expanduser()
        if pad.is_dir():
            for bestand in sorted(pad.rglob("*")):
                if bestand.is_file():
                    uit[bestand.relative_to(pad).as_posix().lower()] = bestand.stat().st_size
            return uit
    for bestand in _paden(bron):
        try:
            uit[bestand.name.lower()] = bestand.stat().st_size
        except OSError:
            uit[bestand.name.lower()] = 0
    return uit


# ---------------------------------------------------------------------------
# 684: Sony-tijdcode bewaren
# ---------------------------------------------------------------------------

def bewaar_sony_tijdcode(bron) -> dict:
    """684 — Bewaar de tijdcode en de datum uit de Sony-clip-XML.

    Leest ``<CreationDate>`` (het opnamemoment) en het tijdcodeveld uit elke clip-XML.
    Voor het koppelen van los geluid en het sorteren van clips zijn beide nodig. Staat
    één van de twee niet in de XML, dan wordt dat gezegd en wordt de andere toch
    bewaard; er wordt geen tijdcode verzonnen.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "bewaar_sony_tijdcode",
            "Geen Sony-clip-XML gevonden; tijdcode en datum worden niet in de "
            "bestandsnamen bewaard.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        bewijs.append(f"{clip['bestand']}: datum={clip['datum'] or '-'}, "
                      f"tijdcode={clip['tijdcode'] or '-'}")
        per_clip.append({"bestand": clip["bestand"], "datum": clip["datum"] or None,
                         "tijdcode": clip["tijdcode"] or None})
    zonder_datum = [c["bestand"] for c in per_clip if not c["datum"]]
    zonder_tc = [c["bestand"] for c in per_clip if not c["tijdcode"]]
    compleet = any(c["datum"] or c["tijdcode"] for c in per_clip)
    reden = ""
    if zonder_datum and zonder_tc:
        reden = "Geen datum en geen tijdcode in de clip-XML; beide zijn niet vast te stellen."
    elif zonder_tc:
        reden = "De datum is bewaard, maar het tijdcodeveld ontbreekt in de clip-XML."
    elif zonder_datum:
        reden = "De tijdcode is bewaard, maar het datumveld ontbreekt in de clip-XML."
    return {
        "status": "gevonden" if compleet else "niet vast te stellen",
        "clips": per_clip,
        "zonder_datum": zonder_datum,
        "zonder_tijdcode": zonder_tc,
        "reden": reden,
        "bewijs": bewijs,
        "bron": "Sony NonRealTimeMeta-schema (CreationDate en het tijdcodeveld)",
        "functie": "bewaar_sony_tijdcode",
    }


# ---------------------------------------------------------------------------
# 685: objectiefgegevens uitlezen
# ---------------------------------------------------------------------------

def lees_objectiefgegevens(bron) -> dict:
    """685 — Bewaar de objectiefgegevens uit de Sony-bestanden voor latere correctie.

    Zoekt in elke clip-XML het objectiefmodel, het serienummer en de brandpuntsafstand
    (het ``<Lens>``-blok en de ``CameraUnitMetadataSet``). Die gegevens zijn nodig om
    later lenscorrecties (vertekening, vignettering) toe te passen. Ontbreken ze, dan
    is dat niet vast te stellen — een verzonnen objectief zou de correctie verpesten.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "lees_objectiefgegevens",
            "Geen Sony-clip-XML gevonden; objectiefgegevens staan niet in de "
            "bestandsnamen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        gegevens = {"bestand": clip["bestand"], "objectief": clip["lens"] or None,
                    "serienummer": clip["lens_serie"] or None,
                    "brandpuntsafstand": clip["brandpuntsafstand"] or None}
        bewijs.append(f"{clip['bestand']}: objectief={clip['lens'] or '-'}, "
                      f"serie={clip['lens_serie'] or '-'}")
        per_clip.append(gegevens)
    zonder = [c["bestand"] for c in per_clip
              if not (c["objectief"] or c["brandpuntsafstand"])]
    return {
        "status": "gevonden" if len(zonder) < len(per_clip) else "niet vast te stellen",
        "clips": per_clip,
        "zonder_objectief": zonder,
        "reden": ("In de clip-XML('s) staat geen lensmodel of brandpuntsafstand."
                  if len(zonder) == len(per_clip) else ""),
        "bewijs": bewijs,
        "bron": ("Sony NonRealTimeMeta-schema (het Lens-blok en de "
                 "CameraUnitMetadataSet-lensvelden)"),
        "functie": "lees_objectiefgegevens",
    }


# ---------------------------------------------------------------------------
# 686: Sony-menu-instellingen als profiel
# ---------------------------------------------------------------------------

def bewaar_menuprofiel(bron, instellingen: dict | None = None) -> dict:
    """686 — Bewaar de vaste menu-instellingen per camera als profiel.

    De volledige menustand van een camera staat niet in de mediabestanden; die moet de
    gebruiker zelf aanleveren. Wat wél uit het materiaal te halen is, zijn de
    instellingen die de camera in de clip-XML wegschrijft (gamma en beeldstijl). Deze
    functie neemt een meegegeven ``instellingen``-dict over en vult ontbrekende velden
    aan met wat de clip-XML vertelt; staat er geen van beide, dan is er geen profiel
    vast te stellen en zegt de functie dat.
    """
    profiel: dict[str, str] = {str(k): str(v) for k, v in (instellingen or {}).items()}
    bron_velden: dict[str, str] = {}
    velden = _velden_van(bron)
    if velden:
        eerste = velden[0]
        bron_velden = {"gamma": _herken_uit_tabel(eerste["gamma"], SONY_GAMMA_TABEL)
                       or eerste["gamma"],
                       "beeldstijl": eerste["beeldstijl"]}
    for sleutel, waarde in bron_velden.items():
        if waarde and sleutel not in profiel:
            profiel[sleutel] = waarde
    camera = velden[0]["model"] if velden else ""
    if not profiel:
        return _niet_vast_te_stellen(
            "bewaar_menuprofiel",
            "Geen menu-instellingen meegegeven en de clip-XML bevat geen bruikbare "
            "instellingen; de menustand staat niet in de mediabestanden.",
            [f"{len(velden)} clip-XML('s) bekeken"])
    return {
        "status": "gevonden",
        "camera": camera,
        "profiel": dict(sorted(profiel.items())),
        "herkomst": ("aangeleverd" if instellingen else "uit de clip-XML"),
        "reden": "",
        "bewijs": [f"{k}={v}" for k, v in sorted(profiel.items())],
        "bron": "Sony NonRealTimeMeta-schema (gamma en beeldstijl in de clip-XML)",
        "functie": "bewaar_menuprofiel",
    }


# ---------------------------------------------------------------------------
# 687: log-opnames herkennen
# ---------------------------------------------------------------------------

def herken_log_opnames(bron) -> dict:
    """687 — Herken Sony S-log-opnames en markeer ze voor kleurbehandeling.

    Leest de gamma uit elke clip-XML en merkt de clips met S-Log, S-Log2 of S-Log3 als
    log-opname aan. Zulke opnames zijn vlak en laag in contrast; zonder kleurbehandeling
    zien ze er grijs uit. Staat de gamma niet in de XML, dan is niet vast te stellen of
    het een log-opname is — de functie zegt dat dan en gokt niet.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "herken_log_opnames",
            "Geen Sony-clip-XML gevonden; of een opname in S-log is, staat niet in de "
            "bestandsnamen en is dus niet vast te stellen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    log, geen_log, onbekend, bewijs = [], [], [], []
    for clip in velden:
        naam = _herken_uit_tabel(clip["gamma"], SONY_GAMMA_TABEL) or clip["gamma"]
        bewijs.append(f"{clip['bestand']}: gamma={clip['gamma'] or '-'}")
        if not naam:
            onbekend.append(clip["bestand"])
        elif naam in LOG_GAMMA_NAMEN:
            log.append({"bestand": clip["bestand"], "gamma": naam})
        else:
            geen_log.append({"bestand": clip["bestand"], "gamma": naam})
    return {
        "status": "gevonden" if (log or geen_log) else "niet vast te stellen",
        "log_opnames": log,
        "geen_log": geen_log,
        "onbekend": onbekend,
        "aantal_log": len(log),
        "reden": ("De gamma ontbreekt in de clip-XML; log of niet is niet vast te stellen."
                  if onbekend and not log and not geen_log else ""),
        "bewijs": bewijs,
        "bron": "Sony S-Log2/S-Log3-techniekdocument (gamma CaptureGammaEquation)",
        "functie": "herken_log_opnames",
    }


# ---------------------------------------------------------------------------
# 688: Sony-audiosporen koppelen
# ---------------------------------------------------------------------------

def koppel_audiosporen(bron) -> dict:
    """688 — Koppel de audiosporen van Sony-clips aan de juiste scène.

    Leest uit elke clip-XML het aantal audiokanalen en, als dat er staat, het
    scènenummer. Clips met hetzelfde scènenummer horen bij elkaar (beeld en geluid van
    één scène). Ontbreekt het kanaal- of scèneveld, dan is de koppeling niet vast te
    stellen en wordt dat gezegd; er wordt geen scène aangenomen.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "koppel_audiosporen",
            "Geen Sony-clip-XML gevonden; audiosporen en scènes staan niet in de "
            "bestandsnamen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_scene: dict[str, list[dict]] = {}
    zonder_kanalen, zonder_scene, bewijs = [], [], []
    for clip in velden:
        bewijs.append(f"{clip['bestand']}: kanalen={clip['audiokanalen'] or '-'}, "
                      f"scene={clip['scene'] or '-'}")
        if not clip["audiokanalen"]:
            zonder_kanalen.append(clip["bestand"])
        sleutel = clip["scene"] or clip["bestand"]
        if not clip["scene"]:
            zonder_scene.append(clip["bestand"])
        per_scene.setdefault(sleutel, []).append(
            {"bestand": clip["bestand"], "kanalen": clip["audiokanalen"] or None})
    status = "gevonden" if per_scene else "niet vast te stellen"
    return {
        "status": status,
        "per_scene": {k: v for k, v in sorted(per_scene.items())},
        "zonder_kanalen": zonder_kanalen,
        "zonder_scene": zonder_scene,
        "reden": ("De clip-XML bevat geen audiokanaalveld; de sporen zijn niet vast te "
                  "stellen." if len(zonder_kanalen) == len(velden) else ""),
        "bewijs": bewijs,
        "bron": "Sony NonRealTimeMeta-schema (AudioNumChannels en het scèneveld)",
        "functie": "koppel_audiosporen",
    }


# ---------------------------------------------------------------------------
# 689: proxy bij inname
# ---------------------------------------------------------------------------

def proxy_bij_inname(bron) -> dict:
    """689 — Zet de Sony-proxybestanden naast de originelen voor snelle montage.

    Sony schrijft een lichte proxy in de SUB-map naast CLIP (XAVC S/HS) of als
    ``.prx``-bestand. Deze functie zoekt de proxy's en koppelt ze aan het origineel met
    dezelfde stam, zodat een monteur met de proxy's kan werken terwijl de originelen
    onaangeroerd blijven. Wordt er geen proxy gevonden, dan meldt de functie dat; de
    indeling van proxy's verschilt per model en wordt niet aangenomen.
    """
    paden = _paden(bron)
    originelen, proxies = [], []
    for pad in paden:
        if pad.suffix.lower() not in (".mp4", ".mov", ".mxf"):
            continue
        delen = [deel.lower() for deel in pad.parts]
        is_proxy = (pad.suffix.lower() in PROXY_EXTENSIES
                    or any(m in delen for m in PROXY_MAPPEN))
        (proxies if is_proxy else originelen).append(pad)
    proxy_op_stam = {p.stem.lower(): p.name for p in proxies}
    koppels, zonder_proxy = [], []
    for origineel in originelen:
        stam = origineel.stem.lower()
        # Sony zet achter de proxy-stam een aanduiding (bijvoorbeeld C0002 -> C0002S01);
        # daarom matcht de proxy op een stam die met die van het origineel begint.
        treffer = proxy_op_stam.get(stam) or next(
            (naam for p_stam, naam in proxy_op_stam.items() if p_stam.startswith(stam)), None)
        if treffer:
            koppels.append({"origineel": origineel.name, "proxy": treffer})
        else:
            zonder_proxy.append(origineel.name)
    if not originelen and not proxies:
        return _niet_vast_te_stellen(
            "proxy_bij_inname",
            "Geen mediabestand onder de ingang; er zijn geen originelen om een proxy "
            "naast te zetten.",
            [f"{len(paden)} bestand(en) bekeken"])
    return {
        "status": "gevonden" if proxies else "niet vast te stellen",
        "koppels": koppels,
        "zonder_proxy": sorted(zonder_proxy),
        "aantal_proxies": len(proxies),
        "reden": ("" if proxies else
                  "Geen SUB-map of .prx-bestand gevonden; deze opnames hebben geen "
                  "(herkenbare) proxy."),
        "bewijs": ([f"{p.name} in proxy-map" for p in proxies]
                   + [f"{o} zonder proxy" for o in sorted(zonder_proxy)]),
        "bron": "inname/cameraherkenning.py (Sony: proxy's staan in SUB) en .prx-extensie",
        "functie": "proxy_bij_inname",
    }


# ---------------------------------------------------------------------------
# 690: Sony-firmware noteren
# ---------------------------------------------------------------------------

def noteer_sony_firmware(bron) -> dict:
    """690 — Leg de firmwareversie van de camera bij de opnames vast.

    Leest het ``firmwareVersion``- en ``buildNumber``-attribuut van het
    ``<Device>``-element uit de clip-XML, samen met het model en het serienummer. Die
    gegevens horen bij het rapport van de draaidag, zodat een terugkerende fout aan een
    firmwareversie te koppelen is. Staat de versie er niet in, dan is ze niet vast te
    stellen — er wordt geen versie verzonnen.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "noteer_sony_firmware",
            "Geen Sony-clip-XML gevonden; de firmwareversie staat niet in de "
            "bestandsnamen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    apparaten: dict[tuple[str, str], dict] = {}
    bewijs = []
    for clip in velden:
        sleutel = (clip["model"], clip["serie"])
        apparaat = apparaten.setdefault(
            sleutel, {"model": clip["model"] or None, "serienummer": clip["serie"] or None,
                      "firmware": clip["firmware"] or None, "clips": []})
        apparaat["clips"].append(clip["bestand"])
        if not apparaat["firmware"] and clip["firmware"]:
            apparaat["firmware"] = clip["firmware"]
        bewijs.append(f"{clip['bestand']}: model={clip['model'] or '-'}, "
                      f"firmware={clip['firmware'] or '-'}")
    zonder = [a["model"] or "?" for a in apparaten.values() if not a["firmware"]]
    return {
        "status": "gevonden" if any(a["firmware"] for a in apparaten.values())
                  else "niet vast te stellen",
        "apparaten": list(apparaten.values()),
        "zonder_firmware": zonder,
        "reden": ("De clip-XML bevat geen firmwareVersion- of buildNumber-veld."
                  if zonder and len(zonder) == len(apparaten) else ""),
        "bewijs": bewijs,
        "bron": "Sony NonRealTimeMeta-schema (Device firmwareVersion en buildNumber)",
        "functie": "noteer_sony_firmware",
    }


# ---------------------------------------------------------------------------
# 691: Sony-sensorformaat labelen
# ---------------------------------------------------------------------------

def label_sensorformaat(bron) -> dict:
    """691 — Label volledig beeld en uitsneden op sensorformaat.

    Leest de opnamebreedte en -hoogte uit de clip-XML (``CaptureWidth``/
    ``CaptureHeight``) en geeft per clip de pixelafmetingen als label. Of dat
    'volledig beeld' of een uitsnede is, hangt af van de sensorbreedte van het model;
    die is per model niet met één bron vast te leggen (zie ``NOG_NA_TE_GAAN``) en wordt
    dus niet aangenomen — de functie meldt de afmetingen en zegt dat volledig of
    uitsnede niet vast te stellen is.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "label_sensorformaat",
            "Geen Sony-clip-XML gevonden; de opnameafmetingen staan niet in de "
            "bestandsnamen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        if clip["breedte"] and clip["hoogte"]:
            label = f"{clip['breedte']}×{clip['hoogte']}"
        else:
            label = ""
        bewijs.append(f"{clip['bestand']}: {label or 'geen afmetingen in de XML'}")
        per_clip.append({"bestand": clip["bestand"], "breedte": clip["breedte"] or None,
                         "hoogte": clip["hoogte"] or None, "label": label,
                         "volledig_of_uitsnede": "niet vast te stellen" if label else ""})
    zonder = [c["bestand"] for c in per_clip if not c["label"]]
    return {
        "status": "gevonden" if len(zonder) < len(per_clip) else "niet vast te stellen",
        "clips": per_clip,
        "zonder_afmetingen": zonder,
        "reden": ("De clip-XML bevat geen CaptureWidth/CaptureHeight; de afmetingen zijn "
                  "niet vast te stellen." if len(zonder) == len(per_clip) else
                  "Volledig beeld of uitsnede is niet vast te stellen zonder de "
                  "sensorbreedte per model."),
        "bewijs": bewijs,
        "bron": "Sony NonRealTimeMeta-schema (CaptureWidth/CaptureHeight)",
        "functie": "label_sensorformaat",
    }


# ---------------------------------------------------------------------------
# 692: Sony-beeldstijlen
# ---------------------------------------------------------------------------

def herken_beeldstijlen(bron) -> dict:
    """692 — Herken de vaste beeldstijlen en koppel ze aan de kleurbehandeling.

    Leest de ``PictureProfile``/``CreativeStyle`` uit de clip-XML. Sony's vaste
    stijlen (S-Cinetone, de Picture Profiles PP1..PP10, Creative Styles) bepalen hoe het
    beeld uit de camera komt en dus welke kleurbehandeling erbij hoort. Staat de stijl
    niet in de XML, dan is ze niet vast te stellen en zegt de functie dat.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "herken_beeldstijlen",
            "Geen Sony-clip-XML gevonden; de beeldstijl staat niet in de bestandsnamen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        stijl = clip["beeldstijl"]
        leesbaar = "S-Cinetone" if stijl.strip().lower().startswith("s-cinetone") else stijl
        bewijs.append(f"{clip['bestand']}: beeldstijl={stijl or '-'}")
        per_clip.append({"bestand": clip["bestand"], "beeldstijl": leesbaar or None})
    zonder = [c["bestand"] for c in per_clip if not c["beeldstijl"]]
    return {
        "status": "gevonden" if len(zonder) < len(per_clip) else "niet vast te stellen",
        "clips": per_clip,
        "zonder_stijl": zonder,
        "reden": ("De clip-XML bevat geen PictureProfile- of CreativeStyle-veld."
                  if len(zonder) == len(per_clip) else ""),
        "bewijs": bewijs,
        "bron": ("Sony NonRealTimeMeta-schema (PictureProfile/CreativeStyle) en Sony's "
                 "S-Cinetone-beschrijving"),
        "functie": "herken_beeldstijlen",
    }


# ---------------------------------------------------------------------------
# 693: meerdere Sony-body's scheiden
# ---------------------------------------------------------------------------

def scheid_sony_bodies(bron) -> dict:
    """693 — Scheid het beeld van meerdere Sony-body's op model.

    Groepeert de clips op het ``modelName`` en het serienummer uit de clip-XML. Zo is
    te zien van welke camera welk materiaal komt — nodig om beelden van verschillende
    body's niet te vermengen en om per camera de instellingen te kunnen herleiden.
    Ontbreekt het model, dan wordt de clip onder 'onbekend' gezet en gezegd waarom.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "scheid_sony_bodies",
            "Geen Sony-clip-XML gevonden; model en serienummer staan niet in de "
            "bestandsnamen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_body: dict[str, dict] = {}
    bewijs = []
    for clip in velden:
        sleutel = clip["model"] or "onbekend"
        body = per_body.setdefault(sleutel, {"model": clip["model"] or None,
                                             "serienummers": set(), "clips": []})
        if clip["serie"]:
            body["serienummers"].add(clip["serie"])
        body["clips"].append(clip["bestand"])
        bewijs.append(f"{clip['bestand']}: model={clip['model'] or '-'}, "
                      f"serie={clip['serie'] or '-'}")
    for body in per_body.values():
        body["serienummers"] = sorted(body["serienummers"])
    return {
        "status": "gevonden",
        "per_body": {k: v for k, v in sorted(per_body.items())},
        "aantal_bodies": len(per_body),
        "onbekend": sorted(c["bestand"] for c in velden if not c["model"]),
        "reden": "",
        "bewijs": bewijs,
        "bron": "Sony NonRealTimeMeta-schema (Device modelName en serialNo)",
        "functie": "scheid_sony_bodies",
    }


# ---------------------------------------------------------------------------
# 694: Sony-snelheid herkennen (vertraging)
# ---------------------------------------------------------------------------

def herken_vertraging(bron) -> dict:
    """694 — Herken opnames in vertraging en houd ze als aparte groep.

    Sony schrijft opnames in vertraging (S&Q / slow motion) soms met een eigen veld in
    de clip-XML weg. Deze functie zoekt dat veld en zet de clips met een vertragings-
    aanduiding apart, zodat ze niet tussen het normale materiaal verdwijnen. Welk veld
    een model gebruikt verschilt per firmware (zie ``NOG_NA_TE_GAAN``); wordt er geen
    vertragingsveld gevonden, dan is de vertraging niet vast te stellen en wordt er
    niets aangenomen.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "herken_vertraging",
            "Geen Sony-clip-XML gevonden; vertraging staat niet in de bestandsnamen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    vertraagd, normaal, bewijs = [], [], []
    for clip in velden:
        bewijs.append(f"{clip['bestand']}: vertragingsveld={clip['vertraging'] or '-'}")
        if clip["vertraging"]:
            vertraagd.append({"bestand": clip["bestand"], "waarde": clip["vertraging"]})
        else:
            normaal.append(clip["bestand"])
    return {
        "status": "gevonden" if vertraagd else "niet vast te stellen",
        "vertraagd": vertraagd,
        "normaal": normaal,
        "reden": ("" if vertraagd else
                  "Geen vertragingsveld in de clip-XML; de opnamesnelheid is niet vast "
                  "te stellen en wordt niet aangenomen."),
        "bewijs": bewijs,
        "bron": "Sony NonRealTimeMeta-schema (S&Q- en framerate-velden)",
        "functie": "herken_vertraging",
    }


# ---------------------------------------------------------------------------
# 695: Sony-ruisbeoordeling
# ---------------------------------------------------------------------------

def beoordeel_ruis(bron) -> dict:
    """695 — Beoordeel de ruis bij hoge gevoeligheid aan de hand van de ISO.

    Leest de ISO of gain uit de clip-XML en waarschuwt bij een hoge gevoeligheid, want
    daar neemt de ruis toe. Het werkelijke ruisniveau is niet uit de metadata te meten
    (zie ``NOG_NA_TE_GAAN``); de functie zegt dat er ook bij. Ontbreekt de ISO, dan is
    er niets te beoordelen en wordt dat gezegd.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "beoordeel_ruis",
            "Geen Sony-clip-XML gevonden; de ISO staat niet in de bestandsnamen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    per_clip, bewijs = [], []
    for clip in velden:
        iso = clip["iso"] or clip["gain"]
        hoog = False
        try:
            hoog = int(float(iso)) >= HOGE_ISO
        except (TypeError, ValueError):
            hoog = False
        bewijs.append(f"{clip['bestand']}: ISO={iso or '-'}"
                      + (" (hoog)" if hoog else ""))
        per_clip.append({"bestand": clip["bestand"], "iso": iso or None,
                         "hoog": hoog})
    zonder = [c["bestand"] for c in per_clip if not c["iso"]]
    return {
        "status": "gevonden" if len(zonder) < len(per_clip) else "niet vast te stellen",
        "clips": per_clip,
        "hoog": [c["bestand"] for c in per_clip if c["hoog"]],
        "zonder_iso": zonder,
        "reden": ("De clip-XML bevat geen ISO- of gainveld; de gevoeligheid is niet vast "
                  "te stellen. Het werkelijke ruisniveau vraagt bovendien een blik op "
                  "het beeld."
                  if len(zonder) == len(per_clip) else
                  "Het werkelijke ruisniveau is niet uit de metadata te meten; bekijk "
                  "het beeld."),
        "bewijs": bewijs,
        "bron": "Sony NonRealTimeMeta-schema (ISOSensitivity/Gain)",
        "functie": "beoordeel_ruis",
    }


# ---------------------------------------------------------------------------
# 696: Sony-glasgegevens
# ---------------------------------------------------------------------------

def lees_glasgegevens(bron) -> dict:
    """696 — Lees de gebruikte objectieven uit de bestanden en leg ze vast.

    Verzamelt over alle clips de unieke objectieven met hun serienummer en
    brandpuntsafstand. Zo is te zien met welk glas de draaidag is geschoten — nuttig
    voor kleurcorrectie (lensprofielen) en voor de administratie. Zonder gegevens in de
    XML wordt dat gezegd; een verzonnen objectief is erger dan geen.
    """
    velden = _velden_van(bron)
    if not velden:
        return _niet_vast_te_stellen(
            "lees_glasgegevens",
            "Geen Sony-clip-XML gevonden; objectiefgegevens staan niet in de "
            "bestandsnamen.",
            [f"{len(_paden(bron))} bestand(en) bekeken"])
    objectieven: dict[str, dict] = {}
    bewijs = []
    for clip in velden:
        naam = clip["lens"] or ""
        if not naam:
            continue
        gegevens = objectieven.setdefault(naam, {"objectief": naam,
                                                 "serienummers": set(), "clips": []})
        if clip["lens_serie"]:
            gegevens["serienummers"].add(clip["lens_serie"])
        gegevens["clips"].append(clip["bestand"])
        bewijs.append(f"{clip['bestand']}: {naam}")
    for gegevens in objectieven.values():
        gegevens["serienummers"] = sorted(gegevens["serienummers"])
    return {
        "status": "gevonden" if objectieven else "niet vast te stellen",
        "objectieven": list(objectieven.values()),
        "aantal": len(objectieven),
        "reden": ("" if objectieven else
                  "In de clip-XML('s) staat geen lensmodel; het gebruikte glas is niet "
                  "vast te stellen."),
        "bewijs": bewijs,
        "bron": "Sony NonRealTimeMeta-schema (het Lens-blok)",
        "functie": "lees_glasgegevens",
    }


# ---------------------------------------------------------------------------
# 697: Sony-updates signaleren
# ---------------------------------------------------------------------------

def signaleer_updates(bron, nieuwste: dict | None = None) -> dict:
    """697 — Meld beschikbare firmware-updates voor de gebruikte Sony-modellen.

    Leest de firmwareversie per model uit de clip-XML en vergelijkt die met een
    meegegeven tabel van de nieuwste versies per model. Zonder zo'n tabel is de
    vergelijking niet te maken: Sony publiceert de nieuwste versies per model op losse
    pagina's die met de tijd veranderen, en die staan niet in ``NOG_NA_TE_GAAN`` als
    vaste tabel (zie daar). De functie zegt dat dan eerlijk in plaats van een update te
    verzinnen.
    """
    apparaten = noteer_sony_firmware(bron)
    if apparaten["status"] == "niet vast te stellen":
        return _niet_vast_te_stellen(
            "signaleer_updates", apparaten["reden"], apparaten["bewijs"])
    modellen = {a["model"]: a["firmware"] for a in apparaten["apparaten"] if a["model"]}
    if not nieuwste:
        return _niet_vast_te_stellen(
            "signaleer_updates",
            "Geen tabel met de nieuwste firmwareversies meegegeven; zonder die tabel is "
            "niet te zeggen of er een update is (Sony publiceert die per model).",
            [f"{m}: {v or 'onbekend'}" for m, v in sorted(modellen.items())])
    updates = []
    for model, versie in sorted(modellen.items()):
        gewenst = nieuwste.get(model)
        if gewenst and versie and gewenst != versie:
            updates.append({"model": model, "huidig": versie, "nieuwste": gewenst})
    return {
        "status": "gevonden",
        "modellen": dict(sorted(modellen.items())),
        "updates": updates,
        "reden": "",
        "bewijs": [f"{m}: huidig {v or 'onbekend'}" for m, v in sorted(modellen.items())],
        "bron": "een meegegeven nieuwste-versietabel (niet standaard in de repo)",
        "functie": "signaleer_updates",
    }


# ---------------------------------------------------------------------------
# 698: Sony-uitleesprofiel per model
# ---------------------------------------------------------------------------

def uitleesprofiel(bron=None, model: str = "") -> dict:
    """698 — Een vast uitleesprofiel per Sony-model om het innemen te versnellen.

    Het profiel zegt welke kaartmappen en bestandsvormen je van dit model verwacht,
    zodat de inname meteen de juiste mappen meeneemt. Is er een kaart of bestandslijst
    meegegeven (``bron``), dan leidt de functie het profiel af uit wat er werkelijk
    staat — dat is het betrouwbaarste bewijs. Anders wordt het model aan een
    familienaam gekoppeld (M4ROOT voor XAVC S/HS, XDROOT voor XDCAM/XAVC-I). Een
    onbekend model zonder kaart is niet vast te stellen.
    """
    paden = _paden(bron)
    if paden:
        mappen: set[str] = set()
        extensies: set[str] = set()
        for pad in paden:
            for deel in pad.parts:
                laag = deel.lower()
                for familie in SONY_KAARTFAMILIES:
                    if laag in familie["mappen"]:
                        mappen.add(laag)
            if pad.suffix:
                extensies.add(pad.suffix.lower())
        gevonden = [f["naam"] for f in SONY_KAARTFAMILIES
                    if any(m in mappen for m in f["mappen"])]
        if gevonden or extensies:
            return {
                "status": "gevonden",
                "model": model or None,
                "families": gevonden,
                "mappen": sorted(mappen),
                "extensies": sorted(extensies),
                "herkomst": "uit de kaart",
                "reden": "",
                "bewijs": ([f"Sony-kaartfamilie: {n}" for n in gevonden]
                           + [f"{len(extensies)} bestandsvorm(en)"]),
                "bron": "inname/cameraherkenning.py (Sony-kaartstructuren)",
                "functie": "uitleesprofiel",
            }
    kaal = (model or "").strip().lower()
    familie = None
    if kaal:
        if any(t in kaal for t in ("a7", "a1", "a9", "ilce", "fx3", "fx30", "zv-", "hxr")):
            familie = SONY_KAARTFAMILIES[1]  # XAVC S/HS in M4ROOT
        elif any(t in kaal for t in ("pxw", "venice", "fx6", "fx9", "xdcam", "bpx", "pxw-",
                                     "f5", "f55")):
            familie = SONY_KAARTFAMILIES[0]  # XDCAM/XAVC-I in XDROOT
    if familie is None:
        return _niet_vast_te_stellen(
            "uitleesprofiel",
            "Geen kaart meegegeven en het model niet aan een Sony-kaartfamilie te "
            "koppelen; het uitleesprofiel is niet vast te stellen.",
            [f"model '{model}'" if model else "geen model en geen kaart"])
    return {
        "status": "gevonden",
        "model": model,
        "families": [familie["naam"]],
        "mappen": list(familie["mappen"]),
        "extensies": list(familie["extensies"]),
        "herkomst": "uit het model",
        "reden": "",
        "bewijs": [f"model '{model}' gekoppeld aan {familie['naam']}"],
        "bron": "inname/cameraherkenning.py (Sony-kaartstructuren)",
        "functie": "uitleesprofiel",
    }


# ---------------------------------------------------------------------------
# 699: Sony naar montage
# ---------------------------------------------------------------------------

#: De stappen om Sony-materiaal in een montageprogramma te laden. De sleutels zijn de
#: programma's die de klant kan gebruiken; de waarde is de werkwijze. Bron: de eigen
#: import- en kaartuitleesmogelijkheden van elk programma.
MONTAGE_STAPPEN: tuple[tuple[str, str], ...] = (
    ("premiere", "Importeer de kaartmap via Media Browser; Premiere leest XAVC-I "
                 "native. Laat de XML-bestanden naast de clips staan voor de metadata."),
    ("avid", "Gebruik de MXF-media (OP-Atom) met de bijbehorende .ALE/.XML; laad de "
             "ALE om de clips te benoemen. Nooit losse MFX-bestanden kopiëren."),
    ("resolve", "Sleep de hele kaartmap in de Media Pool; Resolve leest XAVC-I en "
                "XAVC S. Het kleurprofiel uit de clip-XML wordt herkend."),
    ("davinci", "Sleep de hele kaartmap in de Media Pool; Resolve leest XAVC-I en "
                "XAVC S. Het kleurprofiel uit de clip-XML wordt herkend."),
    ("fcp", "Importeer vanaf de kaartmap; Final Cut leest de Sony-kaartstructuur en "
            "de XML-metadata uit."),
)


def sony_naar_montage(bron, programma: str = "") -> dict:
    """699 — Laad de bestanden direct in het montageprogramma van de klant.

    Verzamelt de mediabestanden en geeft per montageprogramma de stappen om ze te
    laden, met inachtneming van Sony's eigenaardigheden (XML naast de clip, OP-Atom
    niet los kopiëren). Is het programma niet bekend of meegegeven, dan wordt de
    algemene werkwijze gegeven (hele kaartmap importeren) en gezegd dat de specifieke
    stappen dan niet vast te stellen zijn. Er worden geen montagebestanden (AAF e.d.)
    gemaakt; dat vraagt het programma zelf.
    """
    paden = _paden(bron)
    media = [p for p in paden if p.suffix.lower() in (".mp4", ".mov", ".mxf")]
    if not media:
        return _niet_vast_te_stellen(
            "sony_naar_montage",
            "Geen mediabestand (.mp4/.mov/.mxf) onder de ingang; er valt niets in te laden.",
            [f"{len(paden)} bestand(en) bekeken"])
    kaal = (programma or "").strip().lower()
    stap = next((tekst for naam, tekst in MONTAGE_STAPPEN if naam == kaal), "")
    if not stap:
        stap = ("Importeer de hele Sony-kaartmap in het montageprogramma; laat de "
                "XML-bestanden naast de clips staan.")
    return {
        "status": "gevonden",
        "programma": programma or None,
        "clips": sorted(p.name for p in media),
        "aantal": len(media),
        "stappen": [stap],
        "reden": ("" if kaal in {naam for naam, _ in MONTAGE_STAPPEN} else
                  "Het programma is niet bekend; alleen de algemene werkwijze is te "
                  "geven. Montagebestanden (AAF/EDL) maakt het programma zelf."),
        "bewijs": [f"{len(media)} mediabestand(en)"] + [f"bijv. {media[0].name}"],
        "bron": "de eigen importmogelijkheden van elk montageprogramma",
        "functie": "sony_naar_montage",
    }


# ---------------------------------------------------------------------------
# 700: Sony-archief
# ---------------------------------------------------------------------------

def sony_archiefprofiel(bron, bewaartermijn: str | None = None) -> dict:
    """700 — Geef Sony-opnames een vast archiefprofiel met bewaartermijn.

    Stelt het archiefprofiel samen uit de formaten die op de kaart staan (XAVC, MXF,
    enz.) met het advies om de originele bestanden én de XML-metadata bij elkaar te
    bewaren en van een controlesom te voorzien. De bewaartermijn is een afspraak met de
    klant, geen eigenschap van het materiaal (zie ``NOG_NA_TE_GAAN``); is er geen
    termijn meegegeven, dan is die niet vast te stellen en wordt er geen termijn
    aangenomen.
    """
    paden = _paden(bron)
    if not paden:
        return _niet_vast_te_stellen(
            "sony_archiefprofiel",
            "Geen bestand onder de ingang; er is geen materiaal om een archiefprofiel "
            "voor te maken.",
            [])
    extensies = sorted({p.suffix.lower() for p in paden if p.suffix})
    heeft_xml = any(p.suffix.lower() == ".xml" for p in paden)
    return {
        "status": "gevonden",
        "bestandsvormen": extensies,
        "xml_aanwezig": heeft_xml,
        "bewaartermijn": bewaartermijn if bewaartermijn else None,
        "advies": ("Bewaar de originele mediabestanden samen met de XML-metadata; die "
                   "horen bij elkaar.",
                   "Maak van elk bestand een controlesom (bijvoorbeeld SHA-256) en "
                   "bewaar die bij het archief.",
                   "Zet de bewaartermijn vast met de klant voordat je iets opruimt."),
        "reden": ("" if bewaartermijn else
                  "Geen bewaartermijn meegegeven; die is een klantafspraak en niet uit "
                  "het materiaal vast te stellen."),
        "bewijs": [f"{len(paden)} bestand(en)"] + [f"vorm {e}" for e in extensies],
        "bron": "archiefbeleid (bewaartermijn) en Sony's kaartstructuur (XML bij de clip)",
        "functie": "sony_archiefprofiel",
    }


# ---------------------------------------------------------------------------
# De optietabel en weergave
# ---------------------------------------------------------------------------

#: De twintig opties van groep AJ met per rij de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (681, "Sony-profielen herkennen", "herken_sony_profielen"),
    (682, "XAVC-formaten splitsen", "splits_xavc_formaten"),
    (683, "Twee kaartslots uitlezen", "twee_kaartslots"),
    (684, "Sony-tijdcode bewaren", "bewaar_sony_tijdcode"),
    (685, "Objectiefgegevens uitlezen", "lees_objectiefgegevens"),
    (686, "Sony-menu instellingen", "bewaar_menuprofiel"),
    (687, "Log-opnames herkennen", "herken_log_opnames"),
    (688, "Sony-audiosporen koppelen", "koppel_audiosporen"),
    (689, "Proxy bij inname", "proxy_bij_inname"),
    (690, "Sony-firmware noteren", "noteer_sony_firmware"),
    (691, "Sony-sensorformaat labelen", "label_sensorformaat"),
    (692, "Sony-beeldstijlen", "herken_beeldstijlen"),
    (693, "Meerdere Sony-body's", "scheid_sony_bodies"),
    (694, "Sony-snelheid herkennen", "herken_vertraging"),
    (695, "Sony-ruisbeoordeling", "beoordeel_ruis"),
    (696, "Sony-glasgegevens", "lees_glasgegevens"),
    (697, "Sony-updates signaleren", "signaleer_updates"),
    (698, "Sony-sleepprofiel", "uitleesprofiel"),
    (699, "Sony naar montage", "sony_naar_montage"),
    (700, "Sony-archief", "sony_archiefprofiel"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de opties van groep AJ."""
    regels = ["Sony-camera-ecosysteem (500-boek 681-700)", "",
              f"{'NR':>3}  {'FUNCTIE':<26} TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {functie:<26} {titel}")
    regels += ["", "Sony-kaartfamilies:"]
    for familie in SONY_KAARTFAMILIES:
        regels.append(f"  {familie['naam']}")
    regels += ["", "Nog na te gaan (staat niet in een tabel; nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)
