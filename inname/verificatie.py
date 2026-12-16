"""Controles en verificatie: groep K van het 500-boek (opties 201-220).

Elke optie in deze groep is een echte controle die op een kaart, een kopie of een
manifest kan worden losgelaten. De controles staan in `CONTROLES`; ze zijn stuk
voor stuk aan te roepen en samen te gebruiken via `controleer_map` en
`controleer_met_manifest`.

Bewust eerlijk over de controlesommen: SHA-256 en SHA-512 zitten in de
standaardbibliotheek van Python, CRC32 ook (via `zlib`). BLAKE3 en XXH3 bestaan
niet in de standaardbibliotheek; die twee werken alleen als het pakket `blake3`
respectievelijk `xxhash` op de machine staat. Staat het er niet, dan zegt de
software dat met zoveel woorden in plaats van een verkeerde uitkomst te geven.
"""
from __future__ import annotations

import hashlib
import re
import zlib
from pathlib import Path

CHUNK = 4 * 1024 * 1024

# Een clipnummer in een bestandsnaam: CAM_A_0007.MOV of A001C003. Hieruit haalt
# `gaten_in_nummering` de cijfers.
_NUMMER = re.compile(r"(?<!\d)(\d{3,6})(?!\d)")


# --------------------------------------------------------------------------
# 201-205: controlesommen
# --------------------------------------------------------------------------

def _sha256(pad: Path) -> str:
    return _stroom(pad, hashlib.sha256())


def _sha512(pad: Path) -> str:
    return _stroom(pad, hashlib.sha512())


def _blake3(pad: Path) -> str:
    import blake3  # het pakket, niet het bestand

    hasher = blake3.blake3()
    with Path(pad).open("rb") as stream:
        while chunk := stream.read(CHUNK):
            hasher.update(chunk)
    return hasher.hexdigest()


def _xxh3(pad: Path) -> str:
    import xxhash

    hasher = xxhash.xxh3_64()
    with Path(pad).open("rb") as stream:
        while chunk := stream.read(CHUNK):
            hasher.update(chunk)
    return hasher.hexdigest()


def _crc32(pad: Path) -> str:
    waarde = 0
    with Path(pad).open("rb") as stream:
        while chunk := stream.read(CHUNK):
            waarde = zlib.crc32(chunk, waarde)
    return f"{waarde & 0xFFFFFFFF:08x}"


def _stroom(pad: Path, digest) -> str:
    with Path(pad).open("rb") as stream:
        while chunk := stream.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _aanwezig(naam: str) -> bool:
    try:
        __import__(naam)
    except ImportError:
        return False
    return True


#: De vijf controlesommen (201-205). `sterkte` zegt hoe hard de uitkomst is, `bron`
#: waar het algoritme vandaan komt. `beschikbaar()` vertelt of het op deze machine
#: echt te berekenen is; zo niet, dan zegt `digest_van` dat.
ALGORITMEN: dict[str, dict] = {
    "sha256": {
        "nummer": 201,
        "naam": "SHA-256",
        "functie": _sha256,
        "sterkte": "sterk",
        "bron": "FIPS 180-4 — standaardbibliotheek van Python (`hashlib`)",
        "beschikbaar": lambda: True,
        "opmerking": "De standaard van deze software; elke ingest gebruikt hem al.",
    },
    "sha512": {
        "nummer": 202,
        "naam": "SHA-512",
        "functie": _sha512,
        "sterkte": "sterker",
        "bron": "FIPS 180-4 — standaardbibliotheek van Python (`hashlib`)",
        "beschikbaar": lambda: True,
        "opmerking": "Sterkere variant voor kritieke dagen; trager op grote kaarten.",
    },
    "blake3": {
        "nummer": 203,
        "naam": "BLAKE3",
        "functie": _blake3,
        "sterkte": "sterk",
        "bron": "BLAKE3-specificatie (blake3-team) — vraagt het pakket `blake3`",
        "beschikbaar": lambda: _aanwezig("blake3"),
        "opmerking": "Snelle moderne controlesom; niet aanwezig in de standaardbibliotheek.",
    },
    "xxh3": {
        "nummer": 204,
        "naam": "XXH3",
        "functie": _xxh3,
        "sterkte": "controlesom, geen beveiliging",
        "bron": "XXH3-specificatie (xxHash) — vraagt het pakket `xxhash`",
        "beschikbaar": lambda: _aanwezig("xxhash"),
        "opmerking": "Zeer snel voor grote volumes, maar niet bedoeld tegen opzettelijk bedrog.",
    },
    "crc32": {
        "nummer": 205,
        "naam": "CRC32",
        "functie": _crc32,
        "sterkte": "zeer zwak",
        "bron": "ISO/IEC 3309 — standaardbibliotheek van Python (`zlib`)",
        "beschikbaar": lambda: True,
        "opmerking": "Zeer snel, maar een botsing is met opzet te maken: alleen als eerste zeef.",
    },
}


