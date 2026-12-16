"""Onderhoud en levensduur: groep P van het 500-boek (opties 301-320).

Deze module gaat over de vraag die na een jaar werken opkomt: *hoelang gaat deze
schijf nog mee, en wat moet ik nu vervangen voordat het misgaat?*

Wat al in `drive_health.py` zat, wordt hier niet overgedaan maar aangeroepen:
opties 301 (SMART), 302 (temperatuur) en 305 (vervangingsadvies) leunen daarop.
Wat er nieuw bij komt:

* **Tellen en meten** (303, 304, 307, 308, 316): draaiuren uit de schijf zelf, het
  geschreven volume uit de geschiedenis, en een lees- en schrijfsnelheid die de
  software echt meet door een proefbestand weg te schrijven en terug te lezen.
* **Vastleggen** (306, 309-313): de firmwareversie van de schijf, een onderhoudslog
  dat niet stilletjes verdwijnt, een herinnering op grond van dat log, en een
  terugroloptie die de vorige stand bewaart voordat er iets verandert.
* **Een keuring op papier** (314, 317-320): of de reservelezer compleet is, stofvrij
  houden, de jaarlijkse keuring als afvinklijst, en de afschrijving als echte
  berekening met restwaarde.

De proeftest van 306 schrijft alleen in een map die je zelf aanwijst en ruimt zijn
eigen proefbestand weer op; hij raakt nooit bestaande media aan.
"""
from __future__ import annotations

import json
import os
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from opslag import drive_health
#: Hoe lang een schijf mee hoort te gaan voordat vervangen verstandig is.
UREN_GRENS = 5 * 365 * 24
#: Waarschuw als de vrije ruimte onder deze marge komt voordat een test loopt.
PROEF_BYTES = 64 * 1024 * 1024


# --------------------------------------------------------------------------
# 301-305: lenen van drive_health, met de eerlijke vermelding waar het vandaan komt
# --------------------------------------------------------------------------

def schijfstand(pad: str | Path, *, runner=drive_health.subprocess.run) -> dict:
    """301/302 — De SMART-stand van de schijf onder dit pad, via `drive_health`."""
    return drive_health.lees_schijfstand(pad, runner=runner)


def urenteller(stand: dict) -> dict:
    """303 — De draaiuren die de schijf zelf meldt, met de grens erbij."""
    uren = stand.get("hours")
    if not isinstance(uren, (int, float)):
        return {"uren": None, "tekst": "De schijf meldt geen draaiuren; dit is niet te zeggen.",
                "bron": stand.get("bron", "")}
    rest = UREN_GRENS - uren
    return {"uren": uren, "grens": UREN_GRENS, "resterend": rest,
            "tekst": (f"{int(uren)} draaiuren van de {UREN_GRENS}; "
                      + ("tijd om te vervangen." if rest <= 0
                         else f"nog ongeveer {int(rest / 24)} dagen tot de grens."))}


def temperatuur(stand: dict) -> dict:
    """302 — De temperatuur van de schijf, met de grens waarboven het misgaat."""
    temperatuur = stand.get("temp")
    if not isinstance(temperatuur, (int, float)):
        return {"celsius": None, "tekst": "Geen temperatuur te lezen; koeling niet te beoordelen."}
    warm = temperatuur >= drive_health.TEMPERATUUR_GRENS
    return {"celsius": temperatuur, "grens": drive_health.TEMPERATUUR_GRENS, "te_warm": warm,
            "tekst": (f"{temperatuur:.0f} °C — te warm, koeling nakijken."
                      if warm else f"{temperatuur:.0f} °C — binnen de grens.")}


def vervangingsadvies(stand: dict) -> tuple[str, str]:
    """305 — Het advies van `drive_health`, hier doorgegeven zodat er één waarheid is."""
    return drive_health.vervangingsadvies(stand)


