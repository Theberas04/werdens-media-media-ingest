"""Dag- en weekrapportage: groep EB van het zesde optieboek (opties 2581-2600).

Deze module maakt de rapporten die een draaidag, een week, een maand of een jaar
samenvatten: van het dagrapport van de ingest tot het jaaroverzicht van de
opdrachten. Elke optie is een echte functie die narekent wat er werkelijk is
vastgelegd en daar een rapport van maakt — geen tabel met losse teksten.

Er wordt niets nagebouwd. Waar de gegevens al bestaan, komen ze uit de bestaande
modules:

* De innames van een dag, week of maand komen uit :mod:`applicatie.history`
  (:func:`lees_geschiedenis`, :func:`week_samenvatting`), dezelfde bron als het
  weekoverzicht van de app.
* De opleveringen (manifests met klant, productie, kaart, bytes) en hun totalen
  komen uit :mod:`klant.rapportage` (:func:`totalen`, :func:`omvang`,
  :func:`per_klant`).
* De schijfruimte per schijf en het oordeel daarover komen uit
  :func:`applicatie.kofferstatus.schijven_van`; de leesbare tijdsduur uit
  :func:`applicatie.kofferstatus.duur_tekst`.

Per optie één functie met een Nederlandse docstring in WAT/HOE-vorm; kleinere
zuivere helpers staan erboven. Elke functie levert de vaste vorm
``{"nummer", "status", "bewijs", "reden"}`` plus de eigen velden. ``bewijs`` is
een lijst met de feiten waarop het oordeel rust; ``reden`` is leeg als er niets
te melden valt.

Wat de software niet uit zichzelf kan weten — wie wat innam, hoeveel uur er per
productie is gewerkt, de standaardfasen van een productie, de schrijfsnelheid per
schijf, en de teams en afdelingen — wordt niet verzonnen. Zulke functies melden
"niet vast te stellen" met de reden uit :data:`NOG_NA_TE_GAAN` of vragen het
gegeven als invoer.
"""
from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from applicatie import history, kofferstatus
from klant import rapportage

#: Statuswaarden die deze module gebruikt, gelijk aan de rest van de software.
GOED = "goed"
AFWIJKING = "afwijking"
ONBEKEND = "niet vast te stellen"
LEEG = "leeg"

#: De standaardtijd waarop een dagrapport wordt gemaakt als er niets is ingesteld.
STANDAARD_RAPPORTTIJD = "23:00"

#: Feiten die in de gegevens ontbreken en daarom nooit worden gegokt. Elke functie
#: die zo'n feit tegenkomt meldt "niet vast te stellen" met de reden hieruit, in
#: plaats van een getal of een naam aan te nemen.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {
        "onderwerp": "Wie wat heeft ingenomen",
        "waarom": (
            "De geschiedenis van de innames legt kaart, productie, moment en bytes "
            "vast, maar geen operator. Wie een kaart heeft ingenomen staat in geen "
            "enkel bestand dat deze software bijhoudt; rapportage per operator kan "
            "dus alleen uit registraties die de aanroeper zelf aanlevert, anders "
            "meldt de functie 'niet vast te stellen' in plaats van een naam te gokken."
        ),
    },
    {
        "onderwerp": "Gewerkte uren per productie",
        "waarom": (
            "Uren worden nergens in deze software bijgehouden; de inname kent bytes "
            "en bestanden, geen uren. Een urenoverzicht vraagt dus om registraties "
            "met uren die de aanroeper meegaf. Zonder die invoer wordt er geen uur "
            "bij elkaar opgeteld dat niemand heeft gemeten."
        ),
    },
    {
        "onderwerp": "De standaardfasen van een productie",
        "waarom": (
            "Van inname tot levering lopen de fasen per productie uiteen en staan ze "
            "in geen algemeen bestand. De voortgang in cijfers kan alleen uit een "
            "fasenlijst die de aanroeper aanlevert; zonder die lijst meldt de functie "
            "dat de fasen niet bekend zijn in plaats van een percentage te verzinnen."
        ),
    },
    {
        "onderwerp": "De schrijfsnelheid per schijf",
        "waarom": (
            "De gemeten doorvoer hoort bij een inname, niet bij een schijf, en de "
            "software onthoudt niet op welke schijf een inname liep. Een "
            "snelheidsrapport per schijf kan dus alleen uit metingen die de "
            "aanroeper per schijf aanlevert; anders is er niets om tegen af te zetten."
        ),
    },
    {
        "onderwerp": "De teams van een productie",
        "waarom": (
            "Welke mensen bij welk team horen, staat niet in deze software: de "
            "inname kent kaarten en producties, geen teams. Een verslag per team "
            "vraagt dus om registraties met een team erbij; zonder dat wordt er geen "
            "team bedacht."
        ),
    },
    {
        "onderwerp": "De afdelingen van een productie",
        "waarom": (
            "De indeling per afdeling is geen gegeven van de ingest. Een "
            "verzamelrapport per maand kan alleen per afdeling bundelen als de "
            "dagrapporten zelf een afdeling meedragen; anders blijft de bundeling op "
            "één geheel en wordt er geen afdeling verzonnen."
        ),
    },
)


class DagrapportageError(ValueError):
    """Een rapportagehandeling die niet kan of niet zou moeten — met uitleg."""


# --------------------------------------------------------------------------
# Zuivere helpers
# --------------------------------------------------------------------------

def _nu() -> datetime:
    """Het huidige moment in UTC."""
    return datetime.now(timezone.utc)


def _datum(waarde) -> date:
    """Maak van tekst, datum of moment een datum; weiger iets anders luid."""
    if waarde is None:
        return _nu().date()
    if isinstance(waarde, datetime):
        return waarde.date()
    if isinstance(waarde, date):
        return waarde
    try:
        return date.fromisoformat(str(waarde)[:10])
    except ValueError as fout:
        raise DagrapportageError(f"'{waarde}' is geen datum (gebruik jjjj-mm-dd)") from fout


