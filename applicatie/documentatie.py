"""Documentatie en opleiding: groep EU van het zesde optieboek (opties 2961-2980).

Deze module gaat over de uitleg die de software *zelf* geeft: wat een nieuwe
medewerker zonder begeleiding bij de hand heeft, en wat het programma opzoekt in
plaats van te gokken. Twintig opties, en geen ervan is een lap tekst in een tabel.

Twee dingen worden hier bewust **niet** gedaan, en dat staat er met zoveel woorden
in plaats van een gegokte waarde:

* **Er wordt geen tweede leeromgeving gebouwd.** Alles wat al bestaat wordt
  hergebruikt: de handleiding en de schermen van het dashboard, de eerste-keer-
  rondleiding en de fouttaal uit :mod:`werkspoor.bediening`, en de oefenkaart,
  de cursus, de vragen, de foutcodes en het CHANGELOG uit :mod:`naslag.opleiding`.
* **Verwijzen naar documenten gebeurt nooit naar bestanden die er niet zijn.** De
  PDF-documenten zijn op verzoek van de eigenaar uit de software gehaald;
  :data:`DOCUMENTEN_PADEN` is daarom leeg, en de functies die documenten noemen melden
  eerlijk dat er geen document is in plaats van naar verdwenen bestanden te wijzen.

De vaste vorm van elke functie is ``{"nummer", "status", "bewijs", "reden"}`` plus
eigen velden: ``status`` is ``goed``, ``afwijking`` of ``niet vast te stellen``,
``bewijs`` is de lijst met feiten waar de uitkomst op rust, en ``reden`` blijft leeg
als er niets te melden valt.
"""
from __future__ import annotations

import re
from pathlib import Path

from applicatie import accounts
from naslag import opleiding
from werkspoor import bediening

#: De map waarin deze module staat; de hulpbestanden worden hiernaast gezocht.
REPO = Path(__file__).resolve().parents[1]

#: De documenten waar deze module naar verwijst. Die is leeg: de PDF-documenten zijn op
#: verzoek van de eigenaar uit de software en van de schijven gehaald. Er wordt daarom
#: nergens naar een document verwezen; de functies melden eerlijk dat er geen document is
#: in plaats van naar een bestand te wijzen dat niet bestaat.
DOCUMENTEN_PADEN: tuple[str, ...] = ()

#: De twintig opties van groep EU, in nummervolgorde. De titel is de titel uit het
#: optieboek; de naam is de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2961, "Ingebouwde uitleg", "ingebouwde_uitleg"),
    (2962, "Interactieve rondleiding", "interactieve_rondleiding"),
    (2963, "Video-uitleg per taak", "video_uitleg"),
    (2964, "Overzicht van sneltoetsen", "overzicht_sneltoetsen"),
    (2965, "Oefenmodus zonder camera", "oefenmodus"),
    (2966, "Cursus voor nieuwe medewerkers", "cursus_nieuwe_medewerkers"),
    (2967, "Kennisbank in de software", "kennisbank"),
    (2968, "Vragenbank in de software", "vragenbank"),
    (2969, "Handleiding genereren", "handleiding_genereren"),
    (2970, "Documentatie per versie", "documentatie_per_versie"),
    (2971, "Kleine tips bij het opstarten", "starttip"),
    (2972, "Nieuwe functies uitgelicht", "nieuwe_functies"),
    (2973, "Toets na de opleiding", "toets_na_opleiding"),
    (2974, "Oefendraaidag naspelen", "oefendraaidag"),
    (2975, "Naslagwerk op de telefoon", "naslagwerk_telefoon"),
    (2976, "Scenariohulp bij storingen", "scenariohulp"),
    (2977, "Nieuwsbericht binnen de software", "nieuwsbericht"),
    (2978, "Helpfunctie doorzoeken", "help_doorzoeken"),
    (2979, "Kortere uitleg bij foutmelding", "foutmelding_kort"),
    (2980, "Opleidingsvoortgang bijhouden", "opleidingsvoortgang"),
)


class DocumentatieError(ValueError):
    """Een handeling die niet kan, met de reden erbij."""


def _uitkomst(nummer: int, status: str, bewijs=(), reden: str = "", **extra) -> dict:
    """Bouw het vaste antwoord van elke functie: nummer, status, bewijs en reden."""
    uitkomst = {"nummer": nummer, "status": status,
                "bewijs": [str(feit) for feit in bewijs], "reden": str(reden)}
    uitkomst.update(extra)
    return uitkomst


