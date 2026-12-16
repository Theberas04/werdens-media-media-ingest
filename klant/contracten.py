"""Afspraken, regels en contracten: groep W van het 500-boek (opties 441-460).

Dit is de administratieve kant van het vak: wat is er *afgesproken* en houdt de
software zich eraan? Geen enkel bedrag, geen enkele termijn en geen enkel adres
staat hier vast; die horen bij de overeenkomst met de klant en komen dus als
invoer binnen. Wat de module wél doet, is rekenen: termijnen uitrekenen en toetsen,
een bewaartermijn per klant bijhouden, een escalatiepad op volgorde leggen, een
responstijd meten, een verzekerde som tegen de vervangingswaarde afzetten en een
verwijderbewijs met een echte controlesom afleveren.

De twintig opties in het kort:

* **Leveren en overdragen** (441, 444, 446, 458): een afvinklijst per levering,
  het spoor van eigenaar naar eigenaar, wat er nog uitgeleverd moet worden, en
  een bewijs dat iets echt weg is.
* **Rechten en plichten** (442, 443, 445, 447, 448, 449): geheimhouding, het
  gebruiksrecht, de bewaarplicht, aansprakelijkheid, verzekering en garantie —
  elk als toets met de afgesproken waarde als invoer.
* **Hoe het loopt als er iets misgaat** (450, 451, 452, 453, 459): de
  klachtenprocedure, het escalatiepad, de contactpersonen, de responstijden en
  de meldplicht bij een datalek.
* **Levend houden** (454, 455, 456, 457, 460): het onderhoudsvenster,
  wijzigingsbeheer, het releasebeleid, de bewaartermijnen per klant en de
  jaarlijkse evaluatie.
"""
from __future__ import annotations

import hashlib
from datetime import date, datetime, timedelta

#: De twintig opties van groep W als (nummer, titel, functie die het werk doet).
OPTIES = (
    (441, "Leveringsafspraken", "leveringsafspraken"),
    (442, "Geheimhouding", "geheimhouding"),
    (443, "Gebruiksrecht", "gebruiksrecht"),
    (444, "Eigendom van materiaal", "eigendom"),
    (445, "Bewaarplicht", "bewaarplicht"),
    (446, "Uitleverplichting", "uitleverplichting"),
    (447, "Aansprakelijkheid", "aansprakelijkheid"),
    (448, "Verzekering", "verzekering"),
    (449, "Garantie", "garantie"),
    (450, "Klachtenprocedure", "klachtenprocedure"),
    (451, "Escalatiepad", "escalatiepad"),
    (452, "Contactpersonen", "contactpersonen"),
    (453, "Responstijden", "responstijden"),
    (454, "Onderhoudsvenster", "onderhoudsvenster"),
    (455, "Wijzigingsbeheer", "wijzigingsbeheer"),
    (456, "Releasebeleid", "releasebeleid"),
    (457, "Bewaartermijnen per klant", "bewaartermijnen_per_klant"),
    (458, "Verwijderafspraken", "verwijderbewijs"),
    (459, "Meldplicht bij een datalek", "meldplicht"),
    (460, "Jaarlijkse evaluatie", "jaarlijkse_evaluatie"),
)


def _jaar_later(dag: date, jaren: int) -> date:
    """Tel hele jaren bij een datum op; 29 februari schuift naar 28 februari."""
    try:
        return dag.replace(year=dag.year + jaren)
    except ValueError:
        return dag.replace(year=dag.year + jaren, day=28)


def _maand_later(dag: date, maanden: int) -> date:
    """Tel hele maanden bij een datum op; een te lange dag schuift naar het maandeinde."""
    totaal = dag.month - 1 + maanden
    jaar, maand = dag.year + totaal // 12, totaal % 12 + 1
    laatste = (date(jaar + (maand == 12), maand % 12 + 1, 1) - timedelta(days=1)).day
    return date(jaar, maand, min(dag.day, laatste))


# --------------------------------------------------------------------------
# 441, 444, 446, 458: leveren en overdragen
# --------------------------------------------------------------------------

#: De punten die per levering afgesproken en afgevinkt horen te worden.
LEVERINGPUNTEN = (
    "De afgesproken kaarten zijn overhandigd en geteld",
    "De kaarten zijn op de bestemming aangekomen",
    "De overdrachtsbon is door de klant ondertekend",
    "De gegevensdragers zijn na het overzetten gewist",
    "De klant heeft de leesinstructies ontvangen",
)


