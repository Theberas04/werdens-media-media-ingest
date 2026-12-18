"""Schijven en gezondheid: groep DH van het 3000-boek (opties 2181-2200).

Deze module gaat over de schijven waarop de inname terechtkomt: hoe gezond ze zijn,
hoe warm ze worden, hoeveel ruimte er nog is en wat je doet als er eentje losraakt.
Elke optie is een echte functie die narekent wat er aan de hand is, met per functie
wat de feiten zijn en waarom het oordeel zo luidt.

Wat de module per optie doet:

* **Gezondheid en temperatuur** (2181, 2182, 2193): per schijf gezondheid,
  temperatuur, slijtage en draaiuren, een doorlopende temperatuurbewaking met
  waarschuwing, en één dashboard met de stand van alle schijven.
* **Gebruik en slijtage** (2183, 2184, 2185, 2186): draaiuren en leesvolume,
  het zelf bijgehouden geschreven volume per schijf, een voorspelling van de
  slijtage en een schatting van de resterende levensduur.
* **Op tijd waarschuwen** (2187, 2188): een waarschuwing vóór het einde van de
  levensduur met vervangingsadvies, en een voorstel wanneer te vervangen.
* **Ruimte en planning** (2189, 2190, 2191): de vrije ruimte per schijf met een
  waarschuwing vóór vol, de ruimtegroei per draaidag, en het verdelen van een
  inname over meerdere schijven zonder dat één schijf te zwaar wordt belast.
* **Twee schijven** (2192, 2198): twee schijven als paar met altijd een tweede
  kopie, en het vergelijken van de inhoud van twee doelschijven.
* **Presteren** (2194, 2195, 2199): een korte lees- en schrijfsnelheidstest, en de
  controle of kabel en poort de verwachte snelheid nog halen.
* **Storing en wissel** (2196, 2197, 2200): een schijf die losraakt direct melden
  met hersteladvies, het herstellen van een inname na schijfverlies, en het
  vastleggen van een schijfwissel met tijdstip en reden.

Hergebruik: de cijfers van de schijven (gezondheid, temperatuur, slijtage,
draaiuren, foutentellingen) komen uit :mod:`opslag.drive_health`, het ruimteplan
uit :func:`opslag.herstel.past_de_ingest`, het herstel na schijfverlies uit
:func:`opslag.herstel.schijf_losgeraakt_herstel`, de snelheidsmeting uit
:func:`opslag.kwaliteit.snelheidsmeting` en de controlesom uit
:func:`inname.verificatie.digest_van`. Die worden hier aangeroepen, niet nagemaakt,
zodat er één waarheid is over wat 'slijtage', 'ruimte' en 'snelheid' betekenen.

Bewust eerlijk: wat het besturingssysteem of de firmware niet prijsgeeft, wordt met
een reden gemeld in :data:`NOG_NA_TE_GAAN` in plaats van als verzonnen getal. Er
wordt nooit een temperatuur, een aantal uren, een volume of een norm gegokt. Elke
functie levert een dict met in elk geval `nummer`, `status`, `bewijs` en `reden`.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from inname.verificatie import digest_van
from opslag import drive_health
from opslag.herstel import herstelplan_stroomuitval, past_de_ingest, schijf_losgeraakt_herstel
from opslag.kwaliteit import snelheidsmeting

#: Wat deze module niet kan meten, met de reden erbij. Elke functie die zo'n feit
#: tegenkomt meldt "niet vast te stellen" met de reden hieruit, in plaats van een
#: waarde te gokken. De tests controleren dat elk punt een onderwerp en een reden heeft.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {
        "onderwerp": "2183, 2184 — het totale volume dat de schijf zelf ooit las of schreef",
        "waarom": (
            "Het totale lees- en schrijfvolume van een schijf zit in het slimme "
            "eigenschap 'Total_LBAs_Read/Written'. Dat veld is niet op elk systeem "
            "ontsloten; de opslaggegevens van het besturingssysteem geven wel "
            "draaiuren, slijtage en foutentellingen, maar geen totaalvolume. Daarom "
            "toont 2183 het leesvolume niet (met deze reden) en telt 2184 alleen het "
            "volume dat deze software zelf naar de schijf heeft geschreven; dat is "
            "echt gemeten, maar het is niet het levenslange totaal."
        ),
    },
    {
        "onderwerp": "2181 — het aantal resterende schrijfacties tot het einde van de levensduur",
        "waarom": (
            "De firmware meldt de slijtage in procent, niet het aantal overgebleven "
            "schrijfcycli; de totale capaciteit (TBW) is niet gestandaardiseerd uit te "
            "lezen. De functie toont daarom het restpercentage (100 procent min de "
            "gemelde slijtage) of 'niet vast te stellen', in plaats van een aantal "
            "cycli te gokken."
        ),
    },
    {
        "onderwerp": "2185, 2186 — een voorspelling uit één meting",
        "waarom": (
            "Uit één meting is geen tempo af te leiden. Pas met minstens twee metingen "
            "op verschillende momenten is te zien hoe snel de slijtage toeneemt; met "
            "minder melden 2185 en 2186 'niet vast te stellen' met deze reden."
        ),
    },
    {
        "onderwerp": "2196, 2197 — de oorzaak waarom een schijf losraakt",
        "waarom": (
            "Een schijf kan losraken door een losse kabel, een haperende voeding of een "
            "defect. De software constateert dat de schijf ontbreekt, maar kan niet "
            "bewijzen waarom en wijst dus geen oorzaak aan."
        ),
    },
    {
        "onderwerp": "2199 — of een kabel of poort stilletjes vertraagt zonder vergelijking",
        "waarom": (
            "Zonder een verwachte snelheid of een eerdere meting is er niets om tegen "
            "te vergelijken; de functie meet dan wel de snelheid, maar meldt dat er geen "
            "norm is om iets over een vertraging te zeggen."
        ),
    },
)


# --------------------------------------------------------------------------
# Hulpmiddelen: kleine, zuivere functies
# --------------------------------------------------------------------------

def _uitkomst(nummer: int, status: str, bewijs, reden: str, **extra) -> dict:
    """Bouw het vaste antwoord: status, bewijs en reden, met optionele extra velden.

    Elke optie levert precies deze vorm, zodat een aanroeper nooit hoeft te raden
    welk veld een uitkomst draagt. ``bewijs`` is altijd een lijst met de feiten
    waarop de uitspraak steunt; ``reden`` is leeg als er niets te melden valt.
    """
    uit = {"nummer": nummer, "status": status,
           "bewijs": list(bewijs) if not isinstance(bewijs, str) else [bewijs],
           "reden": str(reden or "")}
    uit.update(extra)
    return uit


def _reden(onderwerp: str) -> str:
    """De reden uit :data:`NOG_NA_TE_GAAN` voor een onderwerp dat niet te bepalen is."""
    for punt in NOG_NA_TE_GAAN:
        if punt["onderwerp"] == onderwerp:
            return punt["waarom"]
    return ""


def _ruimte(waarde) -> str:
    """Zet bytes om naar een leesbare maat, zonder 40 MB als '0,0 GB' te tonen."""
    grootte = float(waarde)
    for eenheid in ("B", "kB", "MB", "GB", "TB"):
        if abs(grootte) < 1024.0 or eenheid == "TB":
            return f"{grootte:.1f} {eenheid}"
        grootte /= 1024.0
    return f"{grootte:.1f} TB"


def _als_getal(waarde) -> float | None:
    """Een getal of None; nooit een bool als getal en nooit een gok uit onzin."""
    if isinstance(waarde, bool) or waarde is None:
        return None
    if isinstance(waarde, (int, float)):
        return waarde
    try:
        return float(str(waarde).strip())
    except ValueError:
        return None


def _nu() -> str:
    """Het huidige moment als ISO-tekst in UTC."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _leesbaar(pad: str | Path) -> bool:
    """Of een bestand echt te openen en te lezen is (één byte telt)."""
    try:
        with Path(pad).open("rb") as stroom:
            stroom.read(1)
    except OSError:
        return False
    return True


