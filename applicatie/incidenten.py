"""Storingen en incidenten vastleggen: groep EC van het 3000-boek (opties 2601-2620).

Deze module gaat over wat er misgaat tijdens het innemen en wat je daarmee doet: van een
kaartlezer die wegvalt tot een stroomonderbreking, en van het eerste storingsbericht tot
het weekoverzicht en de herstelactie. Elke optie is een echte functie die een incident
vastlegt, ordent, doorrekent of doorgeeft — geen tabel met losse tekst.

Wat de module per optie doet:

* **Het ticket en de code** (2601, 2602): een storingskaart aanmaken met kaart, tijdstip
  en omschrijving, en elke afwijking onder een vaste foutcode met uitleg brengen.
* **Doorschuiven en tijdlijn** (2603, 2604): een storing na een instelbare tijd naar de
  volgende verantwoordelijke schuiven, en alle gebeurtenissen rond een storing op een
  tijdlijn zetten van eerste melding tot oplossing.
* **Soorten storingen herkennen en vastleggen** (2605, 2606, 2607, 2608): een weggevallen
  kaartlezer apart melden, een schijffout met het betrokken bestand loggen, de stand van
  een ingest na stroomuitval vastleggen, en een netwerkstoring met de duur registreren.
* **Ordenen en wegen** (2609, 2610): incidenten indelen naar soort (kaartlezer, schijf,
  netwerk, software) en elk incident een ernstniveau geven.
* **Vastleggen wat eraan gedaan is** (2611, 2612): de herstelactie als notitie bij het
  incident, en de stappen om een terugkerend probleem te reproduceren.
* **Melden en tonen** (2613, 2614, 2615): een kritieke storing als bericht naar de
  dienstdoende persoon, een dashboard met open en afgehandelde storingen, en een
  weekoverzicht met oorzaken en de gemiddelde hersteltijd.
* **Koppelen en doorgeven** (2616, 2617): een onderhoudsmelding aan het incident hangen,
  en de klant of de set een bericht sturen bij vertraging.
* **Rapport en geschiedenis** (2618, 2619, 2620): een deelbaar storingsrapport over een
  periode, een handmatige storingsnotitie die de software zelf niet ziet, en de
  storingshistorie per machine.

Hergebruik — er wordt niets nagebouwd dat al bestaat:

* Het **verzegelde logboek en de keten van bewaring** komen uit
  :mod:`applicatie.audittrail` (groep DC, 2081-2100). Elke storingskaart wordt ook daar
  vastgelegd, zodat dezelfde ketting en hetzelfde tijdstempel gelden.
* Het **herstelplan na stroomuitval** en de tussenstand komen uit :mod:`opslag.herstel`
  (groep Q, 500-boek), precies zoals groep DA dat al doet.
* Het **onderhoudslog** voor het koppelen van een storing aan onderhoud komt uit
  :mod:`werkspoor.onderhoud` (groep P, 500-boek).
* Het **versturen van een bericht** komt uit :mod:`applicatie.notifications` (500-boek
  161-180); de leesbare duur en het tijdstip van nu komen uit :mod:`applicatie.kofferstatus`.

Wat de software **niet** kan en daarom met zoveel woorden meldt in :data:`NOG_NA_TE_GAAN`
in plaats van een waarde te gokken:

* **De gemiddelde hersteltijd** is alleen te berekenen als een incident een begin- én een
  eindtijd heeft; zonder die twee wordt er geen tijd verzonnen.
* **De verwachte extra tijd** die een klant bij een storing krijgt, staat nergens; de
  melding vertelt wat er gebeurd is, niet hoe lang het nog duurt.
* **De oorzaak** van een lezer- of schijffout is niet uit de bestanden af te leiden; de
  software constateert het verschijnsel maar wijst geen oorzaak aan die ze niet bewijst.

Alles werkt met de standaardbibliotheek en schrijft uitsluitend op de paden die de
aanroeper zelf aanwijst.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

# --------------------------------------------------------------------------
# Vaste tabellen en constanten
# --------------------------------------------------------------------------

#: Feiten die in het materiaal ontbreken en daarom nooit worden gegokt. Elke functie die
#: zo'n feit tegenkomt meldt het met de reden hieruit, in plaats van een waarde aan te nemen.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {
        "onderwerp": "De gemiddelde hersteltijd van een storing",
        "reden": (
            "Een gemiddelde hersteltijd is alleen te berekenen uit incidenten die zowel "
            "een begin- als een eindtijd hebben. Zonder die twee tijden is er niets om te "
            "middelen; het weekoverzicht meldt dat dan met zoveel woorden in plaats van "
            "een tijd te verzinnen."
        ),
    },
    {
        "onderwerp": "De verwachte extra tijd die een klant bij een storing krijgt",
        "reden": (
            "Hoe lang een herstel nog duurt, staat in geen enkel bestand van deze set. De "
            "melding aan de klant vertelt wat er gebeurd is en wat eraan gedaan wordt, maar "
            "noemt geen verwachte extra tijd die de software niet kan onderbouwen."
        ),
    },
    {
        "onderwerp": "De oorzaak van een kaartlezer- of schijffout",
        "reden": (
            "Een lezer of een schijf kan om vele redenen wegvallen (kabel, poort, voeding, "
            "het medium zelf). De software constateert het verschijnsel en legt het vast, "
            "maar wijst geen oorzaak aan die ze niet kan bewijzen."
        ),
    },
)

#: De vaste foutcodes bij de inname (2602). Elke afwijking krijgt een code met uitleg en
#: de soort waaronder ze valt, zodat support en het dashboard dezelfde taal spreken.
FOUTCODES: tuple[dict, ...] = (
    {"code": "E-LEES", "uitleg": "Een bestand is tijdens de inname niet te lezen.",
     "soort": "kaartlezer"},
    {"code": "E-FRAME", "uitleg": "De frametelling van de kopie wijkt af van de bron.",
     "soort": "kaartlezer"},
    {"code": "E-KAARTVOL", "uitleg": "De kaart was vol of de inname is afgebroken.",
     "soort": "kaartlezer"},
    {"code": "E-LEZERWEG", "uitleg": "De kaartlezer viel weg tijdens het lezen.",
     "soort": "kaartlezer"},
    {"code": "E-SCHIJF", "uitleg": "Een schrijffout of slechte sector op de schijf.",
     "soort": "schijf"},
    {"code": "E-SCHIJFVOL", "uitleg": "De doelschijf liep vol tijdens het schrijven.",
     "soort": "schijf"},
    {"code": "E-NET", "uitleg": "Een server of netwerkbestemming is niet bereikbaar.",
     "soort": "netwerk"},
    {"code": "E-UPLOAD", "uitleg": "Een upload of verbinding is afgebroken.",
     "soort": "netwerk"},
    {"code": "E-STROOM", "uitleg": "De stroom viel uit en de machine herstartte.",
     "soort": "stroom"},
    {"code": "E-SW", "uitleg": "Een fout in de software zelf, zonder hardwareaanwijzing.",
     "soort": "software"},
)

#: De soorten waarin een incident wordt ingedeeld (2609). Eén vaste lijst, zodat het
#: dashboard en het rapport dezelfde vakjes gebruiken.
SOORTEN: tuple[str, ...] = ("kaartlezer", "schijf", "netwerk", "stroom", "software", "overig")

#: De ernstniveaus van hinderlijk tot kritiek (2610), met een rangorde en een betekenis.
#: Een lager getal weegt zwaarder.
ERNSTNIVEAUS: tuple[dict, ...] = (
    {"ernst": "hinderlijk", "rang": 0,
     "betekenis": "Het werk gaat door, maar met een omweg of een waarschuwing."},
    {"ernst": "ernstig", "rang": 1,
     "betekenis": "Een inname of lezer lukt niet en vraagt nu aandacht."},
    {"ernst": "kritiek", "rang": 2,
     "betekenis": "Er kan niet worden ingenomen; meld het direct aan de dienstdoende persoon."},
)

#: De standaard escalatieladder (2603): na hoeveel seconden een storing naar de volgende
#: verantwoordelijke gaat. Dit is een **instelbare werkkeuze** — geen gemeten hersteltijd —
#: en mag door de aanroeper worden vervangen door een eigen ladder.
STANDAARD_LADDER: tuple[dict, ...] = (
    {"niveau": 1, "verantwoordelijke": "dienstdoende operator", "na_seconden": 0},
    {"niveau": 2, "verantwoordelijke": "eerste technicus", "na_seconden": 900},
    {"niveau": 3, "verantwoordelijke": "ploegbaas", "na_seconden": 1800},
    {"niveau": 4, "verantwoordelijke": "beheerder", "na_seconden": 3600},
)

_ERNST_RANG = {rij["ernst"]: rij["rang"] for rij in ERNSTNIVEAUS}
_FOUTCODES = {rij["code"]: rij for rij in FOUTCODES}


class IncidentenFout(ValueError):
    """Een handeling aan het incidentenregister die niet kan — met uitleg, geen crash."""


# --------------------------------------------------------------------------
# Hulpmiddelen: kleine, pure functies
# --------------------------------------------------------------------------

def _uitkomst(nummer: int, status: str, bewijs, reden: str, **extra) -> dict:
    """Bouw het vaste antwoord: nummer, status, bewijs en reden, met optionele extra velden.

    Elke optie levert precies deze vorm, zodat een aanroeper nooit hoeft te raden welk veld
    een uitkomst draagt. ``bewijs`` is altijd een lijst met de feiten waarop de uitspraak
    steunt; ``reden`` is leeg als er niets te melden valt.
    """
    uit = {"nummer": nummer, "status": status,
           "bewijs": list(bewijs) if not isinstance(bewijs, str) else [bewijs],
           "reden": str(reden or "")}
    uit.update(extra)
    return uit


def _nu() -> str:
    """Het huidige moment als ISO-tekst in UTC, seconde-nauwkeurig."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _moment(tekst) -> datetime | None:
    """Lees een ISO-tijdstip; geeft ``None`` als het er niet leesbaar staat."""
    if isinstance(tekst, datetime):
        return tekst if tekst.tzinfo else tekst.replace(tzinfo=timezone.utc)
    if not isinstance(tekst, str) or not tekst.strip():
        return None
    try:
        moment = datetime.fromisoformat(tekst.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _seconden_tussen(begin, eind) -> float | None:
    """Het aantal seconden tussen twee tijdstippen; ``None`` als een van de twee ontbreekt."""
    a, b = _moment(begin), _moment(eind)
    if a is None or b is None:
        return None
    return max(0.0, (b - a).total_seconds())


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
    """Schrijf een JSON-bestand weg zonder dat het ooit half op schijf staat."""
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    tijdelijk = pad.with_name(pad.name + ".tmp")
    tijdelijk.write_text(json.dumps(gegevens, ensure_ascii=False, indent=2), encoding="utf-8")
    tijdelijk.replace(pad)


# --------------------------------------------------------------------------
# Het incidentenregister op één bestand
# --------------------------------------------------------------------------

def _laad_register(pad: str | Path) -> dict:
    """Lees het register; een ontbrekend of onleesbaar bestand wordt een leeg register."""
    gegevens = _lees_json(pad)
    if not isinstance(gegevens, dict) or not isinstance(gegevens.get("incidenten"), list):
        return {"volgnummer": 0, "incidenten": []}
    try:
        gegevens["volgnummer"] = int(gegevens.get("volgnummer", 0))
    except (TypeError, ValueError):
        gegevens["volgnummer"] = len(gegevens["incidenten"])
    return gegevens


def _bewaar_register(pad: str | Path, register: dict) -> None:
    _schrijf_json(pad, register)


def _vind_incident(register: dict, nummer: int) -> dict | None:
    """Het incident met dit id, of ``None`` als het er niet is."""
    for incident in register["incidenten"]:
        if int(incident.get("id", -1)) == int(nummer):
            return incident
    return None


def _als_lijst(incidenten) -> list[dict]:
    """Accepteer een register (dict met ``incidenten``) of een gewone lijst met incidenten."""
    if isinstance(incidenten, dict):
        return [dict(r) for r in incidenten.get("incidenten", []) if isinstance(r, dict)]
    return [dict(r) for r in (incidenten or []) if isinstance(r, dict)]


def _stuur_bericht(adres: str, tekst: str, opener=None) -> dict:
    """Stuur één bericht; het kanaal komt uit :mod:`applicatie.notifications`, nooit hier.

    Zonder adres wordt er niets verstuurd en dat wordt gemeld. De import gebeurt pas bij
    gebruik, zodat het incidentenregister ook werkt op een machine zonder meldingskanalen.
    """
    if not str(adres or "").strip():
        return {"verstuurd": False, "fout": "Geen adres opgegeven om naartoe te melden."}
    import urllib.request

    from applicatie import notifications
    return notifications.stuur_webhook(str(adres), tekst, opener=opener or urllib.request.urlopen)


def _log_in_audittrail(actor: str, action: str, *, target: str, detail: str, machine: str,
                       pad: str | Path | None) -> dict | None:
    """Schrijf de gebeurtenis ook in het verzegelde logboek (groep DC); ``None`` als er geen pad is.

    De import gebeurt pas bij gebruik: ``applicatie.audittrail`` trekt het aanmelden en de
    gebruikers mee en dat hoeft niet elke keer te worden geladen.
    """
    if pad is None:
        return None
    from applicatie.audittrail import Logboek
    return Logboek(pad).schrijf(actor, action, target=target, detail=detail, machine=machine)


# --------------------------------------------------------------------------
# 2601: storingsticket per kaart
# --------------------------------------------------------------------------

def storingsticket_per_kaart(kaart: str, omschrijving: str, *, register_pad: str | Path,
                             machine: str = "", soort: str = "kaartlezer",
                             ernst: str = "ernstig", foutcode: str = "",
                             moment: str | None = None,
                             audittrail_pad: str | Path | None = None,
                             actor: str = "operator") -> dict:
    """2601 — Maak bij een leesfout of hapering direct een ticket met kaart, tijdstip en omschrijving.

    WAT: legt één storing vast in het incidentenregister en geeft het ticket terug.
    HOE: een ticket zonder kaart of zonder omschrijving is niets waard en wordt geweigerd.
    Het eerstvolgende id komt uit het register; elke kaart wordt ook als verzegelde regel in
    het auditspoor van groep DC gezet (als een ``audittrail_pad`` is opgegeven), zodat het
    tijdstempel en de keten van bewaring uit :mod:`applicatie.audittrail` gelden.
    """
    kaart = str(kaart or "").strip()
    omschrijving = str(omschrijving or "").strip()
    if not kaart:
        return _uitkomst(2601, "geweigerd", ["geen kaart"], 
                         "Een storingsticket zonder kaart hoort nergens bij.")
    if not omschrijving:
        return _uitkomst(2601, "geweigerd", [f"kaart {kaart}", "geen omschrijving"],
                         "Een storingsticket zonder omschrijving is niets waard.")
    if soort not in SOORTEN:
        soort = "overig"
    if ernst not in _ERNST_RANG:
        ernst = "ernstig"
    registrer = _laad_register(register_pad)
    nummer = int(registrer["volgnummer"]) + 1
    registrer["volgnummer"] = nummer
    ticket = {
        "id": nummer, "kaart": kaart, "machine": str(machine or "").strip(),
        "moment": moment or _nu(), "omschrijving": omschrijving, "soort": soort,
        "ernst": ernst, "foutcode": str(foutcode or "").strip(), "status": "open",
        "herstelacties": [], "reproduceerstappen": [], "afgehandeld_moment": None,
    }
    registrer["incidenten"].append(ticket)
    _bewaar_register(register_pad, registrer)
    regel = _log_in_audittrail(actor, "storing gemeld", target=kaart,
                              detail=omschrijving, machine=str(machine or ""), pad=audittrail_pad)
    bewijs = [f"ticket {nummer} voor kaart {kaart} op {ticket['moment']}"]
    if regel is not None:
        bewijs.append(f"ook vastgelegd in het logboek (regel {regel['nummer']})")
    return _uitkomst(2601, "aangemaakt", bewijs,
                     f"Storingsticket {nummer} is aangemaakt voor kaart '{kaart}'.",
                     id=nummer, ticket=ticket, register=str(register_pad))


# --------------------------------------------------------------------------
# 2602: foutcode bij inname
# --------------------------------------------------------------------------

def foutcode_bij_inname(code: str = "", *, soort: str | None = None) -> dict:
    """2602 — Geef elke afwijking een vaste code met uitleg, zodat support meteen weet wat er speelt.

    WAT: levert de uitleg en de soort bij een foutcode, of zoekt de code bij een gevraagde soort.
    HOE: de codes komen uit de vaste tabel ``FOUTCODES``. Zonder ``code`` en met een ``soort``
    worden de codes van die soort opgesomd. Een onbekende code of soort levert geen verzonnen
    uitleg op maar de reden met de bekende codes erbij.
    """
    code = str(code or "").strip().upper()
    if code:
        rij = _FOUTCODES.get(code)
        if rij is None:
            return _uitkomst(2602, "onbekend", [f"onbekende code '{code}'"],
                             "Deze foutcode staat niet in de lijst; kies een bestaande code "
                             "of leg de afwijking met een handmatige storingsnotitie vast.",
                             code=code, uitleg="", soort="",
                             bekend=[r["code"] for r in FOUTCODES])
        return _uitkomst(2602, "code", [f"{rij['code']}: {rij['uitleg']}"],
                         "", code=rij["code"], uitleg=rij["uitleg"], soort=rij["soort"])
    kaal = str(soort or "").strip().casefold()
    if kaal:
        codes = [{"code": r["code"], "uitleg": r["uitleg"]} for r in FOUTCODES
                 if r["soort"] == kaal]
        if not codes:
            return _uitkomst(2602, "onbekend", [f"geen codes voor soort '{soort}'"],
                             "Voor deze soort staan geen foutcodes vast.",
                             code="", uitleg="", soort=kaal, codes=[])
        return _uitkomst(2602, "codes", [f"{len(codes)} code(s) voor '{kaal}'"],
                         "", code="", uitleg="", soort=kaal, codes=codes)
    return _uitkomst(2602, "lijst", [f"{len(FOUTCODES)} vaste codes"],
                     "", code="", uitleg="",
                     codes=[{"code": r["code"], "uitleg": r["uitleg"], "soort": r["soort"]}
                            for r in FOUTCODES])


# --------------------------------------------------------------------------
# 2603: escalatieladder bij storing
# --------------------------------------------------------------------------

def escalatieladder_bij_storing(moment: str, *, nu: str | None = None, ladder=None) -> dict:
    """2603 — Schuif een storing na een instelbare tijd door naar de volgende verantwoordelijke.

    WAT: bepaalt bij wie de storing nu ligt en wie de volgende is.
    HOE: uit het tijdstip van melding en het huidige moment wordt de verstreken tijd berekend;
    de ladder (standaard ``STANDAARD_LADDER``, of een eigen reeks) wijst het hoogste niveau aan
    waarvan de wachttijd verstreken is. De tijden in de ladder zijn een instelbare werkkeuze,
    geen gemeten hersteltijd. Is de begintijd onleesbaar, dan is er niets te schuiven en wordt
    dat gemeld.
    """
    verstreken = _seconden_tussen(moment, nu or _nu())
    ladder = list(ladder) if ladder else list(STANDAARD_LADDER)
    if verstreken is None:
        return _uitkomst(2603, "onbekend", ["geen leesbaar begintijdstip"],
                         "Zonder leesbaar tijdstip van melding is niet te bepalen bij wie de "
                         "storing nu ligt.", bij=None, volgende=None, verstreken_seconden=None)
    ladder.sort(key=lambda r: float(r.get("na_seconden", 0)))
    huidig = ladder[0] if ladder else None
    volgende = None
    for rij in ladder:
        if verstreken >= float(rij.get("na_seconden", 0)):
            huidig = rij
        elif volgende is None:
            volgende = rij
    bewijs = [f"{int(verstreken)} seconden verstreken"]
    if huidig is not None:
        bewijs.append(f"nu bij niveau {huidig['niveau']}: {huidig['verantwoordelijke']}")
    else:
        bewijs.append("geen ladder opgegeven")
    reden = (f"De storing is nog niet doorgeschoven naar "
             f"'{volgende['verantwoordelijke']}'." if volgende is not None else "")
    return _uitkomst(2603, "bepaald", bewijs, reden,
                     bij=huidig, volgende=volgende, verstreken_seconden=round(verstreken, 1))


# --------------------------------------------------------------------------
# 2604: incidenttijdlijn opbouwen
# --------------------------------------------------------------------------

def incidenttijdlijn_opbouwen(incident: dict) -> dict:
    """2604 — Zet alle gebeurtenissen rond een storing op een tijdlijn van melding tot oplossing.

    WAT: bouwt een chronologische tijdlijn met het moment van melding, elke herstelactie en het
    moment van afhandeling, elk met de tijd.
    HOE: de momenten komen uit het incident zelf: ``moment`` (melding), de ``herstelacties`` met
    hun eigen tijd, en ``afgehandeld_moment``. De regels worden op tijd gesorteerd; regels
    zonder leesbaar tijdstip worden overgeslagen en apart gemeld in plaats van op een gok
    geplaatst.
    """
    if not isinstance(incident, dict):
        return _uitkomst(2604, "onbekend", ["geen incident opgegeven"],
                         "Zonder incident is er geen tijdlijn te bouwen.", tijdlijn=[])
    items, overgeslagen = [], 0
    melding = incident.get("moment")
    if _moment(melding) is not None:
        items.append({"soort": "melding", "moment": melding,
                      "tekst": str(incident.get("omschrijving", ""))})
    else:
        overgeslagen += 1
    for actie in incident.get("herstelacties", []) or []:
        if not isinstance(actie, dict):
            continue
        if _moment(actie.get("moment")) is not None:
            items.append({"soort": "herstelactie", "moment": actie["moment"],
                          "tekst": str(actie.get("notitie", ""))})
        else:
            overgeslagen += 1
    eind = incident.get("afgehandeld_moment")
    if eind:
        if _moment(eind) is not None:
            items.append({"soort": "afgehandeld", "moment": eind, "tekst": "storing afgehandeld"})
        else:
            overgeslagen += 1
    items.sort(key=lambda r: _moment(r["moment"]))
    if not items:
        return _uitkomst(2604, "leeg", ["geen leesbare gebeurtenissen"],
                         "Er zijn geen gebeurtenissen met een leesbaar tijdstip om op een "
                         "tijdlijn te zetten.", tijdlijn=[], overgeslagen=overgeslagen)
    bewijs = [f"{it['moment']} — {it['soort']}" for it in items]
    if overgeslagen:
        bewijs.append(f"{overgeslagen} regel(s) zonder tijdstip overgeslagen")
    return _uitkomst(2604, "tijdlijn", bewijs,
                     "" if not overgeslagen else
                     f"{overgeslagen} gebeurtenis(sen) hadden geen leesbaar tijdstip en zijn "
                     "niet op de tijdlijn gezet.",
                     tijdlijn=items, overgeslagen=overgeslagen)


# --------------------------------------------------------------------------
# 2605: lezerstoring herkennen
# --------------------------------------------------------------------------

def lezerstoring_herkennen(gebeurtenissen) -> dict:
    """2605 — Meld apart dat een kaartlezer wegvalt, in plaats van alleen een mislukte kopie.

    WAT: herkent uit een reeks lezerstanden wanneer een lezer wegviel en wanneer die terugkwam.
    HOE: elke regel heeft ``lezer``, ``aanwezig`` en ``moment``. Een overgang van aanwezig naar
    afwezig is een storing; de duur wordt berekend als het moment van terugkomst bekend is,
    anders blijft de duur open. Wat de lezer deed wegvallen (kabel, poort) stelt de functie
    niet vast (zie ``NOG_NA_TE_GAAN``).
    """
    vorige: dict[str, dict] = {}
    storingen: list[dict] = []
    for regel in gebeurtenissen or []:
        if not isinstance(regel, dict):
            continue
        lezer = str(regel.get("lezer", "?"))
        aanwezig = bool(regel.get("aanwezig"))
        moment = regel.get("moment")
        vorige_regel = vorige.get(lezer)
        if vorige_regel is not None and vorige_regel["aanwezig"] and not aanwezig:
            storingen.append({"lezer": lezer, "weg_vanaf": moment,
                              "terug_op": None, "duur_seconden": None})
        elif vorige_regel is not None and not vorige_regel["aanwezig"] and aanwezig:
            for open_storing in reversed(storingen):
                if open_storing["lezer"] == lezer and open_storing["terug_op"] is None:
                    open_storing["terug_op"] = moment
                    open_storing["duur_seconden"] = _seconden_tussen(open_storing["weg_vanaf"], moment)
                    break
        vorige[lezer] = {"aanwezig": aanwezig, "moment": moment}
    if not storingen:
        return _uitkomst(2605, "geen_storing", ["geen lezer viel weg in deze reeks"],
                         "", storingen=[])
    open_gebleven = [s["lezer"] for s in storingen if s["terug_op"] is None]
    bewijs = [f"{s['lezer']} viel weg vanaf {s['weg_vanaf']}" for s in storingen]
    reden = ""
    if open_gebleven:
        reden = (f"Let op: {len(open_gebleven)} lezer(s) kwamen niet terug "
                 f"({', '.join(open_gebleven)}); de duur is nog open.")
    return _uitkomst(2605, "storing", bewijs, reden, storingen=storingen,
                     open_gebleven=open_gebleven)


# --------------------------------------------------------------------------
# 2606: schijffout doorgeven
# --------------------------------------------------------------------------

def schijffout_doorgeven(schijf: str, bestand: str, fout: str, *, register_pad: str | Path,
                         machine: str = "", kaart: str = "", moment: str | None = None,
                         actor: str = "operator",
                         audittrail_pad: str | Path | None = None) -> dict:
    """2606 — Log een schrijffout of slechte sector op een schijf als incident met het bestand erbij.

    WAT: legt de schijffout vast met de schijf, het betrokken bestand en de foutmelding.
    HOE: de fout wordt als incident van de soort ``schijf`` in het register gezet, met de
    foutcode ``E-SCHIJF`` en, waar mogelijk, het bestand in de omschrijving. Of de sector
    werkelijk stuk is, leidt de software niet uit de foutmelding af: ze legt vast wat de schijf
    teruggaf en wat het betrokken bestand was.
    """
    schijf = str(schijf or "").strip()
    if not schijf and not str(bestand or "").strip():
        return _uitkomst(2606, "geweigerd", ["geen schijf of bestand opgegeven"],
                         "Zonder schijf of betrokken bestand is een schijffout niet te plaatsen.")
    omschrijving = (f"Schrijffout op schijf '{schijf}'"
                    + (f" bij bestand '{bestand}'" if str(bestand or "").strip() else "")
                    + (f": {fout}" if str(fout or "").strip() else ""))
    onderwerp = kaart or schijf or str(bestand or "").strip()
    uitkomst = storingsticket_per_kaart(onderwerp, omschrijving, register_pad=register_pad,
                                        machine=machine, soort="schijf", ernst="ernstig",
                                        foutcode="E-SCHIJF", moment=moment,
                                        audittrail_pad=audittrail_pad, actor=actor)
    if uitkomst["status"] != "aangemaakt":
        uitkomst["nummer"] = 2606
        uitkomst["reden"] = uitkomst["reden"] or "Het ticket kon niet worden aangemaakt."
        return uitkomst
    uitkomst["nummer"] = 2606
    uitkomst["schijf"] = schijf
    uitkomst["bestand"] = str(bestand or "")
    uitkomst["bewijs"] = [f"schijffout gemeld op '{schijf}'"
                          + (f" bij {bestand}" if bestand else ""),
                          f"ticket {uitkomst['id']} aangemaakt"]
    uitkomst["reden"] = ("De schijffout is vastgelegd; of de sector werkelijk stuk is, "
                         "stelt de software niet vast.")
    return uitkomst


# --------------------------------------------------------------------------
# 2607: stroomuitval herstartlog
# --------------------------------------------------------------------------

def stroomuitval_herstartlog(tussenstand, *, verwacht=None, moment: str | None = None) -> dict:
    """2607 — Leg na een stroomonderbreking vast waar de ingest stond en hoe die is hervat.

    WAT: leest de tussenstand van de ingest en bepaalt welk bestand klaar is, welk onbetrouwbaar
    is en waar hervat wordt.
    HOE: de tussenstand (voortgangsjournaal of pad ernaar) wordt door
    :func:`opslag.herstel.herstelplan_stroomuitval` omgezet — precies de berekening die groep DA
    al gebruikt, zodat `klaar`, `onbetrouwbaar` en `hervat_bij` één waarheid hebben. Zonder
    tussenstand is er niets te hervatten en wordt dat gezegd, in plaats van een plek te gokken.
    """
    from opslag.herstel import herstelplan_stroomuitval

    if isinstance(tussenstand, (str, Path)) and not Path(tussenstand).is_file():
        return _uitkomst(2607, "geen_tussenstand", [f"geen journaal op {tussenstand}"],
                         "Er is geen tussenstand van de ingest om te hervatten.",
                         moment=moment or _nu(), hervat_bij=None, klaar=[], onbetrouwbaar=[])
    plan = herstelplan_stroomuitval(tussenstand, verwacht=verwacht)
    if plan["hervat_bij"] is None and not plan["onbetrouwbaar"]:
        return _uitkomst(2607, "niets_te_hervatten", [plan["tekst"]],
                         "Volgens de tussenstand liep de ingest al af; er is niets te hervatten.",
                         moment=moment or _nu(), hervat_bij=None, klaar=plan["klaar"],
                         onbetrouwbaar=plan["onbetrouwbaar"])
    return _uitkomst(2607, "hervat",
                     [f"stroomuitval vastgelegd op {moment or _nu()}",
                      f"{len(plan['klaar'])} bestand(en) klaar", f"hervat bij {plan['hervat_bij']}"],
                     plan["tekst"], moment=moment or _nu(), hervat_bij=plan["hervat_bij"],
                     klaar=plan["klaar"], onbetrouwbaar=plan["onbetrouwbaar"],
                     mogelijk_nog_te_doen=plan["mogelijk_nog_te_doen"])


# --------------------------------------------------------------------------
# 2608: netwerkstoring melden
# --------------------------------------------------------------------------

def netwerkstoring_melden(server: str, *, register_pad: str | Path, van: str = "",
                          tot: str = "", machine: str = "", moment: str | None = None,
                          actor: str = "operator",
                          audittrail_pad: str | Path | None = None) -> dict:
    """2608 — Registreer een onbereikbare server of afgebroken verbinding als apart incident met de duur.

    WAT: legt de netwerkstoring vast met de server en, waar bekend, de duur.
    HOE: de duur wordt berekend uit ``van`` en ``tot``. Ontbreekt een van de twee, dan blijft de
    duur open en wordt dat gemeld — de software verzint geen tijdsduur. Het incident krijgt de
    soort ``netwerk`` en de foutcode ``E-NET``.
    """
    server = str(server or "").strip()
    if not server:
        return _uitkomst(2608, "geweigerd", ["geen server opgegeven"],
                         "Zonder server of bestemming is een netwerkstoring niet te plaatsen.")
    duur = _seconden_tussen(van, tot)
    omschrijving = f"Netwerkstoring: '{server}' niet bereikbaar"
    if duur is not None:
        omschrijving += f" ({int(duur)} seconden)"
    uitkomst = storingsticket_per_kaart(server, omschrijving, register_pad=register_pad,
                                        machine=machine, soort="netwerk", ernst="ernstig",
                                        foutcode="E-NET", moment=moment or van or _nu(),
                                        audittrail_pad=audittrail_pad, actor=actor)
    uitkomst["nummer"] = 2608
    uitkomst["server"] = server
    uitkomst["duur_seconden"] = round(duur, 1) if duur is not None else None
    if duur is not None:
        uitkomst["bewijs"] = [f"netwerkstoring op '{server}'", f"duur {int(duur)} seconden",
                              f"ticket {uitkomst.get('id')} aangemaakt"]
        uitkomst["reden"] = ""
    else:
        uitkomst["bewijs"] = [f"netwerkstoring op '{server}'",
                              "duur niet vast te stellen (begin- of eindtijd ontbreekt)"]
        uitkomst["reden"] = ("De netwerkstoring is vastgelegd, maar de duur is niet te bepalen "
                             "omdat begin- of eindtijd ontbreekt.")
    return uitkomst


# --------------------------------------------------------------------------
# 2609: storingen ordenen op soort
# --------------------------------------------------------------------------

def storingen_ordenen_op_soort(incidenten) -> dict:
    """2609 — Deel incidenten in naar kaartlezer, schijf, netwerk, software enzovoort.

    WAT: groepeert de incidenten per soort zodat patronen zichtbaar worden.
    HOE: elk incident wordt op zijn ``soort`` in een vak geplaatst; een onbekende of ontbrekende
    soort komt in ``overig``. De vakken komen uit ``SOORTEN``, zodat er geen soort verzonnen
    wordt die ergens anders niet bestaat.
    """
    regels = _als_lijst(incidenten)
    per_soort: dict[str, list[int]] = {soort: [] for soort in SOORTEN}
    for incident in regels:
        soort = str(incident.get("soort", "overig"))
        if soort not in per_soort:
            soort = "overig"
        per_soort[soort].append(int(incident.get("id", 0)))
    if not regels:
        return _uitkomst(2609, "leeg", ["geen incidenten opgegeven"],
                         "", per_soort=per_soort,
                         aantallen={soort: 0 for soort in SOORTEN})
    bewijs = [f"{soort}: {len(ids)}" for soort, ids in per_soort.items() if ids]
    zwaarst = max(per_soort, key=lambda s: len(per_soort[s]))
    return _uitkomst(2609, "geordend", bewijs,
                     "" if any(per_soort.values()) else "Geen enkel incident viel in een vak.",
                     per_soort=per_soort,
                     aantallen={soort: len(ids) for soort, ids in per_soort.items()},
                     meeste=zwaarst)


# --------------------------------------------------------------------------
# 2610: ernstniveau per incident
# --------------------------------------------------------------------------

def ernstniveau_per_incident(incident) -> dict:
    """2610 — Geef elk incident een niveau van hinderlijk tot kritiek, zodat de belangrijkste bovenaan staan.

    WAT: bepaalt het ernstniveau van een incident (of keurt een opgegeven niveau).
    HOE: ``incident`` mag een dict met ``ernst`` zijn of een losse tekst. Het niveau en zijn
    rangorde komen uit ``ERNSTNIVEAUS``. Een onbekend niveau levert geen gegokte rangorde op maar
    de reden met de bekende niveaus erbij.
    """
    if isinstance(incident, dict):
        ernst = str(incident.get("ernst", "")).strip().casefold()
        bron_id = incident.get("id")
    else:
        ernst = str(incident or "").strip().casefold()
        bron_id = None
    for rij in ERNSTNIVEAUS:
        if rij["ernst"] == ernst:
            return _uitkomst(2610, "bepaald", [f"ernst '{rij['ernst']}' (rang {rij['rang']})"],
                             "", ernst=rij["ernst"], rang=rij["rang"],
                             betekenis=rij["betekenis"], id=bron_id)
    return _uitkomst(2610, "onbekend", [f"onbekend niveau '{ernst}'"],
                     "Dit ernstniveau bestaat niet; kies uit: "
                     + ", ".join(r["ernst"] for r in ERNSTNIVEAUS) + ".",
                     ernst="", rang=None, betekenis="", id=bron_id)


# --------------------------------------------------------------------------
# 2611: herstelactie vastleggen
# --------------------------------------------------------------------------

def herstelactie_vastleggen(nummer: int, notitie: str, *, register_pad: str | Path,
                            moment: str | None = None) -> dict:
    """2611 — Voeg als notitie toe wat er is gedaan om een storing op te lossen.

    WAT: hangt één herstelactie met tijdstip aan het incident.
    HOE: het incident wordt in het register opgezocht op zijn id; een lege notitie of een
    onbekend id wordt gemeld in plaats van stil toegevoegd. Er wordt niets aangenomen over de
    oorzaak; de notitie is wat de operator zelf opschrijft.
    """
    notitie = str(notitie or "").strip()
    if not notitie:
        return _uitkomst(2611, "geweigerd", [f"incident {nummer}", "lege notitie"],
                         "Een herstelactie zonder notitie is niets waard.")
    register = _laad_register(register_pad)
    incident = _vind_incident(register, nummer)
    if incident is None:
        return _uitkomst(2611, "onbekend", [f"geen incident met id {nummer}"],
                         f"Er is geen incident met id {nummer} in het register.",
                         id=int(nummer))
    actie = {"moment": moment or _nu(), "notitie": notitie}
    incident.setdefault("herstelacties", []).append(actie)
    _bewaar_register(register_pad, register)
    return _uitkomst(2611, "vastgelegd",
                     [f"incident {nummer}: {notitie}"],
                     f"De herstelactie is bij incident {nummer} vastgelegd.",
                     id=int(nummer), actie=actie,
                     aantal_acties=len(incident["herstelacties"]))


# --------------------------------------------------------------------------
# 2612: reproduceerstappen bewaren
# --------------------------------------------------------------------------

def reproduceerstappen_bewaren(nummer: int, stappen, *, register_pad: str | Path) -> dict:
    """2612 — Bewaar bij een terugkerend probleem de stappen om het te reproduceren.

    WAT: legt de reproduceerstappen bij het incident vast voor de volgende keer.
    HOE: de stappen worden opgeschoond (lege regels vervallen) en aan het incident gehangen op
    zijn id. Een lege reeks of een onbekend id wordt gemeld. De stappen worden bewaard zoals de
    operator ze opgeeft; de software verzint geen oorzaak.
    """
    stappen = [str(s).strip() for s in (stappen or []) if str(s).strip()]
    if not stappen:
        return _uitkomst(2612, "geweigerd", [f"incident {nummer}", "geen stappen"],
                         "Zonder stappen valt er niets te reproduceren.")
    register = _laad_register(register_pad)
    incident = _vind_incident(register, nummer)
    if incident is None:
        return _uitkomst(2612, "onbekend", [f"geen incident met id {nummer}"],
                         f"Er is geen incident met id {nummer} in het register.",
                         id=int(nummer))
    incident["reproduceerstappen"] = stappen
    _bewaar_register(register_pad, register)
    return _uitkomst(2612, "vastgelegd",
                     [f"incident {nummer}: {len(stappen)} stap(pen)"] + stappen,
                     f"{len(stappen)} reproduceerstap(pen) bij incident {nummer} vastgelegd.",
                     id=int(nummer), stappen=stappen)


# --------------------------------------------------------------------------
# 2613: storingsmelding per bericht
# --------------------------------------------------------------------------

def storingsmelding_per_bericht(incident, *, adres: str = "", opener=None) -> dict:
    """2613 — Stuur een kritieke storing direct als bericht naar de dienstdoende persoon.

    WAT: stuurt het incident als kort bericht naar het opgegeven adres.
    HOE: alleen een storing met ernst ``kritiek`` gaat als bericht de deur uit; een lichtere
    storing blijft op het scherm en dat wordt gemeld. Het versturen gebeurt met het kanaal uit
    :mod:`applicatie.notifications` (webhook); zonder adres of bij een mislukking wordt dat
    gemeld en niet stil genegeerd.
    """
    if not isinstance(incident, dict) or not incident:
        return _uitkomst(2613, "geweigerd", ["geen incident opgegeven"],
                         "Zonder incident is er niets te melden.", verstuurd=False)
    ernst = str(incident.get("ernst", ""))
    if ernst != "kritiek":
        return _uitkomst(2613, "niet_kritiek",
                         [f"ernst '{ernst}' is geen kritiek"],
                         "Alleen een kritieke storing wordt als bericht verstuurd; deze blijft "
                         "op het scherm.", verstuurd=False,
                         ernst=ernst, id=incident.get("id"))
    tekst = (f"[KRITIEK] incident {incident.get('id')} op {incident.get('machine') or 'onbekende machine'}\n"
             f"kaart/onderwerp: {incident.get('kaart') or '—'}\n"
             f"{incident.get('omschrijving', '')}\n"
             "Meld je bij de set; er kan niet worden ingenomen.")
    uitkomst = _stuur_bericht(adres, tekst, opener=opener)
    gelukt = bool(uitkomst.get("verstuurd"))
    return _uitkomst(2613, "verzonden" if gelukt else "niet_verzonden",
                     ([f"bericht naar {adres}", f"incident {incident.get('id')}"]
                      if gelukt else [f"incident {incident.get('id')}"]),
                     "" if gelukt else f"Het bericht is niet verstuurd: {uitkomst.get('fout', 'onbekend')}",
                     verstuurd=gelukt, id=incident.get("id"), antwoord=uitkomst)


# --------------------------------------------------------------------------
# 2614: dashboard voor incidenten
# --------------------------------------------------------------------------

def dashboard_voor_incidenten(incidenten) -> dict:
    """2614 — Eén overzicht met alle openstaande en afgehandelde storingen per machine en per dag.

    WAT: telt de incidenten open en afgehandeld, per machine en per draaidag.
    HOE: de incidenten komen uit het register of een lijst. ``status`` bepaalt open of
    afgehandeld; de dag komt uit de eerste tien tekens van het meldmoment. Regels zonder
    leesbare dag komen in ``onbekende_dag`` en worden niet stil weggelaten.
    """
    regels = _als_lijst(incidenten)
    open_ = [r for r in regels if str(r.get("status")) != "afgehandeld"]
    afgehandeld = [r for r in regels if str(r.get("status")) == "afgehandeld"]
    per_machine: dict[str, dict] = {}
    per_dag: dict[str, dict] = {}
    onbekende_dag = 0
    for r in regels:
        machine = str(r.get("machine") or "onbekende machine")
        vak = per_machine.setdefault(machine, {"open": 0, "afgehandeld": 0})
        vak["afgehandeld" if str(r.get("status")) == "afgehandeld" else "open"] += 1
        dag = str(r.get("moment", ""))[:10]
        if len(dag) == 10 and dag[4] == "-" and dag[7] == "-":
            d = per_dag.setdefault(dag, {"open": 0, "afgehandeld": 0})
            d["afgehandeld" if str(r.get("status")) == "afgehandeld" else "open"] += 1
        else:
            onbekende_dag += 1
    if not regels:
        return _uitkomst(2614, "leeg", ["geen incidenten opgegeven"],
                         "", open=[], afgehandeld=[],
                         per_machine={}, per_dag={}, onbekende_dag=0)
    return _uitkomst(2614, "overzicht",
                     [f"{len(open_)} open", f"{len(afgehandeld)} afgehandeld"]
                     + ([f"{onbekende_dag} zonder leesbare dag"] if onbekende_dag else []),
                     "" if not open_ else f"{len(open_)} storing(en) staan nog open.",
                     open=[r.get("id") for r in open_],
                     afgehandeld=[r.get("id") for r in afgehandeld],
                     per_machine=per_machine, per_dag=per_dag, onbekende_dag=onbekende_dag)


# --------------------------------------------------------------------------
# 2615: wekelijks storingsoverzicht
# --------------------------------------------------------------------------

def wekelijks_storingsoverzicht(incidenten, *, vanaf: str = "", tot: str = "") -> dict:
    """2615 — Een kort weekrapport met het aantal incidenten, de oorzaken en de gemiddelde hersteltijd.

    WAT: telt de storingen in de periode, groepeert de oorzaken naar soort en berekent de
    gemiddelde hersteltijd.
    HOE: de periode wordt bepaald met ``vanaf`` en ``tot`` (datums als jjjj-mm-dd) op de
    draaidag van elk incident. De gemiddelde hersteltijd wordt alleen berekend uit incidenten die
    zowel een meld- als een afhandelmoment hebben; zijn die er niet, dan meldt het overzicht dat
    met zoveel woorden in plaats van een tijd te verzinnen (zie ``NOG_NA_TE_GAAN``).
    """
    regels = _als_lijst(incidenten)
    in_periode = []
    for r in regels:
        dag = str(r.get("moment", ""))[:10]
        if vanaf and dag < vanaf:
            continue
        if tot and dag > tot:
            continue
        in_periode.append(r)
    oorzaken: dict[str, int] = {}
    for r in in_periode:
        soort = str(r.get("soort", "overig"))
        oorzaken[soort] = oorzaken.get(soort, 0) + 1
    duren = []
    for r in in_periode:
        sec = _seconden_tussen(r.get("moment"), r.get("afgehandeld_moment"))
        if sec is not None:
            duren.append(sec)
    if not in_periode:
        return _uitkomst(2615, "leeg", [f"geen incidenten in {vanaf or 'begin'} t/m {tot or 'heden'}"],
                         "Er zijn geen storingen in deze periode geregistreerd.",
                         vanaf=vanaf, tot=tot, aantal=0, oorzaken={}, gemiddelde_hersteltijd=None)
    bewijs = [f"{len(in_periode)} incident(en)"] + \
        [f"{soort}: {n}" for soort, n in sorted(oorzaken.items())]
    if duren:
        gemiddelde = round(sum(duren) / len(duren), 1)
        bewijs.append(f"gemiddelde hersteltijd {int(gemiddelde)} seconden over {len(duren)} incident(en)")
        reden = ""
    else:
        gemiddelde = None
        reden = next(p["reden"] for p in NOG_NA_TE_GAAN
                     if p["onderwerp"] == "De gemiddelde hersteltijd van een storing")
    return _uitkomst(2615, "overzicht", bewijs, reden,
                     vanaf=vanaf, tot=tot, aantal=len(in_periode), oorzaken=oorzaken,
                     gemiddelde_hersteltijd=gemiddelde, gemeten_duren=len(duren))


# --------------------------------------------------------------------------
# 2616: onderhoudsmelding koppelen
# --------------------------------------------------------------------------

def onderhoudsmelding_koppelen(incident, *, onderhoud_log_pad: str | Path, wie: str,
                               opmerking: str = "", moment=None) -> dict:
    """2616 — Koppel een storing die om onderhoud vraagt aan een onderhoudsmelding.

    WAT: zet het incident als regel in het onderhoudslog in plaats van het los te laten.
    HOE: het onderhoudslog komt uit :mod:`werkspoor.onderhoud` (groep P), zodat er één
    onderhoudsgeschiedenis is. Het incident wordt als regel met de soort en omschrijving
    genoteerd. Zonder incident is er niets te koppelen en dat wordt gemeld.
    """
    if not isinstance(incident, dict) or not incident:
        return _uitkomst(2616, "geweigerd", ["geen incident opgegeven"],
                         "Zonder incident valt er niets aan onderhoud te koppelen.")
    wie = str(wie or "").strip()
    if not wie:
        return _uitkomst(2616, "geweigerd", ["geen naam opgegeven bij het onderhoud"],
                         "Een onderhoudsmelding zonder wie het uitvoert is niets waard.")
    from werkspoor.onderhoud import Onderhoudslog
    wat = (f"onderhoud n.a.v. incident {incident.get('id')} "
           f"({incident.get('soort', 'onbekend')}): {incident.get('omschrijving', '')}")
    regel = Onderhoudslog(onderhoud_log_pad).noteer(
        wat=wat, wie=wie, nu=_moment(moment), opmerking=str(opmerking or "").strip())
    return _uitkomst(2616, "gekoppeld",
                     [f"onderhoudsmelding voor incident {incident.get('id')}",
                      f"onderhoudslog: {Path(onderhoud_log_pad).as_posix()}"],
                     "De storing is aan een onderhoudsmelding gekoppeld.",
                     id=incident.get("id"), regel=regel,
                     onderhoud_log=str(onderhoud_log_pad))


# --------------------------------------------------------------------------
# 2617: storing aan de klant melden
# --------------------------------------------------------------------------

def storing_aan_klant_melden(incident, *, klant: str = "", adres: str = "",
                             opener=None) -> dict:
    """2617 — Meld de klant of de set een storing met de gevolgen, zonder een tijd te verzinnen.

    WAT: stelt een korte melding op voor de klant bij vertraging door een storing en verstuurt die.
    HOE: de melding noemt wat er gebeurd is en wat eraan gedaan wordt. Een verwachte extra tijd
    wordt **niet** genoemd: die is niet te onderbouwen en staat in ``NOG_NA_TE_GAAN``. Zonder
    adres wordt de melding wel opgesteld maar niet verstuurd, en dat wordt gemeld.
    """
    if not isinstance(incident, dict) or not incident:
        return _uitkomst(2617, "geweigerd", ["geen incident opgegeven"],
                         "Zonder incident is er niets aan de klant te melden.", verstuurd=False)
    klant = str(klant or "").strip()
    tekst = (f"Geachte {klant or 'opdrachtgever'},\n"
             f"tijdens het innemen van het materiaal deed zich een storing voor"
             f"{' op kaart ' + str(incident.get('kaart')) if incident.get('kaart') else ''}: "
             f"{incident.get('omschrijving', 'onbekende storing')}.\n"
             "We werken aan een oplossing. Zodra het weer kan, gaan we verder met de inname.\n"
             "Over de extra tijd die dit kost kunnen we nog geen betrouwbare uitspraak doen.")
    uitkomst = _stuur_bericht(adres, tekst, opener=opener)
    gelukt = bool(uitkomst.get("verstuurd"))
    if not str(adres or "").strip():
        return _uitkomst(2617, "niet_verzonden",
                         [f"melding opgesteld voor {klant or 'opdrachtgever'}",
                          "geen adres opgegeven"],
                         "De melding is opgesteld maar nergens naartoe gestuurd; geef een adres op.",
                         verstuurd=False, klant=klant, bericht=tekst)
    return _uitkomst(2617, "verzonden" if gelukt else "niet_verzonden",
                     [f"melding naar {adres}"],
                     "" if gelukt else f"De melding is niet verstuurd: {uitkomst.get('fout', 'onbekend')}",
                     verstuurd=gelukt, klant=klant, bericht=tekst, antwoord=uitkomst)


# --------------------------------------------------------------------------
# 2618: storingsrapport genereren
# --------------------------------------------------------------------------

def storingsrapport_genereren(doel: str | Path, *, incidenten=None, register_pad: str | Path | None = None,
                              vanaf: str = "", tot: str = "") -> dict:
    """2618 — Bundel alle incidenten van een periode in één deelbaar rapport met oorzaak en oplossing.

    WAT: schrijft een leesbaar tekstbestand met de incidenten van de periode en per incident de
    oorzaak, de herstelacties en het resultaat.
    HOE: de incidenten komen uit ``incidenten`` of uit ``register_pad``; de periode wordt met
    ``vanaf`` en ``tot`` op de draaidag bepaald. Zonder incidenten in de periode bevat het rapport
    alleen de kop en wordt dat gemeld.
    """
    if incidenten is None:
        incidenten = _laad_register(register_pad).get("incidenten", []) if register_pad else []
    regels = _als_lijst(incidenten)
    in_periode = []
    for r in regels:
        dag = str(r.get("moment", ""))[:10]
        if vanaf and dag < vanaf:
            continue
        if tot and dag > tot:
            continue
        in_periode.append(r)
    bestemming = Path(doel)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    uit = [
        "WERDENS MEDIA — STORINGSRAPPORT",
        f"periode: {vanaf or 'begin'} t/m {tot or 'heden'} · {len(in_periode)} incident(en)",
        "=" * 72,
    ]
    for r in sorted(in_periode, key=lambda x: str(x.get("moment", ""))):
        uit.append(f"incident {r.get('id')} · {r.get('moment')} · {r.get('soort')} · ernst {r.get('ernst')}")
        uit.append(f"  kaart/onderwerp: {r.get('kaart') or '—'}   machine: {r.get('machine') or '—'}")
        uit.append(f"  oorzaak/omschrijving: {r.get('omschrijving', '')}")
        for actie in r.get("herstelacties", []) or []:
            uit.append(f"  herstelactie ({actie.get('moment')}): {actie.get('notitie', '')}")
        uit.append(f"  resultaat: {r.get('status')}"
                   + (f" op {r.get('afgehandeld_moment')}" if r.get('afgehandeld_moment') else ""))
        uit.append("")
    bestemming.write_text("\n".join(uit) + "\n", encoding="utf-8")
    if not in_periode:
        return _uitkomst(2618, "leeg",
                         [f"geen incidenten in {vanaf or 'begin'} t/m {tot or 'heden'}",
                          f"bestand: {bestemming.as_posix()}"],
                         "Geen incidenten in de periode; het rapport bevat alleen de kop.",
                         pad=bestemming.as_posix(), aantal=0)
    return _uitkomst(2618, "geschreven",
                     [f"{len(in_periode)} incident(en)", f"bestand: {bestemming.as_posix()}"],
                     f"Storingsrapport met {len(in_periode)} incident(en) geschreven.",
                     pad=bestemming.as_posix(), aantal=len(in_periode))


# --------------------------------------------------------------------------
# 2619: handmatige storingsnotitie
# --------------------------------------------------------------------------

def handmatige_storingsnotitie(machine: str, omschrijving: str, *, register_pad: str | Path,
                               kaart: str = "", soort: str = "overig",
                               ernst: str = "hinderlijk", moment: str | None = None,
                               actor: str = "operator",
                               audittrail_pad: str | Path | None = None) -> dict:
    """2619 — Een operator legt zelf een incident vast dat de software niet automatisch ziet.

    WAT: registreert een handmatige storingsnotitie met machine, tijdstip en omschrijving.
    HOE: dezelfde registerslag als 2601, maar bedoeld voor wat buiten het zicht van de software
    gebeurt (een vreemd geluid, een kabel die los zat). Een lege omschrijving wordt geweigerd; de
    notitie wordt ook met naam en tijd in het verzegelde logboek gezet als een pad is opgegeven.
    """
    omschrijving = str(omschrijving or "").strip()
    if not omschrijving:
        return _uitkomst(2619, "geweigerd", ["geen omschrijving"],
                         "Een storingsnotitie zonder omschrijving is niets waard.")
    if soort not in SOORTEN:
        soort = "overig"
    if ernst not in _ERNST_RANG:
        ernst = "hinderlijk"
    register = _laad_register(register_pad)
    nummer = int(register["volgnummer"]) + 1
    register["volgnummer"] = nummer
    ticket = {
        "id": nummer, "kaart": str(kaart or "").strip(), "machine": str(machine or "").strip(),
        "moment": moment or _nu(), "omschrijving": omschrijving, "soort": soort,
        "ernst": ernst, "foutcode": "", "status": "open", "bron": "handmatig",
        "herstelacties": [], "reproduceerstappen": [], "afgehandeld_moment": None,
    }
    register["incidenten"].append(ticket)
    _bewaar_register(register_pad, register)
    regel = _log_in_audittrail(actor, "storing handmatig gemeld", target=str(machine or kaart),
                              detail=omschrijving, machine=str(machine or ""), pad=audittrail_pad)
    bewijs = [f"handmatige notitie {nummer} op {ticket['moment']}"]
    if regel is not None:
        bewijs.append(f"ook vastgelegd in het logboek (regel {regel['nummer']})")
    return _uitkomst(2619, "vastgelegd", bewijs,
                     "De handmatige storingsnotitie is vastgelegd.",
                     id=nummer, ticket=ticket, register=str(register_pad))


# --------------------------------------------------------------------------
# 2620: storingshistorie per machine
# --------------------------------------------------------------------------

def storingshistorie_per_machine(incidenten) -> dict:
    """2620 — Per werkstation is te zien welke storingen zich eerder voordeden en hoe vaak.

    WAT: groepeert de incidenten per machine en telt per machine de storingen en hun soorten.
    HOE: elk incident wordt op zijn ``machine`` geplaatst; ontbreekt de machine, dan komt het in
    ``onbekende machine``. Per machine wordt het aantal en de verdeling naar soort gegeven, het
    vaakst getroffen eerst. De storingshistorie vertelt niet waarom; ze telt wat is vastgelegd.
    """
    regels = _als_lijst(incidenten)
    per_machine: dict[str, dict] = {}
    for r in regels:
        machine = str(r.get("machine") or "onbekende machine")
        vak = per_machine.setdefault(machine, {"aantal": 0, "soorten": {}})
        vak["aantal"] += 1
        soort = str(r.get("soort", "overig"))
        vak["soorten"][soort] = vak["soorten"].get(soort, 0) + 1
    if not regels:
        return _uitkomst(2620, "leeg", ["geen incidenten opgegeven"],
                         "", per_machine={}, aantal_machines=0)
    bewijs = [f"{m}: {v['aantal']} storing(en)" for m, v in
              sorted(per_machine.items(), key=lambda kv: (-kv[1]["aantal"], kv[0]))]
    meest = max(per_machine, key=lambda m: per_machine[m]["aantal"])
    return _uitkomst(2620, "historie", bewijs,
                     f"De meeste storingen ({per_machine[meest]['aantal']}) deden zich voor "
                     f"op machine '{meest}'.",
                     per_machine=per_machine, aantal_machines=len(per_machine), meeste=meest)


# --------------------------------------------------------------------------
# De optietabel en de beschrijving
# --------------------------------------------------------------------------

#: De twintig opties van groep EC, met per optie het nummer, de titel en de functie die
#: het echte werk doet. ``nummer`` is het nummer in het 3000-boek (2601-2620).
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2601, "Storingsticket per kaart", "storingsticket_per_kaart"),
    (2602, "Foutcode bij inname", "foutcode_bij_inname"),
    (2603, "Escalatieladder bij storing", "escalatieladder_bij_storing"),
    (2604, "Incidenttijdlijn opbouwen", "incidenttijdlijn_opbouwen"),
    (2605, "Lezerstoring herkennen", "lezerstoring_herkennen"),
    (2606, "Schijffout doorgeven", "schijffout_doorgeven"),
    (2607, "Stroomuitval herstartlog", "stroomuitval_herstartlog"),
    (2608, "Netwerkstoring melden", "netwerkstoring_melden"),
    (2609, "Storingen ordenen op soort", "storingen_ordenen_op_soort"),
    (2610, "Ernstniveau per incident", "ernstniveau_per_incident"),
    (2611, "Herstelactie vastleggen", "herstelactie_vastleggen"),
    (2612, "Reproduceerstappen bewaren", "reproduceerstappen_bewaren"),
    (2613, "Storingsmelding per bericht", "storingsmelding_per_bericht"),
    (2614, "Dashboard voor incidenten", "dashboard_voor_incidenten"),
    (2615, "Wekelijks storingsoverzicht", "wekelijks_storingsoverzicht"),
    (2616, "Onderhoudsmelding koppelen", "onderhoudsmelding_koppelen"),
    (2617, "Storing aan de klant melden", "storing_aan_klant_melden"),
    (2618, "Storingsrapport genereren", "storingsrapport_genereren"),
    (2619, "Handmatige storingsnotitie", "handmatige_storingsnotitie"),
    (2620, "Storingshistorie per machine", "storingshistorie_per_machine"),
)


