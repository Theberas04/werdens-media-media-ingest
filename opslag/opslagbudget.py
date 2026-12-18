"""Opslagbudget en prognose: groep DM van het zesde optieboek (opties 2281-2300).

Waar groep C van het 250-boek (zie :mod:`opslag.opslag_archief`) gaat over *waar* het
materiaal blijft, gaat deze groep over de vraag of het *past en betaalbaar blijft*. Elke
optie rekent met getallen die de aanroeper aanlevert of die echt in de geschiedenis
staan; er wordt geen bitrate, grootte of prijs verzonnen. Kan er met de beschikbare
gegevens niets worden doorgerekend, dan meldt de functie dat met de reden in plaats van
een getal te gokken (zie :data:`NOG_NA_TE_GAAN`).

Deze module bouwt niets na: waar het kan wordt bestaande code gebruikt.

* De innames per draaidag komen uit :mod:`applicatie.history` (:func:`lees_geschiedenis`),
  dezelfde bron als het weekoverzicht van de app.
* De vrije ruimte en het oordeel per schijf komen uit :func:`applicatie.kofferstatus.schijven_van`.
* De kosten per terabyte van warme, koude en offsite opslag komen uit
  :data:`opslag.opslag_archief.ARCHIEF_LAGEN` (via :func:`opslag.opslag_archief.archieflaag`).
* De omrekening naar terabytes en de vaste getalnotatie komen uit :mod:`opslag.opslag_archief`.

Per optie één functie met een Nederlandse docstring; kleinere zuivere helpers staan
erboven. Elke functie levert de vaste vorm ``{"nummer", "status", "bewijs", "reden"}``
plus de eigen velden. ``bewijs`` is een lijst met de feiten waarop het oordeel rust.
"""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta

from applicatie import history
from applicatie import kofferstatus
from opslag import opslag_archief
from opslag.opslag_archief import GB, TB

#: MiB, de maat waarin doorvoer in deze repo wordt gemeten (zie :mod:`opslag.kwaliteit`).
MIB = 1024 ** 2

#: Statuswaarden die deze module gebruikt, gelijk aan de rest van de software.
GOED = "goed"
AFWIJKING = "afwijking"
ONBEKEND = "niet vast te stellen"

#: Feiten die in de gegevens kunnen ontbreken en daarom nooit worden gegokt. Elke functie
#: die zo'n feit tegenkomt meldt "niet vast te stellen" met de reden, in plaats van een
#: getal aan te nemen.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {
        "onderwerp": "De groeisnelheid zonder ingelezen geschiedenis",
        "waarom": (
            "Hoe snel het datavolume groeit, blijkt alleen uit werkelijk vastgelegde "
            "innames. Zonder geschiedenis of zonder meegegeven groeigetal kan de software "
            "geen tempo kennen en dus ook niet voorspellen wanneer een volume te klein "
            "wordt. De functie meldt dan 'niet vast te stellen' met de reden."
        ),
    },
    {
        "onderwerp": "Seizoenspieken zonder meerjarige historie",
        "waarom": (
            "Of een maand structureel drukker is dan een andere valt alleen te zien als "
            "dezelfde maand vaker is meegemaakt. Met minder dan een jaar aan gegevens is "
            "er geen reeks om een piek tegen af te zetten; de functie zegt dat dan met "
            "zoveel woorden in plaats van de drukste maand als 'piek' te bestempelen."
        ),
    },
    {
        "onderwerp": "De werkelijke bestandsgrootte of bitrate per opname-uur",
        "waarom": (
            "Hoeveel ruimte een opname-uur kost, hangt af van de camera, het formaat en de "
            "codec. Dat cijfer staat in geen enkel algemeen bestand en wordt dus niet "
            "aangenomen: de aanroeper geeft de gemeten bytes per uur mee (uit de ingest) en "
            "de functie rekent daarmee."
        ),
    },
    {
        "onderwerp": "De actuele prijzen van dragers, stroom, onderhoud en cloud",
        "waarom": (
            "De software kent de inkoopprijzen, de energietarieven en de cloudtarieven niet; "
            "die veranderen los van de code. Elke functie die met geld rekent vraagt de "
            "tarieven daarom als invoer. Zonder die invoer weigert ze te rekenen in plaats "
            "van een verzonnen prijs te gebruiken."
        ),
    },
)


class OpslagbudgetError(ValueError):
    """Een opslagberekening die niet kan of niet zou moeten — met uitleg."""


# --------------------------------------------------------------------------
# Zuivere helpers
# --------------------------------------------------------------------------

def _tb(waarde: int | float) -> float:
    """Bytes naar terabytes, decimaal afgerond (zoals een schijf ze opgeeft)."""
    return round(waarde / TB, 3)


def _als_datum(waarde: str | date | datetime | None) -> date:
    """Maak van tekst, datum of moment een datum; weiger iets anders luid."""
    if waarde is None:
        return date.today()
    if isinstance(waarde, datetime):
        return waarde.date()
    if isinstance(waarde, date):
        return waarde
    try:
        return date.fromisoformat(str(waarde))
    except ValueError as fout:
        raise OpslagbudgetError(f"'{waarde}' is geen datum (gebruik jjjj-mm-dd)") from fout


def _uitkomst(nummer: int, status: str, bewijs: list, reden: str, **extra) -> dict:
    """De vaste uitkomstvorm: nummer, status, bewijs (lijst met feiten) en reden."""
    uit = {"nummer": nummer, "status": status, "bewijs": list(bewijs), "reden": reden}
    uit.update(extra)
    return uit


def _onbekend(nummer: int, bewijs: list, reden: str, **extra) -> dict:
    """Een uitkomst die met zoveel woorden zegt dat er te weinig is om te rekenen."""
    return _uitkomst(nummer, ONBEKEND, bewijs, reden, **extra)


def _gebruik_uit_geschiedenis(*, pad, productie: str = "", datum: str = "") -> dict:
    """Tel de werkelijk ingelezen bytes uit de geschiedenis, eventueel per productie of dag.

    Gebruikt :func:`applicatie.history.lees_geschiedenis`, zodat er één waarheid blijft
    over wat er is ingenomen. Regels zonder productie of datum tellen alleen mee als er
    niet op gefilterd wordt.
    """
    totaal, aantal = 0, 0
    for regel in history.lees_geschiedenis(pad):
        if productie and str(regel.get("productie", "")) != str(productie):
            continue
        if datum and str(regel.get("utc", ""))[:10] != str(datum):
            continue
        aantal += 1
        totaal += int(regel.get("bytes") or 0)
    return {"bytes": totaal, "regels": aantal}


def _maanden_uit_geschiedenis(pad) -> dict[str, int]:
    """Totalen per maand (``jjjj-mm``) op grond van de vastgelegde innames."""
    per_maand: dict[str, int] = {}
    for regel in history.lees_geschiedenis(pad):
        maand = str(regel.get("utc", ""))[:7]
        if len(maand) != 7 or maand[4] != "-":
            continue
        per_maand[maand] = per_maand.get(maand, 0) + int(regel.get("bytes") or 0)
    return dict(sorted(per_maand.items()))


# --------------------------------------------------------------------------
# 2281 — Budget per productie
# --------------------------------------------------------------------------

