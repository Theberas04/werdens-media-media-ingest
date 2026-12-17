"""Drone- en luchtopname-ecosysteem: het 500-boek, groep AO (opties 781-800).

Luchtopnames komen in de praktijk van consumenten- en productiedrones (DJI, en in
mindere mate Autel en productiemodellen). Wat een drone op de kaart achterlaat, is
goed te beschrijven en na te rekenen:

* **Het videobestand.** Een drone schrijft zijn beeld als ``.MP4`` (soms ``.MOV``) weg.
  In de monsterbeschrijving van dat bestand staat de resolutie van de videospoor (de
  ``avc1``/``hvc1``/``apcn``-box). Zie ``resolutie_bewaken()`` en ``_video_resolutie()``.
* **De telemetrie naast het beeld.** De meeste drones schrijven naast de video een
  ondertitelbestand met vlieggegevens (``.SRT``). Dat is leesbare tekst: per beeldje een
  blok met een tijdstip, de GPS-breedte en -lengte, de hoogte ten opzichte van het
  startpunt en de absolute hoogte, en vaak de brandpuntsafstand, de iso, de sluitertijd
  en het diafragma. Daar komt ``hoogte_snelheid_lezen()`` uit, en daar rekenen
  ``beweging_markeren()`` en ``vluchtgebied_noteren()`` mee. Zie ``_lees_srt()``.
* **De opnametijd uit de bestandsnaam.** ``DJI_20220515123456_0001_D.MP4`` legt in de
  veertien cijfers jaar-maand-dag-uur-minuut-seconde vast. Zie ``_stempel_uit_naam()``.
* **De metadata in de container.** Een drone legt in de video ook een modelcode en
  dikwijls de opnamelocatie vast (Apple-QuickTime-sleutels, o.a. de ISO 6709-locatie).
  Zie ``vluchtgegevens_koppelen()``.

Wat je er *niet* aan kunt zien, en daarom eerlijk in ``NOG_NA_TE_GAAN`` staat: de
windsterkte (geen veld in de telemetrie), de vervormingscoëfficiënten van het objectief
(die horen bij een kalibratieprofiel en staan niet op de kaart), de koppeling van de
modelcode op de kaart aan de commerciële modelnaam, en het aantal audiosporen. Er wordt
hier **niets** verzonnen: ontbreekt de informatie, dan zegt de functie dat met zoveel
woorden. Geen enkele codecwaarde, SMPTE-UL of bitsnelheid wordt hier ingevuld.

De nummers tussen haakjes zijn de opties uit het 500-boek; de reeks 781-800 loopt door
waar de actie-groep (tot 780) ophoudt.
"""
from __future__ import annotations

import csv
import json
import math
import re
from datetime import date, datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Constanten
# ---------------------------------------------------------------------------

#: Zoveel bytes van een telemetriebestand lezen we hoogstens; SRT-bestanden kunnen
#: groot worden en we hebben alleen de vlieggegevens nodig.
TELEMETRIE_MAX_BYTES = 8 * 1024 * 1024

#: Zoveel bytes vooraan en achteraan een videobestand lezen we voor de meta- en
#: resolutieboxen. De ``moov`` kan vooraan of achteraan staan; vandaar beide kanten.
VIDEO_KOP_BYTES = 1024 * 1024
VIDEO_STAART_BYTES = 1024 * 1024

#: De extensies waarmee drones hun beeld wegschrijven.
VIDEO_EXTENSIES = (".mp4", ".mov")
#: De extensie van de telemetrie naast het beeld (ondertitelbestand).
TELEMETRIE_EXTENSIES = (".srt",)
#: De miniatuurafbeelding die veel drones naast de video zetten.
MINIATUUR_EXTENSIES = (".thm",)
#: De lage-resolutieversie (proxy) die sommige modellen naast de video zetten.
LAGE_RES_EXTENSIES = (".lrf",)

#: De sleutels die QuickTime/Apple gebruikt voor de metadata in de container. Bron:
#: de Apple QuickTime Metadata-standaard (sleutelreeksen ``com.apple.quicktime.*``) en
#: de DJI-handleidingen die de modelcode en de opnamelocatie noemen.
SLEUTEL_LOCATIE = b"com.apple.quicktime.location.ISO6709"
SLEUTEL_MODEL = b"com.apple.quicktime.model"
SLEUTEL_MAKE = b"com.apple.quicktime.make"
SLEUTEL_CREATIEDATUM = b"com.apple.quicktime.creationdate"

#: De ISO 6709-locatiereeks: breedte, lengte en (soms) hoogte, elk met teken, en
#: afgesloten met een schuine streep. Bron: ISO 6709 (voorbeeld ``+52.1234+004.5678/``).
ISO6709_PATROON = re.compile(r"([+-]\d{1,3}(?:\.\d+)?)([+-]\d{1,3}(?:\.\d+)?)([+-]\d+(?:\.\d+)?)?/")

#: De fourcc's van de videomonsterbeschrijving waaruit de resolutie te lezen is. Bron:
#: de ISO/IEC 14496-12 (MP4) ``VisualSampleEntry``; de namen zijn de bekende
#: videocodec-vakjes (H.264 ``avc1``, H.265 ``hvc1``/``hev1``, ProRes ``apcn`` enz.).
VIDEO_SAMPLE_FOURCCS = (b"avc1", b"hvc1", b"hev1", b"mp4v",
                        b"apch", b"apcn", b"apcs", b"apco", b"ap4h")

#: Waar in de ``VisualSampleEntry`` de breedte en de hoogte staan (16 bits, big-endian),
#: gerekend vanaf de boxgrootte: 4 (grootte) + 4 (type) + 24 (voorgeschreven velden)
#: = 32. Bron: ISO/IEC 14496-12, ``VisualSampleEntry`` (breedte en hoogte na de
#: reserved- en pre_defined-velden).
SAMPLE_BREEDTE_OFFSET = 32
SAMPLE_HOOGTE_OFFSET = 34

#: De tijdreeksextractie uit een telemetrieblok en de losse velden erin. Bron: het
#: gangbare DJI-SRT-formaat, waarin elk blok een regel met tijdstip en een regel met
#: ``[sleutel: waarde]``-velden heeft (o.a. ``latitude``, ``longitude``,
#: ``rel_alt``/``abs_alt``, ``focal_len``, ``iso``, ``shutter``, ``fnum``).
TELEMETRIE_TIJD = re.compile(r"(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,3}))?")
TELEMETRIE_VELDEN: dict[str, re.Pattern[str]] = {
    "latitude": re.compile(r"\[latitude:\s*(-?\d+(?:\.\d+)?)\]"),
    "longitude": re.compile(r"\[longitude:\s*(-?\d+(?:\.\d+)?)\]"),
    "rel_alt": re.compile(r"\[rel_alt:\s*(-?\d+(?:\.\d+)?)"),
    "abs_alt": re.compile(r"abs_alt:\s*(-?\d+(?:\.\d+)?)\]"),
    "focal_len": re.compile(r"\[focal_len:\s*(-?\d+(?:\.\d+)?)\]"),
    "iso": re.compile(r"\[iso:\s*(-?\d+(?:\.\d+)?)\]"),
    "shutter": re.compile(r"\[shutter:\s*([^\]]+)\]"),
    "fnum": re.compile(r"\[fnum:\s*(-?\d+(?:\.\d+)?)\]"),
    "speed": re.compile(r"\[speed:\s*(-?\d+(?:\.\d+)?)\]"),
}

#: De vaste uitleesprofielen per dronemodel (optie 797). Bewust een tabel met de
#: *bestandsvormen* die een model wegschrijft — dat is aan de kaart te zien — en niet
#: met codecwaarden of bitsnelheden, die per opname-instelling verschillen en niet vast
#: zijn. Welke modelcode op de kaart bij welke commerciële naam hoort, staat in
#: NOG_NA_TE_GAAN en wordt hier niet gegokt.
UITLEESPROFIELEN: tuple[dict, ...] = (
    {"model": "DJI Mini-serie", "bestandsvormen": (".MP4", ".SRT", ".THM"),
     "advies": ("Neem video en het bijbehorende SRT-telemetriebestand samen mee.",
                "De THM-miniatuur gaat mee voor het overzicht.")},
    {"model": "DJI Air-serie", "bestandsvormen": (".MP4", ".SRT", ".THM"),
     "advies": ("Houd per vlucht de videobestanden en hun SRT bij elkaar.",
                "Sorteer op het tijdstempel in de bestandsnaam.")},
    {"model": "DJI Mavic-serie", "bestandsvormen": (".MP4", ".MOV", ".SRT", ".THM", ".LRF"),
     "advies": ("Neem ook de LRF-proxy mee als die er is; die versnelt het monteren.",
                "SRT-telemetrie hoort bij de video met dezelfde bestandsstam.")},
    {"model": "DJI Phantom-serie", "bestandsvormen": (".MP4", ".SRT", ".THM"),
     "advies": ("Neem de kaart in één keer in; laat niets los achter.",
                "Controleer of elk videobestand een SRT naast zich heeft.")},
    {"model": "DJI Inspire-serie", "bestandsvormen": (".MOV", ".MP4", ".SRT", ".THM"),
     "advies": ("Neem de kaart als geheel mee, inclusief de MOV-bestanden.",
                "Bewaar de SRT-telemetrie naast de bijbehorende video.")},
)

