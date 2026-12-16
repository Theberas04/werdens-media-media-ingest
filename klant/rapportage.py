"""Rapporten over wat er is opgeslagen: per maand, jaar, klant, productie of kaart.

De bron is altijd het manifest van een gecontroleerde kopie. Er wordt niets
bijgehouden naast de opleveringen zelf: dit leest de mappen die je opgeeft en
telt wat er werkelijk staat. Ontbreekt een klantnaam in een manifest van vóór
deze versie, dan komt die oplevering onder "zonder klant" en zegt het rapport
dat er ook bij — een rapport dat verzint wie de klant was, is erger dan een gat.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from applicatie.taal import t

MANIFEST = "WERDENS_MEDIA_SHA256.json"
ZONDER_KLANT = "zonder klant"
ZONDER_PRODUCTIE = "zonder productienaam"
ZONDER_KAART = "zonder kaartnummer"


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
        groepen.setdefault(oplevering["productie"] or ZONDER_PRODUCTIE, []).append(oplevering)
    return dict(sorted(groepen.items()))


def per_kaart(opleveringen: list[dict]) -> dict[str, list[dict]]:
    groepen: dict[str, list[dict]] = {}
    for oplevering in opleveringen:
        groepen.setdefault(oplevering["kaart"] or ZONDER_KAART, []).append(oplevering)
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


def _label(waarde: str, soort: str, taal: str) -> str:
    """Een groeperingssleutel netjes in de gekozen taal weergeven."""
    if waarde == ZONDER_KLANT:
        return t("zonder_klant", taal)
    if waarde == ZONDER_PRODUCTIE:
        return t("zonder_productie", taal)
    if waarde == ZONDER_KAART:
        return t("zonder_kaart", taal)
    if waarde == "onbekend" or not waarde:
        return t("onbekend", taal)
    return waarde


def _regel(oplevering: dict, taal: str = "nl") -> str:
    moment = oplevering["moment"].astimezone().strftime("%d-%m-%Y") if oplevering["moment"] else t("onbekend", taal)
    return (f"| {moment} | {_label(oplevering['klant'], 'klant', taal)} | "
            f"{_label(oplevering['productie'], 'productie', taal)} | "
            f"{_label(oplevering['kaart'], 'kaart', taal)} | {oplevering['bestanden']} | "
            f"{omvang(oplevering['bytes'])} | {oplevering['map']} |")


def rapport_markdown(titel: str, opleveringen: list[dict], *,
                     bron: str = "", opmerking: str = "", taal: str = "nl") -> str:
    """Een rapport als markdown: kop, totalen, en per groep de opleveringen."""
    cijfers = totalen(opleveringen)
    gemaakt = f"{t('gemaakt_op', taal, moment=datetime.now().astimezone().strftime('%d-%m-%Y %H:%M'))}"
    if bron:
        gemaakt += f" · {t('bron', taal, bron=bron)}"
    regels = [f"# {titel}", "", gemaakt, ""]
    if opmerking:
        regels += [f"> {opmerking}", ""]
    if not opleveringen:
        regels += [t("geen_opleveringen", taal), ""]
        return "\n".join(regels)
    klanten_regel = f"- {t('klanten', taal)}: **{cijfers['klanten']}**"
    if cijfers["zonder_klant"]:
        klanten_regel += f" ({t('plus_zonder_klant', taal, aantal=cijfers['zonder_klant'])})"
    regels += [
        f"- {t('opleveringen', taal)}: **{cijfers['opleveringen']}**",
        f"- {t('bestanden', taal)}: **{cijfers['bestanden']}**",
        f"- {t('samen', taal)}: **{omvang(cijfers['bytes'])}**",
        f"- {t('kaarten', taal)}: **{cijfers['kaarten']}**",
        klanten_regel,
        f"- {t('periode', taal)}: **{cijfers['eerste']} – {cijfers['laatste']}**",
    ]
    if cijfers["overgeslagen"] or cijfers["mislukt"]:
        regels.append("- " + t("let_op_bestanden", taal, overgeslagen=cijfers["overgeslagen"],
                               mislukt=cijfers["mislukt"]))
    regels += [
        "",
        "| " + " | ".join(t(sleutel, taal) for sleutel in
                          ("kop_datum", "kop_klant", "kop_productie", "kop_kaart", "kop_bestanden",
                           "kop_omvang", "kop_waar")) + " |",
        "|---|---|---|---|---|---|---|",
    ]
    regels += [_regel(o, taal) for o in opleveringen]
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
                 titel: str = "", taal: str = "nl") -> str:
    """Bouw het rapport van de gevraagde soort, eventueel beperkt tot één waarde."""
    if soort == "alles":
        naam = titel or t("titel_alles", taal)
        return rapport_markdown(naam, opleveringen, bron=bron, taal=taal)
    verdeeld = groepen(opleveringen, soort)
    if waarde:
        if waarde not in verdeeld:
            raise ValueError(f"Geen opleveringen voor {soort} {waarde}.")
        groepen_lijst = {waarde: verdeeld[waarde]}
    else:
        groepen_lijst = verdeeld
    stukken = []
    for sleutel, lijst in groepen_lijst.items():
        kop = t(f"soort_{soort}", taal)
        netjes = _label(sleutel, soort, taal) if sleutel in (ZONDER_KLANT, ZONDER_PRODUCTIE, ZONDER_KAART) else sleutel
        stukken.append(rapport_markdown(f"{kop}: {netjes}", lijst, bron=bron, taal=taal))
    return "\n".join(stukken)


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


def _doel_van(taak: dict, onedrive_map: str | Path | None, sjabloon: str,
              taal: str = "nl") -> tuple[str, str]:
    """Het doelpad van een uploadtaak plus hoe zeker we daarvan zijn."""
    vastgelegd = str(taak.get("target") or "").strip()
    if vastgelegd:
        return vastgelegd, t("doel_vastgelegd", taal)
    if not onedrive_map:
        return "", t("doel_onbekend", taal)
    try:
        from doorgifte.onedrive import UploadQueue

        wachtrij = UploadQueue("niet-gebruikt.json", onedrive_root=onedrive_map,
                               remote_template=sjabloon)
        return str(wachtrij.remote_target(taak)), t("doel_herberekend", taal)
    except Exception as fout:  # pragma: no cover - alleen bij een kapot sjabloon
        return "", f"kon niet berekend worden ({fout})"


def controleer_doel(doel: str | Path, *, taal: str = "nl") -> dict:
    """Kijk of de kopie op het doel er nog is en nog bij het manifest hoort.

    ``status`` is een sleutel (``in orde``, ``ontbreekt``, …) zodat de aanroeper
    er zelf een taal bij kan kiezen; ``melding`` staat al in de gevraagde taal.
    """
    from werdens_media_ingest import verify_manifest

    map_ = Path(doel)
    if not str(doel).strip():
        return {"status": "onbekend", "melding": t("melding_geen_doel", taal)}
    if not map_.is_dir():
        return {"status": "ontbreekt", "melding": t("melding_ontbreekt", taal, pad=str(map_))}
    manifest = map_ / MANIFEST
    if not manifest.is_file():
        return {"status": "zonder manifest",
                "melding": t("melding_zonder_manifest", taal, manifest=MANIFEST)}
    uitslag = verify_manifest(manifest)
    if uitslag.get("status") == "verified":
        return {"status": "in orde", "melding": t("melding_in_orde", taal)}
    return {"status": "afwijking",
            "melding": str(uitslag.get("reason") or t("melding_afwijking", taal))}


def _kopie_label(status: str, taal: str) -> str:
    sleutel = {"in orde": "status_in_orde", "ontbreekt": "status_ontbreekt",
               "zonder manifest": "status_zonder_manifest", "afwijking": "status_afwijking",
               "onbekend": "status_onbekend", "niet nagekeken": "status_niet_nagekeken",
               "—": "geen_waarde"}.get(status)
    return t(sleutel, taal) if sleutel else status


def uploadbewijs(pad: str | Path, *, job_id: str = "", onedrive_map: str | Path | None = None,
                 sjabloon: str = "{productie}/{kaart}", controleer: bool = True,
                 klant: str = "", taal: str = "nl") -> str:
    """Bewijs dat de cloudkopie er is: per voltooide upload wat er staat en of het klopt."""
    wachtrij = lees_wachtrij(pad)
    taken = [taak for taak in wachtrij["jobs"] if isinstance(taak, dict)]
    if job_id:
        taken = [taak for taak in taken if taak.get("id") == job_id]
        if not taken:
            raise ValueError(f"Geen uploadtaak met id {job_id} in de wachtrij.")
    voltooid = [taak for taak in taken if taak.get("status") == "voltooid"]
    regels = [
        f"# {t('titel_uploadbewijs', taal)}",
        "",
        t("gemaakt_op", taal, moment=datetime.now().astimezone().strftime("%d-%m-%Y %H:%M")),
        "",
    ]
    if not voltooid:
        regels += [t("nog_geen_upload", taal), ""]
        return "\n".join(regels)
    regels += [t("uploadbewijs_inleiding", taal, klaar=len(voltooid), totaal=len(taken)), ""]
    onvolledig: list[str] = []
    for taak in voltooid:
        doel, herkomst = _doel_van(taak, onedrive_map, sjabloon, taal)
        uitslag = (controleer_doel(doel, taal=taal) if controleer
                   else {"status": "niet nagekeken", "melding": ""})
        media = taak.get("media_files")
        aantal = (t("media_en_manifest", taal, media=media) if isinstance(media, int)
                  else t("aantal_bestanden", taal, aantal=taak.get("files") or 0))
        regels += [
            f"## {taak.get('card_id') or t('onbekend', taal)} — "
            f"{taak.get('shoot') or t('zonder_productie', taal)}",
            "",
            f"- {t('kop_klant', taal)}: {taak.get('klant') or klant or t('onbekend', taal)}",
            f"- {t('doel_in_cloud', taal)}: `{doel or t('onbekend', taal)}` ({herkomst})",
            f"- {t('geupload', taal)}: {aantal}, "
            f"{'samen / total' if taal == 'beide' else ('total' if taal == 'en' else 'samen')} "
            f"{omvang(taak.get('bytes') or 0)}",
            f"- {t('afgerond_op', taal)}: {_tijd(taak.get('completed_utc')) or t('onbekend', taal)}",
            f"- {t('kopie_nu', taal)}: **{_kopie_label(str(uitslag['status']), taal)}**"
            + (f" — {uitslag['melding']}" if uitslag.get("melding") else ""),
            "",
        ]
        if uitslag["status"] != "in orde":
            onvolledig.append(f"{taak.get('card_id') or t('onbekend', taal)}: "
                              f"{_kopie_label(str(uitslag['status']), taal)}")
    if onvolledig:
        regels += ["> " + t("let_op_kopieen", taal, lijst="; ".join(onvolledig)), ""]
    regels += [t("certutil_uitleg", taal), ""]
    return "\n".join(regels)


def verzendrapport(pad: str | Path, *, onedrive_map: str | Path | None = None,
                   sjabloon: str = "{productie}/{kaart}", controleer: bool = True,
                   taal: str = "nl") -> str:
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
        f"# {t('titel_verzendrapport', taal)}",
        "",
        t("gemaakt_op", taal, moment=datetime.now().astimezone().strftime("%d-%m-%Y %H:%M")),
        "",
        f"- {t('taken_in_wachtrij', taal)}: **{len(taken)}**",
    ]
    status_sleutels = {"voltooid": "wachtrij_voltooid", "wachtend": "wachtrij_wachtend",
                       "mislukt": "wachtrij_mislukt"}
    for status, aantal in sorted(per_status.items()):
        naam = t(status_sleutels[status], taal) if status in status_sleutels else status
        regels.append(f"- {naam}: **{aantal}**")
    regels += [
        f"- {t('verzonden', taal)}: **{omvang(verzonden)}** "
        f"{t('in_uploads', taal, aantal=per_status.get('voltooid', 0))}",
        "",
        "| " + " | ".join(t(sleutel, taal) for sleutel in
                          ("kop_kaart", "kop_klant", "kop_productie", "kop_status", "kop_doel",
                           "kop_bestanden", "kop_omvang", "kop_afgerond", "kop_kopie")) + " |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for taak in taken:
        doel, _herkomst = _doel_van(taak, onedrive_map, sjabloon, taal)
        if taak.get("status") == "voltooid" and controleer:
            kopie = _kopie_label(str(controleer_doel(doel, taal=taal)["status"]), taal)
        elif taak.get("status") == "voltooid":
            kopie = t("status_niet_nagekeken", taal)
        else:
            kopie = t("geen_waarde", taal)
        status = t(status_sleutels[taak["status"]], taal) if taak.get("status") in status_sleutels \
            else str(taak.get("status") or t("geen_waarde", taal))
        regels.append(
            f"| {taak.get('card_id') or t('geen_waarde', taal)} | "
            f"{taak.get('klant') or t('geen_waarde', taal)} | "
            f"{taak.get('shoot') or t('geen_waarde', taal)} | {status} | "
            f"`{doel or t('geen_waarde', taal)}` | "
            f"{taak.get('media_files') if taak.get('media_files') is not None else t('geen_waarde', taal)} | "
            f"{omvang(taak.get('media_bytes') if taak.get('media_bytes') is not None else (taak.get('bytes') or 0)) if taak.get('bytes') is not None else t('geen_waarde', taal)} | "
            f"{_tijd(taak.get('completed_utc')) or t('geen_waarde', taal)} | {kopie} |")
    regels.append("")
    mislukt = [taak for taak in taken if str(taak.get("status")) == "mislukt"]
    if mislukt:
        regels += [f"## {t('niet_gelukt', taal)}", ""]
        for taak in mislukt:
            regels.append(f"- {taak.get('card_id') or t('onbekend', taal)}: "
                          f"{taak.get('last_error') or t('onbekende_fout', taal)} "
                          f"({t('pogingen', taal, aantal=taak.get('attempts') or 0)})")
        regels.append("")
    return "\n".join(regels)


# --- facturatie: klantoverzicht, klaarzetten voor de administratie ---------

def facturatie_regels(opleveringen: list[dict], *, tarieven: dict | None = None) -> list[dict]:
    """Wat er per klant per maand te factureren valt, op basis van terabytes.

    De manifesten weten hoeveel er is ingenomen, gearchiveerd en geüpload; uren op
    locatie en voorrijkosten staan er niet in, want die horen bij een draaidag en
    niet bij een kaart. Die posten moeten er dus met de hand bij: het overzicht
    zegt dat er ook bij in plaats van ze stil op nul te zetten.
    """
    from klant.tarieven import TARIEVEN

    prijzen = dict(tarieven or TARIEVEN)
    verdeeld: dict[tuple[str, str], list[dict]] = {}
    for oplevering in opleveringen:
        sleutel = (oplevering["klant"],
                   oplevering["moment"].strftime("%Y-%m") if oplevering["moment"] else "onbekend")
        verdeeld.setdefault(sleutel, []).append(oplevering)
    regels = []
    for (klant, maand), lijst in sorted(verdeeld.items()):
        bytes_ = sum(o["bytes"] for o in lijst)
        tb = round(bytes_ / 1024 ** 4, 3)
        posten = [{"sleutel": sleutel, "terabytes": tb, "tarief": round(prijzen[sleutel], 2),
                   "bedrag": round(tb * prijzen[sleutel], 2)}
                  for sleutel in ("innemen_per_tb", "archiveren_per_tb", "uploaden_per_tb")]
        subtotaal = round(sum(post["bedrag"] for post in posten), 2)
        btw = round(subtotaal * prijzen["btw_percentage"] / 100, 2)
        regels.append({
            "klant": klant, "maand": maand, "opleveringen": len(lijst),
            "kaarten": len({o["kaart"] for o in lijst if o["kaart"]}),
            "bytes": bytes_, "tb": tb, "posten": posten, "subtotaal": subtotaal,
            "btw_percentage": prijzen["btw_percentage"], "btw": btw,
            "totaal": round(subtotaal + btw, 2),
            "betaaltermijn_dagen": int(prijzen.get("betaaltermijn_dagen") or 0),
        })
    return regels


def klantoverzicht(opleveringen: list[dict], *, tarieven: dict | None = None, taal: str = "nl",
                   koers: float | None = None) -> str:
    """Per klant wat er is geleverd, wat het kost en wat er nog met de hand bij moet."""
    from klant.tarieven import TARIEVEN

    prijzen = dict(tarieven or TARIEVEN)
    if koers is None:
        koers = float(prijzen.get("usd_koers") or 0.0)
    regels = facturatie_regels(opleveringen, tarieven=prijzen)
    kop = [
        f"# {t('titel_klantoverzicht', taal)}",
        "",
        t("gemaakt_op", taal, moment=datetime.now().astimezone().strftime("%d-%m-%Y %H:%M")),
        "",
    ]
    if not regels:
        return "\n".join(kop + [t("geen_opleveringen", taal), ""])
    kop.append("| " + " | ".join(t(sleutel, taal) for sleutel in
                                 ("kop_klant", "kop_maand", "opleveringen", "kaarten", "kop_tb",
                                  "prijs_subtotaal", "prijs_btw", "prijs_totaal")) + " |")
    kop.append("|---|---|---|---|---|---|---|---|")
    for regel in regels:
        if koers:
            def bedrag(waarde: float) -> str:
                return f"{waarde:.2f} ({waarde * koers:.2f} US$)"
        else:
            def bedrag(waarde: float) -> str:
                return f"{waarde:.2f}"
        kop.append(f"| {regel['klant']} | {regel['maand']} | {regel['opleveringen']} | "
                   f"{regel['kaarten']} | {regel['tb']:.3f} | {bedrag(regel['subtotaal'])} | "
                   f"{bedrag(regel['btw'])} | {bedrag(regel['totaal'])} |")
    kop.append("")
    kop.append(f"- {t('prijs_btw', taal)}: {prijzen['btw_percentage']:g}%")
    if int(prijzen.get("betaaltermijn_dagen") or 0):
        kop.append("- " + t("betaaltermijn", taal, dagen=int(prijzen["betaaltermijn_dagen"])))
    kop += ["> " + t("facturatie_grens", taal), ""]
    return "\n".join(kop)


def facturatie_csv(pad: str | Path, opleveringen: list[dict], *, tarieven: dict | None = None,
                   taal: str = "nl") -> Path:
    """Zet de facturatieregels klaar als CSV voor de administratie (puntkomma, UTF-8-BOM)."""
    from klant.tarieven import TARIEVEN

    prijzen = dict(tarieven or TARIEVEN)
    regels = facturatie_regels(opleveringen, tarieven=prijzen)
    bestemming = Path(pad)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    omschrijving = {"innemen_per_tb": t("dienst_innemen", taal),
                    "archiveren_per_tb": t("dienst_archiveren", taal),
                    "uploaden_per_tb": t("dienst_uploaden", taal)}
    with bestemming.open("w", encoding="utf-8-sig", newline="") as bestand:
        schrijver = csv.writer(bestand, delimiter=";")
        schrijver.writerow([t("kop_klant", taal), t("kop_maand", taal), t("opleveringen", taal),
                            t("kaarten", taal), t("kop_tb", taal), t("prijs_dienst", taal),
                            t("prijs_tarief", taal), t("prijs_bedrag", taal), t("prijs_btw", taal),
                            t("prijs_totaal", taal), t("betaaltermijn_kort", taal)])
        for regel in regels:
            for post in regel["posten"]:
                schrijver.writerow([regel["klant"], regel["maand"], regel["opleveringen"],
                                    regel["kaarten"], f"{post['terabytes']:.3f}",
                                    omschrijving.get(post["sleutel"], post["sleutel"]),
                                    f"{post['tarief']:.2f}", f"{post['bedrag']:.2f}",
                                    f"{regel['btw']:.2f}", f"{regel['totaal']:.2f}",
                                    f"{regel['betaaltermijn_dagen']}"])
    return bestemming


def boekhouding_csv(pad: str | Path, opleveringen: list[dict], *, tarieven: dict | None = None,
                    taal: str = "nl") -> Path:
    """Eén regel per factuurpost, met de kenmerken die een boekhouding nodig heeft.

    Kolommen: klant, periode, omschrijving, aantal, eenheid, tarief, bedrag, btw-tarief,
    btw-bedrag, totaal en de betaaltermijn; per klant en maand staat er ook een
    totaalregel onder. Zo kan de administratie het bestand inlezen zonder op te schonen.
    """
    from klant.tarieven import TARIEVEN

    prijzen = dict(tarieven or TARIEVEN)
    regels = facturatie_regels(opleveringen, tarieven=prijzen)
    bestemming = Path(pad)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    omschrijving = {"innemen_per_tb": t("dienst_innemen", taal),
                    "archiveren_per_tb": t("dienst_archiveren", taal),
                    "uploaden_per_tb": t("dienst_uploaden", taal)}
    with bestemming.open("w", encoding="utf-8-sig", newline="") as bestand:
        schrijver = csv.writer(bestand, delimiter=";")
        schrijver.writerow(["Klant", "Periode", "Omschrijving", "Aantal", "Eenheid", "Tarief",
                            "Bedrag", "Btw%", "Btw", "Totaal", "Betaaltermijn (dagen)"])
        for regel in regels:
            for post in regel["posten"]:
                schrijver.writerow([regel["klant"], regel["maand"],
                                    omschrijving.get(post["sleutel"], post["sleutel"]),
                                    f"{post['terabytes']:.3f}", "TB", f"{post['tarief']:.2f}",
                                    f"{post['bedrag']:.2f}", f"{regel['btw_percentage']:g}",
                                    f"{regel['btw']:.2f}", f"{regel['totaal']:.2f}",
                                    regel["betaaltermijn_dagen"]])
            schrijver.writerow([regel["klant"], regel["maand"], "Totaal " + regel["klant"],
                                "", "", "", f"{regel['subtotaal']:.2f}",
                                f"{regel['btw_percentage']:g}", f"{regel['btw']:.2f}",
                                f"{regel['totaal']:.2f}", regel["betaaltermijn_dagen"]])
    return bestemming

