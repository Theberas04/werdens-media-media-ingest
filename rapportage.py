"""Rapporten over wat er is opgeslagen: per maand, jaar, klant, productie of kaart.

De bron is altijd het manifest van een gecontroleerde kopie. Er wordt niets
bijgehouden naast de opleveringen zelf: dit leest de mappen die je opgeeft en
telt wat er werkelijk staat. Ontbreekt een klantnaam in een manifest van vóór
deze versie, dan komt die oplevering onder "zonder klant" en zegt het rapport
dat er ook bij — een rapport dat verzint wie de klant was, is erger dan een gat.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

MANIFEST = "WERDENS_MEDIA_SHA256.json"
ZONDER_KLANT = "zonder klant"


def _moment(iso: object) -> datetime | None:
    try:
        moment = datetime.fromisoformat(str(iso))
    except (TypeError, ValueError):
        return None
    return moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment


def lees_oplevering(pad: str | Path) -> dict:
    """Lees één gecontroleerde kopie (de map met het manifest erin)."""
    map_ = Path(pad)
    bestand = map_ / MANIFEST
    if not bestand.is_file():
        raise ValueError(f"Geen {MANIFEST} in {map_}")
    try:
        inhoud = json.loads(bestand.read_text(encoding="utf-8"))
    except json.JSONDecodeError as fout:
        raise ValueError(f"Onleesbaar manifest in {map_}: {fout}") from fout
    bestanden = [item for item in inhoud.get("files", []) if isinstance(item, dict)]
    return {
        "map": str(map_),
        "klant": str(inhoud.get("client") or "").strip() or ZONDER_KLANT,
        "productie": str(inhoud.get("shoot_label") or inhoud.get("shoot") or "").strip(),
        "kaart": str(inhoud.get("card_id") or "").strip(),
        "moment": _moment(inhoud.get("created_utc")),
        "bestanden": len(bestanden),
        "bytes": sum(int(item.get("size") or 0) for item in bestanden),
        "overgeslagen": len(inhoud.get("skipped_files") or []),
        "mislukt": len(inhoud.get("failed_files") or []),
    }


def verzamel(mappen: list[str | Path], *, ondiep: bool = True) -> list[dict]:
    """Zoek alle opleveringen onder de opgegeven mappen.

    ``ondiep`` leest de map zelf en één niveau eronder; dat dekt de indeling
    ``SSD-A/Productie/Kaart`` zonder een hele schijf rond te lopen.
    """
    gevonden: list[dict] = []
    gezien: set[str] = set()
    for wortel in mappen:
        basis = Path(wortel).expanduser()
        if not basis.is_dir():
            raise ValueError(f"Geen bestaande map: {basis}")
        kandidaten = [basis] if (basis / MANIFEST).is_file() else []
        if ondiep:
            kandidaten += [p for p in sorted(basis.glob("*/*")) if (p / MANIFEST).is_file()]
        kandidaten += [p for p in sorted(basis.rglob(MANIFEST)) if p.name == MANIFEST]
        for pad in kandidaten:
            map_ = pad if pad.is_dir() else pad.parent
            if str(map_) in gezien:
                continue
            gezien.add(str(map_))
            try:
                gevonden.append(lees_oplevering(map_))
            except ValueError:
                continue
    return sorted(gevonden, key=lambda o: (o["moment"] or datetime.min.replace(tzinfo=timezone.utc),
                                           o["map"]))


def per_maand(opleveringen: list[dict]) -> dict[str, list[dict]]:
    groepen: dict[str, list[dict]] = {}
    for oplevering in opleveringen:
        sleutel = oplevering["moment"].strftime("%Y-%m") if oplevering["moment"] else "onbekend"
        groepen.setdefault(sleutel, []).append(oplevering)
    return dict(sorted(groepen.items()))


def per_jaar(opleveringen: list[dict]) -> dict[str, list[dict]]:
    groepen: dict[str, list[dict]] = {}
    for oplevering in opleveringen:
        sleutel = oplevering["moment"].strftime("%Y") if oplevering["moment"] else "onbekend"
        groepen.setdefault(sleutel, []).append(oplevering)
    return dict(sorted(groepen.items()))


def per_klant(opleveringen: list[dict]) -> dict[str, list[dict]]:
    groepen: dict[str, list[dict]] = {}
    for oplevering in opleveringen:
        groepen.setdefault(oplevering["klant"], []).append(oplevering)
    return dict(sorted(groepen.items(), key=lambda kv: (-len(kv[1]), kv[0].lower())))


def per_productie(opleveringen: list[dict]) -> dict[str, list[dict]]:
    groepen: dict[str, list[dict]] = {}
    for oplevering in opleveringen:
        groepen.setdefault(oplevering["productie"] or "zonder productienaam", []).append(oplevering)
    return dict(sorted(groepen.items()))


def per_kaart(opleveringen: list[dict]) -> dict[str, list[dict]]:
    groepen: dict[str, list[dict]] = {}
    for oplevering in opleveringen:
        groepen.setdefault(oplevering["kaart"] or "zonder kaartnummer", []).append(oplevering)
    return dict(sorted(groepen.items()))


def omvang(aantal: int) -> str:
    waarde = float(aantal or 0)
    for eenheid in ("B", "kB", "MB", "GB", "TB", "PB"):
        if waarde < 1024 or eenheid == "PB":
            return f"{int(waarde)} B" if eenheid == "B" else f"{waarde:.1f} {eenheid}"
        waarde /= 1024
    return f"{waarde:.1f} PB"


def totalen(opleveringen: list[dict]) -> dict:
    momenten = [o["moment"] for o in opleveringen if o["moment"]]
    return {
        "opleveringen": len(opleveringen),
        "bestanden": sum(o["bestanden"] for o in opleveringen),
        "bytes": sum(o["bytes"] for o in opleveringen),
        "kaarten": len({o["kaart"] for o in opleveringen if o["kaart"]}),
        "klanten": len({o["klant"] for o in opleveringen if o["klant"] != ZONDER_KLANT}),
        "zonder_klant": len([o for o in opleveringen if o["klant"] == ZONDER_KLANT]),
        "overgeslagen": sum(o["overgeslagen"] for o in opleveringen),
        "mislukt": sum(o["mislukt"] for o in opleveringen),
        "eerste": min(momenten).astimezone().strftime("%d-%m-%Y") if momenten else "",
        "laatste": max(momenten).astimezone().strftime("%d-%m-%Y") if momenten else "",
    }


def _regel(oplevering: dict) -> str:
    moment = oplevering["moment"].astimezone().strftime("%d-%m-%Y") if oplevering["moment"] else "onbekend"
    return (f"| {moment} | {oplevering['klant']} | {oplevering['productie'] or '—'} | "
            f"{oplevering['kaart'] or '—'} | {oplevering['bestanden']} | {omvang(oplevering['bytes'])} | "
            f"{oplevering['map']} |")


def rapport_markdown(titel: str, opleveringen: list[dict], *,
                     bron: str = "", opmerking: str = "") -> str:
    """Een rapport als markdown: kop, totalen, en per groep de opleveringen."""
    cijfers = totalen(opleveringen)
    regels = [
        f"# {titel}",
        "",
        f"Gemaakt op {datetime.now().astimezone().strftime('%d-%m-%Y %H:%M')}"
        + (f" · bron: {bron}" if bron else ""),
        "",
    ]
    if opmerking:
        regels += [f"> {opmerking}", ""]
    if not opleveringen:
        regels += ["Geen opleveringen gevonden.", ""]
        return "\n".join(regels)
    regels += [
        f"- Opleveringen: **{cijfers['opleveringen']}**",
        f"- Bestanden: **{cijfers['bestanden']}**",
        f"- Samen: **{omvang(cijfers['bytes'])}**",
        f"- Kaarten: **{cijfers['kaarten']}**",
        f"- Klanten: **{cijfers['klanten']}**"
        + (f" (plus {cijfers['zonder_klant']} zonder klantnaam in het manifest)" if cijfers["zonder_klant"] else ""),
        f"- Periode: **{cijfers['eerste']} – {cijfers['laatste']}**",
    ]
    if cijfers["overgeslagen"] or cijfers["mislukt"]:
        regels.append(f"- Let op: {cijfers['overgeslagen']} overgeslagen en {cijfers['mislukt']} mislukt bestand(en)")
    regels += [
        "",
        "| Datum | Klant | Productie | Kaart | Bestanden | Omvang | Waar |",
        "|---|---|---|---|---|---|---|",
    ]
    regels += [_regel(o) for o in opleveringen]
    regels.append("")
    return "\n".join(regels)


def groepen(opleveringen: list[dict], soort: str) -> dict[str, list[dict]]:
    keuze = {
        "maand": per_maand, "jaar": per_jaar, "klant": per_klant,
        "productie": per_productie, "kaart": per_kaart,
    }
    if soort not in keuze and soort != "alles":
        raise ValueError(f"Onbekend rapport: {soort}. Kies maand, jaar, klant, productie, kaart of alles.")
    return keuze[soort](opleveringen) if soort != "alles" else {"alles": opleveringen}


def maak_rapport(opleveringen: list[dict], soort: str, *, waarde: str = "", bron: str = "",
                 titel: str = "") -> str:
    """Bouw het rapport van de gevraagde soort, eventueel beperkt tot één waarde."""
    if soort == "alles":
        gevraagd = opleveringen
        naam = titel or "Overzicht van alle opleveringen"
    else:
        verdeeld = groepen(opleveringen, soort)
        if waarde:
            if waarde not in verdeeld:
                raise ValueError(f"Geen opleveringen voor {soort} {waarde}.")
            groepen_lijst = {waarde: verdeeld[waarde]}
        else:
            groepen_lijst = verdeeld
        stukken = []
        for sleutel, lijst in groepen_lijst.items():
            kop = {"maand": "Maand", "jaar": "Jaar", "klant": "Klant",
                   "productie": "Productie", "kaart": "Kaart"}[soort]
            stukken.append(rapport_markdown(f"{kop}: {sleutel}", lijst, bron=bron))
        return "\n".join(stukken)
    return rapport_markdown(naam, gevraagd, bron=bron)


def schrijf_rapport(pad: str | Path, inhoud: str) -> Path:
    bestemming = Path(pad)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    bestemming.write_text(inhoud, encoding="utf-8")
    return bestemming
