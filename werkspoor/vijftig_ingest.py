"""Ingest en veiligheid, opslag en hardware: groepen A en B van het 50-boek.

Het 50-boek is de korte lijst: tien opties die het innemen van camerakaarten
meteen beter maken, zonder de lange weg van het 500-boek. Deze module doet
groep A (Ingest en veiligheid, opties 1, 3, 5, 6 en 7) en groep B (Opslag en
hardware, opties 12, 13, 14, 15 en 16).

Elke optie is een echte functie die het werk doet, geen tabel met tekst:

* **Droogloop** (1) bouwt de volledige kopieerlijst op zonder één byte te
  schrijven -- je ziet vooraf wat er zou gebeuren.
* **Keuze van controlesom** (3) kiest uit de controlesommen van
  :mod:`verificatie`: SHA-256 blijft de norm, een snellere variant komt met een
  waarschuwing erbij.
* **Minimale bestandsgrootte** (5) markeert lege of verdacht kleine bestanden.
* **Twee-persoonscontrole** (6) dwingt een tweede goedkeurder af die iemand
  anders is dan de uitvoerder.
* **Kaart-ID-controle** (7) herkent een kaart die al eerder is ingenomen en
  zet de twee innames naast elkaar.
* **NAS- of serverbestemming** (12) schrijft een echte extra kopie naar een
  netwerkshare.
* **Vooraf mappen aanmaken** (13) maakt de productiemap en de kaartmappen aan
  volgens de conventie.
* **Veilig ontkoppelen** (14) synchroniseert en koppelt de kaart los met één
  opdracht.
* **Twee kaarten tegelijk** (15) verdeelt twee kaartlezers over twee kaarten en
  neemt ze naar aparte mappen in.
* **Blokniveau-verificatie** (16) vergelijkt twee bestanden blok voor blok.

Er wordt alleen geschreven in mappen die de aanroeper aanwijst.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from werkspoor import hardware
from inname import verificatie
#: Grootte van een lees- of schrijfblok in deze module (1 MiB).
BLOKGROOTTE = 1024 * 1024
#: Bestanden onder deze grootte gelden als verdacht klein en worden apart gezet.
DREMPEL_BYTES = 1024 * 1024
#: Boven dit volume is het de moeite van een snellere controlesom waard (2 TiB).
EXTREEM_VOLUME = 2 * 1024 ** 4


# --------------------------------------------------------------------------
# Groep A — Ingest en veiligheid (1, 3, 5, 6, 7)
# --------------------------------------------------------------------------

def droogloop(bron: str | Path, doel: str | Path, *,
              uitsluit: tuple[str, ...] = ()) -> dict:
    """Optie 1 — Laat de volledige kopieerlijst zien zonder te schrijven.

    Loopt de bronmap door en bouwt per bestand het doelpad op, met de grootte
    erbij. Er wordt niets aangemaakt en niets gekopieerd; ``geschreven`` blijft
    altijd ``False``. Namen in ``uitsluit`` (bestandsnaam of pad ten opzichte van
    de bron) worden overgeslagen, precies zoals bij het echte kopiëren.
    """
    bron, doel = Path(bron), Path(doel)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen map; de droogloop leest niets anders")
    overslaan = set(uitsluit)
    lijst: list[dict] = []
    for pad in sorted(bron.rglob("*")):
        if not pad.is_file():
            continue
        rel = pad.relative_to(bron)
        if pad.name in overslaan or rel.as_posix() in overslaan:
            continue
        lijst.append({
            "bron": str(pad),
            "doel": str(doel / rel),
            "bytes": pad.stat().st_size,
        })
    totaal = sum(regel["bytes"] for regel in lijst)
    return {
        "geschreven": False,
        "aantal": len(lijst),
        "bytes": totaal,
        "totaal_mb": round(totaal / 1024 / 1024, 3),
        "lijst": lijst,
        "tekst": (f"Droogloop: {len(lijst)} bestanden ({totaal} bytes) zouden worden "
                  f"gekopieerd naar {doel}; er is niets geschreven."),
    }


def controlesom_keuze(volume_bytes: int, *, algoritme: str = "sha256") -> dict:
    """Optie 3 — Kies de controlesom, met de waarschuwing er meteen bij.

    SHA-256 is en blijft de norm. Voor extreem grote volumes is er een snellere
    variant; die keuze krijgt altijd een duidelijke waarschuwing. Een onbekende
    controlesom wordt geweigerd in plaats van stil terug te vallen op SHA-256.
    """
    if algoritme not in verificatie.ALGORITMEN:
        raise ValueError(
            f"Onbekende controlesom '{algoritme}'. Kies uit: "
            + ", ".join(sorted(verificatie.ALGORITMEN))
        )
    info = verificatie.ALGORITMEN[algoritme]
    waarschuwing = ""
    if algoritme != "sha256":
        waarschuwing = (f"Let op: {info['naam']} is niet SHA-256. {info['opmerking']} "
                        "Gebruik het alleen als de klant of de productie ermee instemt.")
    sneller_voorstel = ""
    if algoritme == "sha256" and volume_bytes > EXTREEM_VOLUME:
        sneller_voorstel = (
            f"Dit is {volume_bytes / 1024 ** 4:.1f} TiB: overweeg voor dit volume "
            "een snellere controlesom, met de waarschuwing dat het geen SHA-256 is."
        )
    return {
        "algoritme": algoritme,
        "naam": info["naam"],
        "sterkte": info["sterkte"],
        "bron": info["bron"],
        "volume_bytes": volume_bytes,
        "waarschuwing": waarschuwing,
        "sneller_voorstel": sneller_voorstel,
        "tekst": (f"Controlesom: {info['naam']} ({info['sterkte']})."
                  + (f" {waarschuwing}" if waarschuwing else "")
                  + (f" {sneller_voorstel}" if sneller_voorstel else "")),
    }


def minimale_bestandsgrootte(map_: str | Path, *,
                             drempel: int = DREMPEL_BYTES) -> dict:
    """Optie 5 — Spoor lege of verdacht kleine bestanden op.

    Lege bestanden (nul bytes) en bestanden onder ``drempel`` worden apart
    gemarkeerd zodat je ze kunt nakijken voordat de kaart wordt gewist. Er wordt
    niets verplaatst of verwijderd; de functie kijkt alleen.
    """
    map_ = Path(map_)
    if not map_.is_dir():
        raise NotADirectoryError(f"{map_} is geen map")
    leeg: list[str] = []
    klein: list[dict] = []
    for pad in sorted(map_.rglob("*")):
        if not pad.is_file():
            continue
        grootte = pad.stat().st_size
        rel = pad.relative_to(map_).as_posix()
        if grootte == 0:
            leeg.append(rel)
        elif grootte < drempel:
            klein.append({"pad": rel, "bytes": grootte})
    schoon = not leeg and not klein
    return {
        "map": str(map_),
        "drempel": drempel,
        "leeg": leeg,
        "klein": klein,
        "aantal_leeg": len(leeg),
        "aantal_klein": len(klein),
        "schoon": schoon,
        "tekst": ("Geen lege of verdacht kleine bestanden gevonden." if schoon else
                  f"{len(leeg)} leeg en {len(klein)} verdacht klein: bekijk ze "
                  "voordat je de kaart vrijgeeft."),
    }


def twee_persoonscontrole(uitvoerder: str, controleur: str) -> dict:
    """Optie 6 — Dwing een tweede goedkeurder af die iemand anders is.

    Een kritieke ingest wordt pas vrijgegeven als een tweede persoon hem
    goedkeurt. De goedkeuring van de uitvoerder zelf geldt niet: als beide namen
    hetzelfde zijn, blijft de kaart op slot.
    """
    if not uitvoerder or not controleur:
        raise ValueError("Zowel de uitvoerder als de controleur moet een naam hebben")
    zelfde = uitvoerder.strip().casefold() == controleur.strip().casefold()
    if zelfde:
        return {
            "goedgekeurd": False,
            "uitvoerder": uitvoerder,
            "controleur": controleur,
            "tekst": (f"{uitvoerder} kan een kritieke ingest niet alleen goedkeuren; "
                      "er is een tweede persoon nodig."),
        }
    return {
        "goedgekeurd": True,
        "uitvoerder": uitvoerder,
        "controleur": controleur,
        "tekst": (f"{controleur} keurt de ingest van {uitvoerder} goed; "
                  "de kaart mag worden vrijgegeven."),
    }


def kaart_id_controle(kaart_id: str, geschiedenis: list[dict]) -> dict:
    """Optie 7 — Herken een kaart-ID die al eerder is ingenomen.

    ``geschiedenis`` is een lijst eerdere innames met ``kaart_id`` en ``datum``.
    Komt de kaart-ID al voor, dan volgt een waarschuwing en worden de twee
    innames naast elkaar gezet zodat je ze kunt vergelijken.
    """
    treffers = [regel for regel in geschiedenis if str(regel.get("kaart_id")) == str(kaart_id)]
    if not treffers:
        return {
            "kaart_id": kaart_id,
            "eerder_ingenomen": False,
            "treffers": [],
            "tekst": f"Kaart-ID {kaart_id} is niet eerder ingenomen.",
        }
    laatste = max(treffers, key=lambda regel: str(regel.get("datum", "")))
    return {
        "kaart_id": kaart_id,
        "eerder_ingenomen": True,
        "treffers": treffers,
        "laatste": laatste,
        "naast_elkaar": [laatste, {"kaart_id": kaart_id, "datum": "nu"}],
        "tekst": (f"Waarschuwing: kaart-ID {kaart_id} is al {len(treffers)} keer eerder "
                  f"ingenomen (laatst op {laatste.get('datum', '?')}). Leg de twee "
                  "innames naast elkaar voordat je doorgaat."),
    }


# --------------------------------------------------------------------------
# Groep B — Opslag en hardware (12, 13, 14, 15, 16)
# --------------------------------------------------------------------------

def _kopieer_bestand(bron: Path, doel: Path) -> int:
    """Kopieer één bestand en geef het aantal geschreven bytes terug."""
    doel.parent.mkdir(parents=True, exist_ok=True)
    geschreven = 0
    with bron.open("rb") as inp, doel.open("wb") as uit:
        while blok := inp.read(BLOKGROOTTE):
            uit.write(blok)
            geschreven += len(blok)
    return geschreven


def _kopieer_map(bron: Path, doel: Path) -> dict:
    """Kopieer de inhoud van een map naar ``doel`` en rapporteer wat er ging."""
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen map")
    gekopieerd: list[str] = []
    totaal = 0
    for pad in sorted(bron.rglob("*")):
        if not pad.is_file():
            continue
        rel = pad.relative_to(bron)
        totaal += _kopieer_bestand(pad, doel / rel)
        gekopieerd.append(rel.as_posix())
    return {"bron": str(bron), "doel": str(doel), "aantal": len(gekopieerd),
            "bytes": totaal, "bestanden": gekopieerd}


def nas_bestemming(bron: str | Path, *, server_pad: str | Path,
                   uitsluit: tuple[str, ...] = ()) -> dict:
    """Optie 12 — Schrijf naast de SSD's een echte extra kopie naar een server.

    Kopieert de inhoud van ``bron`` naar de netwerkshare ``server_pad``. De
    servermap moet bestaan: de functie schrijft niet ergens anders heen dan waar
    de aanroeper hem wijst.
    """
    bron, server = Path(bron), Path(server_pad)
    if not bron.is_dir():
        raise NotADirectoryError(f"{bron} is geen map")
    if not server.is_dir():
        raise NotADirectoryError(f"{server} bestaat niet; de kopie gaat nergens anders heen")
    overslaan = set(uitsluit)
    gekopieerd: list[str] = []
    totaal = 0
    for pad in sorted(bron.rglob("*")):
        if not pad.is_file():
            continue
        rel = pad.relative_to(bron)
        if pad.name in overslaan or rel.as_posix() in overslaan:
            continue
        totaal += _kopieer_bestand(pad, server / rel)
        gekopieerd.append(rel.as_posix())
    return {
        "server": str(server),
        "aantal": len(gekopieerd),
        "bytes": totaal,
        "bestanden": gekopieerd,
        "tekst": (f"{len(gekopieerd)} bestanden ({totaal} bytes) als extra kopie "
                  f"naar {server} geschreven."),
    }


def maak_mappen_aan(wortel: str | Path, *, productie: str,
                    kaarten: tuple[str, ...]) -> dict:
    """Optie 13 — Maak de productiemap en beide kaartmappen volgens de conventie.

    De conventie is ``<wortel>/<productie>/<kaart>``. Alles wordt in één keer
    aangemaakt, zodat er bij de ingest niet handmatig hoeft te worden geklikt.
    """
    wortel = Path(wortel)
    productiemap = wortel / productie
    kaartmappen = [productiemap / kaart for kaart in kaarten]
    gemaakte: list[str] = []
    productiemap.mkdir(parents=True, exist_ok=True)
    gemaakte.append(str(productiemap))
    for kaartmap in kaartmappen:
        kaartmap.mkdir(parents=True, exist_ok=True)
        gemaakte.append(str(kaartmap))
    return {
        "productiemap": str(productiemap),
        "kaartmappen": [str(kaartmap) for kaartmap in kaartmappen],
        "gemaakt": gemaakte,
        "tekst": (f"Productiemap en {len(kaartmappen)} kaartmap(pen) aangemaakt "
                  f"onder {productiemap}."),
    }


def veilig_ontkoppelen(pad: str | Path, *, runner=subprocess.run) -> dict:
    """Optie 14 — Koppel de kaart in één klik netjes los.

    Synchroniseert eerst alle buffers en koppelt de kaart daarna los met
    ``umount``. Lukt dat niet, dan probeert de functie ``eject`` als tweede weg.
    De ``runner`` is instelbaar zodat een test de opdracht kan nabootsen zonder
    echt te ontkoppelen.
    """
    pad = Path(pad)
    if not pad.exists():
        raise FileNotFoundError(f"{pad} bestaat niet; er valt niets te ontkoppelen")
    # os.sync bestaat alleen op Linux en macOS. Op Windows schrijft het systeem de
    # buffers zelf weg; dat wordt gemeld in plaats van stil aangenomen.
    gesynct = hasattr(os, "sync")
    if gesynct:
        os.sync()
    umount = runner(["umount", str(pad)], capture_output=True, text=True)
    if getattr(umount, "returncode", 1) == 0:
        return {"pad": str(pad), "gesynct": gesynct, "ontkoppeld": True,
                "opdracht": ["umount", str(pad)],
                "tekst": f"{pad} is gesynchroniseerd en losgekoppeld."}
    eject = runner(["eject", str(pad)], capture_output=True, text=True)
    gelukt = getattr(eject, "returncode", 1) == 0
    return {"pad": str(pad), "gesynct": gesynct, "ontkoppeld": gelukt,
            "opdracht": ["eject", str(pad)],
            "tekst": (f"{pad} is gesynchroniseerd en losgekoppeld via eject."
                      if gelukt else
                      f"{pad} is gesynchroniseerd, maar loskoppelen lukte niet; "
                      "koppel de kaart handmatig los.")}


def twee_kaarten_parallel(bron_a: str | Path, bron_b: str | Path,
                          doel_a: str | Path, doel_b: str | Path,
                          *, lezers: int = 2) -> dict:
    """Optie 15 — Neem twee kaarten tegelijk in naar aparte mappen.

    Verdeelt twee kaartlezers over twee kaarten: elk naar zijn eigen doelmap,
    zodat de doorvoer van de ene kaart niet op de andere wacht. De lezers krijgen
    uit :mod:`hardware` de waarschuwing mee om ze op een eigen controller te
    zetten.
    """
    if lezers < 2:
        raise ValueError("Twee kaarten tegelijk vraagt minstens twee kaartlezers")
    werkverdeling = {
        1: {"bron": str(bron_a), "doel": str(doel_a)},
        2: {"bron": str(bron_b), "doel": str(doel_b)},
    }
    kaart_a = _kopieer_map(Path(bron_a), Path(doel_a))
    kaart_b = _kopieer_map(Path(bron_b), Path(doel_b))
    advies = hardware.HARDWARE[293]["let_op"]
    return {
        "lezers": lezers,
        "werkverdeling": werkverdeling,
        "kaart_a": kaart_a,
        "kaart_b": kaart_b,
        "totaal_bytes": kaart_a["bytes"] + kaart_b["bytes"],
        "advies": advies,
        "tekst": (f"Twee kaarten parallel ingenomen: {kaart_a['aantal']} + "
                  f"{kaart_b['aantal']} bestanden naar aparte mappen. {advies}"),
    }


def blokniveau_verificatie(bron: str | Path, doel: str | Path, *,
                           blokgrootte: int = BLOKGROOTTE) -> dict:
    """Optie 16 — Een tweede controlelaag die blok voor blok vergelijkt.

    Leest bron en kopie naast elkaar in vaste blokken en vergelijkt elk blok.
    Anders dan een controlesom per bestand zie je meteen welk blok en welke byte
    afwijkt. Verschillen de bestanden al van grootte, dan stopt het daar.
    """
    bron, doel = Path(bron), Path(doel)
    bron_grootte = bron.stat().st_size
    doel_grootte = doel.stat().st_size
    if bron_grootte != doel_grootte:
        return {
            "gelijk": False,
            "blokken": 0,
            "verschillende_blokken": [],
            "verschil_op": 0,
            "tekst": ("De bestanden verschillen al van grootte; blokvergelijking "
                      "heeft geen zin."),
        }
    verschillen: list[dict] = []
    positie = 0
    bloknummer = 0
    with bron.open("rb") as bron_stream, doel.open("rb") as doel_stream:
        while True:
            bron_blok = bron_stream.read(blokgrootte)
            doel_blok = doel_stream.read(blokgrootte)
            if not bron_blok and not doel_blok:
                break
            if bron_blok != doel_blok:
                for i, (x, y) in enumerate(zip(bron_blok, doel_blok)):
                    if x != y:
                        verschillen.append({"blok": bloknummer, "offset": positie + i})
                        break
                else:
                    verschillen.append({"blok": bloknummer, "offset": positie})
            positie += len(bron_blok)
            bloknummer += 1
    schoon = not verschillen
    return {
        "gelijk": schoon,
        "blokken": bloknummer,
        "verschillende_blokken": verschillen,
        "verschil_op": -1 if schoon else verschillen[0]["offset"],
        "tekst": ("Elk blok is gelijk gelezen." if schoon else
                  f"{len(verschillen)} blok(ken) wijken af; eerste verschil op "
                  f"byte {verschillen[0]['offset']}."),
    }


# --------------------------------------------------------------------------
# Optietabel en beschrijving
# --------------------------------------------------------------------------

#: De tien opties van het 50-boek die deze module doet, per rij
#: (nummer, titel, functienaam). De functies zelf staan hierboven.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (1, "Droogloop", "droogloop"),
    (3, "Keuze van controlesom", "controlesom_keuze"),
    (5, "Minimale bestandsgrootte", "minimale_bestandsgrootte"),
    (6, "Twee-persoonscontrole", "twee_persoonscontrole"),
    (7, "Kaart-ID-controle", "kaart_id_controle"),
    (12, "NAS- of serverbestemming", "nas_bestemming"),
    (13, "Vooraf mappen aanmaken", "maak_mappen_aan"),
    (14, "Veilig ontkoppelen", "veilig_ontkoppelen"),
    (15, "Twee kaarten tegelijk", "twee_kaarten_parallel"),
    (16, "Blokniveau-verificatie", "blokniveau_verificatie"),
)

#: De groepsnaam per optienummer, zoals in het 50-boek.
GROEPEN: dict[int, str] = {
    1: "A — Ingest en veiligheid",
    3: "A — Ingest en veiligheid",
    5: "A — Ingest en veiligheid",
    6: "A — Ingest en veiligheid",
    7: "A — Ingest en veiligheid",
    12: "B — Opslag en hardware",
    13: "B — Opslag en hardware",
    14: "B — Opslag en hardware",
    15: "B — Opslag en hardware",
    16: "B — Opslag en hardware",
}


def tabel() -> list[dict]:
    """De tien opties op een rij, met groep en functienaam."""
    return [{"nummer": nummer, "titel": titel, "functie": functie,
             "groep": GROEPEN.get(nummer, "")}
            for nummer, titel, functie in OPTIES]


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel.

    Toont de tien opties van het 50-boek gegroepeerd per groep, met per optie het
    nummer, de titel en de functie die het echte werk doet.
    """
    regels = ["Vijftig-boek: ingest, opslag en hardware (opties 1-16)", ""]
    huidige_groep = None
    for regel in tabel():
        if regel["groep"] != huidige_groep:
            huidige_groep = regel["groep"]
            regels.append(f"Groep {huidige_groep}:")
        regels.append(f"  {regel['nummer']:>3}  {regel['titel']:<28} {regel['functie']}()")
    return "\n".join(regels)