def leveringsafspraken(leveringen: dict[str, set[str]] | None = None) -> dict:
    """441 — De leveringsafspraken als afvinklijst per levering.

    `leveringen` koppelt elke levering aan de punten die daarvan al zijn gedaan.
    Zonder invoer is er één lege levering, zodat meteen te zien is wat er nog moet.
    """
    leveringen = leveringen or {"levering": set()}
    uit: dict[str, dict] = {}
    for naam, gedaan in leveringen.items():
        gedaan = set(gedaan)
        open_ = [punt for punt in LEVERINGPUNTEN if punt not in gedaan]
        uit[naam] = {
            "gedaan": [punt for punt in LEVERINGPUNTEN if punt in gedaan],
            "open": open_,
            "afgerond": not open_,
        }
    klaar = all(regel["afgerond"] for regel in uit.values())
    achterstallig = [naam for naam, regel in uit.items() if not regel["afgerond"]]
    return {
        "per_levering": uit,
        "klaar": klaar,
        "open_leveringen": achterstallig,
        "tekst": ("Alle leveringen zijn afgevinkt." if klaar else
                  "Nog open: " + ", ".join(achterstallig) + "."),
    }


def eigendom(materiaal: str, oorspronkelijke_eigenaar: str,
             overdrachten: list[dict] | None = None) -> dict:
    """444 — Wie is nu de eigenaar, op grond van de overdrachten op datum?

    Elke overdracht is een regel met `datum` (jjjj-mm-dd) en `naar`. Ze worden op
    datum gesorteerd; de laatste overdracht wijst de huidige eigenaar aan. Zonder
    overdrachten blijft het materiaal bij de oorspronkelijke eigenaar.
    """
    historie = sorted(
        ({"datum": str(r["datum"]), "van": str(r.get("van", "")), "naar": str(r["naar"])}
         for r in (overdrachten or []) if r.get("datum") and r.get("naar")),
        key=lambda r: r["datum"],
    )
    huidige = historie[-1]["naar"] if historie else oorspronkelijke_eigenaar
    keten = [oorspronkelijke_eigenaar] + [r["naar"] for r in historie]
    return {
        "materiaal": materiaal,
        "oorspronkelijke_eigenaar": oorspronkelijke_eigenaar,
        "huidige_eigenaar": huidige,
        "overdrachten": historie,
        "tekst": (f"{materiaal} is via {len(historie)} overdracht(en) nu van {huidige}; "
                  f"keten: {' -> '.join(keten)}." if historie else
                  f"{materiaal} is (nog) van {oorspronkelijke_eigenaar}."),
    }


def uitleverplichting(verplicht: list[dict], geleverd: set[str] | None = None,
                      *, nu: date | None = None) -> dict:
    """446 — Wat moet er nog uitgeleverd worden, en is het al te laat?

    Elke verplichting is een regel met `stuk` en `uiterlijk` (jjjj-mm-dd). Een stuk
    dat in `geleverd` staat is klaar; een stuk dat nog open is en waarvan de
    uiterlijke datum gepasseerd is, wordt als te laat gemeld.
    """
    nu = nu or date.today()
    geleverd = set(geleverd or ())
    regels, te_laat = [], []
    for item in verplicht:
        stuk = str(item["stuk"])
        uiterlijk = date.fromisoformat(str(item["uiterlijk"]))
        klaar = stuk in geleverd
        over_tijd = (not klaar) and nu > uiterlijk
        if over_tijd:
            te_laat.append(stuk)
        regels.append({"stuk": stuk, "uiterlijk": uiterlijk.isoformat(),
                       "geleverd": klaar, "te_laat": over_tijd})
    return {
        "regels": regels,
        "te_laat": te_laat,
        "alles_geleverd": all(r["geleverd"] for r in regels) if regels else True,
        "tekst": ("Alles is uitgeleverd." if not regels or all(r["geleverd"] for r in regels)
                  else ("Te laat: " + ", ".join(te_laat) if te_laat
                        else "Nog te leveren, maar binnen de afgesproken datum.")),
    }


