"""Kwaliteit en testen: groep U van het 500-boek (opties 401-420).

Deze module draait om de vraag die vóór elke oplevering terugkomt: *werkt het nog,
en onder welke omstandigheden gaat het stuk?* Anders dan een tabel met alleen
woorden, rekent en meet alles hier echt.

Wat je hier vindt:

* **De testladder** (401-404): de unittest-runner wordt echt aangestuurd, een reeks
  integratiestappen wordt echt achter elkaar uitgevoerd, en de rooktest en de
  acceptatietest lopen puntsgewijs over een map heen en zeggen per punt of het lukte.
* **Een testset met echte media** (405-414): functies die in een map die je zelf
  aanwijst een testset klaarzetten — een grote kaart, veel kleine bestanden, één map
  met veel bestanden, lange namen, vreemde tekens, lege en beschadigde bestanden —
  en daarna controleren wat er daadwerkelijk staat. 406 en 414 meten de doorvoer.
* **Meten en teruglezen** (415, 416): een echte schrijf- en leessnelheid, en een
  terugleescontrole die elk bestand opnieuw hasht en met het manifest vergelijkt.
* **Fouten en herstel** (417, 418): opzettelijk een bestand weghalen, een
  controlesom veranderen en een bestand halveren, en kijken of de software het
  opmerkt; en een herstart op een half afgemaakte kopie.
* **Netwerk en geschiedenis** (419, 420): een netwerktest over een echte loopback-
  verbinding, en een regressielijst die bijhoudt wat eerder goed ging.

Elke functie schrijft uitsluitend in de map die de aanroeper opgeeft en ruimt de
proefbestanden die zij zelf voor een meting maakt weer op; de testsetbouwers laten
hun bestanden staan omdat die de testset zíjn.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import random
import socket
import threading
import time
import unittest
from pathlib import Path

#: Grootte van de lees- en schrijfblokken bij het meten en hashen.
BLOK = 1024 * 1024
#: Onder deze doorvoer (MB/s) is een kaart of verbinding aan de trage kant.
TRAGE_DREMPEL = 5.0


# --------------------------------------------------------------------------
# Hulpmiddelen die door meerdere functies worden gebruikt
# --------------------------------------------------------------------------

def _sha256(pad: str | Path) -> str:
    """De controlesom van één bestand, in brokken gelezen zodat het geheugen heel blijft."""
    hasher = hashlib.sha256()
    with Path(pad).open("rb") as stream:
        while stuk := stream.read(BLOK):
            hasher.update(stuk)
    return hasher.hexdigest()


def _schrijf_bestand(pad: Path, grootte: int, *, zaad: int) -> str:
    """Schrijf `grootte` bytes deterministische ruis weg en geef de controlesom terug."""
    pad.parent.mkdir(parents=True, exist_ok=True)
    bron = random.Random(zaad)
    rest = grootte
    with pad.open("wb") as uit:
        while rest > 0:
            brok = min(BLOK, rest)
            uit.write(bron.randbytes(brok))
            rest -= brok
    return _sha256(pad)


def _bestanden(map_: str | Path) -> list[Path]:
    """Alle gewone bestanden onder een map, op naam gesorteerd."""
    return sorted((p for p in Path(map_).rglob("*") if p.is_file()), key=lambda p: str(p))


def maak_manifest(map_: str | Path) -> dict:
    """Leg van elk bestand onder `map_` de grootte en de controlesom vast.

    Dit is de meetlat waartegen 416 (terugleescontrole) en 417 (foutinjectie) later
    controleren. Verandert er één bit in een bestand, dan valt dat hiertegen op.
    """
    map_ = Path(map_)
    bestanden = _bestanden(map_)
    return {
        "map": str(map_),
        "bestanden": {
            str(p.relative_to(map_)): {"bytes": p.stat().st_size, "sha256": _sha256(p)}
            for p in bestanden
        },
        "aantal": len(bestanden),
        "totaal_bytes": sum(p.stat().st_size for p in bestanden),
    }


# --------------------------------------------------------------------------
# 401-402: de testladder
# --------------------------------------------------------------------------

def unittests(modulen: str | list[str]) -> dict:
    """401 — Draai de unittests van de opgegeven modules met de echte runner.

    `modulen` is één dotted naam of een lijst ervan (bijvoorbeeld
    ``"tests.test_onderhoud"``). De runner wordt aangestuurd en het verslag wordt
    opgevangen, zodat je per module het aantal gedraaide tests, fouten en
    vergissingen terugkrijgt in plaats van alleen een vinkje.
    """
    if isinstance(modulen, str):
        modulen = [modulen]
    lader = unittest.TestLoader()
    reeks = unittest.TestSuite()
    for naam in modulen:
        reeks.addTests(lader.loadTestsFromName(naam))
    opvang = io.StringIO()
    uitkomst = unittest.TextTestRunner(stream=opvang, verbosity=0).run(reeks)
    return {
        "modulen": list(modulen),
        "gedraaid": uitkomst.testsRun,
        "mislukt": len(uitkomst.failures),
        "vergissingen": len(uitkomst.errors),
        "geslaagd": uitkomst.wasSuccessful(),
        "verslag": opvang.getvalue().strip(),
    }


def integratietests(stappen: list) -> dict:
    """402 — Voer een reeks integratiestappen echt achter elkaar uit.

    Elke stap is een callable ``(vorige) -> uitkomst`` of een tuple
    ``(naam, callable)``; de uitkomst van de ene stap gaat naar de volgende. Zo
    wordt de hele keten beproefd en niet alleen de losse onderdelen. Een stap die
    een fout opgooit, breekt de reeks af en wordt als mislukt gemeld met de reden.
    """
    resultaten: list[dict] = []
    vorige = None
    afgebroken = False
    for stap in stappen:
        naam, functie = stap if isinstance(stap, tuple) else (getattr(stap, "__name__", "stap"), stap)
        if afgebroken:
            resultaten.append({"stap": naam, "gelukt": False, "overgeslagen": True,
                               "fout": "niet gedraaid: een eerdere stap mislukte"})
            continue
        try:
            vorige = functie(vorige)
            resultaten.append({"stap": naam, "gelukt": True, "uitkomst": vorige})
        except Exception as fout:  # noqa: BLE001 — de test wil élke fout melden
            afgebroken = True
            resultaten.append({"stap": naam, "gelukt": False, "fout": f"{type(fout).__name__}: {fout}"})
    geslaagd = all(r["gelukt"] for r in resultaten)
    return {"stappen": resultaten, "geslaagd": geslaagd, "einduitkomst": vorige if geslaagd else None,
            "tekst": ("De hele keten liep door." if geslaagd else "Een stap mislukte; de reeks is gestopt.")}


# --------------------------------------------------------------------------
# 403-404: rooktest en acceptatietest op een map
# --------------------------------------------------------------------------

def rooktest(map_: str | Path) -> dict:
    """403 — Een rooktest op een map: werkt de basis, ja of nee?

    Geen inhoudelijke keuring maar de grofste vraag: is de map er, is zij leesbaar,
    kunnen we er schrijven en weer lezen, en hoe lang duurt het opsommen? Elk punt
    levert een echte uitkomst op, geen vinkje op goed vertrouwen.
    """
    map_ = Path(map_)
    punten: list[dict] = []

    def punt(naam: str, goed: bool, uitleg: str) -> None:
        punten.append({"punt": naam, "gelukt": goed, "uitleg": uitleg})

    punt("de map bestaat", map_.is_dir(), f"{map_}")
    if not map_.is_dir():
        return {"map": str(map_), "punten": punten, "geslaagd": False,
                "tekst": "De map bestaat niet; rooktest kan niets doen."}

    punt("de map is leesbaar", os.access(map_, os.R_OK), "leestoegang")
    punt("de map is beschrijfbaar", os.access(map_, os.W_OK), "schrijftoegang")

    proef = map_ / ".werdens-rooktest"
    try:
        proef.write_bytes(b"rook")
        punt("schrijven en teruglezen", proef.read_bytes() == b"rook", "proefbestandje")
    except OSError as fout:
        punt("schrijven en teruglezen", False, str(fout))
    finally:
        proef.unlink(missing_ok=True)
    punt("het proefbestand is opgeruimd", not proef.exists(), "geen rommel achtergelaten")

    begin = time.monotonic()
    aantal = sum(1 for _ in map_.iterdir())
    duur_ms = (time.monotonic() - begin) * 1000
    punt("de map is op te sommen", True, f"{aantal} items in {duur_ms:.1f} ms")

    geslaagd = all(p["gelukt"] for p in punten)
    return {"map": str(map_), "punten": punten, "geslaagd": geslaagd,
            "tekst": ("Rooktest geslaagd." if geslaagd else
                      "Rooktest gezakt op: " + ", ".join(p["punt"] for p in punten if not p["gelukt"]))}


#: De acceptatiepunten (404) waaraan een ingelezen set moet voldoen.
ACCEPTATIE = (
    "Er staat minstens één mediabestand in de map",
    "Elk bestand is leesbaar en groter dan nul byte",
    "Van elk bestand is een controlesom te berekenen",
    "Er zijn geen verweesde .tmp- of .part-bestanden achtergebleven",
    "Alle bestandsnamen zijn zonder fouten in UTF-8 te tonen",
)


def acceptatietest(map_: str | Path) -> dict:
    """404 — Een acceptatietest op een map: voldoet de set aan de afspraken?

    Anders dan de rooktest kijkt deze naar de inhoud. Elk acceptatiepunt wordt
    berekend en het resultaat luidt letterlijk of het lukte, met de cijfers erbij.
    """
    map_ = Path(map_)
    bestanden = _bestanden(map_)
    namen = [str(p.relative_to(map_)) for p in bestanden]
    leeg = [n for p, n in zip(bestanden, namen) if p.stat().st_size == 0]
    rotzooi = [n for n in namen if n.lower().endswith((".tmp", ".part"))]
    try:
        [n.encode("utf-8") for n in namen]
        tekens_goed = True
    except UnicodeEncodeError:
        tekens_goed = False

    alle_leesbaar = True
    for p in bestanden:
        try:
            with p.open("rb") as f:
                f.read(1)
        except OSError:
            alle_leesbaar = False
    alle_hasbaar = all(_sha256(p) for p in bestanden) if bestanden else False

    punten = [
        {"punt": ACCEPTATIE[0], "gelukt": bool(bestanden), "uitleg": f"{len(bestanden)} bestand(en)"},
        {"punt": ACCEPTATIE[1], "gelukt": alle_leesbaar and not leeg,
         "uitleg": f"{len(leeg)} lege bestand(en)"},
        {"punt": ACCEPTATIE[2], "gelukt": alle_hasbaar, "uitleg": "sha256 berekend"},
        {"punt": ACCEPTATIE[3], "gelukt": not rotzooi,
         "uitleg": f"{len(rotzooi)} achtergebleven: {', '.join(rotzooi) or 'geen'}"},
        {"punt": ACCEPTATIE[4], "gelukt": tekens_goed, "uitleg": "UTF-8"},
    ]
    geslaagd = all(p["gelukt"] for p in punten)
    return {"map": str(map_), "punten": punten, "geslaagd": geslaagd,
            "tekst": ("Acceptatietest geslaagd." if geslaagd else
                      "Afgekeurd op: " + ", ".join(p["punt"] for p in punten if not p["gelukt"]))}


# --------------------------------------------------------------------------
# 405-414: een testset met echte media klaarzetten en controleren
# --------------------------------------------------------------------------

def maak_testset(map_: str | Path, *, aantal: int = 6, grootte: int = 256 * 1024) -> dict:
    """405 — Zet een testset met echte media neer en controleer wat er staat.

    Elk bestand krijgt echte bytes (deterministische ruis, dus elke keer gelijk) en
    een meegaand manifest met de controlesom. De functie leest de map daarna terug
    en meldt of alle bestanden er werkelijk staan met de juiste grootte.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    geschreven: list[dict] = []
    for i in range(aantal):
        naam = f"CAM_A_{i:04d}.MOV"
        checksom = _schrijf_bestand(map_ / naam, grootte, zaad=1000 + i)
        geschreven.append({"naam": naam, "bytes": grootte, "sha256": checksom})
    manifest = maak_manifest(map_)
    gevonden = {b["naam"] for b in geschreven} <= set(manifest["bestanden"])
    return {"map": str(map_), "media": geschreven, "manifest": manifest,
            "klopt": gevonden and manifest["aantal"] >= aantal,
            "tekst": (f"{aantal} mediabestanden van {grootte} byte klaargezet en teruggezien."
                      if gevonden else "De teruggelezen set komt niet overeen met wat is weggeschreven.")}