def _versie() -> str:
    """Het versienummer van de software, uit de bron (``dashboard_ui.APP_VERSION``)."""
    try:
        from applicatie.dashboard_ui import APP_VERSION
        return str(APP_VERSION)
    except ImportError:  # pragma: no cover - de GUI-stack hoort er wel te zijn
        tekst = (REPO / "applicatie" / "dashboard_ui.py").read_text(encoding="utf-8")
        treffer = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', tekst)
        return treffer.group(1) if treffer else ""


# --------------------------------------------------------------------------
# 2961-2963: uitleg op het scherm, de rondleiding en de video's
# --------------------------------------------------------------------------

def ingebouwde_uitleg(scherm: str) -> dict:
    """2961 — De uitleg bij één scherm, uit wat het programma werkelijk toont.

    WAT: geeft bij een schermnaam de korte uitleg die de software zelf kan tonen.
    HOE: leest eerst de schermen van het dashboard (``opleiding.gebruikershandleiding``,
    dat de echte schermen van ``accounts.WERKRUIMTE_LABELS`` volgt) en valt daarna
    terug op de uitleg van ``werkspoor.bediening.uitleg``. Een onbekende naam levert
    'niet vast te stellen' met de namen die wel bekend zijn; er wordt niets verzonnen.
    """
    kaal = str(scherm).strip().lower()
    hoofdstukken = {h["scherm"]: h for h in opleiding.gebruikershandleiding()["hoofdstukken"]}
    if kaal in hoofdstukken:
        hoofdstuk = hoofdstukken[kaal]
        return _uitkomst(2961, "goed", [
            f"het dashboard heeft een scherm '{kaal}' met het label '{hoofdstuk['titel']}'",
            f"de uitleg komt uit de gebruikershandleiding (hoofdstuk {hoofdstuk['nummer']})",
        ], "", scherm=kaal, titel=hoofdstuk["titel"], uitleg=hoofdstuk["uitleg"])
    uit = bediening.uitleg(scherm)
    if uit["gevonden"]:
        return _uitkomst(2961, "goed", [f"de uitleg van '{kaal}' komt uit de bedieningsuitleg"],
                         "", scherm=kaal, titel=kaal, uitleg=uit["uitleg"])
    return _uitkomst(2961, "niet vast te stellen", [],
                     f"Voor '{scherm}' is geen uitleg bekend. "
                     f"Bekende schermen: {', '.join(sorted(hoofdstukken))}.", scherm=kaal)


def interactieve_rondleiding(gedaan=None) -> dict:
    """2962 — De rondleiding door de belangrijkste handelingen, met wat al gedaan is.

    WAT: toont de vaste rondleiding en welke stap nu aan de beurt is.
    HOE: hergebruikt de eerste-keer-rondleiding van ``werkspoor.bediening``
    (``RONDLEIDING`` en ``eerste_keer_uitleg``) en zet die in de vaste vorm.
    """
    uit = bediening.eerste_keer_uitleg(gedaan)
    stappen = uit["stappen"]
    bewijs = [f"stap {i}: {stap['stap']}" for i, stap in enumerate(stappen, start=1)]
    reden = "" if uit["klaar"] else f"Volgende stap in de rondleiding: {uit['volgende']}."
    return _uitkomst(2962, "goed", bewijs, reden, stappen=stappen,
                     volgende=uit["volgende"], gedaan=uit["gedaan"], klaar=uit["klaar"])


#: De echte videobestanden die bij de opleiding horen.
VIDEO_BESTANDEN: dict[str, str] = {
    "rondleiding": "docs/video/media-ingest-dashboard-rondleiding.mp4",
    "console": "docs/video/media-ingest-console-demo.mp4",
}

#: Welke taak bij welk videobestand en welke scène hoort. De scène komt uit
#: ``opleiding.video_instructie``; de taaknamen zijn de echte handelingen van de ingest.
VIDEO_TAKEN: dict[str, tuple[str, int]] = {
    "rondleiding": ("rondleiding", 0),
    "overzicht": ("rondleiding", 1),
    "schijfcontrole": ("rondleiding", 1),
    "ingest": ("console", 2),
    "kaart": ("console", 2),
    "controle": ("console", 4),
    "bewijs": ("console", 5),
}


