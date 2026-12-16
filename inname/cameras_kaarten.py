"""Camera's en kaarten: groep A van het 250-boek (opties 1-19).

Deze module gaat over de vraag die elke draaidag terugkomt: *wat hangt er aan de
lezer, wat staat erop, en klopt dat met wat ik verwacht?* Een kaart is geen
doorgeefluik van bytes maar een drager met een eigen structuur, een eigen
geschiedenis en een camera die er zijn eigen rommel op achterlaat.

Wat de module per optie doet:

* **Weten wie je voor je hebt** (1, 2, 13): de vaste instellingen en de verwachte
  mapstructuur per merk en model, het kaarttype (CFexpress, SD, CFast of SxS) uit
  de bestandsnamen en mappen halen, en de afwijkende structuur van drones en
  actioncams herkennen.
* **Sets en nummers** (3, 9, 16, 19): de A- en B-kaart van één camera als set
  innemen en koppelen, gaten in de clipnummering vinden, de cameranaam als
  mapniveau opbouwen, en een nieuwe kaart op dezelfde draaidag doorlopend nummeren.
* **Vastleggen wat je zag** (4, 6): het serienummer van de kaart bewaren voor het
  terugvinden, en per kaart-ID bijhouden wanneer en hoe vaak hij eerder binnen was.
* **Controle** (5, 8, 10, 14): de kopteksten van bestanden tegen de extensie
  leggen, dubbele opnamen aan de tijdcode herkennen, de klokafwijking van de camera
  uitrekenen, en dezelfde kaart via een tweede lezer nalezen en vergelijken.
* **Scheiden en zoeken** (7, 11, 12): bestanden buiten de standaardmappen vinden,
  RAW en proxy uit elkaar houden, en externe audiorecorders als aparte bron innemen.
* **Uit de metadata halen** (17, 18): de firmwareversie en de opnamelocatie, of
  eerlijk zeggen dat ze er niet in staan.
* **Schoonhouden** (15): de bestanden die een camera altijd meestuurt maar die je
  nooit nodig hebt, met de uitsluitlijst erbij.

Alles rekent met de standaardbibliotheek; er komt geen pakket bij. Waar iets
weggeschreven wordt, gebeurt dat alleen in het bestand of de map die de aanroeper
aanwijst.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path

# --------------------------------------------------------------------------
# Vaste tabellen: de kennis waarop de functies steunen
# --------------------------------------------------------------------------

#: De vaste instellingen en de verwachte mapstructuur per cameramerk en -model.
CAMERAPROFIELEN: tuple[dict, ...] = (
    {"merk": "Sony", "model": "FX6", "codec": "XAVC-I (MXF/MP4)",
     "kleurruimte": "S-Gamut3.Cine/S-Log3", "tijdcode": "vrijloop, 25 fps",
     "mappen": ("private/m4root/clip", "private/m4root/sub"),
     "oproep": "Sony FX6"},
    {"merk": "Sony", "model": "FX3", "codec": "XAVC S-I (MP4)",
     "kleurruimte": "S-Gamut3.Cine/S-Log3", "tijdcode": "vrijloop, 25 fps",
     "mappen": ("private/m4root/clip", "private/m4root/sub"),
     "oproep": "Sony FX3"},
    {"merk": "ARRI", "model": "ALEXA 35", "codec": "ProRes 4444 XQ",
     "kleurruimte": "LogC4 / ARRI Wide Gamut 4", "tijdcode": "vrijloop of extern",
     "mappen": ("arri", "arri/card"),
     "oproep": "ARRI ALEXA 35"},
    {"merk": "RED", "model": "V-RAPTOR", "codec": "R3D (REDCODE)",
     "kleurruimte": "IPP2 / REDWideGamutRGB", "tijdcode": "extern of vrijloop",
     "mappen": (".rdm", ".rdc"),
     "oproep": "RED V-RAPTOR"},
    {"merk": "Blackmagic", "model": "URSA Cine", "codec": "BRAW",
     "kleurruimte": "BMD Film Gen 5", "tijdcode": "vrijloop, 25 fps",
     "mappen": ("dcim", "dcim/100bmd"),
     "oproep": "Blackmagic URSA"},
    {"merk": "Canon", "model": "EOS C70", "codec": "XF-AVC / XF-HEVC",
     "kleurruimte": "Cinema Gamut / C-Log3", "tijdcode": "vrijloop, 25 fps",
     "mappen": ("dcim", "xfvc", "contents"),
     "oproep": "Canon EOS C70"},
    {"merk": "DJI", "model": "Inspire 3", "codec": "ProRes 422 HQ",
     "kleurruimte": "D-Log", "tijdcode": "vrijloop, 25 fps",
     "mappen": ("dcim", "dcim/100media"),
     "oproep": "DJI Inspire 3"},
    {"merk": "GoPro", "model": "HERO12", "codec": "HEVC (MP4)",
     "kleurruimte": "GP-Log / natuurlijk", "tijdcode": "vrijloop",
     "mappen": ("dcim/100gopro",),
     "oproep": "GoPro HERO12"},
)

#: De kaartsoorten die je aan de lezer kunt hangen, met de leesroute erbij. De
#: kenmerken zijn de mapnamen, de volume-aanduiding en de bestandsvormen waar een
#: kaart zich mee verraadt.
KAARTTYPES: tuple[dict, ...] = (
    {"naam": "SxS", "leesroute": "Sony SxS-lezer via ExpressCard (PCIe)",
     "volume_woorden": ("sxs", "sxsv"), "mappen": ("xdroot", "bpx"),
     "extensies": (".smi", ".bim", ".mxf")},
    {"naam": "CFast", "leesroute": "CFast 2.0-lezer via USB 3 (UASP)",
     "volume_woorden": ("cfast",), "mappen": ("arri",),
     "extensies": (".ari",)},
    {"naam": "CFexpress", "leesroute": "CFexpress Type B-lezer via USB 3.2 / Thunderbolt",
     "volume_woorden": ("cfe", "cfexpress"), "mappen": ("dcim",),
     "extensies": (".braw", ".r3d", ".crm")},
    {"naam": "SD", "leesroute": "SD UHS-II-lezer via USB 3",
     "volume_woorden": ("sd", "sdcard", "no_name"), "mappen": ("dcim", "gopro"),
     "extensies": (".mp4", ".jpg", ".lrv")},
)

#: De afwijkende structuren van drones en actioncams.
DRONE_PROFIELEN: tuple[dict, ...] = (
    {"naam": "DJI", "kenmerken": ("dji_", "100media"), "bijzonderheid":
        "De teller loopt per map: na 0999 begint de camera in 101MEDIA opnieuw bij DJI_0001."},
    {"naam": "GoPro", "kenmerken": ("gopr", "gh0", "gx0", "100gopro"), "bijzonderheid":
        "Een lange opname is in hoofdstukken geknipt (GH010042, GH020042); samen één film."},
    {"naam": "Insta360", "kenmerken": (".insv", "camera01"), "bijzonderheid":
        "Eén .insv bevat beide lenzen; de .pb-calibratie staat in MISC/Camera01."},
    {"naam": "DJI Action", "kenmerken": ("dji_", ".lrf"), "bijzonderheid":
        "Naast de MP4 staat een .LRF-voorbeeldbestand en een .SRT met meetgegevens."},
)

#: Bestanden die een camera standaard meestuurt maar die je bij de ingest nooit nodig
#: hebt. Per merk, met de reden erbij zodat een uitzondering te verantwoorden is.
UITSLUITING: tuple[dict, ...] = (
    {"merk": "Sony", "patronen": (".thm", "thmbnl", "avf_info"), "waarom":
        "Sony schrijft .THM-voorbeeldjes en systeemmappen die niets toevoegen."},
    {"merk": "GoPro", "patronen": (".lrv", ".thm", "gopro/misc"), "waarom":
        "De .LRV-voorbeeldbestanden en .THM-beeldjes zijn overtollig naast de MP4."},
    {"merk": "Canon", "patronen": ("misc", ".dr", ".ind"), "waarom":
        "Canon bewaart op de kaart eigen indexbestanden die de software opnieuw opbouwt."},
    {"merk": "ARRI", "patronen": ("arri/.tmp", "*.log"), "waarom":
        "Tijdelijke schrijfbestanden van de camera mogen weg als de opname compleet is."},
)

#: Bestandsvormen die als RAW (of ruw negatief) gelden.
RAW_EXTENSIES = (".r3d", ".braw", ".crm", ".dng", ".mxf", ".krw", ".cine", ".nef",
                 ".raf", ".arw", ".ari", ".mov")
#: Bestandsvormen die als lichte proxy of voorbeeld gelden.
PROXY_EXTENSIES = (".lrv", ".lrf", ".thm", ".prx", ".pb")
#: Bestandsvormen die als extern geluid gelden.
AUDIO_EXTENSIES = (".wav", ".sda", ".bwf", ".mp3", ".flac", ".aif", ".aiff")

#: De koptekst (magic bytes) die bij een bestandsvorm hoort, met de plek waar die
#: begint. Zonder deze controle glipt een verwisseld of half bestand erdoor.
EXT_KOP: dict[str, tuple[int, bytes]] = {
    ".mov": (4, b"ftyp"), ".mp4": (4, b"ftyp"), ".m4v": (4, b"ftyp"),
    ".mxf": (0, b"\x06\x0e\x2b\x34"), ".wav": (0, b"RIFF"), ".avi": (0, b"RIFF"),
    ".jpg": (0, b"\xff\xd8\xff"), ".jpeg": (0, b"\xff\xd8\xff"),
    ".png": (0, b"\x89PNG"), ".pdf": (0, b"%PDF"),
    ".tif": (0, b"II*\x00"), ".tiff": (0, b"II*\x00"),
}


class KaartError(ValueError):
    """Een kaarthandeling die niet kan of niet zou moeten — met uitleg."""


# --------------------------------------------------------------------------
# Hulpmiddelen voor het bijhouden in een bestand
# --------------------------------------------------------------------------

def _bijschrijven(pad: Path, regel: dict) -> None:
    """Schrijf één JSON-regel bij, ook als een vorige schrijfactie half afliep.

    Eindigt het bestand niet op een nieuwe regel, zet die er dan eerst neer: anders
    plakt de nieuwe regel aan het halve record vast en gaan ze allebei verloren.
    """
    pad.parent.mkdir(parents=True, exist_ok=True)
    if pad.is_file():
        with pad.open("rb") as inp:
            inp.seek(0, 2)
            if inp.tell():
                inp.seek(-1, 2)
                if inp.read(1) != b"\n":
                    with pad.open("a", encoding="utf-8") as uit:
                        uit.write("\n")
    with pad.open("a", encoding="utf-8") as uit:
        uit.write(json.dumps(regel, ensure_ascii=False) + "\n")


def _lees_regels(pad: Path) -> list[dict]:
    """Lees JSON-regels; een half geschreven regel mag de rest niet onleesbaar maken."""
    if not pad.is_file():
        return []
    uit = []
    for regel in pad.read_text(encoding="utf-8").splitlines():
        if not regel.strip():
            continue
        try:
            uit.append(json.loads(regel))
        except json.JSONDecodeError:
            continue
    return uit


def _tijd_naar_seconden(tekst: str) -> int:
    """Zet 'UU:MM:SS' om in seconden sinds middernacht; weiger iets anders luid."""
    delen = str(tekst).strip().split(":")
    if len(delen) == 3:
        uur, minuut, seconde = delen
    elif len(delen) == 2:
        uur, minuut, seconde = "0", delen[0], delen[1]
    else:
        raise KaartError(f"'{tekst}' is geen tijd (gebruik UU:MM:SS)")
    try:
        totaal = int(uur) * 3600 + int(minuut) * 60 + int(seconde)
    except ValueError as fout:
        raise KaartError(f"'{tekst}' is geen tijd (gebruik UU:MM:SS)") from fout
    return totaal


def _tijdcode_naar_frames(tekst: str, fps: int = 25) -> int:
    """Zet 'UU:MM:SS:FF' (tijdcode met frames) om in een aantal frames."""
    delen = str(tekst).strip().split(":")
    if len(delen) != 4:
        raise KaartError(f"'{tekst}' is geen tijdcode (gebruik UU:MM:SS:FF)")
    uur, minuut, seconde, frame = (int(deel) for deel in delen)
    return ((uur * 60 + minuut) * 60 + seconde) * fps + frame


# --------------------------------------------------------------------------
# 1: cameraprofielen per merk — de vaste instellingen en de verwachte structuur
# --------------------------------------------------------------------------

def cameraprofiel(merk: str, model: str | None = None) -> dict:
    """1 — Het profiel (instellingen en verwachte mapstructuur) van een camera.

    Zonder model wordt het eerste profiel van dat merk gegeven. Een onbekend merk
    of model wordt geweigerd in plaats van stilzwijgend iets te verzinnen: een
    verkeerd profiel leidt tot een verkeerd ingest-advies.
    """
    kaal_merk = (merk or "").strip().casefold()
    kaal_model = (model or "").strip().casefold()
    treffers = [p for p in CAMERAPROFIELEN if p["merk"].casefold() == kaal_merk]
    if kaal_model:
        treffers = [p for p in treffers if p["model"].casefold() == kaal_model]
    if not treffers:
        raise KaartError(f"Onbekend cameraprofiel voor merk '{merk}'"
                         + (f" model '{model}'" if model else ""))
    profiel = dict(treffers[0])
    profiel["mappen"] = tuple(profiel["mappen"])
    return profiel


def toets_mapstructuur(profiel: dict, aanwezig) -> dict:
    """1 — Toets welke verwachte mappen op de kaart staan en welke ontbreken.

    `aanwezig` is een verzameling, lijst of tuple van mapnamen die op de kaart zijn
    gevonden (kleine letters, met '/' als scheiding).
    """
    gevonden_set = {str(deel).strip().lower().strip("/") for deel in aanwezig}
    gevonden, ontbreekt = [], []
    for map_ in profiel.get("mappen", ()):
        kaal = str(map_).strip().lower().strip("/")
        if kaal in gevonden_set or any(kaal in g for g in gevonden_set):
            gevonden.append(map_)
        else:
            ontbreekt.append(map_)
    return {"camera": profiel.get("oproep") or profiel.get("model", ""),
            "gevonden": gevonden, "ontbreekt": ontbreekt,
            "compleet": not ontbreekt,
            "tekst": ("De verwachte mappen staan er allemaal." if not ontbreekt else
                      "Deze verwachte mappen ontbreken: " + ", ".join(ontbreekt) + ".")}


# --------------------------------------------------------------------------
# 2: kaarttype-herkenning — welk type kaart, en langs welke route lezen
# --------------------------------------------------------------------------

def _scan_map(bron: str | Path, max_diepte: int = 5):
    """Loop een kaartmap door: mappen, extensies en bestandsnamen (begrensd)."""
    map_ = Path(bron)
    mappen, extensies, namen = [], [], []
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
        namen.append(pad.name.lower())
        extensies.append(pad.suffix.lower())
    return mappen, extensies, namen


def kaarttype(*, volume: str = "", mappen=(), bestanden=(), extensies=()) -> dict:
    """2 — Herken het kaarttype en kies de juiste leesroute.

    De herkenning weegt de volume-aanduiding (sterk bewijs), de mapnamen en de
    bestandsvormen. Zonder duidelijke treffer zegt de functie dat ze het niet weet
    en geldt het veilige advies: een universele USB-lezer gebruiken.
    """
    volume_laag = (volume or "").strip().lower()
    map_set = {str(m).strip().lower().strip("/") for m in mappen}
    ext_set = {str(e).strip().lower() for e in extensies}
    for naam in bestanden:
        staart = Path(str(naam)).suffix.lower()
        if staart:
            ext_set.add(staart)

    treffers = []
    for soort in KAARTTYPES:
        punten = 0
        bewijs = []
        if volume_laag and any(woord in volume_laag for woord in soort["volume_woorden"]):
            punten += 3
            bewijs.append(f"volume '{volume}'")
        for map_ in soort["mappen"]:
            if any(map_ in m for m in map_set):
                punten += 2
                bewijs.append(f"map '{map_}'")
        for ext in soort["extensies"]:
            if ext in ext_set:
                punten += 1
                bewijs.append(f"bestandsvorm {ext}")
        if punten:
            treffers.append({"naam": soort["naam"], "leesroute": soort["leesroute"],
                             "punten": punten, "bewijs": bewijs})
    treffers.sort(key=lambda t: (-t["punten"], t["naam"]))
    beste = treffers[0] if treffers and treffers[0]["punten"] >= 2 else None
    if beste:
        return {"kaarttype": beste["naam"], "leesroute": beste["leesroute"],
                "zekerheid": "herkend", "bewijs": beste["bewijs"], "treffers": treffers,
                "tekst": f"{beste['naam']}-kaart herkend; lees via {beste['leesroute']}."}
    return {"kaarttype": "", "leesroute": "universele USB-lezer",
            "zekerheid": "onbekend", "bewijs": [], "treffers": treffers,
            "tekst": "Kaarttype niet met zekerheid te herkennen; gebruik een universele lezer."}


def kaarttype_uit_map(bron: str | Path, *, volume: str = "") -> dict:
    """2 — Zoals `kaarttype`, maar leest de mappen en bestanden zelf uit de kaart."""
    mappen, extensies, namen = _scan_map(bron)
    return kaarttype(volume=volume, mappen=mappen, bestanden=namen, extensies=extensies)


# --------------------------------------------------------------------------
# 3: meerdere kaarten per camera — de A- en B-kaart als set
# --------------------------------------------------------------------------

def kaartset(kaarten: list[dict]) -> dict:
    """3 — Breng de kaarten van één camera samen en koppel ze tot een set.

    `kaarten` is een lijst met per kaart `camera`, `kaart_id`, `rol` ('A' of 'B') en
    optioneel `clips` (namen). De functie groepeert per camera, meldt welke camera
    nog maar één kaart heeft, en waarschuwt als dezelfde clip op beide kaarten
    staat — dat betekent dubbel ingelezen of per ongeluk gekopieerd materiaal.
    """
    per_camera: dict[str, dict] = {}
    for kaart in kaarten:
        camera = str(kaart.get("camera") or kaart.get("camera_id") or "?")
        rol = str(kaart.get("rol") or kaart.get("kaart") or "").upper()
        item = per_camera.setdefault(camera, {"kaarten": {}, "clips": {}})
        item["kaarten"][rol] = str(kaart.get("kaart_id") or "")
        item["clips"][rol] = [str(c) for c in kaart.get("clips", [])]

    uit: dict[str, dict] = {}
    onvolledig = []
    for camera, data in per_camera.items():
        rollen = sorted(r for r in data["kaarten"] if r)
        volledig = {"A", "B"}.issubset(set(rollen))
        overlap = []
        if "A" in data["clips"] and "B" in data["clips"]:
            overlap = sorted(set(data["clips"]["A"]) & set(data["clips"]["B"]))
        uit[camera] = {"rollen": rollen, "kaarten": data["kaarten"],
                       "volledig": volledig, "overlap": overlap}
        if not volledig:
            onvolledig.append(camera)
    return {"per_camera": uit, "onvolledig": onvolledig,
            "tekst": ("Alle camera's hebben een complete set." if not onvolledig else
                      "Nog maar één kaart gezien van: " + ", ".join(onvolledig) + ".")}


# --------------------------------------------------------------------------
# 4: kaartserienummers vastleggen — bewaren voor het terugvinden
# --------------------------------------------------------------------------

class Kaartserienummers:
    """4 — Leg het serienummer van een kaart vast bij de ingest.

    Het register is een bestand met JSON-regels: één regel per kaart met het
    kaart-ID, het serienummer en het moment. Zo is later terug te vinden welke
    fysieke kaart achter een innamemap zit, en of een aangeboden kaart dezelfde is
    als de kaart die eerder onder dat ID binnen was.
    """

    def __init__(self, register_pad: str | Path):
        self.pad = Path(register_pad)

    def inhoud(self) -> list[dict]:
        """Alle vastgelegde kaarten, in volgorde van binnenkomst."""
        return _lees_regels(self.pad)

    def vastleggen(self, *, kaart_id: str, serienummer: str, camera: str = "",
                   nu: datetime | None = None) -> dict:
        """Leg het serienummer van een kaart vast onder zijn kaart-ID."""
        moment = (nu or datetime.now()).isoformat(timespec="seconds")
        regel = {"datum": moment, "kaart_id": kaart_id,
                 "serienummer": str(serienummer).strip(), "camera": camera}
        _bijschrijven(self.pad, regel)
        return regel

    def serienummer_van(self, kaart_id: str) -> str | None:
        """Het laatst vastgelegde serienummer voor dit kaart-ID, of ``None``."""
        nummers = [r.get("serienummer") for r in self.inhoud()
                   if r.get("kaart_id") == kaart_id and r.get("serienummer")]
        return nummers[-1] if nummers else None

    def vergelijk(self, *, kaart_id: str, serienummer: str) -> dict:
        """Is de aangeboden kaart dezelfde als eerder onder dit ID vastgelegd?"""
        bekend = self.serienummer_van(kaart_id)
        if bekend is None:
            return {"kaart_id": kaart_id, "serienummer": serienummer, "gelijk": None,
                    "tekst": f"Voor '{kaart_id}' is nog geen serienummer vastgelegd."}
        gelijk = bekend == str(serienummer).strip()
        return {"kaart_id": kaart_id, "serienummer": str(serienummer).strip(),
                "eerder": bekend, "gelijk": gelijk,
                "tekst": (f"'{kaart_id}' is dezelfde kaart als eerder."
                          if gelijk else
                          f"'{kaart_id}' heeft nu serienummer {serienummer} maar had "
                          f"{bekend}: andere kaart onder hetzelfde ID.")}


# --------------------------------------------------------------------------
# 5: formaatcontrole — waarschuwen bij een afwijkend geformatteerde kaart
# --------------------------------------------------------------------------

def formaatcontrole(bestanden: list[dict]) -> dict:
    """5 — Leg de koptekst van elk bestand naast zijn extensie.

    `bestanden` is een lijst met per bestand `naam` en optioneel `kop` (de eerste
    bytes van het bestand). Een .mov die niet met 'ftyp' begint, of een .wav zonder
    RIFF-kop, hoort wantrouwen te wekken: dat kan een verwisseld of half bestand
    zijn. Ontbreekt de kop, dan is er niets te controleren en dat wordt gezegd in
    plaats van goedkeuring.
    """
    afwijkingen, ok, onbekend, ongecontroleerd = [], [], [], []
    for bestand in bestanden:
        naam = str(bestand.get("naam", ""))
        staart = Path(naam).suffix.lower()
        verwacht = EXT_KOP.get(staart)
        if verwacht is None:
            onbekend.append(naam)
            continue
        kop = bestand.get("kop")
        if kop is None:
            ongecontroleerd.append(naam)
            continue
        if isinstance(kop, str):
            kop = kop.encode("latin-1", "ignore")
        verschuiving, magie = verwacht
        if bytes(kop)[verschuiving:verschuiving + len(magie)] == magie:
            ok.append(naam)
        else:
            afwijkingen.append({"naam": naam, "extensie": staart,
                                "verwacht": magie.hex(), "gevonden": bytes(kop)[:8].hex()})
    return {"afwijkingen": afwijkingen, "ok": ok, "onbekend": onbekend,
            "ongecontroleerd": ongecontroleerd, "schoon": not afwijkingen,
            "tekst": (f"Alle {len(ok)} gecontroleerde bestanden kloppen met hun vorm."
                      if not afwijkingen else
                      f"{len(afwijkingen)} bestand(en) wijken af van hun vorm; "
                      "controleer ze voordat je ze inneemt.")}


# --------------------------------------------------------------------------
# 6: kaartgeschiedenis — per kaart-ID wanneer en hoe vaak eerder ingenomen
# --------------------------------------------------------------------------

class Kaartgeschiedenis:
    """6 — Houd per kaart-ID bij wanneer en hoe vaak de kaart eerder binnen was.

    Elke ingest schrijft één regel weg met het kaart-ID, de camera en het moment.
    Daaruit volgt het aantal innamen, de eerste en de laatste keer, en of deze kaart
    al eens onder een andere camera is gezien — dat laatste wijst op een verwisselde
    of verkeerd gelabelde kaart.
    """

    def __init__(self, register_pad: str | Path):
        self.pad = Path(register_pad)

    def noteer(self, *, kaart_id: str, camera: str = "", nu: datetime | None = None) -> dict:
        """Schrijf een innamemoment van een kaart weg."""
        moment = (nu or datetime.now()).isoformat(timespec="seconds")
        regel = {"datum": moment, "kaart_id": kaart_id, "camera": camera}
        _bijschrijven(self.pad, regel)
        return regel

    def geschiedenis(self, kaart_id: str) -> list[dict]:
        """Alle innamemomenten van één kaart, oud naar nieuw."""
        return sorted((r for r in _lees_regels(self.pad) if r.get("kaart_id") == kaart_id),
                      key=lambda r: r.get("datum", ""))

    def samenvatting(self, kaart_id: str) -> dict:
        """Hoe vaak en wanneer deze kaart eerder is ingenomen, en door welke camera's."""
        regels = self.geschiedenis(kaart_id)
        if not regels:
            return {"kaart_id": kaart_id, "aantal": 0, "eerste": None, "laatste": None,
                    "cameras": [], "tekst": f"Kaart '{kaart_id}' is niet eerder ingenomen."}
        cameras = sorted({str(r.get("camera", "")) for r in regels if r.get("camera")})
        return {"kaart_id": kaart_id, "aantal": len(regels),
                "eerste": regels[0].get("datum"), "laatste": regels[-1].get("datum"),
                "cameras": cameras,
                "tekst": (f"Kaart '{kaart_id}' is {len(regels)}× eerder ingenomen, "
                          f"het laatst op {regels[-1].get('datum', '?')}; "
                          f"camera's: {', '.join(cameras) if cameras else 'onbekend'}.")}