def budget_per_productie(productie: str, *, budget_bytes: int,
                         verbruik_bytes: int | None = None,
                         geschiedenis_pad=None) -> dict:
    """2281 — Stel per productie een opslagbudget in en volg wat er nog over is.

    Het budget is een bedrag in bytes dat de aanroeper meegaf. Het verbruik is óf een
    kant-en-klaar getal (``verbruik_bytes``), óf wordt opgeteld uit de werkelijk
    vastgelegde innames van die productie in ``geschiedenis_pad`` (via
    :func:`applicatie.history.lees_geschiedenis`). Is geen van beide bekend, dan meldt de
    functie dat er te weinig is om te rekenen. De rest is het budget min het verbruik;
    een negatieve rest betekent dat het budget is overschreden.
    """
    naam = str(productie).strip()
    if not naam:
        raise OpslagbudgetError("Geef een productie mee om een budget aan te hangen.")
    budget = int(budget_bytes)
    if budget <= 0:
        return _onbekend(2281, [{"productie": naam, "budget_bytes": budget}],
                         "Een budget van nul of minder is geen budget; geef een bedrag "
                         "groter dan nul.")
    herkomst = "opgegeven"
    if verbruik_bytes is None and geschiedenis_pad is not None:
        gebruik = _gebruik_uit_geschiedenis(pad=geschiedenis_pad, productie=naam)
        verbruik_bytes = gebruik["bytes"]
        herkomst = f"geschiedenis ({gebruik['regels']} inname(s))"
    if verbruik_bytes is None:
        return _onbekend(2281, [{"productie": naam, "budget_bytes": budget,
                                 "verbruik_bytes": None}],
                         "Er is geen verbruik bekend: geef verbruik_bytes mee of een "
                         "geschiedenisbestand om uit te tellen.")
    verbruik = max(0, int(verbruik_bytes))
    rest = budget - verbruik
    benut = round(verbruik / budget * 100, 1)
    status = GOED if rest >= 0 else AFWIJKING
    bewijs = [
        {"feit": "budget", "productie": naam, "bytes": budget, "tb": _tb(budget)},
        {"feit": "verbruik", "bytes": verbruik, "tb": _tb(verbruik), "herkomst": herkomst},
        {"feit": "rest", "bytes": rest, "tb": _tb(rest), "benut_procent": benut},
    ]
    reden = (f"'{naam}' zit op {benut}% van het budget; rest {_tb(rest)} TB."
             if rest >= 0 else
             f"'{naam}' is {_tb(-rest)} TB over het budget van {_tb(budget)} TB.")
    return _uitkomst(2281, status, bewijs, reden, productie=naam, budget_bytes=budget,
                     verbruik_bytes=verbruik, rest_bytes=rest, benut_procent=benut)


# --------------------------------------------------------------------------
# 2282 — Prognose op opnametempo
# --------------------------------------------------------------------------

def prognose_op_opnametempo(*, doorvoer_mbps: float, gepland_seconden: float | None = None,
                            verstreken_seconden: float | None = None) -> dict:
    """2282 — Voorspel de eindgrootte van de dag op basis van de gemeten doorvoer.

    ``doorvoer_mbps`` is de werkelijk gemeten schrijfdoorvoer (uit de ingest of uit
    :mod:`opslag.kwaliteit`). De eindgrootte is die doorvoer maal de geplande opname- of
    schrijfduur (``gepland_seconden``). Zonder doorvoer of zonder geplande duur valt er
    niets te voorspellen: de functie meldt dan dat er te weinig is, in plaats van een
    aanname over de bitrate te doen.
    """
    doorvoer = float(doorvoer_mbps or 0.0)
    if doorvoer <= 0:
        return _onbekend(2282, [{"feit": "doorvoer_mbps", "waarde": doorvoer}],
                         "Geen gemeten doorvoer (groter dan nul); zonder meting valt de "
                         "eindgrootte niet te voorspellen.")
    if gepland_seconden is None or float(gepland_seconden) <= 0:
        return _onbekend(2282, [{"feit": "doorvoer_mbps", "waarde": doorvoer},
                                {"feit": "gepland_seconden", "waarde": gepland_seconden}],
                         "Geen geplande opname- of schrijfduur meegegeven; zonder die duur "
                         "is de eindgrootte van de dag niet te voorspellen.")
    gepland = float(gepland_seconden)
    einde_bytes = doorvoer * MIB * gepland
    bewijs = [{"feit": "doorvoer_mbps", "waarde": round(doorvoer, 3)},
              {"feit": "gepland_seconden", "waarde": round(gepland, 1)}]
    if verstreken_seconden is not None and float(verstreken_seconden) > 0:
        verstreken = float(verstreken_seconden)
        tot_nu_bytes = doorvoer * MIB * verstreken
        bewijs.append({"feit": "verstreken_seconden", "waarde": round(verstreken, 1)})
        bewijs.append({"feit": "tot_nu_bytes", "bytes": int(tot_nu_bytes),
                       "tb": _tb(tot_nu_bytes)})
        nog = max(0.0, gepland - verstreken)
        bewijs.append({"feit": "nog_te_gaan_seconden", "waarde": round(nog, 1)})
    bewijs.append({"feit": "verwachte_eindgrootte", "bytes": int(einde_bytes),
                   "tb": _tb(einde_bytes)})
    reden = (f"Bij {round(doorvoer, 1)} MB/s gedurende {round(gepland, 1)} s wordt de "
             f"verwachte eindgrootte {_tb(einde_bytes)} TB.")
    return _uitkomst(2282, GOED, bewijs, reden, verwachte_eind_bytes=int(einde_bytes),
                     verwachte_eind_tb=_tb(einde_bytes))


# --------------------------------------------------------------------------
# 2283 — Groeicurve van de opslag
# --------------------------------------------------------------------------

def groeicurve_van_de_opslag(*, maanden: dict[str, int] | None = None,
                             geschiedenis_pad=None, minimum_maanden: int = 2) -> dict:
    """2283 — Toon de groei van het datavolume over maanden.

    ``maanden`` is een tabel ``jjjj-mm`` -> bytes; is die er niet, dan worden de totalen
    per maand opgeteld uit de werkelijk vastgelegde innames in ``geschiedenis_pad``
    (:func:`_maanden_uit_geschiedenis`). Voor een groeicurve zijn minstens
    ``minimum_maanden`` maanden nodig; met minder meldt de functie dat er te weinig is om
    een groei te tonen.
    """
    if maanden is None:
        if geschiedenis_pad is None:
            return _onbekend(2283, [{"feit": "bron", "waarde": "geen"}],
                             "Geen maandtotalen en geen geschiedenis: er is niets om een "
                             "groeicurve op te baseren.")
        maanden = _maanden_uit_geschiedenis(geschiedenis_pad)
    tabel = {str(k): int(v) for k, v in dict(maanden).items()}
    if len(tabel) < max(2, int(minimum_maanden)):
        return _onbekend(2283, [{"feit": "maanden", "aantal": len(tabel),
                                 "maanden": sorted(tabel)}],
                         f"Er zijn {len(tabel)} maand(en) bekend; minstens "
                         f"{max(2, int(minimum_maanden))} zijn nodig om een groei te tonen.")
    volgorde = sorted(tabel)
    bewijs = []
    vorige = None
    groei_totalen = 0
    for maand in volgorde:
        bytes_ = tabel[maand]
        regel = {"feit": "maand", "maand": maand, "bytes": bytes_, "tb": _tb(bytes_)}
        if vorige is not None:
            verschil = bytes_ - vorige
            groei_totalen += 1
            regel["verschil_bytes"] = verschil
            regel["verschil_tb"] = _tb(verschil)
            regel["richting"] = "groei" if verschil > 0 else ("krimp" if verschil < 0 else "gelijk")
        bewijs.append(regel)
        vorige = bytes_
    eerste, laatste = tabel[volgorde[0]], tabel[volgorde[-1]]
    reden = (f"Van {volgorde[0]} tot {volgorde[-1]}: {_tb(eerste)} TB naar {_tb(laatste)} TB "
             f"over {len(volgorde)} maanden.")
    return _uitkomst(2283, GOED, bewijs, reden, maanden=tabel,
                     eerste_maand=volgorde[0], laatste_maand=volgorde[-1],
                     eerste_bytes=eerste, laatste_bytes=laatste, aantal_maanden=len(volgorde))


# --------------------------------------------------------------------------
# 2284 — Drempel per schijf
# --------------------------------------------------------------------------