def video_uitleg(taak: str) -> dict:
    """2963 — De korte videouitleg die bij een taak hoort.

    WAT: geeft bij een taak het echte videobestand en de bijbehorende scène.
    HOE: kijkt in :data:`VIDEO_TAKEN`, controleert of het videobestand werkelijk in
    de bundel staat en haalt de scène op uit ``opleiding.video_instructie``. Een
    onbekende taak of een ontbrekend bestand levert 'niet vast te stellen'.
    """
    kaal = str(taak).strip().lower()
    if kaal not in VIDEO_TAKEN:
        return _uitkomst(2963, "niet vast te stellen", [],
                         f"Geen videouitleg voor '{taak}'. "
                         f"Bekend: {', '.join(sorted(VIDEO_TAKEN))}.", taak=kaal)
    sleutel, index = VIDEO_TAKEN[kaal]
    relatief = VIDEO_BESTANDEN[sleutel]
    pad = REPO / relatief
    if not pad.is_file():
        return _uitkomst(2963, "niet vast te stellen", [],
                         f"Het videobestand {relatief} staat niet in de bundel.", taak=kaal)
    scènes = opleiding.video_instructie()["scènes"]
    scène = scènes[index] if index < len(scènes) else None
    bewijs = [f"videobestand: {relatief} ({pad.stat().st_size} bytes)"]
    if scène is not None:
        bewijs.append(f"scène {scène['scène']}: {scène['beeld']} ({scène['seconden']} sec)")
    return _uitkomst(2963, "goed", bewijs, "", taak=kaal, video=relatief, scène=scène)


# --------------------------------------------------------------------------
# 2964-2965: sneltoetsen en oefenen zonder camera
# --------------------------------------------------------------------------

def overzicht_sneltoetsen() -> dict:
    """2964 — Alle sneltoetsen op een rij, uit de echte koppeling van het programma.

    WAT: toont elke toetsaanslag met de opdracht erachter.
    HOE: hergebruikt ``werkspoor.bediening.sneltoetsen``, dat de standaardtabel
    normaliseert en dubbele toetsen opspoort.
    """
    uit = bediening.sneltoetsen()
    bewijs = [f"{toets} -> {opdracht}" for toets, opdracht in sorted(uit["tabel"].items())]
    if uit["conflicten"]:
        return _uitkomst(2964, "afwijking", bewijs,
                         "Dubbele sneltoets: " + ", ".join(sorted(uit["conflicten"])) + ".",
                         aantal=uit["aantal"], tabel=uit["tabel"], conflicten=uit["conflicten"])
    return _uitkomst(2964, "goed", bewijs, "", aantal=uit["aantal"], tabel=uit["tabel"],
                     conflicten={})


def oefenmodus(map_) -> dict:
    """2965 — De ingest oefenen met voorbeeldmateriaal, zonder een echte kaart.

    WAT: zet een nagemaakte kaart klaar om de hele weg op te oefenen.
    HOE: hergebruikt ``opleiding.oefenomgeving``: die bouwt de oefenkaart in de map
    die de aanroeper aanwijst en raakt geen echte media aan. Bestaat de map niet,
    dan weigert die functie met de reden erbij.
    """
    uit = opleiding.oefenomgeving(map_)
    bewijs = [f"oefenkaart in {Path(uit['kaart']).as_posix()}"] + \
             [f"bestand: {naam}" for naam in uit["bestanden"]]
    return _uitkomst(2965, "goed", bewijs, "", kaart=uit["kaart"], aantal=uit["aantal"],
                     bytes=uit["bytes"])


# --------------------------------------------------------------------------
# 2966-2968: de cursus, de kennisbank en de vragenbank
# --------------------------------------------------------------------------

def cursus_nieuwe_medewerkers() -> dict:
    """2966 — Een vaste cursusreeks voor wie nieuw in het team begint.

    WAT: de modules van de online cursus in volgorde, met de praktijkstappen erbij.
    HOE: de modules komen uit ``opleiding.online_cursus`` en de vaste volgorde uit
    ``opleiding.quickstart``; er wordt niets nieuws verzonnen.
    """
    cursus = opleiding.online_cursus()
    stappen = opleiding.quickstart()["stappen"]
    bewijs = [f"module {m['module']}: {m['titel']} ({m['lessen']} lessen)" for m in cursus["modules"]]
    bewijs += [f"praktijkstap {s['stap']}: {s['doe']}" for s in stappen]
    return _uitkomst(2966, "goed", bewijs, "", modules=cursus["modules"],
                     lessen=cursus["aantal_lessen"], minuten=cursus["totaal_minuten"])


def _kennisbank_bronnen() -> list[dict]:
    """Verzamel de kennisbank uit de bronnen die het programma al uitlegt."""
    bronnen: list[dict] = []
    for regel in opleiding._faq_regels():
        bronnen.append({"soort": "vraag", "tekst": regel["antwoord"],
                        "termen": regel["termen"], "bron": regel["bron"]})
    for regel in opleiding._foutcode_regels():
        bronnen.append({"soort": "foutcode",
                        "tekst": f"[{regel['code']}] {regel['titel']}: {regel['uitleg']}",
                        "termen": [regel["code"].lower(), regel["titel"].lower()],
                        "bron": regel["bron"]})
    for scherm, uitleg in bediening.UITLEG.items():
        bronnen.append({"soort": "scherm", "tekst": uitleg, "termen": [scherm],
                        "bron": "werkspoor.bediening.UITLEG"})
    return bronnen


