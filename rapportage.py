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


# --- uploads: bewijs dat de cloudkopie er is, en wat waarheen ging ---------

def lees_wachtrij(pad: str | Path) -> dict:
    """Lees de uploadwachtrij (het bestand dat de app zelf bijhoudt)."""
    bestand = Path(pad).expanduser()
    if not bestand.is_file():
        raise ValueError(f"Geen wachtrijbestand: {bestand}")
    try:
        inhoud = json.loads(bestand.read_text(encoding="utf-8"))
    except json.JSONDecodeError as fout:
        raise ValueError(f"Onleesbare wachtrij: {fout}") from fout
    taken = inhoud.get("jobs")
    if not isinstance(taken, list):
        raise ValueError("De wachtrij heeft geen takenlijst.")
    return inhoud


def _tijd(iso: object) -> str:
    moment = _moment(iso)
    return moment.astimezone().strftime("%d-%m-%Y %H:%M") if moment else ""


def _doel_van(taak: dict, onedrive_map: str | Path | None, sjabloon: str) -> tuple[str, str]:
    """Het doelpad van een uploadtaak plus hoe zeker we daarvan zijn."""
    vastgelegd = str(taak.get("target") or "").strip()
    if vastgelegd:
        return vastgelegd, "vastgelegd bij de upload"
    if not onedrive_map:
        return "", "onbekend (deze taak is van vóór het vastleggen van het doelpad; geef --onedrive-map mee)"
    try:
        from onedrive import UploadQueue

        wachtrij = UploadQueue("niet-gebruikt.json", onedrive_root=onedrive_map,
                               remote_template=sjabloon)
        return str(wachtrij.remote_target(taak)), "opnieuw berekend uit het padsjabloon"
    except Exception as fout:  # pragma: no cover - alleen bij een kapot sjabloon
        return "", f"kon niet berekend worden ({fout})"


def controleer_doel(doel: str | Path) -> dict:
    """Kijk of de kopie op het doel er nog is en nog bij het manifest hoort."""
    from werdens_media_ingest import verify_manifest

    map_ = Path(doel)
    if not str(doel).strip():
        return {"status": "onbekend", "melding": "Geen doelpad bekend."}
    if not map_.is_dir():
        return {"status": "ontbreekt", "melding": f"De map staat niet (meer) op deze computer: {map_}"}
    manifest = map_ / MANIFEST
    if not manifest.is_file():
        return {"status": "zonder manifest",
                "melding": f"Wel de map, maar geen {MANIFEST}; niet te controleren."}
    uitslag = verify_manifest(manifest)
    if uitslag.get("status") == "verified":
        return {"status": "in orde", "melding": "Alle bestanden komen overeen met het manifest."}
    return {"status": "afwijking",
            "melding": str(uitslag.get("reason") or "Er is een verschil met het manifest.")}


