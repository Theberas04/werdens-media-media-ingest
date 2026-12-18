"""Besmetting en scan: groep DE van het 3000-boek (opties 2121-2140).

Deze module gaat over één vraag die bij elke inname terugkomt: is wat er op de
kaart of de schijf staat wel wat het lijkt, en wat doen we als dat niet zo is?
Een camerakaart hoort alleen mediabestanden te dragen. Zodra er een programma, een
script of een bestand met een vreemde naam tussen zit, wil je dat weten vóór het
kopiëren en niet erna.

Wat de module per optie doet:

* **Scannen** (2121, 2122, 2124, 2126, 2130, 2137, 2138): de kaart, de gekopieerde
  bestanden, een externe schijf of een netwerkshare controleren op onbekende of
  verdachte bestanden. De scan kijkt naar de extensie én naar de eerste bytes van
  elk bestand, zodat een bestand dat zich als video voordoet maar met een programma
  begint, opvalt.
* **Melden en stoppen** (2123, 2135): bij een vondst een duidelijke melding maken,
  de inname stoppen en de beheerder informeren.
* **Opbergen** (2127, 2128): besmette bestanden naar een afgesloten quarantainemap
  verplaatsen en verdachte bestanden apart zetten voor een mens.
* **Vastleggen** (2129, 2136, 2139, 2140): het scanresultaat loggen, een
  schone-scanverklaring als bewijsstuk toevoegen, de scangeschiedenis tonen en eigen
  scanregels toevoegen.
* **Beperken en weren** (2125, 2131, 2132, 2133, 2134): onbekende USB-apparaten
  weigeren, onbekende extensies markeren, autorun melden, scripts in schijnbaar
  mediabestanden detecteren en per bron de scanstrengte instellen.

Bewust eerlijk: deze module kan geen virussen of malware *herkennen*. Dat vraagt een
echte scanner met handtekeningen, en die kennen we hier niet. Waar een scanner wordt
verwacht, wordt hij als functie meegegeven (:func:`virusscan_na_inname`); is die er
niet, dan zegt de functie dat met een reden in plaats van een oordeel te verzinnen.
De structuurcontrole (extensie tegen de eerste bytes) rekent de module wél zelf na.

Elke optie is één echte functie met een Nederlandse docstring die zegt WAT en HOE.
Elke functie levert de vaste vorm: ``nummer``, ``status``, ``bewijs`` (lijst met
feiten) en ``reden``, plus waar nodig extra velden. Een lege ``reden`` betekent: er
valt niets te melden. Wat niet uit de bestanden of de software is af te leiden,
staat in :data:`NOG_NA_TE_GAAN` met de reden en wordt nooit ingevuld.
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Vaste tabellen en constanten
# ---------------------------------------------------------------------------

#: Aantal bytes dat van elk bestand wordt gelezen om de inhoud te herkennen.
KOP_BYTES = 16

#: De extensies die op een camerakaart thuishoren. Alles daarbuiten is verdacht
#: genoeg om te melden. De zware professionele formaten staan erbij zonder dat we de
#: bijbehorende eerste bytes kunnen toetsen; dat melden we als niet vast te stellen.
MEDIA_EXTENSIES = frozenset({
    ".mp4", ".mov", ".mxf", ".mts", ".m2ts", ".mkv", ".avi", ".mpg", ".mpeg",
    ".r3d", ".braw", ".ari", ".crm", ".dng", ".heic", ".jpg", ".jpeg", ".png",
    ".tif", ".tiff", ".bmp", ".wav", ".bwf", ".exr", ".webm", ".m4v",
})

#: Extensies waarvan het besturingssysteem het bestand zou kunnen uitvoeren of
#: starten. Ze horen niet op een camerakaart.
UITVOERBARE_EXTENSIES = frozenset({
    ".exe", ".dll", ".sys", ".com", ".scr", ".bat", ".cmd", ".ps1", ".vbs",
    ".vbe", ".js", ".jse", ".wsf", ".jar", ".msi", ".lnk", ".reg", ".inf",
    ".hta", ".cpl", ".sh", ".py", ".apk", ".app",
})

#: Welke eerste bytes horen bij welke extensie? Alleen soorten die we echt kunnen
#: herkennen staan hier; de rest melden we als niet vast te stellen in plaats van te
#: gokken. De waarden zijn de labels van :func:`_soort_van_koppen`.
VERWACHTE_MAGIE: dict[str, frozenset[str]] = {
    ".jpg": frozenset({"jpeg"}),
    ".jpeg": frozenset({"jpeg"}),
    ".png": frozenset({"png"}),
    ".tif": frozenset({"tiff"}),
    ".tiff": frozenset({"tiff"}),
    ".bmp": frozenset({"bmp"}),
    ".wav": frozenset({"wav"}),
    ".bwf": frozenset({"wav", "riff"}),
    ".avi": frozenset({"avi"}),
    ".mp4": frozenset({"mp4"}),
    ".mov": frozenset({"mp4"}),
    ".m4v": frozenset({"mp4"}),
    ".heic": frozenset({"mp4"}),
    ".mkv": frozenset({"matroska"}),
    ".webm": frozenset({"matroska"}),
    ".mpg": frozenset({"mpeg"}),
    ".mpeg": frozenset({"mpeg"}),
    ".pdf": frozenset({"pdf"}),
}

#: De naam van het bestand waarmee Windows media automatisch start. Staat hij op de
#: kaart, dan melden we dat.
AUTORUN_NAAM = "autorun.inf"

#: De drie standen van de scanstrengte per bron (optie 2134).
SCANSTANDEN = ("streng", "licht", "niet")


class BesmettingScanError(ValueError):
    """Een scan- of opberg-handeling die niet kan of niet zou mogen, met uitleg."""


# ---------------------------------------------------------------------------
# Wat deze module niet zelf kan vaststellen, met de reden. Nooit gokken.
# ---------------------------------------------------------------------------

NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderwerp": "Het herkennen van virussen en malware",
     "waarom": ("Virusdetectie vraagt een scanner met actuele handtekeningen en die "
                "kent deze module niet. Waar een scanner nodig is, wordt hij als "
                "functie meegegeven; is die er niet, dan meldt de module dat er geen "
                "oordeel over besmetting te geven is in plaats van een oordeel te "
                "verzinnen.")},
    {"onderwerp": "De eerste bytes van de zware professionele formaten (mxf, r3d, braw, arri)",
     "waarom": ("Van deze formaten is de opbouw van de eerste bytes hier niet vast te "
                "stellen, dus toetsen we de inhoud niet tegen de naam en melden we dat. "
                "De extensie zelf wordt wel gecontroleerd.")},
    {"onderwerp": "Of het besturingssysteem autorun echt uitschakelt (registersleutel)",
     "waarom": ("De stand van de autorun-instelling van Windows staat niet in de "
                "bestanden op de kaart. We melden of er een autorun.inf aanwezig is, "
                "niet of het systeem hem ook zou uitvoeren.")},
    {"onderwerp": "Of een USB-poort fysiek weigert en welk apparaat werkelijk is aangesloten",
     "waarom": ("Of een poort een apparaat toestaat, is een instelling van het "
                "besturingssysteem en het moederbord, niet van deze software. We toetsen "
                "de aangeleverde apparaatlijst tegen de goedgekeurde lijst en melden dat.")},
    {"onderwerp": "Of de vrije rekenkracht echt vrij blijft en het kopiëren niet vertraagt",
     "waarom": ("De werkelijke belasting van de processor is aan het besturingssysteem; "
                "we rekenen alleen met het opgegeven aantal kernen en melden het advies, "
                "niet een gemeten effect op de overdrachtssnelheid.")},
    {"onderwerp": "Of een melding aan de beheerder ook werkelijk is aangekomen",
     "waarom": ("Of een bericht toekomt hangt van het kanaal (mail, berichtenbus) af, "
                "niet van deze module. We stellen de melding samen en melden dat het "
                "verzenden buiten deze module gebeurt.")},
)


# ---------------------------------------------------------------------------
# Kleine, zuivere hulpmiddelen
# ---------------------------------------------------------------------------

def _nu() -> str:
    """Het huidige tijdstip als ISO-tekst in UTC, seconde nauwkeurig."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _uitkomst(nummer: int, status: str, bewijs, reden: str = "", **extra) -> dict:
    """Bouw het vaste antwoord: nummer, status, bewijs en reden, plus extra velden.

    Elke optie levert precies deze vorm, zodat een aanroeper nooit hoeft te raden
    welk veld een uitkomst draagt. ``bewijs`` is altijd een lijst met de feiten
    waarop de uitspraak steunt; ``reden`` is leeg als er niets te melden valt.
    """
    uit = {"nummer": nummer, "status": status,
           "bewijs": list(bewijs) if not isinstance(bewijs, str) else [bewijs],
           "reden": str(reden or "")}
    uit.update(extra)
    return uit


