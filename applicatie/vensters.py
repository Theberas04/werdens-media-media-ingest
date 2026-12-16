"""Tijd, planning en vensters: groep L van het 500-boek (opties 221-240).

Deze module beantwoordt één vraag telkens opnieuw: *mag dit nu, en hoe lang duurt
het nog?* Er zitten vier stukken in:

* **Vensters** (221-223, 233-234): binnen welke tijden mag een upload lopen, en
  wanneer houdt de software zijn mond tijdens het draaien?
* **Planning** (224-226, 236-238): de draaidag, de week en de maand op een rij,
  plus in- en uitvoer (de invoer leunt op ``planning.py``).
* **Klok** (227-231, 239-240): herinneringen, deadlines, aftellen, een schatting
  van de duur en de wachttijd, feestdagen en de zomertijd.
* **Onderbreken** (232, 235): pauzeren zonder verlies en opnieuw beginnen na een
  storing.

De zomertijd wordt niet zelf uitgerekend maar aan ``zoneinfo`` gevraagd: de
overgang van en naar de zomertijd is een politieke afspraak, geen rekenregel.
"""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone, tzinfo
from pathlib import Path

def _laatste_zondag(jaar: int, maand: int) -> date:
    """De laatste zondag van een maand (voor de Europese zomertijdregel)."""
    dag = date(jaar, maand, 31)
    while dag.weekday() != 6:
        dag -= timedelta(days=1)
    return dag


class _EuZomertijd(tzinfo):
    """De Europese zomertijdregel als terugval als de tijdzonebestanden ontbreken.

    Op Windows zit er geen tijdzonedatabase bij Python (het pakket ``tzdata``), dus
    dan kan ``zoneinfo`` het Europe/Amsterdam niet laden. In plaats van de software
    daarop te laten vallen, geldt dan de regel uit Richtlijn 2000/84/EG: de zomertijd
    loopt van de laatste zondag van maart 01:00 UTC tot de laatste zondag van
    oktober 01:00 UTC — hier vergeleken op de klok van Amsterdam (02:00 en 03:00),
    wat op de overgang zelf na hetzelfde is.
    """

    def _zomertijd(self, moment: datetime | None) -> bool:
        if moment is None:
            return False
        kaal = moment.replace(tzinfo=None)
        if kaal.month < 3 or kaal.month > 10:
            return False
        if 3 < kaal.month < 10:
            return True
        begin = datetime.combine(_laatste_zondag(kaal.year, 3), time(2, 0))
        eind = datetime.combine(_laatste_zondag(kaal.year, 10), time(3, 0))
        return begin <= kaal < eind

    def utcoffset(self, moment: datetime | None) -> timedelta:
        return timedelta(hours=2 if self._zomertijd(moment) else 1)

    def dst(self, moment: datetime | None) -> timedelta:
        return timedelta(hours=1) if self._zomertijd(moment) else timedelta(0)

    def tzname(self, moment: datetime | None) -> str:
        return "CEST" if self._zomertijd(moment) else "CET"


def _amsterdam():
    """De tijdzone van Amsterdam: de echte als het kan, anders de EU-regel."""
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo("Europe/Amsterdam")
    except Exception:
        return _EuZomertijd()


AMSTERDAM = _amsterdam()

DAGEN = ("maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag")


# --------------------------------------------------------------------------
# 221-223: vensters
# --------------------------------------------------------------------------

@dataclass
class Venster:
    """Een tijdvenster: op welke dagen, tussen welke tijden.

    ``van`` en ``tot`` zijn ``HH:MM``. Loopt ``tot`` vóór ``van``, dan loopt het
    venster over middernacht (het nachtvenster van 23:00 tot 06:00 bijvoorbeeld).
    """

    naam: str
    van: str
    tot: str
    dagen: tuple[int, ...] = (0, 1, 2, 3, 4, 5, 6)

    def bevat(self, moment: datetime) -> bool:
        start, eind = _minuten(self.van), _minuten(self.tot)
        nu = moment.hour * 60 + moment.minute
        if start <= eind:
            return moment.weekday() in self.dagen and start <= nu < eind
        # over middernacht: de vroege uren horen bij de vorige dag
        if nu >= start:
            return moment.weekday() in self.dagen
        if nu < eind:
            return (moment.weekday() - 1) % 7 in self.dagen
        return False

    def beschrijf(self) -> str:
        dagen = "elke dag" if len(self.dagen) == 7 else ", ".join(DAGEN[d] for d in self.dagen)
        return f"{self.naam}: {dagen} van {self.van} tot {self.tot}"