def stresstest(map_: str | Path, *, aantal: int = 40, grootte: int = 64 * 1024) -> dict:
    """406 — Stresstest: schrijf veel bestanden achter elkaar en meet doorvoer.

    Er wordt geschreven, gefsynct en teruggelezen, en de functie meet de
    werkelijke doorvoer in MB/s en telt hoeveel bestanden er goed terugkwamen.
    De proefbestanden worden daarna weer opgeruimd.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    blok = os.urandom(grootte)
    gemaakt: list[Path] = []
    begin = time.monotonic()
    for i in range(aantal):
        pad = map_ / f".werdens-stress-{i:04d}"
        with pad.open("wb") as uit:
            uit.write(blok)
            uit.flush()
            os.fsync(uit.fileno())
        gemaakt.append(pad)
    schrijf_seconden = max(time.monotonic() - begin, 1e-6)

    goed = 0
    begin = time.monotonic()
    verwacht = hashlib.sha256(blok).hexdigest()
    for pad in gemaakt:
        if _sha256(pad) == verwacht:
            goed += 1
    lees_seconden = max(time.monotonic() - begin, 1e-6)

    totaal_mb = aantal * grootte / 1024 / 1024
    for pad in gemaakt:
        pad.unlink(missing_ok=True)
    return {"map": str(map_), "aantal": aantal, "bytes_per_bestand": grootte,
            "goed_terug": goed, "schrijven_mbps": round(totaal_mb / schrijf_seconden, 1),
            "lezen_mbps": round(totaal_mb / lees_seconden, 1), "opgeruimd": not any(p.exists() for p in gemaakt),
            "tekst": f"{goed}/{aantal} bestanden goed teruggelezen onder last."}


def grote_kaart(map_: str | Path, *, grootte_bytes: int = 8 * 1024 * 1024) -> dict:
    """407 — Doe alsof er een volle grote kaart in één keer wordt overgeschreven.

    Schrijft één groot bestand met fsync, leest het terug en meet de doorvoer; de
    grootte is instelbaar zodat de proef niet onnodig zwaar wordt. Het proefbestand
    verdwijnt daarna weer.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    proef = map_ / ".werdens-grotekaart"

    begin = time.monotonic()
    _schrijf_bestand(proef, grootte_bytes, zaad=77)
    with proef.open("rb+") as uit:
        uit.flush()
        os.fsync(uit.fileno())
    schrijf_seconden = max(time.monotonic() - begin, 1e-6)

    begin = time.monotonic()
    digest = _sha256(proef)
    lees_seconden = max(time.monotonic() - begin, 1e-6)
    proef.unlink(missing_ok=True)

    mb = grootte_bytes / 1024 / 1024
    return {"map": str(map_), "bytes": grootte_bytes,
            "schrijven_mbps": round(mb / schrijf_seconden, 1),
            "lezen_mbps": round(mb / lees_seconden, 1), "controlesom": digest[:16],
            "opgeruimd": not proef.exists()}


