"""Prijslijst, pakketten en kostenberekening voor een draaidag.

Alles is een indicatie die de software zelf kan uitrekenen: per dienst een
tarief (innemen, archiveren, uploaden per terabyte), een uurtarief op locatie,
voorrijkosten en de btw. Een pakket is een vaste combinatie voor een kleine of
grote productie. De tarieven staan in een eigen bestand in de gegevensmap, zodat
Werdens Media ze kan aanpassen zonder de software te wijzigen.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

BESTANDSNAAM = "tarieven.json"

# Standaardtarieven in euro's, exclusief btw. Aanpasbaar via het tarievenbestand.
TARIEVEN: dict[str, float] = {
    "innemen_per_tb": 45.0,
    "archiveren_per_tb": 12.5,
    "uploaden_per_tb": 20.0,
    "uur_op_locatie": 55.0,
    "voorrijkosten": 35.0,
    "btw_percentage": 21.0,
}

OMSCHRIJVINGEN = {
    "innemen_per_tb": ("Innemen van kaarten", "TB"),
    "archiveren_per_tb": ("Archiveren en bewaren", "TB"),
    "uploaden_per_tb": ("Uploaden naar de cloud", "TB"),
    "uur_op_locatie": ("Uren op locatie", "uur"),
    "voorrijkosten": ("Voorrijkosten", "rit"),
}

# Vaste combinaties. De inhoud staat erbij zodat op de factuur te lezen is wat
# er in het pakket zit; een pakket is voordeliger dan de losse posten.
PAKKETTEN: dict[str, dict] = {
    "klein": {
        "naam": "Pakket kleine productie",
        "prijs": 195.0,
        "inhoud": ("innemen tot 2 TB", "archiveren tot 2 TB", "uploaden tot 2 TB",
                   "4 uur op locatie", "voorrijkosten inbegrepen"),
        "grens_tb": 2.0,
        "grens_uren": 4.0,
    },
    "groot": {
        "naam": "Pakket grote productie",
        "prijs": 495.0,
        "inhoud": ("innemen tot 8 TB", "archiveren tot 8 TB", "uploaden tot 8 TB",
                   "10 uur op locatie", "voorrijkosten inbegrepen"),
        "grens_tb": 8.0,
        "grens_uren": 10.0,
    },
}


def laad_tarieven(pad: str | Path | None = None) -> dict:
    """Lees het tarievenbestand, of geef de standaardtarieven terug.

    Onbekende sleutels worden overgeslagen en ontbrekende sleutels vallen terug
    op de standaard, zodat een half ingevuld bestand geen verkeerde prijs geeft.
    """
    tarieven = dict(TARIEVEN)
    if pad is None:
        return tarieven
    bestand = Path(pad)
    if not bestand.is_file():
        return tarieven
    inhoud = json.loads(bestand.read_text(encoding="utf-8"))
    if not isinstance(inhoud, dict):
        raise ValueError("Het tarievenbestand moet een object met tarieven zijn.")
    for sleutel, waarde in inhoud.items():
        if sleutel not in TARIEVEN:
            continue
        try:
            getal = float(waarde)
        except (TypeError, ValueError):
            raise ValueError(f"Tarief '{sleutel}' is geen getal.") from None
        if getal < 0:
            raise ValueError(f"Tarief '{sleutel}' mag niet negatief zijn.")
        tarieven[sleutel] = getal
    return tarieven


def _post(omschrijving: str, aantal: float, eenheid: str, tarief: float) -> dict:
    return {"omschrijving": omschrijving, "aantal": round(aantal, 3), "eenheid": eenheid,
            "tarief": round(tarief, 2), "bedrag": round(aantal * tarief, 2)}


def bereken_kosten(*, terabytes: float = 0.0, uren: float = 0.0, voorrijkosten: bool = False,
                   pakket: str | None = None, tarieven: dict | None = None,
                   korting_percentage: float = 0.0) -> dict:
    """Reken de kosten van een draaidag uit, losse posten of als pakket."""
    prijzen = dict(tarieven or TARIEVEN)
    for naam in ("terabytes", "uren"):
        waarde = locals()[naam]
        if waarde < 0:
            raise ValueError("Aantallen mogen niet negatief zijn.")
    if pakket not in (None, ""):
        if pakket not in PAKKETTEN:
            raise ValueError(f"Onbekend pakket: {pakket}. Kies klein of groot.")
        keuze = PAKKETTEN[pakket]
        if terabytes > keuze["grens_tb"] or uren > keuze["grens_uren"]:
            raise ValueError(
                f"{keuze['naam']} dekt tot {keuze['grens_tb']:g} TB en {keuze['grens_uren']:g} uur; "
                "reken dit als losse posten of gebruik het grotere pakket.")
        posten = [_post(keuze["naam"], 1.0, "pakket", keuze["prijs"])]
        toelichting = list(keuze["inhoud"])
    else:
        posten = []
        if terabytes:
            for sleutel in ("innemen_per_tb", "archiveren_per_tb", "uploaden_per_tb"):
                omschrijving, eenheid = OMSCHRIJVINGEN[sleutel]
                posten.append(_post(omschrijving, terabytes, eenheid, prijzen[sleutel]))
        if uren:
            omschrijving, eenheid = OMSCHRIJVINGEN["uur_op_locatie"]
            posten.append(_post(omschrijving, uren, eenheid, prijzen["uur_op_locatie"]))
        if voorrijkosten:
            omschrijving, eenheid = OMSCHRIJVINGEN["voorrijkosten"]
            posten.append(_post(omschrijving, 1.0, eenheid, prijzen["voorrijkosten"]))
        toelichting = []
        if not posten:
            toelichting.append("Geen posten: vul het aantal terabytes of uren in.")
    if korting_percentage < 0 or korting_percentage >= 100:
        raise ValueError("De korting moet tussen 0 en 100 procent liggen.")
    subtotaal = round(sum(post["bedrag"] for post in posten), 2)
    korting = round(subtotaal * korting_percentage / 100, 2)
    na_korting = round(subtotaal - korting, 2)
    btw = round(na_korting * prijzen["btw_percentage"] / 100, 2)
    return {
        "posten": posten,
        "toelichting": toelichting,
        "subtotaal": subtotaal,
        "korting": korting,
        "korting_percentage": korting_percentage,
        "btw_percentage": prijzen["btw_percentage"],
        "btw": btw,
        "totaal": round(na_korting + btw, 2),
        "terabytes": terabytes,
        "uren": uren,
        "pakket": pakket or "",
    }


def kosten_csv(bron: dict, pad: str | Path) -> Path:
    """Schrijf de berekening als CSV met puntkomma's en UTF-8 met BOM, voor Excel."""
    bestemming = Path(pad)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    with bestemming.open("w", encoding="utf-8-sig", newline="") as bestand:
        schrijver = csv.writer(bestand, delimiter=";")
        schrijver.writerow(["Omschrijving", "Aantal", "Eenheid", "Tarief", "Bedrag"])
        for post in bron["posten"]:
            schrijver.writerow([post["omschrijving"], f"{post['aantal']:g}", post["eenheid"],
                                f"{post['tarief']:.2f}", f"{post['bedrag']:.2f}"])
        for regel in bron["toelichting"]:
            schrijver.writerow([regel, "", "", "", ""])
        schrijver.writerow([])
        schrijver.writerow(["Subtotaal", "", "", "", f"{bron['subtotaal']:.2f}"])
        if bron["korting"]:
            schrijver.writerow([f"Korting {bron['korting_percentage']:g}%", "", "", "",
                                f"-{bron['korting']:.2f}"])
        schrijver.writerow([f"Btw {bron['btw_percentage']:g}%", "", "", "", f"{bron['btw']:.2f}"])
        schrijver.writerow(["Totaal", "", "", "", f"{bron['totaal']:.2f}"])
    return bestemming


def prijslijst_regels(tarieven: dict | None = None) -> list[str]:
    """De prijslijst als leesbare regels, voor in de app of op papier."""
    prijzen = dict(tarieven or TARIEVEN)
    regels = []
    for sleutel, (omschrijving, eenheid) in OMSCHRIJVINGEN.items():
        regels.append(f"{omschrijving} — € {prijzen[sleutel]:.2f} per {eenheid}")
    regels.append(f"Btw — {prijzen['btw_percentage']:g}%")
    for keuze in PAKKETTEN.values():
        regels.append(f"{keuze['naam']} — € {keuze['prijs']:.2f} ({', '.join(keuze['inhoud'])})")
    return regels