#: De drempel (in meter per seconde) waarboven een beweging als snel geldt en de clip
#: voor stabilisatie wordt gemarkeerd (optie 782 en 792). De keuze is een werkdrempel,
#: geen cijfer uit een document; de gebruiker kan hem per opdracht bijstellen.
BEWEGING_DREMPEL_M_S = 8.0

#: De drempel (in meter per seconde) waarboven windinvloed aannemelijk is (optie 796).
WIND_DREMPEL_M_S = 8.0

#: Standaard bewaartermijn (in jaren) voor het archiefprofiel (optie 799). De keuze
#: hangt van het contract af; deze waarde is de gebruikelijk termijn voor reportage- en
#: documentairemateriaal.
ARCHIEF_BEWAARTERMIJN_JAREN = 5


class DroneFout(ValueError):
    """Een drone-handeling die niet kan — met uitleg, geen crash."""


# ---------------------------------------------------------------------------
# Wat ik niet durf vast te leggen, met de reden. Nooit gokken.
# ---------------------------------------------------------------------------

NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderwerp": "De windsterkte tijdens de vlucht",
     "waarom": ("De gangbare telemetrie naast het beeld bevat geen windveld; wind wordt "
                "door de drone niet als meting weggeschreven. Wat je wél ziet is dat de "
                "drone tegen de wind in moet corrigeren (drift en scheefstand). Daarom "
                "melden we 'mogelijke windinvloed' als afgeleide en niet als gemeten wind, "
                "tenzij de gebruiker de wind aanlevert.")},
    {"onderwerp": "De vervormingscoëfficiënten van het drone-objectief",
     "waarom": ("De kromming van een groothoekobjectief (radiale en tangentiële "
                "vervorming) staat niet in het videobestand noch in de telemetrie; die "
                "hoort bij een kalibratieprofiel dat de gebruiker of de fabriek aanlevert. "
                "Zonder dat profiel koppelen we alleen de brandpuntsafstand en melden we "
                "dat de correctie nog niet nagerekend is.")},
    {"onderwerp": "De koppeling van de modelcode op de kaart aan de commerciële modelnaam",
     "waarom": ("De drone schrijft een korte modelcode weg (bijvoorbeeld in de "
                "containermetadata) maar de koppeling van die code aan de verkoopnaam "
                "staat in geen openbaar document bij de kaart. We nemen de code over "
                "zoals hij er staat en noemen geen modelnaam die we niet kunnen bewijzen.")},
    {"onderwerp": "Het aantal audiosporen in het videobestand",
     "waarom": ("Het aantal sporen zit in de containerstructuur die per model en per "
                "firmware verschilt en niet op één vaste plek in de gelezen kop staat. We "
                "koppelen de sporen die de gebruiker aanlevert en melden het anders als "
                "onbekend.")},
    {"onderwerp": "De exacte codecwaarde en bitsnelheid van de opname",
     "waarom": ("Die volgen uit de opname-instellingen van de drone en verschillen per "
                "vlucht; ze zijn niet als vast gegeven op de kaart te lezen en worden hier "
                "daarom niet ingevuld.")},
    {"onderwerp": "De scheefstand (attitude) en de gimbalstand bij oudere modellen",
     "waarom": ("Alleen recentere telemetrievarianten schrijven hoekstanden weg; oudere "
                "SRT-bestanden bevatten ze niet. Waar ze ontbreken leiden we de beweging af "
                "uit de positieverandering en niet uit een hoek die er niet is.")},
)


# ---------------------------------------------------------------------------
# Hulpfuncties
# ---------------------------------------------------------------------------

def _lees_bytes(pad: str | Path, kop: int = VIDEO_KOP_BYTES,
                staart: int = VIDEO_STAART_BYTES) -> bytes:
    """Lees het eerste en het laatste stuk van een bestand; onleesbaar geeft leeg.

    De meta- en resolutieboxen van een MP4/MOV kunnen vooraan (``moov`` voor de ``mdat``)
    of achteraan staan; daarom lezen we beide kanten en plakken ze aan elkaar.
    """
    try:
        with Path(pad).open("rb") as bestand:
            eerste = bestand.read(kop)
            bestand.seek(0, 2)
            lengte = bestand.tell()
            if lengte > kop + staart:
                bestand.seek(lengte - staart)
                laatste = bestand.read(staart)
                return eerste + b"\n" + laatste
            bestand.seek(0)
            return bestand.read()
    except OSError:
        return b""


def _lees_tekst(pad: str | Path, max_bytes: int = TELEMETRIE_MAX_BYTES) -> str:
    """Lees een tekstbestand (de telemetrie) met vervanging van onbekende tekens."""
    try:
        with Path(pad).open("rb") as bestand:
            ruw = bestand.read(max_bytes)
    except OSError:
        return ""
    return ruw.decode("utf-8", errors="replace")


def _scan_kaart(bron: str | Path, max_diepte: int = 6):
    """Loop een dronekaart door: mappen, extensies en bestandsnamen (begrensd)."""
    map_ = Path(bron).expanduser()
    if not map_.is_dir():
        raise DroneFout(f"Geen bestaande kaartmap: {map_}")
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
    """Alle bestanden onder een kaartmap met een van de extensies, gesorteerd.

    Gaat het om een enkel bestand, dan telt het mee als de extensie klopt.
    """
    map_ = Path(bron).expanduser()
    laag = tuple(e.lower() for e in extensies)
    if map_.is_file():
        return [map_] if map_.suffix.lower() in laag else []
    if not map_.is_dir():
        return []
    return sorted(p for p in map_.rglob("*") if p.is_file() and p.suffix.lower() in laag)


def _video_bestanden(bron: str | Path) -> list[Path]:
    """Alle videobestanden (.MP4/.MOV) onder een kaartmap, gesorteerd."""
    return _bestanden(bron, VIDEO_EXTENSIES)


def _telemetrie_bestanden(bron: str | Path) -> list[Path]:
    """Alle telemetriebestanden (.SRT) onder een kaartmap, gesorteerd."""
    return _bestanden(bron, TELEMETRIE_EXTENSIES)


def _telemetrie_voor(video: Path, alle: list[Path]) -> Path | None:
    """Het SRT-bestand met dezelfde bestandsstam als de video, of niets."""
    stam = video.stem.lower()
    for pad in alle:
        if pad.stem.lower() == stam:
            return pad
    return None


def _stempel_uit_naam(naam: str) -> datetime | None:
    """Haal het opnametijdstip (14 cijfers) uit een dronenaam, of niets.

    ``DJI_20220515123456_0001_D.MP4`` levert 15 mei 2022, 12:34:56. Staat er geen
    veertiencijferige reeks in de naam, dan is er geen tijdstip aan te ontlenen.
    """
    treffer = re.search(r"(?<!\d)(\d{14})(?!\d)", Path(naam).stem)
    if not treffer:
        return None
    cijfer = treffer.group(1)
    try:
        return datetime(int(cijfer[0:4]), int(cijfer[4:6]), int(cijfer[6:8]),
                        int(cijfer[8:10]), int(cijfer[10:12]), int(cijfer[12:14]))
    except ValueError:
        return None


def _lees_srt(pad: str | Path) -> list[dict]:
    """Lees de telemetrie uit een SRT-ondertitelbestand: één dict per beeldje.

    Elk blok levert het tijdstip en de velden die erin staan (breedte, lengte, hoogte,
    brandpuntsafstand, iso enz.). Ontbreekt een veld in een blok, dan komt het ook niet
    in de dict — er wordt niets aangevuld. Een onleesbaar of leeg bestand geeft een lege
    lijst.
    """
    tekst = _lees_tekst(pad)
    if not tekst:
        return []
    monsters: list[dict] = []
    for blok in re.split(r"\n\s*\n", tekst):
        monster: dict = {}
        treffer = TELEMETRIE_TIJD.search(blok)
        if treffer:
            jaar, maand, dag, uur, minuut, seconde = (int(treffer.group(i)) for i in range(1, 7))
            micro = int((treffer.group(7) or "0").ljust(3, "0"))
            try:
                monster["tijd"] = datetime(jaar, maand, dag, uur, minuut, seconde, micro * 1000)
            except ValueError:
                pass
        for naam, patroon in TELEMETRIE_VELDEN.items():
            gevonden = patroon.search(blok)
            if not gevonden:
                continue
            ruwe = gevonden.group(1).strip()
            if naam == "shutter":
                monster["shutter"] = ruwe
                continue
            try:
                monster[naam] = float(ruwe)
            except ValueError:
                continue
        if monster:
            monsters.append(monster)
    return monsters


def _afstand_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """De afstand in meters tussen twee GPS-punten (haversine-benadering).

    Bron: de standaard havversineformule met de gemiddelde aardstraal van 6371 km.
    """
    straal = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * straal * math.asin(math.sqrt(min(1.0, a)))