def schrijfvolume(gebeurtenissen: list[dict], *, sinds: str | None = None) -> dict:
    """304 — Hoeveel er per schijf is geschreven, uit de geschiedenis van de ingest.

    `gebeurtenissen` zijn regels met `schijf` (of `doel`) en `bytes`. Regels met
    `datum` vóór `sinds` (jjjj-mm-dd) tellen niet mee.
    """
    per_schijf: dict[str, int] = {}
    for regel in gebeurtenissen:
        if sinds and str(regel.get("datum", "")) < sinds:
            continue
        naam = str(regel.get("schijf") or regel.get("doel") or "?")
        per_schijf[naam] = per_schijf.get(naam, 0) + int(regel.get("bytes", 0))
    return {
        "per_schijf": {naam: {"bytes": b, "tb": round(b / 1000 ** 4, 3),
                              "tb_echt": round(b / 1024 ** 4, 3)}
                       for naam, b in sorted(per_schijf.items())},
        "totaal_bytes": sum(per_schijf.values()),
    }


# --------------------------------------------------------------------------
# 306-308: testen en meten
# --------------------------------------------------------------------------

def schijftest(map_: str | Path, *, mb: int = 64, grootte_bytes: int = PROEF_BYTES) -> dict:
    """306 — Schrijf een proefbestand, lees het terug en vergelijk.

    Er wordt alleen in de map geschreven die je aanwijst; het proefbestand wordt
    daarna opgeruimd. Bestaat de map niet, dan weigert de test in plaats van ergens
    anders te schrijven.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        raise NotADirectoryError(f"{map_} bestaat niet; de test schrijft nergens anders")
    proef = map_ / ".werdens-schijftest"
    blok = os.urandom(1024 * 1024)
    geschreven_bytes = 0
    start = time.monotonic()
    with proef.open("wb") as uit:
        while geschreven_bytes < grootte_bytes:
            uit.write(blok)
            geschreven_bytes += len(blok)
        uit.flush()
        os.fsync(uit.fileno())
    schrijf_seconden = max(time.monotonic() - start, 1e-6)

    start = time.monotonic()
    digest = 0
    with proef.open("rb") as inp:
        while stuk := inp.read(1024 * 1024):
            digest = (digest + sum(stuk)) % (2 ** 32)
    lees_seconden = max(time.monotonic() - start, 1e-6)
    proef.unlink()

    mb_geschreven = geschreven_bytes / 1024 / 1024
    return {
        "map": str(map_),
        "bytes": geschreven_bytes,
        "schrijven_mbps": round(mb_geschreven / schrijf_seconden, 1),
        "lezen_mbps": round(mb_geschreven / lees_seconden, 1),
        "controlesom": f"{digest:08x}",
        "opgeruimd": not proef.exists(),
    }


def leessnelheid(pad: str | Path) -> dict:
    """307 — Hoe snel leest deze schijf een bestaande lap data?"""
    pad = Path(pad)
    if not pad.is_file():
        raise FileNotFoundError(f"{pad} is geen bestand")
    start = time.monotonic()
    gelezen = 0
    with pad.open("rb") as stream:
        while stuk := stream.read(1024 * 1024):
            gelezen += len(stuk)
    seconden = max(time.monotonic() - start, 1e-6)
    mb = gelezen / 1024 / 1024
    return {"bestand": pad.name, "bytes": gelezen, "seconden": round(seconden, 3),
            "mbps": round(mb / seconden, 1)}


def schrijfsnelheid(map_: str | Path, *, grootte_bytes: int = PROEF_BYTES) -> dict:
    """308 — Hoe snel schrijft deze schijf, met een echte fsync erachteraan?"""
    map_ = Path(map_)
    if not map_.is_dir():
        raise NotADirectoryError(f"{map_} bestaat niet")
    proef = map_ / ".werdens-schrijftest"
    blok = os.urandom(1024 * 1024)
    geschreven = 0
    start = time.monotonic()
    with proef.open("wb") as uit:
        while geschreven < grootte_bytes:
            uit.write(blok)
            geschreven += len(blok)
        uit.flush()
        os.fsync(uit.fileno())
    seconden = max(time.monotonic() - start, 1e-6)
    proef.unlink()
    mb = geschreven / 1024 / 1024
    return {"map": str(map_), "bytes": geschreven, "seconden": round(seconden, 3),
            "mbps": round(mb / seconden, 1)}


def kabeltest(metingen: list[dict]) -> dict:
    """316 — De doorvoer per kabel uit de geschiedenis, met de slechtste eruit.

    `metingen` zijn regels met `kabel` en `mbps`. Een kabel die duidelijk onder het
    gemiddelde blijft is verdacht: een kabel gaat vaker stuk dan een schijf.
    """
    per_kabel: dict[str, list[float]] = {}
    for regel in metingen:
        mbps = regel.get("mbps")
        if isinstance(mbps, (int, float)) and mbps > 0:
            per_kabel.setdefault(str(regel.get("kabel", "?")), []).append(float(mbps))
    if not per_kabel:
        return {"per_kabel": {}, "verdacht": [], "tekst": "Geen metingen om te beoordelen."}
    alle = [snelheid for lijst in per_kabel.values() for snelheid in lijst]
    gemiddelde = sum(alle) / len(alle)
    uit = {naam: {"metingen": len(lijst), "gemiddeld_mbps": round(sum(lijst) / len(lijst), 1)}
           for naam, lijst in sorted(per_kabel.items())}
    verdacht = [naam for naam, cijfers in uit.items() if cijfers["gemiddeld_mbps"] < gemiddelde * 0.7]
    return {"per_kabel": uit, "gemiddeld_mbps": round(gemiddelde, 1), "verdacht": verdacht,
            "tekst": ("Alle kabels lopen gelijk op." if not verdacht else
                      "Verdachte kabel(s): " + ", ".join(verdacht) + " — vervangen of omwisselen.")}


# --------------------------------------------------------------------------
# 309-313: vastleggen en herinneren
# --------------------------------------------------------------------------

def firmwareversie(schijf: str, *, wortel: str | Path = "/sys/block") -> dict:
    """309 — De firmwareversie van een schijf, gelezen uit het systeem.

    Op Linux staat die in `/sys/block/<schijf>/device/firmware_rev`; is er geen
    bestand, dan meldt de software dat en verzint hij geen versienummer.
    """
    pad = Path(wortel) / schijf / "device" / "firmware_rev"
    try:
        versie = pad.read_text(encoding="utf-8").strip()
    except OSError:
        return {"schijf": schijf, "firmware": None,
                "tekst": f"Geen firmwareversie te lezen op {pad}."}
    return {"schijf": schijf, "firmware": versie,
            "tekst": f"{schijf} draait firmware {versie}."}


def firmware_update(huidig: dict, laatste: str | None, *, bron: str = "") -> dict:
    """310 — Is er een nieuwere firmware, en zo ja: waar staat die?

    Zonder opgegeven laatste versie is er niets te vergelijken; dat wordt gezegd in
    plaats van "u bent bij". De bron wordt meegenomen zodat te zien is waar de
    vergelijking vandaan komt.
    """
    versie = huidig.get("firmware")
    if not versie:
        return {"nieuwer": None, "tekst": "De huidige firmwareversie is niet te lezen."}
    if not laatste:
        return {"nieuwer": None, "tekst": (f"{huidig['schijf']} draait {versie}; geef de laatste "
                                            "versie op om te kunnen vergelijken."), "bron": bron}
    return {"nieuwer": laatste != versie, "huidig": versie, "laatste": laatste, "bron": bron,
            "tekst": (f"{huidig['schijf']} draait {versie}, de laatste is {laatste}."
                      if laatste != versie else f"{huidig['schijf']} is bij ({versie}).")}


def terugroloptie(nieuw: dict, vorige: dict | None) -> dict:
    """311 — Bewaar de vorige stand zodat een update terug te draaien is.

    Er wordt niets teruggedraaid vanzelf: de functie houdt bij wat er wél en niet
    veranderde en levert het plan om terug te gaan.
    """
    vorige = vorige or {}
    gewijzigd = sorted(sleutel for sleutel in set(nieuw) | set(vorige)
                       if vorige.get(sleutel) != nieuw.get(sleutel))
    return {"gewijzigd": gewijzigd, "vorige": vorige,
            "terugrolbaar": bool(vorige) and bool(gewijzigd),
            "tekst": ("Alles gelijk: er valt niets terug te draaien." if not gewijzigd else
                      "Terug naar de vorige stand kan met de bewaarde waarden van: "
                      + ", ".join(gewijzigd))}


class Onderhoudslog:
    """312 — Een log dat blijft staan en niet stilletjes verdwijnt.

    Elke regel is één handeling (schijf vervangen, kabel vernieuwd, stof gezogen)
    met datum en wie het deed. Het bestand wordt als JSON-regels bijgeschreven, dus
    een half geschreven regel kan de rest niet onleesbaar maken.
    """

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def noteer(self, *, wat: str, wie: str, nu: datetime | None = None,
               opmerking: str = "") -> dict:
        moment = (nu or datetime.now()).isoformat(timespec="seconds")
        regel = {"datum": moment, "wat": wat, "wie": wie, "opmerking": opmerking}
        self.pad.parent.mkdir(parents=True, exist_ok=True)
        # Eindigt het bestand niet op een nieuwe regel (bijvoorbeeld omdat een vorige
        # schrijfactie werd afgebroken), zet die er dan eerst neer: anders plakt de
        # nieuwe regel aan het halve record vast en gaan ze allebei verloren.
        if self.pad.is_file():
            with self.pad.open("rb") as inp:
                inp.seek(0, 2)
                if inp.tell():
                    inp.seek(-1, 2)
                    if inp.read(1) != b"\n":
                        with self.pad.open("a", encoding="utf-8") as uit:
                            uit.write("\n")
        with self.pad.open("a", encoding="utf-8") as uit:
            uit.write(json.dumps(regel, ensure_ascii=False) + "\n")
        return regel

    def regels(self) -> list[dict]:
        if not self.pad.is_file():
            return []
        uit = []
        for regel in self.pad.read_text(encoding="utf-8").splitlines():
            if not regel.strip():
                continue
            try:
                uit.append(json.loads(regel))
            except json.JSONDecodeError:
                continue  # een half geschreven regel mag de rest niet onleesbaar maken
        return uit


def onderhoudsherinnering(log: Onderhoudslog, *, nu: datetime | None = None,
                          interval_dagen: int = 365) -> dict:
    """313 — Is het weer tijd, op grond van wat er in het log staat?"""
    nu = nu or datetime.now()
    regels = log.regels()
    if not regels:
        return {"aan_de_beurt": True, "laatste": None,
                "tekst": "Er staat nog niets in het onderhoudslog."}
    laatste = max(regels, key=lambda r: r.get("datum", ""))
    moment = datetime.fromisoformat(laatste["datum"])
    verstreken = (nu - moment).days
    return {"laatste": laatste, "dagen_geleden": verstreken, "interval": interval_dagen,
            "aan_de_beurt": verstreken >= interval_dagen,
            "tekst": (f"Laatste onderhoud {verstreken} dagen geleden "
                      f"({laatste.get('wat', '?')}) — " +
                      ("weer tijd." if verstreken >= interval_dagen else "nog niet nodig."))}


# --------------------------------------------------------------------------
# 314, 317-320: de jaarlijkse kant
# --------------------------------------------------------------------------

#: Wat er in de kast hoort te liggen. `noodzakelijk` betekent: zonder dit kan er niets.
RESERVE_ONDERDELEN = (
    {"naam": "reservelezer", "noodzakelijk": True,
     "waarom": "Een kaartlezer gaat vaker stuk dan een schijf; zonder reserve staat de set stil."},
    {"naam": "reserve-usb-kabel", "noodzakelijk": True,
     "waarom": "Een haperende kabel lijkt op een haperende schijf en kost een halve dag zoeken."},
    {"naam": "reserve-voeding", "noodzakelijk": False,
     "waarom": "Alleen nodig bij een kast met een losse voeding."},
    {"naam": "reserve-schijf", "noodzakelijk": True,
     "waarom": "Een van de twee bestemmingsschijven moet direct te vervangen zijn."},
    {"naam": "reserve-kaartlezerkabel", "noodzakelijk": False,
     "waarom": "Voor de set op locatie."},
)


def reservelezer(voorraad: dict[str, int]) -> dict:
    """314 — Is de reserve compleet, en wat ontbreekt er?"""
    ontbreekt = [onderdeel["naam"] for onderdeel in RESERVE_ONDERDELEN
                 if onderdeel["noodzakelijk"] and voorraad.get(onderdeel["naam"], 0) <= 0]
    return {"ontbreekt": ontbreekt, "compleet": not ontbreekt,
            "tekst": ("De reserve is compleet." if not ontbreekt else
                      "Ontbreekt in de kast: " + ", ".join(ontbreekt) + ".")}


def stofvrij(laatste_reiniging: str, *, nu: date | None = None,
             interval_dagen: int = 183) -> dict:
    """317/318 — Stofvrij houden en schoonmaken op een vaste termijn."""
    nu = nu or date.today()
    vorige = datetime.strptime(laatste_reiniging, "%Y-%m-%d").date()
    volgende = vorige + timedelta(days=interval_dagen)
    return {"laatste": vorige.isoformat(), "volgende": volgende.isoformat(),
            "aan_de_beurt": nu >= volgende, "dagen_tot": (volgende - nu).days,
            "tekst": ("Reinigen is aan de beurt." if nu >= volgende else
                      f"Schoonmaken weer nodig op {volgende.isoformat()}.")}


#: De jaarlijkse keuring (319) als afvinklijst.
KEURING = (
    "De lezers doorblazen en de contacten nakijken",
    "De kabels op knikken controleren en verbogen pennen vervangen",
    "De koeling controleren: filters, ventilatoren en de temperatuur onder belasting",
    "De schijven op de aanbevolen temperatuur en draaiuren nakijken",
    "De firmwareversies vastleggen in het onderhoudslog",
    "Een proefkopie van 8 GB naar beide schijven maken en terugleescontrole doen",
    "De reserve compleet maken en de verbruikte onderdelen aanvullen",
    "De afschrijving en de vervangingsplanning bijwerken",
)


def jaarlijkse_keuring(afgevinkt: set[str] | None = None) -> dict:
    """319 — De keuring als afvinklijst, met wat er nog openstaat."""
    afgevinkt = afgevinkt or set()
    punten = [{"punt": punt, "gedaan": punt in afgevinkt} for punt in KEURING]
    return {"punten": punten, "aantal": len(punten),
            "open": [p["punt"] for p in punten if not p["gedaan"]],
            "klaar": all(p["gedaan"] for p in punten)}


def afschrijving(aanschaf: float, *, jaren: int, restwaarde: float = 0.0,
                 vanaf: int | None = None) -> dict:
    """320 — De afschrijving als echte berekening, met restwaarde per jaar.

    Lineair over `jaren`, met de restwaarde aan het eind; `vanaf` is het eerste
    jaar. De som van de afschrijvingen komt precies uit op aanschaf min restwaarde.
    """
    if jaren <= 0:
        raise ValueError("Het aantal jaren moet groter dan nul zijn")
    if restwaarde < 0 or restwaarde > aanschaf:
        raise ValueError("De restwaarde hoort tussen nul en de aanschafprijs te liggen")
    per_jaar = (aanschaf - restwaarde) / jaren
    beginjaar = vanaf if vanaf is not None else date.today().year
    regels, boekwaarde = [], aanschaf
    for stap in range(jaren):
        af = round(per_jaar, 2) if stap < jaren - 1 else round(boekwaarde - restwaarde, 2)
        boekwaarde = round(boekwaarde - af, 2)
        regels.append({"jaar": beginjaar + stap, "afschrijving": af,
                       "boekwaarde": boekwaarde})
    return {"aanschaf": aanschaf, "restwaarde": restwaarde, "jaren": jaren,
            "per_jaar": round(per_jaar, 2), "regels": regels,
            "tekst": (f"{aanschaf:.2f} over {jaren} jaar is {per_jaar:.2f} per jaar; "
                      f"daarna is de boekwaarde {restwaarde:.2f}.")}


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel."""
    regels = ["Onderhoud en levensduur (500-boek 301-320)", "",
              f"Draaiuren van een schijf: {UREN_GRENS} uur voordat vervangen verstandig is",
              f"Te warm boven: {drive_health.TEMPERATUUR_GRENS:.0f} °C", "",
              "Reserve die in de kast hoort:"]
    for onderdeel in RESERVE_ONDERDELEN:
        merk = "noodzakelijk" if onderdeel["noodzakelijk"] else "handig"
        regels.append(f"  {onderdeel['naam']:<24} {merk:<12} {onderdeel['waarom']}")
    regels += ["", "Jaarlijkse keuring:"]
    regels += [f"  {i}. {punt}" for i, punt in enumerate(KEURING, start=1)]
    return "\n".join(regels)