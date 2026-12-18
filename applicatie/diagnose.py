"""Diagnose en support: groep ET van het 3000-boek (opties 2941-2960).

Deze module gaat over de vraag die op een set het vaakst terugkomt als er iets
misgaat: *wat is er aan de hand, en hoe krijgen we dat zonder gedoe bij de support?*

Wat de module per optie doet:

* **Verzamelen en delen** (2941, 2942): in één handeling een diagnosepakket met
  logboeken, instellingen en statusgegevens samenstellen, en de technische
  logboeken los naar een map kopiëren om buiten de set te bekijken.
* **Opzoeken en melden** (2943, 2946, 2947, 2956, 2957, 2958): een foutcode
  opzoeken in de ingebouwde lijst, een fout automatisch melden, een crashrapport
  vastleggen, een korte technische samenvatting opstellen, een supportticket
  aanmaken en een fout die al eerder werd gemeld herkennen.
* **Zelf kijken** (2948, 2949, 2950, 2951, 2953, 2959): controle bij het opstarten
  van schijven, netwerk en rechten, een netwerkdiagnose, een schijfdiagnose, een
  prestatieprofiel, één interne statuspagina en een verbindingstest naar de server,
  de cloud en de gedeelde mappen.
* **Herhalen en beveiligen** (2952, 2954, 2955): een eerdere handeling stap voor
  stap herhalen om de fout te laten terugkomen, de software in onderhoudsmodus
  zetten, en starten in veilige modus met alleen de basisvoorzieningen.
* **Op afstand** (2944, 2945, 2960): een ondersteuner of beheerder op afstand
  laten meekijken. De software stelt de sessie samen en legt hem vast, maar opent
  de verbinding zelf niet; dat doet een apart hulpmiddel.

Hergebruik: de schijfcijfers komen uit :mod:`opslag.drive_health`, de netwerkkaarten
uit :func:`doorgifte.netwerk.toets_netwerk`, de doorvoer uit
:func:`opslag.kwaliteit.snelheidsmeting`, de meldingen uit
:mod:`applicatie.notifications` en de machinenaam uit
:func:`applicatie.notifications.machine_naam`. Die worden hier aangeroepen, niet
nagemaakt, zodat er één waarheid is over wat 'gezond', 'bereikbaar' en 'snel' betekent.

Bewust eerlijk: wat deze software niet zelf kan (een verbinding op afstand openen,
een scherm delen, een bericht echt afleveren) meldt elke functie met de reden in
plaats van te doen alsof. Wat niet meetbaar is staat met de reden in
:data:`NOG_NA_TE_GAAN`. Elke functie levert de vaste vorm: ``nummer``, ``status``,
``bewijs`` (lijst met feiten) en ``reden``, plus waar nodig extra velden.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from applicatie import notifications
from doorgifte import netwerk as netwerkmodule
from opslag import drive_health
from opslag.kwaliteit import snelheidsmeting

# ---------------------------------------------------------------------------
# Vaste tabellen en constanten
# ---------------------------------------------------------------------------

#: De ingebouwde lijst met foutcodes van deze software. Elke code heeft een korte
#: uitleg en een mogelijke oplossing. Het is het eigen register van de
#: innamesoftware; er wordt geen code verzonnen die de software niet zelf uitgeeft.
FOUTCODES: dict[str, dict] = {
    "IN-001": {"uitleg": "Een bronbestand op de kaart kon niet worden gelezen.",
               "oplossing": "Controleer de kaart en de lezer; probeer een andere lezer "
                            "of een andere poort en neem de kaart opnieuw in.",
               "bron": "register inname"},
    "IN-002": {"uitleg": "Er is geen ruimte meer op de bestemmingsschijf.",
               "oplossing": "Maak ruimte vrij of wissel de schijf; de inname hervat waar "
                            "hij gebleven is.",
               "bron": "register inname"},
    "IN-003": {"uitleg": "Een bestemmingsschijf is tijdens het kopiëren losgeraakt.",
               "oplossing": "Sluit de schijf weer aan en hervat de inname; het laatst "
                            "geschreven bestand wordt opnieuw gedaan.",
               "bron": "register inname"},
    "IN-004": {"uitleg": "De controlesom van het gekopieerde bestand wijkt af van de bron.",
               "oplossing": "Kopieer dat bestand opnieuw; wijkt het daarna nog af, dan is "
                            "de bron of de schijf verdacht.",
               "bron": "register inname"},
    "NET-001": {"uitleg": "De server of het opslagsysteem is niet bereikbaar.",
               "oplossing": "Controleer de netwerkkabel, de schakelaar en of de share "
                            "gekoppeld is; test daarna de verbinding opnieuw.",
               "bron": "register netwerk"},
    "NET-002": {"uitleg": "De cloud of de synchronisatiemap is niet bereikbaar.",
               "oplossing": "Controleer de internetverbinding en de aanmelding bij de "
                            "clouddienst; de inname zelf gaat gewoon door.",
               "bron": "register netwerk"},
    "ACC-001": {"uitleg": "Geen toegang tot een map of bestand dat nodig is.",
               "oplossing": "Controleer de rechten van de map en de gebruiker waarmee de "
                            "software draait.",
               "bron": "register rechten"},
    "CFG-001": {"uitleg": "Een instelling heeft een ongeldige waarde.",
               "oplossing": "Open de instellingen en zet de waarde terug binnen de "
                            "toegestane grenzen.",
               "bron": "register instellingen"},
    "LOG-001": {"uitleg": "Het logboek kan niet worden weggeschreven.",
               "oplossing": "Controleer of de schijf vol is en of de map beschrijfbaar is; "
                            "een volle schijf is de meest voorkomende oorzaak.",
               "bron": "register logboek"},
    "HD-001": {"uitleg": "Een schijf wordt te warm.",
               "oplossing": "Zorg voor koeling, verdeel het werk over meerdere schijven of "
                            "pauzeer de inname kort.",
               "bron": "register schijfgezondheid"},
    "HD-002": {"uitleg": "Een schijf is aan vervanging toe.",
               "oplossing": "Neem geen nieuwe opnames meer op deze schijf; plan de "
                            "vervanging in en kopieer de inhoud over.",
               "bron": "register schijfgezondheid"},
}

#: De standaard poort voor een verbindingstest als er geen poort is opgegeven.
STANDAARD_TESTPOORT = 8080

#: Wat deze module niet zelf kan, met de reden erbij. Elke functie die zo'n feit
#: tegenkomt meldt het met deze reden in plaats van een waarde of een handeling te
#: verzinnen. De tests controleren dat elk punt een onderwerp en een reden heeft.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderwerp": "2944, 2945, 2960 — het openen van een verbinding op afstand",
     "waarom": ("Een sessie op afstand (een tunnel of een gedeeld scherm) wordt door een "
                "apart hulpmiddel opgezet, niet door deze software. Deze functies stellen "
                "de sessie samen, toetsen of er toestemming is en leggen vast wie wanneer "
                "meekeek; het openen van de echte verbinding gebeurt elders.")},
    {"onderwerp": "2946, 2947, 2956 — of een melding of crashrapport ook werkelijk aankomt",
     "waarom": ("Of een bericht toekomt hangt van het gekozen kanaal af (mail, webhook, "
                "berichtenbus). Deze module stelt de melding samen en, als er een melder "
                "is meegegeven, geeft hem door aan :mod:`applicatie.notifications`; het "
                "afleveren zelf valt buiten deze module.")},
    {"onderwerp": "2949, 2959 — de kwaliteit van een verbinding voorbij bereikbaarheid",
     "waarom": ("Een verbindingstest meet of een adres antwoordt (een TCP-verbinding of "
                "een leesbare map). De werkelijke doorvoer en de wachttijd naar een "
                "specifieke server of cloud meet deze functie niet; daarvoor is "
                ":func:`doorgifte.netwerk.controleer_pad` met een echt proefbestand nodig.")},
    {"onderwerp": "2947 — een crash die het draaiende programma zelf opvangt",
     "waarom": ("Een crashrapport wordt hier opgebouwd uit de foutgegevens die de "
                "aanroeper aanlevert. Het automatisch opvangen van een crash vraagt een "
                "vangnet in het draaiende programma zelf; deze functie legt vast wat haar "
                "wordt gegeven en verzint geen crashgegevens.")},
)


# ---------------------------------------------------------------------------
# Kleine, zuivere hulpmiddelen
# ---------------------------------------------------------------------------

def _uitkomst(nummer: int, status: str, bewijs, reden: str = "", **extra) -> dict:
    """Bouw het vaste antwoord: nummer, status, bewijs en reden, plus extra velden.

    Elke optie levert precies deze vorm, zodat een aanroeper nooit hoeft te raden
    welk veld een uitkomst draagt. ``bewijs`` is altijd een lijst met de feiten
    waarop de uitspraak steunt; ``reden`` is leeg als er niets te melden valt.
    """
    uit = {"nummer": nummer, "status": status,
           "bewijs": list(bewijs) if not isinstance(bewijs, str) else [bewijs],
           "reden": _schoon(reden)}
    uit.update(extra)
    return uit


def _nu(nu: datetime | None = None) -> str:
    """Het huidige tijdstip als ISO-tekst in UTC, seconde nauwkeurig."""
    moment = nu or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def _schoon(tekst) -> str:
    """Een veld netjes als tekst, met regeleindes en dubbele spaties weg."""
    return re.sub(r"\s+", " ", str(tekst or "")).strip()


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


def _ruimte(waarde) -> str:
    """Zet bytes om naar een leesbare maat, zonder 40 MB als '0,0 GB' te tonen."""
    grootte = float(waarde)
    for eenheid in ("B", "kB", "MB", "GB", "TB"):
        if abs(grootte) < 1024.0 or eenheid == "TB":
            return f"{grootte:.1f} {eenheid}"
        grootte /= 1024.0
    return f"{grootte:.1f} TB"


def _veilige_naam(tekst: str) -> str:
    """Een bestandsnaam zonder pad of vreemde tekens, veilig op elk systeem."""
    schoon = re.sub(r"[^0-9A-Za-z._-]+", "-", str(tekst).strip())
    return schoon.strip("-.") or "stuk"


def _sha256_van(pad: str | Path) -> str:
    """De SHA-256 van één bestand, in brokken gelezen zodat het geheugen heel blijft."""
    hasher = hashlib.sha256()
    with Path(pad).open("rb") as stroom:
        while stuk := stroom.read(1024 * 1024):
            hasher.update(stuk)
    return hasher.hexdigest()


def _lees_json(pad: str | Path, standaard):
    """Lees een JSON-bestand; ontbreekt of hapert het, dan de standaardwaarde."""
    pad = Path(pad)
    if not pad.is_file():
        return standaard
    try:
        return json.loads(pad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return standaard


def _schrijf_json(pad: str | Path, gegevens) -> Path:
    """Schrijf JSON weg via een tijdelijk bestand, zodat een crash niets breekt."""
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    tijdelijk = pad.with_name(f"{pad.name}.deel")
    tijdelijk.write_text(json.dumps(gegevens, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tijdelijk, pad)
    return pad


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
        except ValueError:
            continue
        if isinstance(gegevens, dict):
            uit.append(gegevens)
    return uit


def _machine(machine: str = "") -> str:
    """De machinenaam: die van de aanroeper, of anders die van deze machine."""
    return _schoon(machine) or notifications.machine_naam()


# ---------------------------------------------------------------------------
# 2941 — Diagnosepakket maken
# ---------------------------------------------------------------------------

def _geheimen_weglaten(instellingen: dict | None) -> tuple[dict, list[str]]:
    """Laat sleutels die op een geheim lijken uit de instellingen en meld welke.

    Een diagnosepakket gaat naar de support; wachtwoorden en sleutels horen daar
    niet in. De namen van de weggelaten sleutels worden wel gemeld, zodat te zien
    is dat er niets stil is verdwenen.
    """
    uit: dict = {}
    weggelaten: list[str] = []
    for sleutel, waarde in (instellingen or {}).items():
        laag = str(sleutel).lower()
        if any(deel in laag for deel in ("password", "wachtwoord", "sleutel", "secret",
                                         "apikey", "api_key", "token")):
            weggelaten.append(str(sleutel))
            continue
        uit[str(sleutel)] = waarde
    return uit, weggelaten


def diagnosepakket_maken(uitvoermap: str | Path, *, logboek_paden=(), instellingen=None,
                         status_pad: str | Path | None = None, extra_bestanden=(),
                         machine: str = "", versie: str = "", nu: datetime | None = None,
                         zip_uitgang: bool = True) -> dict:
    """2941 — Verzamel logboeken, instellingen en statusgegevens tot één pakket.

    WAT: zet in één map bij elkaar wat de support nodig heeft om een probleem
    buiten de set te bekijken: de technische logboeken, de instellingen (zonder
    wachtwoorden en sleutels), het statusbestand van de koffer en eventuele extra
    bestanden. Er hoort een ``manifest.json`` bij met per onderdeel de herkomst,
    de grootte en de controlesom.
    HOE: de bestanden worden gekopieerd en gehasht; de instellingen worden met
    :func:`_geheimen_weglaten` ontdaan van geheimen en als JSON weggeschreven.
    Is ``zip_uitgang`` waar, dan komt er ook een ``.zip`` naast de map, klaar om
    te versturen. Ontbreekt een logboek, dan wordt dat gemeld en niet stil
    overgeslagen.
    """
    uitvoermap = Path(uitvoermap)
    stempel = (nu or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    pakketmap = uitvoermap / f"diagnosepakket-{stempel}"
    try:
        pakketmap.mkdir(parents=True, exist_ok=True)
    except OSError as fout:
        return _uitkomst(2941, "niet_vast_te_stellen", [f"uitvoermap {uitvoermap}"],
                         f"De pakketmap kon niet worden gemaakt: {fout}.")
    onderdelen: list[dict] = []
    ontbreekt: list[str] = []

    def _voeg_toe(naam: str, bron: Path | None, gegevens=None):
        doel = pakketmap / naam
        if gegevens is not None:
            doel.write_text(json.dumps(gegevens, ensure_ascii=False, indent=2), encoding="utf-8")
        else:
            doel.write_bytes(Path(bron).read_bytes())
        onderdelen.append({"naam": naam, "herkomst": str(bron) if bron else "samengesteld",
                           "bytes": doel.stat().st_size, "sha256": _sha256_van(doel)})

    for pad in logboek_paden or ():
        pad = Path(pad)
        if not pad.is_file():
            ontbreekt.append(str(pad))
            continue
        _voeg_toe(f"logboek-{_veilige_naam(pad.name)}", pad)
    if status_pad is not None:
        pad = Path(status_pad)
        if pad.is_file():
            _voeg_toe("kofferstatus.json", pad)
        else:
            ontbreekt.append(str(pad))
    for pad in extra_bestanden or ():
        pad = Path(pad)
        if pad.is_file():
            _voeg_toe(f"extra-{_veilige_naam(pad.name)}", pad)
        else:
            ontbreekt.append(str(pad))

    schoon, weggelaten = _geheimen_weglaten(instellingen)
    _voeg_toe("instellingen.json", None, schoon)

    manifest = {
        "moment": _nu(nu), "machine": _machine(machine), "versie": _schoon(versie),
        "onderdelen": onderdelen, "ontbreekt": ontbreekt,
        "weggelaten_sleutels": weggelaten,
    }
    _voeg_toe("manifest.json", None, manifest)

    zip_pad = None
    if zip_uitgang:
        try:
            zip_pad = pakketmap.with_suffix(".zip")
            with zipfile.ZipFile(zip_pad, "w", zipfile.ZIP_DEFLATED) as zak:
                for bestand in sorted(pakketmap.rglob("*")):
                    if bestand.is_file():
                        zak.write(bestand, arcname=bestand.relative_to(pakketmap).as_posix())
        except OSError as fout:
            zip_pad = None
            ontbreekt.append(f"zip kon niet worden gemaakt: {fout}")

    bewijs = [f"{len(onderdelen)} onderdeel/onderdelen in {pakketmap.as_posix()}",
              f"machine: {manifest['machine']}"]
    if weggelaten:
        bewijs.append(f"{len(weggelaten)} geheime sleutel(s) weggelaten")
    if ontbreekt:
        bewijs.append(f"{len(ontbreekt)} bron(nen) niet gevonden")
    reden = ("Niet gevonden of overgeslagen: " + ", ".join(ontbreekt) + ".") if ontbreekt else ""
    return _uitkomst(2941, "samengesteld", bewijs, reden,
                     pakketmap=pakketmap.as_posix(),
                     zip=zip_pad.as_posix() if zip_pad else "",
                     manifest=manifest, aantal=len(onderdelen),
                     weggelaten_sleutels=weggelaten)


# ---------------------------------------------------------------------------
# 2942 — Logboeken downloaden
# ---------------------------------------------------------------------------

def logboeken_downloaden(logboek_paden, *, uitvoermap: str | Path, nu: datetime | None = None) -> dict:
    """2942 — Kopieer de technische logboeken naar een map om ze buiten de set te bekijken.

    WAT: elk opgegeven logboek wordt naar ``uitvoermap`` gekopieerd met de
    controlesom erbij, zodat een probleem buiten de set te onderzoeken is zonder
    de machine zelf vast te houden.
    HOE: elk bestand wordt gelezen, weggeschreven en gehasht; een bestand dat
    ontbreekt of niet te lezen is wordt gemeld en niet stil overgeslagen. Zijn er
    geen leesbare logboeken, dan is de uitkomst dat met de reden.
    """
    uitvoermap = Path(uitvoermap)
    paden = [Path(p) for p in (logboek_paden or ())]
    if not paden:
        return _uitkomst(2942, "geen_logboeken", ["geen logboekpaden opgegeven"],
                         "Er zijn geen logboeken opgegeven om te downloaden.")
    try:
        uitvoermap.mkdir(parents=True, exist_ok=True)
    except OSError as fout:
        return _uitkomst(2942, "niet_vast_te_stellen", [f"uitvoermap {uitvoermap}"],
                         f"De uitvoermap kon niet worden gemaakt: {fout}.")
    gedownload: list[dict] = []
    mislukt: list[dict] = []
    for pad in paden:
        if not pad.is_file():
            mislukt.append({"pad": pad.as_posix(), "reden": "bestand niet gevonden"})
            continue
        try:
            inhoud = pad.read_bytes()
            doel = uitvoermap / _veilige_naam(pad.name)
            doel.write_bytes(inhoud)
        except OSError as fout:
            mislukt.append({"pad": pad.as_posix(), "reden": f"niet te lezen of te schrijven: {fout}"})
            continue
        gedownload.append({"naam": pad.name, "pad": doel.as_posix(), "bytes": len(inhoud),
                           "sha256": hashlib.sha256(inhoud).hexdigest()})
    bewijs = [f"{len(gedownload)} van {len(paden)} logboek(en) gekopieerd naar {uitvoermap.as_posix()}"]
    if mislukt:
        bewijs.append(f"{len(mislukt)} logboek(en) mislukt")
    if not gedownload:
        return _uitkomst(2942, "niet_vast_te_stellen", bewijs,
                         "Geen enkel logboek was te lezen; " +
                         "; ".join(m["reden"] for m in mislukt) + ".",
                         logboeken=[], mislukt=mislukt,
                         uitvoermap=uitvoermap.as_posix(), moment=_nu(nu))
    return _uitkomst(2942, "gedownload", bewijs, "",
                     logboeken=gedownload, mislukt=mislukt,
                     uitvoermap=uitvoermap.as_posix(), moment=_nu(nu))


# ---------------------------------------------------------------------------
# 2943 — Foutcode opzoeken
# ---------------------------------------------------------------------------

def foutcode_opzoeken(code: str, *, tabel: dict | None = None) -> dict:
    """2943 — Zoek een foutcode op in de ingebouwde lijst met uitleg en oplossing.

    WAT: zoekt een code als ``IN-002`` op in :data:`FOUTCODES` en geeft de uitleg,
    de mogelijke oplossing en de herkomst terug.
    HOE: de code wordt eerst genormaliseerd (spaties weg, hoofdletters). Staat hij
    niet in de lijst, dan meldt de functie dat met de reden in plaats van iets te
    gokken. Er worden geen codes verzonnen die de software niet zelf uitgeeft.
    """
    tabel = FOUTCODES if tabel is None else tabel
    gezocht = re.sub(r"\s+", "", str(code or "")).upper()
    if not gezocht:
        return _uitkomst(2943, "onbekend", ["geen code opgegeven"],
                         "Er is geen foutcode opgegeven om op te zoeken.")
    treffer = tabel.get(gezocht)
    if not treffer:
        # Misschien staat de code in een andere schrijfwijze in de lijst.
        for sleutel, waarde in tabel.items():
            if re.sub(r"\s+", "", str(sleutel)).upper() == gezocht:
                treffer, gezocht = waarde, str(sleutel)
                break
    if not treffer:
        return _uitkomst(2943, "onbekend", [f"code: {gezocht}",
                                           f"{len(tabel)} code(s) in de lijst"],
                         f"De code '{gezocht}' staat niet in de ingebouwde lijst; "
                         "zie de lijst met bekende codes.",
                         code=gezocht, uitleg="", oplossing="")
    return _uitkomst(2943, "gevonden",
                     [f"code: {gezocht}", f"bron: {treffer.get('bron', 'register')}"],
                     "", code=gezocht, uitleg=str(treffer.get("uitleg", "")),
                     oplossing=str(treffer.get("oplossing", "")),
                     bron=str(treffer.get("bron", "")))


# ---------------------------------------------------------------------------
# 2944 — Externe hulp op afstand
# ---------------------------------------------------------------------------

def externe_hulp_op_afstand(*, bevestigd: bool, adres: str = "", duur_minuten: int = 30,
                            machine: str = "", nu: datetime | None = None) -> dict:
    """2944 — Stel een sessie op afstand met een ondersteuner samen en leg hem vast.

    WAT: maakt een sessieregeling met tijdstip, duur, machine en (indien bekend)
    het adres van de ondersteuner, en geeft een vervaltijd terug waarna de
    toestemming verloopt.
    HOE: de sessie wordt alleen samengesteld als er uitdrukkelijk toestemming is
    (``bevestigd``); zonder toestemming weigert de functie. Deze software opent de
    verbinding zelf niet — dat doet een apart hulpmiddel (zie
    :data:`NOG_NA_TE_GAAN`); de functie levert de regeling en de tijdsgrens.
    """
    if not bevestigd:
        return _uitkomst(2944, "geweigerd", ["geen toestemming gegeven"],
                         "Zonder uitdrukkelijke toestemming wordt er geen sessie op "
                         "afstand samengesteld.", sessie=None)
    minuten = max(1, int(_als_getal(duur_minuten) or 30))
    start = nu or datetime.now(timezone.utc)
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    verloopt = start.astimezone(timezone.utc) + timedelta(minutes=minuten)
    sessie = {"machine": _machine(machine), "adres": _schoon(adres), "duur_minuten": minuten,
              "gestart": _nu(start), "verloopt": _nu(verloopt), "soort": "hulp_op_afstand"}
    bewijs = [f"sessie voor {minuten} minuten op {sessie['machine']}",
              f"verloopt op {sessie['verloopt']}"]
    return _uitkomst(2944, "samengesteld", bewijs,
                     "De sessie is samengesteld en vastgelegd; het openen van de "
                     "verbinding gebeurt door een apart hulpmiddel.", sessie=sessie)


# ---------------------------------------------------------------------------
# 2945 — Scherm delen met support
# ---------------------------------------------------------------------------

def scherm_delen_met_support(*, bevestigd: bool, schermen=(), duur_minuten: int = 30,
                             machine: str = "", nu: datetime | None = None) -> dict:
    """2945 — Stel een schermdeelsessie met de support samen.

    WAT: legt vast welke schermen of vensters gedeeld worden, met de duur en het
    tijdstip, zodat beide partijen hetzelfde voor zich hebben.
    HOE: gedeeld wordt alleen na uitdrukkelijke toestemming en alleen de opgegeven
    schermen; zonder toestemming weigert de functie. Is er geen scherm opgegeven,
    dan wordt dat gemeld en wordt standaard het hoofdscherm genoemd. Het echte
    delen gebeurt met een apart hulpmiddel (zie :data:`NOG_NA_TE_GAAN`).
    """
    if not bevestigd:
        return _uitkomst(2945, "geweigerd", ["geen toestemming gegeven"],
                         "Zonder uitdrukkelijke toestemming wordt er geen scherm gedeeld.",
                         sessie=None)
    namen = [_schoon(s) for s in (schermen or ()) if _schoon(s)]
    standaard = False
    if not namen:
        namen = ["hoofdscherm"]
        standaard = True
    minuten = max(1, int(_als_getal(duur_minuten) or 30))
    start = nu or datetime.now(timezone.utc)
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    sessie = {"machine": _machine(machine), "schermen": namen, "duur_minuten": minuten,
              "gestart": _nu(start),
              "verloopt": _nu(start.astimezone(timezone.utc) + timedelta(minutes=minuten))}
    bewijs = [f"{len(namen)} scherm(en) gedeeld: {', '.join(namen)}",
              f"duur {minuten} minuten"]
    reden = ""
    if standaard:
        reden = "Er was geen scherm opgegeven; het hoofdscherm wordt gedeeld."
    return _uitkomst(2945, "samengesteld", bewijs, reden, sessie=sessie)


# ---------------------------------------------------------------------------
# 2946 — Automatische foutmelding
# ---------------------------------------------------------------------------

def _fout_tekst(fout) -> tuple[str, dict]:
    """Zet een fout (tekst of woordenboek) om naar een korte tekst plus de velden."""
    if isinstance(fout, dict):
        velden = {k: _schoon(v) for k, v in fout.items()}
        tekst = velden.get("boodschap") or velden.get("bericht") or velden.get("code") or "fout"
        return tekst, velden
    return _schoon(fout) or "onbekende fout", {"boodschap": _schoon(fout)}


def automatische_foutmelding(fout, *, melder=None, machine: str = "", context=None,
                             nu: datetime | None = None) -> dict:
    """2946 — Meld een fout automatisch aan de support, met de context erbij.

    WAT: stelt uit de fout en de context een bericht samen en stuurt het, als er
    een ``melder`` is meegegeven, meteen door naar :mod:`applicatie.notifications`.
    HOE: het bericht noemt de machine, het moment, de fout en de context. Zonder
    melder wordt alleen het bericht opgesteld en zegt de functie met de reden dat
    het verzenden elders gebeurt (zie :data:`NOG_NA_TE_GAAN`). Een melder die een
    fout maakt mag de inname niet laten vallen: de fout wordt als reden gemeld.
    """
    tekst, velden = _fout_tekst(fout)
    bericht = {"machine": _machine(machine), "moment": _nu(nu), "fout": tekst,
               "velden": velden, "context": dict(context or {})}
    koppen = f"Fout op {bericht['machine']}"
    if melder is None:
        return _uitkomst(2946, "melding_klaar",
                         [f"fout: {tekst}", f"machine: {bericht['machine']}"],
                         "Er is geen melder meegegeven; het verzenden gebeurt door de "
                         "meldmodule en niet hier.", bericht=bericht, verzonden=None)
    try:
        if hasattr(melder, "stuur"):
            uitkomst = melder.stuur(koppen, tekst)
        else:
            uitkomst = melder(koppen, tekst)
    except Exception as fout_obj:  # een melder mag de inname nooit laten vallen
        return _uitkomst(2946, "melding_klaar", [f"fout: {tekst}"],
                         f"De melder gaf een fout en er is niets verstuurd: {fout_obj}.",
                         bericht=bericht, verzonden=False)
    verzonden = bool((uitkomst or {}).get("verstuurd"))
    return _uitkomst(2946, "verzonden" if verzonden else "melding_klaar",
                     [f"fout: {tekst}", f"verzenden: {'gelukt' if verzonden else 'niet gelukt'}"],
                     "" if verzonden else (str((uitkomst or {}).get("fout") or
                                               "de melder gaf geen bevestiging")),
                     bericht=bericht, verzonden=verzonden, meld_uitkomst=uitkomst)


# ---------------------------------------------------------------------------
# 2947 — Crashrapport versturen
# ---------------------------------------------------------------------------

def crashrapport_versturen(uitvoermap: str | Path, *, fout=None, melder=None,
                           machine: str = "", versie: str = "", context=None,
                           nu: datetime | None = None) -> dict:
    """2947 — Leg een crashrapport vast na een onverwachte afsluiting en stuur het mee.

    WAT: schrijft een crashrapport als JSON-bestand naar ``uitvoermap`` met de
    machine, de softwareversie, het moment en de meegegeven foutgegevens
    (soort, bericht, spoor) en stuurt het, als er een melder is, naar de support.
    HOE: er wordt niets verzonnen: wat de aanroeper aanlevert wordt vastgelegd; is
    er geen foutgegeven, dan blijft dat veld leeg met de reden. Het opvangen van de
    crash zelf gebeurt in het draaiende programma (zie :data:`NOG_NA_TE_GAAN`).
    """
    uitvoermap = Path(uitvoermap)
    stempel = (nu or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    _, velden = _fout_tekst(fout) if fout is not None else ("", {})
    rapport = {"moment": _nu(nu), "machine": _machine(machine), "versie": _schoon(versie),
               "soort": velden.get("soort", ""), "bericht": velden.get("boodschap", ""),
               "spoor": velden.get("spoor", ""), "context": dict(context or {})}
    try:
        doel = _schrijf_json(uitvoermap / f"crashrapport-{stempel}.json", rapport)
    except OSError as fout_obj:
        return _uitkomst(2947, "niet_vast_te_stellen", [f"uitvoermap {uitvoermap.as_posix()}"],
                         f"Het crashrapport kon niet worden weggeschreven: {fout_obj}.",
                         rapport=rapport)
    bewijs = [f"crashrapport op {doel.as_posix()}"]
    reden = ""
    verzonden = None
    if fout is None:
        reden = "Er zijn geen foutgegevens meegegeven; het rapport bevat alleen tijd, " \
                "machine en versie."
    if melder is not None:
        try:
            uitkomst = melder.stuur("Crashrapport", json.dumps(rapport, ensure_ascii=False)) \
                if hasattr(melder, "stuur") else melder("Crashrapport", rapport)
            verzonden = bool((uitkomst or {}).get("verstuurd"))
            bewijs.append(f"verzenden: {'gelukt' if verzonden else 'niet gelukt'}")
        except Exception as fout_obj:
            verzonden = False
            reden = f"De melder gaf een fout; het rapport staat op schijf maar is niet " \
                    f"verstuurd: {fout_obj}."
    return _uitkomst(2947, "vastgelegd", bewijs, reden,
                     rapport_pad=doel.as_posix(), rapport=rapport, verzonden=verzonden)


# ---------------------------------------------------------------------------
# 2948 — Zelfdiagnose bij opstarten
# ---------------------------------------------------------------------------

def zelfdiagnose_bij_opstarten(*, schijf_paden=(), rechten_paden=(), netwerk: bool = True,
                               schijf_lezer: Callable = drive_health.lees_schijfstand,
                               netwerk_lezer: Callable = netwerkmodule.toets_netwerk,
                               nu: datetime | None = None) -> dict:
    """2948 — Controleer bij het opstarten of schijven, netwerk en rechten in orde zijn.

    WAT: loopt bij het opstarten de drie dingen na die een inname laten mislukken:
    de schijven (gezondheid en advies), het netwerk (kaarten en adres) en de
    rechten op de mappen die nodig zijn. Wat ontbreekt of zwak is wordt gemeld.
    HOE: de schijfcijfers komen uit :func:`opslag.drive_health.schijfcontrole`, het
    netwerk uit :func:`doorgifte.netwerk.toets_netwerk` en de rechten uit
    :func:`os.access`. Is er niets te meten, dan is de uitkomst dat met de reden.
    """
    onderdelen: list[dict] = []
    problemen: list[str] = []

    schijf_paden = [Path(p) for p in (schijf_paden or ())]
    if schijf_paden:
        rapport = drive_health.schijfcontrole(schijf_paden, lezer=schijf_lezer)
        for schijf in rapport.get("schijven", []):
            onderdelen.append({"deel": "schijf", "naam": schijf.get("pad"),
                               "advies": schijf.get("advies"), "reden": schijf.get("reden", "")})
        problemen += [w for w in rapport.get("warnings", []) if "niet te lezen" not in w.lower()]
    else:
        onderdelen.append({"deel": "schijf", "naam": "", "advies": "overgeslagen",
                           "reden": "geen schijfpaden opgegeven"})

    if netwerk:
        try:
            net = netwerk_lezer()
        except OSError as fout:
            net = {"controles": [], "fout": str(fout)}
        for controle in (net.get("controles", []) if isinstance(net, dict) else []):
            if not isinstance(controle, dict):
                continue
            onderdelen.append({"deel": "netwerk", "naam": controle.get("naam"),
                               "advies": controle.get("uitkomst"),
                               "reden": controle.get("detail", "")})
            if controle.get("uitkomst") == "niet te controleren":
                problemen.append(f"{controle.get('naam')}: {controle.get('detail')}")
    else:
        onderdelen.append({"deel": "netwerk", "naam": "", "advies": "overgeslagen",
                           "reden": "netwerkcontrole uitgeschakeld"})

    rechten_paden = [Path(p) for p in (rechten_paden or ())]
    for pad in rechten_paden:
        bestaat = pad.exists()
        leesbaar = os.access(pad, os.R_OK)
        schrijfbaar = os.access(pad, os.W_OK)
        onderdelen.append({"deel": "rechten", "naam": pad.as_posix(),
                           "advies": "in orde" if (bestaat and leesbaar) else "let op",
                           "reden": f"bestaat: {bestaat}, leesbaar: {leesbaar}, "
                                    f"beschrijfbaar: {schrijfbaar}"})
        if not bestaat or not leesbaar:
            problemen.append(f"Geen toegang tot {pad.as_posix()}")
    if not rechten_paden:
        onderdelen.append({"deel": "rechten", "naam": "", "advies": "overgeslagen",
                           "reden": "geen mappen opgegeven om te controleren"})

    meetbaar = [o for o in onderdelen if o["advies"] not in ("overgeslagen",)]
    if not meetbaar:
        return _uitkomst(2948, "niet_vast_te_stellen", ["niets om te controleren"],
                         "Er zijn geen schijven, netwerk of mappen opgegeven om te "
                         "controleren.", onderdelen=onderdelen, problemen=[],
                         moment=_nu(nu))
    status = "waarschuwing" if problemen else "goed"
    reden = (f"{len(problemen)} punt(en) vragen aandacht: " + "; ".join(problemen) + "."
             if problemen else "")
    return _uitkomst(2948, status,
                     [f"{len(meetbaar)} onderdeel/onderdelen gecontroleerd",
                      f"{len(problemen)} probleem/problemen"],
                     reden, onderdelen=onderdelen, problemen=problemen, moment=_nu(nu))


# ---------------------------------------------------------------------------
# 2949 — Netwerkdiagnose uitvoeren
# ---------------------------------------------------------------------------

def _tcp_bereikbaar(host: str, poort: int, timeout: float) -> tuple[bool, str]:
    """Test of een host op een poort antwoordt; geeft bereikbaarheid en de reden."""
    try:
        with socket.create_connection((host, int(poort)), timeout=timeout):
            return True, ""
    except (OSError, ValueError) as fout:
        return False, str(fout)


def netwerkdiagnose_uitvoeren(doelen, *, poort: int = STANDAARD_TESTPOORT,
                              verbinder: Callable | None = None,
                              timeout: float = 2.0) -> dict:
    """2949 — Test de verbinding naar de server en de cloud en toon waar het misgaat.

    WAT: opent naar elk doel een verbinding en meldt per doel of het lukte en zo
    niet waarom, zodat te zien is waar de inname op vastloopt.
    HOE: een doel is ``host`` of ``host:poort``; zonder poort wordt ``poort``
    gebruikt. Standaard wordt een TCP-verbinding geprobeerd
    (:func:`_tcp_bereikbaar`); in een proef kan een andere ``verbinder`` worden
    meegegeven. De werkelijke doorvoer wordt hier niet gemeten (zie
    :data:`NOG_NA_TE_GAAN`).
    """
    verbinder = verbinder or _tcp_bereikbaar
    doelen = list(doelen or ())
    if not doelen:
        return _uitkomst(2949, "niet_vast_te_stellen", ["geen doelen opgegeven"],
                         "Er zijn geen adressen opgegeven om te testen.", resultaten=[])
    resultaten: list[dict] = []
    onbereikbaar: list[str] = []
    for doel in doelen:
        tekst = _schoon(doel)
        if not tekst:
            continue
        gastheer, _, poorttekst = tekst.rpartition(":")
        if gastheer and poorttekst.isdigit():
            host, poort_nu = gastheer, int(poorttekst)
        else:
            host, poort_nu = tekst, int(poort)
        try:
            bereikbaar, reden = verbinder(host, poort_nu, timeout)
        except Exception as fout:  # een test mag de diagnose niet laten vallen
            bereikbaar, reden = False, str(fout)
        resultaten.append({"doel": tekst, "host": host, "poort": poort_nu,
                           "bereikbaar": bool(bereikbaar), "reden": reden})
        if not bereikbaar:
            onbereikbaar.append(tekst)
    if not resultaten:
        return _uitkomst(2949, "niet_vast_te_stellen", ["geen bruikbare doelen"],
                         "Er zijn geen bruikbare adressen opgegeven om te testen.",
                         resultaten=[])
    bewijs = [f"{len(resultaten) - len(onbereikbaar)} van {len(resultaten)} bereikbaar"]
    if onbereikbaar:
        return _uitkomst(2949, "waarschuwing", bewijs,
                         "Niet bereikbaar: " + ", ".join(onbereikbaar) + ".",
                         resultaten=resultaten, onbereikbaar=onbereikbaar)
    return _uitkomst(2949, "goed", bewijs, "",
                     resultaten=resultaten, onbereikbaar=[])


# ---------------------------------------------------------------------------
# 2950 — Schijfdiagnose starten
# ---------------------------------------------------------------------------

def schijfdiagnose_starten(paden, *, lezer: Callable = drive_health.lees_schijfstand) -> dict:
    """2950 — Lees de gezondheid van de schijven uit en toon of een schijf zwak wordt.

    WAT: leest per schijf de gezondheid, de temperatuur en de slijtage en geeft per
    schijf het vervangingsadvies, zodat een zwak wordende schijf bijtijds opvalt.
    HOE: de cijfers en het advies komen uit
    :func:`opslag.drive_health.schijfcontrole`, zodat dit dezelfde norm hanteert als
    de controle vóór de inname. Zijn er geen schijven of niets te lezen, dan is dat
    de uitkomst met de reden.
    """
    paden = [paden] if isinstance(paden, (str, Path)) else list(paden or [])
    if not paden:
        return _uitkomst(2950, "niet_vast_te_stellen", ["geen schijven opgegeven"],
                         "Er zijn geen schijven opgegeven om te controleren.", schijven=[])
    rapport = drive_health.schijfcontrole(paden, lezer=lezer)
    schijven = rapport.get("schijven", [])
    adviezen = [s.get("advies") for s in schijven]
    onbekend = adviezen.count("onbekend")
    waarschuwingen = rapport.get("warnings", [])
    zwak = [s.get("pad") for s in schijven if s.get("advies") in ("nu", "binnenkort")]
    if onbekend == len(schijven):
        status = "niet_vast_te_stellen"
    elif zwak:
        status = "waarschuwing"
    else:
        status = "goed"
    bewijs = [f"{len(schijven)} schijf/schijven gelezen",
              f"{len(zwak)} aan vervanging toe of binnenkort"]
    if waarschuwingen:
        bewijs.append(f"{len(waarschuwingen)} waarschuwing(en)")
    reden = waarschuwingen[0] if waarschuwingen else (
        "Een of meer schijven zijn niet te lezen." if status != "goed" else "")
    return _uitkomst(2950, status, bewijs, reden, schijven=schijven,
                     zwak=zwak, waarschuwingen=waarschuwingen,
                     gecontroleerd=rapport.get("checked_utc"))


# ---------------------------------------------------------------------------
# 2951 — Prestatieprofiel meten
# ---------------------------------------------------------------------------

def prestatieprofiel_meten(map_: str | Path, *, meting: Callable = snelheidsmeting,
                           grootte_bytes: int = 32 * 1024 * 1024,
                           verwachte_mbps: float | None = None) -> dict:
    """2951 — Meet hoe snel een kaart of schijf werkt en waar de doorvoer wordt beperkt.

    WAT: meet met een echt proefbestand de schrijf- en leessnelheid in MB/s en legt
    vast of de schijf een knelpunt is.
    HOE: de meting komt uit :func:`opslag.kwaliteit.snelheidsmeting` (die schrijft,
    wacht op de schijf en leest terug; het proefbestand wordt opgeruimd). Is er een
    ``verwachte_mbps`` meegegeven, dan wordt een trage meting als waarschuwing
    gemeld; zonder verwachting wordt alleen gemeten en geen oordeel gegeven. De
    map moet bestaan; anders wordt dat gemeld.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        return _uitkomst(2951, "niet_vast_te_stellen", [f"{map_.as_posix()} is geen map"],
                         "De schijf om te meten is er niet; er is niets gemeten.")
    try:
        uitkomst = meting(map_, grootte_bytes=int(grootte_bytes))
    except OSError as fout:
        return _uitkomst(2951, "niet_vast_te_stellen", [str(fout)],
                         "De prestatiemeting kon niet worden uitgevoerd.")
    schrijven = _als_getal(uitkomst.get("schrijven_mbps"))
    lezen = _als_getal(uitkomst.get("lezen_mbps"))
    bewijs = [f"schrijven {schrijven} MB/s", f"lezen {lezen} MB/s",
              f"{uitkomst.get('bytes')} bytes gemeten in {map_.as_posix()}"]
    if verwachte_mbps is None:
        return _uitkomst(2951, "gemeten", bewijs,
                         "Er is geen verwachte snelheid meegegeven; er wordt gemeten "
                         "zonder oordeel.", schrijven_mbps=schrijven, lezen_mbps=lezen,
                         verwachte_mbps=None, traag=None)
    traag = schrijven is not None and schrijven < float(verwachte_mbps)
    return _uitkomst(2951, "waarschuwing" if traag else "goed", bewijs,
                     ("De schrijfsnelheid blijft onder de verwachting; kijk de kaart, "
                      "de kabel of de lezer na." if traag else
                      "De schijf haalt de verwachte snelheid."),
                     schrijven_mbps=schrijven, lezen_mbps=lezen,
                     verwachte_mbps=float(verwachte_mbps), traag=traag)