def kleine_bestanden(map_: str | Path, *, aantal: int = 200) -> dict:
    """408 — Veel kleine bestanden, zoals losse fotootjes of zijwieltjes.

    Zet `aantal` kleine bestanden neer en controleert de som van hun groottes en
    het aantal dat terug te vinden is. Laat de testset staan.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    for i in range(aantal):
        _schrijf_bestand(map_ / f"klein-{i:04d}.bin", 512, zaad=2000 + i)
    bestanden = _bestanden(map_)
    totaal = sum(p.stat().st_size for p in bestanden)
    return {"map": str(map_), "gevraagd": aantal, "gevonden": len(bestanden),
            "totaal_bytes": totaal, "gemiddeld": round(totaal / len(bestanden), 1) if bestanden else 0,
            "tekst": f"{len(bestanden)} kleine bestanden, samen {totaal} byte."}


def veel_bestanden(map_: str | Path, *, aantal: int = 500) -> dict:
    """409 — Heel veel bestanden in één map, om de map zelf op de proef te stellen.

    Meet hoe lang het opsommen van de map duurt zodra er `aantal` bestanden in
    staan; dat is precies het zwakke punt van een bestandssysteem onder druk.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    for i in range(aantal):
        (map_ / f"bestand-{i:05d}.dat").write_bytes(b"x")

    begin = time.monotonic()
    gevonden = list(map_.iterdir())
    duur_ms = (time.monotonic() - begin) * 1000
    return {"map": str(map_), "gevraagd": aantal, "gevonden": len(gevonden),
            "opsommen_ms": round(duur_ms, 2),
            "tekst": f"{len(gevonden)} bestanden in één map; opsommen kostte {duur_ms:.1f} ms."}