# --------------------------------------------------------------------------
# 7: verloren bestanden zoeken — de kaart tegen de standaardmappen en het manifest
# --------------------------------------------------------------------------

def _in_standaardmap(pad: str, standaardmappen) -> bool:
    """Valt dit bestandspad binnen een van de standaardmappen van de camera?"""
    delen = [deel.lower() for deel in str(pad).replace("\\", "/").split("/")]
    for map_ in standaardmappen:
        kaal = str(map_).lower().strip("/")
        if not kaal:
            continue
        for i in range(len(delen)):
            if "/".join(delen[i:i + len(kaal.split("/"))]) == kaal:
                return True
    return False


def verloren_bestanden(paden, *, standaardmappen=(), manifest=None) -> dict:
    """7 — Vind bestanden die buiten de standaardmappen van de camera staan.

    `paden` zijn de bestanden die op de kaart staan. Wat niet onder een van de
    `standaardmappen` valt, is verdacht: de camera hoorde het daar niet neer te
    leggen, dus het kan een verborgen opname of achtergebleven bestand zijn. Wordt
    een `manifest` meegegeven (de lijst die je verwachtte), dan worden ook de
    bestanden op de kaart die niet in het manifest staan en de manifest-regels die
    niet op de kaart staan genoemd.
    """
    standaard = [str(p).replace("\\", "/") for p in paden]
    buiten = [p for p in standaard if not _in_standaardmap(p, standaardmappen)]
    uit = {"buiten_standaard": sorted(buiten), "aantal": len(standaard),
           "niet_in_manifest": [], "niet_op_kaart": []}
    if manifest is not None:
        kaart_set = {p.lower() for p in standaard}
        manifest_lijst = [str(m).replace("\\", "/") for m in manifest]
        manifest_set = {m.lower() for m in manifest_lijst}
        uit["niet_in_manifest"] = sorted(p for p in standaard if p.lower() not in manifest_set)
        uit["niet_op_kaart"] = sorted(m for m in manifest_lijst if m.lower() not in kaart_set)
    aantal_weg = len(uit["buiten_standaard"]) + len(uit["niet_in_manifest"]) + len(uit["niet_op_kaart"])
    uit["tekst"] = ("Alles staat binnen de standaardmappen en klopt met het manifest."
                    if aantal_weg == 0 else
                    f"{aantal_weg} bestand(en) om na te kijken: "
                    f"{len(uit['buiten_standaard'])} buiten de standaardmappen, "
                    f"{len(uit['niet_in_manifest'])} niet in het manifest, "
                    f"{len(uit['niet_op_kaart'])} ontbreken op de kaart.")
    return uit