# ---------------------------------------------------------------------------
# 2952 — Fout reproduceren
# ---------------------------------------------------------------------------

def fout_reproduceren(stappen, *, uitvoerder: Callable | None = None) -> dict:
    """2952 — Herhaal een eerdere handeling stap voor stap met dezelfde invoer.

    WAT: voert de opgeslagen stappen opnieuw uit en meldt bij welke stap het
    misgaat, zodat dezelfde fout terugkomt en te onderzoeken is.
    HOE: elke stap is een dict met ``naam`` en ``actie`` (een callable of een
    label). Standaard wordt de actie aangeroepen (:func:`_voer_uit`); in een proef
    kan een andere ``uitvoerder`` worden meegegeven. De reeks stopt bij de eerste
    stap die een fout opgooit en meldt de fout met de stap erbij.
    """
    uitvoerder = uitvoerder or _voer_uit
    stappen = list(stappen or ())
    if not stappen:
        return _uitkomst(2952, "niets_te_herhalen", ["geen stappen opgegeven"],
                         "Er zijn geen stappen opgegeven om te herhalen.", resultaten=[])
    resultaten: list[dict] = []
    gefaald = None
    for volgnummer, stap in enumerate(stappen, start=1):
        if not isinstance(stap, dict):
            resultaten.append({"stap": volgnummer, "naam": str(stap), "gelukt": False,
                               "fout": "geen stap in de vorm {naam, actie}"})
            gefaald = volgnummer
            break
        naam = _schoon(stap.get("naam") or f"stap {volgnummer}")
        actie = stap.get("actie")
        try:
            resultaat = uitvoerder(actie)
            resultaten.append({"stap": volgnummer, "naam": naam, "gelukt": True,
                               "resultaat": resultaat})
        except Exception as fout:  # de fout komt juist terug: dat is het doel
            resultaten.append({"stap": volgnummer, "naam": naam, "gelukt": False,
                               "fout": f"{type(fout).__name__}: {fout}"})
            gefaald = volgnummer
            break
    if gefaald is None:
        return _uitkomst(2952, "geen_fout", [f"{len(resultaten)} stap(pen) doorlopen"],
                         "De reeks liep zonder fout door; de fout kwam niet terug.",
                         resultaten=resultaten, gefaald_bij=None)
    mislukt = resultaten[-1]
    return _uitkomst(2952, "gereproduceerd",
                     [f"fout bij stap {gefaald}: {mislukt['naam']}",
                      f"{len(resultaten)} stap(pen) doorlopen"],
                     f"De fout kwam terug bij stap {gefaald} ({mislukt['naam']}): "
                     f"{mislukt.get('fout')}.",
                     resultaten=resultaten, gefaald_bij=gefaald)