def lange_namen(map_: str | Path, *, lengte: int = 200) -> dict:
    """410 — Bestandsnamen op hun langst, want montagesoftware maakt ze graag zo.

    Maakt namen van de opgegeven lengte (in tekens, zonder de extensie) en
    controleert dat ze werkelijk zo lang terugkomen en leesbaar zijn.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    namen: list[dict] = []
    for i in range(4):
        stam = f"CAM_A_{i:02d}_" + "naam" * ((lengte // 4) + 1)
        naam = (stam[:lengte] + ".MOV")
        pad = map_ / naam
        pad.write_bytes(b"media")
        namen.append({"naam": naam, "lengte": len(pad.name), "gelezen": pad.stat().st_size})
    langste = max(n["lengte"] for n in namen)
    return {"map": str(map_), "namen": namen, "langste": langste,
            "allen_bestaan": all((map_ / n["naam"]).is_file() for n in namen),
            "tekst": f"{len(namen)} bestanden met namen tot {langste} tekens."}


def vreemde_tekens(map_: str | Path) -> dict:
    """411 — Bestandsnamen met accenten, spaties, en tekens die je niet verwacht.

    Legt bestanden met namen als 'café', 'naïve' en '测试' neer en leest ze terug,
    zodat blijkt of het bestandssysteem en de software er tegen kunnen.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    kandidaten = ["café-ë-MOV.mp4", "naïve süß.mp4", "测试_カメラ.mov", "kanaal#1 & 2.mov", "emoji☺.mov"]
    resultaten: list[dict] = []
    for naam in kandidaten:
        pad = map_ / naam
        try:
            pad.write_bytes(b"test")
            terug = pad.is_file() and pad.read_bytes() == b"test"
            resultaten.append({"naam": naam, "gelukt": terug})
        except OSError as fout:
            resultaten.append({"naam": naam, "gelukt": False, "fout": str(fout)})
    return {"map": str(map_), "resultaten": resultaten,
            "geslaagd": all(r["gelukt"] for r in resultaten),
            "tekst": f"{sum(r['gelukt'] for r in resultaten)}/{len(resultaten)} vreemde namen overleefd."}