def kennisbank(*, zoek: str | None = None) -> dict:
    """2967 — Een doorzoekbare kennisbank uit wat het programma al uitlegt.

    WAT: bundelt de vragen (FAQ), de foutcodes en de schermuitleg tot één bank.
    HOE: bouwt de bank met :func:`_kennisbank_bronnen` en filtert op ``zoek``. Geen
    treffer levert 'niet vast te stellen' met de reden erbij.
    """
    bronnen = _kennisbank_bronnen()
    if zoek:
        kaal = str(zoek).strip().lower()
        bronnen = [b for b in bronnen
                   if kaal in " ".join(b["termen"]) or kaal in b["tekst"].lower()]
    bewijs = [f"{b['soort']}: {b['tekst']} (bron: {b['bron']})" for b in bronnen]
    if zoek and not bronnen:
        return _uitkomst(2967, "niet vast te stellen", [],
                         f"Geen kennisbankregel bij '{zoek}'.", aantal=0, regels=bronnen)
    return _uitkomst(2967, "goed", bewijs, "", aantal=len(bronnen), regels=bronnen)


def vragenbank(*, trefwoord: str | None = None) -> dict:
    """2968 — De meest gestelde vragen met antwoorden op één plek.

    WAT: de vragen uit de FAQ van het programma, met hun bron.
    HOE: hergebruikt ``opleiding._faq_regels`` en filtert op ``trefwoord``. Geen
    treffer levert 'niet vast te stellen' met de reden erbij.
    """
    regels = opleiding._faq_regels()
    if trefwoord:
        kaal = str(trefwoord).strip().lower()
        regels = [r for r in regels
                  if any(kaal in term for term in r["termen"]) or kaal in r["antwoord"].lower()]
    vragen = [{"antwoord": r["antwoord"], "termen": r["termen"], "bron": r["bron"]} for r in regels]
    bewijs = [f"{v['antwoord']} (bron: {v['bron']})" for v in vragen]
    if trefwoord and not vragen:
        return _uitkomst(2968, "niet vast te stellen", [],
                         f"Geen vraag bij '{trefwoord}'.", aantal=0, vragen=vragen)
    return _uitkomst(2968, "goed", bewijs, "", aantal=len(vragen), vragen=vragen)


# --------------------------------------------------------------------------
# 2969-2972: de handleiding, de versies, de tips en het nieuws
# --------------------------------------------------------------------------

def _bestaat(relatief: str) -> bool:
    """Of een document werkelijk in de bundel staat."""
    return (REPO / relatief).is_file()


def handleiding_genereren(machine: dict | None = None) -> dict:
    """2969 — Een handleiding op maat van deze machine.

    WAT: een handleiding met de schermen van het dashboard plus een
    instellingenhoofdstuk voor de opgegeven machine.
    HOE: de hoofdstukken komen uit ``opleiding.gebruikershandleiding`` (de echte
    schermen); de machinegegevens worden ingevuld waar ze zijn opgegeven. Wat niet
    is meegegeven heet 'onbekend', zodat er niets wordt gegokt. Deze handleiding
    wordt in de software zelf samengesteld; er hoort geen los PDF-document meer
    bij, want dat is op verzoek van de eigenaar uit de software gehaald.
    """
    machine = machine or {}
    uit = opleiding.gebruikershandleiding()
    hoofdstukken = [f"{h['nummer']}. {h['titel']}" for h in uit["hoofdstukken"]]
    velden = (("OneDrive-map", "onedrive_map"), ("Bestandsfilters", "filters"),
              ("Doorvoerplafond", "doorvoer_plafond"), ("Meldingen", "meldingen"))
    instellingen = [{"punt": naam, "waarde": machine.get(sleutel) or "onbekend"}
                    for naam, sleutel in velden]
    bewijs = hoofdstukken + [f"instelling {p['punt']}: {p['waarde']}" for p in instellingen]
    bewijs.append("los document op schijf: geen (de PDF's zijn op verzoek van de eigenaar "
                  "uit de software gehaald)")
    onbekend = [p["punt"] for p in instellingen if p["waarde"] == "onbekend"]
    reden = "" if not onbekend else "Nog onbekend voor deze machine: " + ", ".join(onbekend) + "."
    return _uitkomst(2969, "goed", bewijs, reden, document="",
                     hoofdstukken=uit["hoofdstukken"], instellingen=instellingen)