def _stand(pad, lezer) -> dict:
    """Lees de stand van één schijf; geeft altijd een woordenboek terug.

    De lezer is standaard :func:`opslag.drive_health.lees_schijfstand`. Geeft die
    niets of gooit hij een fout, dan komt er een dict met ``bekend`` op onwaar en de
    reden erbij — er wordt nooit een stand verzonnen.
    """
    try:
        stand = lezer(pad)
    except OSError as fout:
        return {"bekend": False, "pad": str(pad),
                "note": f"De schijfgegevens waren niet te lezen: {fout}."}
    if not isinstance(stand, dict):
        return {"bekend": False, "pad": str(pad),
                "note": "De lezer gaf geen bruikbare schijfgegevens terug."}
    return stand


def _schijf_inhoud(map_: str | Path) -> dict[str, tuple[int, str]]:
    """De inhoud van een map als ``pad/naar/bestand -> (grootte, sha256)``.

    De sleutels staan met ``/`` (``as_posix``), zodat dezelfde map op Windows en
    Linux dezelfde sleutels geeft en het vergelijken van twee schijven klopt.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        raise NotADirectoryError(f"{map_} is geen map")
    inhoud: dict[str, tuple[int, str]] = {}
    for pad in sorted(map_.rglob("*")):
        if pad.is_file():
            rel = pad.relative_to(map_).as_posix()
            inhoud[rel] = (pad.stat().st_size, digest_van(pad, "sha256"))
    return inhoud


def _lees_regels(pad: str | Path) -> list[dict]:
    """Lees JSON-regels; één half geschreven regel mag de rest niet onleesbaar maken."""
    pad = Path(pad)
    if not pad.is_file():
        return []
    uit: list[dict] = []
    for regel in pad.read_text(encoding="utf-8", errors="replace").splitlines():
        if not regel.strip():
            continue
        try:
            gegevens = json.loads(regel)
        except json.JSONDecodeError:
            continue
        if isinstance(gegevens, dict):
            uit.append(gegevens)
    return uit


def _bijschrijven(pad: str | Path, regel: dict) -> None:
    """Schrijf één JSON-regel bij; zorg dat een half record niet aan de nieuwe plakt."""
    pad = Path(pad)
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


# --------------------------------------------------------------------------
# 2181 — Gezondheid van SSD's meten
# --------------------------------------------------------------------------

def gezondheid_ssds_meten(paden, *, lezer: Callable = drive_health.lees_schijfstand) -> dict:
    """2181 — Toont per schijf de gezondheid, temperatuur en het resterende slijtagepercentage.

    WAT: leest van elke schijf de gezondheid, de temperatuur en de slijtage, en
    rekent het restpercentage uit (100 procent min de gemelde slijtage).
    HOE: de cijfers komen uit :func:`opslag.drive_health.lees_schijfstand`. Het
    aantal resterende *schrijfacties* wordt niet gemeld: dat geeft de firmware niet
    prijs (zie :data:`NOG_NA_TE_GAAN`). Meldt het systeem niets, dan is de stand
    ``niet vast te stellen`` met de reden.
    """
    paden = [paden] if isinstance(paden, (str, Path)) else list(paden or [])
    regels: list[dict] = []
    onbekend = 0
    for pad in paden:
        stand = _stand(pad, lezer)
        if not stand.get("bekend"):
            regels.append({"pad": str(pad), "bekend": False,
                           "reden": stand.get("note") or "geen schijfgegevens beschikbaar"})
            onbekend += 1
            continue
        slijtage = _als_getal(stand.get("slijtage_procent"))
        regels.append({
            "pad": str(pad), "bekend": True,
            "model": str(stand.get("model", "")),
            "gezondheid": str(stand.get("gezondheid", "Onbekend")),
            "temperatuur_c": _als_getal(stand.get("temperatuur_c")),
            "slijtage_procent": slijtage,
            "resterend_procent": (max(0.0, 100.0 - slijtage)
                                  if slijtage is not None else None),
        })
    if not regels:
        return _uitkomst(2181, "niet vast te stellen", ["geen schijven opgegeven"],
                         "Er zijn geen schijven opgegeven om te meten.")
    if onbekend == len(regels):
        return _uitkomst(2181, "niet vast te stellen",
                         [f"{onbekend} schijf/schijven zonder gegevens"],
                         regels[0]["reden"], schijven=regels)
    slecht = [r for r in regels if r["bekend"] and r["gezondheid"].lower()
              not in ("healthy", "onbekend", "")]
    status = "waarschuwing" if slecht else "goed"
    reden = ("Het systeem meldt een of meer schijven als niet gezond; zie het advies."
             if slecht else
             "Alle schijven melden zich gezond" +
             (f"; {onbekend} niet te lezen." if onbekend else "."))
    return _uitkomst(2181, status,
                     [f"{len(regels) - onbekend} van de {len(regels)} schijf/schijven gelezen",
                      "resterende schrijfacties niet door de firmware gemeld"],
                     reden, schijven=regels, onbekend=onbekend)


# --------------------------------------------------------------------------
# 2182 — Schijftemperatuur bewaken
# --------------------------------------------------------------------------

def schijftemperatuur_bewaken(paden, *, lezer: Callable = drive_health.lees_schijfstand,
                             grens: float = drive_health.TEMPERATUUR_GRENS) -> dict:
    """2182 — Volgt de temperatuur van elke schijf en waarschuwt bij te hoge waarden.

    WAT: leest de temperatuur van elke schijf en meldt welke de grens
    (:data:`opslag.drive_health.TEMPERATUUR_GRENS`) overschrijden.
    HOE: de temperatuur komt uit :func:`opslag.drive_health.lees_schijfstand`. Geeft
    het systeem geen temperatuur, dan blijft die schijf stil in plaats van te doen
    alsof — de reden staat erbij. Voor bewaking *tijdens* de ingest is er de
    doorlopende :class:`opslag.drive_health.Temperatuurbewaking`; deze functie is de
    momentopname.
    """
    paden = [paden] if isinstance(paden, (str, Path)) else list(paden or [])
    regels: list[dict] = []
    warm: list[str] = []
    onbekend = 0
    for pad in paden:
        stand = _stand(pad, lezer)
        temperatuur = _als_getal(stand.get("temperatuur_c")) if stand.get("bekend") else None
        regel = {"pad": str(pad), "temperatuur_c": temperatuur}
        if temperatuur is None:
            regel["te_warm"] = None
            regel["reden"] = (stand.get("note")
                              or "Het systeem geeft van deze schijf geen temperatuur.")
            onbekend += 1
        else:
            regel["te_warm"] = temperatuur >= float(grens)
            if regel["te_warm"]:
                warm.append(str(pad))
        regels.append(regel)
    if not regels:
        return _uitkomst(2182, "niet vast te stellen", ["geen schijven opgegeven"],
                         "Er zijn geen schijven opgegeven om te bewaken.", grens=grens)
    if len(warm) == 0 and onbekend == len(regels):
        return _uitkomst(2182, "niet vast te stellen", regels,
                         "Van geen enkele schijf is de temperatuur te lezen; de "
                         "bewaking kan niets melden.", grens=grens, metingen=regels)
    if warm:
        return _uitkomst(2182, "waarschuwing", regels,
                         f"Te warm (grens {grens:.0f} °C): " + ", ".join(warm) +
                         ". Zorg voor koeling of verdeel het werk.",
                         grens=grens, te_warm=warm, onbekend=onbekend, metingen=regels)
    return _uitkomst(2182, "goed", regels,
                     "Geen enkele schijf is te warm" +
                     (f"; {onbekend} temperatuur/temperaturen niet te lezen." if onbekend else "."),
                     grens=grens, te_warm=[], onbekend=onbekend, metingen=regels)


# --------------------------------------------------------------------------
# 2183 — Uren en leesvolume tonen
# --------------------------------------------------------------------------

def uren_en_leesvolume_tonen(paden, *, lezer: Callable = drive_health.lees_schijfstand) -> dict:
    """2183 — Toont per schijf de draaiuren en, waar bekend, het leesvolume.

    WAT: laat per schijf zien hoeveel uur hij gedraaid heeft en hoeveel hij gelezen
    heeft.
    HOE: de draaiuren en de leesfoutentelling komen uit
    :func:`opslag.drive_health.lees_schijfstand`. Het totale leesvolume geeft het
    systeem niet prijs; dat wordt met de reden gemeld (zie :data:`NOG_NA_TE_GAAN`)
    in plaats van gegokt. Wat niet te lezen is, blijft ``None`` met een reden.
    """
    paden = [paden] if isinstance(paden, (str, Path)) else list(paden or [])
    regels: list[dict] = []
    meetbaar = 0
    for pad in paden:
        stand = _stand(pad, lezer)
        if not stand.get("bekend"):
            regels.append({"pad": str(pad), "draaiuren": None, "leesvolume_bytes": None,
                           "leesfouten": None,
                           "reden": stand.get("note") or "geen schijfgegevens beschikbaar"})
            continue
        uren = _als_getal(stand.get("draaiuren"))
        if uren is not None:
            meetbaar += 1
        regels.append({"pad": str(pad), "draaiuren": uren, "leesvolume_bytes": None,
                       "leesfouten": _als_getal(stand.get("leesfouten")),
                       "reden": _reden("2183, 2184 — het totale volume dat de schijf zelf "
                                       "ooit las of schreef")})
    if not regels:
        return _uitkomst(2183, "niet vast te stellen", ["geen schijven opgegeven"],
                         "Er zijn geen schijven opgegeven om te tonen.", schijven=regels)
    if meetbaar == 0:
        return _uitkomst(2183, "niet vast te stellen",
                         [f"{len(regels)} schijf/schijven zonder draaiuren"], regels[0]["reden"],
                         schijven=regels, meetbaar=0)
    return _uitkomst(2183, "goed",
                     [f"{meetbaar} van de {len(regels)} schijf/schijven met draaiuren",
                      "leesvolume niet door het systeem ontsloten"],
                     f"Draaiuren getoond voor {meetbaar} schijf/schijven; het leesvolume "
                     "kan het systeem niet leveren en blijft daarom leeg.",
                     schijven=regels, meetbaar=meetbaar)


# --------------------------------------------------------------------------
# 2184 — Geschreven volume per schijf
# --------------------------------------------------------------------------

def geschreven_volume_per_schijf(schijf: str, aantal_bytes: int, *,
                                 journaal_pad: str | Path,
                                 moment: str | None = None) -> dict:
    """2184 — Houdt zelf bij hoeveel data naar elke schijf is geschreven.

    WAT: telt een schrijfactie op bij het totaal van die schijf, zodat slijtage
    voorspelbaar wordt, en geeft het nieuwe totaal terug.
    HOE: het volume dat deze software zelf schreef wordt in een JSONL-journaal per
    schijf opgeteld. Dat is echt gemeten, maar het is niet het levenslange totaal van
    de schijf — dat geeft de firmware niet prijs (zie :data:`NOG_NA_TE_GAAN`). Een
    negatief aantal bytes wordt geweigerd.
    """
    schijf = str(schijf)
    try:
        aantal = int(aantal_bytes)
    except (TypeError, ValueError):
        return _uitkomst(2184, "geweigerd", [f"aantal={aantal_bytes!r}"],
                         "Het aantal bytes is geen getal; niets bijgeschreven.",
                         schijf=schijf, totaal_bytes=None)
    if aantal < 0:
        return _uitkomst(2184, "geweigerd", [f"aantal={aantal}"],
                         "Een negatief aantal bytes kan niet geschreven zijn; niets "
                         "bijgeschreven.", schijf=schijf, totaal_bytes=None)
    _bijschrijven(journaal_pad, {"schijf": schijf, "bytes": aantal,
                                 "moment": moment or _nu()})
    totaal = 0
    for regel in _lees_regels(journaal_pad):
        if str(regel.get("schijf")) == schijf:
            waarde = _als_getal(regel.get("bytes"))
            if waarde is not None:
                totaal += int(waarde)
    return _uitkomst(2184, "bijgehouden",
                     [f"{_ruimte(aantal)} bijgeschreven", f"totaal {_ruimte(totaal)}"],
                     "", schijf=schijf, totaal_bytes=totaal,
                     journaal=str(journaal_pad),
                     grens=_reden("2183, 2184 — het totale volume dat de schijf zelf "
                                  "ooit las of schreef"))


# --------------------------------------------------------------------------
# 2185, 2186 — Slijtage voorspellen en levensduur schatten
# --------------------------------------------------------------------------

def _slijtagepunten(metingen) -> list[tuple[datetime, float]]:
    """De bruikbare meetpunten ``(moment, slijtage_procent)``, op tijd gesorteerd.

    Punten zonder leesbaar moment of zonder getal voor de slijtage worden
    overgeslagen; er wordt niets bijverzonnen.
    """
    punten: list[tuple[datetime, float]] = []
    for meting in metingen or []:
        if not isinstance(meting, dict):
            continue
        waarde = _als_getal(meting.get("slijtage_procent"))
        moment = meting.get("moment")
        if waarde is None or not moment:
            continue
        try:
            tijd = datetime.fromisoformat(str(moment))
        except ValueError:
            continue
        punten.append((tijd, float(waarde)))
    punten.sort()
    return punten


def _slijtage_per_dag(punten: list[tuple[datetime, float]]):
    """De slijtage in procent per dag tussen het eerste en laatste meetpunt, of None.

    Alleen een tempo als er minstens twee punten zijn die meer dan een tel uit elkaar
    liggen; anders is er niets te zeggen en komt er ``None``.
    """
    if len(punten) < 2:
        return None
    (t0, w0), (t1, w1) = punten[0], punten[-1]
    dagen = (t1 - t0).total_seconds() / 86400.0
    if dagen <= 0:
        return None
    return (w1 - w0) / dagen


def slijtage_voorspellen(metingen, *, grens: float = drive_health.WEAR_GRENS) -> dict:
    """2185 — Voorspelt op basis van het gebruik wanneer een schijf vervangen moet worden.

    WAT: rekent uit wanneer de slijtage de vervangingsgrens
    (:data:`opslag.drive_health.WEAR_GRENS`) bereikt.
    HOE: uit minstens twee meetpunten ``{moment, slijtage_procent}`` wordt het tempo
    in procent per dag bepaald en daarmee de datum waarop de grens is bereikt. Met
    minder dan twee punten, of als de slijtage niet toeneemt, wordt er niets
    voorspeld (zie :data:`NOG_NA_TE_GAAN`).
    """
    punten = _slijtagepunten(metingen)
    snelheid = _slijtage_per_dag(punten)
    if snelheid is None:
        return _uitkomst(2185, "niet vast te stellen",
                         [f"{len(punten)} bruikbare meting(en)"],
                         _reden("2185, 2186 — een voorspelling uit één meting"),
                         meetsnelheid_per_dag=None, voorspeld_datum=None)
    laatste_tijd, laatste_waarde = punten[-1]
    if snelheid <= 0:
        return _uitkomst(2185, "geen toename",
                         [f"{snelheid:.4f} procent per dag"],
                         "De slijtage neemt tussen de metingen niet toe; er valt geen "
                         "vervangingsmoment te voorspellen.",
                         meetsnelheid_per_dag=snelheid, voorspeld_datum=None)
    dagen = (grens - laatste_waarde) / snelheid
    if dagen < 0:
        return _uitkomst(2185, "grens bereikt",
                         [f"{laatste_waarde:.0f} procent slijtage"],
                         f"De slijtage zit al op of over de grens van {grens:.0f} procent.",
                         meetsnelheid_per_dag=snelheid, voorspeld_datum=None)
    datum = (laatste_tijd + timedelta(days=dagen)).date().isoformat()
    return _uitkomst(2185, "voorspeld",
                     [f"tempo {snelheid:.4f} procent per dag",
                      f"grens {grens:.0f} procent naar schatting op {datum}"],
                     "", meetsnelheid_per_dag=snelheid, voorspeld_datum=datum,
                     dagen_tot_grens=round(dagen, 1))


def voorspelde_levensduur(metingen, *, grens: float = drive_health.WEAR_GRENS) -> dict:
    """2186 — Schat de resterende levensduur per schijf op basis van het gebruik.

    WAT: rekent uit hoeveel dagen (en jaren) er naar schatting nog rest tot de
    vervangingsgrens.
    HOE: net als bij :func:`slijtage_voorspellen` komt het tempo uit minstens twee
    meetpunten; de resterende tijd is (grens min de laatste slijtage) gedeeld door
    dat tempo. Zonder twee bruikbare punten wordt er geen schatting gegeven (zie
    :data:`NOG_NA_TE_GAAN`); bij een stilstaande slijtage is de levensduur niet te
    begrenzen en dat wordt gezegd.
    """
    punten = _slijtagepunten(metingen)
    snelheid = _slijtage_per_dag(punten)
    if snelheid is None:
        return _uitkomst(2186, "niet vast te stellen",
                         [f"{len(punten)} bruikbare meting(en)"],
                         _reden("2185, 2186 — een voorspelling uit één meting"),
                         resterende_dagen=None, resterende_jaren=None)
    laatste_waarde = punten[-1][1]
    if snelheid <= 0:
        return _uitkomst(2186, "onbegrensd",
                         [f"{snelheid:.4f} procent per dag"],
                         "Het verbruik neemt niet meetbaar toe; de resterende levensduur "
                         "is met deze metingen niet te begrenzen.",
                         resterende_dagen=None, resterende_jaren=None)
    dagen = max(0.0, (grens - laatste_waarde) / snelheid)
    return _uitkomst(2186, "geschat",
                     [f"{laatste_waarde:.0f} procent slijtage",
                      f"nog circa {dagen:.0f} dagen tot {grens:.0f} procent"],
                     "Schatting op grond van het gemeten slijttempo; het blijft een "
                     "schatting, geen belofte.",
                     resterende_dagen=round(dagen, 1), resterende_jaren=round(dagen / 365.0, 2))


# --------------------------------------------------------------------------
# 2187 — Waarschuwing bij einde leven
# --------------------------------------------------------------------------

def waarschuwing_bij_einde_leven(stand: dict, *, voorspelling: dict | None = None) -> dict:
    """2187 — Geeft op tijd een waarschuwing vóór een schijf onbetrouwbaar wordt.

    WAT: waarschuwt met een vervangingsadvies zodra een schijf aan vervanging toe is,
    en noemt daarbij een voorspeld moment als dat er is.
    HOE: het advies komt uit :func:`opslag.drive_health.vervangingsadvies`, zodat de
    grens voor slijtage, draaiuren en temperatuur overal dezelfde is. Is er een
    ``voorspelling`` van :func:`slijtage_voorspellen` bij, dan wordt die datum
    meegenomen. Zonder aanleiding klinkt de melding rustig.
    """
    advies, reden = drive_health.vervangingsadvies(stand or {})
    datum = (voorspelling or {}).get("voorspeld_datum")
    if advies == "nu":
        status = "waarschuwing"
        melding = "Gebruik deze schijf niet meer voor nieuwe opnames; vervang hem."
    elif advies == "binnenkort":
        status = "waarschuwing"
        melding = "Plan vervanging van deze schijf binnenkort in."
    elif advies == "onbekend":
        status = "niet vast te stellen"
        melding = "Er zijn geen schijfgegevens om een waarschuwing op te baseren."
    else:
        status = "goed"
        melding = "Nog geen aanleiding om te waarschuwen."
    if datum:
        melding = melding.rstrip(".") + f"; verwachte grens rond {datum}."
    return _uitkomst(2187, status, [f"advies: {advies}", reden or "geen aanleiding"],
                     reden, advies=advies, melding=melding, verwachte_datum=datum)


# --------------------------------------------------------------------------
# 2188 — Schijfvervanging plannen
# --------------------------------------------------------------------------

def schijfvervanging_plannen(stand: dict, *, voorspelling: dict | None = None,
                             venster_dagen: int = 30) -> dict:
    """2188 — Stelt voor wanneer een schijf het beste vervangen kan worden.

    WAT: kiest een moment voor de vervanging: ``nu``, ``binnen het venster`` (met
    aantal dagen), of ``nog niet``.
    HOE: het advies komt uit :func:`opslag.drive_health.vervangingsadvies`. Is er een
    voorspelling van :func:`slijtage_voorspellen`, dan bepaalt die het aantal dagen
    tot de grens; anders wordt het opgegeven venster gebruikt. Er wordt geen datum
    verzonnen als er geen aanleiding is.
    """
    advies, reden = drive_health.vervangingsadvies(stand or {})
    datum = (voorspelling or {}).get("voorspeld_datum")
    dagen = (voorspelling or {}).get("dagen_tot_grens")
    if advies == "nu":
        return _uitkomst(2188, "nu", [f"advies: {advies}", reden],
                         "Vervang deze schijf nu voordat hij onbetrouwbaar wordt; "
                         "gebruik hem niet meer voor nieuwe opnames.",
                         advies=advies, moment="nu", datum=datum)
    if advies in ("binnenkort", "onbekend"):
        when = (f"binnen {dagen:.0f} dagen" if isinstance(dagen, (int, float))
                else f"binnen {venster_dagen} dagen")
        return _uitkomst(2188, "plannen", [f"advies: {advies}", reden,
                                           f"venster {venster_dagen} dagen"],
                         f"Plan de vervanging {when}"
                         + (f" (verwachte grens rond {datum})" if datum else "") + ".",
                         advies=advies, moment=when, datum=datum, venster_dagen=venster_dagen)
    return _uitkomst(2188, "geen_aanleiding", [f"advies: {advies}", reden],
                     "Er is nog geen aanleiding om deze schijf in te plannen.",
                     advies=advies, moment=None, datum=datum)


# --------------------------------------------------------------------------
# 2189 — Beschikbare ruimte per schijf
# --------------------------------------------------------------------------

def beschikbare_ruimte_per_schijf(paden, *, ruimte: Callable = shutil.disk_usage,
                                  waarschuw_bij_procent: float = 90.0) -> dict:
    """2189 — Toont per schijf de vrije ruimte en waarschuwt ruim voordat hij vol loopt.

    WAT: leest van elke schijf het totale, het gebruikte en het vrije aantal bytes en
    waarschuwt als het gebruik boven ``waarschuw_bij_procent`` komt.
    HOE: de ruimte komt van :func:`shutil.disk_usage` op het opgegeven pad (het echte
    besturingssysteem), tenzij een andere ``ruimte``-functie is meegegeven. Is een pad
    niet te lezen, dan wordt dat met de reden gemeld. Voor de vraag of een ingest nog
    past is er :func:`opslag.herstel.past_de_ingest`.
    """
    paden = [paden] if isinstance(paden, (str, Path)) else list(paden or [])
    regels: list[dict] = []
    vol: list[str] = []
    for pad in paden:
        try:
            gebruik = ruimte(str(pad))
            totaal, gebruikt, vrij = int(gebruik[0]), int(gebruik[1]), int(gebruik[2])
        except (OSError, ValueError, IndexError) as fout:
            regels.append({"pad": str(pad), "bekend": False, "reden": str(fout)})
            continue
        procent = (gebruikt / totaal * 100.0) if totaal else 0.0
        te_vol = procent >= float(waarschuw_bij_procent)
        if te_vol:
            vol.append(str(pad))
        regels.append({"pad": str(pad), "bekend": True, "totaal_bytes": totaal,
                       "gebruikt_bytes": gebruikt, "vrij_bytes": vrij,
                       "gebruikt_procent": round(procent, 1), "te_vol": te_vol})
    if not regels:
        return _uitkomst(2189, "niet vast te stellen", ["geen schijven opgegeven"],
                         "Er zijn geen schijven opgegeven om te bekijken.", schijven=regels)
    if vol:
        return _uitkomst(2189, "waarschuwing", regels,
                         f"Bijna vol (grens {waarschuw_bij_procent:.0f} procent): " +
                         ", ".join(vol) + ". Maak ruimte vrij voordat je verder innamet.",
                         schijven=regels, te_vol=vol,
                         waarschuw_bij_procent=waarschuw_bij_procent)
    return _uitkomst(2189, "goed", regels,
                     "Geen enkele schijf loopt gevaar vol te raken.",
                     schijven=regels, te_vol=[], waarschuw_bij_procent=waarschuw_bij_procent)


# --------------------------------------------------------------------------
# 2190 — Groei per draaidag bewaken
# --------------------------------------------------------------------------

def groei_per_draaidag_bewaken(dagen) -> dict:
    """2190 — Meet hoeveel ruimte een gemiddelde draaidag kost, om opslag te plannen.

    WAT: vat de opgenomen omvang per draaidag samen tot een gemiddelde per dag, met
    de grootste en de kleinste dag erbij.
    HOE: ``dagen`` is een lijst met ``{dag, bytes}``. Alleen dagen met een getal voor
    de bytes tellen mee. Er wordt niets geschat als er geen dag bruikbaar is; het
    gemiddelde is een echt rekenkundig gemiddelde over de aangeleverde dagen.
    """
    dagtotalen: list[tuple[str, int]] = []
    for regel in dagen or []:
        if not isinstance(regel, dict):
            continue
        waarde = _als_getal(regel.get("bytes"))
        if waarde is None:
            continue
        dagtotalen.append((str(regel.get("dag", "?")), int(waarde)))
    if not dagtotalen:
        return _uitkomst(2190, "niet vast te stellen", ["geen bruikbare draaidagen"],
                         "Er zijn geen draaidagen met een volume aangeleverd; er valt "
                         "geen gemiddelde te bepalen.", gemiddelde_bytes=None, aantal=0)
    totalen = [b for _d, b in dagtotalen]
    gemiddelde = sum(totalen) / len(totalen)
    grootste = max(dagtotalen, key=lambda kv: kv[1])
    kleinste = min(dagtotalen, key=lambda kv: kv[1])
    return _uitkomst(2190, "gemeten",
                     [f"{len(dagtotalen)} draaidag(en)",
                      f"gemiddeld {_ruimte(gemiddelde)} per dag",
                      f"grootste {grootste[0]}: {_ruimte(grootste[1])}"],
                     "", gemiddelde_bytes=round(gemiddelde),
                     aantal=len(dagtotalen),
                     grootste_dag={"dag": grootste[0], "bytes": grootste[1]},
                     kleinste_dag={"dag": kleinste[0], "bytes": kleinste[1]})


# --------------------------------------------------------------------------
# 2191 — Belasting verdelen over schijven
# --------------------------------------------------------------------------

def belasting_verdelen_over_schijven(schijven, te_kopieren_bytes: int, *,
                                     marge_bytes: int = 0) -> dict:
    """2191 — Verdeelt de inname over meerdere schijven zodat geen enkele te zwaar wordt belast.

    WAT: rekent uit hoeveel bytes naar elke schijf gaan, naar rato van de vrije
    ruimte, met een plafond per schijf.
    HOE: ``schijven`` is een lijst met ``{naam, vrij_bytes}``. Eerst wordt gekeken of
    het totaal nog past (via :func:`opslag.herstel.past_de_ingest`); past het niet,
    dan is de status ``afwijking`` met het tekort. Past het wel, dan wordt het aantal
    te kopiëren bytes naar rato van de vrije ruimte verdeeld, nooit meer dan een
    schijf vrij heeft. Er wordt geen schijf met nul vrije ruimte ingepland.
    """
    genoemd = []
    for schijf in schijven or []:
        naam = str(schijf.get("naam") or schijf.get("pad") or "?")
        vrij = max(0, int(_als_getal(schijf.get("vrij_bytes")) or 0))
        genoemd.append({"naam": naam, "vrij_bytes": vrij})
    genoemd.sort(key=lambda s: s["vrij_bytes"], reverse=True)
    totaal_vrij = sum(s["vrij_bytes"] for s in genoemd)
    if not genoemd or totaal_vrij <= 0:
        return _uitkomst(2191, "niet vast te stellen", ["geen schijf met vrije ruimte"],
                         "Er is geen schijf met vrije ruimte opgegeven; de inname kan "
                         "niet verdeeld worden.", verdeling={}, marge_bytes=marge_bytes)
    pas = past_de_ingest(totaal_vrij, te_kopieren_bytes, marge_bytes=marge_bytes)
    if not pas["past"]:
        return _uitkomst(2191, "afwijking",
                         [f"nodig {_ruimte(pas['nodig_bytes'])}",
                          f"vrij {_ruimte(totaal_vrij)}",
                          f"tekort {_ruimte(pas['tekort_bytes'])}"],
                         pas["advies"], verdeling={}, marge_bytes=marge_bytes)
    nodig = pas["nodig_bytes"]
    verdeling = {s["naam"]: 0 for s in genoemd}
    rest = nodig
    while rest > 0:
        actief = [s for s in genoemd if verdeling[s["naam"]] < s["vrij_bytes"]]
        if not actief:
            break
        aandeel = rest / len(actief)
        voortgang = False
        for s in actief:
            ruimte = s["vrij_bytes"] - verdeling[s["naam"]]
            bij = min(ruimte, max(1, int(aandeel)))
            verdeling[s["naam"]] += bij
            rest -= bij
            voortgang = True
            if rest <= 0:
                break
        if not voortgang:
            break
    plan = [{"naam": s["naam"], "bytes": verdeling[s["naam"]],
             "vrij_bytes": s["vrij_bytes"]} for s in genoemd]
    return _uitkomst(2191, "verdeeld",
                     [f"{_ruimte(nodig)} over {len(plan)} schijf/schijven",
                      f"totaal vrij {_ruimte(totaal_vrij)}"],
                     "", verdeling=verdeling, plan=plan, nodig_bytes=nodig,
                     marge_bytes=marge_bytes)


# --------------------------------------------------------------------------
# 2192 — Twee schijven als paar
# --------------------------------------------------------------------------

def _kopie_status(bron_inhoud: dict, doel: str | Path, *, algoritme: str) -> dict:
    """Hoe compleet staat de broninhoud op één doelschijf?

    Geeft de bestanden die goed staan, ontbreken of afwijken, plus of de kopie
    compleet is. De controlesom wordt alleen berekend als de grootte al klopt.
    """
    goed, ontbreekt, wijkt_af = [], [], []
    for rel, (grootte, digest) in bron_inhoud.items():
        tegenspeler = Path(doel) / rel
        if not tegenspeler.is_file():
            ontbreekt.append(rel)
            continue
        if (not _leesbaar(tegenspeler) or tegenspeler.stat().st_size != grootte
                or digest_van(tegenspeler, algoritme) != digest):
            wijkt_af.append(rel)
        else:
            goed.append(rel)
    return {"doel": str(doel), "goed": goed, "ontbreekt": ontbreekt, "wijkt_af": wijkt_af,
            "compleet": not ontbreekt and not wijkt_af, "aantal": len(bron_inhoud)}


def twee_schijven_als_paar(bron: str | Path, schijf_a: str | Path, schijf_b: str | Path, *,
                           algoritme: str = "sha256") -> dict:
    """2192 — Behandelt twee schijven als paar, zodat er altijd een tweede kopie is.

    WAT: controleert dat de inhoud van ``bron`` volledig op zowel ``schijf_a`` als
    ``schijf_b`` staat, zodat het wegvallen van één schijf de inname niet kost.
    HOE: van de bron wordt per bestand de grootte en de controlesom bepaald
    (:func:`inname.verificatie.digest_van`); die worden op beide doelschijven
    nagerekend. Is de bron leeg, dan is er niets te paren en dat wordt gezegd. Staat
    op één van beide iets niet of wijkt het af, dan is het paar niet compleet.
    """
    bron, schijf_a, schijf_b = Path(bron), Path(schijf_a), Path(schijf_b)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen bronmap")
    bron_inhoud = _schijf_inhoud(bron)
    if not bron_inhoud:
        return _uitkomst(2192, "niet vast te stellen", ["de bronmap is leeg"],
                         "De bron is leeg; er valt geen tweede kopie van te maken.",
                         paar={})
    a = _kopie_status(bron_inhoud, schijf_a, algoritme=algoritme)
    b = _kopie_status(bron_inhoud, schijf_b, algoritme=algoritme)
    compleet = a["compleet"] and b["compleet"]
    status = "goed" if compleet else "afwijking"
    return _uitkomst(2192, status,
                     [f"schijf A: {len(a['goed'])} van {a['aantal']} goed",
                      f"schijf B: {len(b['goed'])} van {b['aantal']} goed"],
                     ("Beide schijven hebben een volledige kopie; het paar is compleet."
                      if compleet else
                      "Het paar is niet compleet: minstens één schijf mist of wijkt af."),
                     paar={"A": a, "B": b}, compleet=compleet, algoritme=algoritme)


# --------------------------------------------------------------------------
# 2193 — Schijfstatus in één overzicht
# --------------------------------------------------------------------------

def schijfstatus_in_een_overzicht(paden, *,
                                  lezer: Callable = drive_health.lees_schijfstand) -> dict:
    """2193 — Toont in één blik de stand van alle aangesloten schijven.

    WAT: bundelt per schijf het advies en de waarschuwingen in één overzicht.
    HOE: gebruikt :func:`opslag.drive_health.schijfcontrole`, zodat dit overzicht
    exact dezelfde adviezen geeft als de controle vóór de ingest. Zijn er geen
    schijven, dan is het overzicht leeg met een reden in plaats van "alles in orde".
    """
    paden = [paden] if isinstance(paden, (str, Path)) else list(paden or [])
    if not paden:
        return _uitkomst(2193, "niet vast te stellen", ["geen schijven opgegeven"],
                         "Er zijn geen schijven om te tonen.", schijven=[])
    rapport = drive_health.schijfcontrole(paden, lezer=lezer)
    schijven = rapport.get("schijven", [])
    adviezen = [s.get("advies") for s in schijven]
    waarschuwingen = rapport.get("warnings", [])
    onbekend = adviezen.count("onbekend")
    if onbekend == len(schijven):
        status = "niet vast te stellen"
    elif waarschuwingen:
        status = "waarschuwing"
    else:
        status = "goed"
    return _uitkomst(2193, status,
                     [f"{len(schijven)} schijf/schijven",
                      f"{len(waarschuwingen)} waarschuwing(en)"],
                     (waarschuwingen[0] if waarschuwingen else
                      ("Een of meer schijven zijn niet te lezen." if status != "goed"
                       else "Alle schijven staan er goed op.")),
                     schijven=schijven, waarschuwingen=waarschuwingen,
                     gecontroleerd=rapport.get("checked_utc"))


# --------------------------------------------------------------------------
# 2194, 2195 — Leessnelheid en schrijfsnelheid testen
# --------------------------------------------------------------------------

def leessnelheid_testen(map_: str | Path, *, grootte_bytes: int = 1024 * 1024,
                        meting: Callable = snelheidsmeting) -> dict:
    """2194 — Meet de werkelijke leessnelheid van een schijf met een korte test.

    WAT: meet met een klein proefbestand hoe snel de schijf leest en geeft het aantal
    MB per seconde terug.
    HOE: de test komt uit :func:`opslag.kwaliteit.snelheidsmeting` (die schrijft een
    proefbestand, wacht op de schijf en leest het terug; het proefbestand wordt
    opgeruimd). De meetwaarde ``lezen_mbps`` wordt hier overgenomen. Is de map niet te
    gebruiken, dan wordt dat als ``niet vast te stellen`` gemeld in plaats van gegokt.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        return _uitkomst(2194, "niet vast te stellen", [f"{map_} is geen map"],
                         "De schijf om te testen is er niet; er is niets gemeten.")
    try:
        uitkomst = meting(map_, grootte_bytes=int(grootte_bytes))
    except OSError as fout:
        return _uitkomst(2194, "niet vast te stellen", [str(fout)],
                         "De leestest kon niet worden uitgevoerd.")
    mbps = _als_getal(uitkomst.get("lezen_mbps"))
    return _uitkomst(2194, "gemeten",
                     [f"{uitkomst.get('bytes')} bytes gelezen",
                      f"lezen {mbps} MB/s"],
                     "", lezen_mbps=mbps, schrijven_mbps=_als_getal(uitkomst.get("schrijven_mbps")),
                     map=map_.as_posix())