def _moment(tekst) -> datetime | None:
    """Lees een ISO-tijdstip; geeft ``None`` als het niet te lezen is."""
    try:
        moment = datetime.fromisoformat(str(tekst).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment


def _iso_week(tekst) -> str:
    """Het ISO-weeknummer (``jjjj-Www``) van een ISO-tijdstip, of leeg."""
    moment = _moment(tekst)
    if moment is None:
        return ""
    jaar, week, _ = moment.isocalendar()
    return f"{jaar}-W{week:02d}"


def _feiten(soort: str, **velden) -> dict:
    """Eén feit voor de ``bewijs``-lijst: ``{"feit": soort, ...}``."""
    return {"feit": soort, **velden}


def _uitkomst(nummer: int, status: str, bewijs: list, reden: str = "", **extra) -> dict:
    """De vaste uitkomstvorm: nummer, status, bewijs (lijst feiten) en reden."""
    uit = {"nummer": nummer, "status": status, "bewijs": list(bewijs), "reden": str(reden or "")}
    uit.update(extra)
    return uit


def _reden(onderwerp: str) -> str:
    """De reden uit :data:`NOG_NA_TE_GAAN` voor een onderwerp dat niet te bepalen is."""
    for punt in NOG_NA_TE_GAAN:
        if punt["onderwerp"] == onderwerp:
            return punt["waarom"]
    return ""


def _regels_van_dag(pad, datum: str) -> list[dict]:
    """De inname-regels uit de geschiedenis van één dag (``jjjj-mm-dd``)."""
    return [r for r in history.lees_geschiedenis(pad) if str(r.get("utc", ""))[:10] == datum]


def _totalen_van_regels(regels: list[dict]) -> dict:
    """Tel kaarten, bestanden, bytes en mislukte innames uit een reeks regels."""
    kaarten = sorted({str(r.get("kaart", "")) for r in regels if r.get("kaart")})
    return {
        "innames": len(regels),
        "kaarten": len(kaarten),
        "card_ids": kaarten,
        "bestanden": sum(int(r.get("bestanden") or 0) for r in regels),
        "bytes": sum(int(r.get("bytes") or 0) for r in regels),
        "mislukt": sum(1 for r in regels if str(r.get("status", "")) not in ("", "verified")),
    }


def _tijd_ok(tekst) -> str | None:
    """Een tijd als ``UU:MM`` valideren; geeft de nette vorm of ``None``."""
    ruw = str(tekst or "").strip()
    if len(ruw) not in (4, 5):
        return None
    if len(ruw) == 4 and ruw.isdigit():
        ruw = f"{ruw[:2]}:{ruw[2:]}"
    deel = ruw.split(":")
    if len(deel) != 2 or not all(d.isdigit() for d in deel):
        return None
    uur, minuut = int(deel[0]), int(deel[1])
    if not (0 <= uur <= 23 and 0 <= minuut <= 59):
        return None
    return f"{uur:02d}:{minuut:02d}"


# --------------------------------------------------------------------------
# 2581 — Dagrapport van de ingest
# --------------------------------------------------------------------------

def dagrapport_van_de_ingest(pad=None, *, datum=None, uit: str | Path | None = None) -> dict:
    """2581 — Aan het einde van de dag een rapport van alles wat er is ingenomen.

    WAT: telt per dag de innames, kaarten, bestanden en bytes uit de geschiedenis
    en zet die in een rapport; met ``uit`` erbij gaat het rapport als markdown
    naar dat bestand.
    HOE: de dag wordt gelezen met :func:`applicatie.history.lees_geschiedenis`,
    zodat er één waarheid blijft over wat er is ingenomen. Is er niets die dag,
    dan is de status ``leeg`` met de reden in plaats van een leeg rapport dat op
    "alles in orde" lijkt.
    """
    dag = _datum(datum).isoformat()
    regels = _regels_van_dag(pad, dag)
    cijfers = _totalen_van_regels(regels)
    if not regels:
        return _uitkomst(2581, LEEG,
                         [_feiten("dag", datum=dag, innames=0)],
                         f"Op {dag} zijn geen innames vastgelegd; er valt niets te "
                         "rapporteren.", datum=dag, **cijfers)
    regels_bewijs = [
        _feiten("inname", kaart=r.get("kaart", ""), productie=r.get("productie", ""),
                bestanden=int(r.get("bestanden") or 0), bytes=int(r.get("bytes") or 0),
                status=str(r.get("status", "")))
        for r in regels
    ]
    tekst = (
        f"# Dagrapport {dag}\n\n"
        f"- Innames: **{cijfers['innames']}**\n"
        f"- Kaarten: **{cijfers['kaarten']}**\n"
        f"- Bestanden: **{cijfers['bestanden']}**\n"
        f"- Samen: **{rapportage.omvang(cijfers['bytes'])}**\n"
    )
    if cijfers["mislukt"]:
        tekst += f"- Let op: **{cijfers['mislukt']}** inname(s) zonder bevestiging.\n"
    geschreven = None
    if uit is not None:
        bestemming = Path(uit)
        bestemming.parent.mkdir(parents=True, exist_ok=True)
        bestemming.write_text(tekst, encoding="utf-8")
        geschreven = bestemming.as_posix()
    return _uitkomst(2581, GOED, regels_bewijs,
                     f"Dagrapport van {dag}: {cijfers['innames']} inname(s), "
                     f"{rapportage.omvang(cijfers['bytes'])}.",
                     datum=dag, tekst=tekst, geschreven=geschreven, **cijfers)


# --------------------------------------------------------------------------
# 2582 — Weekoverzicht per klant
# --------------------------------------------------------------------------

def _binnen(oplevering: dict, vanaf: date, tot: date) -> bool:
    """Of een oplevering binnen de periode valt (op basis van het moment)."""
    moment = oplevering.get("moment")
    if isinstance(moment, datetime):
        dag = moment.date()
    elif moment is None:
        return False
    else:
        dag = _datum(moment)
    return vanaf <= dag <= tot


def weekoverzicht_per_klant(opleveringen, *, vanaf=None, tot=None) -> dict:
    """2582 — Per klant een weekoverzicht met de draaidagen en het materiaal.

    WAT: groepeert de opleveringen van één week per klant en telt per klant de
    draaidagen (verschillende datums), het aantal kaarten en de omvang.
    HOE: de week loopt van ``vanaf`` tot ``tot`` (standaard zeven dagen vanaf
    ``vanaf``). De totalen per klant komen uit :func:`klant.rapportage.totalen`,
    dezelfde rekenwijze als het gewone rapport. Zonder opleveringen in die week
    is de status ``leeg`` met de reden.
    """
    begin = _datum(vanaf)
    eind = _datum(tot) if tot is not None else begin + timedelta(days=6)
    rijen = [o for o in (opleveringen or []) if isinstance(o, dict) and _binnen(o, begin, eind)]
    if not rijen:
        return _uitkomst(2582, LEEG,
                         [_feiten("periode", vanaf=begin.isoformat(), tot=eind.isoformat())],
                         f"Geen opleveringen tussen {begin.isoformat()} en {eind.isoformat()}.",
                         vanaf=begin.isoformat(), tot=eind.isoformat(), klanten=[])
    verdeeld = rapportage.per_klant(rijen)
    bewijs, overzicht = [], []
    for klant, lijst in verdeeld.items():
        momenten = [o["moment"].date() for o in lijst if isinstance(o.get("moment"), datetime)]
        t = rapportage.totalen(lijst)
        regel = {"klant": klant, "opleveringen": t["opleveringen"],
                 "draaidagen": len({d.isoformat() for d in momenten}),
                 "kaarten": t["kaarten"], "bestanden": t["bestanden"], "bytes": t["bytes"],
                 "omvang": rapportage.omvang(t["bytes"])}
        overzicht.append(regel)
        bewijs.append(_feiten("klant", **regel))
    return _uitkomst(2582, GOED, bewijs,
                     f"Weekoverzicht {begin.isoformat()}–{eind.isoformat()}: "
                     f"{len(overzicht)} klant(en).",
                     vanaf=begin.isoformat(), tot=eind.isoformat(), klanten=overzicht)


# --------------------------------------------------------------------------
# 2583 — Maandrapport opstellen
# --------------------------------------------------------------------------

def maandrapport_opstellen(pad=None, *, maand=None, uit: str | Path | None = None) -> dict:
    """2583 — Aan het einde van de maand een overzichtsrapport met de kerncijfers.

    WAT: telt voor één maand (``jjjj-mm``) de innames, kaarten, bestanden, bytes en
    mislukte innames en zet die in een rapport; met ``uit`` erbij als markdown.
    HOE: de maand wordt uit de geschiedenis gelezen met
    :func:`applicatie.history.lees_geschiedenis`; een ontbrekende maand betekent
    ``leeg`` met de reden en niet een rapport met nullen.
    """
    periode = str(maand or "").strip() or _nu().strftime("%Y-%m")
    if len(periode) != 7 or periode[4] != "-":
        raise DagrapportageError(f"'{maand}' is geen maand (gebruik jjjj-mm)")
    regels = [r for r in history.lees_geschiedenis(pad) if str(r.get("utc", ""))[:7] == periode]
    cijfers = _totalen_van_regels(regels)
    if not regels:
        return _uitkomst(2583, LEEG,
                         [_feiten("maand", maand=periode, innames=0)],
                         f"In {periode} zijn geen innames vastgelegd.",
                         maand=periode, **cijfers)
    tekst = (
        f"# Maandrapport {periode}\n\n"
        f"- Innames: **{cijfers['innames']}**\n"
        f"- Kaarten: **{cijfers['kaarten']}**\n"
        f"- Bestanden: **{cijfers['bestanden']}**\n"
        f"- Samen: **{rapportage.omvang(cijfers['bytes'])}**\n"
        f"- Zonder bevestiging: **{cijfers['mislukt']}**\n"
    )
    geschreven = None
    if uit is not None:
        bestemming = Path(uit)
        bestemming.parent.mkdir(parents=True, exist_ok=True)
        bestemming.write_text(tekst, encoding="utf-8")
        geschreven = bestemming.as_posix()
    return _uitkomst(2583, GOED,
                     [_feiten("maand", maand=periode, **cijfers)],
                     f"Maandrapport {periode}: {cijfers['innames']} inname(s), "
                     f"{rapportage.omvang(cijfers['bytes'])}.",
                     maand=periode, tekst=tekst, geschreven=geschreven, **cijfers)


# --------------------------------------------------------------------------
# 2584 — Rapportuna per draaidag
# --------------------------------------------------------------------------

def rapporttijdstip_instellen(productie: str, tijd: str, *,
                              beleid_pad: str | Path) -> dict:
    """2584 — Per productie instellen wanneer het dagrapport automatisch wordt gemaakt.

    WAT: zet het tijdstip (``UU:MM``) waarop het dagrapport voor deze productie
    wordt gemaakt en levert het nieuwe beleid op.
    HOE: het beleid staat in een klein JSON-bestand (productie -> tijd). Een
    ongeldige tijd wordt geweigerd in plaats van stil op de standaardtijd te
    vallen. Zonder instelling geldt :data:`STANDAARD_RAPPORTTIJD`.
    """
    naam = str(productie).strip()
    if not naam:
        return _uitkomst(2584, "geweigerd", [_feiten("productie", productie="")],
                         "Geef een productie mee om een rapporttijd aan te hangen.")
    nette = _tijd_ok(tijd)
    if nette is None:
        return _uitkomst(2584, "geweigerd", [_feiten("tijd", waarde=str(tijd))],
                         f"'{tijd}' is geen geldige tijd; gebruik UU:MM.",
                         productie=naam, tijd=None)
    beleid = _lees_json(beleid_pad)
    if not isinstance(beleid, dict):
        beleid = {}
    beleid[naam] = nette
    _schrijf_json(beleid_pad, beleid)
    return _uitkomst(2584, "ingesteld", [_feiten("productie", productie=naam, tijd=nette)],
                     f"Voor '{naam}' wordt het dagrapport om {nette} gemaakt.",
                     productie=naam, tijd=nette, beleid=beleid)


def rapporttijdstip_voor(productie: str, *, beleid_pad: str | Path,
                         standaard: str = STANDAARD_RAPPORTTIJD) -> str:
    """2584 — Het ingestelde rapporttijdstip van een productie (of de standaard)."""
    beleid = _lees_json(beleid_pad)
    if isinstance(beleid, dict) and str(productie) in beleid:
        nette = _tijd_ok(beleid[str(productie)])
        if nette:
            return nette
    return standaard


# --------------------------------------------------------------------------
# 2585 — Export van het dagrapport
# --------------------------------------------------------------------------

def exporteer_dagrapport(rapport, pad: str | Path, *, formaat: str = "markdown") -> dict:
    """2585 — Het dagrapport exporteren zodat het naar de leiding of klant kan.

    WAT: schrijft een dagrapport weg als markdown of als JSON en meldt waar het
    staat.
    HOE: het rapport is de uitkomst van :func:`dagrapport_van_de_ingest` (of een
    gelijksoortige dict met ``tekst``). Markdown gebruikt de tekst die het rapport
    meedraagt; JSON bewaart het hele rapport. Een leeg rapport of een onbekende
    vorm wordt geweigerd in plaats van een leeg bestand weg te schrijven.
    """
    if not isinstance(rapport, dict) or not rapport:
        return _uitkomst(2585, "geweigerd", [_feiten("rapport", waarde="leeg")],
                         "Er is geen rapport om te exporteren.")
    keuze = str(formaat or "markdown").strip().lower()
    if keuze not in ("markdown", "json"):
        return _uitkomst(2585, "geweigerd", [_feiten("formaat", waarde=keuze)],
                         f"Onbekend formaat '{formaat}'; kies markdown of json.")
    if keuze == "markdown":
        inhoud = str(rapport.get("tekst") or "")
        if not inhoud:
            return _uitkomst(2585, "geweigerd", [_feiten("rapport", waarde="zonder tekst")],
                             "Dit rapport heeft geen tekst om als markdown te exporteren.")
    else:
        inhoud = json.dumps(rapport, ensure_ascii=False, indent=2, default=str)
    bestemming = Path(pad)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    bestemming.write_text(inhoud, encoding="utf-8")
    return _uitkomst(2585, GOED, [_feiten("bestand", pad=bestemming.as_posix(),
                                          formaat=keuze, bytes=len(inhoud.encode("utf-8")))],
                     f"Dagrapport geëxporteerd als {keuze} naar {bestemming.as_posix()}.",
                     pad=bestemming.as_posix(), formaat=keuze)


# --------------------------------------------------------------------------
# 2586 — Rapportage per operator
# --------------------------------------------------------------------------

def rapportage_per_operator(registraties) -> dict:
    """2586 — Per operator bijhouden hoeveel en wat er is ingenomen.

    WAT: telt per operator het aantal innames, bestanden en bytes.
    HOE: de registraties zijn regels met ``operator`` en ``bytes`` (en eventueel
    ``bestanden``). De geschiedenis van deze software kent geen operator (zie
    :data:`NOG_NA_TE_GAAN`), dus zonder registraties met een operator is er niets
    te verdelen en meldt de functie dat met de reden.
    """
    rijen = [r for r in (registraties or []) if isinstance(r, dict)]
    met_operator = [r for r in rijen if str(r.get("operator") or "").strip()]
    if not met_operator:
        return _uitkomst(2586, ONBEKEND, [_feiten("registraties", aantal=len(rijen))],
                         _reden("Wie wat heeft ingenomen"), operators=[])
    verdeeld: dict[str, dict] = {}
    for r in met_operator:
        naam = str(r["operator"]).strip()
        vak = verdeeld.setdefault(naam, {"operator": naam, "innames": 0, "bestanden": 0, "bytes": 0})
        vak["innames"] += 1
        vak["bestanden"] += int(r.get("bestanden") or 0)
        vak["bytes"] += int(r.get("bytes") or 0)
    overzicht = sorted(verdeeld.values(), key=lambda v: (-v["bytes"], v["operator"]))
    bewijs = [_feiten("operator", **v) for v in overzicht]
    return _uitkomst(2586, GOED, bewijs,
                     f"{len(overzicht)} operator(en) verdeeld over {len(met_operator)} inname(s).",
                     operators=overzicht)


# --------------------------------------------------------------------------
# 2587 — Urenoverzicht per productie
# --------------------------------------------------------------------------

def _uren_van(regel: dict):
    """De uren van één regel: een los getal, of het verschil tussen van en tot."""
    if regel.get("uren") is not None:
        try:
            return float(regel["uren"])
        except (TypeError, ValueError):
            return None
    van, tot = _moment(regel.get("van")), _moment(regel.get("tot"))
    if van is not None and tot is not None and tot >= van:
        return round((tot - van).total_seconds() / 3600.0, 2)
    return None


def urenoverzicht_per_productie(registraties) -> dict:
    """2587 — De gewerkte uren per productie bijhouden voor de administratie.

    WAT: telt per productie de uren op uit de registraties.
    HOE: elke registratie draagt ``productie`` en ofwel ``uren``, ofwel een
    ``van`` en ``tot`` (ISO-tijdstippen) waaruit het verschil wordt gerekend. Uren
    worden nergens in deze software bijgehouden (zie :data:`NOG_NA_TE_GAAN`),
    dus zonder zulke registraties meldt de functie dat de uren onbekend zijn.
    """
    rijen = [r for r in (registraties or []) if isinstance(r, dict)]
    per_productie: dict[str, float] = {}
    for r in rijen:
        naam = str(r.get("productie") or "").strip()
        uren = _uren_van(r)
        if not naam or uren is None:
            continue
        per_productie[naam] = round(per_productie.get(naam, 0.0) + uren, 2)
    if not per_productie:
        return _uitkomst(2587, ONBEKEND, [_feiten("registraties", aantal=len(rijen))],
                         _reden("Gewerkte uren per productie"), producties=[])
    overzicht = [{"productie": naam, "uren": per_productie[naam]}
                 for naam in sorted(per_productie)]
    bewijs = [_feiten("productie", **regel) for regel in overzicht]
    totaal = round(sum(per_productie.values()), 2)
    return _uitkomst(2587, GOED, bewijs,
                     f"{totaal} uur over {len(overzicht)} productie(s).",
                     producties=overzicht, totaal_uren=totaal)


# --------------------------------------------------------------------------
# 2588 — Productievoortgang in cijfers
# --------------------------------------------------------------------------

def productievoortgang_in_cijfers(productie: str, *, fasen=None) -> dict:
    """2588 — Een grafiek in cijfers van hoe ver een productie is.

    WAT: rekent uit welk deel van elke fase klaar is en welk deel van de hele
    productie, uitgedrukt in procenten.
    HOE: ``fasen`` is een lijst met per fase ``naam``, ``klaar`` en ``totaal``
    (aantallen of uren). De standaardfasen van een productie staan in geen enkel
    bestand (zie :data:`NOG_NA_TE_GAAN`), dus zonder fasenlijst meldt de functie
    dat de voortgang niet vast te stellen is in plaats van een percentage te
    verzinnen.
    """
    lijst = [f for f in (fasen or []) if isinstance(f, dict)]
    if not lijst:
        return _uitkomst(2588, ONBEKEND,
                         [_feiten("productie", productie=str(productie), fasen=0)],
                         _reden("De standaardfasen van een productie"),
                         productie=str(productie), fasen=[], percentage=None)
    bewijs, klaar_totaal, alles_totaal = [], 0.0, 0.0
    overzicht = []
    for f in lijst:
        naam = str(f.get("naam") or "?")
        klaar = float(f.get("klaar") or 0)
        totaal = float(f.get("totaal") or 0)
        deel = round(klaar / totaal * 100, 1) if totaal else 0.0
        klaar_totaal += klaar
        alles_totaal += totaal
        regel = {"naam": naam, "klaar": klaar, "totaal": totaal, "percentage": deel}
        overzicht.append(regel)
        bewijs.append(_feiten("fase", **regel))
    percentage = round(klaar_totaal / alles_totaal * 100, 1) if alles_totaal else 0.0
    bewijs.append(_feiten("totaal", klaar=klaar_totaal, totaal=alles_totaal,
                          percentage=percentage))
    return _uitkomst(2588, GOED, bewijs,
                     f"'{productie}' is voor {percentage}% klaar over {len(overzicht)} fase(s).",
                     productie=str(productie), fasen=overzicht, percentage=percentage)


# --------------------------------------------------------------------------
# 2589 — Bestandsstatistieken per dag
# --------------------------------------------------------------------------

def bestandsstatistieken_per_dag(registraties) -> dict:
    """2589 — Per dag hoeveel bestanden, van welk formaat en welke omvang.

    WAT: telt per dag het aantal bestanden, de omvang en de verdeling over
    bestandsformaten.
    HOE: elke registratie draagt een ``moment`` (ISO), een ``bytes`` en
    eventueel een ``extensie`` of ``formaat``. Ontbreekt de dag, dan telt die
    regel nergens mee. Zijn er geen bruikbare regels, dan is de status ``leeg``.
    """
    per_dag: dict[str, dict] = {}
    for r in (registraties or []):
        if not isinstance(r, dict):
            continue
        dag = str(r.get("moment", ""))[:10]
        if not dag:
            continue
        vak = per_dag.setdefault(dag, {"datum": dag, "bestanden": 0, "bytes": 0, "formaten": {}})
        vak["bestanden"] += 1
        vak["bytes"] += int(r.get("bytes") or 0)
        formaat = str(r.get("extensie") or r.get("formaat") or "").lower().strip()
        if formaat:
            vak["formaten"][formaat] = vak["formaten"].get(formaat, 0) + 1
    if not per_dag:
        return _uitkomst(2589, LEEG, [_feiten("registraties", aantal=0)],
                         "Geen bestandsgegevens met een dag erbij; er valt niets te tellen.",
                         dagen=[])
    overzicht = []
    for dag in sorted(per_dag):
        vak = per_dag[dag]
        vak["omvang"] = rapportage.omvang(vak["bytes"])
        overzicht.append(vak)
    bewijs = [_feiten("dag", **{"datum": v["datum"], "bestanden": v["bestanden"],
                                "bytes": v["bytes"], "formaten": v["formaten"]})
              for v in overzicht]
    return _uitkomst(2589, GOED, bewijs,
                     f"Bestandsstatistieken over {len(overzicht)} dag(en).",
                     dagen=overzicht)


# --------------------------------------------------------------------------
# 2590 — Foutstatistieken per week
# --------------------------------------------------------------------------

def foutstatistieken_per_week(registraties) -> dict:
    """2590 — Per week welke fouten en waarschuwingen er waren, zodat patronen opvallen.

    WAT: telt per ISO-week de fouten en waarschuwingen en, waar bekend, de soorten.
    HOE: elke registratie draagt een ``moment`` (ISO) en een ``niveau`` (``fout``
    of ``waarschuwing``) plus eventueel een ``soort``. De geschiedenis bewaart
    alleen of een inname slaagde, niet de foutsoort; zonder een ``soort`` per
    regel worden de aantallen wel geteld maar blijven de soorten onbekend en dat
    wordt gemeld.
    """
    per_week: dict[str, dict] = {}
    for r in (registraties or []):
        if not isinstance(r, dict):
            continue
        week = _iso_week(r.get("moment"))
        if not week:
            continue
        vak = per_week.setdefault(week, {"week": week, "fouten": 0, "waarschuwingen": 0,
                                         "soorten": {}, "zonder_soort": 0})
        niveau = str(r.get("niveau") or "").lower()
        if niveau == "waarschuwing":
            vak["waarschuwingen"] += 1
        else:
            vak["fouten"] += 1
        soort = str(r.get("soort") or "").strip()
        if soort:
            vak["soorten"][soort] = vak["soorten"].get(soort, 0) + 1
        else:
            vak["zonder_soort"] += 1
    if not per_week:
        return _uitkomst(2590, LEEG, [_feiten("registraties", aantal=0)],
                         "Geen foutgegevens met een week erbij; er valt niets te tellen.",
                         weken=[])
    overzicht = [per_week[w] for w in sorted(per_week)]
    bewijs = [_feiten("week", **v) for v in overzicht]
    reden = f"Foutstatistieken over {len(overzicht)} week/weken."
    if any(v["zonder_soort"] for v in overzicht):
        reden += " Van een deel van de regels is de foutsoort niet bekend."
    return _uitkomst(2590, GOED, bewijs, reden, weken=overzicht)


# --------------------------------------------------------------------------
# 2591 — Snelheidsrapport per schijf
# --------------------------------------------------------------------------

def snelheidsrapport_per_schijf(metingen, *, paden=None) -> dict:
    """2591 — Per schijf hoe snel er is geschreven, zodat een trage schijf opvalt.

    WAT: telt per schijf de gemeten, de laagste en de hoogste schrijfsnelheid en
    (met ``paden`` erbij) de vrije ruimte en het oordeel van
    :func:`applicatie.kofferstatus.schijven_van`.
    HOE: elke meting draagt ``schijf`` en ``mbps`` (megabyte per seconde). De
    software onthoudt niet op welke schijf een inname liep (zie
    :data:`NOG_NA_TE_GAAN`), dus zonder metingen is er niets om tegen af te
    zetten en meldt de functie dat met de reden.
    """
    rijen = [r for r in (metingen or []) if isinstance(r, dict)]
    per_schijf: dict[str, list[float]] = {}
    for r in rijen:
        naam = str(r.get("schijf") or "").strip()
        if not naam or r.get("mbps") is None:
            continue
        try:
            per_schijf.setdefault(naam, []).append(float(r["mbps"]))
        except (TypeError, ValueError):
            continue
    ruimte = kofferstatus.schijven_van(list(paden)) if paden else []
    ruimte_per = {s.get("naam"): s for s in ruimte}
    if not per_schijf:
        return _uitkomst(2591, ONBEKEND, [_feiten("metingen", aantal=len(rijen))] + ruimte,
                         _reden("De schrijfsnelheid per schijf"), schijven=[])
    overzicht = []
    for naam in sorted(per_schijf):
        waarden = per_schijf[naam]
        regel = {"schijf": naam, "metingen": len(waarden),
                 "gemiddeld_mbps": round(sum(waarden) / len(waarden), 2),
                 "laagste_mbps": round(min(waarden), 2), "hoogste_mbps": round(max(waarden), 2)}
        if naam in ruimte_per:
            regel["vrij_procent"] = ruimte_per[naam].get("vrij_procent")
            regel["oordeel"] = ruimte_per[naam].get("oordeel")
        overzicht.append(regel)
    bewijs = [_feiten("schijf", **regel) for regel in overzicht]
    traag = [r["schijf"] for r in overzicht if r["gemiddeld_mbps"] < 100]
    reden = f"Snelheden van {len(overzicht)} schijf/schijven gemeten."
    if traag:
        reden += " Traag (onder 100 MB/s): " + ", ".join(traag) + "."
    return _uitkomst(2591, GOED, bewijs, reden, schijven=overzicht, traag=traag)


# --------------------------------------------------------------------------
# 2592 — Rapportage naar de leiding
# --------------------------------------------------------------------------

def rapportage_naar_de_leiding(opleveringen=None, *, geschiedenis_pad=None) -> dict:
    """2592 — Een beknopt overzicht met de belangrijkste gebeurtenissen en cijfers.

    WAT: vat het aantal opleveringen, bestanden, kaarten en de omvang samen en
    noemt de gebeurtenissen die aandacht vragen (mislukte of overgeslagen
    bestanden).
    HOE: de cijfers komen uit :func:`klant.rapportage.totalen`. Zijn er geen
    opleveringen maar wel een ``geschiedenis_pad``, dan komt de samenvatting uit
    :func:`applicatie.history.week_samenvatting`. Zonder beide is er niets te
    melden en dat wordt gezegd.
    """
    if not opleveringen and geschiedenis_pad is None:
        return _uitkomst(2592, ONBEKEND, [_feiten("bron", waarde="geen")],
                         "Geen opleveringen en geen geschiedenis: er valt niets aan de "
                         "leiding te melden.")
    if not opleveringen:
        week = history.week_samenvatting(geschiedenis_pad)
        tekst = (
            f"# Overzicht voor de leiding\n\n"
            f"- Innames ({week['periode']['dagen']} dagen): **{week['ingests']}**\n"
            f"- Kaarten: **{week['cards']}**\n"
            f"- Bestanden: **{week['files']}**\n"
            f"- Samen: **{rapportage.omvang(week['bytes'])}**\n"
            f"- Innakes zonder bevestiging: **{week['failed_ingests']}**\n"
        )
        return _uitkomst(2592, GOED, [_feiten("week", **week['periode'],
                                              innames=week['ingests'], bytes=week['bytes'])],
                         f"Samenvatting van de laatste {week['periode']['dagen']} dagen "
                         f"uit de geschiedenis.", tekst=tekst, cijfers=week)
    cijfers = rapportage.totalen(opleveringen)
    tekst = (
        f"# Overzicht voor de leiding\n\n"
        f"- Opleveringen: **{cijfers['opleveringen']}**\n"
        f"- Kaarten: **{cijfers['kaarten']}**\n"
        f"- Klanten: **{cijfers['klanten']}**\n"
        f"- Bestanden: **{cijfers['bestanden']}**\n"
        f"- Samen: **{rapportage.omvang(cijfers['bytes'])}**\n"
        f"- Periode: **{cijfers['eerste']} – {cijfers['laatste']}**\n"
    )
    gebeurtenissen = []
    if cijfers["overgeslagen"] or cijfers["mislukt"]:
        gebeurtenissen.append(f"{cijfers['overgeslagen']} overgeslagen en "
                              f"{cijfers['mislukt']} mislukt bestand(en)")
        tekst += f"- Aandacht: **{gebeurtenissen[-1]}**\n"
    return _uitkomst(2592, GOED,
                     [_feiten("totalen", **{k: cijfers[k] for k in
                                            ("opleveringen", "kaarten", "bestanden", "bytes",
                                             "klanten", "mislukt", "overgeslagen")})],
                     f"Overzicht van {cijfers['opleveringen']} oplevering(en).",
                     tekst=tekst, cijfers=cijfers, gebeurtenissen=gebeurtenissen)


# --------------------------------------------------------------------------
# 2593 — Grafiek van de week
# --------------------------------------------------------------------------

def _staaf(waarde: float, hoogste: float, breedte: int) -> str:
    """Een tekstbalk van ``#`` naar verhouding van de hoogste waarde."""
    if hoogste <= 0:
        return ""
    lengte = int(round(waarde / hoogste * breedte))
    return "#" * max(1 if waarde > 0 else 0, lengte)


def grafiek_van_de_week(dagen=None, *, pad=None, breedte: int = 40) -> dict:
    """2593 — Een eenvoudige grafiek die de week samenvat.

    WAT: zet per dag de omvang uit als een balk in tekst, zodat trends in één
    oogopslag te zien zijn.
    HOE: ``dagen`` is een tabel ``jjjj-mm-dd`` -> bytes of een lijst regels met
    ``datum`` en ``bytes``. Is die er niet maar wel een ``pad``, dan worden de
    dagen uit de geschiedenis opgeteld met
    :func:`applicatie.history.lees_geschiedenis`. Zonder gegevens is de grafiek
    leeg en zegt de functie dat.
    """
    tabel: dict[str, int] = {}
    if isinstance(dagen, dict):
        tabel = {str(k): int(v) for k, v in dagen.items()}
    elif isinstance(dagen, list):
        for r in dagen:
            if isinstance(r, dict) and r.get("datum"):
                tabel[str(r["datum"])] = tabel.get(str(r["datum"]), 0) + int(r.get("bytes") or 0)
    elif pad is not None:
        for r in history.lees_geschiedenis(pad):
            dag = str(r.get("utc", ""))[:10]
            if dag:
                tabel[dag] = tabel.get(dag, 0) + int(r.get("bytes") or 0)
    if not tabel:
        return _uitkomst(2593, LEEG, [_feiten("dagen", aantal=0)],
                         "Geen daggegevens om een grafiek van te maken.", grafiek="")
    volgorde = sorted(tabel)
    hoogste = max(tabel.values())
    regels = ["Omvang per dag:"]
    for dag in volgorde:
        balk = _staaf(tabel[dag], hoogste, int(breedte))
        regels.append(f"{dag}  {balk}  {rapportage.omvang(tabel[dag])}")
    grafiek = "\n".join(regels)
    return _uitkomst(2593, GOED,
                     [_feiten("dag", datum=dag, bytes=tabel[dag]) for dag in volgorde],
                     f"Grafiek van {len(volgorde)} dag(en).",
                     grafiek=grafiek, dagen=tabel)


# --------------------------------------------------------------------------
# 2594 — Automatisch dagverslag
# --------------------------------------------------------------------------

def automatisch_dagverslag(pad=None, *, datum=None) -> dict:
    """2594 — Zonder handwerk aan het einde van de draaidag een kort verslag.

    WAT: stelt uit de geschiedenis van één dag een kort verslag op, met de
    kerncijfers op één regel en de innakes eronder.
    HOE: de dag wordt gelezen met :func:`applicatie.history.lees_geschiedenis`.
    Is er niets op die dag, dan is het verslag leeg met de reden; er wordt geen
    verslag van een lege dag mooier voorgesteld dan het is.
    """
    dag = _datum(datum).isoformat()
    regels = _regels_van_dag(pad, dag)
    cijfers = _totalen_van_regels(regels)
    if not regels:
        return _uitkomst(2594, LEEG, [_feiten("dag", datum=dag, innames=0)],
                         f"{dag}: geen innames vastgelegd, niets te verslaan.",
                         datum=dag, verslag="")
    kop = (f"{dag}: {cijfers['innames']} inname(s), {cijfers['kaarten']} kaart(en), "
           f"{rapportage.omvang(cijfers['bytes'])}.")
    if cijfers["mislukt"]:
        kop += f" Let op: {cijfers['mislukt']} zonder bevestiging."
    regels_tekst = [kop]
    for r in regels:
        regels_tekst.append(f"- {r.get('kaart', '?')}: {r.get('productie', '?')} "
                            f"({rapportage.omvang(int(r.get('bytes') or 0))})")
    return _uitkomst(2594, GOED,
                     [_feiten("dag", datum=dag, **cijfers)],
                     f"Automatisch dagverslag van {dag} opgesteld.",
                     datum=dag, verslag="\n".join(regels_tekst), **cijfers)


# --------------------------------------------------------------------------
# 2595 — Verslag per team
# --------------------------------------------------------------------------

def verslag_per_team(registraties, *, teams=None) -> dict:
    """2595 — Elk team krijgt een eigen verslag met de onderdelen die er voor dat team toe doen.

    WAT: groepeert registraties per team en vat per team het aantal en de omvang
    samen.
    HOE: elke registratie draagt ``team`` en ``bytes``. Welke mensen bij welk team
    horen staat niet in deze software (zie :data:`NOG_NA_TE_GAAN`), dus zonder
    registraties met een team is er niets te verdelen en meldt de functie dat.
    ``teams`` is optioneel: zo worden ook teams met nul registraties gemeld.
    """
    rijen = [r for r in (registraties or []) if isinstance(r, dict)]
    met_team = [r for r in rijen if str(r.get("team") or "").strip()]
    if not met_team:
        return _uitkomst(2595, ONBEKEND, [_feiten("registraties", aantal=len(rijen))],
                         _reden("De teams van een productie"), teams=[])
    verdeeld: dict[str, dict] = {}
    for naam in (teams or []):
        verdeeld.setdefault(str(naam), {"team": str(naam), "registraties": 0, "bytes": 0})
    for r in met_team:
        naam = str(r["team"]).strip()
        vak = verdeeld.setdefault(naam, {"team": naam, "registraties": 0, "bytes": 0})
        vak["registraties"] += 1
        vak["bytes"] += int(r.get("bytes") or 0)
    overzicht = [verdeeld[k] for k in sorted(verdeeld)]
    bewijs = [_feiten("team", **v) for v in overzicht]
    return _uitkomst(2595, GOED, bewijs,
                     f"Verslag over {len(overzicht)} team(s).", teams=overzicht)


# --------------------------------------------------------------------------
# 2596 — Verzamelrapport per maand
# --------------------------------------------------------------------------

def verzamelrapport_per_maand(dagrapporten, *, maand=None) -> dict:
    """2596 — Alle dagrapporten gebundeld tot één maandoverzicht per afdeling.

    WAT: telt de dagrapporten van een maand samen, gebundeld per afdeling.
    HOE: elk dagrapport draagt ``afdeling`` (en eventueel ``datum``, ``innames``,
    ``bytes``). Rapporten zonder afdeling worden apart geteld. De afdeling is
    geen gegeven van de ingest (zie :data:`NOG_NA_TE_GAAN`), dus als geen enkel
    rapport een afdeling meedraagt, wordt er geen afdeling verzonnen.
    """
    lijst = [d for d in (dagrapporten or []) if isinstance(d, dict)]
    met_afdeling = [d for d in lijst if str(d.get("afdeling") or "").strip()]
    if not met_afdeling:
        return _uitkomst(2596, ONBEKEND, [_feiten("dagrapporten", aantal=len(lijst))],
                         _reden("De afdelingen van een productie"), afdelingen=[])
    verdeeld: dict[str, dict] = {}
    for d in met_afdeling:
        naam = str(d["afdeling"]).strip()
        vak = verdeeld.setdefault(naam, {"afdeling": naam, "dagrapporten": 0,
                                         "innames": 0, "bytes": 0})
        vak["dagrapporten"] += 1
        vak["innames"] += int(d.get("innames") or 0)
        vak["bytes"] += int(d.get("bytes") or 0)
    overzicht = [verdeeld[k] for k in sorted(verdeeld)]
    bewijs = [_feiten("afdeling", **v) for v in overzicht]
    return _uitkomst(2596, GOED, bewijs,
                     f"Maandoverzicht {maand or ''} over {len(overzicht)} afdeling(en).".strip(),
                     maand=maand, afdelingen=overzicht)


# --------------------------------------------------------------------------
# 2597 — Klantvriendelijk weekrapport
# --------------------------------------------------------------------------

def klantvriendelijk_weekrapport(klant: str, opleveringen, *, vanaf=None, tot=None) -> dict:
    """2597 — Een begrijpelijk weekrapport dat alleen de klant aangaat.

    WAT: zet voor één klant op welke dagen er is geleverd, hoeveel kaarten en
    hoeveel materiaal, in gewone taal zonder interne termen.
    HOE: de opleveringen van de week (``vanaf`` tot ``tot``, standaard zeven
    dagen) worden op klant en periode gefilterd; de omvang wordt met
    :func:`klant.rapportage.omvang` in leesbare eenheden gegeven. Zonder
    opleveringen voor die klant is het rapport leeg met de reden.
    """
    naam = str(klant).strip()
    begin = _datum(vanaf)
    eind = _datum(tot) if tot is not None else begin + timedelta(days=6)
    rijen = [o for o in (opleveringen or [])
             if isinstance(o, dict) and str(o.get("klant")) == naam and _binnen(o, begin, eind)]
    if not rijen:
        return _uitkomst(2597, LEEG,
                         [_feiten("klant", klant=naam, vanaf=begin.isoformat(),
                                  tot=eind.isoformat())],
                         f"Voor '{naam}' is er in deze week niets geleverd.",
                         klant=naam, vanaf=begin.isoformat(), tot=eind.isoformat())
    t = rapportage.totalen(rijen)
    momenten = sorted({o["moment"].date().isoformat() for o in rijen
                       if isinstance(o.get("moment"), datetime)})
    tekst = (
        f"Beste {naam},\n\n"
        f"In de week van {begin.isoformat()} tot {eind.isoformat()} hebben wij "
        f"{t['opleveringen']} keer materiaal voor u verwerkt.\n"
        f"- Levermomenten: {', '.join(momenten) if momenten else 'onbekend'}\n"
        f"- Kaarten: {t['kaarten']}\n"
        f"- Bestanden: {t['bestanden']}\n"
        f"- Hoeveelheid: {rapportage.omvang(t['bytes'])}\n"
    )
    return _uitkomst(2597, GOED,
                     [_feiten("klant", klant=naam, opleveringen=t["opleveringen"],
                              kaarten=t["kaarten"], bestanden=t["bestanden"], bytes=t["bytes"])],
                     f"Weekrapport voor '{naam}': {t['opleveringen']} levering(en).",
                     klant=naam, vanaf=begin.isoformat(), tot=eind.isoformat(), tekst=tekst)


# --------------------------------------------------------------------------
# 2598 — Rapportage op vaste tijden
# --------------------------------------------------------------------------

def rapportage_op_vaste_tijden(tijden, *, beleid_pad: str | Path | None = None,
                               nu=None) -> dict:
    """2598 — Instellen op welke vaste tijden de rapporten automatisch worden gemaakt.

    WAT: neemt de vaste rapporttijden (``UU:MM``) op, sorteert ze netjes en
    bepaalt welke tijd het eerstvolgende moment is.
    HOE: elke tijd wordt gecontroleerd; één ongeldige tijd weigert de hele lijst,
    zodat er geen half schema ontstaat. Met ``beleid_pad`` wordt het schema in een
    klein JSON-bestand bewaard. Het eerstvolgende moment komt met ``nu`` (anders
    het huidige moment) erbij.
    """
    nette, ongeldig = [], []
    for t in (tijden or []):
        goed = _tijd_ok(t)
        if goed is None:
            ongeldig.append(str(t))
        elif goed not in nette:
            nette.append(goed)
    if ongeldig:
        return _uitkomst(2598, "geweigerd", [_feiten("ongeldig", waarden=ongeldig)],
                         "Ongeldige rapporttijden: " + ", ".join(ongeldig) + "; gebruik UU:MM.",
                         tijden=[], eerstvolgende=None)
    if not nette:
        return _uitkomst(2598, "geweigerd", [_feiten("tijden", aantal=0)],
                         "Geen rapporttijden opgegeven; er valt geen schema op te stellen.",
                         tijden=[], eerstvolgende=None)
    nette.sort()
    nu_moment = nu if isinstance(nu, datetime) else _nu()
    nu_lokaal = nu_moment.astimezone()
    eerstvolgende = None
    for t in nette:
        uur, minuut = int(t[:2]), int(t[3:])
        kandidaat = datetime.combine(nu_lokaal.date(), time(uur, minuut), tzinfo=nu_lokaal.tzinfo)
        if kandidaat > nu_lokaal:
            eerstvolgende = t
            break
    if eerstvolgende is None:
        eerstvolgende = nette[0] + " (morgen)"
    if beleid_pad is not None:
        _schrijf_json(beleid_pad, {"tijden": nette})
    return _uitkomst(2598, "ingesteld",
                     [_feiten("tijden", waarden=nette, eerstvolgende=eerstvolgende)],
                     f"Rapportage op vaste tijden: {', '.join(nette)}.",
                     tijden=nette, eerstvolgende=eerstvolgende)


# --------------------------------------------------------------------------
# 2599 — Vergelijk dag met dag
# --------------------------------------------------------------------------

def vergelijk_dag_met_dag(dag_a: dict, dag_b: dict) -> dict:
    """2599 — De cijfers van twee dagen naast elkaar, zodat afwijkingen opvallen.

    WAT: zet per cijfer (innames, bestanden, bytes) de ene dag naast de andere en
    berekent het verschil.
    HOE: beide dagen zijn dicts met ``datum`` en de cijfers ``innames``,
    ``bestanden`` en ``bytes`` (zoals het dagrapport van
    :func:`dagrapport_van_de_ingest`). Ontbreekt een cijfer, dan wordt het als nul
    geteld en staat dat erbij. Zijn beide dagen gelijk, dan luidt de status
    ``goed``; anders ``afwijking``.
    """
    if not isinstance(dag_a, dict) or not isinstance(dag_b, dict):
        raise DagrapportageError("Geef twee dagen als dicts met hun cijfers mee.")
    velden = ("innames", "bestanden", "bytes")
    bewijs, verschillen, gelijk = [], [], True
    for veld in velden:
        a = int(dag_a.get(veld) or 0)
        b = int(dag_b.get(veld) or 0)
        verschil = b - a
        if verschil:
            gelijk = False
        verschillen.append({"veld": veld, "dag_a": a, "dag_b": b, "verschil": verschil})
        bewijs.append(_feiten("cijfer", veld=veld, dag_a=a, dag_b=b, verschil=verschil))
    status = GOED if gelijk else AFWIJKING
    reden = ("" if gelijk else
             "De dagen verschillen op: " + ", ".join(d["veld"] for d in verschillen if d["verschil"]) + ".")
    return _uitkomst(2599, status, bewijs, reden,
                     datum_a=str(dag_a.get("datum") or ""), datum_b=str(dag_b.get("datum") or ""),
                     verschillen=verschillen)


# --------------------------------------------------------------------------
# 2600 — Jaaroverzicht van opdrachten
# --------------------------------------------------------------------------

def jaaroverzicht_van_opdrachten(opleveringen, *, jaar=None) -> dict:
    """2600 — Een jaaroverzicht met alle opdrachten en hun omvang.

    WAT: groepeert de opleveringen van een jaar per opdracht (productie) en telt
    per opdracht de kaarten, bestanden en omvang.
    HOE: het jaar komt uit het moment van elke oplevering; met ``jaar`` erbij
    wordt daarop gefilterd. De totalen per opdracht komen uit
    :func:`klant.rapportage.totalen`. Zonder opleveringen in dat jaar is het
    overzicht leeg met de reden.
    """
    gekozen = str(jaar).strip() if jaar else None
    rijen = []
    for o in (opleveringen or []):
        if not isinstance(o, dict):
            continue
        moment = o.get("moment")
        if gekozen:
            if isinstance(moment, datetime) and str(moment.year) != gekozen:
                continue
            if not isinstance(moment, datetime) and str(moment)[:4] != gekozen:
                continue
        rijen.append(o)
    if not rijen:
        return _uitkomst(2600, LEEG, [_feiten("jaar", jaar=gekozen or "alles", opleveringen=0)],
                         "Geen opleveringen in dit jaar.", jaar=gekozen, opdrachten=[])
    verdeeld = rapportage.per_productie(rijen)
    overzicht = []
    bewijs = []
    for opdracht, lijst in verdeeld.items():
        t = rapportage.totalen(lijst)
        regel = {"opdracht": opdracht, "opleveringen": t["opleveringen"],
                 "kaarten": t["kaarten"], "bestanden": t["bestanden"], "bytes": t["bytes"],
                 "omvang": rapportage.omvang(t["bytes"])}
        overzicht.append(regel)
        bewijs.append(_feiten("opdracht", **regel))
    return _uitkomst(2600, GOED, bewijs,
                     f"Jaaroverzicht {gekozen or '(alle jaren)'}: {len(overzicht)} opdracht(en).",
                     jaar=gekozen, opdrachten=overzicht)


# --------------------------------------------------------------------------
# Kleine JSON-hulpmiddelen (voor het beleid van 2584 en 2598)
# --------------------------------------------------------------------------

def _lees_json(pad: str | Path):
    """Lees een JSON-bestand; geeft ``None`` als het er niet is of onleesbaar is."""
    pad = Path(pad)
    if not pad.is_file():
        return None
    try:
        return json.loads(pad.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _schrijf_json(pad: str | Path, gegevens) -> None:
    """Schrijf een JSON-bestand weg zodat het nooit half op schijf staat."""
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    tijdelijk = pad.with_name(pad.name + ".tmp")
    tijdelijk.write_text(json.dumps(gegevens, ensure_ascii=False, indent=2), encoding="utf-8")
    tijdelijk.replace(pad)


# --------------------------------------------------------------------------
# De optietabel en de beschrijving
# --------------------------------------------------------------------------

#: De twintig opties van groep EB met per optie het nummer, de titel en de functie
#: die het echte werk doet. ``nummer`` is het nummer in het zesde optieboek (2581-2600).
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2581, "Dagrapport van de ingest", "dagrapport_van_de_ingest"),
    (2582, "Weekoverzicht per klant", "weekoverzicht_per_klant"),
    (2583, "Maandrapport opstellen", "maandrapport_opstellen"),
    (2584, "Rapportuna per draaidag", "rapporttijdstip_instellen"),
    (2585, "Export van het dagrapport", "exporteer_dagrapport"),
    (2586, "Rapportage per operator", "rapportage_per_operator"),
    (2587, "Urenoverzicht per productie", "urenoverzicht_per_productie"),
    (2588, "Productievoortgang in cijfers", "productievoortgang_in_cijfers"),
    (2589, "Bestandsstatistieken per dag", "bestandsstatistieken_per_dag"),
    (2590, "Foutstatistieken per week", "foutstatistieken_per_week"),
    (2591, "Snelheidsrapport per schijf", "snelheidsrapport_per_schijf"),
    (2592, "Rapportage naar de leiding", "rapportage_naar_de_leiding"),
    (2593, "Grafiek van de week", "grafiek_van_de_week"),
    (2594, "Automatisch dagverslag", "automatisch_dagverslag"),
    (2595, "Verslag per team", "verslag_per_team"),
    (2596, "Verzamelrapport per maand", "verzamelrapport_per_maand"),
    (2597, "Klantvriendelijk weekrapport", "klantvriendelijk_weekrapport"),
    (2598, "Rapportage op vaste tijden", "rapportage_op_vaste_tijden"),
    (2599, "Vergelijk dag met dag", "vergelijk_dag_met_dag"),
    (2600, "Jaaroverzicht van opdrachten", "jaaroverzicht_van_opdrachten"),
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
    regels = ["Dag- en weekrapportage (zesde boek 2581-2600)", ""]
    for nummer, titel, functienaam in OPTIES:
        regels.append(f"{nummer:>4}  {titel:<32} {functienaam}")
    regels += ["", "Niet na te rekenen feiten (staan met de reden in NOG_NA_TE_GAAN):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)


__all__ = [
    "DagrapportageError", "NOG_NA_TE_GAAN", "OPTIES", "STANDAARD_RAPPORTTIJD",
    "dagrapport_van_de_ingest", "weekoverzicht_per_klant", "maandrapport_opstellen",
    "rapporttijdstip_instellen", "rapporttijdstip_voor", "exporteer_dagrapport",
    "rapportage_per_operator", "urenoverzicht_per_productie", "productievoortgang_in_cijfers",
    "bestandsstatistieken_per_dag", "foutstatistieken_per_week", "snelheidsrapport_per_schijf",
    "rapportage_naar_de_leiding", "grafiek_van_de_week", "automatisch_dagverslag",
    "verslag_per_team", "verzamelrapport_per_maand", "klantvriendelijk_weekrapport",
    "rapportage_op_vaste_tijden", "vergelijk_dag_met_dag", "jaaroverzicht_van_opdrachten",
    "tabel", "beschrijf",
]