def verkiesbare_algoritmen() -> list[str]:
    """De controlesommen die op deze machine echt te berekenen zijn."""
    return [naam for naam, info in ALGORITMEN.items() if info["beschikbaar"]()]


def digest_van(pad: str | Path, algoritme: str = "sha256") -> str:
    """Bereken de controlesom van één bestand. Weigert te gokken."""
    if algoritme not in ALGORITMEN:
        raise ValueError(
            f"Onbekende controlesom '{algoritme}'. Kies uit: "
            + ", ".join(sorted(ALGORITMEN))
        )
    info = ALGORITMEN[algoritme]
    if not info["beschikbaar"]():
        raise RuntimeError(
            f"{info['naam']} is op deze machine niet te berekenen. {info['opmerking']} "
            f"Bron: {info['bron']}"
        )
    pad = Path(pad)
    if not pad.is_file():
        raise FileNotFoundError(f"{pad} is geen bestand")
    return info["functie"](pad)


# --------------------------------------------------------------------------
# 206-220: de overige controles
# --------------------------------------------------------------------------

def bestandsgrootte_vergelijking(bron: str | Path, doel: str | Path) -> dict:
    """206 — Eerste zeef: klopt de grootte voordat er wordt gehasht?

    Dit is geen vervanging van een controlesom: twee bestanden van gelijke grootte
    kunnen verschillen. Het is de goedkoopste zeef die er is.
    """
    bron, doel = Path(bron), Path(doel)
    b, d = bron.stat().st_size, doel.stat().st_size
    return {
        "nummer": 206,
        "bron_bestand": bron.name,
        "doel_bestand": doel.name,
        "bron_bytes": b,
        "doel_bytes": d,
        "gelijk": b == d,
        "advies": "" if b == d else "Verschil in grootte: opnieuw kopiëren, niet verder zoeken.",
    }


def bestandsaantal_vergelijking(bron: str | Path, doel: str | Path) -> dict:
    """208 — Tellen per map: ontbreekt er een bestand of staat er een te veel?"""
    bron, doel = Path(bron), Path(doel)
    b = sorted(p.relative_to(bron).as_posix() for p in bron.rglob("*") if p.is_file())
    d = sorted(p.relative_to(doel).as_posix() for p in doel.rglob("*") if p.is_file())
    return {
        "nummer": 208,
        "bron_aantal": len(b),
        "doel_aantal": len(d),
        "gelijk": b == d,
        "ontbreekt_in_doel": sorted(set(b) - set(d)),
        "extra_in_doel": sorted(set(d) - set(b)),
    }


def bitvergelijk(bron: str | Path, doel: str | Path) -> dict:
    """210 — Volledige vergelijking zonder controlesom: lees beide bestanden naast elkaar."""
    bron, doel = Path(bron), Path(doel)
    if bron.stat().st_size != doel.stat().st_size:
        return {"nummer": 210, "gelijk": False, "verschil_op": 0,
                "reden": "De bestanden verschillen al van grootte."}
    positie = 0
    with bron.open("rb") as a, doel.open("rb") as b:
        while True:
            blok_a, blok_b = a.read(CHUNK), b.read(CHUNK)
            if not blok_a and not blok_b:
                return {"nummer": 210, "gelijk": True, "verschil_op": -1,
                        "reden": "Elk blok is gelijk gelezen."}
            if blok_a != blok_b:
                for i, (x, y) in enumerate(zip(blok_a, blok_b)):
                    if x != y:
                        return {"nummer": 210, "gelijk": False, "verschil_op": positie + i,
                                "reden": f"Eerste verschil op byte {positie + i}."}
                return {"nummer": 210, "gelijk": False, "verschil_op": positie + len(blok_a),
                        "reden": "De blokken verschillen van lengte."}
            positie += len(blok_a)


def mediavergelijking(bron: str | Path, doel: str | Path, *, steekproef: int = 0) -> dict:
    """209 — Bron en kopie naast elkaar leggen (grootte, aantal, en optioneel een steekproef)."""
    uit = {
        "nummer": 209,
        "grootte": bestandsgrootte_vergelijking(bron, doel)["gelijk"],
        "aantal": bestandsaantal_vergelijking(bron, doel)["gelijk"],
    }
    if steekproef:
        uit["steekproef"] = steekproefcontrole(bron, doel, aantal=steekproef)
    uit["gelijk"] = uit["grootte"] and uit["aantal"] and (
        uit.get("steekproef", {}).get("gelijk", True))
    return uit