def _voer_uit(actie):
    """Voer één stap uit: een callable wordt aangeroepen, een label komt zo terug."""
    if callable(actie):
        return actie()
    return actie


# ---------------------------------------------------------------------------
# 2953 — Interne statuspagina
# ---------------------------------------------------------------------------

def interne_statuspagina(*, status: dict | None = None, schijven=(), wachtrijen=None,
                         laatste_fouten=(), machine: str = "", nu: datetime | None = None) -> dict:
    """2953 — Toon op één pagina de actuele toestand van het systeem.

    WAT: bundelt het statusbericht van de koffer, de schijven, de wachtrijen en de
    laatste fouten tot één overzicht, als gestructureerde gegevens én als leesbare
    tekst.
    HOE: de status is het bericht van :mod:`applicatie.kofferstatus`; schijven zijn
    regels van :func:`applicatie.kofferstatus.schijven_van`; wachtrijen een
    woordenboek van naam naar aantal; laatste fouten een lijst teksten. Ontbrekende
    onderdelen blijven leeg en worden als zodanig genoemd.
    """
    status = status or {}
    schijven = list(schijven or ())
    wachtrijen = dict(wachtrijen or {})
    laatste_fouten = [_schoon(f) for f in (laatste_fouten or ()) if _schoon(f)]
    overzicht = {
        "machine": _machine(machine or str(status.get("machine") or "")),
        "moment": _nu(nu),
        "activiteit": _schoon(status.get("activiteit") or "onbekend"),
        "kaart": _schoon(status.get("kaart")),
        "productie": _schoon(status.get("productie")),
        "voortgang": dict(status.get("voortgang") or {}),
        "schijven": schijven,
        "wachtrijen": wachtrijen,
        "laatste_fouten": laatste_fouten,
    }
    regels = [f"{overzicht['machine']} — {overzicht['activiteit']}"]
    if overzicht["kaart"]:
        regels.append(f"kaart: {overzicht['kaart']}")
    if overzicht["productie"]:
        regels.append(f"productie: {overzicht['productie']}")
    if overzicht["voortgang"].get("percent") is not None:
        regels.append(f"voortgang: {overzicht['voortgang']['percent']} procent")
    for schijf in schijven:
        naam = schijf.get("naam") or schijf.get("pad") or "?"
        if schijf.get("meetbaar") is False:
            regels.append(f"schijf {naam}: {schijf.get('reden') or 'niet te meten'}")
        elif "vrij_procent" in schijf:
            regels.append(f"schijf {naam}: {schijf['vrij_procent']} procent vrij "
                          f"({schijf.get('oordeel', '?')})")
        else:
            regels.append(f"schijf {naam}")
    for naam, aantal in wachtrijen.items():
        regels.append(f"wachtrij {naam}: {aantal}")
    regels.append(f"laatste fouten: {len(laatste_fouten)}")
    return _uitkomst(2953, "getoond",
                     [f"machine: {overzicht['machine']}",
                      f"{len(schijven)} schijf/schijven",
                      f"{len(wachtrijen)} wachtrij(en)",
                      f"{len(laatste_fouten)} laatste fout(en)"],
                     "", overzicht=overzicht, tekst="\n".join(regels))


