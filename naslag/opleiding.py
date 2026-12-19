"""Opleiding en documentatie: groep T van het 500-boek (opties 381-400).

Deze module gaat over de uitleg die de software *zelf* levert: het materiaal waarmee
een nieuwe medewerker zonder begeleiding aan de slag kan. Twintig opties, en geen
ervan is een lap tekst in een tabel. Elke optie stelt iets samen of zoekt iets op uit
wat er werkelijk in het programma staat:

* **Uitleg die uit het programma komt** (381, 384, 397): de gebruikershandleiding is
  opgebouwd uit de echte schermen van het dashboard (``accounts.WERKRUIMTE_LABELS``),
  het spiekbriefje uit de werkelijke opties van de opdrachtregel (gelezen uit
  ``werdens_media_ingest.py``) en de rollenuitleg uit de rechten die het dashboard
  werkelijk toekent (``accounts.ROLES``).
* **Stappen die iets uitrekenen** (382, 386, 387, 392-394, 400): de quickstart, de
  training op locatie, de online cursus en de handleidingen zijn opeenvolgende stappen;
  de training en de video-instructie rekenen de tijdlijn echt uit.
* **Tekst die zich aan een maat houdt** (385): de sticker breekt de tekst af op een
  vaste maximale regelbreedte.
* **Opzoeken met een bron** (390, 391): een trefwoord of foutcode levert het antwoord
  uit een tabel waarin elke regel zijn bron noemt.
* **Bijhouden wat openstaat** (395, 396): de draaidag- en storingslijsten zijn
  afvinklijsten die zelf bijhouden wat er nog moet.
* **Echt materiaal maken** (388, 389): de oefenomgeving bouwt een nagemaakte kaart,
  de testset schrijft bestanden met een bekende inhoud en controlesom.
* **Uit het bestand gelezen** (399): de release notes komen uit ``CHANGELOG.md``.

De oefenomgeving (388) en de testset (389) schrijven alleen in de map die je zelf
aanwijst; ze raken geen bestaande media aan.
"""
from __future__ import annotations

import ast
import hashlib
import re
from datetime import datetime, timedelta
from pathlib import Path

from applicatie import accounts
#: De map waarin deze module staat; de hulpbestanden (CHANGELOG, de opdrachtregel)
#: worden hiernaast gezocht.
REPO = Path(__file__).resolve().parents[1]  # de wortel van het project, niet de map

#: De twintig opties van groep T, in nummervolgorde. De titel is de titel uit het
#: optieboek; de naam is de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (381, "Gebruikershandleiding", "gebruikershandleiding"),
    (382, "Quickstart", "quickstart"),
    (383, "Video-instructie", "video_instructie"),
    (384, "Spiekbriefje", "spiekbriefje"),
    (385, "Sticker op de machine", "stickertekst"),
    (386, "Training op locatie", "training_op_locatie"),
    (387, "Online cursus", "online_cursus"),
    (388, "Oefenomgeving", "oefenomgeving"),
    (389, "Testset", "testset"),
    (390, "Veelgestelde vragen", "zoekantwoord"),
    (391, "Foutcode-uitleg", "foutcode"),
    (392, "Onderhoudshandleiding", "onderhoudshandleiding"),
    (393, "Installatiehandleiding", "installatiehandleiding"),
    (394, "Netwerkhandleiding", "netwerkhandleiding"),
    (395, "Checklist voor draaidagen", "draaidag_checklist"),
    (396, "Checklist voor storingen", "storing_checklist"),
    (397, "Rollen-uitleg", "rollen_uitleg"),
    (398, "Overdrachtsdocument", "overdrachtsdocument"),
    (399, "Release notes", "releasenotes"),
    (400, "Demonstratie voor klanten", "demonstratie"),
)


class OpleidingError(ValueError):
    """Een opzoeking of handeling die niet kan, met de reden erbij."""


# --------------------------------------------------------------------------
# 381-383: de eerste kennismaking
# --------------------------------------------------------------------------