def drempel_per_schijf(paden, *, drempel_procent: float = 10.0) -> dict:
    """2284 — Een waarschuwingsdrempel per schijf voordat hij vol raakt.

    De vrije ruimte per pad komt uit :func:`applicatie.kofferstatus.schijven_van`, dat de
    werkelijke schijfruimte meet en per schijf een oordeel geeft. Elk pad onder
    ``drempel_procent`` vrije ruimte wordt als waarschuwing gemeld; een pad dat niet te
    meten valt wordt eveneens apart genoemd. Zonder meetbare schijf is er niets te zeggen.
    """
    schijven = kofferstatus.schijven_van(list(paden), drempel_procent=float(drempel_procent))
    meetbaar = [s for s in schijven if s.get("meetbaar")]
    gewaarschuwd = [s for s in meetbaar if s.get("vrij_procent", 100.0) < float(drempel_procent)]
    if not meetbaar:
        return _onbekend(2284, schijven,
                         "Geen enkele schijf was te meten; er is niets om een drempel op "
                         "los te laten.")
    status = AFWIJKING if gewaarschuwd else GOED
    reden = (f"{len(gewaarschuwd)} van de {len(meetbaar)} schijf/schijven onder de drempel "
             f"van {float(drempel_procent):g}% vrije ruimte: "
             + ", ".join(s.get("naam", "?") for s in gewaarschuwd) + "."
             if gewaarschuwd else
             f"Alle {len(meetbaar)} meetbare schijf/schijven zitten boven de drempel van "
             f"{float(drempel_procent):g}% vrije ruimte.")
    return _uitkomst(2284, status, schijven, reden, drempel_procent=float(drempel_procent),
                     gewaarschuwd=[s.get("naam", "?") for s in gewaarschuwd],
                     aantal_meetbaar=len(meetbaar))


# --------------------------------------------------------------------------
# 2285 — Prijs per terabyte opslag
# --------------------------------------------------------------------------

def prijs_per_terabyte_opslag(*, dragers: list[dict], stroom_per_jaar: float = 0.0,
                              onderhoud_per_jaar: float = 0.0, jaren: int = 1) -> dict:
    """2285 — Reken de kosten per terabyte uit over dragers, stroom en onderhoud.

    ``dragers`` is een lijst met per drager ``capaciteit_bytes`` en ``prijs`` (wat hij
    kostte). ``stroom_per_jaar`` en ``onderhoud_per_jaar`` zijn bedragen voor het geheel,
    ``jaren`` is de periode waarover wordt gerekend. De prijs per terabyte is de som van
    de aankoop en de jaarlijkse kosten maal het aantal jaren, gedeeld door de totale
    capaciteit. De tarieven zelf worden niet verzonnen; ze komen als invoer binnen.
    """
    if not dragers:
        return _onbekend(2285, [{"feit": "dragers", "aantal": 0}],
                         "Geen dragers meegegeven; zonder capaciteit valt er geen prijs per "
                         "terabyte te rekenen.")
    capaciteit = sum(int(d.get("capaciteit_bytes", 0) or 0) for d in dragers)
    if capaciteit <= 0:
        return _onbekend(2285, [{"feit": "totale_capaciteit_bytes", "waarde": capaciteit}],
                         "De dragers hebben samen geen capaciteit; er is niets om de kosten "
                         "over te verdelen.")
    periode = max(1, int(jaren))
    aankoop = sum(float(d.get("prijs", 0) or 0) for d in dragers)
    stroom = float(stroom_per_jaar or 0.0) * periode
    onderhoud = float(onderhoud_per_jaar or 0.0) * periode
    totaal = aankoop + stroom + onderhoud
    per_tb = round(totaal / _tb(capaciteit), 2) if _tb(capaciteit) else 0.0
    bewijs = [
        {"feit": "dragers", "aantal": len(dragers), "capaciteit_bytes": capaciteit,
         "capaciteit_tb": _tb(capaciteit)},
        {"feit": "aankoop", "bedrag": round(aankoop, 2)},
        {"feit": "stroom", "per_jaar": round(float(stroom_per_jaar or 0.0), 2),
         "over_periode": round(stroom, 2)},
        {"feit": "onderhoud", "per_jaar": round(float(onderhoud_per_jaar or 0.0), 2),
         "over_periode": round(onderhoud, 2)},
        {"feit": "totaal", "bedrag": round(totaal, 2), "jaren": periode,
         "per_tb": per_tb},
    ]
    reden = (f"{_tb(capaciteit)} TB kost over {periode} jaar {round(totaal, 2)} in totaal, "
             f"dat is {per_tb} per terabyte.")
    return _uitkomst(2285, GOED, bewijs, reden, totaal_bedrag=round(totaal, 2),
                     kosten_per_tb=per_tb, capaciteit_tb=_tb(capaciteit))


# --------------------------------------------------------------------------
# 2286 — Levensduur van een volume
# --------------------------------------------------------------------------

def levensduur_van_een_volume(*, capaciteit_bytes: int, groei_bytes_per_maand: float,
                              vrij_bytes: int | None = None, nu=None) -> dict:
    """2286 — Schat op basis van groei wanneer het huidige volume te klein wordt.

    De resterende vrije ruimte (``vrij_bytes``, anders de hele capaciteit) wordt gedeeld
    door de maandelijkse groei ``groei_bytes_per_maand``. Dat geeft het aantal maanden tot
    het volume vol is. Zonder bekende groei (of met stilstand) is er geen levensduur te
    schatten; de functie meldt dat dan met de reden.
    """
    capaciteit = int(capaciteit_bytes)
    if capaciteit <= 0:
        return _onbekend(2286, [{"feit": "capaciteit_bytes", "waarde": capaciteit}],
                         "Het volume heeft geen capaciteit; er valt geen levensduur te "
                         "berekenen.")
    groei = float(groei_bytes_per_maand or 0.0)
    if groei <= 0:
        return _onbekend(2286, [{"feit": "groei_bytes_per_maand", "waarde": groei}],
                         "Er is geen groei bekend (of het volume groeit niet); zonder groei "
                         "raakt het volume niet voller en valt er geen levensduur te schatten.")
    vrij = int(vrij_bytes) if vrij_bytes is not None else capaciteit
    vrij = max(0, min(vrij, capaciteit))
    maanden = math.ceil(vrij / groei)
    bewijs = [
        {"feit": "capaciteit_bytes", "bytes": capaciteit, "tb": _tb(capaciteit)},
        {"feit": "vrij_bytes", "bytes": vrij, "tb": _tb(vrij)},
        {"feit": "groei_per_maand_bytes", "bytes": int(groei), "tb": _tb(groei)},
        {"feit": "maanden_tot_vol", "waarde": maanden},
    ]
    uit = {"maanden_tot_vol": maanden}
    if nu is not None:
        moment = _als_datum(nu)
        verwacht = moment + timedelta(days=30 * maanden)
        bewijs.append({"feit": "verwachte_datum_vol", "waarde": verwacht.isoformat()})
        uit["verwachte_datum_vol"] = verwacht.isoformat()
    reden = (f"Bij {_tb(groei)} TB groei per maand is de resterende {_tb(vrij)} TB over "
             f"ongeveer {maanden} maand(en) vol.")
    return _uitkomst(2286, GOED, bewijs, reden, **uit)


# --------------------------------------------------------------------------
# 2287 — Ruimte voor ruwe bestanden
# --------------------------------------------------------------------------