def _snelheden(monsters: list[dict]) -> list[float]:
    """Reken uit de telemetrie de snelheden (m/s) tussen opeenvolgende beeldjes.

    We hebben breedte, lengte en tijdstip nodig; ontbreekt een van die drie, dan wordt
    dat paar overgeslagen. De snelheid is de afstand gedeeld door het tijdsverschil —
    narekendbaar uit de echte punten, geen ingevuld getal.
    """
    uit: list[float] = []
    vorige = None
    for monster in monsters:
        if not all(k in monster for k in ("latitude", "longitude", "tijd")):
            vorige = None
            continue
        if vorige is not None:
            dt = (monster["tijd"] - vorige["tijd"]).total_seconds()
            if dt > 0:
                d = _afstand_m(vorige["latitude"], vorige["longitude"],
                               monster["latitude"], monster["longitude"])
                uit.append(d / dt)
        vorige = monster
    return uit


def _mediaan(waarden: list[float]) -> float | None:
    """De mediaan van een lijst getallen, of niets als de lijst leeg is."""
    if not waarden:
        return None
    gesorteerd = sorted(waarden)
    midden = len(gesorteerd) // 2
    if len(gesorteerd) % 2:
        return gesorteerd[midden]
    return (gesorteerd[midden - 1] + gesorteerd[midden]) / 2


def _printbare_reeksen(ruw: bytes, min_lengte: int = 3) -> list[str]:
    """Alle leesbare tekstreeksen (ASCII) in een byteblok, langste eerst.

    De containermetadata staat vol met box-framing; we pakken de leesbare reeksen eruit
    en laten de beller de langste (de waarde) kiezen.
    """
    reeksen: list[str] = []
    huidig = bytearray()
    for byte in ruw:
        if 32 <= byte < 127:
            huidig.append(byte)
        else:
            if len(huidig) >= min_lengte:
                reeksen.append(huidig.decode("ascii"))
            huidig = bytearray()
    if len(huidig) >= min_lengte:
        reeksen.append(huidig.decode("ascii"))
    reeksen.sort(key=len, reverse=True)
    return reeksen


def _meta_waarde(ruw: bytes, sleutel: bytes) -> str | None:
    """De waarde achter een metadata-sleutel in de container, of niets.

    We zoeken de sleutelreeks en nemen de eerste leesbare reeks die erachter staat (de
    boxlengtes en het ``data``-atoom worden overgeslagen). Niets gevonden betekent niets
    terug; er wordt geen waarde verzonnen.
    """
    plek = ruw.find(sleutel)
    if plek < 0:
        return None
    staart = ruw[plek + len(sleutel):plek + len(sleutel) + 256]
    reeksen = _printbare_reeksen(staart, min_lengte=2)
    return reeksen[0] if reeksen else None


def _iso6709_locatie(ruw: bytes) -> dict | None:
    """De opnamelocatie uit de containermetadata (ISO 6709), of niets.

    We zoeken de locatiesleutel en lezen de reeks erachter uit: breedte, lengte en
    (soms) hoogte, elk met teken en afgesloten met een schuine streep. Bron: ISO 6709.
    """
    waarde = _meta_waarde(ruw, SLEUTEL_LOCATIE)
    if not waarde:
        return None
    treffer = ISO6709_PATROON.search(waarde)
    if not treffer:
        return None
    try:
        breedte = float(treffer.group(1))
        lengte = float(treffer.group(2))
        hoogte = float(treffer.group(3)) if treffer.group(3) else None
    except ValueError:
        return None
    return {"breedte": breedte, "lengte": lengte, "hoogte": hoogte, "ruw": waarde}


def _video_resolutie(pad: str | Path) -> dict | None:
    """De resolutie van het videospoor uit de monsterbeschrijving, of niets.

    We zoeken de fourcc van de monsterbeschrijving (``avc1``, ``hvc1``, ``apcn`` enz.)
    in de gelezen kop en staart en lezen de breedte en hoogte op hun vaste plek in de
    ``VisualSampleEntry`` (16 bits, big-endian). Bron: ISO/IEC 14496-12. Staat de
    beschrijving niet in het gelezen deel, dan is de resolutie hier niet te bepalen —
    dat wordt gemeld, niet gegokt.
    """
    ruw = _lees_bytes(pad)
    if not ruw:
        return None
    for fourcc in VIDEO_SAMPLE_FOURCCS:
        start = 0
        while True:
            i = ruw.find(fourcc, start)
            if i < 0:
                break
            invoer = i - 4  # de box begint vier bytes vóór de fourcc (de grootte)
            b_off = invoer + SAMPLE_BREEDTE_OFFSET
            h_off = invoer + SAMPLE_HOOGTE_OFFSET
            if h_off + 2 <= len(ruw):
                breedte = int.from_bytes(ruw[b_off:b_off + 2], "big")
                hoogte = int.from_bytes(ruw[h_off:h_off + 2], "big")
                if 0 < breedte <= 20000 and 0 < hoogte <= 20000:
                    return {"breedte": breedte, "hoogte": hoogte,
                            "fourcc": fourcc.decode("ascii")}
            start = i + 1
    return None


def _clip_gegevens(video: Path, telemetrie: list[dict]) -> dict:
    """De vlieggegevens van één videobestand: tijd, locatie en bron.

    De opnametijd komt bij voorkeur uit de bestandsnaam (het veertiencijferige
    tijdstempel), anders uit het eerste telemetriemonster, en anders uit de schrijfdatum
    van het bestand (bij benadering). De locatie komt bij voorkeur uit de telemetrie en
    anders uit de containermetadata (ISO 6709). Elke gevonden waarde wordt gemeld, en de
    bron erbij; niets wordt aangevuld.
    """
    gegevens: dict = {"naam": video.name, "opnametijd": None, "tijd_bron": "",
                      "latitude": None, "longitude": None, "locatie_bron": "",
                      "focal_len": None}
    stempel = _stempel_uit_naam(video.name)
    if stempel is not None:
        gegevens["opnametijd"] = stempel.isoformat(sep=" ")
        gegevens["tijd_bron"] = "bestandsnaam"
    if telemetrie:
        eerste = next((m for m in telemetrie if "tijd" in m), None)
        if eerste and gegevens["opnametijd"] is None:
            gegevens["opnametijd"] = eerste["tijd"].isoformat(sep=" ")
            gegevens["tijd_bron"] = "telemetrie"
        loc = next((m for m in telemetrie if "latitude" in m and "longitude" in m), None)
        if loc:
            gegevens["latitude"] = loc["latitude"]
            gegevens["longitude"] = loc["longitude"]
            gegevens["locatie_bron"] = "telemetrie"
        brandpunt = next((m["focal_len"] for m in telemetrie if "focal_len" in m), None)
        gegevens["focal_len"] = brandpunt
    if gegevens["opnametijd"] is None:
        try:
            gegevens["opnametijd"] = datetime.fromtimestamp(video.stat().st_mtime).isoformat(sep=" ")
            gegevens["tijd_bron"] = "schrijfdatum (bij benadering)"
        except OSError:  # pragma: no cover - alleen bij zeldzame rechtenproblemen
            pass
    if gegevens["latitude"] is None:
        ruw = _lees_bytes(video)
        locatie = _iso6709_locatie(ruw)
        if locatie:
            gegevens["latitude"] = locatie["breedte"]
            gegevens["longitude"] = locatie["lengte"]
            gegevens["locatie_bron"] = "containermetadata (ISO 6709)"
    return gegevens


def _plus_jaren(datum: date, jaren: int) -> date:
    """Tel een aantal jaren bij een datum op; 29 februari schuift naar 28 februari.

    Rekenen met 365 dagen per jaar loopt mis op schrikkeljaren; daarom tellen we het
    jaartal op en vangen we de 29e februari apart af.
    """
    try:
        return datum.replace(year=datum.year + jaren)
    except ValueError:
        return datum.replace(year=datum.year + jaren, day=28)


def _esc_csv_waarde(waarde) -> str:
    """Zet een waarde om naar tekst voor in een CSV-regel."""
    return "" if waarde is None else str(waarde)


# ---------------------------------------------------------------------------
# 781: Vluchtgegevens koppelen
# ---------------------------------------------------------------------------

def vluchtgegevens_koppelen(bron: str | Path) -> dict:
    """781 — Koppel opnametijd en vlieggegevens aan elke clip voor de verantwoording.

    Wat je aan het echte materiaal ziet: naast elk videobestand staat (meestal) een
    telemetriebestand met dezelfde bestandsstam. Daaruit komen het tijdstip, de
    GPS-breedte en -lengte en de brandpuntsafstand. Staat er geen telemetrie, dan kijken
    we in de containermetadata naar de opnamelocatie (ISO 6709). Elke clip krijgt zo zijn
    tijd en plaats met de bron erbij; ontbreekt alles, dan meldt de functie dat per clip.
    """
    videos = _video_bestanden(bron)
    if not Path(bron).expanduser().exists():
        raise DroneFout(f"Geen bestaande kaartmap: {Path(bron).expanduser()}")
    if not videos:
        return {"status": "leeg", "clips": [], "bewijs": [],
                "reden": "Geen videobestanden (.MP4/.MOV) gevonden om gegevens aan te koppelen.",
                "functie": "vluchtgegevens_koppelen"}
    alle_srt = _telemetrie_bestanden(bron)
    clips: list[dict] = []
    bewijs: list[str] = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        gegevens = _clip_gegevens(video, monsters)
        gegevens["telemetrie_bestand"] = srt.name if srt else ""
        clips.append(gegevens)
        if srt:
            bewijs.append(f"{video.name}: telemetrie '{srt.name}'")
    gekoppeld = [c for c in clips if c["opnametijd"] or c["latitude"] is not None]
    return {
        "status": "gekoppeld" if gekoppeld else "onbekend",
        "clips": clips, "aantal": len(clips), "bewijs": bewijs,
        "reden": (f"{len(gekoppeld)} van {len(clips)} clip(s) met tijd en/of locatie "
                  "gekoppeld." if gekoppeld else
                  "Geen tijd of locatie in de naam, telemetrie of metadata gevonden."),
        "functie": "vluchtgegevens_koppelen",
    }