# --------------------------------------------------------------------------
# 8: dubbele opname-detectie — overlappende tijdcode
# --------------------------------------------------------------------------

def dubbele_opnamen(clips: list[dict], *, fps: int = 25) -> dict:
    """8 — Markeer clips met overlappende tijdcode als vermoedelijk dubbel opgenomen.

    `clips` is een lijst met per clip `naam`, `start_tc` en `eind_tc` in
    'UU:MM:SS:FF'. Twee clips die elkaar in de tijd overlappen kunnen hetzelfde
    moment twee keer bevatten — een vergissing bij het verwisselen van kaarten of
    een tweede opname ter controle.
    """
    ontleed = []
    for clip in clips:
        try:
            start = _tijdcode_naar_frames(clip["start_tc"], fps)
            eind = _tijdcode_naar_frames(clip["eind_tc"], fps)
        except (KeyError, KaartError) as fout:
            raise KaartError(f"Clip zonder bruikbare tijdcode: {fout}") from fout
        ontleed.append((str(clip.get("naam", "?")), start, eind))
    paren = []
    for i in range(len(ontleed)):
        for j in range(i + 1, len(ontleed)):
            naam_a, a_start, a_eind = ontleed[i]
            naam_b, b_start, b_eind = ontleed[j]
            overlap = min(a_eind, b_eind) - max(a_start, b_start)
            if overlap > 0:
                paren.append({"eerste": naam_a, "tweede": naam_b,
                              "overlap_frames": overlap,
                              "overlap_seconden": round(overlap / fps, 3)})
    return {"clips": len(ontleed), "overlap": paren, "verdacht": bool(paren),
            "tekst": ("Geen overlappende tijdcode gevonden." if not paren else
                      f"{len(paren)} paar/paren met overlappende tijdcode; "
                      "controleer op dubbel opgenomen materiaal.")}