def ruimte_voor_ruwe_bestanden(*, totaal_bytes: int, aandeel_ruw: float = 0.6) -> dict:
    """2287 — Reserveer een deel van de opslag alleen voor de ruwe originelen.

    ``aandeel_ruw`` is het deel van de totale ruimte dat aan de onbewerkte originelen
    wordt voorbehouden; de rest blijft voor proxies, montage en leverbestanden. Een
    aandeel buiten (0, 1) is geen reservering en wordt geweigerd in plaats van stil als
    nul of honderd procent gelezen.
    """
    totaal = int(totaal_bytes)
    aandeel = float(aandeel_ruw)
    if totaal <= 0:
        return _onbekend(2287, [{"feit": "totaal_bytes", "waarde": totaal}],
                         "De opslag heeft geen omvang; er valt geen ruimte te reserveren.")
    if not 0.0 < aandeel < 1.0:
        raise OpslagbudgetError("Het aandeel voor ruwe bestanden moet tussen 0 en 1 liggen.")
    ruw = int(totaal * aandeel)
    rest = totaal - ruw
    bewijs = [
        {"feit": "totaal_bytes", "bytes": totaal, "tb": _tb(totaal)},
        {"feit": "gereserveerd_voor_ruw", "bytes": ruw, "tb": _tb(ruw),
         "aandeel": round(aandeel, 3)},
        {"feit": "overig", "bytes": rest, "tb": _tb(rest),
         "voor": "proxies, montage en leverbestanden"},
    ]
    reden = (f"{_tb(ruw)} TB van de {_tb(totaal)} TB is gereserveerd voor de ruwe "
             f"originelen ({round(aandeel * 100, 1)}%); {_tb(rest)} TB blijft voor de rest.")
    return _uitkomst(2287, GOED, bewijs, reden, ruw_bytes=ruw, overig_bytes=rest,
                     aandeel_ruw=aandeel)


# --------------------------------------------------------------------------
# 2288 — Bewaartermijn meetellen
# --------------------------------------------------------------------------

def bewaartermijn_meetellen(*, budget_bytes: int, verbruik_per_dag_bytes: float,
                            bewaartermijn_dagen: int, al_gebruikt_bytes: int = 0) -> dict:
    """2288 — Reken de bewaartermijn mee in het budget.

    Een productie die per dag ``verbruik_per_dag_bytes`` toevoegt en ``bewaartermijn_dagen``
    blijft staan, vraagt op den duur die dagelijkse groei maal de termijn aan ruimte. De
    functie vergelijkt die benodigde ruimte (plus wat al gebruikt is) met het budget en
    rekent uit of het budget eerder volloopt dan de termijn toestaat. Zonder dagverbruik of
    termijn valt er niets te rekenen.
    """
    budget = int(budget_bytes)
    if budget <= 0:
        return _onbekend(2288, [{"feit": "budget_bytes", "waarde": budget}],
                         "Een budget van nul of minder is geen budget.")
    verbruik = float(verbruik_per_dag_bytes or 0.0)
    if verbruik <= 0:
        return _onbekend(2288, [{"feit": "verbruik_per_dag_bytes", "waarde": verbruik}],
                         "Er is geen dagverbruik bekend; dan valt de bewaartermijn niet in "
                         "ruimte uit te drukken.")
    termijn = int(bewaartermijn_dagen)
    if termijn <= 0:
        return _onbekend(2288, [{"feit": "bewaartermijn_dagen", "waarde": termijn}],
                         "De bewaartermijn moet groter dan nul zijn.")
    gebruikt = max(0, int(al_gebruikt_bytes))
    benodigd = gebruikt + verbruik * termijn
    over = budget - gebruikt
    dagen_tot_budget_vol = (over / verbruik) if verbruik else float("inf")
    past = benodigd <= budget
    op_tijd = dagen_tot_budget_vol >= termijn
    status = GOED if (past and op_tijd) else AFWIJKING
    bewijs = [
        {"feit": "budget_bytes", "bytes": budget, "tb": _tb(budget)},
        {"feit": "al_gebruikt_bytes", "bytes": gebruikt, "tb": _tb(gebruikt)},
        {"feit": "verbruik_per_dag_bytes", "bytes": int(verbruik)},
        {"feit": "bewaartermijn_dagen", "waarde": termijn},
        {"feit": "benodigd_op_termijn", "bytes": int(benodigd), "tb": _tb(benodigd)},
        {"feit": "dagen_tot_budget_vol", "waarde": int(dagen_tot_budget_vol)},
    ]
    if status == GOED:
        reden = (f"Het budget van {_tb(budget)} TB is ruim genoeg voor de bewaartermijn van "
                 f"{termijn} dagen ({_tb(benodigd)} TB nodig).")
    else:
        reden = (f"De bewaartermijn van {termijn} dagen vraagt {_tb(benodigd)} TB, meer dan "
                 f"het budget van {_tb(budget)} TB; het loopt na "
                 f"{int(dagen_tot_budget_vol)} dagen vol, vóór de termijn om is.")
    return _uitkomst(2288, status, bewijs, reden, benodigd_bytes=int(benodigd),
                     past_in_budget=past, op_tijd=op_tijd,
                     dagen_tot_budget_vol=int(dagen_tot_budget_vol))


# --------------------------------------------------------------------------
# 2289 — Seizoenspieken voorspellen
# --------------------------------------------------------------------------

def seizoenspieken_voorspellen(gebeurtenissen, *, minimum_maanden: int = 12,
                               piek_factor: float = 1.25) -> dict:
    """2289 — Herken periodegebonden pieken en plan extra capaciteit vooraf in.

    ``gebeurtenissen`` zijn regels met ``datum`` (jjjj-mm-dd) en ``bytes``. De bytes worden
    per kalendermaand (01-12) geteld en gemiddeld over de jaren heen. Een maand waarvan het
    gemiddelde boven het algehele gemiddelde maal ``piek_factor`` uitkomt, geldt als piek.
    Is de reeks korter dan ``minimum_maanden`` (standaard een jaar), dan is er geen reeks om
    een piek tegen af te zetten en meldt de functie dat er te weinig is.
    """
    per_maand_totaal: dict[int, int] = {}
    per_maand_aantal: dict[int, int] = {}
    for regel in gebeurtenissen or []:
        datum = str(regel.get("datum", ""))
        if len(datum) < 7:
            continue
        try:
            nummer = int(datum[5:7])
        except ValueError:
            continue
        if not 1 <= nummer <= 12:
            continue
        per_maand_totaal[nummer] = per_maand_totaal.get(nummer, 0) + int(regel.get("bytes", 0) or 0)
        per_maand_aantal[nummer] = per_maand_aantal.get(nummer, 0) + 1
    aantal_maanden = len(per_maand_totaal)
    if aantal_maanden < max(2, int(minimum_maanden)):
        return _onbekend(2289, [{"feit": "maanden_met_gegevens", "aantal": aantal_maanden,
                                 "gevonden": sorted(per_maand_totaal)}],
                         f"Er zijn {aantal_maanden} kalendermaand(en) met gegevens; minstens "
                         f"{max(2, int(minimum_maanden))} zijn nodig om een seizoenspiek te "
                         f"herkennen.")
    gemiddelde_per_maand = {m: per_maand_totaal[m] / per_maand_aantal[m] for m in per_maand_totaal}
    algemeen = sum(gemiddelde_per_maand.values()) / len(gemiddelde_per_maand)
    grens = algemeen * float(piek_factor)
    bewijs = []
    pieken = []
    for maand in sorted(gemiddelde_per_maand):
        gem = gemiddelde_per_maand[maand]
        is_piek = gem > grens
        if is_piek:
            pieken.append(maand)
        bewijs.append({"feit": "maand", "maand": f"{maand:02d}",
                       "gemiddelde_bytes": int(gem), "gemiddelde_tb": _tb(gem),
                       "voorkomens": per_maand_aantal[maand], "piek": is_piek})
    bewijs.append({"feit": "algemeen_gemiddelde_bytes", "bytes": int(algemeen),
                   "tb": _tb(algemeen), "piekgrens_bytes": int(grens)})
    reden = (("Piekmaanden: " + ", ".join(f"{m:02d}" for m in pieken) + ".")
             if pieken else "Geen enkele maand steekt duidelijk boven het gemiddelde uit.")
    return _uitkomst(2289, GOED, bewijs, reden, piekmaanden=pieken,
                     piekgrens_bytes=int(grens), algemeen_gemiddelde_bytes=int(algemeen))