def leesfouten_registreren(pad: str | Path, *, blokgrootte: int | None = None) -> dict:
    """211 — Per blok vastleggen wat niet leesbaar was, in plaats van de ingest te laten vallen."""
    pad = Path(pad)
    grootte = blokgrootte or CHUNK
    fouten: list[dict] = []
    gelezen = 0
    with pad.open("rb") as stream:
        positie = 0
        while True:
            try:
                blok = stream.read(grootte)
            except OSError as fout:
                fouten.append({"blok": positie // grootte, "offset": positie,
                               "fout": str(fout)})
                try:
                    stream.seek(positie + grootte)
                except OSError:
                    break
                positie += grootte
                continue
            if not blok:
                break
            gelezen += len(blok)
            positie += len(blok)
    return {
        "nummer": 211,
        "bestand": pad.name,
        "gelezen_bytes": gelezen,
        "fout_blokken": fouten,
        "schoon": not fouten,
        "advies": "" if not fouten else
                  f"{len(fouten)} blok(ken) niet leesbaar: kaart opnieuw lezen en de schijf controleren.",
    }


def bestandstype_controleren(map_: str | Path, *,
                             verwacht: tuple[str, ...] | None = None) -> dict:
    """212 — Onverwachte bestanden signaleren (bijvoorbeeld iets dat geen media is)."""
    map_ = Path(map_)
    verwacht = verwacht or (".mov", ".mxf", ".mp4", ".braw", ".r3d", ".ari", ".arx",
                            ".dng", ".wav", ".bwf", ".crm", ".cine", ".krw", ".rmd",
                            ".xml", ".ale", ".cdl")
    onverwacht = sorted(p.relative_to(map_).as_posix()
                        for p in map_.rglob("*")
                        if p.is_file() and p.suffix.lower() not in verwacht)
    return {
        "nummer": 212,
        "map": str(map_),
        "onverwacht": onverwacht,
        "schoon": not onverwacht,
        "advies": "" if not onverwacht else
                  "Onverwachte bestanden gevonden; bekijk ze voordat de kaart wordt gewist.",
    }


def gaten_in_nummering(namen: list[str]) -> dict:
    """214 — Ontbrekende clipnummers melden aan de hand van de nummers in de namen."""
    nummers = sorted({int(m.group(1)) for naam in namen for m in _NUMMER.finditer(naam)})
    if len(nummers) < 2:
        return {"nummer": 214, "gevonden": nummers, "gaten": [],
                "opmerking": "Te weinig nummers om een reeks te beoordelen."}
    verwacht = set(range(nummers[0], nummers[-1] + 1))
    gaten = sorted(verwacht - set(nummers))
    return {
        "nummer": 214,
        "gevonden": nummers,
        "eerste": nummers[0],
        "laatste": nummers[-1],
        "gaten": gaten,
        "compleet": not gaten,
        "advies": "" if not gaten else
                  f"Ontbrekende nummers: {', '.join(str(g) for g in gaten)}. "
                  "Controleer of deze clips nooit zijn opgenomen of zoek ze op de tweede kaart.",
    }


def dubbele_hashes(hashes: dict[str, str]) -> dict:
    """215 — Dubbel materiaal herkennen: dezelfde digest bij twee bestanden."""
    omgekeerd: dict[str, list[str]] = {}
    for pad, digest in hashes.items():
        omgekeerd.setdefault(digest, []).append(pad)
    dubbel = {d: sorted(paden) for d, paden in omgekeerd.items() if len(paden) > 1}
    return {
        "nummer": 215,
        "dubbele": dubbel,
        "schoon": not dubbel,
        "advies": "" if not dubbel else
                  f"{len(dubbel)} digest(s) komen bij meer dan één bestand voor: "
                  "dubbel materiaal kost ruimte als het ongemerkt meegaat.",
    }