def verwijderbewijs(stukken, *, wie: str, wanneer: datetime | None = None) -> dict:
    """458 — Stel een verwijderbewijs op met een echte controlesom.

    Over de gesorteerde lijst van verwijderde stukken, de naam van wie het deed en
    het tijdstip wordt een SHA-256-controlesom gerekend. Zo is later aantoonbaar
    dat het bewijs niet is aangepast: één teken anders en de som klopt niet meer.
    """
    lijst = sorted(str(stuk) for stuk in stukken)
    moment = (wanneer or datetime.now()).isoformat(timespec="seconds")
    ruw = "\n".join(lijst) + f"\n{wie}\n{moment}"
    som = hashlib.sha256(ruw.encode("utf-8")).hexdigest()
    return {
        "aantal": len(lijst),
        "stukken": lijst,
        "wie": wie,
        "wanneer": moment,
        "controlesom": som,
        "tekst": f"{len(lijst)} stuk(s) verwijderd door {wie} op {moment}; controlesom {som[:12]}….",
    }


def controleer_verwijderbewijs(bewijs: dict) -> dict:
    """458 — Herreken de controlesom en zeg of het bewijs nog klopt."""
    lijst = list(bewijs.get("stukken", []))
    ruw = "\n".join(lijst) + f"\n{bewijs.get('wie', '')}\n{bewijs.get('wanneer', '')}"
    verwacht = hashlib.sha256(ruw.encode("utf-8")).hexdigest()
    klopt = verwacht == bewijs.get("controlesom")
    return {"klopt": klopt, "verwacht": verwacht,
            "tekst": ("Het verwijderbewijs is onveranderd." if klopt else
                      "De controlesom klopt niet: het bewijs is aangepast.")}


# --------------------------------------------------------------------------
# 442, 443, 445, 447, 448, 449: rechten en plichten
# --------------------------------------------------------------------------

def geheimhouding(ondertekend: str, looptijd_jaren: int, *,
                  nu: date | None = None) -> dict:
    """442 — Loopt de geheimhoudingsovereenkomst nog, of is die verlopen?

    De looptijd komt uit de overeenkomst; deze functie verzint geen termijn maar
    rekent uit wanneer de geheimhouding afloopt en of dat al gebeurd is.
    """
    nu = nu or date.today()
    begin = date.fromisoformat(str(ondertekend))
    verloopt = _jaar_later(begin, looptijd_jaren)
    dagen_rest = (verloopt - nu).days
    return {
        "ondertekend": begin.isoformat(),
        "verloopt": verloopt.isoformat(),
        "looptijd_jaren": looptijd_jaren,
        "geldig": nu < verloopt,
        "dagen_rest": dagen_rest,
        "tekst": (f"De geheimhouding loopt tot {verloopt.isoformat()} "
                  f"({dagen_rest} dagen)." if nu < verloopt else
                  f"De geheimhouding is op {verloopt.isoformat()} verlopen."),
    }


def gebruiksrecht(licentie: dict, gebruik: str, *,
                  gebied: str | None = None, nu: date | None = None) -> dict:
    """443 — Mag dit gebruik onder de licentie, en loopt de licentie nog?

    `licentie` bevat de afgesproken `toegestane_doelen`, eventueel een `gebied` en
    een einddatum `tot`. Er wordt niets aangenomen: alleen wat in de licentie staat
    telt. Zo niet, dan is het antwoord nee met de reden erbij.
    """
    nu = nu or date.today()
    doelen = set(licentie.get("toegestane_doelen", ()))
    reden = []
    if gebruik not in doelen:
        reden.append(f"'{gebruik}' staat niet in de toegestane doelen")
    toegestaan_gebied = licentie.get("gebied")
    if gebied is not None and toegestaan_gebied is not None and gebied != toegestaan_gebied:
        reden.append(f"gebied '{gebied}' valt buiten '{toegestaan_gebied}'")
    tot = licentie.get("tot")
    verlopen = bool(tot) and nu > date.fromisoformat(str(tot))
    if verlopen:
        reden.append(f"de licentie is verlopen op {tot}")
    toegestaan = not reden
    return {
        "gebruik": gebruik,
        "toegestaan": toegestaan,
        "verlopen": verlopen,
        "tekst": ("Het gebruik valt binnen de licentie." if toegestaan
                  else "Niet toegestaan: " + "; ".join(reden) + "."),
    }


