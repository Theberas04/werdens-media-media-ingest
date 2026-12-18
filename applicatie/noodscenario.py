"""Noodscenario's en rampenplan: groep DG van het 3000-boek (opties 2161-2180).

Deze module gaat over de vraag die je hoopt nooit te hoeven stellen: *er is iets
ernstigs gebeurd, wat doen we nu?* Ze beschrijft geen wensen maar legt vast wat er
op zo'n moment moet gebeuren, wie er gebeld wordt, welk materiaal als eerste veilig
moet en waar het werk daarna weer wordt hervat.

Wat de module per optie doet:

* **Het plan en het draaiboek** (2161, 2171): het ingebouwde rampenplan per
  noodsituatie (brand, water, langdurige stroomuitval) en een kort draaiboek met de
  eerste minuten per situatie.
* **De volgorde van veiligstellen** (2163, 2165, 2172): het brandprotocol bij de
  opslag met mensen eerst, de evacuatievolgorde, en de prioriteitenlijst als er maar
  weinig tijd is.
* **De mensen** (2166, 2169, 2174, 2178): de noodcontacten bij de hand, de reservecrew
  die bijspringt als het vaste team uitvalt, het verzamelpunt buiten de set, en de
  vaste belvolgorde (contactboom) bij een calamiteit.
* **Het materiaal en het medium** (2164, 2175, 2179): het waterschade-protocol, de
  compacte gegevensset die bij een ontruiming als eerste mee naar buiten gaat, en het
  vastleggen van de schade aan kaarten en schijven.
* **Het hervatten** (2167, 2168, 2170, 2173): de uitwijklocatie, het herstelplan na
  een ramp, de opzet van een mobiele noodunit en de offline noodmodus waarin zonder
  netwerk wordt ingenomen.
* **Het leren** (2162, 2176, 2177, 2180): de noodprocedure per productie, het
  vastleggen van een geoefend noodscenario, een eigen noodscenario per klant, en de
  evaluatie na een incident.

Wat de software **niet** kan en daarom met zoveel woorden meldt in
:data:`NOG_NA_TE_GAAN` in plaats van een waarde te gokken:

* **Hersteltijden en normen bestaan hier niet.** Hoe lang een ramp duurt, hoe lang
  noodstroom meegaat of hoe snel een locatie weer bruikbaar is, staat nergens en
  wordt niet verzonnen. Waar gerekend kan worden (de overbrugtijd van noodstroom,
  het passen van een ingest) gebeurt dat met echte invoer of met de modules die dat
  al doen.
* **De oorzaak en de mate van fysieke schade** aan een kaart of schijf zijn niet uit
  het bestand af te leiden. De module stelt vast of een medium nog leesbaar is en
  legt dat vast; waarom het stuk is en of het te redden valt, beweert ze niet.
* **Of een ruimte veilig te betreden is** beoordeelt de software niet; dat oordeel is
  aan de hulpdiensten.

Hergebruik: het herstelplan na stroomuitval en het passen van een ingest komen uit
:mod:`opslag.herstel` (groep Q, 500-boek), de overbrugtijd van noodstroom uit
:mod:`opslag.continuiteit`, en de controlesom uit :mod:`inname.verificatie`. Die
worden hier niet nagemaakt maar aangeroepen, zodat er één waarheid is over wat
'hervatten', 'overbruggen' en 'controlesom' betekenen.

Elke functie levert een dict met in elk geval ``nummer``, ``status``, ``bewijs`` (een
lijst met feiten) en ``reden`` (leeg als er niets te melden valt), plus waar zinvol
extra velden. Waar iets weggeschreven wordt, gebeurt dat alleen op het pad dat de
aanroeper aanwijst.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path

from inname.verificatie import digest_van
from opslag.continuiteit import overbrugtijd
from opslag.herstel import herstelplan_stroomuitval, past_de_ingest

# --------------------------------------------------------------------------
# Vaste tabellen en constanten
# --------------------------------------------------------------------------

#: Feiten die in het materiaal ontbreken en daarom nooit worden gegokt. Elke functie
#: die zo'n feit tegenkomt meldt het met de reden hieruit, in plaats van een waarde
#: aan te nemen.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {
        "onderwerp": "Hersteltijden, termijnen en genormeerde eisen bij een ramp",
        "waarom": (
            "Hoe lang een ramp duurt, binnen welke tijd een locatie weer bruikbaar is "
            "of wat een norm voorschrijft, staat in geen enkel bestand van deze set. "
            "De software rekent met wat de aanroeper aanlevert (verbruik, accucapaci"
            "teit, vrije ruimte) en verzint geen tijd of termijn."
        ),
    },
    {
        "onderwerp": "De oorzaak en de mate van fysieke schade aan een kaart of schijf",
        "waarom": (
            "Of een medium rook-, water- of hitteschade heeft opgelopen en of het nog "
            "te redden valt, is niet uit de bestanden af te leiden. De software stelt "
            "alleen vast of een medium nog leesbaar is en berekent daarvan de "
            "controlesom; de oorzaak en de fysieke staat beweert ze niet."
        ),
    },
    {
        "onderwerp": "Of een ruimte of opslag veilig te betreden is",
        "waarom": (
            "De software kan niet vaststellen of een ruimte na brand of water veilig "
            "is voor mensen. Dat oordeel is aan de hulpdiensten; de brandprocedure "
            "stelt daarom mensen en veiligheid voorop en haalt niets uit een ruimte "
            "die niet veilig te betreden is."
        ),
    },
    {
        "onderwerp": "Of een aangewezen reservecrew op het moment van de ramp beschikbaar is",
        "waarom": (
            "De bezetting van de reservecrew is een live gegeven dat deze module niet "
            "kent. De functie wijst op grond van de meegegeven rooster aan wie "
            "opgeroepen moet worden en meldt welke rol daarna nog ongedekt is, in "
            "plaats van aan te nemen dat iemand komt."
        ),
    },
    {
        "onderwerp": "Hoe een nat medium technisch het beste te drogen of te redden is",
        "waarom": (
            "De juiste behandeling na waterschade verschilt per medium (kaart, schijf, "
            "band) en valt buiten deze software. Het waterschade-protocol zet de natte "
            "media apart en wijst aan wat als eerste veiliggesteld wordt, maar "
            "beweert niet welke droogmethode werkt."
        ),
    },
)

#: Het ingebouwde rampenplan (2161). Per noodsituatie de eerste stappen en waar de
#: software niets over kan zeggen. De stappen verwijzen naar de opties van deze groep
#: in plaats van er een tweede waarheid naast te zetten.
RAMPPENPLAN: tuple[dict, ...] = (
    {"situatie": "brand",
     "eerste_stappen": (
         "1. Zet mensen en eigen veiligheid voorop; betreed de ruimte alleen als de hulpdiensten dat goedvinden.",
         "2. Volg de aanwijzingen van de hulpdiensten; blus niet zelf in de buurt van de opslag.",
         "3. Stel de kaarten veilig zodra de ruimte veilig te betreden is (brandprotocol bij de opslag, optie 2163).",
         "4. Verplaats het veiliggestelde materiaal naar de uitwijklocatie (optie 2167).",
         "5. Meld de calamiteit via de contactboom (optie 2178) en leg de schade vast (optie 2179).",
     ),
     "let_op": "Of de ruimte veilig te betreden is, kan de software niet vaststellen; dat is een oordeel van de hulpdiensten."},
    {"situatie": "water",
     "eerste_stappen": (
         "1. Stel de niet-natte kaarten en schijven als eerste veilig; die zijn nog leesbaar.",
         "2. Houd nat geworden materiaal gescheiden van het droge materiaal.",
         "3. Behandel nat materiaal volgens het waterschade-protocol (optie 2164), zonder zelf een droogmethode te kiezen.",
         "4. Leg de schade per medium vast (optie 2179).",
         "5. Hervat de inname op de uitwijklocatie (optie 2167).",
     ),
     "let_op": "Hoe nat materiaal het beste te drogen is, hangt van het medium af en staat niet in dit plan."},
    {"situatie": "langdurige stroomuitval",
     "eerste_stappen": (
         "1. Ga met de noodstroomvoorziening na hoelang die de set nog overbrugt (overbrugtijd).",
         "2. Rond lopende schrijfacties netjes af voordat de voorziening leegraakt.",
         "3. Werk offline door tot het netwerk en de stroom terug zijn (offline noodmodus, optie 2173).",
         "4. Hervat op de tussenstand zodra de stroom terug is (herstelplan na ramp, optie 2168).",
     ),
     "let_op": "Hoelang de noodstroom meegaat hangt van het verbruik en de accu af; dat rekent de voorziening zelf uit, hier wordt geen tijd gegokt."},
)

#: Het korte draaiboek met de eerste minuten (2171), per noodsituatie.
DRAAIBOEK: tuple[dict, ...] = (
    {"situatie": "brand",
     "eerste_minuten": (
         "Breng mensen in veiligheid en laat de set staan.",
         "Bel de hulpdiensten en meld dat er kaarten en schijven in de buurt van de opslag staan.",
         "Geef de contactboom door zodat het team op de hoogte is.",
     ),
     "daarna": "Zodra de ruimte veilig is: kaarten veiligstellen (2163) en naar de uitwijklocatie (2167)."},
    {"situatie": "water",
     "eerste_minuten": (
         "Stop met werken in het natte gebied en houd mensen uit de buurt.",
         "Haal de droge kaarten en schijven weg voordat het water verder komt.",
         "Meld het bij de contactpersoon van de productie.",
     ),
     "daarna": "Nat materiaal apart zetten en het waterschade-protocol volgen (2164)."},
    {"situatie": "langdurige stroomuitval",
     "eerste_minuten": (
         "Controleer of de noodstroomvoorziening het overneemt.",
         "Stop met nieuwe innames en rond de lopende schrijfactie af.",
         "Meld de uitval via de contactboom.",
     ),
     "daarna": "Offline doorgaan (2173) en later hervatten op de tussenstand (2168)."},
)

#: De rangorde waarin materiaalsoorten bij een ramp als eerste veiliggesteld worden
#: (2163, 2165, 2172). Een lager getal gaat voor.
SOORT_RANG: dict[str, int] = {
    "bronkaart": 0,
    "kaart": 0,
    "schijf": 1,
    "ssd": 1,
    "backup": 2,
    "opslag": 2,
    "apparatuur": 3,
    "overig": 4,
}

#: De rangorde van de noodcontacten (2166). Een lager getal wordt eerder getoond.
CONTACT_RANG: dict[str, int] = {
    "hulpdienst": 0,
    "hulpdiensten": 0,
    "brandweer": 0,
    "ambulance": 0,
    "politie": 0,
    "bedrijfsleiding": 1,
    "productieleiding": 2,
    "operator": 3,
    "techniek": 4,
    "overig": 5,
}

#: De onderdelen die een mobiele noodunit minimaal nodig heeft (2170).
NOODUNIT_ONDERDELEN: tuple[str, ...] = (
    "stroom", "kaartlezers", "opslag", "netwerk",
)


def _rang(soort: str) -> int:
    """De rangorde van een materiaalsoort; onbekende soorten komen achteraan."""
    return SOORT_RANG.get(str(soort).strip().casefold(), SOORT_RANG["overig"])


# --------------------------------------------------------------------------
# Hulpmiddelen: kleine, pure functies
# --------------------------------------------------------------------------

def _uitkomst(nummer: int, status: str, bewijs, reden: str, **extra) -> dict:
    """Bouw het vaste antwoord: nummer, status, bewijs en reden, met optionele extra velden.

    Elke optie levert precies deze vorm, zodat een aanroeper nooit hoeft te raden welk
    veld een uitkomst draagt. ``bewijs`` is altijd een lijst met de feiten waarop de
    uitspraak steunt; ``reden`` is leeg als er niets te melden valt.
    """
    uit = {"nummer": nummer, "status": status,
           "bewijs": list(bewijs) if not isinstance(bewijs, str) else [bewijs],
           "reden": str(reden or "")}
    uit.update(extra)
    return uit


def _nu() -> str:
    """Het huidige moment als ISO-tekst in UTC."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _bijschrijven(pad: str | Path, regel: dict) -> None:
    """Schrijf één JSON-regel bij, ook als een vorige schrijfactie half afliep.

    Eindigt het bestand niet op een nieuwe regel, dan wordt die er eerst neergezet;
    anders plakt de nieuwe regel aan het halve record vast en gaan beide verloren.
    """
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