# --------------------------------------------------------------------------
# 2290 — Kosten van koude opslag
# --------------------------------------------------------------------------

def kosten_van_koude_opslag(*, tb: float, koud_laag: str = "koud",
                            vergelijk_laag: str = "warm") -> dict:
    """2290 — Laat zien dat koude opslag per terabyte goedkoper is dan directe schijfruimte.

    De kosten per terabyte komen uit :data:`opslag.opslag_archief.ARCHIEF_LAGEN`, dezelfde
    tabel als optie 52 van het 250-boek gebruikt, zodat er niet twee waarheden over de
    kosten ontstaan. De functie zet de kosten van ``tb`` terabyte in de koude laag
    (LTO-tape) naast de warme laag (directe SSD-archiefschijf) en toont het verschil.
    """
    koud = opslag_archief.archieflaag(koud_laag)
    warm = opslag_archief.archieflaag(vergelijk_laag)
    hoeveelheid = float(tb or 0.0)
    if hoeveelheid <= 0:
        return _onbekend(2290, [{"feit": "tb", "waarde": hoeveelheid}],
                         "Geef een aantal terabyte groter dan nul om de kosten te vergelijken.")
    koud_bedrag = round(hoeveelheid * float(koud["kosten_per_tb"]), 2)
    warm_bedrag = round(hoeveelheid * float(warm["kosten_per_tb"]), 2)
    verschil = round(warm_bedrag - koud_bedrag, 2)
    bewijs = [
        {"feit": "terabyte", "waarde": hoeveelheid},
        {"feit": "koude_laag", "naam": koud["naam"], "medium": koud["medium"],
         "per_tb": koud["kosten_per_tb"], "bedrag": koud_bedrag},
        {"feit": "vergelijk_laag", "naam": warm["naam"], "medium": warm["medium"],
         "per_tb": warm["kosten_per_tb"], "bedrag": warm_bedrag},
        {"feit": "voordeel_koud", "bedrag": verschil},
    ]
    goedkoper = verschil > 0
    reden = (f"Koude opslag ({koud['medium']}) kost {koud['kosten_per_tb']} per TB tegen "
             f"{warm['kosten_per_tb']} voor {warm['medium']}: voor {hoeveelheid} TB scheelt "
             f"dat {verschil}.")
    return _uitkomst(2290, GOED, bewijs, reden, koud_bedrag=koud_bedrag, warm_bedrag=warm_bedrag,
                     verschil=verschil, koud_goedkoper=goedkoper)


# --------------------------------------------------------------------------
# 2291 — Budgetoverschrijding melden
# --------------------------------------------------------------------------

def budgetoverschrijding_melden(*, productie: str, budget_bytes: int, verbruik_bytes: int,
                                verwachte_groei_bytes: int = 0) -> dict:
    """2291 — Een melding zodra een productie zijn opslagbudget dreigt te overschrijden.

    Het verwachte verbruik is wat er al binnen is plus de nog te verwachten groei. Zodra dat
    boven het budget uitkomt, klinkt de melding dat de productie het budget dreigt te
    overschrijden; blijft het eronder, dan klinkt de melding rustig. Een budget van nul of
    minder is geen budget en levert geen melding op.
    """
    naam = str(productie).strip()
    budget = int(budget_bytes)
    if budget <= 0:
        return _onbekend(2291, [{"feit": "productie", "productie": naam,
                                 "budget_bytes": budget}],
                         "Een budget van nul of minder is geen budget; er valt geen "
                         "overschrijding te melden.")
    verbruik = max(0, int(verbruik_bytes))
    groei = int(verwachte_groei_bytes or 0)
    verwacht = verbruik + groei
    dreigt = verwacht > budget
    overschrijding = max(0, verwacht - budget)
    status = AFWIJKING if dreigt else GOED
    melding = (f"LET OP: '{naam}' dreigt het opslagbudget te overschrijden — verwacht "
               f"{_tb(verwacht)} TB tegen een budget van {_tb(budget)} TB "
               f"({_tb(overschrijding)} TB te veel)."
               if dreigt else
               f"'{naam}' blijft binnen het budget: verwacht {_tb(verwacht)} TB van "
               f"{_tb(budget)} TB.")
    bewijs = [{"feit": "productie", "productie": naam, "budget_bytes": budget,
               "budget_tb": _tb(budget)},
              {"feit": "verbruik_bytes", "bytes": verbruik, "tb": _tb(verbruik)},
              {"feit": "verwachte_groei_bytes", "bytes": groei, "tb": _tb(groei)},
              {"feit": "verwacht_bytes", "bytes": verwacht, "tb": _tb(verwacht),
               "overschrijding_bytes": overschrijding}]
    return _uitkomst(2291, status, bewijs, melding, melding=melding, dreigt=dreigt,
                     overschrijding_bytes=overschrijding, verwacht_bytes=verwacht)


# --------------------------------------------------------------------------
# 2292 — Ruimte vrijgeven op termijn
# --------------------------------------------------------------------------

def ruimte_vrijgeven_op_termijn(partijen, *, termijn_dagen: int, nu=None) -> dict:
    """2292 — Geef verlopen ruimte vrij volgens een vaste termijn.

    Elke partij draagt ``productie``, ``bytes`` en ``datum`` (jjjj-mm-dd, het moment waarop
    het materiaal mag verlopen). Is die datum langer dan ``termijn_dagen`` geleden, dan komt
    de partij op de lijst om vrij te geven. Partijen zonder datum worden gemeld als niet te
    beoordelen; hebben álle partijen geen datum, dan meldt de functie dat er te weinig is.
    """
    termijn = int(termijn_dagen)
    if termijn <= 0:
        raise OpslagbudgetError("De termijn moet groter dan nul dagen zijn.")
    vandaag = _als_datum(nu)
    vrij_te_geven, nog_te_gaan, zonder_datum = [], [], []
    for partij in partijen or []:
        naam = str(partij.get("productie", "?"))
        bytes_ = int(partij.get("bytes", 0) or 0)
        ruw = partij.get("datum")
        if not ruw:
            zonder_datum.append({"productie": naam, "bytes": bytes_})
            continue
        moment = _als_datum(ruw)
        verstreken = (vandaag - moment).days
        regel = {"productie": naam, "bytes": bytes_, "tb": _tb(bytes_),
                 "datum": moment.isoformat(), "dagen_geleden": verstreken,
                 "verlopen": verstreken >= termijn}
        (vrij_te_geven if regel["verlopen"] else nog_te_gaan).append(regel)
    if not vrij_te_geven and not nog_te_gaan:
        return _onbekend(2292, zonder_datum,
                         "Geen enkele partij had een datum; er valt niets op termijn vrij te "
                         "geven.")
    vrij_bytes = sum(r["bytes"] for r in vrij_te_geven)
    bewijs = [r for r in vrij_te_geven] + [{"feit": "vrij_te_geven_bytes", "bytes": vrij_bytes,
                                            "tb": _tb(vrij_bytes), "termijn_dagen": termijn}]
    if zonder_datum:
        bewijs.append({"feit": "zonder_datum", "partijen": [r["productie"] for r in zonder_datum]})
    reden = (f"{len(vrij_te_geven)} partij(en) zijn over de termijn van {termijn} dagen en "
             f"geven {_tb(vrij_bytes)} TB vrij."
             if vrij_te_geven else
             f"Geen partij is over de termijn van {termijn} dagen; er valt nog niets vrij te geven.")
    return _uitkomst(2292, GOED, bewijs, reden, vrij_te_geven=vrij_te_geven,
                     nog_te_gaan=nog_te_gaan, zonder_datum=zonder_datum,
                     vrij_te_geven_bytes=vrij_bytes)


# --------------------------------------------------------------------------
# 2293 — Besteld versus aanwezig
# --------------------------------------------------------------------------