def bewaarplicht(stukken: list[dict], *, nu: date | None = None) -> dict:
    """445 — Wat moet om een grondslag bewaard blijven, en wat mag weg?

    Elke stuk is een regel met `naam`, `grondslag` en `bewaar_tot` (jjjj-mm-dd).
    Zonder grondslag hóórt er niets bewaard te worden: zulke stukken worden als
    overtreding van de bewaarplicht gemeld. Met een grondslag wordt gekeken of de
    termijn al verstreken is.
    """
    nu = nu or date.today()
    regels, te_vernietigen, zonder_grondslag = [], [], []
    for stuk in stukken:
        naam = str(stuk["naam"])
        grondslag = str(stuk.get("grondslag", "")).strip()
        if not grondslag:
            zonder_grondslag.append(naam)
            regels.append({"naam": naam, "grondslag": "", "status": "geen grondslag"})
            continue
        bewaar_tot = date.fromisoformat(str(stuk["bewaar_tot"]))
        mag_weg = nu > bewaar_tot
        if mag_weg:
            te_vernietigen.append(naam)
        regels.append({"naam": naam, "grondslag": grondslag,
                       "bewaar_tot": bewaar_tot.isoformat(),
                       "status": "mag vernietigd" if mag_weg else "te bewaren"})
    return {
        "regels": regels,
        "te_vernietigen": te_vernietigen,
        "zonder_grondslag": zonder_grondslag,
        "tekst": (f"{len(te_vernietigen)} stuk(ken) mogen vernietigd; "
                  + (f"let op: zonder grondslag bewaard: {', '.join(zonder_grondslag)}."
                     if zonder_grondslag else "alles met grondslag bewaard.")),
    }


def aansprakelijkheid(grens: float, schade: float) -> dict:
    """447 — Toets een schadebedrag aan de afgesproken aansprakelijkheidsgrens.

    De grens en het schadebedrag komen van buiten; de functie rekent uit welk deel
    binnen de grens valt en welk deel erboven uitkomt en dus zelf gedragen wordt.
    """
    if grens < 0 or schade < 0:
        raise ValueError("Bedragen mogen niet negatief zijn")
    binnen = min(schade, grens)
    boven = max(0.0, schade - grens)
    return {
        "grens": round(grens, 2),
        "schade": round(schade, 2),
        "gedekt": round(binnen, 2),
        "boven_grens": round(boven, 2),
        "overschrijdt": boven > 0,
        "tekst": (f"De schade van {schade:.2f} valt binnen de grens van {grens:.2f}."
                  if boven <= 0 else
                  f"De schade van {schade:.2f} komt {boven:.2f} boven de grens van {grens:.2f} uit."),
    }


def verzekering(som: float, vervangingswaarde: float) -> dict:
    """448 — Zet de verzekerde som af tegen de vervangingswaarde.

    Is de som lager dan wat vervanging kost, dan is er sprake van onderverzekering;
    de functie rekent het tekort en de verhouding uit in plaats van er iets van te
    vinden.
    """
    if som < 0 or vervangingswaarde < 0:
        raise ValueError("Bedragen mogen niet negatief zijn")
    tekort = max(0.0, vervangingswaarde - som)
    verhouding = (som / vervangingswaarde) if vervangingswaarde else 1.0
    return {
        "som": round(som, 2),
        "vervangingswaarde": round(vervangingswaarde, 2),
        "tekort": round(tekort, 2),
        "verhouding": round(verhouding, 3),
        "onderverzekerd": tekort > 0,
        "tekst": (f"De som van {som:.2f} dekt de vervangingswaarde van {vervangingswaarde:.2f}."
                  if tekort <= 0 else
                  f"Onderverzekerd: de som van {som:.2f} is {tekort:.2f} te laag "
                  f"voor een vervangingswaarde van {vervangingswaarde:.2f}."),
    }


def garantie(afnamedatum: str, termijn_maanden: int, *,
             nu: date | None = None) -> dict:
    """449 — Valt dit nog onder de garantie, of is de termijn voorbij?

    De garantietermijn komt uit de overeenkomst; de functie rekent het einde uit en
    meldt of het materiaal er nog onder valt.
    """
    nu = nu or date.today()
    afname = date.fromisoformat(str(afnamedatum))
    tot = _maand_later(afname, termijn_maanden)
    onder_garantie = nu <= tot
    return {
        "afname": afname.isoformat(),
        "garantie_tot": tot.isoformat(),
        "termijn_maanden": termijn_maanden,
        "onder_garantie": onder_garantie,
        "dagen_rest": (tot - nu).days,
        "tekst": (f"Nog onder garantie tot {tot.isoformat()} ({(tot - nu).days} dagen)."
                  if onder_garantie else
                  f"De garantie is op {tot.isoformat()} afgelopen; "
                  f"nu {abs((tot - nu).days)} dagen erbuiten."),
    }