def schrijfsnelheid_testen(map_: str | Path, *, grootte_bytes: int = 1024 * 1024,
                           meting: Callable = snelheidsmeting) -> dict:
    """2195 — Meet de werkelijke schrijfsnelheid met een korte test.

    WAT: meet met een klein proefbestand hoe snel de schijf schrijft en geeft het
    aantal MB per seconde terug, zodat een knelpunt vroeg opvalt.
    HOE: de test komt uit :func:`opslag.kwaliteit.snelheidsmeting`; de meetwaarde
    ``schrijven_mbps`` wordt hier overgenomen en het proefbestand wordt opgeruimd.
    Ontbreekt de map, dan blijft de meting ``niet vast te stellen``.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        return _uitkomst(2195, "niet vast te stellen", [f"{map_} is geen map"],
                         "De schijf om te testen is er niet; er is niets gemeten.")
    try:
        uitkomst = meting(map_, grootte_bytes=int(grootte_bytes))
    except OSError as fout:
        return _uitkomst(2195, "niet vast te stellen", [str(fout)],
                         "De schrijftest kon niet worden uitgevoerd.")
    mbps = _als_getal(uitkomst.get("schrijven_mbps"))
    return _uitkomst(2195, "gemeten",
                     [f"{uitkomst.get('bytes')} bytes geschreven",
                      f"schrijven {mbps} MB/s"],
                     "", schrijven_mbps=mbps, lezen_mbps=_als_getal(uitkomst.get("lezen_mbps")),
                     map=map_.as_posix())


# --------------------------------------------------------------------------
# 2196 — Schijf losgeraakt melden
# --------------------------------------------------------------------------

def schijf_losgeraakt_melden(tussenstand, *, aanwezige_schijven: list[str] | None = None) -> dict:
    """2196 — Meldt direct als een schijf tijdens het gebruik losraakt, met hersteladvies.

    WAT: kijkt welke bestemming uit de tussenstand nu niet meer aangesloten is en
    adviseert wat te doen.
    HOE: het echte werk komt uit :func:`opslag.herstel.schijf_losgeraakt_herstel`, dat
    de tussenstand vergelijkt met de lijst van aangesloten schijven. De oorzaak
    waarom een schijf losraakt wordt niet beweerd (zie :data:`NOG_NA_TE_GAAN`); wel
    wordt gemeld dat hij ontbreekt en welke bestanden daar nog moeten.
    """
    plan = schijf_losgeraakt_herstel(tussenstand, aanwezige_schijven=aanwezige_schijven)
    los = plan.get("losgeraakt", [])
    if not los:
        tekst = ("Geen losgeraakte schijf gevonden." if aanwezige_schijven is not None
                 else "De lijst van aangesloten schijven is niet opgenomen; er kan niets "
                      "over een losgeraakte schijf gezegd worden.")
        status = "goed" if aanwezige_schijven is not None else "niet vast te stellen"
        return _uitkomst(2196, status, plan.get("niet_te_controleren", []) or [tekst],
                         tekst, losgeraakt=[], plan=plan)
    open_bestanden = {doel: vak["aantal_open"]
                      for doel, vak in plan.get("per_bestemming", {}).items()
                      if doel in los}
    return _uitkomst(2196, "waarschuwing",
                     [f"losgeraakt: {', '.join(los)}",
                      f"open bestanden: {open_bestanden}"],
                     "Sluit de schijf aan en kopieer de openstaande bestanden bij; "
                     "de oorzaak van het losraken is niet vast te stellen.",
                     losgeraakt=los, open_bestanden=open_bestanden, plan=plan)


# --------------------------------------------------------------------------
# 2197 — Herstel na schijfverlies
# --------------------------------------------------------------------------

def herstel_na_schijfverlies(tussenstand, *, aanwezige_schijven: list[str] | None = None,
                             verwacht: list[str] | None = None) -> dict:
    """2197 — Werkwijze om een inname te herstellen als een doelschijf onverwacht uitvalt.

    WAT: zet op een rij wat al klaar is, wat op de uitgevallen schijf nog ontbreekt en
    waar de inname hervat wordt.
    HOE: de openstaande bestanden komen uit
    :func:`opslag.herstel.schijf_losgeraakt_herstel`, het hervatpunt en het
    onbetrouwbare laatste bestand uit :func:`opslag.herstel.herstelplan_stroomuitval`.
    Beide zijn de bestaande, getoetste functies uit groep Q. Is er geen tussenstand,
    dan is er niets te hervatten en dat wordt gezegd.
    """
    regels = tussenstand
    if isinstance(tussenstand, (str, Path)) and not Path(tussenstand).is_file():
        return _uitkomst(2197, "geen_tussenstand", [f"geen journaal op {tussenstand}"],
                         "Er is geen tussenstand om te herstellen; begin opnieuw of kies "
                         "het juiste journaal.", hervat_bij=None, stappen=[])
    plan = schijf_losgeraakt_herstel(tussenstand, aanwezige_schijven=aanwezige_schijven)
    herstel = herstelplan_stroomuitval(regels, verwacht=verwacht)
    los = plan.get("losgeraakt", [])
    stappen = [
        "1. Sluit de uitgevallen schijf weer aan en wacht tot hij herkend is.",
        "2. Vergelijk de bestandslijst op de schijf met wat er al gekopieerd is.",
        "3. Hervat de inname op het aangewezen bestand; betrouw het laatst "
        "geschreven bestand niet.",
    ]
    if los:
        stappen.insert(1, f"Ontbrekende bestemming(en): {', '.join(los)}; kopieer de "
                          "openstaande bestanden daarheen.")
    return _uitkomst(2197, "herstelplan",
                     [f"losgeraakt: {los or 'geen'}",
                      f"hervat bij {herstel.get('hervat_bij')}",
                      f"{len(herstel.get('klaar', []))} bestand(en) klaar"],
                     "Volg de stappen; het laatst geschreven bestand wordt opnieuw "
                     "gedaan omdat het niet heel is.",
                     plan=plan, herstel=herstel, stappen=stappen,
                     hervat_bij=herstel.get("hervat_bij"))


# --------------------------------------------------------------------------
# 2198 — Twee schijven vergelijken
# --------------------------------------------------------------------------

def twee_schijven_vergelijken(schijf_a: str | Path, schijf_b: str | Path, *,
                              algoritme: str = "sha256") -> dict:
    """2198 — Vergelijkt de inhoud van twee doelschijven om te zien of ze identiek zijn.

    WAT: loopt beide schijven na op naam, grootte en controlesom en meldt wat alleen
    op A staat, wat alleen op B staat en wat afwijkt.
    HOE: van beide mappen wordt per bestand de grootte en de SHA-256 bepaald
    (:func:`inname.verificatie.digest_van`). De sleutels staan met ``/`` (``as_posix``),
    zodat de vergelijking op Windows en Linux hetzelfde werkt. Zijn beide mappen leeg,
    dan is er niets te vergelijken en dat wordt gezegd.
    """
    a_inhoud = _schijf_inhoud(schijf_a) if Path(schijf_a).is_dir() else None
    b_inhoud = _schijf_inhoud(schijf_b) if Path(schijf_b).is_dir() else None
    if a_inhoud is None or b_inhoud is None:
        ontbreekt = "A" if a_inhoud is None else "B"
        return _uitkomst(2198, "niet vast te stellen",
                         [f"schijf {ontbreekt} is geen leesbare map"],
                         f"Schijf {ontbreekt} is niet gevonden; er valt niets te "
                         "vergelijken.", gelijk=False)
    alle = sorted(set(a_inhoud) | set(b_inhoud))
    if not alle:
        return _uitkomst(2198, "niet vast te stellen", ["beide schijven zijn leeg"],
                         "Beide schijven bevatten geen bestanden; er valt niets te "
                         "vergelijken.", gelijk=False)
    alleen_a, alleen_b, wijkt_af = [], [], []
    for rel in alle:
        in_a, in_b = a_inhoud.get(rel), b_inhoud.get(rel)
        if in_b is None:
            alleen_a.append(rel)
        elif in_a is None:
            alleen_b.append(rel)
        elif in_a != in_b:
            wijkt_af.append(rel)
    gelijk = not alleen_a and not alleen_b and not wijkt_af
    return _uitkomst(2198, "goed" if gelijk else "afwijking",
                     [f"{len(alle)} bestand(en) bekeken",
                      f"{len(alleen_a)} alleen op A, {len(alleen_b)} alleen op B, "
                      f"{len(wijkt_af)} wijkt af"],
                     ("De twee schijven zijn identiek." if gelijk else
                      "De twee schijven verschillen; zie de regels per bestand."),
                     gelijk=gelijk, alleen_op_a=alleen_a, alleen_op_b=alleen_b,
                     wijkt_af=wijkt_af, algoritme=algoritme)


# --------------------------------------------------------------------------
# 2199 — Kabel en poort controleren
# --------------------------------------------------------------------------

def kabel_en_poort_controleren(map_: str | Path, *, verwachte_mbps: float | None = None,
                               marge: float = 0.8,
                               meting: Callable = snelheidsmeting,
                               grootte_bytes: int = 1024 * 1024) -> dict:
    """2199 — Meet of kabel en poort de verwachte snelheid halen en niet stilletjes vertragen.

    WAT: meet de lees- en schrijfsnelheid en vergelijkt die met een verwachte waarde.
    HOE: de meting komt uit :func:`opslag.kwaliteit.snelheidsmeting`. Zonder
    ``verwachte_mbps`` is er niets om tegen te vergelijken en wordt dat gezegd (zie
    :data:`NOG_NA_TE_GAAN`); met een verwachte waarde geldt ``marge`` (standaard 80
    procent) als ondergrens voor de leessnelheid. Er wordt geen norm verzonnen.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        return _uitkomst(2199, "niet vast te stellen", [f"{map_} is geen map"],
                         "De schijf om te testen is er niet; er is niets gemeten.")
    try:
        uitkomst = meting(map_, grootte_bytes=int(grootte_bytes))
    except OSError as fout:
        return _uitkomst(2199, "niet vast te stellen", [str(fout)],
                         "De snelheidstest kon niet worden uitgevoerd.")
    lezen = _als_getal(uitkomst.get("lezen_mbps"))
    schrijven = _als_getal(uitkomst.get("schrijven_mbps"))
    bewijs = [f"lezen {lezen} MB/s", f"schrijven {schrijven} MB/s"]
    if verwachte_mbps is None:
        return _uitkomst(2199, "niet vast te stellen", bewijs,
                         _reden("2199 — of een kabel of poort stilletjes vertraagt "
                                "zonder vergelijking"),
                         lezen_mbps=lezen, schrijven_mbps=schrijven, verwachte_mbps=None)
    grens = float(verwachte_mbps) * float(marge)
    traag = lezen is not None and lezen < grens
    bewijs.append(f"verwacht ten minste {grens:.1f} MB/s (verwachte {verwachte_mbps} MB/s "
                  f"maal marge {marge})")
    return _uitkomst(2199, "waarschuwing" if traag else "goed", bewijs,
                     ("De gemeten leessnelheid blijft onder de verwachting; controleer "
                      "de kabel en de poort." if traag else
                      "De kabel en poort halen de verwachte snelheid."),
                     lezen_mbps=lezen, schrijven_mbps=schrijven,
                     verwachte_mbps=float(verwachte_mbps), traag=traag)