# ---------------------------------------------------------------------------
# 2954 — Onderhoudsmodus inschakelen
# ---------------------------------------------------------------------------

def onderhoudsmodus_inschakelen(pad: str | Path, *, actief: bool = True, reden: str = "",
                                machine: str = "", nu: datetime | None = None) -> dict:
    """2954 — Zet de software in onderhoudsmodus zodat er veilig gewerkt kan worden.

    WAT: schrijft een vlag met tijdstip, machine en reden weg, zodat de software
    weet dat er geen nieuwe inname gestart mag worden zolang de modus aanstaat.
    HOE: de vlag is een klein JSON-bestand op het opgegeven pad; wordt ``actief``
    onwaar doorgegeven, dan wordt de modus juist uitgezet. Een reden wordt aanbevolen
    maar niet verplicht; zonder reden wordt daar niet over geklaagd bij het uitzetten.
    """
    gegevens = {"actief": bool(actief), "moment": _nu(nu), "machine": _machine(machine),
                "reden": _schoon(reden)}
    try:
        _schrijf_json(pad, gegevens)
    except OSError as fout:
        return _uitkomst(2954, "niet_vast_te_stellen", [f"pad {Path(pad).as_posix()}"],
                         f"De onderhoudsmodus kon niet worden vastgelegd: {fout}.")
    toestand = "ingeschakeld" if actief else "uitgeschakeld"
    bewijs = [f"onderhoudsmodus {toestand}", f"pad: {Path(pad).as_posix()}"]
    if reden:
        bewijs.append(f"reden: {gegevens['reden']}")
    return _uitkomst(2954, toestand, bewijs, "",
                     pad=Path(pad).as_posix(), gegevens=gegevens)