# --------------------------------------------------------------------------
# 9: clipnummer-controle — gaten in de nummering melden
# --------------------------------------------------------------------------

def clipnummer_controle(nummers) -> dict:
    """9 — Meld gaten in de clipnummering.

    `nummers` is een lijst met clipnamen ('A001C001') of losse getallen. De functie
    haalt het clipnummer eruit en meldt wat er tussen het laagste en het hoogste
    nummer ontbreekt (bijvoorbeeld C001 en dan C003), plus nummers die vaker
    voorkomen.
    """
    gevonden: list[int] = []
    for nummer in nummers:
        if isinstance(nummer, int):
            gevonden.append(nummer)
            continue
        tekst = str(nummer)
        treffer = re.search(r"c(\d+)", tekst, re.IGNORECASE)
        if treffer:
            gevonden.append(int(treffer.group(1)))
            continue
        staart = re.search(r"(\d+)$", tekst)
        if staart:
            gevonden.append(int(staart.group(1)))
    uniek = sorted(set(gevonden))
    gaten = []
    if uniek:
        gaten = [n for n in range(uniek[0], uniek[-1] + 1) if n not in set(uniek)]
    dubbel = sorted({n for n in gevonden if gevonden.count(n) > 1})
    return {"gevonden": uniek, "aantal": len(gevonden), "gaten": gaten, "dubbel": dubbel,
            "compleet": not gaten,
            "tekst": ("De nummering is sluitend." if not gaten else
                      "Gaten in de nummering bij: " + ", ".join(str(g) for g in gaten)
                      + "; controleer of die clips ontbreken of gewist zijn.")}