def gebruikershandleiding() -> dict:
    """381 — De handleiding opgebouwd uit de echte schermen van het dashboard.

    De hoofdstukken komen uit ``accounts.WERKRUIMTE_LABELS``: precies de schermen
    die het programma heeft, in de volgorde waarin de navigatie ze toont. Verzint
    het dashboard een scherm dat hier niet staat, dan ontbreekt het in de
    handleiding — daarom leest de functie het uit de bron in plaats van een eigen
    lijst ernaast te houden.
    """
    uitleg_per_scherm = {
        "overview": "Hier zie je in één oogopslag wat er loopt: de laatste innames, "
                    "het weekoverzicht en de staat van de bestemmingsschijven.",
        "ingest": "Hier neem je een kaart in: bron kiezen, twee bestemmingen kiezen en "
                  "het kopiëren met terugleescontrole starten.",
        "verify": "Hier controleer je een bestaande kopie tegen het manifest: ontbrekende, "
                  "gewijzigde en niet-geregistreerde bestanden komen naar boven.",
        "onedrive": "Hier staat de uploadwachtrij naar OneDrive: wat klaarstaat, wat mislukte "
                    "en wat opnieuw geprobeerd moet worden.",
        "documents": "Hier zaten de documenten, de optieboeken en het afleverbewijs bij elkaar. "
                     "De documenten zijn op verzoek van de eigenaar uit de software gehaald.",
        "settings": "Hier stel je per machine in: de OneDrive-map, de bestandsfilters, het "
                    "doorvoerplafond en de meldingen.",
        "users": "Hier beheer je als beheerder de gebruikers, hun rol, hun functietitel en hun "
                 "werkruimtes.",
        "audit": "Hier lees je het verzegelde logboek terug: wie deed wat, en of de ketting van "
                 "zegels nog klopt.",
    }
    hoofdstukken = []
    for nummer, (scherm, label) in enumerate(accounts.WERKRUIMTE_LABELS.items(), start=1):
        hoofdstukken.append({
            "nummer": nummer,
            "scherm": scherm,
            "titel": label,
            "uitleg": uitleg_per_scherm.get(scherm, "Scherm van het dashboard."),
        })
    regels = ["Gebruikershandleiding — Werdens Media Media Ingest", ""]
    for hoofdstuk in hoofdstukken:
        regels.append(f"{hoofdstuk['nummer']}. {hoofdstuk['titel']}")
        regels.append(f"   {hoofdstuk['uitleg']}")
    return {"hoofdstukken": hoofdstukken, "aantal": len(hoofdstukken), "tekst": "\n".join(regels)}


def quickstart() -> dict:
    """382 — Van een volle kaart naar een gecontroleerde kopie, in vaste stappen.

    Elke stap noemt het echte gereedschap: het dashboard of een optie van de
    opdrachtregel die in ``werdens_media_ingest.py`` bestaat.
    """
    stappen = [
        {"stap": 1, "doe": "Steek de kaart in de lezer en kijk of hij gemount is.",
         "gereedschap": "dashboard → Overzicht"},
        {"stap": 2, "doe": "Controleer de bestemmingsschijven voordat je begint.",
         "gereedschap": "--schijfcontrole"},
        {"stap": 3, "doe": "Kijk of de kaart nog past en hoeveel ruimte er per bestemming is.",
         "gereedschap": "--ruimte"},
        {"stap": 4, "doe": "Start de ingest naar twee onafhankelijke bestemmingen.",
         "gereedschap": "--bron <kaart> --doel <SSD1> <SSD2>"},
        {"stap": 5, "doe": "Geef de kaart en de productie een naam, zodat het manifest klopt.",
         "gereedschap": "--kaart CAM-A-001 --productie \"Draaidag 1\""},
        {"stap": 6, "doe": "Laat het afleverbewijs (PDF) en de hashlijst (CSV) meeschrijven.",
         "gereedschap": "--bewijs <map> --ontvanger \"Naam\""},
        {"stap": 7, "doe": "Controleer de kopie tegen het manifest voordat je de kaart leegmaakt.",
         "gereedschap": "--controleer <manifest>"},
    ]
    return {"stappen": stappen, "aantal": len(stappen),
            "tekst": "Quickstart: in zeven stappen van kaart naar gecontroleerde kopie."}


def video_instructie() -> dict:
    """383 — Een opnamescenario voor de instructievideo, met een uitgerekende tijdlijn.

    De scènes volgen dezelfde weg als de quickstart. De functie telt de duur van de
    scènes op, zodat een opname niet halverwege afgebroken hoeft te worden.
    """
    scènes = [
        {"scène": 1, "beeld": "De lezer met een kaart erin", "seconden": 15},
        {"scène": 2, "beeld": "Het overzicht met de schijfcontrole", "seconden": 25},
        {"scène": 3, "beeld": "Het innamescherm: bron en twee bestemmingen", "seconden": 40},
        {"scène": 4, "beeld": "De voortgangsbalk met de tellers", "seconden": 20},
        {"scène": 5, "beeld": "De controle tegen het manifest", "seconden": 30},
        {"scène": 6, "beeld": "Het afleverbewijs met de ondertekening", "seconden": 20},
    ]
    totaal = sum(scène["seconden"] for scène in scènes)
    minuten, seconden = divmod(totaal, 60)
    return {"scènes": scènes, "totaal_seconden": totaal,
            "duur": f"{minuten} min {seconden} sec",
            "tekst": f"De instructievideo duurt bij deze scènes {minuten} min {seconden} sec."}


# --------------------------------------------------------------------------
# 384-385: spiekbriefje en sticker
# --------------------------------------------------------------------------