def in_onderhoudsmodus(pad: str | Path) -> dict:
    """Lees of de onderhoudsmodus aanstaat; ontbreekt de vlag, dan staat hij uit.

    Geeft ``actief`` terug met de gegevens erbij; is er geen of een onleesbare
    vlag, dan is ``actief`` onwaar en staat de reden erbij.
    """
    gegevens = _lees_json(pad, None)
    if not isinstance(gegevens, dict):
        return {"actief": False, "gevonden": False, "gegevens": {},
                "reden": "geen leesbare onderhoudsvlag gevonden"}
    return {"actief": bool(gegevens.get("actief")), "gevonden": True,
            "gegevens": gegevens, "reden": ""}


# ---------------------------------------------------------------------------
# 2955 — Veilige modus starten
# ---------------------------------------------------------------------------

#: De uitbreidingen die in veilige modus niet worden geladen.
UITBREIDINGEN = ("cloud_synchronisatie", "meldingen", "automatische_upload",
                 "statusdienst", "automatische_foutmelding")


def veilige_modus_starten(*, instellingen=None, uitbreidingen=()):
    """2955 — Start met alleen de basisvoorzieningen om te zien of een instelling of uitbreiding de oorzaak is.

    WAT: bepaalt een profiel waarin alleen de basis (kaart lezen, kopiëren,
    controle) aanstaat en de extra voorzieningen uit zijn, met een korte toelichting
    per keuze.
    HOE: uit de aangeleverde instellingen wordt per gekende uitbreiding gekeken of
    die aanstond; in veilige modus gaan ze uit. De opgegeven ``uitbreidingen``
    worden meegenomen naast de standaardlijst :data:`UITBREIDINGEN`. Er wordt niets
    gewijzigd op schijf: dit is het profiel waarmee gestart kan worden.
    """
    instellingen = dict(instellingen or {})
    namen = sorted(set(UITBREIDINGEN) | {_schoon(u) for u in (uitbreidingen or ()) if _schoon(u)})
    uitgeschakeld = [{"naam": naam, "stond_aan": bool(instellingen.get(naam)),
                      "reden": "extra voorziening uit in veilige modus"} for naam in namen]
    aan_zijnde = [naam for naam in namen if instellingen.get(naam)]
    bewijs = [f"basis aan, {len(namen)} uitbreiding(en) uit"]
    if aan_zijnde:
        bewijs.append("stonden aan: " + ", ".join(aan_zijnde))
    reden = ("Deze voorzieningen stonden aan en zijn de kandidaten als veilige modus het "
             "probleem wegneemt: " + ", ".join(aan_zijnde) + ".") if aan_zijnde else ""
    return _uitkomst(2955, "veilig_profiel", bewijs, reden,
                     basis_aan=True, uitbreidingen_uit=uitgeschakeld,
                     verdachte_uitbreidingen=aan_zijnde)