# --------------------------------------------------------------------------
# 10: camera-klok afwijking — het verschil tussen cameratijd en werkelijke tijd
# --------------------------------------------------------------------------

def klokafwijking(camera_tijd: str, werkelijke_tijd: str) -> dict:
    """10 — Reken het verschil uit tussen de klok van de camera en de echte tijd.

    Beide tijden zijn 'UU:MM:SS'. Een camera die voor of achter loopt vervuilt de
    sortering van clips en de koppeling met los geluid; daarom wordt de afwijking in
    seconden met richting gemeld, ook als hij klein is.
    """
    camera = _tijd_naar_seconden(camera_tijd)
    werkelijk = _tijd_naar_seconden(werkelijke_tijd)
    verschil = camera - werkelijk
    # Rond middernacht: een verschil groter dan een half etmaal is in werkelijkheid
    # een klein verschil aan de andere kant van de dag.
    if verschil > 12 * 3600:
        verschil -= 24 * 3600
    elif verschil < -12 * 3600:
        verschil += 24 * 3600
    if verschil > 0:
        richting = "voor"
    elif verschil < 0:
        richting = "achter"
    else:
        richting = "gelijk"
    return {"verschil_seconden": verschil, "richting": richting,
            "te_groot": abs(verschil) > 60,
            "tekst": ("De cameraklok loopt gelijk met de echte tijd." if verschil == 0 else
                      f"De cameraklok loopt {abs(verschil)} seconde(n) {richting} op de "
                      "echte tijd.")}