def _schrijf_json(pad: str | Path, gegevens) -> None:
    """Schrijf een JSON-bestand weg zonder dat het ooit half op schijf staat."""
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    tijdelijk = pad.with_name(pad.name + ".tmp")
    tijdelijk.write_text(json.dumps(gegevens, ensure_ascii=False, indent=2), encoding="utf-8")
    tijdelijk.replace(pad)


def _lees_json(pad: str | Path):
    """Lees een JSON-bestand; geeft ``None`` als het er niet is of onleesbaar is."""
    pad = Path(pad)
    if not pad.is_file():
        return None
    try:
        return json.loads(pad.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


# --------------------------------------------------------------------------
# 2161: rampenplan in de app
# --------------------------------------------------------------------------

def rampenplan_in_de_app(*, situatie: str | None = None) -> dict:
    """2161 — Het ingebouwde rampenplan: wat te doen bij brand, water of stroomuitval.

    WAT: geeft het volledige rampenplan terug, of het deelplan van één noodsituatie.
    HOE: het plan komt uit de vaste tabel ``RAMPPENPLAN`` (per situatie de eerste
    stappen en wat de software niet kan beoordelen). Zonder ``situatie`` volgt het
    hele plan; met een onbekende situatie wordt niets getoond maar gezegd welke
    situaties er zijn, in plaats van een leeg plan als "in orde" te presenteren.
    """
    if situatie is None:
        return _uitkomst(2161, "beschikbaar",
                         [s["situatie"] for s in RAMPPENPLAN],
                         f"Het rampenplan beschrijft {len(RAMPPENPLAN)} noodsituaties.",
                         situaties=[s["situatie"] for s in RAMPPENPLAN],
                         plan=[dict(s) for s in RAMPPENPLAN])
    kaal = str(situatie).strip().casefold()
    for deel in RAMPPENPLAN:
        if deel["situatie"].casefold() == kaal:
            return _uitkomst(2161, "beschikbaar", [deel["situatie"]],
                             "", situatie=deel["situatie"],
                             eerste_stappen=list(deel["eerste_stappen"]),
                             let_op=deel["let_op"])
    return _uitkomst(2161, "onbekend", [str(situatie)],
                     f"Voor '{situatie}' is geen deelplan; kies uit: "
                     + ", ".join(s["situatie"] for s in RAMPPENPLAN) + ".",
                     situatie=str(situatie), eerste_stappen=[])


# --------------------------------------------------------------------------
# 2162: noodprocedure per productie
# --------------------------------------------------------------------------

def noodprocedure_per_productie(productie: str, *, contacten, stappen,
                                pad: str | Path | None = None) -> dict:
    """2162 — Een eigen noodprocedure per productie met contactpersonen en stappen.

    WAT: stelt de noodprocedure van één productie samen, keurt hem en bewaart hem.
    HOE: een procedure zonder productienaam, zonder contactpersoon of zonder stappen
    is geen procedure en wordt geweigerd met de reden. Is alles ingevuld en is een
    ``pad`` opgegeven, dan gaat de procedure als JSON naar dat bestand en wordt
    meteen teruggelezen; klopt de teruggelezen inhoud niet, dan blijkt dat hier.
    """
    naam = str(productie or "").strip()
    contacten = [dict(c) if isinstance(c, dict) else {"naam": str(c)} for c in (contacten or [])]
    stappen = [str(s) for s in (stappen or []) if str(s).strip()]
    if not naam:
        return _uitkomst(2162, "geweigerd", ["geen productienaam"],
                         "Een noodprocedure zonder productie hoort nergens bij.", productie="")
    if not contacten:
        return _uitkomst(2162, "geweigerd", [f"productie '{naam}'", "geen contactpersonen"],
                         "Een noodprocedure zonder contactpersoon is niets waard.", productie=naam)
    if not stappen:
        return _uitkomst(2162, "geweigerd", [f"productie '{naam}'", "geen stappen"],
                         "Een noodprocedure zonder stappen is niets waard.", productie=naam)
    procedure = {"productie": naam, "contacten": contacten,
                 "stappen": stappen, "vastgelegd": _nu()}
    geschreven = None
    gecontroleerd = None
    if pad is not None:
        _schrijf_json(pad, procedure)
        terug = _lees_json(pad)
        gecontroleerd = terug == procedure
        geschreven = str(pad)
    return _uitkomst(2162, "opgeslagen",
                     [f"{len(contacten)} contactpersoon/-personen", f"{len(stappen)} stappen"]
                     + ([f"nagekeken in {Path(pad).as_posix()}"] if pad is not None else []),
                     "" if gecontroleerd in (True, None) else
                     "De teruggelezen procedure wijkt af van wat er geschreven is.",
                     productie=naam, procedure=procedure, geschreven=geschreven,
                     gecontroleerd=gecontroleerd)


# --------------------------------------------------------------------------
# 2163: brand bij de opslag
# --------------------------------------------------------------------------

def _sorteer_veiligstellen(onderdelen) -> list[dict]:
    """Zet onderdelen op volgorde van veiligstellen: kaart eerst, dan schijf, enzovoort."""
    regels = [{"naam": str(o.get("naam", o)) if isinstance(o, dict) else str(o),
               "soort": str(o.get("soort", "overig")).strip().casefold() if isinstance(o, dict) else "overig"}
              for o in (onderdelen or [])]
    regels.sort(key=lambda r: (_rang(r["soort"]), r["naam"]))
    return regels


def brand_bij_de_opslag(onderdelen, *, ruimte_veilig: bool) -> dict:
    """2163 — De aparte procedure voor brand in de buurt van de opslag, kaarten eerst.

    WAT: bepaalt de volgorde waarin materiaal uit de opslag veiliggesteld wordt en of
    dat nu mag gebeuren.
    HOE: de onderdelen worden op rangorde gezet (kaart voor schijf voor opslag voor
    apparatuur, zie ``SOORT_RANG``). Is de ruimte niet veilig te betreden, dan wordt er
    niets gehaald: mensen gaan voor materiaal en dat wordt met zoveel woorden gemeld.
    Welke kaarten er zijn en of ze uniek zijn, zegt de functie niet zonder opgave.
    """
    regels = _sorteer_veiligstellen(onderdelen)
    if not ruimte_veilig:
        return _uitkomst(2163, "eerst_veiligheid", ["ruimte niet veilig te betreden"],
                         "De ruimte is niet veilig te betreden; er wordt geen materiaal "
                         "gehaald. Mensen gaan voor kaarten. Volg de hulpdiensten.",
                         volgorde=[], veiliggesteld=0)
    if not regels:
        return _uitkomst(2163, "niets_te_doen", ["geen materiaal opgegeven"],
                         "Er is geen materiaal opgegeven om veilig te stellen.")
    return _uitkomst(2163, "prioriteit",
                     [f"{len(regels)} onderde(e)l(en)"] + [r["naam"] for r in regels],
                     f"Veiligstellen in deze volgorde: eerst de kaarten "
                     f"({sum(1 for r in regels if _rang(r['soort']) == 0)}), daarna het overige materiaal.",
                     volgorde=[r["naam"] for r in regels], veiliggesteld=len(regels))


# --------------------------------------------------------------------------
# 2164: waterschade-protocol
# --------------------------------------------------------------------------

def waterschade_protocol(media) -> dict:
    """2164 — De vaste werkwijze om kaarten en schijven na waterschade te redden.

    WAT: deelt de media in naar de toestand (droog of nat, leesbaar of niet) en bepaalt
    wat als eerste veiliggesteld wordt.
    HOE: per medium met ``naam``, ``nat`` en ``leesbaar`` wordt een vak gekozen. Droge
    leesbare media worden eerst gekopieerd; natte maar nog leesbare media daarna zolang
    dat gaat; natte onleesbare media worden apart gezet. Hoe een nat medium technisch te
    drogen is, beweert deze functie niet (zie ``NOG_NA_TE_GAAN``).
    """
    droog, nat_leesbaar, nat_onleesbaar = [], [], []
    for m in (media or []):
        naam = str(m.get("naam", m)) if isinstance(m, dict) else str(m)
        nat = bool(m.get("nat")) if isinstance(m, dict) else False
        leesbaar = bool(m.get("leesbaar", False)) if isinstance(m, dict) else False
        if not nat and leesbaar:
            droog.append(naam)
        elif nat and leesbaar:
            nat_leesbaar.append(naam)
        elif nat:
            nat_onleesbaar.append(naam)
        else:
            nat_leesbaar.append(naam)  # droog maar niet leesbaar: eerst lezen voor je iets doet
    volgorde = droog + nat_leesbaar + nat_onleesbaar
    if not volgorde:
        return _uitkomst(2164, "niets_te_doen", ["geen media opgegeven"],
                         "Er zijn geen media opgegeven om te behandelen.")
    return _uitkomst(2164, "protocol",
                     [f"droog en leesbaar: {len(droog)}", f"nat maar leesbaar: {len(nat_leesbaar)}",
                      f"nat en onleesbaar: {len(nat_onleesbaar)}"],
                     "Eerst de droge leesbare media veiligstellen, daarna de natte die nog "
                     "lezen; natte onleesbare media apart zetten. " + NOG_NA_TE_GAAN[4]["waarom"],
                     volgorde=volgorde, droog=droog, nat_leesbaar=nat_leesbaar,
                     nat_onleesbaar=nat_onleesbaar)


# --------------------------------------------------------------------------
# 2165: evacuatie van materiaal
# --------------------------------------------------------------------------

def evacuatie_van_materiaal(aanwezig) -> dict:
    """2165 — De checklist met de volgorde waarin materiaal bij ontruiming veiliggesteld wordt.

    WAT: geeft de ontruimingslijst in de vaste volgorde, maar alleen met wat er echt is.
    HOE: ``aanwezig`` is de inventarislijst (namen of dicts met ``naam`` en ``soort``).
    De volgorde komt uit ``SOORT_RANG`` (kaarten eerst). Wat niet in de lijst staat wordt
    niet genoemd: een checklist die materiaal noemt dat er niet is, is gevaarlijk. Krijgt
    iemand een eigen ``prioriteit`` mee, dan gaat die voor de soort-rangorde.
    """
    regels = []
    for o in (aanwezig or []):
        if isinstance(o, dict):
            regels.append({"naam": str(o.get("naam", "?")),
                           "soort": str(o.get("soort", "overig")).strip().casefold(),
                           "prioriteit": o.get("prioriteit")})
        else:
            regels.append({"naam": str(o), "soort": "overig", "prioriteit": None})
    def sleutel(regel):
        eigen = regel["prioriteit"]
        terugval = (_rang(regel["soort"]), regel["naam"])
        if isinstance(eigen, (int, float)):
            return (0, float(eigen), regel["naam"])
        return (1, terugval[0], terugval[1])
    regels.sort(key=sleutel)
    if not regels:
        return _uitkomst(2165, "leeg", ["geen materiaal opgegeven"],
                         "Er is geen materiaal opgegeven om te ontruimen.")
    return _uitkomst(2165, "checklist", [f"{len(regels)} onderde(e)l(en)"] + [r["naam"] for r in regels],
                     "Ontruimingsvolgorde bepaald; kaarten en schijven gaan voor het overige materiaal.",
                     checklist=[{"naam": r["naam"], "soort": r["soort"], "prioriteit": r["prioriteit"]}
                                for r in regels])


# --------------------------------------------------------------------------
# 2166: noodcontacten in app
# --------------------------------------------------------------------------

def noodcontacten_in_app(contacten) -> dict:
    """2166 — De belangrijkste noodcontacten direct in de app bij de hand.

    WAT: zet de meegegeven contacten op volgorde van belang en keurt ze.
    HOE: ``contacten`` is een lijst met ``naam``, ``rol`` en ``telefoon``. De volgorde
    komt uit ``CONTACT_RANG`` (hulpdiensten eerst). Een contact zonder telefoonnummer
    wordt apart gemeld: een contact dat je niet kunt bellen is geen noodcontact. Neemt
    een aanroeper eigen volgordecijfers mee, dan gaan die voor.
    """
    schoon, onvolledig = [], []
    for c in (contacten or []):
        if not isinstance(c, dict):
            c = {"naam": str(c)}
        naam = str(c.get("naam", "?")).strip() or "?"
        rol = str(c.get("rol", "overig")).strip().casefold() or "overig"
        telefoon = str(c.get("telefoon", "")).strip()
        eigen = c.get("volgnummer")
        regel = {"naam": naam, "rol": rol, "telefoon": telefoon, "volgnummer": eigen}
        if not telefoon:
            onvolledig.append(naam)
        schoon.append(regel)
    def sleutel(regel):
        if isinstance(regel.get("volgnummer"), (int, float)):
            return (0, float(regel["volgnummer"]), regel["naam"])
        return (1, CONTACT_RANG.get(regel["rol"], CONTACT_RANG["overig"]), regel["naam"])
    schoon.sort(key=sleutel)
    if not schoon:
        return _uitkomst(2166, "leeg", ["geen contacten opgegeven"],
                         "Er zijn geen noodcontacten opgegeven.")
    reden = "" if not onvolledig else \
        f"Let op: {len(onvolledig)} contact(en) zonder telefoonnummer ({', '.join(onvolledig)})."
    return _uitkomst(2166, "beschikbaar",
                     [f"{len(schoon)} contact(en)"] + [c["naam"] for c in schoon]
                     + ([f"zonder nummer: {', '.join(onvolledig)}"] if onvolledig else []),
                     reden, contacten=schoon, onvolledig=onvolledig)


# --------------------------------------------------------------------------
# 2167: uitwijklocatie instellen
# --------------------------------------------------------------------------

def uitwijklocatie_instellen(hoofdlocatie: str, uitwijklocatie: str, *,
                             pad: str | Path | None = None) -> dict:
    """2167 — Een tweede locatie waar de inname hervat kan worden als de hoofdlocatie uitvalt.

    WAT: keurt en bewaart de uitwijklocatie.
    HOE: de uitwijklocatie moet ingevuld zijn en mag niet dezelfde zijn als de
    hoofdlocatie; anders is er geen uitwijk. Is een ``pad`` opgegeven, dan wordt de
    instelling als JSON bewaard en teruggelezen. Of de uitwijklocatie nu bruikbaar is,
    hangt van de stroom en het netwerk ter plaatse af en wordt niet aangenomen.
    """
    hoofd = str(hoofdlocatie or "").strip()
    uitwijk = str(uitwijklocatie or "").strip()
    if not uitwijk:
        return _uitkomst(2167, "geweigerd", ["geen uitwijklocatie"],
                         "Er is geen uitwijklocatie opgegeven.", uitwijklocatie="")
    if uitwijk.casefold() == hoofd.casefold():
        return _uitkomst(2167, "geweigerd", [f"uitwijklocatie gelijk aan hoofdlocatie ({hoofd})"],
                         "De uitwijklocatie is dezelfde als de hoofdlocatie; dat is geen uitwijk.",
                         uitwijklocatie=uitwijk)
    instelling = {"hoofdlocatie": hoofd, "uitwijklocatie": uitwijk, "vastgelegd": _nu()}
    if pad is not None:
        _schrijf_json(pad, instelling)
        terug = _lees_json(pad)
        if terug != instelling:
            return _uitkomst(2167, "onbetrouwbaar", [f"nagekeken in {Path(pad).as_posix()}"],
                             "De teruggelezen instelling wijkt af van wat er geschreven is.",
                             uitwijklocatie=uitwijk)
    return _uitkomst(2167, "ingesteld", [f"hoofdlocatie: {hoofd}", f"uitwijklocatie: {uitwijk}"],
                     "De uitwijklocatie is vastgelegd; de inname kan daar hervatten.",
                     uitwijklocatie=uitwijk, instelling=instelling)


# --------------------------------------------------------------------------
# 2168: herstelplan na ramp
# --------------------------------------------------------------------------

def herstelplan_na_ramp(*, tussenstand=None, verwacht=None, oorzaak: str = "onbekend") -> dict:
    """2168 — Een stappenplan om na een ramp zo snel mogelijk weer te kunnen innemen.

    WAT: bepaalt waar de inname hervat wordt en welke stappen daarvoor nodig zijn.
    HOE: bij stroomuitval of een losgeraakte kaart wordt de tussenstand met
    :func:`opslag.herstel.herstelplan_stroomuitval` gelezen, zodat `klaar`,
    `onbetrouwbaar` en `hervat_bij` op dezelfde berekening steunen als groep Q. Zonder
    tussenstand is er niets te hervatten en wordt dat gezegd, in plaats van een plek te
    gokken. De duur van de ramp en een hersteltijd worden niet verzonnen.
    """
    kaal = str(oorzaak).strip().casefold()
    if tussenstand is None:
        return _uitkomst(2168, "geen_tussenstand", ["geen tussenstand opgegeven"],
                         "Zonder tussenstand is niet te bepalen waar de inname hervat; "
                         "begin opnieuw of geef het voortgangsjournaal mee.",
                         hervat_bij=None, klaar=[], onbetrouwbaar=[])
    plan = herstelplan_stroomuitval(tussenstand, verwacht=verwacht)
    if plan["hervat_bij"] is None and not plan["onbetrouwbaar"]:
        return _uitkomst(2168, "niets_te_hervatten", [plan["tekst"]],
                         "Volgens de tussenstand is er niets meer te hervatten.",
                         hervat_bij=None, klaar=plan["klaar"],
                         onbetrouwbaar=plan["onbetrouwbaar"])
    return _uitkomst(2168, "hervatten",
                     [f"{len(plan['klaar'])} klaar", f"hervat bij {plan['hervat_bij']}"]
                     + ([f"oorzaak: {kaal}"] if kaal and kaal != "onbekend" else []),
                     plan["tekst"], hervat_bij=plan["hervat_bij"], klaar=plan["klaar"],
                     onbetrouwbaar=plan["onbetrouwbaar"],
                     mogelijk_nog_te_doen=plan["mogelijk_nog_te_doen"])


# --------------------------------------------------------------------------
# 2169: back-upcrew inschakelen
# --------------------------------------------------------------------------

def back_upcrew_inschakelen(team, *, uitgevallen) -> dict:
    """2169 — Een vooraf aangewezen reservecrew oproepen bij uitval van het vaste team.

    WAT: bepaalt welke rollen door de uitval ongedekt raken en wie er opgeroepen wordt.
    HOE: ``team`` is de roosterlijst met ``naam``, ``rol`` en ``reserve`` (waar of niet).
    Per rol wordt gekeken of er nog een niet-uitgevallen vast lid is; zo niet, dan wordt
    de eerste beschikbare reserve voor die rol aangewezen. De functie neemt niet aan dat
    een reserve ook echt komt (zie ``NOG_NA_TE_GAAN``).
    """
    leden = [dict(t) if isinstance(t, dict) else {"naam": str(t)} for t in (team or [])]
    uit = {str(n).strip().casefold() for n in (uitgevallen or [])}
    per_rol: dict[str, dict] = {}
    for lid in leden:
        naam = str(lid.get("naam", "?")).strip()
        rol = str(lid.get("rol", "overig")).strip() or "overig"
        reserve = bool(lid.get("reserve"))
        vak = per_rol.setdefault(rol, {"vast": [], "reserve": []})
        (vak["reserve"] if reserve else vak["vast"]).append(naam)
    opgeroepen, ongedekt = [], []
    for rol in sorted(per_rol):
        vak = per_rol[rol]
        vast_over = [n for n in vak["vast"] if n.casefold() not in uit]
        if vast_over:
            continue
        reserve_over = [n for n in vak["reserve"] if n.casefold() not in uit]
        if reserve_over:
            opgeroepen.append({"rol": rol, "naam": reserve_over[0]})
        else:
            ongedekt.append(rol)
    if not leden:
        return _uitkomst(2169, "leeg", ["geen team opgegeven"],
                         "Er is geen team opgegeven.", opgeroepen=[], ongedekt=[])
    if ongedekt:
        return _uitkomst(2169, "tekort",
                         [f"{len(opgeroepen)} reserve(s) opgeroepen",
                          f"ongedekt: {', '.join(ongedekt)}"],
                         f"Voor {len(ongedekt)} rol(len) is geen vervanging; "
                         "roep ook buiten de vaste crew om hulp.",
                         opgeroepen=opgeroepen, ongedekt=ongedekt)
    if not opgeroepen:
        return _uitkomst(2169, "gedekt", ["vaste crew dekt alle rollen"],
                         "Alle rollen zijn nog bezet; er hoeft geen reserve opgeroepen te worden.",
                         opgeroepen=[], ongedekt=[])
    return _uitkomst(2169, "volledig",
                     [f"{len(opgeroepen)} reserve(s) opgeroepen"],
                     "De uitgevallen rollen zijn met de reservecrew gedekt.",
                     opgeroepen=opgeroepen, ongedekt=[])


# --------------------------------------------------------------------------
# 2170: mobiele noodunit
# --------------------------------------------------------------------------

def mobiele_noodunit(*, onderdelen, beschrijving: str = "") -> dict:
    """2170 — Hoe een mobiele innamemachine op een andere plek kan worden opgezet.

    WAT: toetst of de mobiele unit compleet is en levert de opzetbeschrijving.
    HOE: ``onderdelen`` is een dict die per onderdeel uit ``NOODUNIT_ONDERDELEN`` zegt of
    het aanwezig is (waar/onwaar). Ontbrekende onderdelen worden opgesomd, zodat een
    halve unit niet als gereed doorgaat. Een lege opgave levert geen oordeel: de functie
    meldt dan dat ze niets kan beoordelen.
    """
    onderdelen = dict(onderdelen or {})
    ontbreekt = [naam for naam in NOODUNIT_ONDERDELEN
                 if not bool(onderdelen.get(naam, False))]
    if not onderdelen:
        return _uitkomst(2170, "onbekend", ["geen onderdelen opgegeven"],
                         "Er is niets opgegeven; of de unit compleet is, is niet vast te stellen.",
                         ontbreekt=list(NOODUNIT_ONDERDELEN))
    beschrijving = str(beschrijving or "").strip()
    if ontbreekt:
        return _uitkomst(2170, "onvolledig",
                         [f"ontbreekt: {', '.join(ontbreekt)}"],
                         f"De mobiele unit mist {len(ontbreekt)} onderde(e)l(en) en is nog "
                         "niet inzetbaar.", ontbreekt=ontbreekt, beschrijving=beschrijving)
    return _uitkomst(2170, "gereed", [f"{len(NOODUNIT_ONDERDELEN)} onderdelen aanwezig"],
                     "De mobiele unit is compleet en kan op een andere plek worden opgezet.",
                     ontbreekt=[], beschrijving=beschrijving)


# --------------------------------------------------------------------------
# 2171: draaiboek noodscenario
# --------------------------------------------------------------------------

def draaiboek_noodscenario(situatie: str) -> dict:
    """2171 — Een kort draaiboek dat per noodsituatie de eerste minuten beschrijft.

    WAT: geeft de eerste-minutenlijst van één noodsituatie en wat daarna volgt.
    HOE: het draaiboek komt uit de vaste tabel ``DRAAIBOEK``. Een onbekende situatie
    levert geen verzonnen draaiboek op maar de lijst met bekende situaties.
    """
    kaal = str(situatie or "").strip().casefold()
    for deel in DRAAIBOEK:
        if deel["situatie"].casefold() == kaal:
            return _uitkomst(2171, "draaiboek",
                             [deel["situatie"], f"{len(deel['eerste_minuten'])} eerste-minutenstappen"],
                             "", situatie=deel["situatie"],
                             eerste_minuten=list(deel["eerste_minuten"]), daarna=deel["daarna"])
    return _uitkomst(2171, "onbekend", [str(situatie)],
                     f"Voor '{situatie}' is geen draaiboek; kies uit: "
                     + ", ".join(d["situatie"] for d in DRAAIBOEK) + ".",
                     situatie=str(situatie), eerste_minuten=[])


# --------------------------------------------------------------------------
# 2172: prioriteiten bij ramp
# --------------------------------------------------------------------------

def prioriteiten_bij_ramp(materiaal) -> dict:
    """2172 — Bepaalt welk materiaal bij een ramp als eerste veiliggesteld moet worden.

    WAT: rangschikt het materiaal op belangrijkheid, zodat bij weinig tijd de juiste
    keuze valt.
    HOE: elk stuk krijgt een rangorde op grond van zijn soort (``SOORT_RANG``, kaarten
    eerst). Uniek materiaal dat nog niet veiliggesteld is, weegt zwaarder dan materiaal
    dat al een kopie heeft; de aanroeper geeft dat met ``uniek`` en ``veiliggesteld`` mee.
    De weging telt feiten, ze gokt geen geldwaarde of schattingsbedrag.
    """
    regels = []
    for m in (materiaal or []):
        if not isinstance(m, dict):
            m = {"naam": str(m)}
        naam = str(m.get("naam", "?"))
        soort = str(m.get("soort", "overig")).strip().casefold()
        uniek = bool(m.get("uniek"))
        veilig = bool(m.get("veiliggesteld"))
        score = 0
        if uniek and not veilig:
            score = 0
        elif veilig:
            score = 2
        else:
            score = 1
        regels.append({"naam": naam, "soort": soort, "uniek": uniek,
                       "veiliggesteld": veilig, "score": score,
                       "rang": _rang(soort)})
    regels.sort(key=lambda r: (r["score"], r["rang"], r["naam"]))
    if not regels:
        return _uitkomst(2172, "leeg", ["geen materiaal opgegeven"],
                         "Er is geen materiaal opgegeven om te wegen.")
    eerste = [r["naam"] for r in regels if r["score"] == 0] or [regels[0]["naam"]]
    return _uitkomst(2172, "prioriteit", [f"{len(regels)} stuk(s) gewogen",
                                          f"eerst: {', '.join(eerste)}"],
                     "Uniek en nog niet veiliggesteld materiaal gaat voor; al gekopieerd "
                     "materiaal komt achteraan.",
                     volgorde=[r["naam"] for r in regels], eerste=eerste, weging=regels)


# --------------------------------------------------------------------------
# 2173: offline noodmodus
# --------------------------------------------------------------------------

def offline_noodmodus(*, netwerk_beschikbaar: bool, centrale_opslag_bereikbaar: bool,
                      lokale_vrije_ruimte_bytes: int, te_kopieren_bytes: int) -> dict:
    """2173 — Een modus waarin volledig offline kan worden ingenomen tot het netwerk terug is.

    WAT: bepaalt of de inname nu lokaal kan doorgaan zonder netwerk.
    HOE: zolang netwerk en centrale opslag bereikbaar zijn, is de noodaand niet nodig. Is
    er geen verbinding, dan wordt met :func:`opslag.herstel.past_de_ingest` nagekeken of
    de lokale schijf het nog aan kan; past het, dan gaat de inname offline door, anders
    wordt geweigerd met het tekort erbij. Er wordt geen doorvoer of duur gegokt.
    """
    if netwerk_beschikbaar and centrale_opslag_bereikbaar:
        return _uitkomst(2173, "niet_nodig", ["netwerk en centrale opslag bereikbaar"],
                         "Het netwerk en de centrale opslag werken; de offline noodaand is "
                         "niet nodig.")
    ruimte = past_de_ingest(int(lokale_vrije_ruimte_bytes), int(te_kopieren_bytes))
    if ruimte["past"]:
        return _uitkomst(2173, "offline_ingest",
                         ["geen verbinding met de centrale opslag", f"vrije ruimte: {ruimte['vrij_bytes']}"],
                         "De inname gaat offline door op de lokale schijf; hervat de upload "
                         "zodra het netwerk terug is.",
                         vrij_bytes=ruimte["vrij_bytes"], nodig_bytes=ruimte["nodig_bytes"])
    return _uitkomst(2173, "geblokkeerd",
                     [f"tekort: {ruimte['tekort_bytes']} byte"],
                     "De lokale schijf is te klein voor deze inname terwijl er geen "
                     "verbinding is; maak ruimte vrij voordat je begint.",
                     vrij_bytes=ruimte["vrij_bytes"], tekort_bytes=ruimte["tekort_bytes"])


# --------------------------------------------------------------------------
# 2174: samenkomen op noodlocatie
# --------------------------------------------------------------------------

def samenkomen_op_noodlocatie(locaties, *, set_locatie: str = "") -> dict:
    """2174 — Afspraken over waar het team samenkomt als de set moet worden verlaten.

    WAT: wijst het verzamelpunt aan en keurt het.
    HOE: ``locaties`` is een lijst met ``naam`` en ``verzamelpunt`` (waar of niet). Het
    eerste verzamelpunt wordt gekozen; is dat de set zelf, dan wordt geweigerd, want dan
    is er geen plek om samen te komen. Zonder verzamelpunt wordt gemeld dat het ontbreekt
    in plaats van de set als verzamelpunt te nemen.
    """
    punten = []
    for lok in (locaties or []):
        if not isinstance(lok, dict):
            lok = {"naam": str(lok)}
        naam = str(lok.get("naam", "?"))
        if bool(lok.get("verzamelpunt")):
            punten.append(naam)
    if not punten:
        return _uitkomst(2174, "geen_verzamelpunt", ["geen verzamelpunt aangewezen"],
                         "Er is geen verzamelpunt aangewezen; leg er een vast voordat de "
                         "set wordt verlaten.", verzamelpunt=None)
    keuze = punten[0]
    if set_locatie and keuze.casefold() == str(set_locatie).strip().casefold():
        return _uitkomst(2174, "geweigerd", [f"verzamelpunt is de set zelf ({keuze})"],
                         "Het verzamelpunt mag niet de set zelf zijn; kies een plek buiten "
                         "de set.", verzamelpunt=None)
    return _uitkomst(2174, "bepaald", [f"verzamelpunt: {keuze}", f"{len(punten)} aangewezen"],
                     f"Het team komt samen op '{keuze}' als de set wordt verlaten.",
                     verzamelpunt=keuze, alle=punten)


# --------------------------------------------------------------------------
# 2175: kerngegevens mee naar buiten
# --------------------------------------------------------------------------

def kerngegevens_mee_naar_uit(gegevens, *, draagbaar_bytes: int) -> dict:
    """2175 — Een compacte gegevensset die bij evacuatie als eerste mee naar buiten gaat.

    WAT: kiest welke gegevens in de draagbare ruimte passen en het meest belangrijk zijn.
    HOE: ``gegevens`` is een lijst met ``naam``, ``bytes`` en ``belangrijkheid`` (hoger is
    belangrijker). De lijst wordt op belangrijkheid gesorteerd en afgelopen tot de
    draagbare ruimte vol is; wat niet meer past wordt opgesomd zodat er niets stil
    achterblijft. Er wordt geen waarde aan een set gegevens gehangen die de aanroeper
    niet meegaf.
    """
    regels = []
    for g in (gegevens or []):
        if not isinstance(g, dict):
            continue
        regels.append({"naam": str(g.get("naam", "?")), "bytes": int(g.get("bytes", 0)),
                       "belangrijkheid": float(g.get("belangrijkheid", 0))})
    regels.sort(key=lambda r: (-r["belangrijkheid"], r["bytes"], r["naam"]))
    ruimte = int(draagbaar_bytes)
    meegenomen, achtergelaten = [], []
    gebruikt = 0
    for regel in regels:
        if gebruikt + regel["bytes"] <= ruimte:
            meegenomen.append(regel["naam"])
            gebruikt += regel["bytes"]
        else:
            achtergelaten.append(regel["naam"])
    if not regels:
        return _uitkomst(2175, "leeg", ["geen gegevens opgegeven"],
                         "Er zijn geen gegevens opgegeven om mee te nemen.")
    return _uitkomst(2175, "samengesteld",
                     [f"{len(meegenomen)} van {len(regels)} mee", f"{gebruikt} van {ruimte} byte gebruikt"],
                     (f"{len(achtergelaten)} gegevensset(s) passen niet in de draagbare ruimte "
                      "en blijven achter." if achtergelaten else
                      "Alle gegevens passen in de draagbare ruimte."),
                     meegenomen=meegenomen, achtergelaten=achtergelaten,
                     gebruikt_bytes=gebruikt, draagbaar_bytes=ruimte)


# --------------------------------------------------------------------------
# 2176: oefening vastleggen
# --------------------------------------------------------------------------

def oefening_vastleggen(datum: str, bevindingen, *, pad: str | Path | None = None) -> dict:
    """2176 — Een gehouden noodoefering wordt met datum en bevindingen geregistreerd.

    WAT: legt één geoefend noodscenario vast met datum en bevindingen.
    HOE: de datum wordt op jjjj-mm-dd gecontroleerd; een onleesbare datum wordt geweigerd.
    Bevindingen zijn een lijst met teksten. Is een ``pad`` opgegeven, dan wordt de
    oefening als regel in een JSONL-bestand bijgeschreven. Oefeningen bouwen niets om en
    verzinnen geen uitkomst; ze leggen vast wat er geoefend en gezien is.
    """
    tekst = str(datum or "").strip()
    try:
        date.fromisoformat(tekst)
    except ValueError:
        return _uitkomst(2176, "geweigerd", [f"datum '{tekst}'"],
                         "De datum is niet als jjjj-mm-dd te lezen; zo is niet vast te "
                         "leggen wanneer er geoefend is.")
    bevindingen = [str(b) for b in (bevindingen or []) if str(b).strip()]
    regel = {"datum": tekst, "bevindingen": bevindingen, "vastgelegd": _nu()}
    if pad is not None:
        _bijschrijven(pad, regel)
    return _uitkomst(2176, "vastgelegd",
                     [f"datum {tekst}", f"{len(bevindingen)} bevinding(en)"]
                     + ([f"in {Path(pad).as_posix()}"] if pad is not None else []),
                     "De oefening is met datum en bevindingen vastgelegd.", oefening=regel)


def oefeningen_overzicht(pad: str | Path) -> dict:
    """2176 — Het overzicht van alle vastgelegde noodoeferingen, oud naar nieuw."""
    regels = _lees_regels(pad)
    regels.sort(key=lambda r: str(r.get("datum", "")))
    if not regels:
        return _uitkomst(2176, "leeg", [f"geen oefeningen op {Path(pad).as_posix()}"],
                         "Er zijn nog geen noodoeferingen vastgelegd.", oefeningen=[])
    return _uitkomst(2176, "gevuld", [f"{len(regels)} oefening(en)"] + [r.get("datum", "") for r in regels],
                     f"{len(regels)} noodoefering(en) vastgelegd.", oefeningen=regels)


# --------------------------------------------------------------------------
# 2177: noodscenario per klant
# --------------------------------------------------------------------------

def noodscenario_per_klant(klant: str, *, scenario, pad: str | Path | None = None) -> dict:
    """2177 — Voor grote klanten kan een eigen noodscenario worden vastgelegd.

    WAT: keurt en bewaart het noodscenario van één klant.
    HOE: een scenario zonder klantnaam of zonder inhoud wordt geweigerd. ``scenario`` mag
    een tekst of een dict met stappen zijn. Is een ``pad`` opgegeven, dan gaat het als
    JSON naar dat bestand en wordt teruggelezen; een afwijking wordt gemeld in plaats van
    stil te blijven staan.
    """
    naam = str(klant or "").strip()
    if not naam:
        return _uitkomst(2177, "geweigerd", ["geen klantnaam"],
                         "Een noodscenario zonder klant hoort nergens bij.", klant="")
    leeg = (not scenario) if not isinstance(scenario, dict) else (not scenario.get("stappen"))
    if leeg:
        return _uitkomst(2177, "geweigerd", [f"klant '{naam}'", "geen inhoud"],
                         "Een noodscenario zonder inhoud is niets waard.", klant=naam)
    vast = {"klant": naam, "scenario": scenario, "vastgelegd": _nu()}
    if pad is not None:
        _schrijf_json(pad, vast)
        if _lees_json(pad) != vast:
            return _uitkomst(2177, "onbetrouwbaar", [f"nagekeken in {Path(pad).as_posix()}"],
                             "Het teruggelezen scenario wijkt af van wat er geschreven is.",
                             klant=naam)
    return _uitkomst(2177, "vastgelegd", [f"klant: {naam}"]
                     + ([f"in {Path(pad).as_posix()}"] if pad is not None else []),
                     f"Het noodscenario van '{naam}' is vastgelegd.", klant=naam, scenario=vast)


# --------------------------------------------------------------------------
# 2178: contactboom bij calamiteit
# --------------------------------------------------------------------------

def contactboom_bij_calamiteit(boom, *, bereikte=None, begin: str = "") -> dict:
    """2178 — Een vaste belvolgorde zodat bij een calamiteit iedereen snel wordt bereikt.

    WAT: bepaalt wie er nu gebeld moet worden volgens de contactboom.
    HOE: ``boom`` is een lijst met ``naam`` en ``belt`` (de namen die die persoon belt).
    De wortel is de naam waar niemand naartoe verwijst, of de meegegeven ``begin``. Wie
    al bereikt is (``bereikte``) wordt overgeslagen; gebeld wordt wie nog niet bereikt is
    maar wel een ouder heeft die bereikt is. Blijft er niemand over, dan is de boom rond.
    """
    knopen = {}
    gebeld_door = set()
    for k in (boom or []):
        if not isinstance(k, dict):
            continue
        naam = str(k.get("naam", "?")).strip()
        knopen[naam] = [str(n).strip() for n in (k.get("belt") or [])]
        gebeld_door.update(knopen[naam])
    if not knopen:
        return _uitkomst(2178, "leeg", ["geen contactboom opgegeven"],
                         "Er is geen contactboom opgegeven.", aanroepen=[])
    wortel = str(begin).strip() if str(begin).strip() in knopen else ""
    if not wortel:
        kandidaten = [n for n in knopen if n not in gebeld_door]
        wortel = sorted(kandidaten)[0] if kandidaten else sorted(knopen)[0]
    bereikt = {str(b).strip() for b in (bereikte or [])}
    if wortel not in bereikt:
        return _uitkomst(2178, "aanroepen", [f"begin bij {wortel}"],
                         f"Begin de belboom bij '{wortel}'.", aanroepen=[wortel], wortel=wortel)
    te_bellen = []
    for ouder, kinderen in knopen.items():
        if ouder in bereikt:
            for kind in kinderen:
                if kind not in bereikt and kind not in te_bellen:
                    te_bellen.append(kind)
    te_bellen.sort()
    if not te_bellen:
        return _uitkomst(2178, "rond", [f"wortel {wortel}", f"{len(bereikt)} bereikt"],
                         "Iedereen in de boom is bereikt.", aanroepen=[], wortel=wortel)
    return _uitkomst(2178, "aanroepen", [f"{len(te_bellen)} te bellen"],
                     f"Bel nu: {', '.join(te_bellen)}.", aanroepen=te_bellen, wortel=wortel)


# --------------------------------------------------------------------------
# 2179: herstel na brandschade
# --------------------------------------------------------------------------

def herstel_na_brandschade(media, *, algoritme: str = "sha256") -> dict:
    """2179 — De mate van schade aan kaarten en schijven vaststellen en documenteren.

    WAT: stelt per medium vast of het nog leesbaar is en legt dat met een controlesom vast.
    HOE: elk pad wordt opnieuw geopend en met :func:`inname.verificatie.digest_van` gelezen.
    Een leesbaar medium krijgt zijn controlesom; een onleesbaar medium wordt met de reden
    gemeld. De oorzaak van de schade en of het medium te redden valt, beweert de functie
    niet (zie ``NOG_NA_TE_GAAN``); ze documenteert alleen wat ze kan vaststellen.
    """
    regels = []
    for m in (media or []):
        pad = Path(m.get("pad", m.get("naam", ""))) if isinstance(m, dict) else Path(str(m))
        regel = {"medium": pad.name or str(pad), "pad": pad.as_posix()}
        if not pad.is_file():
            regel["leesbaar"] = False
            regel["reden"] = "Het medium is niet gevonden of niet te openen."
        else:
            try:
                regel["leesbaar"] = True
                regel["bytes"] = pad.stat().st_size
                regel["digest"] = digest_van(pad, algoritme)
                regel["reden"] = ""
            except OSError as fout:
                regel["leesbaar"] = False
                regel["reden"] = f"Niet te lezen: {fout}"
        regels.append(regel)
    leesbaar = [r for r in regels if r["leesbaar"]]
    onleesbaar = [r for r in regels if not r["leesbaar"]]
    if not regels:
        return _uitkomst(2179, "leeg", ["geen media opgegeven"],
                         "Er zijn geen media opgegeven om te onderzoeken.")
    if onleesbaar:
        return _uitkomst(2179, "gedocumenteerd",
                         [f"{len(leesbaar)} leesbaar", f"{len(onleesbaar)} onleesbaar"]
                         + [r["medium"] for r in onleesbaar],
                         f"{len(onleesbaar)} medium/media zijn niet te lezen. Bewaar ze en "
                         "raadpleeg een deskundige; de oorzaak stelt deze functie niet vast.",
                         media=regels, onleesbaar=onleesbaar, algoritme=algoritme)
    return _uitkomst(2179, "gedocumenteerd",
                     [f"{len(leesbaar)} leesbaar", "alle media gelezen"],
                     "Alle media zijn nog leesbaar en hun controlesom is vastgelegd.",
                     media=regels, onleesbaar=[], algoritme=algoritme)


# --------------------------------------------------------------------------
# 2180: evaluatie na incident
# --------------------------------------------------------------------------

def evaluatie_na_incident(incident: str, *, bevindingen, verbeterpunten,
                          pad: str | Path | None = None) -> dict:
    """2180 — Na elk incident een korte evaluatie met verbeterpunten voor de volgende keer.

    WAT: legt de evaluatie van één incident vast.
    HOE: een incident zonder naam wordt geweigerd. Bevindingen en verbeterpunten zijn
    lijsten met teksten; is een ``pad`` opgegeven, dan gaat de evaluatie als regel in een
    JSONL-bestand. Een evaluatie zonder verbeterpunten wordt opgeslagen maar met de
    reden gemeld, want daar leert niemand iets van.
    """
    naam = str(incident or "").strip()
    if not naam:
        return _uitkomst(2180, "geweigerd", ["geen incidentnaam"],
                         "Een evaluatie hoort bij een incident; geef aan welk incident het was.")
    bevindingen = [str(b) for b in (bevindingen or []) if str(b).strip()]
    verbeterpunten = [str(p) for p in (verbeterpunten or []) if str(p).strip()]
    regel = {"incident": naam, "bevindingen": bevindingen,
             "verbeterpunten": verbeterpunten, "vastgelegd": _nu()}
    if pad is not None:
        _bijschrijven(pad, regel)
    reden = "" if verbeterpunten else \
        "De evaluatie is vastgelegd zonder verbeterpunten; zonder verbeterpunt leert " \
        "de volgende keer niets."
    return _uitkomst(2180, "vastgelegd",
                     [f"incident: {naam}", f"{len(bevindingen)} bevinding(en)",
                      f"{len(verbeterpunten)} verbeterpunt(en)"]
                     + ([f"in {Path(pad).as_posix()}"] if pad is not None else []),
                     reden, evaluatie=regel)


def evaluaties_overzicht(pad: str | Path) -> dict:
    """2180 — Het overzicht van alle vastgelegde evaluaties."""
    regels = _lees_regels(pad)
    if not regels:
        return _uitkomst(2180, "leeg", [f"geen evaluaties op {Path(pad).as_posix()}"],
                         "Er zijn nog geen evaluaties vastgelegd.", evaluaties=[])
    return _uitkomst(2180, "gevuld", [f"{len(regels)} evaluatie(s)"],
                     f"{len(regels)} incident(en) geëvalueerd.", evaluaties=regels)


# --------------------------------------------------------------------------
# De optietabel en de beschrijving
# --------------------------------------------------------------------------

#: De twintig opties van groep DG, met per optie het nummer, de titel en de functie
#: die het echte werk doet. ``nummer`` is het nummer in het 3000-boek (2161-2180).
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2161, "Rampenplan in de app", "rampenplan_in_de_app"),
    (2162, "Noodprocedure per productie", "noodprocedure_per_productie"),
    (2163, "Brand bij de opslag", "brand_bij_de_opslag"),
    (2164, "Waterschade protocol", "waterschade_protocol"),
    (2165, "Evacuatie van materiaal", "evacuatie_van_materiaal"),
    (2166, "Noodcontacten in app", "noodcontacten_in_app"),
    (2167, "Uitwijklocatie instellen", "uitwijklocatie_instellen"),
    (2168, "Herstelplan na ramp", "herstelplan_na_ramp"),
    (2169, "Back-upcrew inschakelen", "back_upcrew_inschakelen"),
    (2170, "Mobiele noodunit", "mobiele_noodunit"),
    (2171, "Draaiboek noodscenario", "draaiboek_noodscenario"),
    (2172, "Prioriteiten bij ramp", "prioriteiten_bij_ramp"),
    (2173, "Offline noodmodus", "offline_noodmodus"),
    (2174, "Samenkomen op noodlocatie", "samenkomen_op_noodlocatie"),
    (2175, "Kerngegevens mee naar buiten", "kerngegevens_mee_naar_uit"),
    (2176, "Oefening vastleggen", "oefening_vastleggen"),
    (2177, "Noodscenario per klant", "noodscenario_per_klant"),
    (2178, "Contactboom bij calamiteit", "contactboom_bij_calamiteit"),
    (2179, "Herstel na brandschade", "herstel_na_brandschade"),
    (2180, "Evaluatie na incident", "evaluatie_na_incident"),
)