def besteld_versus_aanwezig(besteld, aanwezig) -> dict:
    """2293 — Vergelijk wat er aanwezig is met wat er is besteld.

    Beide lijsten bestaan uit regels met ``label`` en ``capaciteit_bytes``. Wat besteld maar
    nog niet aanwezig is, is in afwachting; wat aanwezig maar niet besteld is, is extra. Zijn
    beide lijsten leeg, dan is er niets te vergelijken en meldt de functie dat.
    """
    besteld = list(besteld or [])
    aanwezig = list(aanwezig or [])
    if not besteld and not aanwezig:
        return _onbekend(2293, [{"feit": "besteld", "aantal": 0},
                                {"feit": "aanwezig", "aantal": 0}],
                         "Er is niets besteld en niets aanwezig; er valt niets te vergelijken.")
    labels_aanwezig = {str(r.get("label", "?")): int(r.get("capaciteit_bytes", 0) or 0)
                       for r in aanwezig}
    labels_besteld = {str(r.get("label", "?")): int(r.get("capaciteit_bytes", 0) or 0)
                      for r in besteld}
    ontvangen = sorted(l for l in labels_besteld if l in labels_aanwezig)
    in_afwachting = sorted(l for l in labels_besteld if l not in labels_aanwezig)
    extra = sorted(l for l in labels_aanwezig if l not in labels_besteld)
    bytes_aanwezig = sum(labels_aanwezig.values())
    bytes_in_afwachting = sum(labels_besteld[l] for l in in_afwachting)
    status = AFWIJKING if in_afwachting else GOED
    bewijs = [
        {"feit": "ontvangen", "labels": ontvangen},
        {"feit": "in_afwachting", "labels": in_afwachting,
         "bytes": bytes_in_afwachting, "tb": _tb(bytes_in_afwachting)},
        {"feit": "extra_aanwezig", "labels": extra},
        {"feit": "aanwezig_bytes", "bytes": bytes_aanwezig, "tb": _tb(bytes_aanwezig)},
    ]
    reden = (f"{len(in_afwachting)} bestelling(en) nog niet aanwezig ({_tb(bytes_in_afwachting)} TB); "
             f"{len(ontvangen)} al geleverd."
             if in_afwachting else
             f"Alle {len(ontvangen)} bestelde schijf/schijven zijn aanwezig.")
    return _uitkomst(2293, status, bewijs, reden, ontvangen=ontvangen,
                     in_afwachting=in_afwachting, extra=extra,
                     in_afwachting_bytes=bytes_in_afwachting, aanwezig_bytes=bytes_aanwezig)


# --------------------------------------------------------------------------
# 2294 — Dag van vollopping
# --------------------------------------------------------------------------

def dag_van_vollopping(*, vrij_bytes: int, groei_bytes_per_dag: float, nu=None) -> dict:
    """2294 — Voorspel op welke dag een schijf vol raakt op basis van het huidige tempo.

    De vrije ruimte gedeeld door de groei per dag geeft het aantal dagen tot de schijf vol
    is; met ``nu`` erbij wordt ook de kalenderdatum gegeven. Zonder groei (of met een
    stilstaand tempo) raakt de schijf niet voller en valt er geen dag te voorspellen.
    """
    vrij = int(vrij_bytes)
    if vrij <= 0:
        return _ok_vol(2294, vrij)
    groei = float(groei_bytes_per_dag or 0.0)
    if groei <= 0:
        return _onbekend(2294, [{"feit": "groei_bytes_per_dag", "waarde": groei}],
                         "Er is geen groei per dag bekend; zonder tempo valt geen dag van "
                         "vollopping te voorspellen.")
    dagen = math.ceil(vrij / groei)
    bewijs = [
        {"feit": "vrij_bytes", "bytes": vrij, "tb": _tb(vrij)},
        {"feit": "groei_per_dag_bytes", "bytes": int(groei)},
        {"feit": "dagen_tot_vol", "waarde": dagen},
    ]
    uit = {}
    if nu is not None:
        moment = _als_datum(nu)
        verwacht = moment + timedelta(days=dagen)
        bewijs.append({"feit": "datum_vol", "waarde": verwacht.isoformat()})
        uit["datum_vol"] = verwacht.isoformat()
    reden = (f"Bij {_tb(groei)} TB per dag is de resterende {_tb(vrij)} TB over {dagen} "
             f"dagen vol.")
    return _uitkomst(2294, GOED, bewijs, reden, dagen_tot_vol=dagen, **uit)


def _ok_vol(nummer: int, vrij: int) -> dict:
    """De schijf is al vol: dat is geen voorspelling maar een vaststelling."""
    return _uitkomst(nummer, AFWIJKING,
                     [{"feit": "vrij_bytes", "bytes": vrij, "tb": _tb(vrij)}],
                     "De schijf heeft geen vrije ruimte meer; hij is al vol.")


# --------------------------------------------------------------------------
# 2295 — Kosten per opname-uur
# --------------------------------------------------------------------------

def kosten_per_opname_uur(*, kosten_per_tb_jaar: float, bytes_per_uur: int) -> dict:
    """2295 — Reken uit wat een opname-uur aan opslag kost als hulpmiddel bij het tarief.

    ``bytes_per_uur`` is de werkelijk gemeten omvang van een opname-uur (uit de ingest); die
    wordt niet aangenomen maar meegegeven. De kosten per uur zijn de jaarlijkse prijs per
    terabyte maal het deel van een terabyte dat één opname-uur vult.
    """
    per_tb_jaar = float(kosten_per_tb_jaar or 0.0)
    if per_tb_jaar <= 0:
        return _onbekend(2295, [{"feit": "kosten_per_tb_jaar", "waarde": per_tb_jaar}],
                         "Geen prijs per terabyte per jaar meegegeven; zonder tarief valt er "
                         "niets te rekenen.")
    bytes_uur = int(bytes_per_uur or 0)
    if bytes_uur <= 0:
        return _onbekend(2295, [{"feit": "bytes_per_uur", "waarde": bytes_uur}],
                         "Geen (gemeten) omvang per opname-uur meegegeven; zonder dat getal "
                         "valt de prijs per uur niet te bepalen.")
    tb_per_uur = bytes_uur / TB
    kosten_uur = round(per_tb_jaar * tb_per_uur, 4)
    kosten_dag = round(kosten_uur * 24, 3)
    bewijs = [
        {"feit": "kosten_per_tb_jaar", "waarde": per_tb_jaar},
        {"feit": "bytes_per_uur", "bytes": bytes_uur, "tb_per_uur": round(tb_per_uur, 6)},
        {"feit": "kosten_per_opname_uur", "bedrag": kosten_uur, "per_dag_24u": kosten_dag},
    ]
    reden = (f"Een opname-uur van {_tb(bytes_uur)} TB kost bij {per_tb_jaar} per TB per jaar "
             f"ongeveer {kosten_uur} per uur.")
    return _uitkomst(2295, GOED, bewijs, reden, kosten_per_uur=kosten_uur,
                     kosten_per_dag=kosten_dag, tb_per_uur=round(tb_per_uur, 6))


# --------------------------------------------------------------------------
# 2296 — Noodreserve inbouwen
# --------------------------------------------------------------------------