def _versies_uit_changelog() -> list[str]:
    """De versienummers uit het CHANGELOG, nieuwste eerst."""
    tekst = opleiding._lees_changelog()
    return re.findall(r"^## (\d+\.\d+\.\d+)", tekst, re.M)


def documentatie_per_versie(versie: str | None = None) -> dict:
    """2970 — Welke documentatie bij welke softwareversie hoort.

    WAT: zegt of de documentatie bij de opgevraagde versie hoort en meldt dat er
    geen los document meer is.
    HOE: het versienummer komt uit de software (``dashboard_ui.APP_VERSION``) en de
    beschikbare versies uit het CHANGELOG. Een versie die daar niet in staat levert
    'niet vast te stellen'. De PDF-documenten zijn op verzoek van de eigenaar uit de
    software gehaald; de uitkomst meldt daarom dat er geen document is in plaats van
    naar een bestand te verwijzen.
    """
    huidige = _versie()
    gevraagd = str(versie).strip() if versie else huidige
    bekend = _versies_uit_changelog()
    bewijs = [f"versie in de software: {huidige}", f"opgevraagde versie: {gevraagd}"]
    if DOCUMENTEN_PADEN:
        for relatief in DOCUMENTEN_PADEN:
            bewijs.append(f"document: {relatief} "
                          f"({'aanwezig' if _bestaat(relatief) else 'ontbreekt'})")
    else:
        bewijs.append("documenten: geen (op verzoek van de eigenaar uit de software gehaald)")
    if gevraagd == huidige:
        return _uitkomst(2970, "goed", bewijs, "", versie=huidige, actueel=True)
    if gevraagd in bekend:
        return _uitkomst(2970, "goed", bewijs,
                         f"De documentatie hoort bij versie {huidige}; voor {gevraagd} "
                         f"is er een oudere versie.", versie=gevraagd, actueel=False)
    return _uitkomst(2970, "niet vast te stellen", bewijs,
                     f"Versie '{gevraagd}' staat niet in het CHANGELOG.",
                     versie=gevraagd, actueel=False)


def starttip(*, soort: str | None = None) -> dict:
    """2971 — Een korte tip bij het opstarten, uit de eigen uitleg van het programma.

    WAT: één korte tip die de software kan tonen als iemand aan het werk gaat.
    HOE: de tips komen uit de FAQ van ``opleiding`` (``_faq_regels``), zodat elke
    tip op een echte bron rust. Geen tip bij het gevraagde onderwerp levert
    'niet vast te stellen'.
    """
    regels = opleiding._faq_regels()
    if soort:
        kaal = str(soort).strip().lower()
        regels = [r for r in regels if any(kaal in term for term in r["termen"])]
        if not regels:
            return _uitkomst(2971, "niet vast te stellen", [], f"Geen tip bij '{soort}'.",
                             tip="", bron="")
    if not regels:
        return _uitkomst(2971, "niet vast te stellen", [], "Er zijn geen tips beschikbaar.",
                         tip="", bron="")
    kies = regels[0]
    return _uitkomst(2971, "goed", [f"tip: {kies['antwoord']}", f"bron: {kies['bron']}"], "",
                     tip=kies["antwoord"], bron=kies["bron"])


def nieuwe_functies(*, aantal: int = 3) -> dict:
    """2972 — Wat er nieuw is na een update, uit het CHANGELOG.

    WAT: licht de nieuwste wijzigingen kort uit.
    HOE: hergebruikt ``opleiding.releasenotes``; er wordt niets beweerd dat niet in
    ``CHANGELOG.md`` staat.
    """
    uit = opleiding.releasenotes(aantal=aantal)
    nieuwste = uit["nieuwste"]
    if nieuwste is None:
        return _uitkomst(2972, "niet vast te stellen", [], "Het CHANGELOG bevat geen versies.",
                         versie="", punten=[])
    bewijs = [f"v{nieuwste['versie']} — {nieuwste['titel']}"] + \
             [f"- {punt}" for punt in nieuwste["punten"]]
    return _uitkomst(2972, "goed", bewijs, "", versie=nieuwste["versie"],
                     punten=nieuwste["punten"])


# --------------------------------------------------------------------------
# 2973-2974: de toets en de oefendraaidag
# --------------------------------------------------------------------------