# --------------------------------------------------------------------------
# 2200 — Schijfwissel registreren
# --------------------------------------------------------------------------

def schijfwissel_registreren(schijf: str, reden: str, *, logboek_pad: str | Path,
                             moment: str | None = None, vervanger: str = "") -> dict:
    """2200 — Legt het wisselen van een schijf met tijdstip en reden in het logboek vast.

    WAT: schrijft één regel in het wissellogboek met de oude schijf, de reden, de
    vervanger (als die er is) en het moment.
    HOE: het logboek is een JSONL-bestand dat met :func:`_bijschrijven` wordt
    aangevuld, zodat een half record de rest niet onleesbaar maakt. Een lege reden
    wordt geweigerd: een wissel zonder reden is geen registratie waard.
    """
    if not str(schijf).strip():
        return _uitkomst(2200, "geweigerd", ["geen schijf opgegeven"],
                         "Zonder schijf is er niets te registreren.", regel=None)
    if not str(reden).strip():
        return _uitkomst(2200, "geweigerd", [f"schijf {schijf}"],
                         "Zonder reden is de wissel niet te verantwoorden; geef een "
                         "reden mee.", regel=None)
    regel = {"schijf": str(schijf), "vervanger": str(vervanger),
             "reden": str(reden), "moment": moment or _nu()}
    _bijschrijven(logboek_pad, regel)
    return _uitkomst(2200, "geregistreerd",
                     [f"schijf {schijf} gewisseld", f"moment {regel['moment']}"],
                     "", regel=regel, logboek=str(logboek_pad), aantal=len(_lees_regels(logboek_pad)))