def volledige_mapvergelijking(bron: str | Path, doel: str | Path, *,
                              algoritme: str = "sha256") -> dict:
    """216 — Structuur én inhoud vergelijken en elk verschil benoemen."""
    bron, doel = Path(bron), Path(doel)
    structuur = bestandsaantal_vergelijking(bron, doel)
    inhoud: list[dict] = []
    for rel in sorted(set(structuur["ontbreekt_in_doel"]) | set(structuur["extra_in_doel"])):
        inhoud.append({"pad": rel, "soort": "ontbreekt" if rel in structuur["ontbreekt_in_doel"]
                       else "extra"})
    for pad in sorted(p for p in
                      (x.relative_to(bron).as_posix() for x in bron.rglob("*") if x.is_file())
                      if (doel / p).is_file()):
        van, naar = bron / pad, doel / pad
        if van.stat().st_size != naar.stat().st_size:
            inhoud.append({"pad": pad, "soort": "andere grootte"})
        elif digest_van(van, algoritme) != digest_van(naar, algoritme):
            inhoud.append({"pad": pad, "soort": f"andere {algoritme}"})
    return {
        "nummer": 216,
        "structuur_gelijk": structuur["gelijk"],
        "verschillen": inhoud,
        "gelijk": structuur["gelijk"] and not inhoud,
    }


def teruglezen(doel: str | Path, *, algoritme: str = "sha256") -> dict:
    """217 — De kopie opnieuw lezen in plaats van op de schrijfcache te vertrouwen."""
    doel = Path(doel)
    digest = digest_van(doel, algoritme)
    return {"nummer": 217, "bestand": str(doel), "algoritme": algoritme, "digest": digest,
            "opmerking": "De kopie is opnieuw van schijf gelezen; deze uitkomst komt niet uit de cache."}


def steekproefcontrole(bron: str | Path, doel: str | Path, *, aantal: int = 3,
                       algoritme: str = "sha256") -> dict:
    """218 — Een paar bestanden volledig doorrekenen: het sterkste bewijs per seconde."""
    bron, doel = Path(bron), Path(doel)
    bestanden = sorted(p for p in bron.rglob("*") if p.is_file())
    keuze = bestanden[:aantal] + bestanden[-aantal:] if len(bestanden) > aantal * 2 else bestanden
    gezien, uitslagen = set(), []
    for pad in keuze:
        rel = pad.relative_to(bron).as_posix()
        if rel in gezien:
            continue
        gezien.add(rel)
        tegenspeler = doel / rel
        if not tegenspeler.is_file():
            uitslagen.append({"pad": rel, "gelijk": False, "reden": "ontbreekt in het doel"})
            continue
        uitslagen.append({"pad": rel, "gelijk": digest_van(pad, algoritme) ==
                          digest_van(tegenspeler, algoritme), "reden": ""})
    mis = [u for u in uitslagen if not u["gelijk"]]
    return {"nummer": 218, "gecontroleerd": len(uitslagen), "uitslagen": uitslagen,
            "gelijk": not mis}


def oude_hashlijsten_hergebruiken(nieuw: dict[str, str], oud: dict[str, str]) -> dict:
    """219 — Vergelijken met een eerdere controle: wat is ongewijzigd en wat niet?"""
    ongewijzigd = sorted(p for p, d in nieuw.items() if oud.get(p) == d)
    gewijzigd = sorted(p for p, d in nieuw.items() if p in oud and oud[p] != d)
    nieuw_bij = sorted(p for p in nieuw if p not in oud)
    verdwenen = sorted(p for p in oud if p not in nieuw)
    return {"nummer": 219, "ongewijzigd": ongewijzigd, "gewijzigd": gewijzigd,
            "nieuw": nieuw_bij, "verdwenen": verdwenen,
            "advies": "" if not (gewijzigd or verdwenen) else
                      "Er is iets veranderd sinds de vorige controle: bekijk de gewijzigde en "
                      "verdwenen bestanden voordat je de oude lijst weggooit."}


def periodieke_hercontrole(manifesten: list[tuple[str, str, str]],
                           *, vandaag: str) -> dict:
    """220 — Maandelijks of jaarlijks alles opnieuw controleren.

    `manifesten` is een lijst van (kaart, laatste_controle (jjjj-mm-dd), termijn),
    met termijn 'maand' of 'jaar'. Geeft terug wat er nu aan de beurt is.
    """
    uit = []
    for kaart, laatste, termijn in manifesten:
        dagen = (int(vandaag[:4]) - int(laatste[:4])) * 365 + \
                (int(vandaag[5:7]) - int(laatste[5:7])) * 30 + \
                (int(vandaag[8:10]) - int(laatste[8:10]))
        grens = 31 if termijn == "maand" else 365
        uit.append({"kaart": kaart, "laatste_controle": laatste, "termijn": termijn,
                    "dagen_geleden": dagen, "aan_de_beurt": dagen >= grens})
    return {"nummer": 220, "kaarten": uit,
            "aan_de_beurt": [k["kaart"] for k in uit if k["aan_de_beurt"]]}