def _toetsvragen() -> list[dict]:
    """De praktijktest na de opleiding: vragen met het juiste antwoord en de bron."""
    return [
        {"vraag": "Naar hoeveel onafhankelijke bestemmingen kopieert de software?",
         "juist": "2", "bron": "opleiding 390 / README"},
        {"vraag": "Hoeveel rollen kent het dashboard?",
         "juist": str(len(accounts.ROLES)), "bron": "accounts.ROLES"},
        {"vraag": "Mag een kijker bestanden innemen? (ja/nee)",
         "juist": "nee", "bron": "accounts.ROLES"},
        {"vraag": "Wordt de bronkaart beschreven tijdens de ingest? (ja/nee)",
         "juist": "nee", "bron": "README Veilig gebruik"},
    ]


def toets_na_opleiding(antwoorden=None) -> dict:
    """2973 — Een korte praktijktest met de uitslag erbij.

    WAT: kijkt de antwoorden na en meldt of iemand zelfstandig verder kan.
    HOE: de vragen en het juiste antwoord staan in :func:`_toetsvragen`. Er moeten
    evenveel antwoorden als vragen zijn; anders weigert de functie met de reden.
    Zonder antwoorden wordt 'niet vast te stellen' gemeld.
    """
    vragen = _toetsvragen()
    if antwoorden is None:
        return _uitkomst(2973, "niet vast te stellen",
                         [f"vraag {i}: {v['vraag']}" for i, v in enumerate(vragen, start=1)],
                         "Er zijn nog geen antwoorden ingeleverd.", vragen=vragen, aantal=len(vragen))
    antwoorden = list(antwoorden)
    if len(antwoorden) != len(vragen):
        raise DocumentatieError(
            f"Er zijn {len(vragen)} vragen en {len(antwoorden)} antwoorden; die horen gelijk te zijn.")
    nagekeken = []
    goed = 0
    for vraag, gegeven in zip(vragen, antwoorden):
        juist = str(gegeven).strip().lower() == str(vraag["juist"]).strip().lower()
        goed += int(juist)
        nagekeken.append({"vraag": vraag["vraag"], "gegeven": str(gegeven),
                          "juist": vraag["juist"], "goed": juist, "bron": vraag["bron"]})
    aantal = len(vragen)
    geslaagd = goed >= aantal - 1
    bewijs = [f"{'goed' if n['goed'] else 'fout'}: {n['vraag']} "
              f"(juist: {n['juist']}, bron: {n['bron']})" for n in nagekeken]
    reden = "" if geslaagd else f"Onvoldoende: {goed} van de {aantal} vragen goed."
    return _uitkomst(2973, "goed" if geslaagd else "afwijking", bewijs, reden,
                     goed=goed, aantal=aantal, geslaagd=geslaagd, nagekeken=nagekeken)


#: De tegenslagen die een oefendraaidag meespeelt, elk met wat je dan doet. Alle
#: vier zijn echte situaties uit de eigen uitleg van het programma.
OEFENDRAAIDAG: tuple[tuple[str, str], ...] = (
    ("Een volle kaart halverwege",
     "De kaart is vol; er wordt niet overgeschreven. Wissel van bron en ga verder."),
    ("Een trage kaart",
     "Onder een doorvoer van twintig MB/s verschijnt een waarschuwing: kijk de kabel en de poort na."),
    ("Een afgebroken ingest",
     "De ingest gaat verder waar hij gebleven was, met een onderbrekingspunt per bestemming."),
    ("Een losgeraakte doelschijf",
     "De ingest meldt de schijf; herstel de verbinding en hervat zonder opnieuw te beginnen."),
)


def oefendraaidag(map_) -> dict:
    """2974 — Speel een draaidag na, inclusief tegenslagen.

    WAT: een nagespeelde draaidag met de vaste punten en de tegenvallers erbij.
    HOE: hergebruikt ``opleiding.oefenomgeving`` voor de nagemaakte kaart en
    ``opleiding.draaidag_checklist`` voor de vaste punten; de tegenslagen staan in
    :data:`OEFENDRAAIDAG`. Er wordt geen echte media aangeraakt.
    """
    kaart = opleiding.oefenomgeving(map_)
    checklist = opleiding.draaidag_checklist()
    bewijs = [f"oefenkaart: {Path(kaart['kaart']).as_posix()} "
              f"met {kaart['aantal']} nieuw bestand(en)"]
    bewijs += [f"punt: {punt}" for punt in checklist.punten]
    bewijs += [f"tegenslag '{naam}': {actie}" for naam, actie in OEFENDRAAIDAG]
    return _uitkomst(2974, "goed", bewijs, "", kaart=kaart["kaart"], punten=checklist.punten,
                     tegenslagen=[naam for naam, _ in OEFENDRAAIDAG])


# --------------------------------------------------------------------------
# 2975-2977: het naslagwerk, de storingshulp en het nieuwsbericht
# --------------------------------------------------------------------------

