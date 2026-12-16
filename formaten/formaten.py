"""Formaten op een kaart herkennen: welk beeld- of geluidsformaat staat er echt op.

De extensie zegt weinig. Een ``.mov`` kan ProRes, ProRes RAW, DNxHR, H.264 of H.265
zijn, en een ``.mxf`` kan XAVC, X-OCN, DNxHR of ARRIRAW bevatten. Deze module leest
de eerste stukken van de bestandskop — magic bytes en de fourcc's van de container —
en noemt het formaat met het bewijs erbij. Geeft de kop niets prijs, dan zegt de
module dat met zoveel woorden in plaats van te gokken.

Elke soort in ``FORMATEN`` heeft een ``bron``: de documentatie van de fabrikant of de
standaard waar de extensie, de magic bytes of de fourcc vandaan komt. Komt een
formaat niet in de lijst voor, dan blijft het onbekend; dat is beter dan een verkeerd
advies over materiaal dat je maar één keer kunt innemen.

De nummers tussen haakjes zijn de opties uit het 500-boek (21–40, de formaten).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Zoveel van elk bestand lezen we hoogstens: de fourcc van het beeldspoor staat bij
# camerabestanden vrijwel altijd in het eerste stuk van de kop. Zit hij er niet in,
# dan zeggen we dat het formaat niet vast te stellen is.
KOP_LENGTE = 262144
# Per extensiegroep zoveel bestanden bekijken; een kaart met duizenden clips hoeft
# niet helemaal doorzocht te worden.
MAX_PROBES = 40
# Extensies die een container zijn: daarin kan van alles zitten.
# Containers die op camerakaarten voorkomen. Een .avi of .mkv noemen we hier niet:
# die komen niet uit een camera die wij innemen en horen dus gewoon onbekend te blijven.
CONTAINERS = (".mov", ".mp4", ".m4v", ".mxf", ".mts", ".m2ts")


@dataclass(frozen=True)
class Formaat:
    """Eén beeld- of geluidsformaat: waaraan je het herkent en wat er dan geldt."""

    naam: str
    optie: int = 0
    extensies: tuple[str, ...] = ()
    magic: tuple[str, ...] = ()
    fourcc: tuple[str, ...] = ()
    mappen: tuple[str, ...] = ()
    bijzonderheid: str = ""
    advies: tuple[str, ...] = ()
    nooit_overslaan: tuple[str, ...] = ()
    bron: str = ""


FORMATEN: tuple[Formaat, ...] = (
    Formaat(
        naam="ARRIRAW (.ari / .arx, of MXF/ARRIRAW)",
        optie=21,
        extensies=(".ari", ".arx"),
        bijzonderheid="Ongecomprimeerde sensoruitvoer, één bestand per beeldje. Een clip is "
                      "dus niet één bestand maar duizenden; .arx is de ingepakte variant met "
                      "dezelfde kop.",
        advies=("Neem de hele clipmap mee, nooit losse beeldjes.",
                "Laat .arx-bestanden staan: die horen bij dezelfde opname als de .ari.",
                "MXF/ARRIRAW is één bestand per clip; dat mag je niet splitsen."),
        nooit_overslaan=(".ari", ".arx"),
        bron="https://arri.com/en/learn/camera-systems/pre-postproduction/file-formats-data-handling/arriraw",
    ),
    Formaat(
        naam="REDCODE RAW (.r3d)",
        optie=22,
        extensies=(".r3d",),
        bijzonderheid="De opname staat in segmenten (.r3d) met een .RMD ernaast voor de look en "
                      "de metadata.",
        advies=("Houd de segmenten van één clip bij elkaar; losse segmenten geven een korte clip.",
                "Laat de .RMD-bestanden staan; daar zit de look in."),
        nooit_overslaan=(".r3d", ".rmd"),
        bron="https://docs.red.com/955-0047/MediaOperationGuide/Content/6_Offload_Media/",
    ),
    Formaat(
        naam="Blackmagic RAW (.braw)",
        optie=23,
        extensies=(".braw",),
        bijzonderheid="Eén bestand per clip, met de metadata in het bestand zelf.",
        advies=("Neem het .braw-bestand in zijn geheel mee; het is niet op te splitsen.",
                "De bijbehorende .sidecar en .umf- bestanden horen erbij."),
        nooit_overslaan=(".braw", ".sidecar"),
        bron="https://www.blackmagicdesign.com/products/blackmagicraw",
    ),
    Formaat(
        naam="Apple ProRes 422 (HQ / 422 / LT / Proxy)",
        optie=24,
        fourcc=("apch", "apcn", "apcs", "apco"),
        bijzonderheid="Intra-frame: elk beeld staat op zichzelf, dus een gekopieerd bestand is "
                      "altijd compleet. De fourcc in de kop zegt welke variant het is.",
        advies=("Neem het .mov-bestand in zijn geheel mee; knippen in de bestandslijst is niet nodig.",
                "Zet niet om naar een ander formaat: dat kost een generatie beeldkwaliteit."),
        nooit_overslaan=(),
        bron="https://www.apple.com/final-cut-pro/docs/Apple_ProRes_White_Paper.pdf",
    ),
    Formaat(
        naam="Apple ProRes 4444 (en 4444 XQ)",
        optie=25,
        fourcc=("ap4h", "ap4x"),
        bijzonderheid="ProRes met een alfakanaal; voor titels, groenwerk en het doorgeven van "
                      "beeld met transparantie.",
        advies=("Neem het .mov-bestand in zijn geheel mee, inclusief het alfakanaal; omzetten naar "
                "422 gooit de transparantie weg."),
        bron="https://www.apple.com/final-cut-pro/docs/Apple_ProRes_White_Paper.pdf",
    ),
    Formaat(
        naam="Apple ProRes RAW (en RAW HQ)",
        optie=26,
        fourcc=("aprn", "aprh"),
        bijzonderheid="RAW in een .mov-container: de beelden zijn niet gedebayeerd en de "
                      "instellingen worden bij het openen toegepast.",
        advies=("Neem het .mov-bestand in zijn geheel mee; er is geen los zijbestand nodig.",
                "Bewaar het bestand zoals het is: het ontwikkelen hoort later te gebeuren."),
        bron="https://www.apple.com/final-cut-pro/docs/Apple_ProRes_White_Paper.pdf",
    ),
    Formaat(
        naam="Avid DNxHR (en DNxHD)",
        optie=27,
        fourcc=("AVdn",),
        bijzonderheid="Intra-frame montageformaat in een .mov- of .mxf-container; de fourcc "
                      "'AVdn' staat in de kop.",
        advies=("Neem het bestand in zijn geheel mee; elk beeld staat op zichzelf.",
                "Let op de opnamedatum in de naamgeving als je meerdere kaarten naast elkaar legt."),
        bron="https://kb.avid.com/pkb/articles/en_US/white_paper/DNxHR-Codec-Bandwidth-Specifications, "
             "https://en.wikipedia.org/wiki/DNxHD_codec",
    ),
    Formaat(
        naam="Sony X-OCN (XT / ST / LT / C1 / C2)",
        optie=28,
        mappen=("x-ocn",),
        bijzonderheid="Sony's gecomprimeerde RAW in een MXF OP1a-container; de codec staat in de "
                      "kop van het .mxf-bestand.",
        advies=("Neem het .mxf-bestand in zijn geheel mee; het is één clip.",
                "Zet niet om naar een kleiner formaat voordat het materiaal is gearchiveerd."),
        bron="https://pro.sony/ue_US/technology/recording-formats/technology-xocn",
    ),
    Formaat(
        naam="Sony XAVC (XAVC-I en XAVC-L in MXF, XAVC S in MP4)",
        optie=29,
        mappen=("xdroot", "m4root"),
        bijzonderheid="XAVC-I is intra-frame, XAVC-L en XAVC S zijn long-GOP: een beeld kan van "
                      "eerdere beelden afhangen.",
        advies=("Neem het hele bestand mee; een long-GOP-bestand is niet in stukken te knippen.",
                "Laat de XML-bestanden naast de clips staan; daar zit de metadata in."),
        nooit_overslaan=(".xml",),
        bron="https://pro.sony/ue_US/technology/xavc",
    ),
    Formaat(
        naam="AVCHD (.mts / .m2ts in AVCHD/BDMV)",
        optie=30,
        extensies=(".mts", ".m2ts"),
        mappen=("avchd", "bdmv", "stream"),
        bijzonderheid="Oudere long-GOP-structuur met een vaste mapindeling (AVCHD/BDMV/STREAM).",
        advies=("Neem de hele BDMV-map mee, niet alleen de losse .mts-bestanden.",
                "Laat de .CPI- en .MPL-bestanden staan; daar staat de clipindeling in."),
        nooit_overslaan=(".cpi", ".mpl", ".bdm"),
        bron="https://www.avchd-info.org/",
    ),
    Formaat(
        naam="H.264 / AVC (avc1, avc3)",
        optie=31,
        fourcc=("avc1", "avc3"),
        bijzonderheid="Long-GOP: de meeste beelden zijn alleen samen met eerdere beelden te lezen.",
        advies=("Neem het hele bestand mee en knip het niet op in stukken.",
                "Van een GoPro-kaart mogen de .LRV- en .THM-bestanden weg."),
        bron="https://www.itu.int/rec/T-REC-H.264",
    ),
    Formaat(
        naam="H.265 / HEVC (hvc1, hev1)",
        optie=32,
        fourcc=("hvc1", "hev1"),
        bijzonderheid="Opvolger van H.264 met dezelfde long-GOP-opbouw en kleinere bestanden.",
        advies=("Neem het hele bestand mee; niet opdelen.",
                "Let op oudere software: niet elk programma leest H.265."),
        bron="https://www.itu.int/rec/T-REC-H.265",
    ),
    Formaat(
        naam="AV1 (av01)",
        optie=33,
        fourcc=("av01",),
        bijzonderheid="Open en rechtenvrije codec, vooral van nieuwere camera's en telefoons.",
        advies=("Neem het hele bestand mee; niet opdelen.",
                "Controleer of je montageprogramma AV1 kan lezen voordat je gaat werken."),
        bron="https://aomedia.org/av1/, https://aomediacodec.github.io/av1-isobmff/",
    ),
    Formaat(
        naam="MXF OP1a",
        optie=34,
        extensies=(".mxf",),
        magic=("0d0d0dfa", "060e2b34"),
        bijzonderheid="Eén bestand per clip, met beeld, geluid en metadata in dezelfde container.",
        advies=("Neem het .mxf-bestand in zijn geheel mee; het is de hele clip.",
                "Laat de XML- en .bim-bestanden ernaast staan."),
        nooit_overslaan=(".xml", ".bim", ".smi"),
        bron="https://www.loc.gov/preservation/digital/formats/fdd/fdd000013.shtml, https://www.amwa.tv/",
    ),
    Formaat(
        naam="MXF OP-Atom (beeld, geluid en data in aparte bestanden)",
        optie=35,
        extensies=(".mxf",),
        magic=("0d0d0dfa", "060e2b34"),
        bijzonderheid="Eén opname bestaat uit meerdere .mxf-bestanden met dezelfde naam en een "
                      "eigen rol (video, audio, data). Eén zo'n bestand is geen clip.",
        advies=("Kopieer nooit één .mxf los: je mist dan beeld of geluid.",
                "Houd bestanden met dezelfde naam bij elkaar, ook in submappen.",
                "Laat de index- (.cpi) en XML-bestanden staan."),
        nooit_overslaan=(".cpi", ".xml"),
        bron="https://www.loc.gov/preservation/digital/formats/fdd/fdd000013.shtml",
    ),
    Formaat(
        naam="QuickTime (.mov) en MP4 (.mp4 / .m4v)",
        optie=36,
        extensies=(".mov", ".mp4", ".m4v"),
        fourcc=("ftyp",),
        bijzonderheid="Containers: ze zeggen zelf niet welk beeld erin zit. Dat blijkt uit de "
                      "fourcc in de kop (ProRes, DNxHR, H.264, H.265, AV1).",
        advies=("Neem het bestand in zijn geheel mee; de container is niet op te splitsen.",
                "Geeft de kop geen fourcc prijs, meld dat dan in plaats van te gokken."),
        bron="https://developer.apple.com/documentation/quicktime-file-format, https://mp4ra.org/",
    ),
    Formaat(
        naam="WAV en Broadcast Wave (BWF, met bext)",
        optie=37,
        extensies=(".wav", ".bwf"),
        magic=("52494646",),
        bijzonderheid="Een BWF-bestand is een WAV met een bext-blok: tijdcode, scène en "
                      "opnamegegevens.",
        advies=("Neem de audiobestanden in hun geheel mee; de tijdcode zit in het bestand.",
                "Zet niet om naar een ander audioformaat: het bext-blok gaat dan verloren."),
        nooit_overslaan=(".wav", ".bwf", ".sda", ".txt"),
        bron="https://tech.ebu.ch/docs/tech/tech3285.pdf, https://www.ietf.org/rfc/rfc2361.txt",
    ),
    Formaat(
        naam="AIFF / AIFF-C (.aif / .aiff)",
        optie=38,
        extensies=(".aif", ".aiff", ".aifc"),
        magic=("464f524d",),
        bijzonderheid="Ongecomprimeerd audioformaat van Apple; begint met 'FORM'.",
        advies=("Neem het bestand in zijn geheel mee.",
                "Controleer of je montageprogramma AIFF leest; zo niet, dan is dit het moment "
                "om het om te zetten — niet later."),
        bron="https://www.loc.gov/preservation/digital/formats/fdd/fdd000005.shtml",
    ),
    Formaat(
        naam="DPX- en OpenEXR-reeksen",
        optie=39,
        extensies=(".dpx", ".exr"),
        magic=("53445058", "58504453", "762f3101"),
        bijzonderheid="Twee losse bestanden met een doorlopend beeldnummer, vaak uit een scan of "
                      "uit een render.",
        advies=("Houd de nummering aaneengesloten; een gat eruit geeft een hapering in het beeld.",
                "Nooit losse beeldjes uitkiezen; neem de reeks in zijn geheel mee.",
                "Let op het aantal cijfers in de nummering; die hoort bij de reeks."),
        nooit_overslaan=(".dpx", ".exr"),
        bron="https://www.loc.gov/preservation/digital/formats/fdd/fdd000178.shtml, https://openexr.com/",
    ),
    Formaat(
        naam="TIFF- en JPEG-reeksen",
        optie=40,
        extensies=(".tif", ".tiff", ".jpg", ".jpeg"),
        magic=("49492a00", "4d4d002a", "ffd8ff"),
        bijzonderheid="Beeldreeksen met een doorlopend nummer, bijvoorbeeld uit een fotoreeks of "
                      "een stop-motionopname.",
        advies=("Houd de nummering aaneengesloten en neem de reeks in zijn geheel mee.",
                "Bij een fotoreeks horen ook de .xmp- en .dop-zijbestanden."),
        nooit_overslaan=(".xmp", ".dop", ".thm"),
        bron="https://www.loc.gov/preservation/digital/formats/fdd/fdd000022.shtml, https://jpeg.org/jpeg/",
    ),
)


def _lees_kop(pad: Path, lengte: int = KOP_LENGTE) -> bytes:
    try:
        with pad.open("rb") as bestand:
            return bestand.read(lengte)
    except OSError:
        return b""


def _begint_met(kop: bytes, hex_waarde: str) -> bool:
    if not hex_waarde:
        return False
    try:
        return kop.startswith(bytes.fromhex(hex_waarde))
    except ValueError:  # pragma: no cover - onmogelijke hex
        return False


def _bevat_fourcc(kop: bytes, fourcc: str) -> bool:
    return fourcc.encode("ascii") in kop


def herken_bestand(pad: str | Path, *, op_atom: bool = False) -> dict:
    """Welk formaat staat er in dít bestand, en waar blijkt dat uit?

    ``zekerheid`` is 'zeker' (magic of een fourcc gevonden), 'container' (alleen de
    container is te herkennen: .mov en .mp4 zeggen zelf niets over het beeld erin) of
    'onbekend' (de kop geeft niets prijs). ``op_atom`` zegt dat dit .mxf-bestand bij
    een reeks met dezelfde naam hoort — dat is MXF OP-Atom, geen OP1a.
    """
    bestand = Path(pad)
    ext = bestand.suffix.lower()
    kop = _lees_kop(bestand)
    if not kop:
        return _mis(bestand, ext, "de kop van het bestand is niet te lezen",
                    "Neem het bestand mee zoals het is en kijk het na op de computer waarop je werkt.")
    eigen = [formaat for formaat in FORMATEN if ext in formaat.extensies]
    if op_atom:
        atomen = [formaat for formaat in eigen if "OP-Atom" in formaat.naam]
        eigen = atomen + [formaat for formaat in eigen if formaat not in atomen]
    # 1. De extensie hoort bij een formaat en de kop bevestigt het. 'ftyp' is de
    #    ondertekening van de container zelf en zegt niets over het beeld erin; die
    #    slaan we hier over, zodat de fourcc van het beeldspoor de doorslag geeft.
    for formaat in eigen:
        for hex_waarde in formaat.magic:
            if _begint_met(kop, hex_waarde):
                bewijs = [f"extensie {ext}", f"kop begint met {hex_waarde.upper()}"]
                if formaat.optie == 37 and b"bext" in kop:
                    bewijs.append("bext-blok gevonden (Broadcast Wave)")
                return _uitkomst(formaat, ext, "zeker", bewijs)
        for fourcc in formaat.fourcc:
            if fourcc != "ftyp" and _bevat_fourcc(kop, fourcc):
                return _uitkomst(formaat, ext, "zeker",
                                 [f"extensie {ext}", f"fourcc '{fourcc}' in de kop"])
    # 2. De extensie hoort bij een formaat zonder magic of fourcc (.ari, .braw): de
    #    extensie zelf is dan de ondertekening.
    for formaat in eigen:
        if not formaat.magic and not formaat.fourcc and formaat.optie != 36:
            return _uitkomst(formaat, ext, "zeker", [f"extensie {ext}"])
    # 3. In een container bepaalt de fourcc in de kop het formaat.
    if ext in CONTAINERS:
        for formaat in FORMATEN:
            for fourcc in formaat.fourcc:
                if fourcc and fourcc != "ftyp" and _bevat_fourcc(kop, fourcc):
                    return _uitkomst(formaat, ext, "zeker",
                                     [f"extensie {ext}", f"fourcc '{fourcc}' in de kop"])
        container = next((formaat for formaat in FORMATEN if formaat.optie == 36), None)
        if container is not None:
            return _uitkomst(container, ext, "container",
                             [f"extensie {ext}", "de kop noemt geen herkenbare fourcc"])
    # 4. Geen bevestiging: liever eerlijk zeggen dat het niet lukt dan gokken.
    if eigen:
        return _uitkomst(eigen[0], ext, "onbekend",
                         [f"extensie {ext}", "de kop bevestigt het formaat niet"])
    return _mis(bestand, ext, f"extensie {ext}" if ext else "geen extensie",
                "Neem dit bestand mee zoals het is; het formaat is niet vast te stellen.")


def _mis(bestand: Path, ext: str, bewijs: str, advies: str) -> dict:
    return {"bestand": bestand.name, "extensie": ext, "formaat": "", "zekerheid": "onbekend",
            "bewijs": [bewijs], "advies": [advies], "nooit_overslaan": [], "optie": 0,
            "bijzonderheid": "", "bron": ""}


def _uitkomst(formaat: "Formaat | None", ext: str, zekerheid: str, bewijs: list[str]) -> dict:
    if formaat is None:  # pragma: no cover - kan niet voorkomen
        return {"bestand": "", "extensie": ext, "formaat": "", "zekerheid": "onbekend",
                "bewijs": bewijs, "advies": [], "bron": ""}
    return {"bestand": "", "extensie": ext, "formaat": formaat.naam, "zekerheid": zekerheid,
            "bewijs": bewijs, "advies": list(formaat.advies),
            "nooit_overslaan": list(formaat.nooit_overslaan),
            "optie": formaat.optie, "bijzonderheid": formaat.bijzonderheid, "bron": formaat.bron}


def formaten_op_kaart(bron: str | Path, max_probes: int = MAX_PROBES) -> list[dict]:
    """Loop de kaart door en tel welke formaten er werkelijk op staan.

    Per extensiegroep worden hoogstens ``max_probes`` bestanden bekeken, dus ook een
    volle kaart blijft snel. De uitkomst staat op aantal, met het bewijs en het advies
    van het formaat erbij.
    """
    map_ = Path(bron).expanduser()
    if not map_.is_dir():
        raise ValueError(f"Geen bestaande kaartmap: {map_}")
    gegroepeerd: dict[str, list[Path]] = {}
    for pad in sorted(map_.rglob("*")):
        if not pad.is_file():
            continue
        gegroepeerd.setdefault(pad.suffix.lower(), []).append(pad)
    # MXF OP-Atom: meerdere bestanden met dezelfde naam in dezelfde map (beeld, geluid,
    # data) vormen samen één opname. Dat is geen OP1a en mag nooit los gekopieerd worden.
    stammen: dict[str, int] = {}
    for pad in map_.rglob("*.mxf"):
        stammen[pad.stem.casefold()] = stammen.get(pad.stem.casefold(), 0) + 1
    # Sommige formaten zijn niet uit één bestand te halen maar wel uit de mappen op de
    # kaart: XAVC staat in XDROOT, AVCHD in een AVCHD/BDMV-structuur. Die melden we
    # apart, met het aantal bestanden onder die map erbij.
    relatieven = [pad.relative_to(map_).as_posix().casefold()
                  for paden in gegroepeerd.values() for pad in paden]
    uit: dict[str, dict] = {}
    for formaat in FORMATEN:
        for deel in formaat.mappen:
            onder = [rel for rel in relatieven if f"/{deel}/" in f"/{rel}/"]
            if not onder:
                continue
            uit.setdefault(f"map:{formaat.optie}", {
                "formaat": formaat.naam, "aantal": len(onder), "zekerheid": "mapstructuur",
                "bewijs": [f"map '{deel}' in de kaartstructuur met {len(onder)} bestand(en)"],
                "advies": list(formaat.advies), "nooit_overslaan": list(formaat.nooit_overslaan),
                "bijzonderheid": formaat.bijzonderheid, "optie": formaat.optie,
                "bron": formaat.bron, "voorbeeld": f"{deel}/",
            })
            break
    for ext, paden in gegroepeerd.items():
        for pad in paden[:max_probes]:
            op_atom = ext == ".mxf" and stammen.get(pad.stem.casefold(), 0) > 1
            uitkomst = herken_bestand(pad, op_atom=op_atom)
            sleutel = uitkomst["formaat"] or f"onbekend ({ext or 'zonder extensie'})"
            treffer = uit.setdefault(sleutel, {
                "formaat": uitkomst["formaat"], "aantal": 0, "zekerheid": uitkomst["zekerheid"],
                "bewijs": uitkomst["bewijs"], "advies": uitkomst["advies"],
                "nooit_overslaan": uitkomst.get("nooit_overslaan", []),
                "bijzonderheid": uitkomst.get("bijzonderheid", ""),
                "optie": uitkomst.get("optie", 0), "bron": uitkomst["bron"],
                "voorbeeld": pad.name,
            })
            treffer["aantal"] += 1
    # Staat een formaat al met zekerheid uit een bestandskop vast, dan laten we de
    # map-treffer weg: dat zijn dezelfde bestanden en dus geen tweede vondst.
    zeker_uit_bestand = {treffer["formaat"] for treffer in uit.values()
                         if treffer["zekerheid"] != "mapstructuur" and treffer["formaat"]}
    uit = {sleutel: treffer for sleutel, treffer in uit.items()
           if treffer["zekerheid"] != "mapstructuur" or treffer["formaat"] not in zeker_uit_bestand}
    return sorted(uit.values(), key=lambda t: (-t["aantal"], t["formaat"] or "onbekend"))


def formaat_tabel(formaten: list[dict]) -> list[str]:
    """De gevonden formaten als leesbare regels, voor het scherm en de opdrachtregel."""
    regels = [f"{'AANTAL':>7}  {'ZEKERHEID':<14}{'FORMAAT':<56}BEWIJS"]
    for treffer in formaten:
        bewijs = "; ".join(treffer["bewijs"][:2])
        regels.append(f"{treffer['aantal']:>7}  {treffer['zekerheid']:<14}"
                      f"{treffer['formaat'][:55]:<56}{bewijs}")
    if not formaten:
        regels.append("geen bekende formaten gevonden; neem de hele kaart mee")
    return regels