def _lees_opties(pad: Path | None = None) -> list[dict]:
    """Lees de echte opties van de opdrachtregel uit ``werdens_media_ingest.py``.

    De opties worden uit de bron gehaald in plaats van overgetypt: een spiekbriefje
    dat niet meeloopt met het programma is erger dan geen spiekbriefje.
    """
    pad = pad or (REPO / "werdens_media_ingest.py")
    if not pad.is_file():
        raise OpleidingError(f"De opdrachtregel is niet te lezen: {pad} bestaat niet.")
    boom = ast.parse(pad.read_text(encoding="utf-8"))
    opties: list[dict] = []
    for knoop in ast.walk(boom):
        if not (isinstance(knoop, ast.Call) and isinstance(knoop.func, ast.Attribute)
                and knoop.func.attr == "add_argument" and knoop.args):
            continue
        eerste = knoop.args[0]
        if not isinstance(eerste, ast.Constant) or not isinstance(eerste.value, str):
            continue
        vlag = eerste.value
        if not vlag.startswith("--"):
            continue
        tekst = ""
        for trefwoord in knoop.keywords:
            if trefwoord.arg == "help" and isinstance(trefwoord.value, ast.Constant):
                tekst = trefwoord.value.value or ""
        opties.append({"vlag": vlag, "help": tekst})
    return opties


def spiekbriefje(*, alleen: str | None = None) -> dict:
    """384 — Een spiekbriefje dat uit de echte opties van het programma wordt opgebouwd.

    Met ``alleen`` filter je op een stuk van de naam (bijvoorbeeld ``schijf``), zodat
    er voor één taak een klein briefje uitkomt in plaats van de hele lijst.
    """
    opties = _lees_opties()
    if alleen:
        opties = [optie for optie in opties if alleen in optie["vlag"]]
    regels = ["Spiekbriefje — Werdens Media Media Ingest", "", "OPDRACHTREGEL"]
    for optie in opties:
        eerste = optie["help"].split(". ")[0].strip() if optie["help"] else ""
        regels.append(f"  {optie['vlag']:<24} {eerste}")
    return {"opties": opties, "aantal": len(opties), "tekst": "\n".join(regels)}


def stickertekst(tekst: str, *, breedte: int = 32, kop: str = "") -> dict:
    """385 — De tekst voor de sticker, afgebroken op een vaste maximale regelbreedte.

    Elke regel blijft binnen ``breedte`` tekens, ook als er geen spatie op de goede
    plek staat. ``past`` meldt of alles binnen de breedte is gelukt.
    """
    if breedte < 1:
        raise OpleidingError("De breedte van een sticker moet minstens één teken zijn.")
    regels: list[str] = []
    if kop:
        regels.extend(_breek(kop, breedte))
    regels.extend(_breek(tekst, breedte))
    langste = max((len(regel) for regel in regels), default=0)
    return {"regels": regels, "breedte": breedte, "langste": langste,
            "past": langste <= breedte, "tekst": "\n".join(regels)}


def _breek(tekst: str, breedte: int) -> list[str]:
    """Breek één lap tekst af op woordgrenzen, en een te lang woord hard op de breedte."""
    uit: list[str] = []
    for regel in tekst.splitlines() or [""]:
        woorden = regel.split()
        huidig = ""
        for woord in woorden:
            while len(woord) > breedte:
                if huidig:
                    uit.append(huidig)
                    huidig = ""
                uit.append(woord[:breedte])
                woord = woord[breedte:]
            kandidaat = f"{huidig} {woord}".strip()
            if len(kandidaat) <= breedte:
                huidig = kandidaat
            else:
                if huidig:
                    uit.append(huidig)
                huidig = woord
        uit.append(huidig)
    return uit or [""]


# --------------------------------------------------------------------------
# 386-387: de lessen
# --------------------------------------------------------------------------

def training_op_locatie(*, start: str = "09:00") -> dict:
    """386 — De dagindeling van een training op locatie, met de tijden uitgerekend."""
    blokken = [
        {"blok": "Welkom en kennismaking", "minuten": 15},
        {"blok": "Hoe de software werkt", "minuten": 30},
        {"blok": "Zelf een ingest doen", "minuten": 60},
        {"blok": "Opschonen en bewaren", "minuten": 30},
        {"blok": "Rollen en rechten (beheerder)", "minuten": 30},
        {"blok": "Eigen afwijkingen nabespreken", "minuten": 45},
        {"blok": "Vraagronde", "minuten": 30},
    ]
    begin = datetime.strptime(start, "%H:%M")
    teller = begin
    programma = []
    for blok in blokken:
        einde = teller + timedelta(minutes=blok["minuten"])
        programma.append({"blok": blok["blok"],
                          "van": teller.strftime("%H:%M"),
                          "tot": einde.strftime("%H:%M"),
                          "minuten": blok["minuten"]})
        teller = einde
    totaal = sum(blok["minuten"] for blok in blokken)
    return {"programma": programma, "totaal_minuten": totaal,
            "duur": f"{totaal // 60} uur {totaal % 60} min",
            "tekst": f"De training duurt {totaal // 60} uur {totaal % 60} min "
                     f"en begint om {start}."}