def naslagwerk_telefoon() -> dict:
    """2975 — Een compacte versie van de uitleg voor op de telefoon.

    WAT: een korte tekst met de opties van het programma, om op de set op te zoeken.
    HOE: hergebruikt ``opleiding.spiekbriefje`` (de echte opties van de
    opdrachtregel) en houdt elke regel tot de eerste zin kort.
    """
    uit = opleiding.spiekbriefje()
    regels = ["Naslag — Werdens Media Media Ingest", ""]
    for optie in uit["opties"]:
        eerste = optie["help"].split(". ")[0].strip() if optie["help"] else ""
        regels.append(f"{optie['vlag']}: {eerste}")
    tekst = "\n".join(regels)
    return _uitkomst(2975, "goed", [f"{len(uit['opties'])} opties opgenomen",
                                    f"tekst van {len(tekst)} tekens"], "",
                     aantal=len(uit["opties"]), tekst=tekst)


def scenariohulp(code: str | int) -> dict:
    """2976 — Stap-voor-stap-hulp bij een veelvoorkomende storing.

    WAT: de uitleg van de foutcode plus de vaste stappen van de storing-checklist.
    HOE: zoekt de code op met ``opleiding.foutcode`` en neemt de punten van
    ``opleiding.storing_checklist`` als stappen erbij. Een onbekende code levert
    'niet vast te stellen' met de reden.
    """
    uit = opleiding.foutcode(code)
    if not uit["gevonden"]:
        return _uitkomst(2976, "niet vast te stellen", [], uit["tekst"], code=str(code))
    stappen = [{"stap": i, "doe": punt}
               for i, punt in enumerate(opleiding.storing_checklist().punten, start=1)]
    bewijs = [f"foutcode {uit['code']}: {uit['titel']}", f"uit te voeren: {uit['te_doen']}"]
    bewijs += [f"stap {s['stap']}: {s['doe']}" for s in stappen]
    return _uitkomst(2976, "goed", bewijs, "", code=uit["code"], titel=uit["titel"],
                     stappen=stappen)


def nieuwsbericht() -> dict:
    """2977 — Een kort nieuwsbericht in de software met de nieuwste afspraken.

    WAT: een bericht dat het programma kan tonen na een update.
    HOE: de inhoud komt uit het CHANGELOG (de nieuwste versie) via
    ``opleiding.releasenotes``; er wordt niets anders beweerd dan daar staat.
    """
    uit = opleiding.releasenotes(aantal=1)
    if not uit["nieuwste"]:
        return _uitkomst(2977, "niet vast te stellen", [], "Het CHANGELOG bevat geen versies.",
                         versie="", tekst="")
    nieuwste = uit["nieuwste"]
    tekst = (f"Nieuw in v{nieuwste['versie']}: {nieuwste['titel']}.\n"
             + "\n".join(f"- {punt}" for punt in nieuwste["punten"]))
    bewijs = [f"v{nieuwste['versie']} — {nieuwste['titel']}"] + \
             [f"- {punt}" for punt in nieuwste["punten"]]
    return _uitkomst(2977, "goed", bewijs, "", versie=nieuwste["versie"], tekst=tekst)


# --------------------------------------------------------------------------
# 2978-2980: het doorzoeken, de foutuitleg en de voortgang
# --------------------------------------------------------------------------

def help_doorzoeken(zoek: str) -> dict:
    """2978 — Doorzoek de uitleg en de kennisbank in één keer.

    WAT: alle plekken waar het programma iets uitlegt, in één zoekopdracht.
    HOE: zoekt in de schermuitleg (``opleiding.gebruikershandleiding``), de vragen
    (``opleiding._faq_regels``), de foutcodes (``opleiding._foutcode_regels``) en de
    bedieningsuitleg (``werkspoor.bediening.UITLEG``). Elke treffer noemt zijn bron.
    """
    kaal = (zoek or "").strip().lower()
    if not kaal:
        raise DocumentatieError("Geef een zoekwoord om in de help te doorzoeken.")
    treffers: list[dict] = []
    for hoofdstuk in opleiding.gebruikershandleiding()["hoofdstukken"]:
        if kaal in hoofdstuk["titel"].lower() or kaal in hoofdstuk["uitleg"].lower():
            treffers.append({"soort": "scherm",
                             "tekst": f"{hoofdstuk['titel']}: {hoofdstuk['uitleg']}",
                             "bron": "gebruikershandleiding"})
    for regel in opleiding._faq_regels():
        if kaal in regel["antwoord"].lower() or any(kaal in term for term in regel["termen"]):
            treffers.append({"soort": "vraag", "tekst": regel["antwoord"], "bron": regel["bron"]})
    for regel in opleiding._foutcode_regels():
        if (kaal in regel["code"].lower() or kaal in regel["titel"].lower()
                or kaal in regel["uitleg"].lower()):
            treffers.append({"soort": "foutcode",
                             "tekst": f"[{regel['code']}] {regel['titel']}: {regel['uitleg']}",
                             "bron": regel["bron"]})
    for scherm, uitleg in bediening.UITLEG.items():
        if kaal in scherm.lower() or kaal in uitleg.lower():
            treffers.append({"soort": "scherm", "tekst": f"{scherm}: {uitleg}",
                             "bron": "werkspoor.bediening.UITLEG"})
    bewijs = [f"{t['soort']}: {t['tekst']} (bron: {t['bron']})" for t in treffers]
    if not treffers:
        return _uitkomst(2978, "niet vast te stellen", [],
                         f"Geen uitleg gevonden bij '{zoek}'.", aantal=0, treffers=treffers)
    return _uitkomst(2978, "goed", bewijs, "", aantal=len(treffers), treffers=treffers)