# --------------------------------------------------------------------------
# 450, 451, 452, 453, 459: als er iets misgaat
# --------------------------------------------------------------------------

#: De standen waarin een klacht zich kan bevinden, in volgorde.
KLACHT_STATUSSEN = ("nieuw", "in behandeling", "afgehandeld")


def klachtenprocedure(klachten: list[dict], *, behandeltijd_dagen: int,
                      nu: date | None = None) -> dict:
    """450 — Welke klachten lopen over de afgesproken behandelingstijd heen?

    Elke klacht is een regel met `nummer`, `datum` (jjjj-mm-dd) en `status`. De
    behandelingstijd komt uit de overeenkomst. Een klacht die nog niet afgehandeld
    is en waarvan de termijn verstreken is, wordt als te laat gemeld.
    """
    nu = nu or date.today()
    regels, te_laat = [], []
    for klacht in klachten:
        datum = date.fromisoformat(str(klacht["datum"]))
        uiterlijk = datum + timedelta(days=behandeltijd_dagen)
        status = str(klacht.get("status", "nieuw"))
        over_tijd = status != "afgehandeld" and nu > uiterlijk
        if over_tijd:
            te_laat.append(str(klacht["nummer"]))
        regels.append({
            "nummer": klacht["nummer"], "status": status,
            "uiterlijk": uiterlijk.isoformat(),
            "te_laat": over_tijd,
            "dagen_over": max(0, (nu - uiterlijk).days) if over_tijd else 0,
        })
    return {
        "regels": regels,
        "te_laat": te_laat,
        "tekst": ("Geen klacht loopt over de termijn." if not te_laat else
                  "Over de termijn: " + ", ".join(te_laat) + "."),
    }


def escalatiepad(stappen: list[dict], *, huidige_stap: str | None = None) -> dict:
    """451 — Leg het escalatiepad op volgorde en wijs de volgende stap aan.

    Elke stap heeft `volgorde` (1, 2, 3, …) en een `naam` met een `contact`. De
    functie controleert dat de volgorde aaneengesloten is en geeft bij een
    `huidige_stap` de stap die daarop volgt — of meldt dat de top bereikt is.
    """
    gesorteerd = sorted(stappen, key=lambda s: int(s["volgorde"]))
    volgordes = [int(s["volgorde"]) for s in gesorteerd]
    gaten = [verwacht for i, verwacht in enumerate(range(1, len(gesorteerd) + 1))
             if i >= len(volgordes) or volgordes[i] != verwacht]
    namen = [str(s["naam"]) for s in gesorteerd]
    if huidige_stap is None:
        volgende = namen[0] if namen else None
        top_bereikt = False
    elif huidige_stap not in namen:
        volgende, top_bereikt = None, False
    else:
        plek = namen.index(huidige_stap)
        volgende = namen[plek + 1] if plek + 1 < len(namen) else None
        top_bereikt = volgende is None
    return {
        "pad": [{"volgorde": int(s["volgorde"]), "naam": s["naam"],
                 "contact": s.get("contact", "")} for s in gesorteerd],
        "gaten_in_volgorde": gaten,
        "volgende": volgende,
        "top_bereikt": top_bereikt,
        "tekst": ("Het escalatiepad is niet aaneengesloten: " + ", ".join(map(str, gaten))
                  if gaten else
                  (f"De top is bereikt; er is geen volgende stap na {huidige_stap}."
                   if top_bereikt else
                   (f"Volgende stap: {volgende}." if volgende else "Geen stappen opgegeven."))),
    }