def online_cursus() -> dict:
    """387 — De online cursus als opvolgende modules, met de tijd erbij.

    De modules lopen van het kijken naar het zelf doen; een cursist telt het aantal
    lessen en de uren zelf, zodat de opleiding in te plannen is.
    """
    modules = [
        {"module": 1, "titel": "Wat de software doet", "lessen": 3, "minuten_per_les": 10},
        {"module": 2, "titel": "Innemen van een kaart", "lessen": 4, "minuten_per_les": 15},
        {"module": 3, "titel": "Kopiëren controleren", "lessen": 3, "minuten_per_les": 15},
        {"module": 4, "titel": "Bewaren, opruimen en OneDrive", "lessen": 3, "minuten_per_les": 12},
        {"module": 5, "titel": "Rollen en rechten", "lessen": 2, "minuten_per_les": 15},
    ]
    totaal_lessen = sum(module["lessen"] for module in modules)
    totaal_minuten = sum(module["lessen"] * module["minuten_per_les"] for module in modules)
    for module in modules:
        module["minuten"] = module["lessen"] * module["minuten_per_les"]
    return {"modules": modules, "aantal_lessen": totaal_lessen, "totaal_minuten": totaal_minuten,
            "duur": f"{totaal_minuten / 60:.1f} uur",
            "tekst": f"De online cursus telt {totaal_lessen} lessen over "
                     f"{totaal_minuten / 60:.1f} uur."}


# --------------------------------------------------------------------------
# 388-389: zelf oefenen met echt materiaal
# --------------------------------------------------------------------------

#: De nagemaakte kaart van de oefenomgeving: mappen met een paar bestanden, zodat
#: alle stappen van de ingest te oefenen zijn zonder echte opname.
OEFENKAART: tuple[tuple[str, str, bytes], ...] = (
    ("DCIM/100MEDIA", "C0001.MP4", b"OEFEN-001" * 128),
    ("DCIM/100MEDIA", "C0002.MP4", b"OEFEN-002" * 256),
    ("DCIM/100MEDIA", "C0003.MP4", b"OEFEN-003" * 64),
    ("META", "manifest.xml", b"<oefenkaart><kaart>CAM-OEFEN-001</kaart></oefenkaart>"),
    ("META", "readme.txt", b"Dit is een oefenkaart; er staat geen echte opname op."),
)


def oefenomgeving(map_: str | Path) -> dict:
    """388 — Bouw een nagemaakte kaart om mee te oefenen, in de map die je aanwijst.

    Er wordt niets buiten die map geschreven en bestaande bestanden worden niet
    overschreven: de oefenkaart komt in een eigen submap te staan.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        raise OpleidingError(f"{map_} bestaat niet; de oefenomgeving schrijft nergens anders.")
    kaart = map_ / "oefenkaart"
    gemaakt: list[str] = []
    for submap, naam, inhoud in OEFENKAART:
        doelmap = kaart / submap
        doelmap.mkdir(parents=True, exist_ok=True)
        doel = doelmap / naam
        if doel.exists():
            continue  # een bestaand oefenbestand laten staan
        doel.write_bytes(inhoud)
        gemaakt.append(doel.relative_to(kaart).as_posix())
    bytes_ = sum(len(inhoud) for _, _, inhoud in OEFENKAART)
    return {"kaart": str(kaart), "bestanden": gemaakt, "aantal": len(gemaakt),
            "bytes": bytes_,
            "tekst": f"Oefenkaart gemaakt in {kaart} met {len(gemaakt)} nieuwe bestand(en)."}


#: De testset: bestanden met een bekende inhoud en dus een bekende controlesom.
TESTSET: tuple[tuple[str, bytes], ...] = (
    ("leeg.bin", b""),
    ("klein.bin", b"WERDENS-MEDIA-TESTSET\n"),
    ("blok.bin", bytes(range(256)) * 4),
    ("groot.bin", b"W" * 65536),
)


def testset(map_: str | Path) -> dict:
    """389 — Schrijf een testset met bestanden waarvan de controlesom vaststaat.

    Met deze bestanden is de verificatie te beproeven: de SHA-256 van elk bestand
    wordt uitgerekend en meegegeven, zodat een controle die afwijkt opvalt.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        raise OpleidingError(f"{map_} bestaat niet; de testset schrijft nergens anders.")
    doelmap = map_ / "testset"
    doelmap.mkdir(exist_ok=True)
    bestanden = []
    totaal = 0
    for naam, inhoud in TESTSET:
        (doelmap / naam).write_bytes(inhoud)
        totaal += len(inhoud)
        bestanden.append({"naam": naam, "bytes": len(inhoud),
                          "sha256": hashlib.sha256(inhoud).hexdigest()})
    return {"map": str(doelmap), "bestanden": bestanden, "aantal": len(bestanden),
            "bytes": totaal,
            "tekst": f"Testset geschreven in {doelmap}: {len(bestanden)} bestanden, "
                     f"{totaal} bytes."}


# --------------------------------------------------------------------------
# 390-391: opzoeken met een bron per antwoord
# --------------------------------------------------------------------------