# --------------------------------------------------------------------------
# 11: RAW- en proxykaarten scheiden
# --------------------------------------------------------------------------

def raw_en_proxy(bestanden) -> dict:
    """11 — Houd RAW en proxy uit elkaar en koppel proxy's aan hun RAW.

    `bestanden` is een lijst met bestandsnamen. Camera's die naast RAW ook lichte
    proxy's wegschrijven (GoPro .LRV, DJI .LRF, Sony in de SUB-map) zetten die naast
    het origineel. De functie splitst ze en zoekt per RAW-bestand de bijbehorende
    proxy, zodat een proxy nooit voor het origineel wordt aangezien.
    """
    ruw, proxy, overig = [], [], []
    for naam in bestanden:
        tekst = str(naam)
        staart = Path(tekst).suffix.lower()
        if staart in PROXY_EXTENSIES:
            proxy.append(tekst)
        elif staart in RAW_EXTENSIES:
            ruw.append(tekst)
        else:
            overig.append(tekst)
    proxy_op_stam: dict[str, list[str]] = {}
    for naam in proxy:
        stam = Path(naam).stem.lower()
        proxy_op_stam.setdefault(stam, []).append(naam)
    koppels, zonder_proxy = [], []
    for naam in ruw:
        stam = Path(naam).stem.lower()
        basis = stam.split("_")[0]
        gevonden = proxy_op_stam.get(stam) or proxy_op_stam.get(basis)
        if gevonden:
            koppels.append({"raw": naam, "proxy": sorted(gevonden)})
        else:
            zonder_proxy.append(naam)
    return {"raw": sorted(ruw), "proxy": sorted(proxy), "overig": sorted(overig),
            "koppels": koppels, "zonder_proxy": sorted(zonder_proxy),
            "schrijft_proxies": bool(proxy),
            "tekst": (f"{len(ruw)} RAW-bestand(en), {len(proxy)} proxy('s); "
                      f"{len(koppels)} gekoppeld, {len(zonder_proxy)} RAW zonder proxy."
                      if proxy else
                      f"{len(ruw)} RAW-bestand(en), geen proxy's op deze kaart.")}


# --------------------------------------------------------------------------
# 12: audio-apparaten — externe audiorecorders als aparte bron
# --------------------------------------------------------------------------

def audiobronnen(bestanden: list[dict] | list[str]) -> dict:
    """12 — Neem externe audiorecorders met een eigen kaart als aparte bron.

    `bestanden` is een lijst met bestandsnamen of met dicts die naast `naam` ook een
    `apparaat` dragen. Klankbronnen horen bij de opname maar horen niet als beeld
    behandeld te worden; de functie groepeert ze per apparaat met het aantal en de
    totale grootte.
    """
    per_apparaat: dict[str, dict] = {}
    totaal = 0
    for item in bestanden:
        if isinstance(item, dict):
            naam = str(item.get("naam", ""))
            apparaat = str(item.get("apparaat") or "onbekend")
            grootte = int(item.get("grootte", 0) or 0)
        else:
            naam = str(item)
            apparaat = "onbekend"
            grootte = 0
        if Path(naam).suffix.lower() not in AUDIO_EXTENSIES:
            continue
        gegevens = per_apparaat.setdefault(apparaat, {"aantal": 0, "bytes": 0,
                                                      "bestanden": []})
        gegevens["aantal"] += 1
        gegevens["bytes"] += grootte
        gegevens["bestanden"].append(naam)
        totaal += grootte
    return {"per_apparaat": {k: {"aantal": v["aantal"], "bytes": v["bytes"],
                                 "bestanden": sorted(v["bestanden"])}
                             for k, v in sorted(per_apparaat.items())},
            "aantal_apparaten": len(per_apparaat), "bytes": totaal,
            "tekst": (f"{len(per_apparaat)} geluidsbron(nen) gevonden."
                      if per_apparaat else "Geen externe geluidsbestanden op deze kaart.")}


# --------------------------------------------------------------------------
# 13: drone- en actioncam-profielen — afwijkende mapstructuren herkennen
# --------------------------------------------------------------------------

def drone_actioncam_profiel(*, mappen=(), bestanden=()) -> dict:
    """13 — Herken de afwijkende mapstructuur van een drone of actioncam.

    De mappen en bestandsnamen zijn hier het bewijs: een '100MEDIA'-map met 'DJI_'
    bestanden of een '100GOPRO'-map met 'GOPR'-bestanden vertelt precies welke
    camera het was en waar de valkuilen zitten.
    """
    map_laag = [str(m).strip().lower() for m in mappen]
    naam_laag = [str(b).strip().lower() for b in bestanden]
    treffers = []
    for profiel in DRONE_PROFIELEN:
        bewijs = []
        for kenmerk in profiel["kenmerken"]:
            kaal = kenmerk.lower()
            if (kaal.startswith(".") and any(n.endswith(kaal) for n in naam_laag)) or \
               (not kaal.startswith(".") and
                    (any(kaal in m for m in map_laag) or any(kaal in n for n in naam_laag))):
                bewijs.append(kenmerk)
        if bewijs:
            treffers.append({"naam": profiel["naam"], "bewijs": bewijs,
                             "bijzonderheid": profiel["bijzonderheid"]})
    treffers.sort(key=lambda t: (-len(t["bewijs"]), t["naam"]))
    beste = treffers[0] if treffers else None
    return {"profiel": beste["naam"] if beste else "", "treffers": treffers,
            "bijzonderheid": beste["bijzonderheid"] if beste else "",
            "herkend": beste is not None,
            "tekst": (f"{beste['naam']}-structuur herkend. {beste['bijzonderheid']}"
                      if beste else "Geen drone- of actioncamstructuur herkend.")}