def noodreserve_inbouwen(*, capaciteit_bytes: int, verbruikt_bytes: int,
                         reserve_procent: float = 10.0) -> dict:
    """2296 — Houd een vaste noodreserve vrij die pas bij uitzondering wordt aangesproken.

    ``reserve_procent`` van de capaciteit blijft gereserveerd; het overige deel is de
    normale werkruimte. Verbruikt wat er is méér dan die werkruimte, dan is de noodreserve
    aangesproken en klinkt de melding dat. Een reserve van honderd procent of meer laat geen
    werkruimte over en wordt geweigerd.
    """
    capaciteit = int(capaciteit_bytes)
    if capaciteit <= 0:
        return _onbekend(2296, [{"feit": "capaciteit_bytes", "waarde": capaciteit}],
                         "De schijf heeft geen capaciteit; er valt geen reserve in te bouwen.")
    procent = float(reserve_procent)
    if not 0.0 <= procent < 100.0:
        raise OpslagbudgetError("De noodreserve moet tussen 0 en 100 procent liggen.")
    reserve = int(capaciteit * procent / 100.0)
    werkruimte = capaciteit - reserve
    verbruikt = max(0, int(verbruikt_bytes))
    aangesproken = verbruikt > werkruimte
    status = AFWIJKING if aangesproken else GOED
    bewijs = [
        {"feit": "capaciteit_bytes", "bytes": capaciteit, "tb": _tb(capaciteit)},
        {"feit": "noodreserve", "bytes": reserve, "tb": _tb(reserve),
         "procent": round(procent, 1)},
        {"feit": "werkruimte", "bytes": werkruimte, "tb": _tb(werkruimte)},
        {"feit": "verbruikt_bytes", "bytes": verbruikt, "tb": _tb(verbruikt),
         "noodreserve_aangesproken": aangesproken},
    ]
    reden = (f"De noodreserve van {_tb(reserve)} TB is aangesproken; er zit meer op de schijf "
             f"dan de werkruimte van {_tb(werkruimte)} TB."
             if aangesproken else
             f"De noodreserve van {_tb(reserve)} TB is nog vrij; er is {_tb(werkruimte)} TB "
             f"werkruimte.")
    return _uitkomst(2296, status, bewijs, reden, reserve_bytes=reserve,
                     werkruimte_bytes=werkruimte, aangesproken=aangesproken)


# --------------------------------------------------------------------------
# 2297 — Dagbudget op de set
# --------------------------------------------------------------------------

def dagbudget_op_de_set(*, dagbudget_bytes: int, verbruik_bytes: int | None = None,
                        geschiedenis_pad=None, datum: str | None = None) -> dict:
    """2297 — Een daglimiet die waarschuwt als de ingest meer ruimte vraagt dan gepland.

    ``dagbudget_bytes`` is de limiet voor één draaidag. Het verbruik is een getal
    (``verbruik_bytes``) of wordt opgeteld uit de werkelijk vastgelegde innames van die dag
    in ``geschiedenis_pad`` (met ``datum`` als filter). Zonder verbruik en zonder
    geschiedenis valt er niets te vergelijken.
    """
    budget = int(dagbudget_bytes)
    if budget <= 0:
        return _onbekend(2297, [{"feit": "dagbudget_bytes", "waarde": budget}],
                         "Een dagbudget van nul of minder is geen limiet.")
    herkomst = "opgegeven"
    if verbruik_bytes is None and geschiedenis_pad is not None:
        gebruik = _gebruik_uit_geschiedenis(pad=geschiedenis_pad, datum=datum or "")
        verbruik_bytes = gebruik["bytes"]
        herkomst = f"geschiedenis ({gebruik['regels']} inname(s))"
    if verbruik_bytes is None:
        return _onbekend(2297, [{"feit": "dagbudget_bytes", "waarde": budget},
                                {"feit": "verbruik_bytes", "waarde": None}],
                         "Er is geen verbruik van de dag bekend; geef verbruik_bytes mee of "
                         "een geschiedenisbestand met datum.")
    verbruik = max(0, int(verbruik_bytes))
    over = verbruik > budget
    status = AFWIJKING if over else GOED
    bewijs = [
        {"feit": "dagbudget_bytes", "bytes": budget, "tb": _tb(budget)},
        {"feit": "verbruik_bytes", "bytes": verbruik, "tb": _tb(verbruik), "herkomst": herkomst},
        {"feit": "verschil_bytes", "bytes": verbruik - budget, "tb": _tb(verbruik - budget)},
    ]
    reden = (f"De ingest vroeg vandaag {_tb(verbruik)} TB, meer dan het dagbudget van "
             f"{_tb(budget)} TB." if over else
             f"De ingest van vandaag ({_tb(verbruik)} TB) blijft binnen het dagbudget van "
             f"{_tb(budget)} TB.")
    return _uitkomst(2297, status, bewijs, reden, dagbudget_bytes=budget,
                     verbruik_bytes=verbruik, over_budget=over)


# --------------------------------------------------------------------------
# 2298 — Extra ruimte voor proxies
# --------------------------------------------------------------------------

def extra_ruimte_voor_proxies(*, bruto_bytes: int, proxy_factor: float = 0.15,
                              leverbestanden_bytes: int = 0) -> dict:
    """2298 — Laat zien hoeveel ruimte proxies of leverbestanden extra kosten.

    Bovenop de ruwe ``bruto_bytes`` komen de proxies (``proxy_factor`` maal het bruto, een
    instelbaar deel) en eventueel de leverbestanden als vast bedrag. Zonder bruto-omvang valt
    de extra ruimte niet te bepalen.
    """
    bruto = int(bruto_bytes)
    if bruto <= 0:
        return _onbekend(2298, [{"feit": "bruto_bytes", "waarde": bruto}],
                         "Geen bruto-omvang meegegeven; zonder die omvang valt de extra "
                         "ruimte voor proxies niet te bepalen.")
    factor = float(proxy_factor or 0.0)
    if factor < 0:
        raise OpslagbudgetError("De proxyfactor kan niet negatief zijn.")
    proxy = int(bruto * factor)
    lever = max(0, int(leverbestanden_bytes or 0))
    extra = proxy + lever
    totaal = bruto + extra
    bewijs = [
        {"feit": "bruto_bytes", "bytes": bruto, "tb": _tb(bruto)},
        {"feit": "proxies", "bytes": proxy, "proxyfactor": round(factor, 3), "tb": _tb(proxy)},
        {"feit": "leverbestanden_bytes", "bytes": lever, "tb": _tb(lever)},
        {"feit": "extra_bytes", "bytes": extra, "tb": _tb(extra),
         "aandeel_van_totaal": round(extra / totaal, 3) if totaal else 0.0},
        {"feit": "totaal_bytes", "bytes": totaal, "tb": _tb(totaal)},
    ]
    reden = (f"Proxies en leverbestanden kosten {_tb(extra)} TB extra bovenop de "
             f"{_tb(bruto)} TB ruwe bestanden; samen {_tb(totaal)} TB.")
    return _uitkomst(2298, GOED, bewijs, reden, proxy_bytes=proxy, extra_bytes=extra,
                     totaal_bytes=totaal)


# --------------------------------------------------------------------------
# 2299 — Cloudopslag naast schijf
# --------------------------------------------------------------------------

def cloudopslag_naast_schijf(*, tb: float, cloud_per_tb_maand: float,
                             schijf_per_tb_jaar: float, jaren: int = 1) -> dict:
    """2299 — Zet de maandkosten van cloudopslag naast die van lokale schijven.

    ``cloud_per_tb_maand`` en ``schijf_per_tb_jaar`` zijn de tarieven die de aanroeper
    aanlevert; de software kent ze niet en verzint ze niet. Voor ``tb`` terabyte wordt de
    cloudprijs over de hele periode (maandkosten maal twaalf maal ``jaren``) naast de
    schijfprijs gezet, en de goedkoopste als zodanig benoemd.
    """
    hoeveelheid = float(tb or 0.0)
    if hoeveelheid <= 0:
        return _onbekend(2299, [{"feit": "tb", "waarde": hoeveelheid}],
                         "Geef een aantal terabyte groter dan nul om te vergelijken.")
    if cloud_per_tb_maand is None or schijf_per_tb_jaar is None:
        return _onbekend(2299, [{"feit": "cloud_per_tb_maand", "waarde": cloud_per_tb_maand},
                                {"feit": "schijf_per_tb_jaar", "waarde": schijf_per_tb_jaar}],
                         "Zowel het cloudtarief als het schijftarief is nodig; zonder één van "
                         "beide valt er niets naast elkaar te zetten.")
    periode = max(1, int(jaren))
    cloud_bedrag = round(hoeveelheid * float(cloud_per_tb_maand) * 12 * periode, 2)
    schijf_bedrag = round(hoeveelheid * float(schijf_per_tb_jaar) * periode, 2)
    goedkoopste = "cloud" if cloud_bedrag < schijf_bedrag else (
        "schijf" if schijf_bedrag < cloud_bedrag else "gelijk")
    verschil = round(abs(cloud_bedrag - schijf_bedrag), 2)
    bewijs = [
        {"feit": "terabyte", "waarde": hoeveelheid, "jaren": periode},
        {"feit": "cloud", "per_tb_maand": float(cloud_per_tb_maand), "bedrag": cloud_bedrag},
        {"feit": "schijf", "per_tb_jaar": float(schijf_per_tb_jaar), "bedrag": schijf_bedrag},
        {"feit": "goedkoopste", "waarde": goedkoopste, "verschil": verschil},
    ]
    reden = (f"Voor {hoeveelheid} TB over {periode} jaar: cloud {cloud_bedrag} tegen schijf "
             f"{schijf_bedrag} — {goedkoopste} is het voordeligst.")
    return _uitkomst(2299, GOED, bewijs, reden, cloud_bedrag=cloud_bedrag,
                     schijf_bedrag=schijf_bedrag, goedkoopste=goedkoopste, verschil=verschil)