# ---------------------------------------------------------------------------
# 782: Beweging van de drone
# ---------------------------------------------------------------------------

def beweging_markeren(bron: str | Path, *, drempel_m_s: float = BEWEGING_DREMPEL_M_S) -> dict:
    """782 — Markeer clips met snelle dronebewegingen voor stabilisatie.

    De beweging rekenen we na uit de telemetrie: tussen opeenvolgende beeldjes geeft de
    positieverandering gedeeld door het tijdsverschil de snelheid (m/s). Loopt die boven
    de drempel, dan is er sprake van een snelle beweging en wordt de clip gemarkeerd.
    Staat er een ``speed``-veld in de telemetrie, dan melden we dat erbij. Zonder
    telemetrie is er geen beweging na te rekenen en zegt de functie dat.
    """
    videos = _video_bestanden(bron)
    if not videos:
        return {"status": "leeg", "clips": [], "bewijs": [],
                "reden": "Geen videobestanden gevonden om de beweging te beoordelen.",
                "functie": "beweging_markeren"}
    alle_srt = _telemetrie_bestanden(bron)
    clips: list[dict] = []
    bewijs: list[str] = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        snelheden = _snelheden(monsters)
        max_veld = max((m["speed"] for m in monsters if "speed" in m), default=None)
        snelheid_max = max(snelheden) if snelheden else max_veld
        if snelheid_max is None:
            clips.append({"naam": video.name, "snelheid_max_m_s": None, "markeer": False,
                          "reden": "Geen telemetrie of snelheid om te beoordelen."})
            continue
        markeer = snelheid_max >= drempel_m_s
        clips.append({"naam": video.name, "snelheid_max_m_s": round(snelheid_max, 3),
                      "markeer": markeer,
                      "reden": ("Snelle beweging: boven de drempel." if markeer else
                                "Beweging binnen de drempel.")})
        if markeer:
            bewijs.append(f"{video.name}: {snelheid_max:.2f} m/s ≥ {drempel_m_s} m/s")
    gemarkeerd = [c for c in clips if c["markeer"]]
    met_meting = [c for c in clips if c["snelheid_max_m_s"] is not None]
    return {
        "status": "gemarkeerd" if gemarkeerd else ("geen" if met_meting else "onbekend"),
        "clips": clips, "gemarkeerd": [c["naam"] for c in gemarkeerd], "bewijs": bewijs,
        "drempel_m_s": drempel_m_s,
        "reden": (f"{len(gemarkeerd)} clip(s) voor stabilisatie gemarkeerd."
                  if gemarkeerd else ("Beweging binnen de drempel bij alle clips."
                                      if met_meting else
                                      "Geen telemetrie met snelheid; beweging niet nagerekend.")),
        "functie": "beweging_markeren",
    }


# ---------------------------------------------------------------------------
# 783: Vluchtlogboek bewaren
# ---------------------------------------------------------------------------

def vluchtlogboek_bewaren(bron: str | Path, *, opslaan_pad: str | Path | None = None) -> dict:
    """783 — Bewaar het logboek van elke vlucht naast de opnames.

    Uit de telemetrie stellen we per clip een logboekregel samen: begintijd, duur,
    hoogste hoogte ten opzichte van het startpunt en de hoogste snelheid. Gaat het om de
    vlucht als geheel, dan is de begintijd het vroegste tijdstip en de duur het verschil
    tot het laatste beeldje. Met een ``opslaan_pad`` wordt het logboek als CSV
    weggeschreven; zonder pad wordt het alleen teruggegeven.
    """
    videos = _video_bestanden(bron)
    if not videos:
        return {"status": "leeg", "regels": [],
                "reden": "Geen videobestanden gevonden voor een vluchtlogboek.",
                "functie": "vluchtlogboek_bewaren"}
    alle_srt = _telemetrie_bestanden(bron)
    regels: list[dict] = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        tijden = [m["tijd"] for m in monsters if "tijd" in m]
        hoogtes = [m["rel_alt"] for m in monsters if "rel_alt" in m]
        snelheden = _snelheden(monsters)
        duur = None
        if len(tijden) >= 2:
            duur = round((max(tijden) - min(tijden)).total_seconds(), 1)
        regel = {
            "bestand": video.name,
            "telemetrie": srt.name if srt else "",
            "begintijd": min(tijden).isoformat(sep=" ") if tijden else "",
            "duur_s": duur,
            "hoogte_max_m": round(max(hoogtes), 2) if hoogtes else None,
            "snelheid_max_m_s": round(max(snelheden), 2) if snelheden else None,
        }
        regels.append(regel)
    if opslaan_pad:
        pad = Path(opslaan_pad)
        pad.parent.mkdir(parents=True, exist_ok=True)
        with pad.open("w", encoding="utf-8", newline="") as bestand:
            schrijver = csv.writer(bestand)
            schrijver.writerow(["bestand", "telemetrie", "begintijd", "duur_s",
                                "hoogte_max_m", "snelheid_max_m_s"])
            for regel in regels:
                schrijver.writerow([_esc_csv_waarde(regel[k]) for k in
                                    ("bestand", "telemetrie", "begintijd", "duur_s",
                                     "hoogte_max_m", "snelheid_max_m_s")])
    met_gegevens = [r for r in regels if r["begintijd"]]
    return {
        "status": "bewaard" if opslaan_pad else ("samengesteld" if met_gegevens else "onbekend"),
        "regels": regels, "aantal": len(regels),
        "pad": str(opslaan_pad) if opslaan_pad else "",
        "reden": (("Vluchtlogboek weggeschreven naar het opgegeven pad."
                   if opslaan_pad else "Vluchtlogboek samengesteld uit de telemetrie.")
                  if met_gegevens else
                  "Geen telemetrie met tijdstip gevonden; het logboek is leeg."),
        "functie": "vluchtlogboek_bewaren",
    }


# ---------------------------------------------------------------------------
# 784: Meerdere batterijen
# ---------------------------------------------------------------------------

def per_batterij_scheiden(bron: str | Path, *, gat_minuten: float = 3.0) -> dict:
    """784 — Scheid de opnames per batterijvlucht voor het overzicht.

    De batterijstand zelf staat niet in het beeld of de telemetrie. Wat je wél ziet is
    dat een drone tussen twee batterijvluchten landt en de opname stopt: er zit dan een
    gat in de tijd tussen opeenvolgende clips. Wanneer het gat groter is dan de drempel,
    begint er een nieuwe groep. De drempel is een werkkeuze, geen gegeven uit een
    document, en de groepen krijgen een eenvoudig volgnummer.
    """
    videos = _video_bestanden(bron)
    if not videos:
        return {"status": "leeg", "groepen": [],
                "reden": "Geen videobestanden gevonden om per batterijvlucht te scheiden.",
                "functie": "per_batterij_scheiden"}
    alle_srt = _telemetrie_bestanden(bron)
    items: list[dict] = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        gegevens = _clip_gegevens(video, monsters)
        moment = _stempel_uit_naam(video.name)
        if moment is None and monsters:
            moment = next((m["tijd"] for m in monsters if "tijd" in m), None)
        items.append({"naam": video.name, "moment": moment,
                      "opnametijd": gegevens["opnametijd"]})
    met_tijd = [i for i in items if i["moment"] is not None]
    zonder_tijd = [i["naam"] for i in items if i["moment"] is None]
    met_tijd.sort(key=lambda i: i["moment"])
    groepen: list[dict] = []
    vorige = None
    for item in met_tijd:
        if vorige is None or (item["moment"] - vorige).total_seconds() > gat_minuten * 60:
            groepen.append({"vlucht": len(groepen) + 1, "clips": [], "van": None, "tot": None})
        groep = groepen[-1]
        groep["clips"].append(item["naam"])
        groep["van"] = groep["van"] or item["opnametijd"]
        groep["tot"] = item["opnametijd"]
        vorige = item["moment"]
    return {
        "status": "gescheiden" if len(groepen) > 1 else ("een" if groepen else "onbekend"),
        "groepen": groepen, "aantal_groepen": len(groepen),
        "zonder_tijdstip": zonder_tijd, "gat_minuten": gat_minuten,
        "reden": (f"{len(groepen)} groep(en) gescheiden op gaten groter dan "
                  f"{gat_minuten} minuten in de opnametijd."
                  if groepen else
                  "Geen opnametijd gevonden om vluchten te scheiden."),
        "functie": "per_batterij_scheiden",
    }