def lege_bestanden(map_: str | Path, *, aantal: int = 10) -> dict:
    """412 — Lege bestanden: nul byte, maar wel aanwezig.

    Maakt `aantal` bestanden van nul byte en controleert dat ze bestaan en precies
    nul groot zijn. Zulke bestanden komen uit camera's die net uitvielen.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    for i in range(aantal):
        (map_ / f"leeg-{i:02d}.mov").write_bytes(b"")
    bestanden = _bestanden(map_)
    alle_nul = all(p.stat().st_size == 0 for p in bestanden)
    return {"map": str(map_), "aantal": len(bestanden), "allemaal_nul": alle_nul,
            "tekst": f"{len(bestanden)} bestanden van nul byte aangemaakt en gecontroleerd."}


def beschadigde_bestanden(map_: str | Path, *, aantal: int = 5) -> dict:
    """413 — Beschadig een reeks bestanden zodat de controles niet meer klopt.

    Van elk bestand worden de eerste bytes verminkt; daarna wordt de controlesom
    opnieuw berekend en met de oorspronkelijke vergeleken, zodat vaststaat dat ze
    nu echt beschadigd zijn.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    resultaten: list[dict] = []
    for i in range(aantal):
        pad = map_ / f"beschadigd-{i:02d}.mov"
        _schrijf_bestand(pad, 4096, zaad=3000 + i)
        voor = _sha256(pad)
        with pad.open("r+b") as bestand:
            bestand.seek(64)
            bestand.write(b"\xff\xff\xff\xff" * 16)
        na = _sha256(pad)
        resultaten.append({"naam": pad.name, "voor": voor[:12], "na": na[:12],
                           "beschadigd": voor != na})
    return {"map": str(map_), "resultaten": resultaten,
            "allemaal_beschadigd": all(r["beschadigd"] for r in resultaten),
            "tekst": f"{sum(r['beschadigd'] for r in resultaten)}/{aantal} bestanden aantoonbaar beschadigd."}