# --------------------------------------------------------------------------
# 2300 — Meerjarenprognose opslag
# --------------------------------------------------------------------------

def meerjarenprognose_opslag(*, start_bytes: int, groei_per_jaar: float,
                             capaciteit_bytes: int | None = None, jaren: int = 3,
                             aankoop_stap_bytes: int | None = None) -> dict:
    """2300 — Een meerjarenprognose met aanbevolen aankopen per jaar.

    Vanaf ``start_bytes`` groeit het volume elk jaar met ``groei_per_jaar`` bytes. De functie
    rekent het verwachte volume per jaar uit. Is er een ``capaciteit_bytes``, dan wordt per
    jaar aangegeven of die toereikend is en — met ``aankoop_stap_bytes`` als vaste
    aankoopgrootte — hoeveel er bijgekocht moet worden. Zonder groeigetal valt er geen
    prognose te geven; de functie meldt dat dan met de reden.
    """
    start = int(start_bytes)
    if start <= 0:
        return _onbekend(2300, [{"feit": "start_bytes", "waarde": start}],
                         "Geen beginvolume meegegeven; zonder begin valt geen prognose te geven.")
    if groei_per_jaar is None:
        return _onbekend(2300, [{"feit": "groei_per_jaar", "waarde": groei_per_jaar}],
                         "Geen groei per jaar meegegeven; zonder groei valt er geen "
                         "meerjarenprognose te geven.")
    groei = float(groei_per_jaar)
    if groei < 0:
        raise OpslagbudgetError("De groei per jaar kan niet negatief zijn.")
    periode = max(1, int(jaren))
    capaciteit = int(capaciteit_bytes) if capaciteit_bytes is not None else None
    stap = int(aankoop_stap_bytes) if aankoop_stap_bytes else None
    bewijs = []
    prognose = []
    tekort = False
    for jaar in range(1, periode + 1):
        volume = start + groei * jaar
        regel = {"feit": "jaar", "jaar": jaar, "verwacht_bytes": int(volume),
                 "verwacht_tb": _tb(volume)}
        if capaciteit is not None:
            toereikend = volume <= capaciteit
            regel["capaciteit_bytes"] = capaciteit
            regel["capaciteit_tb"] = _tb(capaciteit)
            regel["toereikend"] = toereikend
            if not toereikend:
                tekort = True
                tekort_bytes = int(volume - capaciteit)
                regel["tekort_bytes"] = tekort_bytes
                regel["tekort_tb"] = _tb(tekort_bytes)
                if stap:
                    regel["aan_te_kopen_stappen"] = math.ceil(tekort_bytes / stap)
                    regel["aan_te_kopen_bytes"] = (
                        math.ceil(tekort_bytes / stap) * stap)
        bewijs.append(regel)
        prognose.append(regel)
    if capaciteit is None:
        status = GOED
        reden = (f"Prognose over {periode} jaar: van {_tb(start)} TB naar "
                 f"{_tb(start + groei * periode)} TB (geen capaciteit meegegeven, dus geen "
                 f"aankoopadvies).")
    else:
        status = AFWIJKING if tekort else GOED
        reden = (f"Over {periode} jaar groeit het volume naar {_tb(start + groei * periode)} TB "
                 f"tegen een capaciteit van {_tb(capaciteit)} TB: "
                 + ("bijkoop nodig." if tekort else "capaciteit blijft toereikend."))
    return _uitkomst(2300, status, bewijs, reden, prognose=prognose,
                     eind_bytes=int(start + groei * periode), capaciteit_bytes=capaciteit)


# --------------------------------------------------------------------------
# De optietabel en de beschrijving
# --------------------------------------------------------------------------

#: De twintig opties van groep DM met per optie het nummer, de titel en de functie die het
#: echte werk doet. ``nummer`` is het nummer in het zesde optieboek (2281-2300).
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2281, "Budget per productie", "budget_per_productie"),
    (2282, "Prognose op opnametempo", "prognose_op_opnametempo"),
    (2283, "Groeicurve van de opslag", "groeicurve_van_de_opslag"),
    (2284, "Drempel per schijf", "drempel_per_schijf"),
    (2285, "Prijs per terabyte opslag", "prijs_per_terabyte_opslag"),
    (2286, "Levensduur van een volume", "levensduur_van_een_volume"),
    (2287, "Ruimte voor ruwe bestanden", "ruimte_voor_ruwe_bestanden"),
    (2288, "Bewaartermijn meetellen", "bewaartermijn_meetellen"),
    (2289, "Seizoenspieken voorspellen", "seizoenspieken_voorspellen"),
    (2290, "Kosten van koude opslag", "kosten_van_koude_opslag"),
    (2291, "Budgetoverschrijding melden", "budgetoverschrijding_melden"),
    (2292, "Ruimte vrijgeven op termijn", "ruimte_vrijgeven_op_termijn"),
    (2293, "Besteld versus aanwezig", "besteld_versus_aanwezig"),
    (2294, "Dag van vollopping", "dag_van_vollopping"),
    (2295, "Kosten per opname-uur", "kosten_per_opname_uur"),
    (2296, "Noodreserve inbouwen", "noodreserve_inbouwen"),
    (2297, "Dagbudget op de set", "dagbudget_op_de_set"),
    (2298, "Extra ruimte voor proxies", "extra_ruimte_voor_proxies"),
    (2299, "Cloudopslag naast schijf", "cloudopslag_naast_schijf"),
    (2300, "Meerjarenprognose opslag", "meerjarenprognose_opslag"),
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
    regels = ["Opslagbudget en prognose (zesde boek 2281-2300)", ""]
    for nummer, titel, functienaam in OPTIES:
        regels.append(f"{nummer:>4}  {titel:<32} {functienaam}")
    regels += ["", "Niet na te rekenen feiten (staan met de reden in NOG_NA_TE_GAAN):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)


__all__ = [
    "OpslagbudgetError", "NOG_NA_TE_GAAN", "OPTIES", "MIB",
    "budget_per_productie", "prognose_op_opnametempo", "groeicurve_van_de_opslag",
    "drempel_per_schijf", "prijs_per_terabyte_opslag", "levensduur_van_een_volume",
    "ruimte_voor_ruwe_bestanden", "bewaartermijn_meetellen", "seizoenspieken_voorspellen",
    "kosten_van_koude_opslag", "budgetoverschrijding_melden", "ruimte_vrijgeven_op_termijn",
    "besteld_versus_aanwezig", "dag_van_vollopping", "kosten_per_opname_uur",
    "noodreserve_inbouwen", "dagbudget_op_de_set", "extra_ruimte_voor_proxies",
    "cloudopslag_naast_schijf", "meerjarenprognose_opslag", "tabel", "beschrijf",
]