def drone_actioncam_uit_map(bron: str | Path) -> dict:
    """13 — Zoals `drone_actioncam_profiel`, maar leest de kaart zelf uit."""
    mappen, _, namen = _scan_map(bron)
    return drone_actioncam_profiel(mappen=mappen, bestanden=namen)


# --------------------------------------------------------------------------
# 14: twee lezers als controle — dezelfde kaart langs een tweede lezer
# --------------------------------------------------------------------------

def twee_lezers(lezer_a: dict, lezer_b: dict) -> dict:
    """14 — Lees dezelfde kaart langs een tweede lezer en vergelijk de uitkomst.

    `lezer_a` en `lezer_b` zijn elk een dict met `naam` en `bestanden`: de gelezen
    bestanden met per bestand de grootte. Dezelfde kaart hoort via beide lezers
    precies dezelfde lijst op te leveren. Elk verschil — een bestand dat de ene
    lezer wel en de andere niet ziet, of een andere grootte — wijst op een lezer of
    kabel die niet betrouwbaar leest.
    """
    naam_a = str(lezer_a.get("naam") or "lezer A")
    naam_b = str(lezer_b.get("naam") or "lezer B")
    best_a: dict[str, int] = {str(k): int(v) for k, v in lezer_a.get("bestanden", {}).items()}
    best_b: dict[str, int] = {str(k): int(v) for k, v in lezer_b.get("bestanden", {}).items()}
    alleen_a = sorted(set(best_a) - set(best_b))
    alleen_b = sorted(set(best_b) - set(best_a))
    grootteverschil = [{"naam": naam, "a": best_a[naam], "b": best_b[naam]}
                       for naam in sorted(set(best_a) & set(best_b))
                       if best_a[naam] != best_b[naam]]
    gelijk = not alleen_a and not alleen_b and not grootteverschil
    return {"lezer_a": naam_a, "lezer_b": naam_b, "gelijk": gelijk,
            "alleen_in_a": alleen_a, "alleen_in_b": alleen_b,
            "grootteverschil": grootteverschil,
            "tekst": (f"Beide lezers ({naam_a} en {naam_b}) zien hetzelfde."
                      if gelijk else
                      f"Verschil tussen {naam_a} en {naam_b}: "
                      f"{len(alleen_a)} alleen in de eerste, {len(alleen_b)} alleen in de "
                      f"tweede, {len(grootteverschil)} met andere grootte.")}


# --------------------------------------------------------------------------
# 15: uitsluitlijst per camera — wat je nooit nodig hebt
# --------------------------------------------------------------------------

def uitsluitlijst(merk: str) -> dict:
    """15 — De bestanden die dit merk altijd meestuurt maar die je nooit nodig hebt.

    De uitsluiting gaat uit van wat de camera standaard neerzet (voorbeeldjes,
    systeemmappen, eigen indexen). Ze is per merk af te lezen en te verantwoorden,
    zodat er nooit stilzwijgend iets belangrijks verdwijnt.
    """
    kaal = (merk or "").strip().casefold()
    treffer = next((u for u in UITSLUITING if u["merk"].casefold() == kaal), None)
    if treffer is None:
        return {"merk": merk, "patronen": (), "waarom": "",
                "bekend": False, "tekst": f"Geen uitsluitlijst voor '{merk}' bekend."}
    return {"merk": treffer["merk"], "patronen": tuple(treffer["patronen"]),
            "waarom": treffer["waarom"], "bekend": True,
            "tekst": f"Uitsluitlijst voor {treffer['merk']}: {treffer['waarom']}"}


def pas_uitsluiting_toe(merk: str, bestanden) -> dict:
    """15 — Welke bestanden van deze lijst zou de uitsluitlijst overslaan, en welke niet?"""
    lijst = uitsluitlijst(merk)
    patronen = [p.lower() for p in lijst["patronen"]]
    overslaan, behouden = [], []
    for naam in bestanden:
        tekst = str(naam)
        laag = tekst.lower()
        if any(p.strip("*") and (p.strip("*") in laag or laag.endswith(p.lstrip("*")))
               for p in patronen):
            overslaan.append(tekst)
        else:
            behouden.append(tekst)
    return {"merk": lijst["merk"], "overslaan": sorted(overslaan), "behouden": sorted(behouden),
            "tekst": (f"{len(overslaan)} bestand(en) volgens de uitsluitlijst over te slaan, "
                      f"{len(behouden)} mee te nemen."
                      if lijst["bekend"] else lijst["tekst"])}


# --------------------------------------------------------------------------
# 16: cameranaam in de structuur — als mapniveau in plaats van alleen het kaartnummer
# --------------------------------------------------------------------------

def doelstructuur(*, klant: str, productie: str, datum: str | date | datetime,
                  camera: str, kaartnummer: int, rol: str = "") -> dict:
    """16 — Bouw de innamestructuur met de cameranaam als eigen mapniveau op.

    In plaats van alleen een kaartnummer krijgt elke camera zijn eigen map onder de
    productie, met de datum erbij. Zo is in één blik te zien welke camera welk
    materiaal leverde. De functie levert het pad en de losse niveau's, zodat een
    andere functie ze kan aanmaken.
    """
    if isinstance(datum, datetime):
        datum = datum.date()
    if isinstance(datum, date):
        datum_tekst = datum.isoformat()
    else:
        try:
            datum_tekst = date.fromisoformat(str(datum)).isoformat()
        except ValueError as fout:
            raise KaartError(f"'{datum}' is geen datum (gebruik jjjj-mm-dd)") from fout
    kaart_naam = f"{kaartnummer:03d}" + (f"-{rol}" if rol else "")
    niveaus = [klant, productie, datum_tekst, camera, kaart_naam]
    pad = "/".join(deel for deel in niveaus if deel)
    return {"klant": klant, "productie": productie, "datum": datum_tekst,
            "camera": camera, "kaart": kaart_naam, "niveaus": niveaus, "pad": pad,
            "tekst": f"Innamestructuur: {pad}"}