# ---------------------------------------------------------------------------
# 2956 — Technische samenvatting sturen
# ---------------------------------------------------------------------------

def technische_samenvatting_sturen(fout, *, context=None, melder=None, machine: str = "",
                                   versie: str = "", nu: datetime | None = None) -> dict:
    """2956 — Stel een korte, technische samenvatting van een probleem op.

    WAT: maakt één korte tekst met machine, versie, moment, de fout en de
    belangrijkste context, zodat een supportverzoek niet zonder gegevens blijft.
    HOE: de fout mag tekst of een woordenboek zijn; de samenvatting wordt opgesteld
    en, is er een ``melder`` meegegeven, meteen doorgegeven aan
    :mod:`applicatie.notifications`. Het afleveren zelf gebeurt elders (zie
    :data:`NOG_NA_TE_GAAN`).
    """
    tekst, velden = _fout_tekst(fout)
    regels = [f"Technische samenvatting — {_machine(machine)}",
              f"moment: {_nu(nu)}", f"versie: {_schoon(versie) or 'onbekend'}",
              f"fout: {tekst}"]
    for sleutel, waarde in (context or {}).items():
        regels.append(f"{_schoon(sleutel)}: {_schoon(waarde)}")
    samenvatting = "\n".join(regels)
    verzonden = None
    reden = "De samenvatting is opgesteld; het verzenden gebeurt door de meldmodule."
    if melder is not None:
        try:
            uitkomst = melder.stuur("Technische samenvatting", samenvatting) \
                if hasattr(melder, "stuur") else melder("Technische samenvatting", samenvatting)
            verzonden = bool((uitkomst or {}).get("verstuurd"))
            reden = ""
        except Exception as fout_obj:
            verzonden = False
            reden = f"De melder gaf een fout; de samenvatting is niet verstuurd: {fout_obj}."
    return _uitkomst(2956, "opgesteld", [f"fout: {tekst}", f"regels: {len(regels)}"],
                     reden, samenvatting=samenvatting, verzonden=verzonden)