def contactpersonen(contacten: list[dict],
                    rollen: tuple[str, ...] = ("opdrachtgever", "opdrachtnemer")) -> dict:
    """452 — Welke rol heeft een contact, en welke rollen ontbreken er?

    `contacten` is een lijst met `rol`, `naam` en eventueel `bereikbaar`. De
    functie koppelt elke opgegeven rol aan zijn contact en meldt welke rollen uit
    de lijst geen contact hebben.
    """
    per_rol = {}
    for contact in contacten:
        rol = str(contact.get("rol", "")).strip()
        if rol:
            per_rol.setdefault(rol, []).append({"naam": contact.get("naam", ""),
                                                "bereikbaar": contact.get("bereikbaar", "")})
    ontbreekt = [rol for rol in rollen if rol not in per_rol]
    return {
        "per_rol": per_rol,
        "ontbreekt": ontbreekt,
        "compleet": not ontbreekt,
        "tekst": ("Elke rol heeft een contact." if not ontbreekt else
                  "Zonder contact: " + ", ".join(ontbreekt) + "."),
    }


def responstijden(afspraak_uren: float, ontvangst: datetime,
                  reactie: datetime | None = None, *,
                  nu: datetime | None = None) -> dict:
    """453 — Viel de reactie binnen de afgesproken responstijd?

    De afspraak (in uren) en het moment van ontvangst komen van buiten. Is er nog
    geen reactie, dan wordt aan `nu` getoetst of de tijd al verstreken is.
    """
    if afspraak_uren <= 0:
        raise ValueError("De afspraak moet groter dan nul uur zijn")
    nu = nu or datetime.now()
    meetpunt = reactie if reactie is not None else nu
    verstreken = (meetpunt - ontvangst).total_seconds() / 3600
    binnen_tijd = verstreken <= afspraak_uren
    return {
        "afspraak_uren": afspraak_uren,
        "ontvangst": ontvangst.isoformat(timespec="seconds"),
        "reactie": reactie.isoformat(timespec="seconds") if reactie else None,
        "verstreken_uren": round(verstreken, 2),
        "binnen_tijd": binnen_tijd,
        "te_laat": not binnen_tijd,
        "tekst": (f"Binnen {verstreken:.1f} uur gereageerd op een afspraak van {afspraak_uren:.1f} uur."
                  if binnen_tijd else
                  f"Te laat: {verstreken:.1f} uur tegen een afspraak van {afspraak_uren:.1f} uur."),
    }


def meldplicht(ontdekt: datetime, termijn_uren: float, *,
               gemeld: datetime | None = None, nu: datetime | None = None) -> dict:
    """459 — De meldplicht bij een datalek, met de termijn die écht telt.

    De meldtermijn komt uit de afspraak (of de wet) en wordt hier niet verzonnen.
    De functie rekent de uiterste meldingstijd uit vanaf het moment van ontdekken,
    en toetst of er op tijd, te laat of nog niet is gemeld.
    """
    if termijn_uren <= 0:
        raise ValueError("De meldtermijn moet groter dan nul uur zijn")
    nu = nu or datetime.now()
    uiterlijk = ontdekt + timedelta(hours=termijn_uren)
    if gemeld is not None:
        op_tijd = gemeld <= uiterlijk
        return {
            "ontdekt": ontdekt.isoformat(timespec="seconds"),
            "uiterlijk": uiterlijk.isoformat(timespec="seconds"),
            "gemeld": gemeld.isoformat(timespec="seconds"),
            "op_tijd": op_tijd,
            "te_laat": not op_tijd,
            "tekst": (f"Op tijd gemeld, binnen de termijn tot {uiterlijk.isoformat(timespec='seconds')}."
                      if op_tijd else
                      f"Te laat gemeld; de termijn was {uiterlijk.isoformat(timespec='seconds')}."),
        }
    verstreken = nu > uiterlijk
    return {
        "ontdekt": ontdekt.isoformat(timespec="seconds"),
        "uiterlijk": uiterlijk.isoformat(timespec="seconds"),
        "gemeld": None,
        "op_tijd": None,
        "te_laat": verstreken,
        "uren_tot": round((uiterlijk - nu).total_seconds() / 3600, 2),
        "tekst": (f"Melden kan nog tot {uiterlijk.isoformat(timespec='seconds')} "
                  f"({(uiterlijk - nu).total_seconds() / 3600:.1f} uur)." if not verstreken else
                  f"De meldtermijn is op {uiterlijk.isoformat(timespec='seconds')} verstreken."),
    }


# --------------------------------------------------------------------------
# 454, 455, 456, 457, 460: levend houden
# --------------------------------------------------------------------------

#: De dagen van de week van maandag (0) tot zondag (6).
DAGNAMEN = ("maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag")