# ---------------------------------------------------------------------------
# 785: Beelden van hoogte
# ---------------------------------------------------------------------------

def per_hoogte_groeperen(bron: str | Path, *, stap_m: float = 10.0) -> dict:
    """785 — Houd beelden van verschillende hoogtes apart.

    Uit de telemetrie halen we per clip de hoogte ten opzichte van het startpunt
    (``rel_alt``) en delen die in hoogteklassen van ``stap_m`` meter (naar beneden
    afgerond op een veelvoud). Zo komen beelden van bijvoorbeeld 50 m en 120 m in
    verschillende groepen. Is de hoogte er niet, dan meldt de functie dat per clip.
    """
    videos = _video_bestanden(bron)
    if not videos:
        return {"status": "leeg", "klassen": [],
                "reden": "Geen videobestanden gevonden om op hoogte te groeperen.",
                "functie": "per_hoogte_groeperen"}
    alle_srt = _telemetrie_bestanden(bron)
    klassen: dict[int, list[str]] = {}
    zonder = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        hoogtes = [m["rel_alt"] for m in monsters if "rel_alt" in m]
        mediaan = _mediaan(hoogtes)
        if mediaan is None:
            zonder.append(video.name)
            continue
        ondergrens = int(mediaan // stap_m * stap_m)
        klassen.setdefault(ondergrens, []).append(video.name)
    uit_klassen = [{"van_m": k, "tot_m": round(k + stap_m, 2), "clips": sorted(v)}
                   for k, v in sorted(klassen.items())]
    return {
        "status": "gegroepeerd" if uit_klassen else "onbekend",
        "klassen": uit_klassen, "aantal_klassen": len(uit_klassen),
        "zonder_hoogte": zonder, "stap_m": stap_m,
        "reden": (f"{len(uit_klassen)} hoogteklasse(n) gevormd uit de telemetrie."
                  if uit_klassen else
                  "Geen hoogte (rel_alt) in de telemetrie gevonden om te groeperen."),
        "functie": "per_hoogte_groeperen",
    }


# ---------------------------------------------------------------------------
# 786: Lensvervorming drone
# ---------------------------------------------------------------------------

def lensvervorming_voorbereiden(bron: str | Path, *, profiel: dict | None = None) -> dict:
    """786 — Bereid de groothoekcorrectie van het drone-objectief voor.

    Wat je aan het materiaal kunt zien is de gebruikte brandpuntsafstand
    (``focal_len`` in de telemetrie). De vervormingscoëfficiënten zelf (radiale en
    tangentiële kromming) staan echter niet in het beeld of de telemetrie; die horen bij
    een kalibratieprofiel dat de gebruiker of de fabriek aanlevert. Levert de gebruiker
    een ``profiel`` met de coëfficiënten, dan geven we het correctierecept met dat
    profiel. Zonder profiel melden we eerlijk dat de correctie nog niet nagerekend is en
    dat het profiel ontbreekt.
    """
    videos = _video_bestanden(bron)
    alle_srt = _telemetrie_bestanden(bron)
    brandpunten: list[float] = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        brandpunten.extend(m["focal_len"] for m in monsters if "focal_len" in m)
    if profiel and profiel.get("coefficienten"):
        stappen = [
            "Lees de brandpuntsafstand uit de telemetrie en kies het bijbehorende profiel.",
            f"Pas de vervormingscoëfficiënten {profiel['coefficienten']} toe in de montage.",
            "Laat het originele bestand staan; de correctie is een afgeleide.",
        ]
        return {"status": "recept", "brandpuntsafstand_mm": brandpunten or None,
                "profiel": profiel.get("naam", ""), "stappen": stappen,
                "reden": "Correctierecept met het aangeleverde vervormingsprofiel.",
                "functie": "lensvervorming_voorbereiden"}
    return {"status": "onbekend", "brandpuntsafstand_mm": brandpunten or None,
            "profiel": "",
            "reden": ("De gebruikte brandpuntsafstand is wel uit de telemetrie te lezen, "
                      "maar de vervormingscoëfficiënten staan niet op de kaart; lever een "
                      "kalibratieprofiel aan om de correctie na te rekenen."),
            "functie": "lensvervorming_voorbereiden"}


# ---------------------------------------------------------------------------
# 787: Kleurcorrectie lucht
# ---------------------------------------------------------------------------

def kleurcorrectie_lucht(clips: list[dict] | str | Path, *,
                         stijl: str = "neutraal") -> dict:
    """787 — Geef luchtbeelden een eigen kleurbehandeling.

    Luchtbeelden worden vaak wat koel en egaal; een eigen kleurbehandeling maakt ze
    helder en laat ze bij het grondbeeld passen. Dit is een *recept*: we noemen de
    stappen en de gekozen stijl en vullen geen codecwaarden of bitsnelheden in (die
    kiezen het montageprogramma en de clip zelf). Gaat het om een kaartmap, dan melden we
    welke clips in dit recept meegaan.
    """
    if isinstance(clips, (str, Path)):
        videos = _video_bestanden(clips)
        namen = [v.name for v in videos]
    else:
        namen = [str(c.get("naam") or c.get("bestand") or "") for c in clips]
        namen = [n for n in namen if n]
    stappen = [
        "Zet de witbalans van elk luchtbeeld gelijk met het bijbehorende grondbeeld.",
        f"Pas een {stijl}e kleurbehandeling toe; houd de hemel en het groen natuurlijk.",
        "Controleer de overgang naar het grondbeeld op kleursprong.",
    ]
    return {
        "status": "recept" if namen else "leeg",
        "clips": sorted(namen), "stijl": stijl, "stappen": stappen,
        "reden": (f"Kleurbehandelingsrecept voor {len(namen)} luchtbeeld(en); een vast "
                  "recept zonder ingevulde codecwaarden." if namen else
                  "Geen luchtbeelden gevonden om een kleurbehandeling op toe te passen."),
        "functie": "kleurcorrectie_lucht",
    }


# ---------------------------------------------------------------------------
# 788: Vluchtgebieden noteren
# ---------------------------------------------------------------------------

def vluchtgebied_noteren(bron: str | Path) -> dict:
    """788 — Leg het vlieggebied vast voor latere verantwoording.

    Uit de telemetrie halen we alle GPS-punten van een clip en bepalen daaruit het
    gebied: de kleinste en grootste breedte en lengte (de omsluitende rechthoek) en het
    zwaartepunt (het gemiddelde). Zo is narekendbaar waar gevlogen is. Zijn er geen
    GPS-punten, dan meldt de functie dat het gebied niet vast te leggen is.
    """
    videos = _video_bestanden(bron)
    if not videos:
        return {"status": "onbekend", "gebied": None,
                "reden": "Geen videobestanden of telemetrie gevonden om het gebied te bepalen.",
                "functie": "vluchtgebied_noteren"}
    alle_srt = _telemetrie_bestanden(bron)
    punten: list[tuple[float, float]] = []
    bewijs: list[str] = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        eigen = [(m["latitude"], m["longitude"]) for m in monsters
                 if "latitude" in m and "longitude" in m]
        if eigen:
            punten.extend(eigen)
            bewijs.append(f"{video.name}: {len(eigen)} GPS-punt(en) uit "
                          f"'{srt.name if srt else ''}'")
    if not punten:
        return {"status": "onbekend", "gebied": None, "bewijs": [],
                "reden": "Geen GPS-punten (latitude/longitude) in de telemetrie gevonden.",
                "functie": "vluchtgebied_noteren"}
    breedtes = [p[0] for p in punten]
    lengtes = [p[1] for p in punten]
    gebied = {
        "zuid": round(min(breedtes), 6), "noord": round(max(breedtes), 6),
        "west": round(min(lengtes), 6), "oost": round(max(lengtes), 6),
        "zwaartepunt": [round(sum(breedtes) / len(breedtes), 6),
                        round(sum(lengtes) / len(lengtes), 6)],
        "aantal_punten": len(punten),
    }
    return {
        "status": "vastgelegd", "gebied": gebied, "bewijs": bewijs,
        "reden": (f"Vlieggebied bepaald uit {len(punten)} GPS-punt(en); de omsluitende "
                  "rechthoek en het zwaartepunt zijn nagerekend."),
        "functie": "vluchtgebied_noteren",
    }


# ---------------------------------------------------------------------------
# 789: Toestemming vastleggen
# ---------------------------------------------------------------------------

def toestemming_vastleggen(gegevens: dict | None = None, *,
                           opslaan_pad: str | Path | None = None) -> dict:
    """789 — Koppel vergunningen en toestemmingen aan het project.

    De vergunningen en toestemmingen voor het vliegen staan niet op de kaart of in de
    telemetrie; ze zijn een administratief gegeven dat de gebruiker aanlevert (nummers,
    geldigheidsdata, het gebied waarvoor ze gelden). Met een ``opslaan_pad`` wordt het
    vastgelegd, anders alleen teruggegeven. Levert de gebruiker niets aan, dan meldt de
    functie dat er geen toestemmingen bekend zijn — er wordt niets aangenomen of gegokt.
    """
    if gegevens:
        vergunningen = gegevens.get("vergunningen") or gegevens.get("toestemmingen") or []
        if opslaan_pad:
            pad = Path(opslaan_pad)
            pad.parent.mkdir(parents=True, exist_ok=True)
            pad.write_text(json.dumps(gegevens, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"status": "vastgelegd", "vergunningen": vergunningen,
                "project": gegevens.get("project", ""),
                "pad": str(opslaan_pad) if opslaan_pad else "",
                "reden": (f"{len(vergunningen)} toestemming(en) door de gebruiker "
                          "aangeleverd en vastgelegd." if vergunningen else
                          "Gegevens aangeleverd maar zonder vergunningen."),
                "functie": "toestemming_vastleggen"}
    return {"status": "onbekend", "vergunningen": [], "project": "", "pad": "",
            "reden": ("Geen vergunningen of toestemmingen aangeleverd; die staan niet op de "
                      "kaart en moeten door de gebruiker worden aangeleverd."),
            "functie": "toestemming_vastleggen"}


# ---------------------------------------------------------------------------
# 790: Snel hoogtepunt
# ---------------------------------------------------------------------------

def snel_hoogtepunt(bron: str | Path, *, doel_seconden: float = 15.0) -> dict:
    """790 — Zet direct na inname een kort luchtbeeld klaar voor de aankondiging.

    We kiezen uit de korte clips de clip die het dichtst bij de gewenste lengte
    (``doel_seconden``) zit. De lengte rekenen we na uit de telemetrie (het verschil
    tussen het eerste en het laatste tijdstip) of uit de bestandsduur die de gebruiker
    aanlevert. Zonder telemetrie of duur is er geen lengte en meldt de functie dat de
    keuze niet te maken is.
    """
    videos = _video_bestanden(bron)
    if not videos:
        return {"status": "onbekend", "keuze": "",
                "reden": "Geen videobestanden gevonden voor een hoogtepunt.",
                "functie": "snel_hoogtepunt"}
    alle_srt = _telemetrie_bestanden(bron)
    kandidaten: list[dict] = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        tijden = [m["tijd"] for m in monsters if "tijd" in m]
        if len(tijden) >= 2:
            duur = (max(tijden) - min(tijden)).total_seconds()
            kandidaten.append({"naam": video.name, "duur_s": round(duur, 1)})
    if not kandidaten:
        return {"status": "onbekend", "keuze": "",
                "reden": ("Geen telemetrie met tijdstip gevonden; de lengte van de clips "
                          "is niet na te rekenen."),
                "functie": "snel_hoogtepunt"}
    keuze = min(kandidaten, key=lambda k: abs(k["duur_s"] - doel_seconden))
    return {
        "status": "gekozen", "keuze": keuze["naam"], "duur_s": keuze["duur_s"],
        "doel_seconden": doel_seconden, "kandidaten": sorted(kandidaten, key=lambda k: k["naam"]),
        "reden": (f"'{keuze['naam']}' ({keuze['duur_s']} s) zit het dichtst bij de "
                  f"gewenste {doel_seconden} s."),
        "functie": "snel_hoogtepunt",
    }


# ---------------------------------------------------------------------------
# 791: Stabiele overgangen
# ---------------------------------------------------------------------------

def stabiele_overgangen(clips: list[dict] | str | Path, *,
                        overgang_seconden: float = 1.0) -> dict:
    """791 — Bereid vloeiende overgangen van luchtbeeld naar grondbeeld voor.

    Een overgang loopt het vloeiendst tussen het begin en het eind van een clip, waar de
    beweging het rustigst is. Deze functie markeert per clip een overgangsvenster van
    ``overgang_seconden`` aan weerszijden (begin en eind) waarbinnen de overgang past.
    Heeft de clip een ``duur_s``, dan rekenen we het venster uit; zonder duur melden we
    alleen dat het venster aan begin en eind hoort te liggen.
    """
    if isinstance(clips, (str, Path)):
        videos = _video_bestanden(clips)
        items = [{"naam": v.name} for v in videos]
    else:
        items = clips
    if not items:
        return {"status": "leeg", "overgangen": [],
                "reden": "Geen luchtbeelden om overgangen voor te bereiden.",
                "functie": "stabiele_overgangen"}
    overgangen: list[dict] = []
    for item in items:
        naam = str(item.get("naam") or item.get("bestand") or "")
        duur = item.get("duur_s")
        if isinstance(duur, (int, float)) and duur > 2 * overgang_seconden:
            overgangen.append({"naam": naam,
                               "begin_venster": [0.0, round(overgang_seconden, 2)],
                               "eind_venster": [round(duur - overgang_seconden, 2),
                                                round(duur, 2)]})
        else:
            overgangen.append({"naam": naam, "begin_venster": None, "eind_venster": None,
                               "reden": "Geen bruikbare duur; overgang aan begin en eind."})
    return {
        "status": "voorbereid", "overgangen": overgangen, "overgang_seconden": overgang_seconden,
        "reden": (f"Overgangsvensters bepaald voor {len(overgangen)} clip(s) met een "
                  "bekende duur; de rest aan begin en eind."),
        "functie": "stabiele_overgangen",
    }


# ---------------------------------------------------------------------------
# 792: Beeldstabilisatie vooraf
# ---------------------------------------------------------------------------

def stabilisatie_markeren(bron: str | Path, *, uit_hand: bool = False,
                          drempel_m_s: float = BEWEGING_DREMPEL_M_S) -> dict:
    """792 — Markeer beelden uit de hand of met zijwind voor stabilisatie.

    Beelden uit de hand of met zijwind hebben onregelmatige beweging. We markeren een
    clip wanneer de gebruiker hem als 'uit de hand' aanmerkt (``uit_hand=True``) of
    wanneer de uit de telemetrie nagerekende snelheid boven de drempel komt. De reden per
    clip wordt erbij gemeld, zodat zichtbaar is waarom er gestabiliseerd moet worden.
    """
    videos = _video_bestanden(bron)
    if not videos:
        return {"status": "leeg", "clips": [],
                "reden": "Geen videobestanden gevonden om op stabilisatie te beoordelen.",
                "functie": "stabilisatie_markeren"}
    alle_srt = _telemetrie_bestanden(bron)
    clips: list[dict] = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        snelheden = _snelheden(monsters)
        snelheid_max = max(snelheden) if snelheden else None
        redenen: list[str] = []
        if uit_hand:
            redenen.append("door de gebruiker als 'uit de hand' aangemerkt")
        if snelheid_max is not None and snelheid_max >= drempel_m_s:
            redenen.append(f"snelle beweging ({snelheid_max:.2f} m/s)")
        clips.append({"naam": video.name, "markeer": bool(redenen),
                      "snelheid_max_m_s": round(snelheid_max, 3) if snelheid_max else None,
                      "redenen": redenen})
    gemarkeerd = [c for c in clips if c["markeer"]]
    return {
        "status": "gemarkeerd" if gemarkeerd else "geen",
        "clips": clips, "gemarkeerd": [c["naam"] for c in gemarkeerd],
        "uit_hand": uit_hand,
        "reden": (f"{len(gemarkeerd)} clip(s) voor stabilisatie gemarkeerd."
                  if gemarkeerd else
                  "Geen clip uit de hand en geen beweging boven de drempel."),
        "functie": "stabilisatie_markeren",
    }


# ---------------------------------------------------------------------------
# 793: Hoogte uit bestanden lezen
# ---------------------------------------------------------------------------

def hoogte_snelheid_lezen(bron: str | Path) -> dict:
    """793 — Lees de hoogte en de snelheid van de drone uit de bestanden.

    Beide komen uit de telemetrie naast het beeld. De hoogte staat er direct in: de
    hoogte ten opzichte van het startpunt (``rel_alt``) en de absolute hoogte boven
    zeeniveau (``abs_alt``); we geven het hoogste en het gemiddelde. De snelheid rekenen
    we na uit de opeenvolgende GPS-punten (afstand gedeeld door tijd), of nemen het
    ``speed``-veld als de telemetrie dat heeft. Zonder telemetrie meldt de functie dat er
    niets te lezen is.
    """
    videos = _video_bestanden(bron)
    if not videos:
        return {"status": "onbekend", "clips": [],
                "reden": "Geen videobestanden gevonden; er is geen hoogte of snelheid te lezen.",
                "functie": "hoogte_snelheid_lezen"}
    alle_srt = _telemetrie_bestanden(bron)
    clips: list[dict] = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        rel = [m["rel_alt"] for m in monsters if "rel_alt" in m]
        abs_ = [m["abs_alt"] for m in monsters if "abs_alt" in m]
        snelheden = _snelheden(monsters)
        veld_snelheid = [m["speed"] for m in monsters if "speed" in m]
        snelheid_max = max(snelheden) if snelheden else (max(veld_snelheid) if veld_snelheid else None)
        clips.append({
            "naam": video.name,
            "telemetrie": srt.name if srt else "",
            "hoogte_rel_max_m": round(max(rel), 2) if rel else None,
            "hoogte_rel_gem_m": round(sum(rel) / len(rel), 2) if rel else None,
            "hoogte_abs_max_m": round(max(abs_), 2) if abs_ else None,
            "snelheid_max_m_s": round(snelheid_max, 2) if snelheid_max is not None else None,
            "snelheid_bron": ("nagerekend uit GPS" if snelheden else
                              ("veld 'speed'" if veld_snelheid else "")),
        })
    met_meting = [c for c in clips if c["hoogte_rel_max_m"] is not None
                  or c["snelheid_max_m_s"] is not None]
    return {
        "status": "gelezen" if met_meting else "onbekend",
        "clips": clips, "aantal": len(clips),
        "reden": (f"Hoogte en/of snelheid gelezen voor {len(met_meting)} clip(s)."
                  if met_meting else
                  "Geen telemetrie met hoogte of positie gevonden om te lezen."),
        "functie": "hoogte_snelheid_lezen",
    }


# ---------------------------------------------------------------------------
# 794: Resolutie bewaken
# ---------------------------------------------------------------------------

def resolutie_bewaken(bron: str | Path, *, doel_breedte: int | None = None,
                      doel_hoogte: int | None = None) -> dict:
    """794 — Bewaak de resolutie van luchtbeelden voor het montagedoel.

    De resolutie van het videospoor lezen we uit de monsterbeschrijving in het
    videobestand (de breedte en hoogte in de ``VisualSampleEntry``). Is er een
    doelresolutie opgegeven, dan vergelijken we en melden we of het beeld groot genoeg
    is. Staat de monsterbeschrijving niet in het gelezen deel van het bestand, dan melden
    we dat de resolutie niet te bepalen is in plaats van er een getal voor in te vullen.
    """
    videos = _video_bestanden(bron)
    if not videos:
        return {"status": "onbekend", "clips": [],
                "reden": "Geen videobestanden gevonden om de resolutie te bewaken.",
                "functie": "resolutie_bewaken"}
    clips: list[dict] = []
    for video in videos:
        resolutie = _video_resolutie(video)
        if not resolutie:
            clips.append({"naam": video.name, "breedte": None, "hoogte": None,
                          "fourcc": "", "voldoet": None,
                          "reden": "Resolutie niet in het gelezen deel van het bestand gevonden."})
            continue
        voldoet = None
        if doel_breedte or doel_hoogte:
            voldoet = ((doel_breedte is None or resolutie["breedte"] >= doel_breedte)
                       and (doel_hoogte is None or resolutie["hoogte"] >= doel_hoogte))
        clips.append({"naam": video.name, "breedte": resolutie["breedte"],
                      "hoogte": resolutie["hoogte"], "fourcc": resolutie["fourcc"],
                      "voldoet": voldoet,
                      "reden": "gelezen uit de monsterbeschrijving"})
    gelezen = [c for c in clips if c["breedte"] is not None]
    tekort = [c for c in gelezen if c["voldoet"] is False]
    return {
        "status": "gemeten" if gelezen else "onbekend",
        "clips": clips, "doel": {"breedte": doel_breedte, "hoogte": doel_hoogte},
        "tekort": [c["naam"] for c in tekort],
        "reden": (f"Resolutie gemeten voor {len(gelezen)} clip(s)"
                  + (f"; {len(tekort)} onder het doel." if tekort else ".") if gelezen else
                  "Resolutie niet in het gelezen deel van de bestanden gevonden."),
        "functie": "resolutie_bewaken",
    }


# ---------------------------------------------------------------------------
# 795: Drone lensgegevens
# ---------------------------------------------------------------------------

def lensgegevens(bron: str | Path) -> dict:
    """795 — Lees de gebruikte objectieven van de drone uit de bestanden.

    De brandpuntsafstand staat in de telemetrie naast het beeld (``focal_len``, in
    millimeter) en soms ook in de containermetadata. We lezen per clip de gebruikte
    brandpuntsafstand(en) en melden ze met de bron erbij. Andere lensgegevens zoals het
    diafragma en de iso staan er dikwijls ook in; die nemen we mee waar ze er zijn.
    Ontbreekt de telemetrie, dan meldt de functie dat er geen lensgegevens te lezen zijn.
    """
    videos = _video_bestanden(bron)
    if not videos:
        return {"status": "onbekend", "clips": [],
                "reden": "Geen videobestanden gevonden om lensgegevens te lezen.",
                "functie": "lensgegevens"}
    alle_srt = _telemetrie_bestanden(bron)
    clips: list[dict] = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        brandpunten = sorted({m["focal_len"] for m in monsters if "focal_len" in m})
        iso = sorted({m["iso"] for m in monsters if "iso" in m})
        fnum = sorted({m["fnum"] for m in monsters if "fnum" in m})
        clips.append({"naam": video.name, "telemetrie": srt.name if srt else "",
                      "brandpuntsafstand_mm": brandpunten or None,
                      "iso": iso or None, "fnum": fnum or None,
                      "reden": ("uit de telemetrie gelezen" if brandpunten else
                                "geen brandpuntsafstand in de telemetrie gevonden")})
    met_gegevens = [c for c in clips if c["brandpuntsafstand_mm"]]
    return {
        "status": "gelezen" if met_gegevens else "onbekend",
        "clips": clips, "aantal": len(clips),
        "reden": (f"Lensgegevens gelezen voor {len(met_gegevens)} clip(s)."
                  if met_gegevens else
                  "Geen brandpuntsafstand in de telemetrie gevonden; de objectiefgegevens "
                  "zijn niet uit de bestanden te lezen."),
        "functie": "lensgegevens",
    }


# ---------------------------------------------------------------------------
# 796: Windinvloed markeren
# ---------------------------------------------------------------------------

def windinvloed_markeren(bron: str | Path, *, wind_m_s: float | None = None,
                         drempel_m_s: float = WIND_DREMPEL_M_S) -> dict:
    """796 — Markeer clips met sterke windinvloed voor hercontrole.

    De windsterkte zelf staat *niet* in de telemetrie (zie NOG_NA_TE_GAAN): de drone
    meet de wind niet. Levert de gebruiker de wind aan (``wind_m_s``), dan markeren we
    de clips wanneer die boven de drempel komt. Zonder aangeleverde wind leiden we de
    invloed af uit de onregelmatigheid van de beweging (de spreiding van de nagerekende
    snelheden): veel schommeling wijst op corrigeren tegen de wind. Dat is een
    *afgeleide*, geen gemeten wind, en dat zeggen we er met zoveel woorden bij.
    """
    videos = _video_bestanden(bron)
    if not videos:
        return {"status": "leeg", "clips": [],
                "reden": "Geen videobestanden gevonden om windinvloed te beoordelen.",
                "functie": "windinvloed_markeren"}
    alle_srt = _telemetrie_bestanden(bron)
    clips: list[dict] = []
    for video in videos:
        srt = _telemetrie_voor(video, alle_srt)
        monsters = _lees_srt(srt) if srt else []
        snelheden = _snelheden(monsters)
        if wind_m_s is not None:
            markeer = wind_m_s >= drempel_m_s
            clips.append({"naam": video.name, "markeer": markeer,
                          "wind_m_s": wind_m_s, "bron": "aangeleverd",
                          "spreiding_m_s": None,
                          "reden": ("Aangeleverde wind boven de drempel." if markeer else
                                    "Aangeleverde wind binnen de drempel.")})
            continue
        if not snelheden:
            clips.append({"naam": video.name, "markeer": False, "wind_m_s": None,
                          "bron": "", "spreiding_m_s": None,
                          "reden": "Geen telemetrie met beweging; niets af te leiden."})
            continue
        gemiddelde = sum(snelheden) / len(snelheden)
        variantie = sum((s - gemiddelde) ** 2 for s in snelheden) / len(snelheden)
        spreiding = math.sqrt(variantie)
        markeer = spreiding >= drempel_m_s
        clips.append({"naam": video.name, "markeer": markeer, "wind_m_s": None,
                      "bron": "afgeleid uit beweging (geen meting)",
                      "spreiding_m_s": round(spreiding, 3),
                      "reden": ("Onregelmatige beweging; mogelijk windinvloed, hercontroleer."
                                if markeer else "Beweging regelmatig; geen aanwijzing voor wind.")})
    gemarkeerd = [c for c in clips if c["markeer"]]
    return {
        "status": "gemarkeerd" if gemarkeerd else "geen",
        "clips": clips, "gemarkeerd": [c["naam"] for c in gemarkeerd],
        "wind_aangeleverd": wind_m_s is not None, "drempel_m_s": drempel_m_s,
        "reden": (f"{len(gemarkeerd)} clip(s) gemarkeerd voor hercontrole."
                  + ("" if wind_m_s is not None else
                     " De wind zelf staat niet in de telemetrie; de markering is een "
                     "afgeleide van de beweging.")
                  if gemarkeerd else
                  "Geen aanwijzing voor sterke windinvloed."),
        "functie": "windinvloed_markeren",
    }


# ---------------------------------------------------------------------------
# 797: Drone uitleesprofiel
# ---------------------------------------------------------------------------

def uitleesprofiel(model: str) -> dict:
    """797 — Geef het vaste uitleesprofiel van een dronemodel.

    Bij de bekende Drone-modelreeksen hoort een vaste volgorde en bestandsvorm bij het
    innemen (het videobestand, de telemetrie, de miniatuur en de proxy). We zoeken het
    model op in de vaste tabel en geven de bestandsvormen en het advies. Wat we *niet*
    weten is welke modelcode op de kaart bij welke verkoopnaam hoort; leveren we een
    onbekend model, dan geven we veilig advies in plaats van te gokken.
    """
    gezocht = (model or "").strip().casefold()
    for profiel in UITLEESPROFIELEN:
        if profiel["model"].casefold() == gezocht:
            return {"status": "gevonden", "model": profiel["model"],
                    "bestandsvormen": list(profiel["bestandsvormen"]),
                    "advies": list(profiel["advies"]),
                    "reden": "Vast uitleesprofiel van dit model uit de tabel.",
                    "functie": "uitleesprofiel"}
    return {"status": "onbekend", "model": model,
            "bestandsvormen": list(VIDEO_EXTENSIES) + list(TELEMETRIE_EXTENSIES),
            "advies": ("Neem de hele kaart in één keer mee.",
                       "Houd elk videobestand bij zijn telemetrie van dezelfde bestandsstam."),
            "reden": ("Model niet in de vaste tabel; neem veilig de hele kaart mee. De "
                      "modelcode op de kaart is niet aan een verkoopnaam te koppelen."),
            "functie": "uitleesprofiel"}


# ---------------------------------------------------------------------------
# 798: Luchtbeelden naar montage
# ---------------------------------------------------------------------------

def naar_montage(bestanden: list[str] | str | Path, *, doel_pad: str | Path | None = None) -> dict:
    """798 — Laad de luchtbeelden direct in het montageprogramma van de klant in.

    We schrijven een aanhaaklijst (CSV) met de videobestanden, hun pad en de bijbehorende
    telemetrie, zodat het montageprogramma de clips direct kan inladen. De lijst wordt
    naar ``doel_pad`` geschreven. Zonder bestanden is de lijst leeg en meldt de functie
    dat er niets in te laden is; er wordt geen pad of bestand verzonnen.
    """
    if isinstance(bestanden, (str, Path)):
        paden = [str(p) for p in _video_bestanden(bestanden)]
    else:
        paden = [str(b) for b in bestanden]
    paden = sorted(p for p in paden if p)
    if not paden:
        return {"status": "leeg", "aantal": 0, "bestanden": [], "pad": "",
                "reden": "Geen luchtbeelden om in te laden; de lijst is leeg.",
                "functie": "naar_montage"}
    if doel_pad:
        pad = Path(doel_pad)
        pad.parent.mkdir(parents=True, exist_ok=True)
        with pad.open("w", encoding="utf-8", newline="") as bestand:
            schrijver = csv.writer(bestand)
            schrijver.writerow(["bestand", "pad", "telemetrie"])
            for tekst in paden:
                schrijver.writerow([Path(tekst).name, tekst, ""])
    return {
        "status": "geschreven" if doel_pad else "samengesteld",
        "aantal": len(paden), "bestanden": [Path(p).name for p in paden],
        "pad": str(doel_pad) if doel_pad else "",
        "reden": (f"Aanhaaklijst met {len(paden)} luchtbeeld(en) "
                  + ("weggeschreven." if doel_pad else "samengesteld.")),
        "functie": "naar_montage",
    }


# ---------------------------------------------------------------------------
# 799: Luchtarchief
# ---------------------------------------------------------------------------

def archiefprofiel(project: str, *, opname_datum: str,
                   bewaartermijn_jaren: int = ARCHIEF_BEWAARTERMIJN_JAREN) -> dict:
    """799 — Geef de luchtbeelden een vast archiefprofiel met bewaartermijn.

    Het archiefprofiel legt vast tot wanneer de luchtbeelden bewaard moeten blijven. We
    rekenen de bewaardatum uit door de bewaartermijn in jaren bij de opnamedatum op te
    tellen (``opname_datum`` in de vorm ``JJJJ-MM-DD``), met de schrikkeljaarafhandeling.
    Een onbegrijpelijke datum geeft een duidelijke fout in plaats van een stil verkeerd
    antwoord.
    """
    try:
        datum = datetime.strptime(opname_datum, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise DroneFout(f"Opnamedatum '{opname_datum}' is geen geldige JJJJ-MM-DD-datum.")
    bewaren_tot = _plus_jaren(datum, int(bewaartermijn_jaren))
    return {
        "status": "vastgesteld", "project": project, "opname_datum": datum.isoformat(),
        "bewaartermijn_jaren": int(bewaartermijn_jaren), "bewaren_tot": bewaren_tot.isoformat(),
        "profiel": {"soort": "luchtbeeld", "bewaartermijn_jaren": int(bewaartermijn_jaren)},
        "reden": (f"Archiefprofiel vastgesteld: bewaren tot {bewaren_tot.isoformat()} "
                  f"({bewaartermijn_jaren} jaar na {datum.isoformat()})."),
        "functie": "archiefprofiel",
    }


# ---------------------------------------------------------------------------
# 800: Wisselwerking met de klant
# ---------------------------------------------------------------------------

def klantafstemming(wensen: list[str], aangeleverd: list[str] | None = None) -> dict:
    """800 — Stem de gewenste luchtbeelden vooraf met de klant af.

    De klant levert vooraf een lijst met gewenste luchtbeelden (``wensen``). Deze functie
    vergelijkt die met wat is aangeleverd (``aangeleverd``) en meldt wat nog ontbreekt —
    dat is waar de klant en de opdrachtgever het nog over moeten hebben. De vergelijking
    is tekstueel en hoofdletterongevoelig; ontbreekt er niets, dan is de afstemming rond.
    """
    wensen_lijst = [str(w).strip() for w in wensen if str(w).strip()]
    aangeleverd_lijst = [str(a).strip() for a in (aangeleverd or []) if str(a).strip()]
    aangeleverd_laag = {a.casefold() for a in aangeleverd_lijst}
    ontbreekt = [w for w in wensen_lijst if w.casefold() not in aangeleverd_laag]
    return {
        "status": "rond" if wensen_lijst and not ontbreekt else ("open" if wensen_lijst else "leeg"),
        "wensen": wensen_lijst, "aangeleverd": aangeleverd_lijst, "ontbreekt": ontbreekt,
        "reden": (f"{len(ontbreekt)} van {len(wensen_lijst)} gewenste luchtbeeld(en) "
                  "ontbreken nog; stem die af met de klant." if ontbreekt else
                  ("Alle gewenste luchtbeelden zijn aangeleverd; de afstemming is rond."
                   if wensen_lijst else "Geen wensen opgegeven om af te stemmen.")),
        "functie": "klantafstemming",
    }


# ---------------------------------------------------------------------------
# De opties van dit hoofdstuk
# ---------------------------------------------------------------------------

#: (nummer, titel, functienaam). De functie is degene die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (781, "Vluchtgegevens koppelen", "vluchtgegevens_koppelen"),
    (782, "Beweging van de drone", "beweging_markeren"),
    (783, "Vluchtlogboek bewaren", "vluchtlogboek_bewaren"),
    (784, "Meerdere batterijen", "per_batterij_scheiden"),
    (785, "Beelden van hoogte", "per_hoogte_groeperen"),
    (786, "Lensvervorming drone", "lensvervorming_voorbereiden"),
    (787, "Kleurcorrectie lucht", "kleurcorrectie_lucht"),
    (788, "Vluchtgebieden noteren", "vluchtgebied_noteren"),
    (789, "Toestemming vastleggen", "toestemming_vastleggen"),
    (790, "Snel hoogtepunt", "snel_hoogtepunt"),
    (791, "Stabiele overgangen", "stabiele_overgangen"),
    (792, "Beeldstabilisatie vooraf", "stabilisatie_markeren"),
    (793, "Hoogte uit bestanden lezen", "hoogte_snelheid_lezen"),
    (794, "Resolutie bewaken", "resolutie_bewaken"),
    (795, "Drone lensgegevens", "lensgegevens"),
    (796, "Windinvloed markeren", "windinvloed_markeren"),
    (797, "Drone uitleesprofiel", "uitleesprofiel"),
    (798, "Luchtbeelden naar montage", "naar_montage"),
    (799, "Luchtarchief", "archiefprofiel"),
    (800, "Wisselwerking met de klant", "klantafstemming"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de opties en de vaste tabellen van dit hoofdstuk."""
    regels = ["Drone- en luchtopname-ecosysteem (500-boek 781-800)", "",
              f"{'NR':>3}  {'FUNCTIE':<28} TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {functie:<28} {titel}")
    regels += ["", f"Uitleesprofielen ({len(UITLEESPROFIELEN)}):"]
    for profiel in UITLEESPROFIELEN:
        regels.append(f"  {profiel['model']:<24}{', '.join(profiel['bestandsvormen'])}")
    regels += ["", f"Telemetrievelden: {', '.join(TELEMETRIE_VELDEN)}"]
    regels += ["", "Nog na te gaan (staat niet in de tabel; nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)