# ---------------------------------------------------------------------------
# 2957 — Supportticket aanmaken
# ---------------------------------------------------------------------------

def supportticket_aanmaken(omschrijving: str, *, ticket_pad: str | Path,
                           diagnosepakket_pad: str | Path | None = None,
                           prioriteit: str = "normaal", machine: str = "",
                           nu: datetime | None = None) -> dict:
    """2957 — Maak een supportticket aan met het diagnosepakket eraan gekoppeld.

    WAT: legt één ticket vast met een nummer, de omschrijving, de prioriteit, de
    machine en de verwijzing naar het diagnosepakket.
    HOE: het ticket wordt als JSON-regel aan het ticketbestand toegevoegd; het
    nummer is het aantal bestaande tickets plus één. Zonder omschrijving weigert de
    functie: een ticket zonder omschrijving is geen ticket.
    """
    omschrijving = _schoon(omschrijving)
    if not omschrijving:
        return _uitkomst(2957, "geweigerd", ["geen omschrijving opgegeven"],
                         "Zonder omschrijving is er niets om een ticket voor aan te maken.",
                         ticket=None)
    bestaand = _lees_regels(ticket_pad)
    nummer = len(bestaand) + 1
    ticket = {"nummer": nummer, "omschrijving": omschrijving,
              "prioriteit": _schoon(prioriteit) or "normaal", "machine": _machine(machine),
              "moment": _nu(nu),
              "diagnosepakket": Path(diagnosepakket_pad).as_posix() if diagnosepakket_pad else "",
              "status": "open"}
    try:
        _bijschrijven(ticket_pad, ticket)
    except OSError as fout:
        return _uitkomst(2957, "niet_vast_te_stellen", [f"ticketpad {Path(ticket_pad).as_posix()}"],
                         f"Het ticket kon niet worden vastgelegd: {fout}.", ticket=ticket)
    bewijs = [f"ticket {nummer} aangemaakt", f"prioriteit: {ticket['prioriteit']}"]
    if ticket["diagnosepakket"]:
        bewijs.append(f"diagnosepakket: {ticket['diagnosepakket']}")
    return _uitkomst(2957, "aangemaakt", bewijs, "", ticket=ticket, ticket_nummer=nummer,
                     ticket_pad=Path(ticket_pad).as_posix(), aantal=nummer)


# ---------------------------------------------------------------------------
# 2958 — Terugkerende fout herkennen
# ---------------------------------------------------------------------------

def _fout_sleutel(fout) -> str:
    """De herkenningssleutel van een fout: de code, of anders het eerste woord van het bericht."""
    if isinstance(fout, dict):
        code = _schoon(fout.get("code"))
        if code:
            return code.upper()
        return _schoon(fout.get("boodschap") or fout.get("bericht")).lower()[:40]
    return _schoon(fout).lower()[:40]


def terugkerende_fout_herkennen(fout, *, geschiedenis=None, ticket_pad: str | Path | None = None,
                                oplossing: str = "") -> dict:
    """2958 — Herken een fout die al eerder is gemeld en toon wat er toen aan de hand was.

    WAT: vergelijkt de fout met eerdere meldingen en geeft de treffers terug met de
    eerdere omschrijving, het moment en of de oplossing nog geldt.
    HOE: de sleutel is de foutcode, of anders het begin van het bericht. Eerdere
    meldingen komen uit ``geschiedenis`` (een lijst) of worden uit ``ticket_pad``
    gelezen. Wordt een ``oplossing`` meegegeven, dan wordt die bij elke treffer
    vermeld als de oplossing die nu geldt. Zonder eerdere melding is de fout nieuw.
    """
    sleutel = _fout_sleutel(fout)
    if not sleutel:
        return _uitkomst(2958, "niet_vast_te_stellen", ["geen fout opgegeven"],
                         "Er is geen fout opgegeven om te herkennen.", treffers=[])
    bron = list(geschiedenis) if geschiedenis is not None else _lees_regels(ticket_pad or "")
    treffers: list[dict] = []
    for regel in bron:
        if not isinstance(regel, dict):
            continue
        tekst = _schoon(regel.get("code") or regel.get("omschrijving") or
                        regel.get("boodschap")).lower()
        if sleutel.lower() in tekst:
            treffers.append({"nummer": regel.get("nummer"), "moment": regel.get("moment", ""),
                             "omschrijving": regel.get("omschrijving") or regel.get("boodschap", ""),
                             "eerdere_oplossing": regel.get("oplossing", "")})
    if not treffers:
        return _uitkomst(2958, "nieuw", [f"sleutel: {sleutel}",
                                        f"{len(bron)} eerdere melding(en) bekeken"],
                         "Deze fout is niet eerder gemeld.", treffers=[],
                         oplossing_geldt=None)
    for treffer in treffers:
        treffer["oplossing_geldt"] = _schoon(oplossing) or treffer["eerdere_oplossing"]
    return _uitkomst(2958, "eerder_gemeld",
                     [f"{len(treffers)} eerdere melding(en) van '{sleutel}'",
                      "oplossing nog geldig" if (oplossing or treffers[0]["eerdere_oplossing"])
                      else "oplossing onbekend"],
                     f"Deze fout werd al eerder gemeld ({len(treffers)} keer).",
                     treffers=treffers,
                     oplossing_geldt=_schoon(oplossing) or treffers[0]["eerdere_oplossing"])


# ---------------------------------------------------------------------------
# 2959 — Verbinding testen met de server
# ---------------------------------------------------------------------------