def _klok(tekst: str) -> tuple[int, int]:
    """Zet 'uu:mm' om in (uren, minuten)."""
    uur, _, minuut = tekst.strip().partition(":")
    return int(uur), int(minuut)


def onderhoudsvenster(venster: dict, moment: datetime) -> dict:
    """454 — Valt dit moment binnen het afgesproken onderhoudsvenster?

    `venster` heeft `dag` (naam van de week) en `van`/`tot` als 'uu:mm'. Een venster
    dat over middernacht heen loopt (`tot` vóór `van`) wordt ook goed afgehandeld.
    Zonder `dag` geldt het venster elke dag.
    """
    dag = venster.get("dag")
    van_u, van_m = _klok(venster["van"])
    tot_u, tot_m = _klok(venster["tot"])
    van_min = van_u * 60 + van_m
    tot_min = tot_u * 60 + tot_m
    nu_min = moment.hour * 60 + moment.minute

    dag_ok = True
    if dag:
        dag_ok = moment.weekday() == DAGNAMEN.index(dag.lower())
    if van_min <= tot_min:
        tijd_ok = van_min <= nu_min < tot_min
    else:  # loopt over middernacht heen
        tijd_ok = nu_min >= van_min or nu_min < tot_min
    binnen = dag_ok and tijd_ok
    return {
        "moment": moment.isoformat(timespec="minutes"),
        "dag": dag,
        "van": venster["van"],
        "tot": venster["tot"],
        "binnen_venster": binnen,
        "tekst": (f"Binnen het onderhoudsvenster ({venster['van']}-{venster['tot']})."
                  if binnen else
                  f"Buiten het onderhoudsvenster ({venster['van']}-{venster['tot']})."),
    }


def wijzigingsbeheer(wijziging: dict) -> dict:
    """455 — Mag deze wijziging door, of mist er nog een akkoord of een terugrol?

    Een wijziging komt door als hij goedgekeurd, getest en met een terugrol
    gedocumenteerd is. Wat er nog mist wordt bij naam genoemd, zodat het beheer
    weet wat er nog moet gebeuren voordat de wijziging ingaat.
    """
    eisen = {
        "goedgekeurd": "goedkeuring",
        "getest": "een geslaagde test",
        "terugrol_gedocumenteerd": "een gedocumenteerde terugrol",
    }
    mist = [omschrijving for sleutel, omschrijving in eisen.items() if not wijziging.get(sleutel)]
    mag_door = not mist
    return {
        "nummer": wijziging.get("nummer", ""),
        "mag_door": mag_door,
        "mist": mist,
        "tekst": (f"Wijziging {wijziging.get('nummer', '?')} mag door."
                  if mag_door else
                  f"Wijziging {wijziging.get('nummer', '?')} mist nog: "
                  + ", ".join(mist) + "."),
    }


def _versiesleutel(versie: str) -> tuple[int, ...]:
    """Zet '1.2.3' om in (1, 2, 3); ontbrekende delen tellen als nul."""
    delen = []
    for stuk in str(versie).split("."):
        cijfers = "".join(ch for ch in stuk if ch.isdigit())
        delen.append(int(cijfers) if cijfers else 0)
    return tuple(delen)


def releasebeleid(uitgaven: list[dict]) -> dict:
    """456 — Houd bij welke versie wanneer is uitgebracht, en of dat oploopt.

    Elke uitgave is een regel met `versie` en `datum` (jjjj-mm-dd). De functie zet
    de reeks op datum en op versienummer en meldt dubbelen en versies die niet
    netjes oplopen — precies wat een releasebeleid hoort te bewaken.
    """
    genummerd = [{"versie": str(r["versie"]), "datum": str(r["datum"])} for r in uitgaven]
    op_datum = sorted(genummerd, key=lambda r: r["datum"])
    op_versie = sorted(genummerd, key=lambda r: _versiesleutel(r["versie"]))

    alle_versies = [r["versie"] for r in genummerd]
    dubbelen = sorted({v for v in alle_versies if alle_versies.count(v) > 1})

    niet_oplopend = []
    vorige: tuple[int, ...] | None = None
    for regel in op_datum:
        sleutel = _versiesleutel(regel["versie"])
        if vorige is not None and sleutel <= vorige:
            niet_oplopend.append(regel["versie"])
        vorige = sleutel
    return {
        "op_volgorde": op_datum,
        "laatste": op_datum[-1] if op_datum else None,
        "dubbelen": dubbelen,
        "niet_oplopend": niet_oplopend,
        "tekst": ("De releases lopen netjes op." if not dubbelen and not niet_oplopend
                  else "Losse eindjes: " + ", ".join(
                      ([f"dubbel {d}" for d in dubbelen] +
                       [f"niet oplopend {v}" for v in niet_oplopend])) + "."),
    }