#: Antwoord|trefwoorden (met ; gescheiden)|bron
_FAQ = """
De software kopieert altijd naar twee onafhankelijke bestemmingen en leest elke kopie terug; pas dan heet het verified.|hoe werkt het;verified;twee kopieen;controle;veiligheid|500-boek 390 / README "Aanmelden en rollen"
Er zijn vier rollen: beheerder, operator, controleur en kijker. Een kijker mag alleen lezen.|rol;rechten;beheerder;operator;controleur;kijker|accounts.py ROLES
De kaart wordt nooit beschreven: de bron wordt alleen gelezen.|kaart;bron;schrijven;veilig;origineel|README "Veilig gebruik"
Een bestaande productiemap wordt niet overschreven; een ingest met dezelfde naam wordt geweigerd.|overschrijven;bestaat al;botsing;map|CHANGELOG 0.1.0
Onder een doorvoer van twintig MB/s meldt de software een trage kaart als waarschuwing.|traag;langzaam;snelheid;twintig mb|CHANGELOG 0.4.0
Een afgebroken ingest gaat verder waar hij gebleven was, met een onderbrekingspunt per bestemming.|afgebroken;crash;stroomuitval;verder;hervatten|CHANGELOG 0.4.0 / 50-boek 9
De OneDrive-kopie wordt pas opgeruimd als de cloudcontrole klopt; de SSD-kopie blijft als vangnet.|onedrive;cloud;opruimen;vangnet;wachtrij|CHANGELOG 0.3.0 / 0.9.3
""".strip()


def _faq_regels() -> list[dict]:
    regels = []
    for regel in _FAQ.splitlines():
        if not regel.strip():
            continue
        antwoord, termen, bron = regel.split("|")
        regels.append({
            "antwoord": antwoord.strip(),
            "termen": [term.strip().lower() for term in termen.split(";") if term.strip()],
            "bron": bron.strip(),
        })
    return regels


def zoekantwoord(trefwoord: str) -> dict:
    """390 — Zoek in de veelgestelde vragen op een trefwoord, met de bron erbij.

    Geen treffer betekent geen verzonnen antwoord: de functie zegt dan welke woorden
    er wél te vinden zijn in plaats van een antwoord te gokken.
    """
    kaal = (trefwoord or "").strip().lower()
    regels = _faq_regels()
    if not kaal:
        raise OpleidingError("Geef een trefwoord om in te zoeken.")
    for regel in regels:
        if kaal in regel["termen"] or any(kaal in term for term in regel["termen"]):
            return {"gevonden": True, "antwoord": regel["antwoord"], "bron": regel["bron"],
                    "tekst": f"{regel['antwoord']} (bron: {regel['bron']})"}
    alle_termen = sorted({term for regel in regels for term in regel["termen"]})
    return {"gevonden": False, "bron": "", "termen": alle_termen,
            "tekst": f"Geen antwoord bij '{trefwoord}'. Probeer: {', '.join(alle_termen[:6])}."}


#: Code|titel|uitleg|wat je moet doen|bron
_FOUTCODES = """
0|In orde|De handeling is zonder waarschuwing afgerond.|Niets: de uitkomst is verified.|CHANGELOG 0.9.13
1|Let op|Er is een waarschuwing: het ging door, maar er viel iets op (bijvoorbeeld een trage kaart).|Lees de waarschuwing en beslis of je opnieuw doet.|CHANGELOG 0.9.13
2|Fout|De handeling is gestopt wegens een fout (bijvoorbeeld: de kaart past niet of een doel bestaat niet).|Lees de reden na de melding; herstel de oorzaak en probeer opnieuw.|CHANGELOG 0.9.13
AuthError|Aanmelding geweigerd|Wachtwoord onjuist of account geblokkeerd na vijf mislukte pogingen.|Wacht vijf minuten of laat een beheerder ontgrendelen.|accounts.py
NaslagError|Onbekende drager of titel|De naam staat niet in de naslag; het programma verzint geen gegevens.|Kies een naam uit de lijst of uit het voorstel.|naslag.py
""".strip()


def _foutcode_regels() -> list[dict]:
    regels = []
    for regel in _FOUTCODES.splitlines():
        if not regel.strip():
            continue
        code, titel, uitleg, te_doen, bron = regel.split("|")
        regels.append({"code": code.strip(), "titel": titel.strip(), "uitleg": uitleg.strip(),
                       "te_doen": te_doen.strip(), "bron": bron.strip()})
    return regels


def foutcode(code: str | int) -> dict:
    """391 — Zoek de uitleg van een foutcode of foutnaam op, met de bron erbij.

    Zowel de uitgangscodes (0, 1, 2) als de namen die het programma zelf gebruikt
    (``AuthError``, ``NaslagError``) zijn op te zoeken. Onbekend blijft onbekend.
    """
    kaal = str(code).strip()
    for regel in _foutcode_regels():
        if kaal.lower() == regel["code"].lower():
            return {"gevonden": True, **regel,
                    "tekst": f"[{regel['code']}] {regel['titel']}: {regel['uitleg']} "
                             f"Wat te doen: {regel['te_doen']} (bron: {regel['bron']})"}
    return {"gevonden": False,
            "tekst": (f"Onbekende foutcode '{code}'. Bekend: " +
                      ", ".join(regel["code"] for regel in _foutcode_regels()) + ".")}