# --------------------------------------------------------------------------
# 17: firmware uitlezen — of eerlijk zeggen dat het niet kan
# --------------------------------------------------------------------------

def firmware_uit_metadata(metadata: dict) -> dict:
    """17 — Lees de firmwareversie van de camera uit de metadata.

    De camera zet zijn versie in de metagegevens van de bestanden. Staat die er niet
    in (sommige camera's laten hem weg), dan meldt de functie dat en verzint ze geen
    versienummer — een verzonnen versie is erger dan geen.
    """
    velden = ("firmware", "firmwareversie", "software_versie", "camera_firmware")
    for veld in velden:
        waarde = metadata.get(veld)
        if waarde:
            return {"firmware": str(waarde).strip(), "veld": veld,
                    "tekst": f"De camera meldt firmware {waarde} (uit '{veld}')."}
    return {"firmware": None, "veld": None,
            "tekst": "Geen firmwareversie in de metadata; die is met deze bestanden niet "
                     "te bepalen."}


# --------------------------------------------------------------------------
# 18: opnamelocatie — GPS- of locatiegegevens in het rapport
# --------------------------------------------------------------------------

def opnamelocatie(metadata: dict) -> dict:
    """18 — Haal de GPS- of locatiegegevens uit de metadata.

    Breedte en lengtegraad worden naar een leesbare aanduiding met windrichting
    omgezet, met de hoogte erbij als die er is. Zonder geldige coördinaten wordt dat
    gezegd; een locatie verzinnen zou erger zijn dan geen locatie melden.
    """
    lat = metadata.get("gps_lat", metadata.get("breedtegraad"))
    lon = metadata.get("gps_lon", metadata.get("lengtegraad"))
    if lat is None or lon is None:
        return {"lat": None, "lon": None, "locatie": "", "geldig": False,
                "tekst": "Geen locatiegegevens in de metadata."}
    try:
        lat_f, lon_f = float(lat), float(lon)
    except (TypeError, ValueError):
        return {"lat": lat, "lon": lon, "locatie": "", "geldig": False,
                "tekst": "De locatiegegevens zijn niet als getal te lezen."}
    if not (-90 <= lat_f <= 90) or not (-180 <= lon_f <= 180):
        return {"lat": lat_f, "lon": lon_f, "locatie": "", "geldig": False,
                "tekst": "De coördinaten vallen buiten het geldige bereik."}
    noord = "N" if lat_f >= 0 else "Z"
    oost = "O" if lon_f >= 0 else "W"
    locatie = f"{abs(lat_f):.5f}° {noord}, {abs(lon_f):.5f}° {oost}"
    hoogte = metadata.get("gps_alt", metadata.get("hoogte"))
    return {"lat": lat_f, "lon": lon_f, "locatie": locatie, "geldig": True,
            "hoogte": hoogte,
            "tekst": (f"Opgenomen op {locatie}" +
                      (f", {hoogte} m hoogte." if hoogte is not None else "."))}


# --------------------------------------------------------------------------
# 19: kaart wisselen op een draaidag — doorlopend nummeren
# --------------------------------------------------------------------------

def wissel_kaart(productie: str, eerdere_nummers, *, camera: str = "") -> dict:
    """19 — Nummer een nieuwe kaart in dezelfde productie automatisch doorlopend.

    Als dezelfde camera op één draaidag een verse kaart krijgt, hoort die niet weer
    bij 1 te beginnen maar verder te tellen waar de vorige ophield. Zonder eerdere
    nummers begint de telling bij 1.
    """
    bestaand = sorted(int(n) for n in eerdere_nummers)
    nummer = (bestaand[-1] if bestaand else 0) + 1
    return {"productie": productie, "camera": camera, "nummer": nummer,
            "eerdere_nummers": bestaand,
            "tekst": (f"Kaart {nummer:03d} in '{productie}'" +
                      (f" voor {camera}" if camera else "") +
                      (f", doorlopend na {bestaand[-1]:03d}." if bestaand
                       else " als eerste kaart van de dag."))}


# --------------------------------------------------------------------------
# beschrijving voor op de opdrachtregel
# --------------------------------------------------------------------------

#: De negentien opties van groep A met per rij de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (1, "Cameraprofielen per merk", "cameraprofiel"),
    (2, "Kaarttype-herkenning", "kaarttype"),
    (3, "Meerdere kaarten per camera", "kaartset"),
    (4, "Kaartserienummers vastleggen", "Kaartserienummers.vastleggen"),
    (5, "Formaatcontrole", "formaatcontrole"),
    (6, "Kaartgeschiedenis", "Kaartgeschiedenis.samenvatting"),
    (7, "Verloren bestanden zoeken", "verloren_bestanden"),
    (8, "Dubbele opname-detectie", "dubbele_opnamen"),
    (9, "Clipnummer-controle", "clipnummer_controle"),
    (10, "Camera-klok afwijking", "klokafwijking"),
    (11, "RAW- en proxykaarten scheiden", "raw_en_proxy"),
    (12, "Audio-apparaten", "audiobronnen"),
    (13, "Drone- en actioncam-profielen", "drone_actioncam_profiel"),
    (14, "Twee lezers als controle", "twee_lezers"),
    (15, "Uitsluitlijst per camera", "uitsluitlijst"),
    (16, "Cameranaam in de structuur", "doelstructuur"),
    (17, "Firmware uitlezen", "firmware_uit_metadata"),
    (18, "Opnamelocatie", "opnamelocatie"),
    (19, "Kaart wisselen op een draaidag", "wissel_kaart"),
)


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel."""
    regels = ["Camera's en kaarten (250-boek 1-19)", "",
              f"{'OPTIE':<7}{'ONDERDEEL':<32}FUNCTIE"]
    for optie, titel, functie in OPTIES:
        regels.append(f"{optie:<7}{titel:<32}{functie}")
    regels += ["", "Kaarttypes en hun leesroute:"]
    for soort in KAARTTYPES:
        regels.append(f"  {soort['naam']:<12}{soort['leesroute']}")
    regels += ["", "Cameraprofielen:"]
    for profiel in CAMERAPROFIELEN:
        regels.append(f"  {profiel['merk']:<12}{profiel['model']:<16}{profiel['codec']}")
    return "\n".join(regels)