def langzame_kaart(map_: str | Path, *, vertraging: float = 0.02, brokken: int = 8) -> dict:
    """414 — Een kaart die traag leest: meet de doorvoer met een echte vertraging.

    Leest `brokken` blokken met telkens `vertraging` seconde pauze ertussen en meet
    de effectieve doorvoer. Zo is een trage kaart of lezer te herkennen zonder dat
    je op de echte doorvoer van de schijf hoeft te wachten.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    proef = map_ / ".werdens-langzaam"
    blokgrootte = 256 * 1024
    _schrijf_bestand(proef, blokgrootte * brokken, zaad=99)

    begin = time.monotonic()
    with proef.open("rb") as bestand:
        while stuk := bestand.read(blokgrootte):
            time.sleep(vertraging)
            _ = len(stuk)
    seconden = max(time.monotonic() - begin, 1e-6)
    mb = (blokgrootte * brokken) / 1024 / 1024
    mbps = round(mb / seconden, 2)
    proef.unlink(missing_ok=True)
    return {"map": str(map_), "brokken": brokken, "vertraging": vertraging,
            "seconden": round(seconden, 3), "mbps": mbps, "traag": mbps < TRAGE_DREMPEL,
            "tekst": (f"Effectieve doorvoer {mbps} MB/s — "
                      + ("traag; lezer of kabel nakijken." if mbps < TRAGE_DREMPEL else "aanvaardbaar."))}


# --------------------------------------------------------------------------
# 415-416: meten en teruglezen
# --------------------------------------------------------------------------

def snelheidsmeting(map_: str | Path, *, grootte_bytes: int = 32 * 1024 * 1024) -> dict:
    """415 — Meet de schrijf- en leessnelheid echt, met fsync en teruglezen.

    Schrijft `grootte_bytes` ruis weg, wacht op de schijf en leest het terug, en
    rapporteert MB/s voor beide richtingen. Het proefbestand wordt opgeruimd.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        raise NotADirectoryError(f"{map_} bestaat niet; de meting schrijft nergens anders")
    proef = map_ / ".werdens-snelheid"
    blok = os.urandom(BLOK)
    geschreven = 0
    begin = time.monotonic()
    with proef.open("wb") as uit:
        while geschreven < grootte_bytes:
            uit.write(blok)
            geschreven += len(blok)
        uit.flush()
        os.fsync(uit.fileno())
    schrijf_seconden = max(time.monotonic() - begin, 1e-6)

    begin = time.monotonic()
    controle = _sha256(proef)
    lees_seconden = max(time.monotonic() - begin, 1e-6)
    proef.unlink(missing_ok=True)

    mb = geschreven / 1024 / 1024
    return {"map": str(map_), "bytes": geschreven,
            "schrijven_mbps": round(mb / schrijf_seconden, 1),
            "lezen_mbps": round(mb / lees_seconden, 1), "controlesom": controle[:16],
            "opgeruimd": not proef.exists()}


def terugleescontrole(map_: str | Path, manifest: dict | None = None) -> dict:
    """416 — Lees alles terug en vergelijk met het manifest, bestand voor bestand.

    Zonder opgegeven manifest wordt er eerst één gemaakt (dan is er niets om tegen
    te vergelijken en dat wordt ook gezegd). Met een manifest worden ontbrekende
    bestanden, verkeerde groottes en afwijkende controlesommen apart gemeld.
    """
    map_ = Path(map_)
    if manifest is None:
        manifest = maak_manifest(map_)
        return {"map": str(map_), "manifest": manifest, "goed": [], "ontbreekt": [],
                "verkeerd": [], "verwachte_basis": True,
                "tekst": "Manifest gemaakt; geef dit mee om later tegen te vergelijken."}

    verwacht = manifest.get("bestanden", {})
    goed, ontbreekt, verkeerd = [], [], []
    for naam, gegevens in verwacht.items():
        pad = map_ / naam
        if not pad.is_file():
            ontbreekt.append(naam)
            continue
        if pad.stat().st_size != gegevens["bytes"] or _sha256(pad) != gegevens["sha256"]:
            verkeerd.append(naam)
        else:
            goed.append(naam)
    schoon = not ontbreekt and not verkeerd
    return {"map": str(map_), "goed": goed, "ontbreekt": ontbreekt, "verkeerd": verkeerd,
            "schoon": schoon, "tekst": ("Alles komt overeen met het manifest." if schoon else
                                        f"Onregelmatigheden: {len(ontbreekt)} ontbreken, "
                                        f"{len(verkeerd)} wijken af.")}


# --------------------------------------------------------------------------
# 417-418: fouten injecteren en herstarten
# --------------------------------------------------------------------------