def foutmelding_kort(fout) -> dict:
    """2979 — Een korte, begrijpelijke uitleg bij een foutmelding.

    WAT: een gewone zin en het meest waarschijnlijke advies bij een fout.
    HOE: probeert eerst de foutcode-tabel van ``opleiding.foutcode`` (uitgangscodes
    als 0, 1, 2 en namen als ``AuthError``); lukt dat niet, dan zet
    ``werkspoor.bediening.gewone_taal`` de technische fout om. Een onbekende fout
    levert 'niet vast te stellen' met de ruwe melding erbij.
    """
    kaal = str(fout).strip()
    code = opleiding.foutcode(kaal)
    if code["gevonden"]:
        return _uitkomst(2979, "goed",
                         [f"code {code['code']}: {code['titel']}",
                          f"wat te doen: {code['te_doen']}"],
                         "", kort=code["uitleg"], advies=code["te_doen"], code=code["code"])
    gewoon = bediening.gewone_taal(fout)
    bewijs = [f"melding: {gewoon['gewoon']}", f"advies: {gewoon['advies']}"]
    reden = "" if gewoon["herkend"] else \
        "Deze fout wordt niet herkend; de ruwe melding wordt doorgegeven."
    return _uitkomst(2979, "goed" if gewoon["herkend"] else "niet vast te stellen",
                     bewijs, reden, kort=gewoon["gewoon"], advies=gewoon["advies"],
                     ruw=gewoon["ruw"])


def opleidingsvoortgang(gedaan=None) -> dict:
    """2980 — Houd bij welke onderdelen van de opleiding iemand al heeft gedaan.

    WAT: de stand van de opleiding: wat af is en wat nog openstaat.
    HOE: de onderdelen zijn de moduletitels uit ``opleiding.online_cursus`` plus de
    praktijkstappen uit ``opleiding.quickstart``. Een onbekend onderdeel wordt
    geweigerd, zodat de voortgang altijd tegen de vaste lijst te vergelijken is.
    """
    onderdelen = [m["titel"] for m in opleiding.online_cursus()["modules"]]
    onderdelen += [f"praktijkstap {s['stap']}" for s in opleiding.quickstart()["stappen"]]
    gedaan = [str(deel) for deel in (gedaan or [])]
    onbekend = [deel for deel in gedaan if deel not in onderdelen]
    if onbekend:
        raise DocumentatieError(f"Onbekend opleidingsonderdeel: {', '.join(onbekend)}.")
    af = [onderdeel for onderdeel in onderdelen if onderdeel in gedaan]
    open_ = [onderdeel for onderdeel in onderdelen if onderdeel not in gedaan]
    klaar = not open_
    bewijs = [f"gedaan: {onderdeel}" for onderdeel in af]
    bewijs += [f"nog te doen: {onderdeel}" for onderdeel in open_]
    reden = "" if klaar else f"Nog te doen: {len(open_)} van de {len(onderdelen)} onderdelen."
    return _uitkomst(2980, "goed", bewijs, reden, onderdelen=onderdelen, gedaan=af,
                     open=open_, klaar=klaar,
                     voortgang=round(100 * len(af) / len(onderdelen)))


def beschrijf() -> str:
    """Een leesbare tabel van de twintig opties van groep EU."""
    regels = ["Documentatie en opleiding (zesde optieboek 2961-2980)", ""]
    for nummer, titel, functie in OPTIES:
        regels.append(f"  {nummer}  {titel:<30} {functie}()")
    return "\n".join(regels)