def tabel() -> list[dict]:
    """De twintig opties op een rij, met per stuk of de functie bestaat."""
    return [{"nummer": nummer, "titel": titel, "functienaam": functie,
             "beschikbaar": callable(globals().get(functie))}
            for nummer, titel, functie in OPTIES]


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel."""
    regels = ["Noodscenario's en rampenplan (3000-boek DG, 2161-2180)", ""]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>4}  {titel:<32} {functie}")
    regels += ["", "Wat de software niet zelf kan vaststellen (zie NOG_NA_TE_GAAN):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)


__all__ = [
    "NOG_NA_TE_GAAN", "OPTIES", "RAMPPENPLAN", "DRAAIBOEK", "SOORT_RANG", "CONTACT_RANG",
    "NOODUNIT_ONDERDELEN",
    "rampenplan_in_de_app", "noodprocedure_per_productie", "brand_bij_de_opslag",
    "waterschade_protocol", "evacuatie_van_materiaal", "noodcontacten_in_app",
    "uitwijklocatie_instellen", "herstelplan_na_ramp", "back_upcrew_inschakelen",
    "mobiele_noodunit", "draaiboek_noodscenario", "prioriteiten_bij_ramp",
    "offline_noodmodus", "samenkomen_op_noodlocatie", "kerngegevens_mee_naar_uit",
    "oefening_vastleggen", "oefeningen_overzicht", "noodscenario_per_klant",
    "contactboom_bij_calamiteit", "herstel_na_brandschade", "evaluatie_na_incident",
    "evaluaties_overzicht", "tabel", "beschrijf",
]