def _doel_bereikbaar(doel: dict, *, opener, timeout: float) -> tuple[bool, str]:
    """Test één doel: een url via HTTP, een pad via het bestandssysteem, anders TCP."""
    soort = _schoon(doel.get("soort")).lower()
    adres = _schoon(doel.get("adres") or doel.get("pad") or doel.get("url"))
    if soort == "url" or adres.startswith(("http://", "https://")):
        try:
            with opener(adres, timeout=timeout) as antwoord:
                code = getattr(antwoord, "status", 200)
            return 200 <= int(code) < 400, f"antwoord met {code}"
        except Exception as fout:  # noqa: BLE001 — elke fout is een uitkomst
            return False, str(fout)
    if soort == "pad" or ("://" not in adres and Path(adres).is_dir()):
        pad = Path(adres)
        if pad.is_dir():
            try:
                volgende = next(pad.iterdir(), None)
                return True, f"map leesbaar ({'leeg' if volgende is None else 'gevuld'})"
            except OSError as fout:
                return False, str(fout)
        return False, "map niet gevonden"
    gastheer, _, poorttekst = adres.rpartition(":")
    if gastheer and poorttekst.isdigit():
        host, poort = gastheer, int(poorttekst)
    else:
        host, poort = adres, STANDAARD_TESTPOORT
    return _tcp_bereikbaar(host, poort, timeout)


def verbinding_testen_met_de_server(doelen, *, opener=None, timeout: float = 3.0) -> dict:
    """2959 — Test of de server, de cloud en de gedeelde mappen bereikbaar zijn.

    WAT: test op verzoek elk doel en meldt het resultaat in begrijpelijke taal, met
    per doel of het lukte en zo niet waarom.
    HOE: een doel is een dict met ``naam`` en ``adres`` plus optioneel ``soort``
    (``url``, ``pad`` of leeg). Een url wordt opgevraagd, een map op het
    bestandssysteem gelezen en een kaal adres als TCP-verbinding getest. De
    verbindingstest meet bereikbaarheid, niet de doorvoer (zie
    :data:`NOG_NA_TE_GAAN`).
    """
    opener = opener or __import__("urllib.request", fromlist=["urlopen"]).urlopen
    doelen = list(doelen or ())
    if not doelen:
        return _uitkomst(2959, "niet_vast_te_stellen", ["geen doelen opgegeven"],
                         "Er zijn geen doelen opgegeven om te testen.", resultaten=[])
    resultaten: list[dict] = []
    onbereikbaar: list[str] = []
    for doel in doelen:
        if not isinstance(doel, dict):
            doel = {"naam": str(doel), "adres": str(doel)}
        naam = _schoon(doel.get("naam")) or _schoon(doel.get("adres")) or "doel"
        try:
            bereikbaar, reden = _doel_bereikbaar(doel, opener=opener, timeout=timeout)
        except Exception as fout:  # noqa: BLE001 — een test mag de diagnose niet laten vallen
            bereikbaar, reden = False, str(fout)
        resultaten.append({"naam": naam, "bereikbaar": bool(bereikbaar), "reden": reden,
                           "tekst": (f"{naam} is bereikbaar ({reden})" if bereikbaar else
                                     f"{naam} is niet bereikbaar: {reden}")})
        if not bereikbaar:
            onbereikbaar.append(naam)
    bewijs = [f"{len(resultaten) - len(onbereikbaar)} van {len(resultaten)} doel(en) bereikbaar"]
    if onbereikbaar:
        return _uitkomst(2959, "waarschuwing", bewijs,
                         "Niet bereikbaar: " + ", ".join(onbereikbaar) + ".",
                         resultaten=resultaten, onbereikbaar=onbereikbaar)
    return _uitkomst(2959, "goed", bewijs, "",
                     resultaten=resultaten, onbereikbaar=[])


# ---------------------------------------------------------------------------
# 2960 — Op afstand meekijken
# ---------------------------------------------------------------------------

def op_afstand_meekijken(*, bevestigd: bool, adres: str = "", duur_minuten: int = 30,
                         logboek_paden=(), machine: str = "", nu: datetime | None = None) -> dict:
    """2960 — Laat een beheerder op afstand het scherm en de logboeken volgen.

    WAT: stelt een meekijksessie samen met de logboeken die gevolgd mogen worden, de
    duur en de machine, zodat een beheerder een live probleem kan volgen zonder zelf
    in te grijpen. De sessie is alleen-lezen.
    HOE: er wordt alleen een sessie samengesteld na uitdrukkelijke toestemming; de
    meegegeven logboeken worden gecontroleerd en opgenomen. Deze software opent de
    verbinding zelf niet — dat doet een apart hulpmiddel (zie
    :data:`NOG_NA_TE_GAAN`).
    """
    if not bevestigd:
        return _uitkomst(2960, "geweigerd", ["geen toestemming gegeven"],
                         "Zonder uitdrukkelijke toestemming wordt er geen meekijksessie "
                         "samengesteld.", sessie=None)
    paden = [Path(p) for p in (logboek_paden or ())]
    bruikbaar = [p.as_posix() for p in paden if p.is_file()]
    ontbreekt = [p.as_posix() for p in paden if not p.is_file()]
    minuten = max(1, int(_als_getal(duur_minuten) or 30))
    start = nu or datetime.now(timezone.utc)
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    sessie = {"machine": _machine(machine), "adres": _schoon(adres),
              "alleen_lezen": True, "duur_minuten": minuten,
              "logboeken": bruikbaar, "gestart": _nu(start),
              "verloopt": _nu(start.astimezone(timezone.utc) + timedelta(minutes=minuten))}
    bewijs = [f"meekijken op {sessie['machine']} voor {minuten} minuten (alleen lezen)",
              f"{len(bruikbaar)} logboek(en) te volgen"]
    reden = ("Deze logboeken ontbreken en kunnen niet worden gevolgd: " +
             ", ".join(ontbreekt) + ".") if ontbreekt else ""
    return _uitkomst(2960, "samengesteld", bewijs, reden, sessie=sessie,
                     ontbreekt=ontbreekt)


# ---------------------------------------------------------------------------
# De optietabel en de beschrijving
# ---------------------------------------------------------------------------

#: De twintig opties van groep ET, met per optie het nummer, de titel en de functie
#: die het echte werk doet. ``nummer`` is het nummer in het 3000-boek (2941-2960).
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2941, "Diagnosepakket maken", "diagnosepakket_maken"),
    (2942, "Logboeken downloaden", "logboeken_downloaden"),
    (2943, "Foutcode opzoeken", "foutcode_opzoeken"),
    (2944, "Externe hulp op afstand", "externe_hulp_op_afstand"),
    (2945, "Scherm delen met support", "scherm_delen_met_support"),
    (2946, "Automatische foutmelding", "automatische_foutmelding"),
    (2947, "Crashrapport versturen", "crashrapport_versturen"),
    (2948, "Zelfdiagnose bij opstarten", "zelfdiagnose_bij_opstarten"),
    (2949, "Netwerkdiagnose uitvoeren", "netwerkdiagnose_uitvoeren"),
    (2950, "Schijfdiagnose starten", "schijfdiagnose_starten"),
    (2951, "Prestatieprofiel meten", "prestatieprofiel_meten"),
    (2952, "Fout reproduceren", "fout_reproduceren"),
    (2953, "Interne statuspagina", "interne_statuspagina"),
    (2954, "Onderhoudsmodus inschakelen", "onderhoudsmodus_inschakelen"),
    (2955, "Veilige modus starten", "veilige_modus_starten"),
    (2956, "Technische samenvatting sturen", "technische_samenvatting_sturen"),
    (2957, "Supportticket aanmaken", "supportticket_aanmaken"),
    (2958, "Terugkerende fout herkennen", "terugkerende_fout_herkennen"),
    (2959, "Verbinding testen met de server", "verbinding_testen_met_de_server"),
    (2960, "Op afstand meekijken", "op_afstand_meekijken"),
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
    regels = ["Diagnose en support (3000-boek ET, 2941-2960)", ""]
    for nummer, titel, functienaam in OPTIES:
        regels.append(f"{nummer:>4}  {titel:<34} {functienaam}")
    regels += ["", "Wat de software niet zelf kan vaststellen of doen:"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)


__all__ = [
    "FOUTCODES", "NOG_NA_TE_GAAN", "OPTIES", "UITBREIDINGEN",
    "diagnosepakket_maken", "logboeken_downloaden", "foutcode_opzoeken",
    "externe_hulp_op_afstand", "scherm_delen_met_support", "automatische_foutmelding",
    "crashrapport_versturen", "zelfdiagnose_bij_opstarten", "netwerkdiagnose_uitvoeren",
    "schijfdiagnose_starten", "prestatieprofiel_meten", "fout_reproduceren",
    "interne_statuspagina", "onderhoudsmodus_inschakelen", "in_onderhoudsmodus",
    "veilige_modus_starten", "technische_samenvatting_sturen", "supportticket_aanmaken",
    "terugkerende_fout_herkennen", "verbinding_testen_met_de_server", "op_afstand_meekijken",
    "tabel", "beschrijf",
]