def tabel() -> list[dict]:
    """De twintig opties op een rij, met per stuk of de functie bestaat."""
    return [{"nummer": nummer, "titel": titel, "functienaam": functie,
             "beschikbaar": callable(globals().get(functie))}
            for nummer, titel, functie in OPTIES]


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel."""
    regels = ["Storingen en incidenten vastleggen (3000-boek EC, 2601-2620)", ""]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>4}  {titel:<32} {functie}")
    regels += ["", "Wat de software niet zelf kan vaststellen (zie NOG_NA_TE_GAAN):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)


__all__ = [
    "NOG_NA_TE_GAAN", "OPTIES", "FOUTCODES", "SOORTEN", "ERNSTNIVEAUS", "STANDAARD_LADDER",
    "IncidentenFout",
    "storingsticket_per_kaart", "foutcode_bij_inname", "escalatieladder_bij_storing",
    "incidenttijdlijn_opbouwen", "lezerstoring_herkennen", "schijffout_doorgeven",
    "stroomuitval_herstartlog", "netwerkstoring_melden", "storingen_ordenen_op_soort",
    "ernstniveau_per_incident", "herstelactie_vastleggen", "reproduceerstappen_bewaren",
    "storingsmelding_per_bericht", "dashboard_voor_incidenten", "wekelijks_storingsoverzicht",
    "onderhoudsmelding_koppelen", "storing_aan_klant_melden", "storingsrapport_genereren",
    "handmatige_storingsnotitie", "storingshistorie_per_machine",
    "tabel", "beschrijf",
]