# --------------------------------------------------------------------------
# 392-394: de handleidingen per stap
# --------------------------------------------------------------------------

def _handleiding(titel: str, stappen: list[tuple[str, str]]) -> dict:
    """Zet een titel en stappen om in één handleiding met genummerde stappen."""
    regels = [titel, ""]
    uit = []
    for nummer, (doe, waarom) in enumerate(stappen, start=1):
        uit.append({"stap": nummer, "doe": doe, "waarom": waarom})
        regels.append(f"{nummer}. {doe}")
        regels.append(f"   {waarom}")
    return {"titel": titel, "stappen": uit, "aantal": len(uit), "tekst": "\n".join(regels)}


def onderhoudshandleiding() -> dict:
    """392 — Wat de beheerder zelf mag doen, stap voor stap.

    Wat het programma zelf kan (schijfgezondheid, een echte schijftest, de jaarlijkse
    keuring) staat vooraan; wat met de hand moet, staat er als stap tussen.
    """
    return _handleiding("Onderhoudshandleiding", [
        ("Kijk de schijfgezondheid na.", "Gebruik --onderhoud schijf <pad>: dit leest de "
         "draaiuren, de temperatuur en het vervangingsadvies."),
        ("Doe een echte schijftest.", "Gebruik --onderhoud test <map>: er wordt een "
         "proefbestand geschreven, teruggelezen en weer opgeruimd."),
        ("Blader de lezers en de contacten door.", "Kabels gaan vaker stuk dan schijven; "
         "een hapering lijkt op een schijfprobleem en kost een halve dag zoeken."),
        ("Leg de firmwareversies vast.", "Zet ze in het onderhoudslog zodat een update later "
         "te vergelijken en terug te draaien is."),
        ("Werk de jaarlijkse keuring af.", "Gebruik --onderhoud keuring: acht vaste punten "
         "als afvinklijst, met wat er nog openstaat."),
        ("Maak de reserve compleet.", "De kast hoort een reservelezer, een reserve-usb-kabel "
         "en een reserve-schijf te hebben."),
    ])


def installatiehandleiding() -> dict:
    """393 — Van een kale machine naar een werkend programma, stap voor stap.

    De eisen komen uit ``platformen.py``: Python 3.10 of nieuwer, en tkinter voor het
    dashboard. Op Windows is er een kant-en-klare versie die geen Python vraagt.
    """
    return _handleiding("Installatiehandleiding", [
        ("Controleer de machine.", "Python 3.10 of nieuwer, 64-bits; op het dashboard is "
         "tkinter nodig (op Debian/Ubuntu: python3-tk)."),
        ("Zet de software neer.", "Op Windows de kant-en-klare .exe; op Linux/macOS de "
         "broncode met python3 eromheen."),
        ("Draai de eerste start.", "Bij de eerste start maakt de beheerder zichzelf aan; "
         "daarna is het aanmeldscherm actief."),
        ("Stel de machine in.", "Vul in Instellingen de OneDrive-map, de bestandsfilters, "
         "het doorvoerplafond en de meldingen in."),
        ("Toets de machine.", "Gebruik --platform-controle: die zegt eerlijk of de "
         "pythonversie, tkinter, de gegevensmap en de gereedschappen in orde zijn."),
        ("Doe een proefronde.", "Gebruik de oefenkaart uit optie 388 en de testset uit "
         "optie 389 om de hele weg een keer te doorlopen zonder echt materiaal."),
    ])


def netwerkhandleiding() -> dict:
    """394 — De bestemmingen over het netwerk aan de praat krijgen, stap voor stap."""
    return _handleiding("Netwerkhandleiding", [
        ("Kijk welke verbinding je hebt.", "Gebruik --netwerk lijst: negen doorvoersoorten "
         "en elf protocollen, met de nominale én de praktijkdoorvoer."),
        ("Toets de netwerkkaarten van de machine.", "Gebruik --netwerk toets: die leest de "
         "kaarten en meldt eerlijk wat er niet te controleren viel."),
        ("Meet wat er werkelijk langskomt.", "Gebruik --netwerk controle --netwerk-pad <map>: "
         "een proefbestand naar de bestemming, met de echte doorvoer en een oordeel."),
        ("Reken een overdracht uit.", "Gebruik --netwerk tijd --netwerk-omvang <GB>: reken met "
         "de praktijkdoorvoer en de productiefactor van het protocol."),
        ("Geef bij een protocol de verbinding eronder op.", "Voor een protocol is "
         "--netwerk-link verplicht; zonder die verbinding weigert de software te rekenen."),
        ("Let op de drempel.", "Onder een derde van de verwachting heet het 'let op': dezelfde "
         "drempel als bij de kaartlezer, zodat traag overal hetzelfde betekent."),
    ])


# --------------------------------------------------------------------------
# 395-396: afvinklijsten die bijhouden wat openstaat
# --------------------------------------------------------------------------