def _minuten(tekst: str) -> int:
    uur, _, minuut = tekst.partition(":")
    return int(uur) * 60 + int(minuut or 0)


#: De vensters van 221-223. Het nachtvenster loopt over middernacht; het
#: weekendvenster staat alleen op zaterdag en zondag.
STANDAARD_VENSTERS: dict[str, Venster] = {
    "uploadvenster": Venster("uploadvenster", "19:00", "07:00"),
    "nachtvenster": Venster("nachtvenster", "00:00", "06:00"),
    "weekendvenster": Venster("weekendvenster", "00:00", "23:59", dagen=(5, 6)),
}


def in_venster(naam: str, moment: datetime,
               vensters: dict[str, Venster] | None = None) -> bool:
    """221-223 — Valt dit moment binnen het gevraagde venster?"""
    vensters = vensters or STANDAARD_VENSTERS
    if naam not in vensters:
        raise ValueError(f"Onbekend venster '{naam}'. Kies uit: {', '.join(sorted(vensters))}")
    return vensters[naam].bevat(moment)


def eerstvolgend_moment(venster: Venster, vanaf: datetime, *, grens_dagen: int = 8) -> datetime | None:
    """Wanneer gaat dit venster weer open (of is het nu al open)?

    Geeft ``vanaf`` terug als het venster nu open is, anders het eerstvolgende
    tijdstip. ``None`` als het binnen de grens niet meer opengaat.
    """
    if venster.bevat(vanaf):
        return vanaf
    for _ in range(grens_dagen * 24 * 60):
        vanaf = (vanaf + timedelta(minutes=1)).replace(second=0, microsecond=0)
        if venster.bevat(vanaf):
            return vanaf
    return None


# --------------------------------------------------------------------------
# 233-234: stilte tijdens het draaien
# --------------------------------------------------------------------------

@dataclass
class Stilte:
    """233-234 — Wanneer mag de software meldingen sturen?"""

    van: str = "08:00"
    tot: str = "20:00"
    uit_tot: datetime | None = None
    dagen: tuple[int, ...] = (0, 1, 2, 3, 4, 5, 6)

    def toegestaan(self, moment: datetime) -> bool:
        if self.uit_tot is not None and moment < self.uit_tot:
            return False
        return in_venster("stille-uren",
                          moment, {"stille-uren": Venster("stille-uren", self.van, self.tot,
                                                          dagen=self.dagen)})

    def stil_tot(self, moment: datetime) -> datetime:
        """Zet de meldingen tijdelijk uit (234) en geef het eindmoment terug."""
        if self.uit_tot is not None and moment < self.uit_tot:
            raise ValueError("De meldingen staan al uit")
        self.uit_tot = moment + timedelta(hours=1)
        return self.uit_tot


# --------------------------------------------------------------------------
# 224-226: de planning op een rij
# --------------------------------------------------------------------------

def _planning_regels(planning) -> list[dict]:
    return planning["regels"] if isinstance(planning, dict) else list(planning)


def draaidagplanning(planning, datum: str | date, *, afgevinkt: set[str] | None = None) -> dict:
    """224 — Eén draaidag met een afvinklijst per kaart."""
    doel = datum.isoformat() if isinstance(datum, date) else str(datum)
    afgevinkt = afgevinkt or set()
    kaarten: list[dict] = []
    for regel in _planning_regels(planning):
        if regel["datum"] != doel:
            continue
        for kaart in regel["kaarten"]:
            kaarten.append({
                "kaart": kaart,
                "productie": regel["productie"],
                "operator": regel.get("operator", ""),
                "gedaan": kaart in afgevinkt,
            })
    return {"datum": doel, "kaarten": kaarten, "aantal": len(kaarten),
            "open": [k["kaart"] for k in kaarten if not k["gedaan"]],
            "klaar": len(kaarten) > 0 and all(k["gedaan"] for k in kaarten)}


def _dagen_van(planning, begin: date, aantal: int) -> list[dict]:
    regels = _planning_regels(planning)
    uit = []
    for verschuiving in range(aantal):
        dag = (begin + timedelta(days=verschuiving)).isoformat()
        van_dag = [r for r in regels if r["datum"] == dag]
        kaarten = [k for r in van_dag for k in r["kaarten"]]
        uit.append({"datum": dag, "dag": DAGEN[(begin + timedelta(days=verschuiving)).weekday()],
                    "producties": [r["productie"] for r in van_dag],
                    "kaarten": kaarten, "aantal": len(kaarten)})
    return uit