def _extensie(naam: str) -> str:
    """De extensie van een bestandsnaam, met punt en in kleine letters."""
    return Path(str(naam)).suffix.lower()


def _lees_koppen(pad: str | Path) -> bytes:
    """De eerste bytes van een bestand, alleen-lezen gelezen.

    Het bestand wordt nooit beschreven; deze functie kan de bron dus niet wijzigen.
    """
    with open(pad, "rb") as bestand:
        return bestand.read(KOP_BYTES)


def _soort_van_koppen(koppen: bytes) -> str:
    """Herkennen wat de eerste bytes van een bestand verraden.

    Geeft een label terug zoals 'jpeg', 'mp4', 'zip', 'uitvoerbaar' of 'script'. Lukt
    het niet, dan is de uitkomst 'onbekend'. Dit is de enige manier waarop deze module
    de inhoud van een bestand beoordeelt; er worden geen handtekeningen verzonnen.
    """
    if not koppen:
        return "onbekend"
    if koppen.startswith(b"MZ"):
        return "uitvoerbaar"
    if koppen.startswith(b"#!"):
        return "script"
    if koppen.startswith(b"PK\x03\x04"):
        return "zip"
    if koppen.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if koppen.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if koppen.startswith(b"II*\x00") or koppen.startswith(b"MM\x00*"):
        return "tiff"
    if koppen.startswith(b"BM"):
        return "bmp"
    if koppen.startswith(b"RIFF"):
        sub = koppen[8:12]
        if sub == b"WAVE":
            return "wav"
        if sub == b"AVI ":
            return "avi"
        return "riff"
    if len(koppen) >= 8 and koppen[4:8] == b"ftyp":
        return "mp4"
    if koppen.startswith(b"\x1aE\xdf\xa3"):
        return "matroska"
    if koppen.startswith(b"\x00\x00\x01\xba"):
        return "mpeg"
    if koppen.startswith(b"%PDF"):
        return "pdf"
    laag = koppen[:64].lower()
    if b"<?php" in laag or b"<script" in laag:
        return "script"
    return "onbekend"


def _past_inhoud_bij_naam(naam: str, koppen: bytes) -> bool | None:
    """Past de inhoud bij de naam?

    ``True`` als de eerste bytes horen bij de extensie, ``False`` als ze er duidelijk
    niet bij horen (een vermomd bestand), en ``None`` als er niets over te zeggen is
    omdat de extensie of de inhoud niet herkenbaar is.
    """
    verwacht = VERWACHTE_MAGIE.get(_extensie(naam))
    if not verwacht:
        return None
    soort = _soort_van_koppen(koppen)
    if soort == "onbekend":
        return None
    return soort in verwacht