def bewaartermijnen_per_klant(klanten: list[dict], *,
                              nu: date | None = None) -> dict:
    """457 — Reken per klant uit wanneer de bewaartermijn afloopt.

    Elke klant is een regel met `naam`, `laatste_activiteit` (jjjj-mm-dd) en
    `termijn_maanden` uit de overeenkomst. De functie rekent de vervaldatum uit en
    bepaalt welke klanten nu verwijderd mogen worden.
    """
    nu = nu or date.today()
    per_klant, mag_verwijderen = {}, []
    for klant in klanten:
        naam = str(klant["naam"])
        laatste = date.fromisoformat(str(klant["laatste_activiteit"]))
        verloopt = _maand_later(laatste, int(klant["termijn_maanden"]))
        verlopen = nu > verloopt
        if verlopen:
            mag_verwijderen.append(naam)
        per_klant[naam] = {
            "laatste_activiteit": laatste.isoformat(),
            "termijn_maanden": int(klant["termijn_maanden"]),
            "verloopt": verloopt.isoformat(),
            "mag_verwijderen": verlopen,
            "dagen_tot": (verloopt - nu).days,
        }
    return {
        "per_klant": per_klant,
        "mag_verwijderen": mag_verwijderen,
        "tekst": ("Nog niets te verwijderen." if not mag_verwijderen else
                  "Bewaartermijn verstreken voor: " + ", ".join(mag_verwijderen) + "."),
    }


#: De punten waarop de jaarlijkse evaluatie wordt gescoord.
EVALUATIEPUNTEN = (
    "Zijn de leveringen op tijd en compleet geweest?",
    "Werden de responstijden gehaald?",
    "Zijn klachten binnen de termijn afgehandeld?",
    "Klopten de bewaar- en verwijderafspraken?",
    "Was het onderhoudsvenster afdoende?",
)


def jaarlijkse_evaluatie(scores: dict[str, float]) -> dict:
    """460 — De jaarlijkse evaluatie met punten en een uitgerekende score.

    Elke punt krijgt een cijfer van 1 tot 5 mee. De functie rekent het gemiddelde
    uit en velt daar een oordeel over; ontbrekende punten worden niet meegerekend
    maar wel gemeld, zodat te zien is waarop de score gebaseerd is.
    """
    if any(c < 1 or c > 5 for c in scores.values()):
        raise ValueError("Cijfers horen tussen 1 en 5 te liggen")
    behaald = {punt: float(scores[punt]) for punt in EVALUATIEPUNTEN if punt in scores}
    ontbrekend = [punt for punt in EVALUATIEPUNTEN if punt not in scores]
    gemiddelde = round(sum(behaald.values()) / len(behaald), 2) if behaald else None
    if gemiddelde is None:
        oordeel = "onbekend"
    elif gemiddelde >= 4.5:
        oordeel = "uitstekend"
    elif gemiddelde >= 3.5:
        oordeel = "goed"
    elif gemiddelde >= 2.5:
        oordeel = "voldoende"
    else:
        oordeel = "onvoldoende"
    return {
        "scores": behaald,
        "ontbrekend": ontbrekend,
        "gemiddelde": gemiddelde,
        "oordeel": oordeel,
        "tekst": (f"Gemiddeld {gemiddelde} over {len(behaald)} punt(en): {oordeel}."
                  if gemiddelde is not None else "Nog geen enkel punt gescoord."),
    }


def beschrijf() -> str:
    """Een leesbare tabel van de twintig opties en de functie die het werk doet."""
    regels = ["Afspraken, regels en contracten (500-boek 441-460)", ""]
    regels.append(f"{'Nr':<4} {'Optie':<28} {'Functie'}")
    regels.append("-" * 72)
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:<4} {titel:<28} {functie}")
    regels += ["", "Tarieven, termijnen en bedragen komen uit de overeenkomst;",
               "deze module rekent en toetst ze, maar verzint ze niet."]
    return "\n".join(regels)