def weekplanning(planning, *, vanaf: str | date | None = None) -> dict:
    """225 — Het overzicht van de hele week (maandag tot en met zondag)."""
    begin = vanaf or date.today()
    if isinstance(begin, str):
        begin = datetime.strptime(begin, "%Y-%m-%d").date()
    maandag = begin - timedelta(days=begin.weekday())
    dagen = _dagen_van(planning, maandag, 7)
    return {"vanaf": maandag.isoformat(), "dagen": dagen,
            "kaarten": sum(d["aantal"] for d in dagen)}


def maandplanning(planning, *, jaar: int, maand: int) -> dict:
    """226 — Een langere productie in één oogopslag."""
    if not 1 <= maand <= 12:
        raise ValueError(f"Maand {maand} bestaat niet")
    begin = date(jaar, maand, 1)
    einde = date(jaar + (maand // 12), (maand % 12) + 1, 1)
    dagen = _dagen_van(planning, begin, (einde - begin).days)
    gevuld = [d for d in dagen if d["aantal"]]
    return {"jaar": jaar, "maand": maand, "dagen": gevuld,
            "draaidagen": len(gevuld), "kaarten": sum(d["aantal"] for d in gevuld)}


# --------------------------------------------------------------------------
# 227-231: klok, herinnering en schatting
# --------------------------------------------------------------------------

def herinneringen(taken: list[dict], *, nu: datetime, drempel_minuten: int = 60) -> list[dict]:
    """227 — Waarschuw als een taak blijft liggen."""
    uit = []
    for taak in taken:
        begonnen = taak.get("begonnen")
        if not begonnen or taak.get("klaar"):
            continue
        if isinstance(begonnen, str):
            begonnen = datetime.fromisoformat(begonnen)
        minuten = (nu - begonnen).total_seconds() / 60
        if minuten >= drempel_minuten:
            uit.append({"naam": taak.get("naam", "?"), "minuten": int(minuten),
                        "tekst": f"{taak.get('naam', '?')} loopt al {int(minuten)} minuten; "
                                 "nog niets gemeld."})
    return uit


def deadline_bewaking(taken: list[dict], *, nu: datetime, marge_minuten: int = 30) -> dict:
    """228 — Melden als een levering dreigt te laat te komen."""
    te_laat, krap = [], []
    for taak in taken:
        deadline = taak.get("deadline")
        if not deadline or taak.get("klaar"):
            continue
        if isinstance(deadline, str):
            deadline = datetime.fromisoformat(deadline)
        if deadline <= nu:
            te_laat.append({"naam": taak.get("naam", "?"), "deadline": deadline.isoformat()})
            continue
        verwacht = taak.get("verwacht_klaar")
        if verwacht:
            if isinstance(verwacht, str):
                verwacht = datetime.fromisoformat(verwacht)
            if verwacht > deadline and nu + timedelta(minutes=marge_minuten) < deadline:
                krap.append({"naam": taak.get("naam", "?"), "deadline": deadline.isoformat()})
    return {"te_laat": te_laat, "krap": krap,
            "in_orde": not te_laat and not krap,
            "tekst": (f"{len(te_laat)} taak(en) over de deadline, {len(krap)} op het randje"
                      if (te_laat or krap) else "Alles loopt binnen de afspraak.")}


def aftellen(deadline: datetime | str, *, nu: datetime) -> dict:
    """229 — De resterende tijd tot een deadline, in gewone taal."""
    if isinstance(deadline, str):
        deadline = datetime.fromisoformat(deadline)
    seconden = (deadline - nu).total_seconds()
    verstreken = seconden < 0
    seconden = abs(seconden)
    dagen, rest = divmod(int(seconden), 86400)
    uren, rest = divmod(rest, 3600)
    minuten = rest // 60
    return {"deadline": deadline.isoformat(), "verstreken": verstreken,
            "dagen": dagen, "uren": uren, "minuten": minuten,
            "tekst": (f"{dagen} dagen, {uren} uur en {minuten} minuten "
                      + ("te laat" if verstreken else "te gaan"))}


def verwachte_duur(bytes_: int, mbps: float) -> dict:
    """230 — Vooraf schatten hoe lang de ingest duurt."""
    if mbps <= 0:
        raise ValueError("De doorvoer moet groter dan nul zijn om iets te schatten")
    seconden = bytes_ / 1024 / 1024 / mbps
    return {"bytes": bytes_, "mbps": mbps, "seconden": round(seconden, 1),
            "tekst": _duur_tekst(seconden)}


def geschatte_wachttijd(*, gedaan: int, totaal: int, verstreken_seconden: float) -> dict:
    """231 — De set vertellen wanneer de kaart klaar is, op grond van wat al klaar is."""
    if totaal <= 0:
        raise ValueError("Het totaal moet groter dan nul zijn")
    if gedaan <= 0 or verstreken_seconden <= 0:
        return {"klaar": False, "resterend_seconden": None,
                "tekst": "Nog niets klaar: geen schatting mogelijk."}
    per_stuk = verstreken_seconden / gedaan
    resterend = per_stuk * max(totaal - gedaan, 0)
    return {"klaar": gedaan >= totaal, "gedaan": gedaan, "totaal": totaal,
            "resterend_seconden": round(resterend, 1),
            "tekst": ("De kaart is klaar." if gedaan >= totaal
                      else f"De kaart is over ongeveer {_duur_tekst(resterend)} klaar.")}


def _duur_tekst(seconden: float) -> str:
    seconden = int(round(seconden))
    if seconden < 60:
        return f"{seconden} seconden"
    minuten, rest = divmod(seconden, 60)
    if minuten < 60:
        return f"{minuten} minuten"
    uren, minuten = divmod(minuten, 60)
    return f"{uren} uur en {minuten} minuten"


# --------------------------------------------------------------------------
# 232 en 235: onderbreken en hervatten
# --------------------------------------------------------------------------

def pauzeren(stand: dict, *, nu: datetime) -> dict:
    """232 — Een ingest stilzetten zonder verlies van wat al klaar is."""
    if stand.get("gepauzeerd"):
        raise ValueError("De ingest is al gepauzeerd")
    uit = dict(stand)
    uit["gepauzeerd"] = True
    uit["gepauzeerd_sinds"] = nu.isoformat()
    uit["hervat_vanaf"] = stand.get("hervat_vanaf") or stand.get("gedaan", 0)
    return uit


def hervatten(stand: dict, *, nu: datetime) -> dict:
    """232 — Weer doorgaan bij het bestand waar het misging."""
    if not stand.get("gepauzeerd"):
        raise ValueError("De ingest loopt al")
    uit = dict(stand)
    uit["gepauzeerd"] = False
    sinds = stand.get("gepauzeerd_sinds")
    if sinds:
        if isinstance(sinds, str):
            sinds = datetime.fromisoformat(sinds)
        uit["pauze_seconden"] = int((nu - sinds).total_seconds())
    uit.pop("gepauzeerd_sinds", None)
    uit["hervat_vanaf"] = stand.get("hervat_vanaf") or stand.get("gedaan", 0)
    return uit


def herstart_beleid(poging: int, *, maximum: int = 3, basis_seconden: float = 5.0) -> dict:
    """235 — Na een storing zelf opnieuw beginnen, met een oplopende wachttijd."""
    if poging < 0:
        raise ValueError("Het aantal pogingen kan niet negatief zijn")
    if poging >= maximum:
        return {"opnieuw": False, "poging": poging, "wachttijd_seconden": None,
                "tekst": f"Na {poging} pogingen gestopt; er is iemand nodig."}
    wachttijd = basis_seconden * (2 ** poging)
    return {"opnieuw": True, "poging": poging, "wachttijd_seconden": wachttijd,
            "tekst": f"Poging {poging + 1} over {wachttijd:.0f} seconden."}


# --------------------------------------------------------------------------
# 236-238: planning in- en uitvoer
# --------------------------------------------------------------------------

def importeer_planning(pad: str | Path) -> dict:
    """236 — Draaidagen uit een ander systeem halen (dezelfde lezer als de planning)."""
    from klant.planning import lees_planning

    return lees_planning(pad)


def exporteer_planning(planning, pad: str | Path) -> dict:
    """237 — De planning delen met de productie, als CSV met puntkomma's."""
    regels = _planning_regels(planning)
    doel = Path(pad)
    with doel.open("w", encoding="utf-8-sig", newline="") as uit:
        schrijver = csv.writer(uit, delimiter=";")
        schrijver.writerow(["datum", "productie", "kaart", "operator", "klant", "bestemming"])
        for regel in sorted(regels, key=lambda r: (r["datum"], r["productie"])):
            schrijver.writerow([regel["datum"], regel["productie"],
                                ", ".join(regel.get("kaarten", [])), regel.get("operator", ""),
                                regel.get("klant", ""), regel.get("bestemming", "")])
    return {"bestand": str(doel), "regels": len(regels)}


def naar_ics(planning, *, duur_uren: int = 8) -> str:
    """238 — Innames in een agenda zetten (RFC 5545, alleen de velden die we zeker weten)."""
    regels = _planning_regels(planning)
    uit = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Werdens Media//Media Ingest//NL",
           "CALSCALE:GREGORIAN"]
    for nummer, regel in enumerate(sorted(regels, key=lambda r: r["datum"]), start=1):
        begin = datetime.strptime(regel["datum"], "%Y-%m-%d")
        eind = begin + timedelta(hours=duur_uren)
        omschrijving = "\\n".join(f"kaart: {k}" for k in regel.get("kaarten", []))
        uit += [
            "BEGIN:VEVENT",
            f"UID:werdens-{regel['datum']}-{nummer}@werdensmedia",
            f"DTSTAMP:{begin.strftime('%Y%m%dT%H%M%S')}",
            f"DTSTART:{begin.strftime('%Y%m%dT%H%M%S')}",
            f"DTEND:{eind.strftime('%Y%m%dT%H%M%S')}",
            f"SUMMARY:{regel['productie']}",
            f"DESCRIPTION:{omschrijving}",
        ]
        if regel.get("bestemming"):
            uit.append(f"LOCATION:{regel['bestemming']}")
        uit.append("END:VEVENT")
    uit.append("END:VCALENDAR")
    return "\r\n".join(uit) + "\r\n"


# --------------------------------------------------------------------------
# 239-240: feestdagen en zomertijd
# --------------------------------------------------------------------------

def _pasen(jaar: int) -> date:
    """De paasdatum volgens het algoritme van Meeus/Jones/Butcher (gregoriaans)."""
    a = jaar % 19
    b, c = divmod(jaar, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    maand, dag = divmod(h + l - 7 * m + 114, 31)
    return date(jaar, maand, dag + 1)


def feestdagen(jaar: int) -> dict[str, str]:
    """239 — De Nederlandse niet-werkdagen van een jaar, met de juiste paasafhankelijken."""
    pasen = _pasen(jaar)
    uit = {
        "Nieuwjaarsdag": date(jaar, 1, 1),
        "Goede Vrijdag": pasen - timedelta(days=2),
        "Eerste paasdag": pasen,
        "Tweede paasdag": pasen + timedelta(days=1),
        "Koningsdag": date(jaar, 4, 27) if date(jaar, 4, 27).weekday() != 6
                      else date(jaar, 4, 26),
        "Bevrijdingsdag": date(jaar, 5, 5),
        "Hemelvaartsdag": pasen + timedelta(days=39),
        "Eerste pinksterdag": pasen + timedelta(days=49),
        "Tweede pinksterdag": pasen + timedelta(days=50),
        "Eerste kerstdag": date(jaar, 12, 25),
        "Tweede kerstdag": date(jaar, 12, 26),
    }
    return {naam: dag.isoformat() for naam, dag in sorted(uit.items(), key=lambda p: p[1])}


def is_werkmoment(moment: datetime, *, feestdagen_van_het_jaar: dict | None = None) -> bool:
    """239 — Is dit een gewone werkdag (geen weekend, geen feestdag)?"""
    if moment.weekday() >= 5:
        return False
    feest = (feestdagen_van_het_jaar or feestdagen(moment.year)).values()
    return moment.date().isoformat() not in set(feest)


def naar_utc(lokaal: datetime) -> datetime:
    """240 — Een lokale kloktijd naar UTC, met de zomertijd er echt in verwerkt."""
    if lokaal.tzinfo is None:
        lokaal = lokaal.replace(tzinfo=AMSTERDAM)
    return lokaal.astimezone(timezone.utc)


def is_zomertijd(moment: datetime) -> bool:
    """240 — Loopt de klok op dit moment op zomertijd?"""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=AMSTERDAM)
    return bool(moment.astimezone(AMSTERDAM).dst())


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel."""
    regels = ["Tijd, planning en vensters (500-boek 221-240)", ""]
    for naam, venster in STANDAARD_VENSTERS.items():
        regels.append("  " + venster.beschrijf())
    regels += ["", "Dit jaar: " + ", ".join(
        f"{naam} ({dag})" for naam, dag in feestdagen(date.today().year).items())]
    return "\n".join(regels)