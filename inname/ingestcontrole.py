"""Ingestcontrole en verificatie: groep CY van het 600-boek (opties 2001-2020).

Deze groep is het geweten van het innemen. De kopie is gemaakt; nu moet blijken of
hij *echt* compleet en leesbaar is. Elke optie hier is een echte controle die op een
kaart, een kopie of een verslag kan worden losgelaten, met per stuk wat je aan het
echte materiaal kunt zien en hoe je het narekent.

Wat de module per optie doet:

* **Het verslag** (2001, 2007, 2015, 2016): per bestand of de inname compleet en
  leesbaar is, één lijst met de stand per bestand, een korte melding bij afronding
  en een duidelijke waarschuwing als een kaart niet compleet blijkt.
* **De tellingen** (2002, 2003, 2004): het aantal frames in bron en kopie naast
  elkaar, de werkelijke frametelling per clip, en het gevonden aantal bestanden
  tegen de verwachting van de camera.
* **De structuur** (2005, 2010): de verwachte mapstructuur van het cameraprofiel
  toetsen, en dubbele bestandsnamen binnen één inname opmerken vóór ze elkaar
  overschrijven.
* **Het oordeel** (2006, 2008, 2009, 2017, 2020): een kaart pas goedkeuren als alles
  zonder fout is doorlopen, een instelbare steekproef als aanvulling, elk bestand
  opnieuw openen en op waarde vergelijken, afgekapte bestanden opsporen en per
  productie de strengheid van de controle instellen.
* **De papieren** (2011, 2012, 2013, 2014): een verzegelde innameverklaring, een vaste
  controlelijst die zichzelf afvinkt, alle afwijkingen van een draaidag op één pagina,
  en de scènelijst uit het draaiboek tegen de werkelijk binnengekomen clips.
* **De laatste blik** (2018, 2019): de bestandsheader valideren en de ingelezen
  bestanden klaarzetten voor een korte verkenning.

Twee dingen worden bewust **niet** gedaan, en dat staat er met zoveel woorden in in
plaats van een gegokte waarde (zie :data:`NOG_NA_TE_GAAN`):

* **De software leest geen videobeeld uit.** Ze kan niets zeggen over wat er op een
  beeld *staat* — of de scène scherp is, of het geluid hoorbaar klopt. De verkenning
  (2019) zet de bestanden klaar en bewijst dat ze technisch leesbaar zijn; het kijk-
  en luisteroordeel zelf vraagt een mens of een speler die hier niet bij zit.
* **Het aantal frames en het aantal bestanden dat de camera zelf verwacht** staat in
  geen enkel bestand. Waar de frametelling uit de container te lezen valt, gebeurt
  dat (QuickTime/MP4); voor andere containers en voor de verwachting van de camera
  meldt de functie "niet vast te stellen" met de reden.

Alles rekent met de standaardbibliotheek; er komt geen pakket bij. Waar iets
weggeschreven wordt, gebeurt dat alleen in het bestand of de map die de aanroeper
aanwijst. Hergebruikt uit de andere modules van dit pakket: de controlesommen en de
mapvergelijkingen van :mod:`inname.verificatie`, en de cameraprofielen, de
mapstructuur-toets en de tabel met bestandskoppen van :mod:`inname.cameras_kaarten`.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from inname import cameras_kaarten, verificatie

# --------------------------------------------------------------------------
# Vaste tabellen en constanten
# --------------------------------------------------------------------------

#: Feiten die in het materiaal ontbreken en daarom nooit worden gegokt. Elke functie
#: die zo'n feit tegenkomt meldt "niet vast te stellen" met de reden hieruit, in
#: plaats van een waarde aan te nemen.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {
        "onderwerp": "Het werkelijke aantal frames buiten QuickTime en MP4",
        "waarom": (
            "De frametelling wordt hier alleen uit het stts-blok van een QuickTime- of "
            "MP4-bestand gelezen. Voor MXF, R3D, BRAW en ARRIRAW bestaat de telling wel, "
            "maar de index daarin is per fabrikant anders en niet openbaar nagerekend; de "
            "functie meldt dan 'niet vast te stellen' met de bestandsnaam erbij in plaats "
            "van een getal te gokken."
        ),
    },
    {
        "onderwerp": "Het aantal bestanden dat de camera zelf verwacht",
        "waarom": (
            "Alleen de camera weet hoeveel opnamen hij heeft gemaakt; dat aantal staat in "
            "geen enkel bestand op de kaart. Vergelijken kan dus alleen tegen een "
            "verwachting die de aanroeper meegaf (uit het draaiboek of het cameramenu). "
            "Zonder die verwachting telt de functie wat er is en zegt met zoveel woorden "
            "dat er niets is om tegen te vergelijken."
        ),
    },
    {
        "onderwerp": "Het beeld- en geluidoordeel na de inname",
        "waarom": (
            "De software leest geen videobeeld en geen geluid uit; ze kan niet zien of een "
            "scène scherp is of dat het geluid hoorbaar klopt. De verkenning zet de "
            "bestanden klaar en bewijst dat ze technisch leesbaar zijn, maar het echte "
            "kijken en luisteren vraagt een mens of een speler die hier niet wordt "
            "meegeleverd."
        ),
    },
    {
        "onderwerp": "Een wettelijk gekwalificeerde ondertekening",
        "waarom": (
            "De innameverklaring wordt verzegeld met een SHA-256-som over de canonieke "
            "velden. Dat bewijst dat de verklaring niet is veranderd, maar het is geen "
            "gekwalificeerde elektronische handtekening: daarvoor is een certificaat en "
            "een vertrouwde ondertekeningsdienst nodig die deze software niet heeft. De "
            "functie zegt dat er met zoveel woorden bij in plaats van te doen alsof de "
            "verklaring rechtsgeldig is getekend."
        ),
    },
)

#: Boven dit aantal bestanden is een volledige bestandscontrole zo traag dat een
#: steekproef als aanvulling wordt voorgesteld (2008).
STEEKPROEF_DREMPEL = 100

#: De vaste controlepunten die na elke kaart worden afgevinkt (2012).
CONTROLEPUNTEN: tuple[str, ...] = (
    "Kaart herkend en gekoppeld",
    "Bestandsaantal tegen de verwachting gehouden",
    "Mapstructuur tegen het cameraprofiel getoetst",
    "Elk bestand op grootte en controlesom vergeleken",
    "Bestandsheaders gevalideerd",
    "Geen dubbele bestandsnamen",
    "Geen afgekapte bestanden",
    "Verslag vastgelegd",
)

#: De drempels (2020): per niveau welke controles echt worden uitgevoerd.
NIVEAUS: dict[str, dict] = {
    "telling": {"naam": "Alleen tellen", "controles": ("bestandsaantal",),
                "toelichting": "Snel: alleen of het aantal bestanden klopt."},
    "grootte": {"naam": "Tellen en grootte", "controles": ("bestandsaantal", "grootte"),
                "toelichting": "Vergelijkt per bestand ook de grootte."},
    "steekproef": {"naam": "Met steekproef", "controles": ("bestandsaantal", "grootte", "steekproef"),
                   "toelichting": "Volledige telling plus een steekproef op de inhoud."},
    "volledig": {"naam": "Volledige vergelijking",
                 "controles": ("bestandsaantal", "grootte", "steekproef", "volledig"),
                 "toelichting": "Elk bestand op controlesom: het traagst en het strengst."},
}

_NUMMER = re.compile(r"(?<!\d)(\d{1,6})(?!\d)")


def _reden(onderwerp: str) -> str:
    """De reden uit :data:`NOG_NA_TE_GAAN` voor een onderwerp dat niet te bepalen is."""
    for punt in NOG_NA_TE_GAAN:
        if punt["onderwerp"] == onderwerp:
            return punt["waarom"]
    return ""


def _nu(moment: datetime | None = None) -> datetime:
    return moment or datetime.now(timezone.utc)


def _iso(moment: datetime | None = None) -> str:
    return _nu(moment).astimezone(timezone.utc).replace(microsecond=0).isoformat()


def _bestanden_in(map_: str | Path) -> dict[str, Path]:
    """Alle bestanden van een map, met hun pad ten opzichte van die map (met ``/``)."""
    map_ = Path(map_)
    return {p.relative_to(map_).as_posix(): p
            for p in sorted(map_.rglob("*")) if p.is_file()}


def _leesbaar(pad: Path) -> bool:
    """Of een bestand echt te openen en te lezen is (één byte telt)."""
    try:
        with pad.open("rb") as stroom:
            stroom.read(1)
    except OSError:
        return False
    return True


def _drempel_status(mis: int, totaal: int, *, leeg_reden: str) -> tuple[str, str]:
    """Het algemene oordeel bij een telling: goed, afwijking of niets te zeggen."""
    if totaal == 0:
        return "niet vast te stellen", leeg_reden
    if mis:
        return "afwijking", f"{mis} van de {totaal} gecontroleerde punten wijkt af."
    return "goed", f"Alle {totaal} gecontroleerde punten zijn in orde."


def _sleutel(tekst: str) -> str:
    """Een vergelijkingssleutel voor een clip: het eerste nummer, anders de naam.

    ``scene 7`` en ``CLIP_0007.MOV`` horen bij elkaar: het nummer wordt zonder
    voorloopnullen teruggegeven, zodat ``7`` en ``0007`` dezelfde sleutel zijn.
    """
    treffer = _NUMMER.search(str(tekst))
    if treffer:
        return str(int(treffer.group(1)))
    return Path(str(tekst)).stem.casefold().strip()


# --------------------------------------------------------------------------
# De frametelling uit de container (QuickTime/MP4)
# --------------------------------------------------------------------------
#
# Een QuickTime- of MP4-bestand is een stapel dozen (boxes). Elke doos begint met een
# 32-bits grote en een vierletterig soort. Het aantal beeldmonsters staat in het
# stts-blok (time-to-sample) van het beeldspoor: per regel een aantal monsters en een
# duur; de som van de aantallen is het aantal frames. We lopen de dozen met
# zoekopdrachten af, zodat een groot bestand niet in het geheugen hoeft.

def _dozen(stroom, begin: int, einde: int):
    """Loop de dozen in een bereik door: ``(soort, payload_begin, payload_einde)``."""
    pos = begin
    while pos + 8 <= einde:
        stroom.seek(pos)
        kop = stroom.read(8)
        if len(kop) < 8:
            return
        grootte = int.from_bytes(kop[:4], "big")
        soort = kop[4:8]
        kop_lengte = 8
        if grootte == 1:  # 64-bits grote: nog acht bytes achter de kop
            extra = stroom.read(8)
            if len(extra) < 8:
                return
            grootte = int.from_bytes(extra, "big")
            kop_lengte = 16
        elif grootte == 0:  # loopt tot het einde van het bereik
            grootte = einde - pos
        if grootte < kop_lengte or pos + grootte > einde:
            return
        yield soort, pos + kop_lengte, pos + grootte
        pos += grootte


def _vind_doos(stroom, begin: int, einde: int, doel: bytes):
    """De eerste doos van een soort in een bereik, of None."""
    for soort, p0, p1 in _dozen(stroom, begin, einde):
        if soort == doel:
            return p0, p1
    return None


def _dozen_van(stroom, begin: int, einde: int, doel: bytes):
    """Alle dozen van een soort in een bereik."""
    for soort, p0, p1 in _dozen(stroom, begin, einde):
        if soort == doel:
            yield p0, p1


def _handler_van(stroom, trak0: int, trak1: int) -> bytes:
    """Het handlertype van een spoor (``vide`` voor beeld, ``soun`` voor geluid)."""
    mdia = _vind_doos(stroom, trak0, trak1, b"mdia")
    if mdia is None:
        return b""
    hdlr = _vind_doos(stroom, mdia[0], mdia[1], b"hdlr")
    if hdlr is None:
        return b""
    stroom.seek(hdlr[0] + 8)  # versie/vlaggen(4) + vooraf bepaald(4)
    return stroom.read(4)


def _stts_frames(stroom, trak0: int, trak1: int):
    """De som van het aantal monsters in het stts-blok van één spoor, of None."""
    mdia = _vind_doos(stroom, trak0, trak1, b"mdia")
    if mdia is None:
        return None
    minf = _vind_doos(stroom, mdia[0], mdia[1], b"minf")
    if minf is None:
        return None
    stbl = _vind_doos(stroom, minf[0], minf[1], b"stbl")
    if stbl is None:
        return None
    stts = _vind_doos(stroom, stbl[0], stbl[1], b"stts")
    if stts is None:
        return None
    stroom.seek(stts[0])
    kop = stroom.read(8)  # versie/vlaggen(4) + aantal regels(4)
    if len(kop) < 8:
        return None
    regels = int.from_bytes(kop[4:8], "big")
    totaal = 0
    for _ in range(regels):
        stuk = stroom.read(8)
        if len(stuk) < 8:
            break
        totaal += int.from_bytes(stuk[:4], "big")  # aantal monsters
    return totaal


def _video_frames(stroom, begin: int, einde: int):
    """Het aantal frames van het beeldspoor in een bereik, of None als het er niet is."""
    moov = _vind_doos(stroom, begin, einde, b"moov")
    if moov is None:
        return None
    totaal = 0
    gevonden = False
    for trak0, trak1 in _dozen_van(stroom, moov[0], moov[1], b"trak"):
        if _handler_van(stroom, trak0, trak1) == b"vide":
            frames = _stts_frames(stroom, trak0, trak1)
            if frames is not None:
                totaal += frames
                gevonden = True
    return totaal if gevonden else None


def _frames_van_bestand(pad: str | Path):
    """Het aantal frames uit een QuickTime/MP4-bestand, of None als het niet te lezen is.

    Wat buiten die twee containers valt (MXF, R3D, BRAW, ARRIRAW) levert None: de
    frametelling is daar niet openbaar nagerekend en wordt dus niet gegokt.
    """
    pad = Path(pad)
    if not pad.is_file():
        raise FileNotFoundError(f"{pad} is geen bestand")
    if pad.stat().st_size < 8:
        return None
    with pad.open("rb") as stroom:
        begin = stroom.read(8)
    if begin[4:8] not in (b"ftyp", b"moov", b"wide", b"free", b"mdat", b"skip"):
        return None
    with pad.open("rb") as stroom:
        return _video_frames(stroom, 0, pad.stat().st_size)


# --------------------------------------------------------------------------
# 2001 — Verificatierapport na inname
# --------------------------------------------------------------------------

def verificatierapport_na_inname(bron: str | Path, doel: str | Path, *,
                                 algoritme: str = "sha256") -> dict:
    """2001 — Een controleverslag per kaart: is elk bestand compleet en leesbaar?

    Voor elk bestand in ``bron`` wordt in ``doel`` gekeken of het er staat, of de
    grootte klopt, of het te lezen is en of de controlesom gelijk is. Dat laatste
    gebeurt met :func:`inname.verificatie.digest_van`, zodat het verslag op dezelfde
    som steunt als de rest van de software. Ontbreekt een bestand of wijkt het af,
    dan staat dat per regel in het verslag; er wordt niets aangenomen.
    """
    bron, doel = Path(bron), Path(doel)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen bronmap; het verslag leest niets anders")
    bronbestanden = _bestanden_in(bron)
    regels: list[dict] = []
    for rel, pad in bronbestanden.items():
        tegenspeler = doel / rel
        regel = {"bestand": rel, "aanwezig": tegenspeler.is_file()}
        if regel["aanwezig"]:
            regel["leesbaar"] = _leesbaar(tegenspeler)
            regel["grootte_gelijk"] = pad.stat().st_size == tegenspeler.stat().st_size
            try:
                regel["digest_gelijk"] = (verificatie.digest_van(pad, algoritme)
                                          == verificatie.digest_van(tegenspeler, algoritme))
            except OSError as fout:
                regel["digest_gelijk"] = False
                regel["leesbaar"] = False
                regel["fout"] = str(fout)
        else:
            regel["leesbaar"] = False
            regel["grootte_gelijk"] = False
            regel["digest_gelijk"] = False
        regel["compleet"] = bool(regel["aanwezig"] and regel["leesbaar"]
                                 and regel["grootte_gelijk"] and regel["digest_gelijk"])
        regels.append(regel)
    mis = [r for r in regels if not r["compleet"]]
    status, reden = _drempel_status(
        len(mis), len(regels),
        leeg_reden="De bronmap is leeg; er valt niets te vergelijken.")
    if status == "afwijking":
        reden = f"{len(mis)} van de {len(regels)} bestanden komen niet compleet door."
    return {
        "nummer": 2001, "status": status, "bewijs": regels, "reden": reden,
        "aantal": len(regels), "compleet": not mis, "algoritme": algoritme,
        "tekst": (f"Verificatierapport: {len(regels) - len(mis)} van de {len(regels)} "
                  f"bestanden compleet en leesbaar."),
    }


# --------------------------------------------------------------------------
# 2002 — Controle op ontbrekende frames
# --------------------------------------------------------------------------

def controle_ontbrekende_frames(bron: str | Path, doel: str | Path) -> dict:
    """2002 — Vergelijkt het aantal frames in de bron met dat in de kopie per clip.

    Het aantal frames komt uit het stts-blok van het QuickTime/MP4-bestand (zie
    :func:`_frames_van_bestand`). Voor clips waar de telling niet uit de container te
    lezen valt, meldt de functie dat per bestand met de reden, in plaats van een getal
    aan te nemen. Een verschil per clip wordt als afwijking geteld.
    """
    bron, doel = Path(bron), Path(doel)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen bronmap")
    regels: list[dict] = []
    onbekend = 0
    for rel, pad in _bestanden_in(bron).items():
        tegenspeler = doel / rel
        bron_frames = _frames_van_bestand(pad)
        doel_frames = _frames_van_bestand(tegenspeler) if tegenspeler.is_file() else None
        regel = {"bestand": rel, "bron_frames": bron_frames, "doel_frames": doel_frames}
        if bron_frames is None or doel_frames is None:
            regel["gelijk"] = None
            regel["reden"] = _reden("Het werkelijke aantal frames buiten QuickTime en MP4")
            onbekend += 1
        else:
            regel["gelijk"] = bron_frames == doel_frames
            regel["reden"] = "" if regel["gelijk"] else \
                f"Bron {bron_frames} frames, kopie {doel_frames}."
        regels.append(regel)
    mis = [r for r in regels if r["gelijk"] is False]
    meetbaar = [r for r in regels if r["gelijk"] is not None]
    if not meetbaar:
        status = "niet vast te stellen"
        reden = _reden("Het werkelijke aantal frames buiten QuickTime en MP4")
    elif mis:
        status = "afwijking"
        reden = f"{len(mis)} clip(s) hebben een ander aantal frames in de kopie."
    else:
        status = "goed"
        reden = (f"Alle {len(meetbaar)} meetbare clips hebben evenveel frames"
                 + (f"; {onbekend} clip(s) niet meetbaar." if onbekend else "."))
    return {"nummer": 2002, "status": status, "bewijs": regels, "reden": reden,
            "meetbaar": len(meetbaar), "onbekend": onbekend}


# --------------------------------------------------------------------------
# 2003 — Frametelling per clip
# --------------------------------------------------------------------------

def frametelling_per_clip(bron: str | Path, *, fps: float | None = None) -> dict:
    """2003 — Leest en toont het werkelijke framenummer per clip.

    Neemt één bestand of een hele map en geeft per bestand het aantal frames uit het
    stts-blok, zodat een afgekapt bestand meteen opvalt. Is de frametelling niet uit de
    container te lezen, dan staat dat er met de reden (zie :data:`NOG_NA_TE_GAAN`). Met
    ``fps`` erbij wordt ook de duur berekend; zonder ``fps`` wordt er geen duur verzonnen.
    """
    bron = Path(bron)
    if bron.is_file():
        bestanden = {bron.name: bron}
    elif bron.is_dir():
        bestanden = _bestanden_in(bron)
    else:
        raise FileNotFoundError(f"{bron} is geen bestand of map")
    regels: list[dict] = []
    onbekend = 0
    for rel, pad in bestanden.items():
        frames = _frames_van_bestand(pad)
        regel = {"bestand": rel, "frames": frames}
        if frames is None:
            regel["duur_seconden"] = None
            regel["reden"] = _reden("Het werkelijke aantal frames buiten QuickTime en MP4")
            onbekend += 1
        elif fps:
            regel["duur_seconden"] = round(frames / float(fps), 3)
            regel["reden"] = ""
        else:
            regel["duur_seconden"] = None
            regel["reden"] = "Geen beeldsnelheid opgegeven; de duur blijft onberekend."
        regels.append(regel)
    meetbaar = [r for r in regels if r["frames"] is not None]
    if not meetbaar:
        status = "niet vast te stellen"
        reden = _reden("Het werkelijke aantal frames buiten QuickTime en MP4")
    elif onbekend:
        status = "goed"
        reden = f"{len(meetbaar)} clip(s) geteld, {onbekend} niet meetbaar."
    else:
        status = "goed"
        reden = f"Alle {len(meetbaar)} clip(s) geteld."
    return {"nummer": 2003, "status": status, "bewijs": regels, "reden": reden,
            "meetbaar": len(meetbaar), "onbekend": onbekend, "fps": fps}


# --------------------------------------------------------------------------
# 2004 — Bestandsaantal tegen verwachting
# --------------------------------------------------------------------------

def bestandsaantal_tegen_verwachting(bron: str | Path, *,
                                     verwacht: int | None = None) -> dict:
    """2004 — Vergelijkt het gevonden aantal bestanden met de verwachting.

    De verwachting van de camera staat in geen enkel bestand; ze moet door de aanroeper
    worden meegegeven (uit het draaiboek of het cameramenu). Zonder die verwachting telt
    de functie wat er is en zegt met zoveel woorden dat er niets is om tegen te
    vergelijken (zie :data:`NOG_NA_TE_GAAN`).
    """
    bron = Path(bron)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen kaartmap")
    gevonden = len(_bestanden_in(bron))
    if verwacht is None:
        return {"nummer": 2004, "status": "niet vast te stellen", "gevonden": gevonden,
                "bewijs": {"gevonden": gevonden, "verwacht": None},
                "reden": _reden("Het aantal bestanden dat de camera zelf verwacht")}
    verschil = gevonden - int(verwacht)
    status = "goed" if verschil == 0 else "afwijking"
    reden = ("Het gevonden aantal komt met de verwachting overeen."
             if verschil == 0 else
             f"Verschil van {verschil:+d} bestand(en): {gevonden} gevonden, {verwacht} verwacht.")
    return {"nummer": 2004, "status": status, "gevonden": gevonden, "verwacht": int(verwacht),
            "verschil": verschil, "bewijs": {"gevonden": gevonden, "verwacht": int(verwacht)},
            "reden": reden}


# --------------------------------------------------------------------------
# 2005 — Verwachte mapstructuur toetsen
# --------------------------------------------------------------------------

def verwachte_mapstructuur_toetsen(bron: str | Path, merk: str,
                                   model: str | None = None) -> dict:
    """2005 — Controleert de mapstructuur van de kaart tegen het cameraprofiel.

    Het profiel en de verwachte mappen komen uit :mod:`inname.cameras_kaarten`
    (:func:`cameraprofiel`), en de toets zelf is :func:`toets_mapstructuur` uit dezelfde
    module — er wordt dus niet opnieuw een lijst met mapnamen bedacht. Een onbekend merk
    of model wordt geweigerd in plaats van gegokt.
    """
    bron = Path(bron)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen kaartmap")
    profiel = cameras_kaarten.cameraprofiel(merk, model)
    aanwezig = [p.relative_to(bron).as_posix().lower().strip("/")
                for p in bron.rglob("*") if p.is_dir()]
    uitkomst = cameras_kaarten.toets_mapstructuur(profiel, aanwezig)
    status = "goed" if uitkomst["compleet"] else "afwijking"
    return {"nummer": 2005, "status": status, "bewijs": uitkomst,
            "camera": uitkomst["camera"],
            "reden": ("De verwachte mappen staan er allemaal." if status == "goed"
                      else "Ontbrekende mappen: " + ", ".join(uitkomst["ontbreekt"]) + ".")}


# --------------------------------------------------------------------------
# 2006 — Ingestgoedkeuring per kaart
# --------------------------------------------------------------------------

def _normaliseer_uitslagen(uitslagen) -> dict[str, str]:
    """Zet uitslagen om naar één vorm: ``naam -> status``.

    Accepteert een dict (``naam`` -> ``status``) of een lijst dicts met ``naam`` en
    ``status``, zodat de uitkomst van de andere controles er zo in kan.
    """
    if isinstance(uitslagen, dict):
        return {str(k): str(v) for k, v in uitslagen.items()}
    uit: dict[str, str] = {}
    for stuk in uitslagen:
        uit[str(stuk.get("naam", "?"))] = str(stuk.get("status", ""))
    return uit


def ingestgoedkeuring_per_kaart(uitslagen) -> dict:
    """2006 — Een kaart wordt pas afgerond als alle controles zonder fout zijn doorlopen.

    De uitslagen van de controles (naam -> status van ``goed``, ``afwijking`` of ``niet
    vast te stellen``) bepalen samen het oordeel. Eén afwijking betekent niet
    goedgekeurd; één controle die niet vast te stellen viel betekent voorlopig niet
    goedgekeurd, met de naam van die controle erbij. Zo wordt een half werk nooit
    stilzwijgend als afgerond gemarkeerd.
    """
    norm = _normaliseer_uitslagen(uitslagen)
    afwijkingen = sorted(n for n, s in norm.items() if s == "afwijking")
    onbekend = sorted(n for n, s in norm.items() if s == "niet vast te stellen")
    if not norm:
        status, reden = "niet vast te stellen", "Geen controles aangeleverd; er is niets te beoordelen."
    elif afwijkingen:
        status = "afwijking"
        reden = (f"Niet goedgekeurd: {len(afwijkingen)} controle(s) met een afwijking "
                 f"({', '.join(afwijkingen)}).")
    elif onbekend:
        status = "niet vast te stellen"
        reden = (f"Voorlopig niet goedgekeurd: {len(onbekend)} controle(s) niet vast te "
                 f"stellen ({', '.join(onbekend)}).")
    else:
        status = "goed"
        reden = f"Kaart afgerond: alle {len(norm)} controles zijn doorlopen."
    return {"nummer": 2006, "status": status, "goedgekeurd": status == "goed",
            "bewijs": {"uitslagen": norm, "afwijkingen": afwijkingen, "onbekend": onbekend},
            "reden": reden}


# --------------------------------------------------------------------------
# 2007 — Volledigheidsmelding bij afronding
# --------------------------------------------------------------------------

def volledigheidsmelding_bij_afronding(rapport: dict, *, kaart: str = "") -> dict:
    """2007 — Een korte melding zodra de inname volledig en geverifieerd is.

    Neemt het rapport van :func:`verificatierapport_na_inname` (of een ander rapport met
    ``status`` en ``aantal``) en maakt de melding met het totale aantal bestanden erbij.
    Is de inname niet volledig, dan luidt de melding dat met zoveel woorden in plaats van
    "klaar"; er wordt niets mooier voorgesteld dan het is.
    """
    if not isinstance(rapport, dict) or "status" not in rapport:
        raise ValueError("Geef het rapport van de inname mee (met 'status' en 'aantal').")
    status = str(rapport.get("status"))
    aantal = int(rapport.get("aantal", rapport.get("gevonden", 0)) or 0)
    compleet = status == "goed"
    label = f"kaart {kaart}: " if kaart else ""
    if compleet:
        melding = f"Inname afgerond en geverifieerd — {label}{aantal} bestand(en) compleet."
    else:
        melding = f"Inname NIET afgerond — {label}{status}; {aantal} bestand(en) bekeken."
    return {"nummer": 2007, "status": status, "compleet": compleet, "aantal": aantal,
            "bewijs": {"rapport_status": status, "aantal": aantal},
            "melding": melding,
            "reden": ("Volledig en geverifieerd." if compleet else
                      "Het rapport meldt geen volledige inname; zie het verslag.")}


# --------------------------------------------------------------------------
# 2008 — Steekproeftelling grote kaarten
# --------------------------------------------------------------------------

def steekproeftelling_grote_kaarten(bron: str | Path, doel: str | Path, *,
                                    steekproef: int = 3, drempel: int = STEEKPROEF_DREMPEL
                                    ) -> dict:
    """2008 — Bij zeer veel bestanden een instelbare steekproef als aanvulling.

    Tot ``drempel`` bestanden is de volledige controle (2001) genoeg en zegt de functie
    dat. Boven die drempel wordt de volledige controle aangevuld met een steekproef op de
    inhoud, met :func:`inname.verificatie.steekproefcontrole`. De steekproef is een
    *aanvulling*, geen vervanging: de volledige telling blijft de basis.
    """
    bron, doel = Path(bron), Path(doel)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen bronmap")
    aantal = len(_bestanden_in(bron))
    if aantal <= drempel:
        return {"nummer": 2008, "status": "goed", "aantal": aantal,
                "bewijs": {"aantal": aantal, "steekproef": None},
                "steekproef": None,
                "reden": (f"{aantal} bestanden ≤ drempel {drempel}: een volledige controle "
                          "volstaat, een steekproef is niet nodig.")}
    uitkomst = verificatie.steekproefcontrole(bron, doel, aantal=max(1, int(steekproef)))
    status = "goed" if uitkomst["gelijk"] else "afwijking"
    return {"nummer": 2008, "status": status, "aantal": aantal,
            "bewijs": {"aantal": aantal, "steekproef": uitkomst},
            "steekproef": uitkomst,
            "reden": (f"{aantal} bestanden: volledige telling plus een steekproef van "
                      f"{uitkomst['gecontroleerd']} bestand(en)."
                      + ("" if uitkomst["gelijk"] else " De steekproef vond een verschil."))}


# --------------------------------------------------------------------------
# 2009 — Verificatie op bestandsniveau
# --------------------------------------------------------------------------

def verificatie_op_bestandsniveau(bron: str | Path, doel: str | Path, *,
                                  algoritme: str = "sha256") -> dict:
    """2009 — Elk bestand wordt na het kopiëren opnieuw geopend en op waarde vergeleken.

    Van elk bestand wordt de controlesom van de bron berekend en die van het doelbestand
    *opnieuw van schijf gelezen* met :func:`inname.verificatie.teruglezen`, zodat de
    waarde niet uit een schrijfcache komt. Wijkt een digest af, dan staat het bestand met
    beide waarden in het verslag; er wordt geen bestand goedgekeurd dat niet is gelezen.
    """
    bron, doel = Path(bron), Path(doel)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen bronmap")
    regels: list[dict] = []
    for rel, pad in _bestanden_in(bron).items():
        tegenspeler = doel / rel
        bron_digest = verificatie.digest_van(pad, algoritme)
        if not tegenspeler.is_file():
            regels.append({"bestand": rel, "bron_digest": bron_digest, "doel_digest": None,
                           "gelijk": False, "reden": "Het doelbestand ontbreekt."})
            continue
        doel_digest = verificatie.teruglezen(tegenspeler, algoritme=algoritme)["digest"]
        gelijk = bron_digest == doel_digest
        regels.append({"bestand": rel, "bron_digest": bron_digest, "doel_digest": doel_digest,
                       "gelijk": gelijk, "reden": "" if gelijk else "De controlesommen wijken af."})
    mis = [r for r in regels if not r["gelijk"]]
    status, reden = _drempel_status(
        len(mis), len(regels), leeg_reden="De bronmap is leeg; er valt niets te vergelijken.")
    return {"nummer": 2009, "status": status, "bewijs": regels, "reden": reden,
            "algoritme": algoritme, "aantal": len(regels), "gelijk": not mis}


# --------------------------------------------------------------------------
# 2010 — Dubbele bestandsnamen detecteren
# --------------------------------------------------------------------------

def dubbele_bestandsnamen_detecteren(bron) -> dict:
    """2010 — Signaleert bestanden met dezelfde naam binnen één inname.

    Neemt een map of een lijst met namen en groepeert ze op hun kale bestandsnaam
    (hoofdletterongevoelig, want een tweede kaart kan ``CLIP01.MOV`` heten waar de eerste
    ``clip01.mov`` had — op een onverschillige bestemming overschrijven die elkaar). Een
    groep met meer dan één bestand wordt als botsing gemeld, met de paden erbij zodat te
    zien is welke twee elkaar zouden raken.
    """
    if isinstance(bron, (str, Path)) and Path(bron).is_dir():
        paden = list(_bestanden_in(bron).keys())
    else:
        paden = [str(p) for p in bron]
    groepen: dict[str, list[str]] = {}
    for pad in paden:
        groepen.setdefault(Path(pad).name.casefold(), []).append(pad)
    botsingen = {naam: sorted(paden) for naam, paden in groepen.items() if len(paden) > 1}
    status = "afwijking" if botsingen else "goed"
    return {"nummer": 2010, "status": status, "bewijs": {"botsingen": botsingen},
            "aantal": len(paden), "botsingen": botsingen,
            "reden": (f"{len(botsingen)} bestandsnaam/-namen komen meer dan één keer voor: "
                      "die zouden elkaar bij het kopiëren overschrijven."
                      if botsingen else "Elke bestandsnaam komt maar één keer voor.")}


# --------------------------------------------------------------------------
# 2011 — Innameverklaring genereren
# --------------------------------------------------------------------------

def innameverklaring_genereren(kaart: str, operator: str, resultaat, *,
                               moment: datetime | None = None,
                               uit: str | Path | None = None) -> dict:
    """2011 — Maakt een verklaring per inname met tijd, operator, kaart en resultaat.

    De velden worden canoniek (gesorteerd, vaste codering) vastgelegd en met een
    SHA-256-som verzegeld, zodat elk later veranderd teken de zegel breekt. ``resultaat``
    mag een tekst of een dict met de uitkomst van de controles zijn. Wordt ``uit``
    meegegeven, dan gaat de verklaring als leesbare JSON naar dat bestand. Dat de zegel
    geen gekwalificeerde ondertekening is, staat er met zoveel woorden bij (zie
    :data:`NOG_NA_TE_GAAN`).
    """
    if not str(kaart).strip():
        raise ValueError("Een innameverklaring zonder kaart is niets waard; geef de kaart mee.")
    if not str(operator).strip():
        raise ValueError("Een innameverklaring zonder operator is niets waard; geef de operator mee.")
    velden = {"kaart": str(kaart), "operator": str(operator),
              "moment": _iso(moment), "resultaat": resultaat}
    canoniek = json.dumps(velden, ensure_ascii=False, sort_keys=True, default=str)
    zegel = hashlib.sha256(canoniek.encode("utf-8")).hexdigest()
    verklaring = {**velden, "zegel": zegel, "zegelwijze": "sha256 over de canonieke velden",
                  "grens": _reden("Een wettelijk gekwalificeerde ondertekening")}
    geschreven = None
    if uit is not None:
        uit = Path(uit)
        uit.parent.mkdir(parents=True, exist_ok=True)
        uit.write_text(json.dumps(verklaring, ensure_ascii=False, indent=2), encoding="utf-8")
        geschreven = str(uit)
    return {"nummer": 2011, "status": "goed", "bewijs": verklaring, "verklaring": verklaring,
            "zegel": zegel, "geschreven": geschreven,
            "reden": "Verklaring opgemaakt en verzegeld met een SHA-256-som."}


# --------------------------------------------------------------------------
# 2012 — Controlelijst na elke kaart
# --------------------------------------------------------------------------

def controlelijst_na_elke_kaart(uitslagen) -> dict:
    """2012 — Een vaste lijst met controlepunten die na elke kaart wordt afgevinkt.

    De vaste punten staan in :data:`CONTROLEPUNTEN`. Elk punt krijgt een vinkje als de
    bijbehorende uitslag ``goed`` is; een punt dat niet in de uitslagen voorkomt blijft
    open met de reden, zodat een overgeslagen controle zichtbaar is en niet stil als
    gedaan telt.
    """
    norm = _normaliseer_uitslagen(uitslagen)
    lijst, open_punten = [], []
    for punt in CONTROLEPUNTEN:
        status = norm.get(punt)
        afgevinkt = status == "goed"
        if not afgevinkt:
            open_punten.append(punt)
        lijst.append({"controlepunt": punt, "status": status or "niet gedaan",
                      "afgevinkt": afgevinkt})
    if not lijst:
        return {"nummer": 2012, "status": "goed", "bewijs": lijst, "open": open_punten,
                "reden": "Geen controlepunten gedefinieerd."}
    status = "goed" if not open_punten else "afwijking"
    return {"nummer": 2012, "status": status, "bewijs": lijst, "open": open_punten,
            "reden": ("Alle controlepunten zijn afgevinkt." if not open_punten else
                      f"Nog open: {', '.join(open_punten)}.")}


# --------------------------------------------------------------------------
# 2013 — Afwijkingenlijst bij inname
# --------------------------------------------------------------------------

def afwijkingenlijst_bij_inname(kaartrapporten) -> dict:
    """2013 — Bundelt alle geconstateerde afwijkingen van een draaidag op één pagina.

    ``kaartrapporten`` is een lijst van ``{"kaart": naam, "rapport": <rapport>}`` (zoals
    het rapport van 2001, 2002 of 2009) of direct een rapport met een ``bewijs``-lijst.
    Elke regel in dat bewijs die niet goed is, komt met kaart en bestandsnaam op de lijst.
    Heeft geen enkele kaart een afwijking, dan is de lijst leeg en zegt de functie dat met
    zoveel woorden (een lege pagina mag niet als "in orde" worden gelezen).
    """
    afwijkingen: list[dict] = []
    for stuk in kaartrapporten:
        kaart = str(stuk.get("kaart", "?")) if isinstance(stuk, dict) else "?"
        rapport = stuk.get("rapport", stuk) if isinstance(stuk, dict) else stuk
        if not isinstance(rapport, dict):
            continue
        for regel in rapport.get("bewijs", []) or []:
            if not isinstance(regel, dict):
                continue
            if regel.get("compleet") is False or regel.get("gelijk") is False:
                afwijkingen.append({"kaart": kaart,
                                    "bestand": regel.get("bestand", "?"),
                                    "soort": "onvolledig" if regel.get("compleet") is False
                                             else "wijkt af"})
            elif regel.get("status") == "afwijking":
                afwijkingen.append({"kaart": kaart, "bestand": regel.get("bestand", "?"),
                                    "soort": "afwijking"})
    status = "afwijking" if afwijkingen else "goed"
    return {"nummer": 2013, "status": status, "bewijs": afwijkingen, "aantal": len(afwijkingen),
            "afwijkingen": afwijkingen,
            "reden": (f"{len(afwijkingen)} afwijking(en) gebundeld." if afwijkingen else
                      "Geen afwijkingen gevonden; de lijst is leeg omdat er niets te melden was.")}


# --------------------------------------------------------------------------
# 2014 — Verwachte clips vergelijken
# --------------------------------------------------------------------------

def verwachte_clips_vergelijken(draaiboek, ontvangen) -> dict:
    """2014 — Vergelijkt de scènelijst uit het draaiboek met de binnengekomen clips.

    Beide lijsten mogen clipnummers of bestandsnamen zijn. Elke regel wordt op zijn eerste
    nummer (of anders op zijn naam) tot een sleutel gemaakt, zodat ``scene 7`` en
    ``CLIP_0007.MOV`` bij elkaar horen. Wat in het draaiboek staat maar niet binnenkwam is
    een ontbrekende clip; wat binnenkwam maar niet in het draaiboek staat is extra. Een
    lege uitkomst wordt met zoveel woorden gemeld, niet als "alles goed" gepresenteerd.
    """
    verwacht = {_sleutel(naam): str(naam) for naam in draaiboek}
    aanwezig = {_sleutel(naam): str(naam) for naam in ontvangen}
    ontbreekt = sorted(verwacht[s] for s in verwacht if s not in aanwezig)
    extra = sorted(aanwezig[s] for s in aanwezig if s not in verwacht)
    status = "goed" if not ontbreekt and not extra else "afwijking"
    return {"nummer": 2014, "status": status,
            "bewijs": {"ontbreekt": ontbreekt, "extra": extra,
                       "verwacht": len(verwacht), "ontvangen": len(aanwezig)},
            "ontbreekt": ontbreekt, "extra": extra,
            "reden": ("De binnengekomen clips komen met het draaiboek overeen."
                      if status == "goed" else
                      f"{len(ontbreekt)} clip(s) uit het draaiboek ontbreken, "
                      f"{len(extra)} extra clip(s) binnengekomen.")}


# --------------------------------------------------------------------------
# 2015 — Ingeststatus per bestand
# --------------------------------------------------------------------------

def ingeststatus_per_bestand(bron: str | Path, doel: str | Path, *,
                             algoritme: str = "sha256") -> dict:
    """2015 — Toont in één lijst per bestand of het gekopieerd, gelezen en goedgekeurd is.

    Drie vlaggen per bestand, elk uit het echte materiaal: ``gekopieerd`` (staat het in
    het doel), ``gelezen`` (is het doelbestand te openen) en ``goedgekeurd`` (is de
    controlesom gelijk aan die van de bron). Een bestand is pas bruikbaar als alle drie
    waar zijn; de lijst laat zien waar het blijft steken.
    """
    bron, doel = Path(bron), Path(doel)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen bronmap")
    regels: list[dict] = []
    for rel, pad in _bestanden_in(bron).items():
        tegenspeler = doel / rel
        gekopieerd = tegenspeler.is_file()
        gelezen = _leesbaar(tegenspeler) if gekopieerd else False
        goedgekeurd = False
        if gekopieerd and gelezen:
            try:
                goedgekeurd = (verificatie.digest_van(pad, algoritme)
                               == verificatie.digest_van(tegenspeler, algoritme))
            except OSError:
                goedgekeurd = False
        regels.append({"bestand": rel, "gekopieerd": gekopieerd, "gelezen": gelezen,
                       "goedgekeurd": goedgekeurd})
    mis = [r for r in regels if not (r["gekopieerd"] and r["gelezen"] and r["goedgekeurd"])]
    status, reden = _drempel_status(
        len(mis), len(regels), leeg_reden="De bronmap is leeg; er valt niets te melden.")
    return {"nummer": 2015, "status": status, "bewijs": regels, "reden": reden,
            "aantal": len(regels), "volledig": not mis}


# --------------------------------------------------------------------------
# 2016 — Melding bij onvolledige kaart
# --------------------------------------------------------------------------

def _stand_van_kaart(bron: str | Path, doel: str | Path, *, algoritme: str) -> dict:
    """De kale stand van een kaart: ontbrekende, onleesbare en afwijkende bestanden."""
    bron, doel = Path(bron), Path(doel)
    ontbreekt, onleesbaar, wijkt_af = [], [], []
    for rel, pad in _bestanden_in(bron).items():
        tegenspeler = doel / rel
        if not tegenspeler.is_file():
            ontbreekt.append(rel)
            continue
        if not _leesbaar(tegenspeler):
            onleesbaar.append(rel)
            continue
        try:
            if verificatie.digest_van(pad, algoritme) != verificatie.digest_van(tegenspeler, algoritme):
                wijkt_af.append(rel)
        except OSError:
            onleesbaar.append(rel)
    return {"ontbreekt": sorted(ontbreekt), "onleesbaar": sorted(onleesbaar),
            "wijkt_af": sorted(wijkt_af)}


def melding_bij_onvolledige_kaart(bron: str | Path, doel: str | Path, *,
                                  algoritme: str = "sha256") -> dict:
    """2016 — Waarschuwt extra duidelijk als een kaart niet volledig of niet leesbaar bleek.

    Loopt de kaart na (bestaat het bestand, is het leesbaar, klopt de controlesom) en
    zet de bevinding om in een korte, dwingende melding. Is de kaart compleet, dan klinkt
    de melding rustig; is er iets mis, dan noemt de melding elke soort afwijking bij
    naam. Een stille "in orde" wordt nooit zonder grond gegeven.
    """
    bron, doel = Path(bron), Path(doel)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen bronmap")
    stand = _stand_van_kaart(bron, doel, algoritme=algoritme)
    aantal_mis = len(stand["ontbreekt"]) + len(stand["onleesbaar"]) + len(stand["wijkt_af"])
    if aantal_mis:
        status = "afwijking"
        melding = (f"LET OP: kaart niet volledig — {len(stand['ontbreekt'])} ontbreken, "
                   f"{len(stand['onleesbaar'])} onleesbaar, {len(stand['wijkt_af'])} wijken af. "
                   "Niet wissen; eerst opnieuw lezen.")
    else:
        status = "goed"
        melding = "Kaart compleet en leesbaar; geen onregelmatigheden."
    return {"nummer": 2016, "status": status, "bewijs": stand, "melding": melding,
            "reden": melding}


# --------------------------------------------------------------------------
# 2017 — Controle op afgekapte bestanden
# --------------------------------------------------------------------------

def controle_op_afgekapte_bestanden(bron: str | Path, doel: str | Path, *,
                                    verwachte_groottes: dict | None = None,
                                    tolerantie: int = 0) -> dict:
    """2017 — Detecteert bestanden die korter zijn dan verwacht.

    Vergelijkt per bestand de grootte in het doel met de verwachting. Is er geen
    ``verwachte_groottes``-tabel, dan geldt de grootte van het bronbestand als
    verwachting. Een doelbestand dat meer dan ``tolerantie`` byte kleiner is (of
    ontbreekt) geldt als afgekapt — bijvoorbeeld door een volle kaart of een lege accu.
    Groter zijn wordt gemeld als "niet afgekapt maar wel afwijkend".
    """
    bron, doel = Path(bron), Path(doel)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen bronmap")
    verwachte_groottes = verwachte_groottes or {}
    regels: list[dict] = []
    for rel, pad in _bestanden_in(bron).items():
        verwacht = int(verwachte_groottes.get(rel, pad.stat().st_size))
        tegenspeler = doel / rel
        if not tegenspeler.is_file():
            regels.append({"bestand": rel, "verwacht": verwacht, "gevonden": None,
                           "afgekapt": True, "soort": "ontbreekt"})
            continue
        gevonden = tegenspeler.stat().st_size
        afgekapt = gevonden < verwacht - tolerantie
        soort = "afgekapt" if afgekapt else ("groter dan verwacht" if gevonden > verwacht else "compleet")
        regels.append({"bestand": rel, "verwacht": verwacht, "gevonden": gevonden,
                       "afgekapt": afgekapt, "soort": soort})
    afgekapt = [r for r in regels if r["afgekapt"]]
    status, reden = _drempel_status(
        len(afgekapt), len(regels), leeg_reden="De bronmap is leeg; er valt niets te beoordelen.")
    return {"nummer": 2017, "status": status, "bewijs": regels, "afgekapt": afgekapt,
            "reden": (f"{len(afgekapt)} bestand(en) zijn korter dan verwacht (mogelijk volle "
                      "kaart of lege accu)." if afgekapt else reden)}


# --------------------------------------------------------------------------
# 2018 — Bestandsheader valideren
# --------------------------------------------------------------------------

def bestandsheader_valideren(bron: str | Path) -> dict:
    """2018 — Leest de bestandsheader uit om het type en formaat te controleren.

    De kopteksten (magic bytes) en hun plek komen uit :data:`inname.cameras_kaarten.EXT_KOP`,
    dezelfde tabel die de rest van de software gebruikt, zodat er niet twee waarheden
    ontstaan. Voor een bestandsvorm die daar niet in staat is geen koptekst bekend; dat
    wordt per bestand als "niet vast te stellen" gemeld in plaats van als goed.
    """
    bron = Path(bron)
    if bron.is_file():
        bestanden = {bron.name: bron}
    elif bron.is_dir():
        bestanden = _bestanden_in(bron)
    else:
        raise FileNotFoundError(f"{bron} is geen bestand of map")
    regels: list[dict] = []
    mis, onbekend = 0, 0
    for rel, pad in bestanden.items():
        ext = pad.suffix.lower()
        info = cameras_kaarten.EXT_KOP.get(ext)
        regel = {"bestand": rel, "extensie": ext}
        if info is None:
            regel["geldig"] = None
            regel["reden"] = f"Geen bekende koptekst voor {ext or 'zonder extensie'}."
            onbekend += 1
        else:
            offset, magie = info
            with pad.open("rb") as stroom:
                stroom.seek(offset)
                kop = stroom.read(len(magie))
            regel["geldig"] = kop == magie
            regel["verwacht"] = magie.hex()
            regel["gevonden"] = kop.hex()
            regel["reden"] = "" if regel["geldig"] else f"Koptekst wijkt af voor {rel}."
            if not regel["geldig"]:
                mis += 1
        regels.append(regel)
    if mis:
        status = "afwijking"
    elif onbekend and onbekend == len(regels):
        status = "niet vast te stellen"
    else:
        status = "goed"
    return {"nummer": 2018, "status": status, "bewijs": regels, "reden":
            (f"{mis} bestand(en) met een onjuiste koptekst." if mis else
             (f"{onbekend} bestand(en): geen bekende koptekst om tegen te toetsen."
              if onbekend else "Elke koptekst klopt met de extensie."))}


# --------------------------------------------------------------------------
# 2019 — Mediaverkenning na inname
# --------------------------------------------------------------------------

def mediaverkenning_na_inname(bron: str | Path, *, fps: float | None = None) -> dict:
    """2019 — Zet de ingelezen bestanden klaar voor een korte verkenning.

    Per mediabestand wordt nagegaan of het te openen is, welk formaat het heeft en — waar
    de container dat prijsgeeft — hoeveel frames en hoe lang het duurt, zodat een mens (of
    een speler die de aanroeper opent) het kort kan bekijken en beluisteren. De software
    leest zelf geen beeld of geluid uit: of de scène scherp is en het geluid klopt, kan ze
    niet beoordelen en dat staat er met de reden bij (zie :data:`NOG_NA_TE_GAAN`).
    """
    bron = Path(bron)
    if bron.is_file():
        bestanden = {bron.name: bron}
    elif bron.is_dir():
        bestanden = _bestanden_in(bron)
    else:
        raise FileNotFoundError(f"{bron} is geen bestand of map")
    regels: list[dict] = []
    onleesbaar = 0
    for rel, pad in bestanden.items():
        openbaar = _leesbaar(pad)
        frames = _frames_van_bestand(pad) if openbaar else None
        regel = {"bestand": rel, "openbaar": openbaar, "frames": frames,
                 "duur_seconden": round(frames / float(fps), 3)
                 if (frames is not None and fps) else None,
                 "klaar_voor_verkenning": openbaar}
        if not openbaar:
            regel["reden"] = "Het bestand is niet te openen."
            onleesbaar += 1
        regels.append(regel)
    if onleesbaar:
        status = "afwijking"
        reden = f"{onleesbaar} bestand(en) zijn niet te openen voor de verkenning."
    elif not regels:
        status = "niet vast te stellen"
        reden = "Geen bestanden om te verkennen."
    else:
        status = "goed"
        reden = ("De bestanden staan klaar en zijn technisch leesbaar; het kijk- en "
                 "luisteroordeel zelf kan de software niet geven — "
                 + _reden("Het beeld- en geluidoordeel na de inname"))
    return {"nummer": 2019, "status": status, "bewijs": regels, "reden": reden,
            "onleesbaar": onleesbaar}


# --------------------------------------------------------------------------
# 2020 — Verificatiedrempel instellen
# --------------------------------------------------------------------------

def verificatiedrempel_instellen(productie: str, *, niveau: str = "steekproef") -> dict:
    """2020 — Bepaalt per productie hoe streng de controle is.

    De niveaus staan in :data:`NIVEAUS`, van ``telling`` (alleen het aantal bestanden)
    tot ``volledig`` (elk bestand op controlesom). De functie koppelt het gekozen niveau
    aan de controles die dan echt worden uitgevoerd, zodat het scherm en de ingest
    dezelfde strengheid gebruiken. Een onbekend niveau wordt geweigerd in plaats van stil
    terug te vallen op een strenger of losser niveau.
    """
    if niveau not in NIVEAUS:
        raise ValueError(f"Onbekend niveau '{niveau}'. Kies uit: "
                         + ", ".join(sorted(NIVEAUS)))
    keuze = NIVEAUS[niveau]
    return {"nummer": 2020, "status": "goed", "productie": str(productie), "niveau": niveau,
            "bewijs": {"niveau": niveau, "controles": keuze["controles"],
                       "naam": keuze["naam"]},
            "controles": keuze["controles"],
            "reden": f"{keuze['naam']}: {keuze['toelichting']}"}


# --------------------------------------------------------------------------
# De optietabel en de beschrijving
# --------------------------------------------------------------------------

#: De twintig opties van groep CY, met per optie het nummer, de titel en de functie die
#: het echte werk doet. ``nummer`` is het nummer in het 600-boek (2001-2020).
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2001, "Verificatierapport na inname", "verificatierapport_na_inname"),
    (2002, "Controle op ontbrekende frames", "controle_ontbrekende_frames"),
    (2003, "Frametelling per clip", "frametelling_per_clip"),
    (2004, "Bestandsaantal tegen verwachting", "bestandsaantal_tegen_verwachting"),
    (2005, "Verwachte mapstructuur toetsen", "verwachte_mapstructuur_toetsen"),
    (2006, "Ingestgoedkeuring per kaart", "ingestgoedkeuring_per_kaart"),
    (2007, "Volledigheidsmelding bij afronding", "volledigheidsmelding_bij_afronding"),
    (2008, "Steekproeftelling grote kaarten", "steekproeftelling_grote_kaarten"),
    (2009, "Verificatie op bestandsniveau", "verificatie_op_bestandsniveau"),
    (2010, "Dubbele bestandsnamen detecteren", "dubbele_bestandsnamen_detecteren"),
    (2011, "Innameverklaring genereren", "innameverklaring_genereren"),
    (2012, "Controlelijst na elke kaart", "controlelijst_na_elke_kaart"),
    (2013, "Afwijkingenlijst bij inname", "afwijkingenlijst_bij_inname"),
    (2014, "Verwachte clips vergelijken", "verwachte_clips_vergelijken"),
    (2015, "Ingeststatus per bestand", "ingeststatus_per_bestand"),
    (2016, "Melding bij onvolledige kaart", "melding_bij_onvolledige_kaart"),
    (2017, "Controle op afgekapte bestanden", "controle_op_afgekapte_bestanden"),
    (2018, "Bestandsheader valideren", "bestandsheader_valideren"),
    (2019, "Mediaverkenning na inname", "mediaverkenning_na_inname"),
    (2020, "Verificatiedrempel instellen", "verificatiedrempel_instellen"),
)


def tabel() -> list[dict]:
    """De twintig opties op een rij, met per stuk of de functie bestaat."""
    uit = []
    for nummer, titel, functienaam in OPTIES:
        uit.append({"nummer": nummer, "titel": titel, "functienaam": functienaam,
                    "beschikbaar": callable(globals().get(functienaam))})
    return uit


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel."""
    regels = ["Ingestcontrole en verificatie (600-boek 2001-2020)", ""]
    for nummer, titel, functienaam in OPTIES:
        regels.append(f"{nummer:>4}  {titel:<34} {functienaam}")
    regels += ["", "Niet na te rekenen feiten (staan met de reden in NOG_NA_TE_GAAN):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)


__all__ = [
    "NOG_NA_TE_GAAN", "OPTIES", "CONTROLEPUNTEN", "NIVEAUS", "STEEKPROEF_DREMPEL",
    "verificatierapport_na_inname", "controle_ontbrekende_frames", "frametelling_per_clip",
    "bestandsaantal_tegen_verwachting", "verwachte_mapstructuur_toetsen",
    "ingestgoedkeuring_per_kaart", "volledigheidsmelding_bij_afronding",
    "steekproeftelling_grote_kaarten", "verificatie_op_bestandsniveau",
    "dubbele_bestandsnamen_detecteren", "innameverklaring_genereren",
    "controlelijst_na_elke_kaart", "afwijkingenlijst_bij_inname",
    "verwachte_clips_vergelijken", "ingeststatus_per_bestand",
    "melding_bij_onvolledige_kaart", "controle_op_afgekapte_bestanden",
    "bestandsheader_valideren", "mediaverkenning_na_inname", "verificatiedrempel_instellen",
    "tabel", "beschrijf",
]