def uploadbewijs(pad: str | Path, *, job_id: str = "", onedrive_map: str | Path | None = None,
                 sjabloon: str = "{productie}/{kaart}", controleer: bool = True,
                 klant: str = "") -> str:
    """Bewijs dat de cloudkopie er is: per voltooide upload wat er staat en of het klopt."""
    wachtrij = lees_wachtrij(pad)
    taken = [taak for taak in wachtrij["jobs"] if isinstance(taak, dict)]
    if job_id:
        taken = [taak for taak in taken if taak.get("id") == job_id]
        if not taken:
            raise ValueError(f"Geen uploadtaak met id {job_id} in de wachtrij.")
    voltooid = [taak for taak in taken if taak.get("status") == "voltooid"]
    regels = [
        "# Uploadbewijs",
        "",
        f"Gemaakt op {datetime.now().astimezone().strftime('%d-%m-%Y %H:%M')}",
        "",
    ]
    if not voltooid:
        regels += ["Nog geen upload afgerond; er valt niets te bevestigen.", ""]
        return "\n".join(regels)
    regels += [
        f"Hieronder staat per afgeronde upload waar de kopie in de cloud staat en of die kopie nog "
        f"klopt. {len(voltooid)} van {len(taken)} taak(en) is voltooid.",
        "",
    ]
    onvolledig: list[str] = []
    for taak in voltooid:
        doel, herkomst = _doel_van(taak, onedrive_map, sjabloon)
        uitslag = controleer_doel(doel) if controleer else {"status": "niet nagekeken", "melding": ""}
        media = taak.get("media_files")
        aantal = (f"{media} mediabestand(en) en het manifest" if isinstance(media, int)
                  else f"{taak.get('files') or 0} bestand(en)")
        regels += [
            f"## {taak.get('card_id') or 'onbekend'} — {taak.get('shoot') or 'zonder productie'}",
            "",
            f"- Klant: {taak.get('klant') or klant or 'niet ingevuld'}",
            f"- Doel in de cloud: `{doel or 'onbekend'}` ({herkomst})",
            f"- Geüpload: {aantal}, samen {omvang(taak.get('bytes') or 0)}",
            f"- Afgerond op: {_tijd(taak.get('completed_utc')) or 'onbekend'}",
            f"- Kopie nu: **{uitslag['status']}**"
            + (f" — {uitslag['melding']}" if uitslag.get("melding") else ""),
            "",
        ]
        if uitslag["status"] != "in orde":
            onvolledig.append(f"{taak.get('card_id') or 'onbekend'}: {uitslag['status']}")
    if onvolledig:
        regels += ["> Let op: niet elke kopie is nu als in orde bevestigd — " + "; ".join(onvolledig)
                   + ". Controleer dit voordat je de SSD-kopie als reserve laat vervallen.", ""]
    regels += ["Met de controlewaarde in het manifest kun je dit zelf narekenen: open een "
               "opdrachtvenster in de map op de cloud en gebruik "
               "`certutil -hashfile \"bestandsnaam\" SHA256`.", ""]
    return "\n".join(regels)


def verzendrapport(pad: str | Path, *, onedrive_map: str | Path | None = None,
                   sjabloon: str = "{productie}/{kaart}", controleer: bool = True) -> str:
    """Wat is waarheen gegaan: elke uploadtaak met doel, omvang, status en controlesom."""
    wachtrij = lees_wachtrij(pad)
    taken = [taak for taak in wachtrij["jobs"] if isinstance(taak, dict)]
    per_status: dict[str, int] = {}
    for taak in taken:
        sleutel = str(taak.get("status") or "onbekend")
        per_status[sleutel] = per_status.get(sleutel, 0) + 1
    verzonden = sum(int(taak.get("media_bytes") if taak.get("media_bytes") is not None
                        else (taak.get("bytes") or 0))
                    for taak in taken if taak.get("status") == "voltooid")
    regels = [
        "# Verzendrapport",
        "",
        f"Gemaakt op {datetime.now().astimezone().strftime('%d-%m-%Y %H:%M')}",
        "",
        f"- Taken in de wachtrij: **{len(taken)}**",
    ]
    for status, aantal in sorted(per_status.items()):
        regels.append(f"- {status}: **{aantal}**")
    regels += [
        f"- Verzonden: **{omvang(verzonden)}** in {per_status.get('voltooid', 0)} upload(s)",
        "",
        "| Kaart | Klant | Productie | Status | Doel | Bestanden | Omvang | Afgerond | Kopie |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for taak in taken:
        doel, _herkomst = _doel_van(taak, onedrive_map, sjabloon)
        if taak.get("status") == "voltooid" and controleer:
            kopie = controleer_doel(doel)["status"]
        elif taak.get("status") == "voltooid":
            kopie = "niet nagekeken"
        else:
            kopie = "—"
        regels.append(
            f"| {taak.get('card_id') or '—'} | {taak.get('klant') or '—'} | "
            f"{taak.get('shoot') or '—'} | {taak.get('status') or '—'} | `{doel or '—'}` | "
            f"{taak.get('media_files') if taak.get('media_files') is not None else '—'} | "
            f"{omvang(taak.get('media_bytes') if taak.get('media_bytes') is not None else (taak.get('bytes') or 0)) if taak.get('bytes') is not None else '—'} | "
            f"{_tijd(taak.get('completed_utc')) or '—'} | {kopie} |")
    regels.append("")
    mislukt = [taak for taak in taken if str(taak.get("status")) == "mislukt"]
    if mislukt:
        regels += ["## Niet gelukt", ""]
        for taak in mislukt:
            regels.append(f"- {taak.get('card_id') or 'onbekend'}: {taak.get('last_error') or 'onbekende fout'} "
                          f"(pogingen: {taak.get('attempts') or 0})")
        regels.append("")
    return "\n".join(regels)