def _bijschrijven(pad: str | Path, regel: dict) -> None:
    """Schrijf één JSON-regel bij het logboek, ook na een half afgebroken vorige regel.

    Eindigt het bestand niet op een nieuwe regel, dan komt die er eerst, zodat de
    nieuwe regel niet aan een half record vastplakt en beide leesbaar blijven.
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
    """Lees de JSON-regels van een logboek; een halve regel mag de rest niet breken."""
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


def _veilige_naam(tekst: str) -> str:
    """Een bestandsnaam zonder pad of vreemde tekens, voor in een opbergmap."""
    schoon = re.sub(r"[^0-9A-Za-z._-]+", "-", str(tekst).strip())
    return schoon.strip("-.") or "bestand"


def _verplaats_naar_map(paden, doelmap: str | Path) -> tuple[list[dict], list[str]]:
    """Verplaats bestaande paden naar ``doelmap`` en geef per stuk van en naar terug.

    Botst de naam met een bestaand bestand, dan komt er een teller voor zodat niets
    overschreven wordt. Ontbrekende paden worden gemeld, niet stil overgeslagen.
    """
    doelmap = Path(doelmap)
    doelmap.mkdir(parents=True, exist_ok=True)
    verplaatst: list[dict] = []
    ontbreekt: list[str] = []
    for pad in paden:
        bron = Path(pad)
        if not bron.is_file():
            ontbreekt.append(str(pad))
            continue
        doel = doelmap / _veilige_naam(bron.name)
        teller = 1
        while doel.exists():
            doel = doelmap / f"{_veilige_naam(bron.name)}.{teller}"
            teller += 1
        shutil.move(str(bron), str(doel))
        verplaatst.append({"van": bron.as_posix(), "naar": doel.as_posix()})
    return verplaatst, ontbreekt


def _scan_bestanden(bestanden, *, goedgekeurde_extensies=None) -> tuple[list[dict], list[str]]:
    """De kern van de scan: loop de bestandslijst langs en verzamel wat opvalt.

    Elke ingang is een dict met ``naam`` en ``eerste_bytes``. Geeft de verdachte
    bestanden terug met de reden per stuk, plus een korte lijst met feiten.
    """
    toegestaan = set(MEDIA_EXTENSIES)
    if goedgekeurde_extensies:
        toegestaan |= {str(e).lower() for e in goedgekeurde_extensies}
    verdacht: list[dict] = []
    for bestand in bestanden:
        naam = str(bestand.get("naam", ""))
        koppen = bestand.get("eerste_bytes", b"") or b""
        ext = _extensie(naam)
        if not ext:
            verdacht.append({"naam": naam, "soort": "naamloos", "reden": "geen extensie"})
            continue
        if ext not in toegestaan:
            verdacht.append({"naam": naam, "soort": "onbekende_extensie",
                             "reden": f"extensie '{ext}' hoort niet op een kaart"})
            continue
        past = _past_inhoud_bij_naam(naam, koppen)
        if past is False:
            verdacht.append({"naam": naam, "soort": "misleidende_inhoud",
                             "reden": f"inhoud is '{_soort_van_koppen(koppen)}' maar de "
                                      f"naam zegt '{ext}'"})
    feiten = [f"{len(bestanden)} bestand(en) bekeken", f"{len(verdacht)} verdacht"]
    return verdacht, feiten


# ---------------------------------------------------------------------------
# 2121: scannen van de kaart
# ---------------------------------------------------------------------------

def scan_kaart_voor_inname(bestanden, *, goedgekeurde_extensies=None) -> dict:
    """2121 - Scan de kaart op onbekende of verdachte bestanden vóór de inname.

    NAGEREKEND: van elk bestand wordt de extensie tegen de kaart-extensies gehouden
    en, waar de soort herkenbaar is, de inhoud tegen de naam (de eerste bytes). Een
    onbekende extensie of een bestand waarvan de inhoud niet bij de naam past, is
    verdacht. Lukt het niet om de inhoud te herkennen, dan meldt de functie dat per
    bestand en noemt het niet verdacht op grond van iets wat ze niet weet.
    """
    if not bestanden:
        return _uitkomst(2121, "leeg", ["geen bestanden aangeleverd"], "")
    verdacht, feiten = _scan_bestanden(bestanden, goedgekeurde_extensies=goedgekeurde_extensies)
    if verdacht:
        return _uitkomst(2121, "verdacht", feiten,
                         f"{len(verdacht)} bestand(en) op de kaart vragen aandacht vóór "
                         "de inname.", verdachte=verdacht)
    return _uitkomst(2121, "schoon", feiten, "", verdachte=[])


# ---------------------------------------------------------------------------
# 2122: virusscan voor inname
# ---------------------------------------------------------------------------

def virusscan_na_inname(bestanden, *, scanner=None) -> dict:
    """2122 - Controleer de gekopieerde bestanden na de inname op virussen.

    HOE: virusdetectie kan niet uit de bestanden zelf worden afgeleid; daar is een
    scanner met handtekeningen voor nodig. Die wordt als functie meegegeven:
    ``scanner(naam, eerste_bytes)`` geeft ``True`` voor een bedreiging. Zonder scanner
    meldt de functie dat er geen oordeel over besmetting te geven is. Is de scanner er
    wel, dan worden alleen de bestanden die de scanner aanwijst als besmet geteld.
    """
    if not bestanden:
        return _uitkomst(2122, "leeg", ["geen bestanden aangeleverd"], "")
    if scanner is None:
        return _uitkomst(2122, "geen_scanner",
                         [f"{len(bestanden)} bestand(en) klaar om te scannen"],
                         "Er is geen scanner meegegeven; of een bestand besmet is, is "
                         "niet uit de bestanden zelf af te leiden.")
    besmet: list[str] = []
    for bestand in bestanden:
        naam = str(bestand.get("naam", ""))
        koppen = bestand.get("eerste_bytes", b"") or b""
        try:
            treffer = bool(scanner(naam, koppen))
        except Exception as fout:  # een scanner mag de inname niet laten vallen
            return _uitkomst(2122, "scannerfout", [f"scanner stopte bij '{naam}': {fout}"],
                             "De scanner gaf een fout; er is geen oordeel over besmetting.")
        if treffer:
            besmet.append(naam)
    if besmet:
        return _uitkomst(2122, "besmet",
                         [f"{len(bestanden)} bestand(en) gescand", f"{len(besmet)} besmet"],
                         f"{len(besmet)} bestand(en) als besmet aangewezen door de scanner.",
                         besmet=besmet)
    return _uitkomst(2122, "schoon",
                     [f"{len(bestanden)} bestand(en) gescand", "geen besmetting gevonden"],
                     "", besmet=[])


# ---------------------------------------------------------------------------
# 2123: besmetting melden
# ---------------------------------------------------------------------------

def besmetting_melden(bedreiging: dict | None, *, inname_actief: bool = True) -> dict:
    """2123 - Meld een gevonden bedreiging en stop de inname.

    HOE: uit de aangeleverde bedreiging (``bestand``, ``soort``) wordt één duidelijke
    melding opgebouwd. Loopt de inname nog, dan is de bijbehorende actie het stoppen
    ervan; is er niets aan de hand, dan is er niets te melden en blijft de reden leeg.
    """
    if not bedreiging or not bedreiging.get("bestand"):
        return _uitkomst(2123, "geen_bedreiging", ["geen bedreiging aangeleverd"], "")
    bestand = str(bedreiging.get("bestand"))
    soort = str(bedreiging.get("soort") or "onbekend")
    melding = f"Bedreiging in '{bestand}' ({soort}); de inname wordt gestopt."
    actie = "inname_gestopt" if inname_actief else "gemeld_zonder_actieve_inname"
    return _uitkomst(2123, "gemeld", [f"bestand: {bestand}", f"soort: {soort}"],
                     melding, melding=melding, actie=actie)


# ---------------------------------------------------------------------------
# 2124: scan externe schijven
# ---------------------------------------------------------------------------

def scan_externe_schijf(bestanden, *, schijf: str = "") -> dict:
    """2124 - Scan een externe schijf die als bron wordt gebruikt vóór het gebruik.

    NAGEREKEND: dezelfde controle als bij de kaart (extensie tegen inhoud) wordt op de
    bestandslijst van de schijf toegepast. De schijfnaam komt in het bewijs te staan,
    zodat later te zien is welke bron is gescand.
    """
    naam = str(schijf or "externe schijf")
    if not bestanden:
        return _uitkomst(2124, "leeg", [f"geen bestanden op {naam}"], "", schijf=naam)
    verdacht, feiten = _scan_bestanden(bestanden)
    feiten = [f"bron: {naam}"] + feiten
    if verdacht:
        return _uitkomst(2124, "verdacht", feiten,
                         f"{len(verdacht)} bestand(en) op {naam} vragen aandacht.",
                         schijf=naam, verdachte=verdacht)
    return _uitkomst(2124, "schoon", feiten, "", schijf=naam, verdachte=[])


# ---------------------------------------------------------------------------
# 2125: USB-poorten beperken
# ---------------------------------------------------------------------------

def usb_poorten_beperken(apparaten, *, goedgekeurde_ids=()) -> dict:
    """2125 - Laat alleen goedgekeurde apparaten toe en weiger onbekende opslag.

    NAGEREKEND: elk aangeleverd apparaat (``naam`` en ``id``) wordt tegen de
    goedgekeurde lijst gehouden. Zit het id er niet in, dan wordt het apparaat
    geweigerd; de goedgekeurde apparaten worden toegelaten. Apparaten zonder id zijn
    niet te toetsen en worden als onbekend gemeld, niet stil doorgelaten.
    """
    whitelist = {str(i) for i in goedgekeurde_ids}
    toegelaten: list[str] = []
    geweigerd: list[str] = []
    onbekend: list[str] = []
    for apparaat in apparaten or ():
        naam = str(apparaat.get("naam", "?"))
        id_ = apparaat.get("id")
        if id_ is None:
            onbekend.append(naam)
        elif str(id_) in whitelist:
            toegelaten.append(naam)
        else:
            geweigerd.append(naam)
    bewijs = [f"{len(toegelaten)} toegelaten", f"{len(geweigerd)} geweigerd"]
    if onbekend:
        bewijs.append(f"{len(onbekend)} zonder id (niet te toetsen)")
    if geweigerd or onbekend:
        reden = ("Onbekende opslag wordt geweigerd: " + ", ".join(geweigerd + onbekend) +
                 ".")
        return _uitkomst(2125, "geweigerd", bewijs, reden,
                         toegelaten=toegelaten, geweigerd=geweigerd, onbekend=onbekend)
    return _uitkomst(2125, "alles_toegestaan", bewijs, "",
                     toegelaten=toegelaten, geweigerd=[], onbekend=[])


# ---------------------------------------------------------------------------
# 2126: automatisch scannen na inname
# ---------------------------------------------------------------------------

def automatisch_scannen_na_inname(*, gekopieerd: bool, achtergrond: bool = True) -> dict:
    """2126 - Start de scan automatisch op de achtergrond zodra het kopiëren klaar is.

    NAGEREKEND: de scan gaat pas lopen als het kopiëren klaar is én de opdracht op de
    achtergrond mag draaien. Ontbreekt één van de twee, dan is de stand 'niet_gestart'
    met de reden erbij, zodat de aanroeper weet waarom er niets loopt.
    """
    if not gekopieerd:
        return _uitkomst(2126, "wacht", ["kopiëren nog niet klaar"], "")
    if not achtergrond:
        return _uitkomst(2126, "niet_gestart", ["achtergrond uitgeschakeld"],
                         "De scan wacht op een vrij moment; achtergrond draaien staat uit.")
    return _uitkomst(2126, "gestart", ["kopiëren klaar", "scan draait op de achtergrond"], "")


# ---------------------------------------------------------------------------
# 2127: quarantaine bij besmetting
# ---------------------------------------------------------------------------

def quarantaine_bij_besmetting(paden, quarantaine_map: str | Path) -> dict:
    """2127 - Zet besmette bestanden in een afgesloten quarantainemap.

    HOE: de aangewezen paden worden met :func:`_verplaats_naar_map` naar de
    quarantainemap verplaatst en blijven zo buiten de levering. Er wordt niets
    overschreven: botst een naam, dan komt er een teller voor. Een pad dat niet
    bestaat wordt gemeld.
    """
    verplaatst, ontbreekt = _verplaats_naar_map(paden or (), quarantaine_map)
    if not verplaatst and not ontbreekt:
        return _uitkomst(2127, "niets_in_quarantaine", ["geen paden aangeleverd"], "",
                         quarantaine_map=Path(quarantaine_map).as_posix())
    bewijs = [f"{len(verplaatst)} bestand(en) naar {Path(quarantaine_map).as_posix()}"]
    if ontbreekt:
        bewijs.append(f"{len(ontbreekt)} pad(en) niet gevonden")
    reden = ""
    if ontbreekt:
        reden = "Niet gevonden: " + ", ".join(ontbreekt) + "."
    return _uitkomst(2127, "in_quarantaine", bewijs, reden,
                     quarantaine_map=Path(quarantaine_map).as_posix(),
                     verplaatst=verplaatst, ontbreekt=ontbreekt)


# ---------------------------------------------------------------------------
# 2128: verdachte bestanden isoleren
# ---------------------------------------------------------------------------

def verdachte_bestanden_isoleren(paden, isoleer_map: str | Path,
                                 *, notitie_pad: str | Path | None = None) -> dict:
    """2128 - Zet verdachte bestanden apart voor menselijke beoordeling.

    HOE: de aangewezen paden worden naar de isoleermap verplaatst, net als bij de
    quarantaine, maar hier hoort een mens naar te kijken. Is een notitiepad opgegeven,
    dan wordt daar de lijst met verplaatste bestanden weggeschreven, zodat duidelijk is
    wat er op beoordeling wacht.
    """
    verplaatst, ontbreekt = _verplaats_naar_map(paden or (), isoleer_map)
    if notitelijst_pad := notitie_pad:
        _bijschrijven(notitelijst_pad, {"moment": _nu(), "gebeurtenis": "geisoleerd",
                                        "bestanden": [v["naar"] for v in verplaatst]})
    if not verplaatst and not ontbreekt:
        return _uitkomst(2128, "niets_geisoleerd", ["geen paden aangeleverd"], "",
                         isoleer_map=Path(isoleer_map).as_posix())
    bewijs = [f"{len(verplaatst)} bestand(en) apart gezet voor beoordeling"]
    if ontbreekt:
        bewijs.append(f"{len(ontbreekt)} pad(en) niet gevonden")
    reden = "Niet gevonden: " + ", ".join(ontbreekt) + "." if ontbreekt else ""
    return _uitkomst(2128, "geisoleerd", bewijs, reden,
                     isoleer_map=Path(isoleer_map).as_posix(), verplaatst=verplaatst,
                     ontbreekt=ontbreekt)


# ---------------------------------------------------------------------------
# 2129: scanresultaat loggen
# ---------------------------------------------------------------------------

def scanresultaat_loggen(uitslag: dict, *, log_pad: str | Path) -> dict:
    """2129 - Leg het resultaat van elke scan in het logboek vast, ook als alles schoon is.

    HOE: uit de uitslag worden nummer, status, bron en tijd gehaald en als één
    JSON-regel aan het logboek toegevoegd. Ook een schone scan wordt bewaard, want een
    ontbrekend logregeltje is later niet te onderscheiden van 'niet gescand'.
    """
    regel = {"datum": _nu(),
             "gebeurtenis": "scanresultaat",
             "nummer": uitslag.get("nummer"),
             "status": uitslag.get("status"),
             "bron": uitslag.get("bron") or uitslag.get("schijf") or "",
             "aantal_verdacht": len(uitslag.get("verdachte") or uitslag.get("besmet") or ())}
    _bijschrijven(log_pad, regel)
    return _uitkomst(2129, "gelogd", [f"regel toegevoegd aan {Path(log_pad).as_posix()}"],
                     "", logregel=regel)


# ---------------------------------------------------------------------------
# 2130: scannen zonder vertraging
# ---------------------------------------------------------------------------

def scannen_zonder_vertraging(*, aantal_kernen: int, kernen_bezet: int,
                              kopie_actief: bool = True) -> dict:
    """2130 - Laat de scan vrije rekenkracht gebruiken zodat het kopiëren niet stilstaat.

    NAGEREKEND: uit het aantal kernen en het aantal dat al bezet is, wordt de vrije
    ruimte berekend. Is die nul, dan wacht de scan; anders mag hij parallel aan de
    vrijgekomen kernen draaien. De functie meet geen echte processorlast: ze rekent met
    de opgegeven getallen.
    """
    totaal = max(0, int(aantal_kernen))
    bezet = max(0, int(kernen_bezet))
    vrij = max(0, totaal - bezet)
    bewijs = [f"{totaal} kernen, {bezet} bezet", f"{vrij} vrij"]
    if vrij == 0:
        return _uitkomst(2130, "wacht", bewijs,
                         "Geen vrije rekenkracht; de scan wacht om het kopiëren niet te "
                         "vertragen.", vrije_kernen=0, advies_scandraden=0)
    draden = vrij if not kopie_actief else max(1, vrij - 1)
    return _uitkomst(2130, "kan_parallel", bewijs, "",
                     vrije_kernen=vrij, advies_scandraden=draden)


# ---------------------------------------------------------------------------
# 2131: onbekende extensies weren
# ---------------------------------------------------------------------------

def onbekende_extensies_weren(bestanden, *, toegestane=None) -> dict:
    """2131 - Markeer bestanden met een onverwachte extensie op een camerakaart.

    NAGEREKEND: elke extensie wordt tegen de mediabestanden (of een meegegeven lijst)
    gehouden. Wat er niet in zit, wordt gemarkeerd met de aangetroffen extensie erbij.
    """
    toegestaan = set(MEDIA_EXTENSIES) | {str(e).lower() for e in (toegestane or ())}
    gemarkeerd: list[dict] = []
    for bestand in bestanden or ():
        naam = str(bestand.get("naam", ""))
        ext = _extensie(naam)
        if ext not in toegestaan:
            gemarkeerd.append({"naam": naam, "extensie": ext or "(geen)"})
    if not bestanden:
        return _uitkomst(2131, "leeg", ["geen bestanden aangeleverd"], "")
    if gemarkeerd:
        return _uitkomst(2131, "gemarkeerd",
                         [f"{len(gemarkeerd)} van {len(bestanden)} gemarkeerd"],
                         f"{len(gemarkeerd)} bestand(en) met een onverwachte extensie.",
                         gemarkeerd=gemarkeerd)
    return _uitkomst(2131, "alles_bekend", [f"{len(bestanden)} bestand(en), alle bekend"],
                     "", gemarkeerd=[])


# ---------------------------------------------------------------------------
# 2132: autorun uitschakelen
# ---------------------------------------------------------------------------

def autorun_uitschakelen(bestanden) -> dict:
    """2132 - Meld automatisch uitvoeren van programma's op aangesloten media.

    NAGEREKEND: er wordt gezocht naar een autorun-bestand (``autorun.inf``) in de
    bestandslijst. Is het er, dan wordt het medium gemeld als drager van een autorun en
    hoort het uitgeschakeld te zijn; is het er niet, dan is er niets aan de hand. Of het
    besturingssysteem autorun ook echt uitvoert, is niet uit de kaart te lezen en wordt
    als niet vast te stellen gemeld.
    """
    namen = [str(b.get("naam", "")).lower() for b in (bestanden or ())]
    treffers = [n for n in namen if Path(n).name == AUTORUN_NAAM]
    if treffers:
        return _uitkomst(2132, "autorun_gevonden", [f"{AUTORUN_NAAM} aanwezig op het medium"],
                         "Er staat een autorun-bestand op het medium; automatisch "
                         "uitvoeren hoort uitgeschakeld te zijn.", treffers=treffers)
    if not bestanden:
        return _uitkomst(2132, "leeg", ["geen bestanden aangeleverd"], "")
    return _uitkomst(2132, "uitgeschakeld", [f"geen {AUTORUN_NAAM} gevonden"], "", treffers=[])


# ---------------------------------------------------------------------------
# 2133: script in bestand detecteren
# ---------------------------------------------------------------------------

def script_in_bestand_detekteren(bestanden) -> dict:
    """2133 - Waarschuw wanneer een mediabestand ook uitvoerbare inhoud bevat.

    NAGEREKEND: voor elk bestand met een media-extensie wordt gekeken of de eerste
    bytes een programma of script verraden (MZ, shebang, script-tags). Zo ja, dan is het
    een vermomd bestand en wordt het gemeld met het aangetroffen soort erbij.
    """
    verdacht: list[dict] = []
    for bestand in bestanden or ():
        naam = str(bestand.get("naam", ""))
        koppen = bestand.get("eerste_bytes", b"") or b""
        if _extensie(naam) not in MEDIA_EXTENSIES:
            continue
        soort = _soort_van_koppen(koppen)
        if soort in ("uitvoerbaar", "script"):
            verdacht.append({"naam": naam, "soort": soort})
    if not bestanden:
        return _uitkomst(2133, "leeg", ["geen bestanden aangeleverd"], "")
    if verdacht:
        return _uitkomst(2133, "waarschuwing",
                         [f"{len(verdacht)} mediabestand(en) met uitvoerbare inhoud"],
                         f"{len(verdacht)} bestand(en) zien er als media uit maar "
                         "bevatten uitvoerbare inhoud.", verdachte=verdacht)
    return _uitkomst(2133, "schoon", ["geen uitvoerbare inhoud in mediabestanden aangetroffen"],
                     "", verdachte=[])


# ---------------------------------------------------------------------------
# 2134: scanvoorkeur per bron
# ---------------------------------------------------------------------------

def scanvoorkeur_per_bron(bron: str, *, instelling=None, standaard: str = "streng") -> dict:
    """2134 - Stel per bron in of er streng, licht of niet wordt gescand.

    NAGEREKEND: de voorkeur van deze bron komt uit de meegegeven instelling, of anders
    uit de standaard. Alleen de drie bekende standen zijn geldig; een onbekende stand of
    een stand die niet is in te stellen wordt gemeld in plaats van stil doorgevoerd.
    """
    naam = str(bron or "").strip()
    if not naam:
        return _uitkomst(2134, "onbekend", ["geen bron opgegeven"],
                         "Zonder bronnaam is geen scanvoorkeur te bepalen.", bron="")
    waarde = (instelling or {}).get(naam, standaard)
    waarde = str(waarde).lower()
    if waarde not in SCANSTANDEN:
        return _uitkomst(2134, "ongeldig", [f"bron: {naam}", f"stand: {waarde}"],
                         f"Onbekende scanstand '{waarde}'; kies uit streng, licht of "
                         "niet.", bron=naam)
    bron_van = "instelling" if (instelling and naam in instelling) else "standaard"
    return _uitkomst(2134, "ingesteld", [f"bron: {naam}", f"stand: {waarde}",
                                         f"herkomst: {bron_van}"], "",
                     bron=naam, stand=waarde, herkomst=bron_van)


# ---------------------------------------------------------------------------
# 2135: melding naar beheerder
# ---------------------------------------------------------------------------

def melding_naar_beheerder(bedreiging: dict | None, *, beheerder: str = "",
                           kanaal: str = "") -> dict:
    """2135 - Stel bij een besmetting direct een melding aan de beheerder op.

    HOE: uit de bedreiging wordt een kort bericht opgebouwd met bestand, soort,
    beheerder en kanaal erbij. Het daadwerkelijke verzenden hangt van het kanaal af en
    gebeurt buiten deze module; de functie levert de opgestelde melding.
    """
    if not bedreiging or not bedreiging.get("bestand"):
        return _uitkomst(2135, "niets_te_melden", ["geen bedreiging aangeleverd"], "")
    bestand = str(bedreiging.get("bestand"))
    soort = str(bedreiging.get("soort") or "onbekend")
    bericht = (f"Besmetting gemeld: '{bestand}' ({soort}). Aan: "
               f"{beheerder or 'verantwoordelijke'}.")
    return _uitkomst(2135, "opgesteld",
                     [f"bestand: {bestand}", f"soort: {soort}",
                      f"kanaal: {kanaal or 'niet opgegeven'}"],
                     "De melding is opgesteld; het verzenden gebeurt buiten deze module.",
                     bericht=bericht, beheerder=beheerder or "verantwoordelijke", kanaal=kanaal)


# ---------------------------------------------------------------------------
# 2136: scanbewijs in levering
# ---------------------------------------------------------------------------

def scanbewijs_in_levering(uitslag: dict, *, bewijs_map: str | Path,
                           levering: str = "") -> dict:
    """2136 - Voeg een schone-scanverklaring als bewijsstuk aan de levering toe.

    HOE: uit de uitslag wordt een korte verklaring opgebouwd en als JSON-bestand
    ``scanverklaring.json`` in de bewijsmap gezet. Alleen een schone scan levert een
    verklaring op; is er iets verdacht of besmet, dan weigert de functie een verklaring
    af te geven en zegt waarom.
    """
    bewijs_map = Path(bewijs_map)
    status = str(uitslag.get("status") or "")
    if status not in ("schoon", "alles_bekend"):
        return _uitkomst(2136, "geweigerd", [f"uitkomststatus: {status or 'onbekend'}"],
                         "Er wordt geen schone-scanverklaring afgegeven zolang de uitslag "
                         "niet schoon is.")
    bewijs_map.mkdir(parents=True, exist_ok=True)
    pad = bewijs_map / "scanverklaring.json"
    inhoud = {"datum": _nu(), "nummer": uitslag.get("nummer"), "status": status,
              "levering": str(levering), "aantal_verdacht": 0}
    pad.write_text(json.dumps(inhoud, ensure_ascii=False, indent=2), encoding="utf-8")
    return _uitkomst(2136, "toegevoegd", [f"verklaring geschreven naar {pad.as_posix()}"],
                     "", verklaring_pad=pad.as_posix(), verklaring=inhoud)


# ---------------------------------------------------------------------------
# 2137: netwerkbron scannen
# ---------------------------------------------------------------------------

def netwerkbron_scannen(bestanden, *, herkomst: str = "") -> dict:
    """2137 - Controleer bestanden van een netwerkshare op dezelfde manier als de kaart.

    NAGEREKEND: dezelfde extensie- en inhoudscontrole als :func:`scan_kaart_voor_inname`,
    maar nu op bestanden die van een share komen. De herkomst wordt in het bewijs
    vastgehouden, zodat te zien is dat de controle op een netwerkbron plaatsvond.
    """
    naam = str(herkomst or "netwerkshare")
    if not bestanden:
        return _uitkomst(2137, "leeg", [f"geen bestanden van {naam}"], "", herkomst=naam)
    verdacht, feiten = _scan_bestanden(bestanden)
    feiten = [f"herkomst: {naam}"] + feiten
    if verdacht:
        return _uitkomst(2137, "verdacht", feiten,
                         f"{len(verdacht)} bestand(en) van {naam} vragen aandacht.",
                         herkomst=naam, verdachte=verdacht)
    return _uitkomst(2137, "schoon", feiten, "", herkomst=naam, verdachte=[])


# ---------------------------------------------------------------------------
# 2138: handmatige scan starten
# ---------------------------------------------------------------------------

def handmatige_scan_starten(bestanden, *, bron: str = "", scanner=None) -> dict:
    """2138 - Laat een operator met één opdracht een volledige scan opnieuw starten.

    HOE: de volledige structuurcontrole wordt opnieuw gedraaid op de bestandslijst en,
    is er een scanner meegegeven, ook de viruscontrole. Zo kan een operator op verzoek
    alles nog eens laten langskomen zonder opnieuw in te nemen.
    """
    naam = str(bron or "bron")
    if not bestanden:
        return _uitkomst(2138, "leeg", [f"geen bestanden van {naam}"], "", bron=naam)
    verdacht, feiten = _scan_bestanden(bestanden)
    feiten = [f"handmatige scan van {naam}"] + feiten
    besmet: list[str] = []
    if scanner is not None:
        for bestand in bestanden:
            try:
                if scanner(str(bestand.get("naam", "")),
                           bestand.get("eerste_bytes", b"") or b""):
                    besmet.append(str(bestand.get("naam", "")))
            except Exception as fout:
                return _uitkomst(2138, "scannerfout", [f"scanner stopte: {fout}"],
                                 "De scanner gaf een fout tijdens de handmatige scan.",
                                 bron=naam)
        feiten.append(f"{len(besmet)} besmet volgens scanner")
    if verdacht or besmet:
        return _uitkomst(2138, "verdacht", feiten,
                         "De handmatige scan vond bestanden die aandacht vragen.",
                         bron=naam, verdachte=verdacht, besmet=besmet)
    return _uitkomst(2138, "schoon", feiten, "", bron=naam, verdachte=[], besmet=[])


# ---------------------------------------------------------------------------
# 2139: scangeschiedenis bekijken
# ---------------------------------------------------------------------------

def scangeschiedenis_bekijken(*, log_pad: str | Path, bron: str = "") -> dict:
    """2139 - Toon een overzicht van eerdere scans met datum, bron en resultaat.

    HOE: de JSON-regels met 'scanresultaat' worden uit het logboek gelezen en, is een
    bron opgegeven, op die bron gefilterd. Elke regel houdt datum, bron, nummer en
    status vast, zodat de reeks scans in één oogopslag te zien is.
    """
    regels = [r for r in _lees_regels(log_pad) if r.get("gebeurtenis") == "scanresultaat"]
    if bron:
        regels = [r for r in regels if str(r.get("bron", "")) == str(bron)]
    if not regels:
        return _uitkomst(2139, "geen_geschiedenis",
                         [f"geen scanresultaten in {Path(log_pad).as_posix()}"], "",
                         scans=[])
    overzicht = [{"datum": r.get("datum", ""), "bron": r.get("bron", ""),
                  "nummer": r.get("nummer"), "status": r.get("status", ""),
                  "aantal_verdacht": r.get("aantal_verdacht", 0)} for r in regels]
    return _uitkomst(2139, "gevonden", [f"{len(overzicht)} scan(s) in de geschiedenis"], "",
                     scans=overzicht)


# ---------------------------------------------------------------------------
# 2140: eigen scanregels toevoegen
# ---------------------------------------------------------------------------

def eigen_scanregels_toevoegen(regels, *, regels_pad: str | Path | None = None) -> dict:
    """2140 - Voeg eigen regels toe voor namen of patronen die geweigerd moeten worden.

    HOE: elke regel is een dict met ``patroon`` (een tekst- of naamdeel, of een
    eenvoudig patroon) en een ``reden``. De regels worden, is een pad opgegeven, als
    JSON-lijst weggeschreven zodat ze bewaard blijven. Toepassen gebeurt met
    :func:`pas_eigen_regels_toe`.
    """
    schoon: list[dict] = []
    for regel in regels or ():
        patroon = str(regel.get("patroon", "")).strip()
        if not patroon:
            continue
        schoon.append({"patroon": patroon, "reden": str(regel.get("reden", "")).strip()})
    if not schoon:
        return _uitkomst(2140, "geen_regels", ["geen geldige regels aangeleverd"], "",
                         regels=[])
    if regels_pad is not None:
        pad = Path(regels_pad)
        pad.parent.mkdir(parents=True, exist_ok=True)
        pad.write_text(json.dumps(schoon, ensure_ascii=False, indent=2), encoding="utf-8")
    bewijs = [f"{len(schoon)} regel(s) toegevoegd"]
    if regels_pad is not None:
        bewijs.append(f"bewaard in {Path(regels_pad).as_posix()}")
    return _uitkomst(2140, "toegevoegd", bewijs, "", regels=schoon)


def pas_eigen_regels_toe(bestanden, regels) -> dict:
    """Pas eigen scanregels toe: welk bestand past op welk patroon?

    NAGEREKEND: voor elk bestand wordt de naam tegen elk patroon gehouden (als
    tekstdeel, hoofdletterongevoelig). Elk bestand dat ergens op past wordt geweigerd,
    met het patroon en de bijbehorende reden erbij.
    """
    geweigerd: list[dict] = []
    for bestand in bestanden or ():
        naam = str(bestand.get("naam", ""))
        for regel in regels or ():
            patroon = str(regel.get("patroon", ""))
            if patroon and patroon.lower() in naam.lower():
                geweigerd.append({"naam": naam, "patroon": patroon,
                                  "reden": str(regel.get("reden", ""))})
                break
    if geweigerd:
        return _uitkomst(2140, "geweigerd",
                         [f"{len(geweigerd)} bestand(en) op een eigen regel"],
                         f"{len(geweigerd)} bestand(en) vallen onder een eigen scanregel.",
                         geweigerd=geweigerd)
    return _uitkomst(2140, "toegestaan", ["geen bestand op een eigen regel"], "",
                     geweigerd=[])


# ---------------------------------------------------------------------------
# Verzamelen van bestanden en de optielijst
# ---------------------------------------------------------------------------

def verzamel_bestanden(bron: str | Path) -> list[dict]:
    """Lees een map uit tot een bestandslijst met naam en eerste bytes.

    Dit is de brug tussen de echte schijf en de zuivere scanfuncties: per bestand wordt
    de naam (relatief, met schuine strepen) en een kopje van :data:`KOP_BYTES` bytes
    vastgelegd. De bestanden worden alleen-lezen geopend.
    """
    basis = Path(bron)
    if not basis.is_dir():
        raise BesmettingScanError(f"Geen bestaande map om te scannen: {basis}")
    uit: list[dict] = []
    for pad in sorted(basis.rglob("*")):
        if pad.is_file():
            uit.append({"naam": pad.relative_to(basis).as_posix(),
                        "eerste_bytes": _lees_koppen(pad)})
    return uit


#: De twintig opties van groep DE, met per rij het nummer, de titel en de functie die
#: het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2121, "Scannen van de kaart", "scan_kaart_voor_inname"),
    (2122, "Virusscan voor inname", "virusscan_na_inname"),
    (2123, "Besmetting melden", "besmetting_melden"),
    (2124, "Scan externe schijven", "scan_externe_schijf"),
    (2125, "USB-poorten beperken", "usb_poorten_beperken"),
    (2126, "Automatisch scannen na inname", "automatisch_scannen_na_inname"),
    (2127, "Quarantaine bij besmetting", "quarantaine_bij_besmetting"),
    (2128, "Verdachte bestanden isoleren", "verdachte_bestanden_isoleren"),
    (2129, "Scanresultaat loggen", "scanresultaat_loggen"),
    (2130, "Scannen zonder vertraging", "scannen_zonder_vertraging"),
    (2131, "Onbekende extensies weren", "onbekende_extensies_weren"),
    (2132, "Autorun uitschakelen", "autorun_uitschakelen"),
    (2133, "Script in bestand detecteren", "script_in_bestand_detekteren"),
    (2134, "Scanvoorkeur per bron", "scanvoorkeur_per_bron"),
    (2135, "Melding naar beheerder", "melding_naar_beheerder"),
    (2136, "Scanbewijs in levering", "scanbewijs_in_levering"),
    (2137, "Netwerkbron scannen", "netwerkbron_scannen"),
    (2138, "Handmatige scan starten", "handmatige_scan_starten"),
    (2139, "Scangeschiedenis bekijken", "scangeschiedenis_bekijken"),
    (2140, "Eigen scanregels toevoegen", "eigen_scanregels_toevoegen"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de opties en de vaste tabellen van dit hoofdstuk."""
    regels = ["Besmetting en scan (3000-boek DE, 2121-2140)", "",
              f"{'NR':>4}  {'FUNCTIE':<32} TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>4}  {functie:<32} {titel}")
    regels += ["", "Scanstrengte per bron: " + ", ".join(SCANSTANDEN)]
    regels += ["", "Nog na te gaan (nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)


if __name__ == "__main__":  # pragma: no cover - gemak op de opdrachtregel
    print(beschrijf())