class Afvinklijst:
    """Een lijst vaste punten die zelf bijhoudt wat er nog openstaat.

    Een punt dat niet in de lijst staat wordt geweigerd in plaats van stil toegevoegd,
    zodat de voortgang altijd tegen de vaste lijst te vergelijken is.
    """

    def __init__(self, titel: str, punten: tuple[str, ...]):
        self.titel = titel
        self.punten = list(punten)
        self.afgevinkt: set[str] = set()

    def vink_af(self, punt: str) -> dict:
        """Vink één punt af; onbekende punten worden geweigerd met de reden erbij."""
        if punt not in self.punten:
            raise OpleidingError(f"Onbekend punt '{punt}'. Kies uit de lijst van {self.titel}.")
        self.afgevinkt.add(punt)
        return self.stand()

    def vink_uit(self, punt: str) -> dict:
        """Haal het vinkje weer weg, bijvoorbeeld als iets opnieuw moet."""
        self.afgevinkt.discard(punt)
        return self.stand()

    def open_punten(self) -> list[str]:
        """Wat er nog moet, in de volgorde van de lijst."""
        return [punt for punt in self.punten if punt not in self.afgevinkt]

    def klaar(self) -> bool:
        return not self.open_punten()

    def stand(self) -> dict:
        return {"titel": self.titel, "aantal": len(self.punten),
                "afgevinkt": len(self.afgevinkt), "open": self.open_punten(),
                "klaar": self.klaar()}

    def beschrijf(self) -> str:
        regels = [f"{self.titel} ({len(self.afgevinkt)}/{len(self.punten)})"]
        for punt in self.punten:
            merk = "[x]" if punt in self.afgevinkt else "[ ]"
            regels.append(f"  {merk} {punt}")
        return "\n".join(regels)


#: Checklist voor een draaidag, in de volgorde van de zeven stappen van een ingest.
DRAAIDAG_PUNTEN: tuple[str, ...] = (
    "De kaarten en de camera's tellen vóór het draaien",
    "De bestemmingsschijven controleren op gezondheid en ruimte",
    "De kaart inlezen en het kaartnummer vastleggen",
    "Twee onafhankelijke bestemmingen kiezen",
    "De ingest starten en de tellers in de gaten houden",
    "Beide kopieën tegen het manifest controleren",
    "Het afleverbewijs laten ondertekenen door de ontvanger",
    "De kaarten pas leegmaken na de geslaagde controle",
)

#: Checklist voor een storing: van melding naar oplossing, zonder giswerk.
STORING_PUNTEN: tuple[str, ...] = (
    "De foutcode of de melding noteren, met het tijdstip",
    "De foutcode opzoeken (optie 391) en de oorzaak lezen",
    "De ingest of de upload stopzetten; niets weggooien",
    "De reeds gecontroleerde kopie veiligstellen",
    "De oorzaak herstellen (kabel, ruimte, aanmelding)",
    "Opnieuw proberen en de uitkomst vergelijken met de eerste poging",
    "Vastleggen in het onderhoudslog wat er misging en wat hielp",
)


def draaidag_checklist() -> Afvinklijst:
    """395 — Een afvinklijst voor een draaidag die bijhoudt wat er nog openstaat."""
    return Afvinklijst("Checklist voor draaidagen", DRAAIDAG_PUNTEN)


def storing_checklist() -> Afvinklijst:
    """396 — Een afvinklijst voor een storing die bijhoudt wat er nog openstaat."""
    return Afvinklijst("Checklist voor storingen", STORING_PUNTEN)


# --------------------------------------------------------------------------
# 397-400: rollen, overdracht, release notes en demonstratie
# --------------------------------------------------------------------------

#: De bevoegdheid van het dashboard en hoe die in gewone taal heet.
_BEVOEGDHEDEN = {
    accounts.INGEST_START: "kaarten innemen",
    accounts.VERIFY_RUN: "kopieën controleren",
    accounts.DOCUMENTS_OPEN: "documenten lezen",
    accounts.ONEDRIVE_UPLOAD: "uploaden naar OneDrive",
    accounts.ONEDRIVE_CONFIGURE: "OneDrive instellen",
    accounts.SETTINGS_MANAGE: "instellingen wijzigen",
    accounts.USERS_MANAGE: "gebruikers beheren",
    accounts.AUDIT_VIEW: "het logboek lezen",
}


def rollen_uitleg() -> dict:
    """397 — De vier rollen met de rechten die het dashboard werkelijk toekent.

    De rechten komen uit ``accounts.ROLES``; wat daar niet in staat, wordt hier niet
    beweerd. De functietitels komen uit de naslag (500-boek 81-100).
    """
    rollen = []
    for sleutel, gegevens in accounts.ROLES.items():
        toestemmingen = [_BEVOEGDHEDEN[c] for c in gegevens["capabilities"] if c in _BEVOEGDHEDEN]
        rollen.append({
            "sleutel": sleutel,
            "naam": gegevens["label"],
            "omschrijving": gegevens["description"],
            "mag": toestemmingen,
            "aantal_rechten": len(gegevens["capabilities"]),
        })
    regels = ["Rollen en rechten — Werdens Media Media Ingest", ""]
    for rol in rollen:
        regels.append(f"{rol['naam']}: {rol['omschrijving']}")
        regels.append(f"   mag: {', '.join(rol['mag'])}")
    return {"rollen": rollen, "aantal": len(rollen), "tekst": "\n".join(regels)}