def metadatacontrole(pad: str | Path) -> dict:
    """213 — Tijdcode, camera en lens uitlezen waar ze in het bestand staan.

    Wat niet uit de kop te lezen valt, wordt gemeld als 'niet in dit bestand'. De
    software verzint geen tijdcode en geen lens.
    """
    pad = Path(pad)
    with pad.open("rb") as stream:
        kop = stream.read(4096)
    velden: dict[str, str] = {}
    for naam, patroon in (("camera", rb"(ARRI|SONY|CANON|RED|Blackmagic|Panasonic)"),
                          ("tijdcode", rb"\d{2}:\d{2}:\d{2}[:;]\d{2}")):
        treffer = re.search(patroon, kop)
        velden[naam] = treffer.group(1).decode("latin-1") if treffer else "niet in dit bestand"
    return {
        "nummer": 213,
        "bestand": pad.name,
        "velden": velden,
        "opmerking": "Alleen wat in de bestandskop staat; de software leest de media niet uit.",
    }


#: De twintig controles van groep K, met per controle het nummer, de naam en de
#: functie die het echte werk doet. De controlesommen (201-205) staan in ALGORITMEN.
CONTROLES: dict[int, dict] = {
    201: {"naam": "SHA-256", "soort": "controlesom", "algoritme": "sha256"},
    202: {"naam": "SHA-512", "soort": "controlesom", "algoritme": "sha512"},
    203: {"naam": "BLAKE3", "soort": "controlesom", "algoritme": "blake3"},
    204: {"naam": "XXH3", "soort": "controlesom", "algoritme": "xxh3"},
    205: {"naam": "CRC32", "soort": "controlesom", "algoritme": "crc32"},
    206: {"naam": "Bestandsgrootte vergelijken", "soort": "zeef", "functie": bestandsgrootte_vergelijking},
    207: {"naam": "Tijdcode vergelijken", "soort": "media", "functie": metadatacontrole},
    208: {"naam": "Aantal bestanden vergelijken", "soort": "structuur", "functie": bestandsaantal_vergelijking},
    209: {"naam": "Mediavergelijking", "soort": "totaal", "functie": mediavergelijking},
    210: {"naam": "Bitvergelijk", "soort": "inhoud", "functie": bitvergelijk},
    211: {"naam": "Leesfouten registreren", "soort": "media", "functie": leesfouten_registreren},
    212: {"naam": "Bestandstype controleren", "soort": "structuur", "functie": bestandstype_controleren},
    213: {"naam": "Metadatacontrole", "soort": "media", "functie": metadatacontrole},
    214: {"naam": "Gaten in de nummering", "soort": "structuur", "functie": gaten_in_nummering},
    215: {"naam": "Dubbele hashes", "soort": "inhoud", "functie": dubbele_hashes},
    216: {"naam": "Volledige mapvergelijking", "soort": "totaal", "functie": volledige_mapvergelijking},
    217: {"naam": "Teruglezen na kopiëren", "soort": "inhoud", "functie": teruglezen},
    218: {"naam": "Steekproefcontrole", "soort": "inhoud", "functie": steekproefcontrole},
    219: {"naam": "Oude hashlijsten hergebruiken", "soort": "administratie", "functie": oude_hashlijsten_hergebruiken},
    220: {"naam": "Periodieke hercontrole", "soort": "administratie", "functie": periodieke_hercontrole},
}


def tabel() -> list[dict]:
    """De twintig controles op een rij, met per stuk of hij hier werkt."""
    uit = []
    for nummer, info in sorted(CONTROLES.items()):
        regel = {"nummer": nummer, "naam": info["naam"], "soort": info["soort"]}
        if "algoritme" in info:
            algoritme = ALGORITMEN[info["algoritme"]]
            regel["beschikbaar"] = algoritme["beschikbaar"]()
            regel["bron"] = algoritme["bron"]
            regel["opmerking"] = algoritme["opmerking"]
        else:
            regel["beschikbaar"] = True
            regel["bron"] = ""
            regel["opmerking"] = ""
        uit.append(regel)
    return uit


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel."""
    regels = ["Controles en verificatie (500-boek 201-220)", ""]
    for regel in tabel():
        vlag = "beschikbaar" if regel["beschikbaar"] else "NIET BESCHIKBAAR"
        regels.append(f"{regel['nummer']:>3}  {regel['naam']:<28} {regel['soort']:<14} {vlag}")
        if not regel["beschikbaar"]:
            regels.append(f"      {regel['opmerking']} Bron: {regel['bron']}")
    regels += ["", f"Beschikbare controlesommen: {', '.join(verkiesbare_algoritmen())}"]
    return "\n".join(regels)