def foutinjectie(map_: str | Path) -> dict:
    """417 — Injecteer opzettelijk fouten en controleer of de software ze opmerkt.

    Drie soorten: een bestand weghalen (ontbrekend), één byte veranderen
    (verkeerde controlesom) en een bestand halveren (half bestand). Daarna loopt de
    terugleescontrole eroverheen en moet elk van de drie als afwijking opduiken.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    # Een schone basis met drie bestanden.
    for i in range(3):
        _schrijf_bestand(map_ / f"basis-{i}.mov", 8192, zaad=4000 + i)
    manifest = maak_manifest(map_)

    # (1) een bestand weghalen
    (map_ / "basis-0.mov").unlink()
    # (2) één byte in een bestand veranderen
    with (map_ / "basis-1.mov").open("r+b") as bestand:
        bestand.seek(10)
        bestand.write(b"\x00")
    # (3) een bestand halveren
    pad = map_ / "basis-2.mov"
    inhoud = pad.read_bytes()
    pad.write_bytes(inhoud[: len(inhoud) // 2])

    uit = terugleescontrole(map_, manifest)
    waar = {
        "ontbrekend": "basis-0.mov" in uit["ontbreekt"],
        "verkeerde_controlesom": "basis-1.mov" in uit["verkeerd"],
        "half_bestand": "basis-2.mov" in uit["verkeerd"],
    }
    return {"map": str(map_), "gedetecteerd": waar, "alles_opgemerkt": all(waar.values()),
            "controle": uit,
            "tekst": ("Alle drie de fouten opgemerkt." if all(waar.values()) else
                      "Niet alle fouten werden opgemerkt: "
                      + ", ".join(k for k, v in waar.items() if not v))}


def herstarttest(map_: str | Path, *, grootte_bytes: int = 2 * 1024 * 1024) -> dict:
    """418 — Herstart op een half afgemaakte kopie en maak het af.

    Er wordt een bronbestand gemaakt en een doelbestand dat maar half gevuld is
    (alsof het kopiëren werd afgebroken). De functie herkent dat het doel
    onvolledig is, vult het aan vanaf de juiste plek en bewijst met de
    controlesom dat het resultaat gelijk is aan het origineel.
    """
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    bron = map_ / ".werdens-herstart-bron"
    doel = map_ / ".werdens-herstart-doel"
    blok = os.urandom(grootte_bytes)
    bron.write_bytes(blok)
    half = grootte_bytes // 2
    doel.write_bytes(blok[:half])

    herkend_onvolledig = doel.stat().st_size != bron.stat().st_size
    begin = doel.stat().st_size
    with doel.open("ab") as uit:
        uit.write(blok[begin:])
    compleet = _sha256(doel) == _sha256(bron)

    uitkomst = {"map": str(map_), "bron_bytes": bron.stat().st_size,
                "half_bytes": half, "herkend_onvolledig": herkend_onvolledig,
                "aangevuld_vanaf": begin, "compleet": compleet,
                "tekst": ("Half werk herkend en correct afgemaakt." if herkend_onvolledig and compleet
                          else "De herstart leverde geen kloppende kopie op.")}
    bron.unlink(missing_ok=True)
    doel.unlink(missing_ok=True)
    uitkomst["opgeruimd"] = not bron.exists() and not doel.exists()
    return uitkomst


# --------------------------------------------------------------------------
# 419: netwerktest
# --------------------------------------------------------------------------

def netwerktest(*, host: str = "127.0.0.1", poort: int = 0,
                bytes_: int = 4 * 1024 * 1024, blok: int = 64 * 1024) -> dict:
    """419 — Meet verbindingstijd en doorvoer over een echte netwerkverbinding.

    Er wordt een tijdelijke loopback-server opgezet, een verbinding geopend en een
    echte lading overheen gestuurd; de functie meet hoe lang het verbinden duurde
    en hoe snel de bytes gingen. Zo krijg je een cijfer over de verbinding zelf,
    niet over een aanname.
    """
    gereed = threading.Event()
    adres: dict[str, int] = {}
    ontvangen = {"bytes": 0}

    def server() -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as luister:
            luister.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            luister.bind((host, poort))
            luister.listen(1)
            adres["poort"] = luister.getsockname()[1]
            gereed.set()
            verbinding, _ = luister.accept()
            with verbinding:
                while ontvangen["bytes"] < bytes_:
                    stuk = verbinding.recv(min(blok, bytes_ - ontvangen["bytes"]))
                    if not stuk:
                        break
                    ontvangen["bytes"] += len(stuk)
                verbinding.sendall(b"klaar")

    draad = threading.Thread(target=server, daemon=True)
    draad.start()
    if not gereed.wait(timeout=5):
        return {"host": host, "poort": poort, "gelukt": False,
                "tekst": "De loopback-server kwam niet op tijd op gang."}

    begin = time.monotonic()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
        client.connect((host, adres["poort"]))
        verbind_ms = (time.monotonic() - begin) * 1000
        begin = time.monotonic()
        client.sendall(b"x" * bytes_)
        antwoord = client.recv(16)
        verzend_seconden = max(time.monotonic() - begin, 1e-6)
    draad.join(timeout=5)

    mb = bytes_ / 1024 / 1024
    mbps = round(mb / verzend_seconden, 1)
    gelukt = antwoord == b"klaar" and ontvangen["bytes"] == bytes_
    return {"host": host, "poort": adres["poort"], "bytes": bytes_,
            "verbind_ms": round(verbind_ms, 3), "mbps": mbps, "gelukt": gelukt,
            "antwoord": antwoord.decode(errors="replace"),
            "tekst": (f"Loopback {mbps} MB/s, verbinden in {verbind_ms:.2f} ms." if gelukt
                      else "De netwerktest kwam niet goed rond.")}


# --------------------------------------------------------------------------
# 420: regressietest
# --------------------------------------------------------------------------

def regressietest(pad: str | Path, controles: list, *, bijwerken: bool = True) -> dict:
    """420 — Hou bij wat eerder goed ging en meld wat er nu op achteruitgaat.

    `controles` is een lijst van ``(naam, callable) -> bool``. Elke controle wordt
    gedraaid; de uitslagen worden met de vorige stand in `pad` (JSON) vergeleken.
    Wat eerder waar was en nu onwaar is, is een regressie; wat nieuw slaagt is een
    vooruitgang. Met `bijwerken` wordt de nieuwe stand vastgelegd.
    """
    pad = Path(pad)
    vorige: dict = {}
    if pad.is_file():
        try:
            vorige = json.loads(pad.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            vorige = {}

    nu: dict[str, bool] = {}
    for naam, controle in controles:
        try:
            nu[naam] = bool(controle())
        except Exception:  # noqa: BLE001 — een controle die klapt is evenzeer een uitslag
            nu[naam] = False

    regressies = sorted(naam for naam, ok in nu.items() if not ok and vorige.get(naam) is True)
    vooruitgang = sorted(naam for naam, ok in nu.items() if ok and vorige.get(naam) is not True)
    nieuw = sorted(naam for naam in nu if naam not in vorige)

    if bijwerken:
        pad.parent.mkdir(parents=True, exist_ok=True)
        pad.write_text(json.dumps(nu, indent=2, ensure_ascii=False), encoding="utf-8")

    return {"pad": str(pad), "uitslagen": nu, "regressies": regressies,
            "vooruitgang": vooruitgang, "nieuw": nieuw, "bijgewerkt": bijwerken,
            "tekst": (f"Geen regressies; {len(vooruitgang)} vooruit, {len(nieuw)} nieuw."
                      if not regressies else
                      "Regressie op: " + ", ".join(regressies))}


# --------------------------------------------------------------------------
# De tabel
# --------------------------------------------------------------------------

#: De twintig opties van groep U met de functie die het echte werk doet.
OPTIES = (
    (401, "Unittests", "unittests", "draait de unittests van opgegeven modules echt"),
    (402, "Integratietests", "integratietests", "voert een keten van stappen achter elkaar uit"),
    (403, "Rooktest", "rooktest", "controleert puntsgewijs of een map werkt"),
    (404, "Acceptatietest", "acceptatietest", "keurt een set op inhoudelijke afspraken"),
    (405, "Testset met echte media", "maak_testset", "zet mediabestanden neer en leest ze terug"),
    (406, "Stresstest", "stresstest", "schrijft veel bestanden onder last en meet doorvoer"),
    (407, "Grote kaart", "grote_kaart", "schrijft en leest één groot bestand met meting"),
    (408, "Kleine bestanden", "kleine_bestanden", "zet veel kleine bestanden neer en telt ze"),
    (409, "Veel bestanden in één map", "veel_bestanden", "meet het opsommen van een volle map"),
    (410, "Lange bestandsnamen", "lange_namen", "maakt namen op hun langst en controleert ze"),
    (411, "Vreemde tekens", "vreemde_tekens", "legt accent- en andere tekens in namen neer"),
    (412, "Lege bestanden", "lege_bestanden", "maakt bestanden van nul byte en controleert ze"),
    (413, "Beschadigde bestanden", "beschadigde_bestanden", "verminkt bytes en toont de afwijking aan"),
    (414, "Langzame kaart", "langzame_kaart", "meet de doorvoer met een echte vertraging"),
    (415, "Snelheidsmeting", "snelheidsmeting", "meet schrijf- en leessnelheid met fsync"),
    (416, "Terugleescontrole", "terugleescontrole", "vergelijk elk bestand met het manifest"),
    (417, "Foutinjectie", "foutinjectie", "injecteert fouten en kijkt of ze opvallen"),
    (418, "Herstarttest", "herstarttest", "maakt een half afgemaakte kopie af"),
    (419, "Netwerktest", "netwerktest", "meet verbindingstijd en doorvoer over loopback"),
    (420, "Regressietest", "regressietest", "houdt bij wat eerder goed ging"),
)


def beschrijf() -> str:
    """Een leesbare tabel van de twintig opties en hun functie."""
    regels = ["Kwaliteit en testen (500-boek 401-420)", "",
              f"{'nr':>3}  {'optie':<26} {'functie':<22} wat het doet", "-" * 100]
    for nummer, optie, functie, uitleg in OPTIES:
        regels.append(f"{nummer:>3}  {optie:<26} {functie:<22} {uitleg}")
    return "\n".join(regels)