def overdrachtsdocument(gegevens: dict | None = None) -> dict:
    """398 — Het overdrachtsdocument met de vaste punten, ingevuld waar bekend.

    De vaste punten staan vast; van een punt dat niet is opgegeven staat eerlijk
    'onbekend' in plaats van een gegokte waarde.
    """
    gegevens = gegevens or {}
    vaste_punten = (
        ("Opdrachtgever", "opdrachtgever"),
        ("Productie", "productie"),
        ("Kaart", "kaart"),
        ("Aantal bestanden", "bestanden"),
        ("Omvang", "omvang"),
        ("Bewaarplaats van de kopie", "bestemming"),
        ("Wie heeft gecontroleerd", "controleur"),
        ("Datum van overdracht", "datum"),
    )
    punten = [{"punt": naam, "waarde": gegevens.get(sleutel) or "onbekend"}
              for naam, sleutel in vaste_punten]
    regels = ["Overdrachtsdocument — Werdens Media Media Ingest", ""]
    for punt in punten:
        regels.append(f"{punt['punt']:<28} {punt['waarde']}")
    regels += ["", "Bij dit document hoort het afleverbewijs (PDF) en de hashlijst (CSV)."]
    return {"punten": punten, "aantal": len(punten), "tekst": "\n".join(regels)}


def _lees_changelog(pad: Path | None = None) -> str:
    pad = pad or (REPO / "CHANGELOG.md")
    if not pad.is_file():
        raise OpleidingError(f"Het CHANGELOG is niet te lezen: {pad} bestaat niet.")
    return pad.read_text(encoding="utf-8")


def releasenotes(*, aantal: int = 3) -> dict:
    """399 — De release notes, gelezen uit ``CHANGELOG.md``.

    Alleen de bovenste ``aantal`` versies komen eruit; de punten zijn de regels die met
    ``*`` of ``-`` beginnen. Er wordt niets verzonnen: wat er niet staat, staat er niet.
    """
    if aantal < 1:
        raise OpleidingError("Er moet minstens één versie opgevraagd worden.")
    tekst = _lees_changelog()
    secties: list[dict] = []
    huidig: dict | None = None
    for regel in tekst.splitlines():
        kop = re.match(r"^## (\d+\.\d+\.\d+)(?:\s*—\s*(.*))?$", regel)
        if kop:
            if huidig is not None:
                secties.append(huidig)
            huidig = {"versie": kop.group(1), "titel": (kop.group(2) or "").strip(), "punten": []}
        elif huidig is not None:
            punt = re.match(r"^\s*[*-]\s+(.*)$", regel)
            if punt:
                huidig["punten"].append(punt.group(1).strip())
    if huidig is not None:
        secties.append(huidig)
    gekozen = secties[:aantal]
    regels = ["Release notes — Werdens Media Media Ingest", ""]
    for sectie in gekozen:
        regels.append(f"v{sectie['versie']} — {sectie['titel']}")
        regels += [f"  - {punt}" for punt in sectie["punten"]]
    return {"versies": gekozen, "aantal": len(gekozen),
            "nieuwste": gekozen[0] if gekozen else None, "tekst": "\n".join(regels)}


def demonstratie() -> dict:
    """400 — Een demonstratie voor klanten als vaste rondgang, met de tijd erbij.

    De rondgang volgt dezelfde weg als de quickstart, maar dan met de nadruk op wat
    een klant wil zien: dat zijn materiaal veilig op twee plekken staat.
    """
    onderdelen = [
        {"onderdeel": "De kaart gaat in de lezer", "minuten": 3},
        {"onderdeel": "Het overzicht en de schijfcontrole", "minuten": 5},
        {"onderdeel": "Een ingest naar twee bestemmingen", "minuten": 10},
        {"onderdeel": "De controle tegen het manifest", "minuten": 5},
        {"onderdeel": "Het afleverbewijs en het klantportaal", "minuten": 5},
        {"onderdeel": "Vraagronde", "minuten": 7},
    ]
    totaal = sum(onderdeel["minuten"] for onderdeel in onderdelen)
    return {"onderdelen": onderdelen, "totaal_minuten": totaal,
            "duur": f"{totaal} min",
            "tekst": f"De demonstratie duurt {totaal} minuten over "
                     f"{len(onderdelen)} onderdelen."}


def beschrijf() -> str:
    """Een leesbare tabel van de twintig opties van groep T."""
    regels = ["Opleiding en documentatie (500-boek 381-400)", ""]
    for nummer, titel, functie in OPTIES:
        regels.append(f"  {nummer}  {titel:<28} {functie}()")
    return "\n".join(regels)