# --------------------------------------------------------------------------
# De optietabel en de beschrijving
# --------------------------------------------------------------------------

#: De twintig opties van groep DH, met per optie het nummer, de titel en de functie
#: die het echte werk doet. ``nummer`` is het nummer in het 3000-boek (2181-2200).
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2181, "Gezondheid van SSD's meten", "gezondheid_ssds_meten"),
    (2182, "Schijftemperatuur bewaken", "schijftemperatuur_bewaken"),
    (2183, "Uren en leesvolume tonen", "uren_en_leesvolume_tonen"),
    (2184, "Geschreven volume per schijf", "geschreven_volume_per_schijf"),
    (2185, "Slijtage voorspellen", "slijtage_voorspellen"),
    (2186, "Voorspelde levensduur", "voorspelde_levensduur"),
    (2187, "Waarschuwing bij einde leven", "waarschuwing_bij_einde_leven"),
    (2188, "Schijfvervanging plannen", "schijfvervanging_plannen"),
    (2189, "Beschikbare ruimte per schijf", "beschikbare_ruimte_per_schijf"),
    (2190, "Groei per draaidag bewaken", "groei_per_draaidag_bewaken"),
    (2191, "Belasting verdelen over schijven", "belasting_verdelen_over_schijven"),
    (2192, "Twee schijven als paar", "twee_schijven_als_paar"),
    (2193, "Schijfstatus in één overzicht", "schijfstatus_in_een_overzicht"),
    (2194, "Leessnelheid testen", "leessnelheid_testen"),
    (2195, "Schrijfsnelheid testen", "schrijfsnelheid_testen"),
    (2196, "Schijf losgeraakt melden", "schijf_losgeraakt_melden"),
    (2197, "Herstel na schijfverlies", "herstel_na_schijfverlies"),
    (2198, "Twee schijven vergelijken", "twee_schijven_vergelijken"),
    (2199, "Kabel en poort controleren", "kabel_en_poort_controleren"),
    (2200, "Schijfwissel registreren", "schijfwissel_registreren"),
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
    regels = ["Schijven en gezondheid (3000-boek DH, 2181-2200)", ""]
    for nummer, titel, functienaam in OPTIES:
        regels.append(f"{nummer:>4}  {titel:<34} {functienaam}")
    regels += ["", "Wat de software niet zelf kan vaststellen:"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)


__all__ = [
    "NOG_NA_TE_GAAN", "OPTIES",
    "gezondheid_ssds_meten", "schijftemperatuur_bewaken", "uren_en_leesvolume_tonen",
    "geschreven_volume_per_schijf", "slijtage_voorspellen", "voorspelde_levensduur",
    "waarschuwing_bij_einde_leven", "schijfvervanging_plannen",
    "beschikbare_ruimte_per_schijf", "groei_per_draaidag_bewaken",
    "belasting_verdelen_over_schijven", "twee_schijven_als_paar",
    "schijfstatus_in_een_overzicht", "leessnelheid_testen", "schrijfsnelheid_testen",
    "schijf_losgeraakt_melden", "herstel_na_schijfverlies", "twee_schijven_vergelijken",
    "kabel_en_poort_controleren", "schijfwissel_registreren", "tabel", "beschrijf",
]
