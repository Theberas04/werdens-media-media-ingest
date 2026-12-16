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

from applicatie.taal import t

BESTANDSNAAM = "tarieven.json"

# Standaardtarieven in euro's, exclusief btw. Aanpasbaar via het tarievenbestand.
TARIEVEN: dict[str, float] = {
    "innemen_per_tb": 45.0,
    "archiveren_per_tb": 12.5,
    "uploaden_per_tb": 20.0,
    "uur_op_locatie": 55.0,
    "voorrijkosten": 35.0,
    "btw_percentage": 21.0,
    # Betaaltermijn in dagen voor het facturatie-overzicht.
    "betaaltermijn_dagen": 14.0,
    # Dollarkoers voor het omrekenen van bedragen. 0 betekent: geen koers bekend;
    # de software verzint er dan geen, maar zegt dat er geen koers is.
    "usd_koers": 0.0,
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
                   korting_percentage: float = 0.0, koers: float | None = None) -> dict:
    """Reken de kosten van een draaidag uit, losse posten of als pakket.

    De bedragen staan in euro. Is er een dollarkoers bekend (``koers`` of
    ``usd_koers`` in het tarievenbestand), dan komen dezelfde bedragen ook in
    dollar in ``dollar`` te staan; is die koers er niet, dan blijft dat veld leeg
    en zegt ``koers_bron`` waarom — een verzonnen koers is erger dan geen koers.
    """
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
    if koers is None:
        koers = float(prijzen.get("usd_koers") or 0.0)
        koers_bron = "tarieven.json" if koers else "onbekend"
    else:
        koers = float(koers)
        koers_bron = "opgegeven met --koers"
    if koers < 0:
        raise ValueError("De dollarkoers mag niet negatief zijn.")
    dollar = None
    if koers:
        dollar = {
            "koers": koers,
            "posten": [{"omschrijving": post["omschrijving"],
                        "bedrag": round(post["bedrag"] * koers, 2)} for post in posten],
            "subtotaal": round(subtotaal * koers, 2),
            "korting": round(korting * koers, 2),
            "btw": round(btw * koers, 2),
            "totaal": round((na_korting + btw) * koers, 2),
        }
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
        "valuta": "EUR",
        "koers": koers,
        "koers_bron": koers_bron,
        "dollar": dollar,
    }


def kosten_csv(bron: dict, pad: str | Path) -> Path:
    """Schrijf de berekening als CSV met puntkomma's en UTF-8 met BOM, voor Excel.

    Is er een dollarkoers bekend, dan komen de bedragen ook in een eigen kolom te
    staan, zodat de boekhouding zelf kan kiezen waarmee ze rekent.
    """
    bestemming = Path(pad)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    dollar = bron.get("dollar")
    with bestemming.open("w", encoding="utf-8-sig", newline="") as bestand:
        schrijver = csv.writer(bestand, delimiter=";")
        kop = ["Omschrijving", "Aantal", "Eenheid", "Tarief", "Bedrag"]
        if dollar:
            kop += ["Tarief (USD)", "Bedrag (USD)"]
        schrijver.writerow(kop)
        for index, post in enumerate(bron["posten"]):
            regel = [post["omschrijving"], f"{post['aantal']:g}", post["eenheid"],
                     f"{post['tarief']:.2f}", f"{post['bedrag']:.2f}"]
            if dollar:
                bedrag = dollar["posten"][index]["bedrag"] if index < len(dollar["posten"]) else 0.0
                regel += [f"{post['tarief'] * dollar['koers']:.2f}", f"{bedrag:.2f}"]
            schrijver.writerow(regel)
        for regel in bron["toelichting"]:
            schrijver.writerow([regel, "", "", "", ""])
        schrijver.writerow([])
        rijen = [("Subtotaal", bron["subtotaal"])]
        if bron["korting"]:
            rijen.append((f"Korting {bron['korting_percentage']:g}%", -bron["korting"]))
        rijen.append((f"Btw {bron['btw_percentage']:g}%", bron["btw"]))
        rijen.append(("Totaal", bron["totaal"]))
        for omschrijving, bedrag in rijen:
            regel = [omschrijving, "", "", "", f"{bedrag:.2f}"]
            if dollar:
                sleutel = omschrijving.lower()
                omgerekend = (dollar["subtotaal"] if sleutel.startswith("subtotaal")
                              else dollar["korting"] * -1 if sleutel.startswith("korting")
                              else dollar["btw"] if sleutel.startswith("btw")
                              else dollar["totaal"])
                regel += ["", f"{omgerekend:.2f}"]
            schrijver.writerow(regel)
    return bestemming


def prijslijst_regels(tarieven: dict | None = None, *, koers: float | None = None,
                      taal: str = "nl") -> list[str]:
    """De prijslijst als leesbare regels, voor in de app of op papier.

    Met een dollarkoers erbij komt elk bedrag ook in dollar te staan. Is er geen
    koers bekend, dan staat er één regel die dat zegt in plaats van een getal dat
    nergens op slaat.
    """
    prijzen = dict(tarieven or TARIEVEN)
    if koers is None:
        koers = float(prijzen.get("usd_koers") or 0.0)
    if koers:
        bedrag = lambda waarde: f"€ {waarde:.2f} (US$ {waarde * koers:.2f})"  # noqa: E731
        slot = [t("prijs_omgerekend", taal, koers=f"{koers:.4f}")]
    else:
        bedrag = lambda waarde: f"€ {waarde:.2f}"  # noqa: E731
        slot = [t("prijs_geen_koers", taal)]
    regels = []
    for sleutel, (omschrijving, eenheid) in OMSCHRIJVINGEN.items():
        regels.append(f"{omschrijving} — {bedrag(prijzen[sleutel])} per {eenheid}")
    regels.append(f"{t('prijs_btw', taal)} — {prijzen['btw_percentage']:g}%")
    for keuze in PAKKETTEN.values():
        regels.append(f"{keuze['naam']} — {bedrag(keuze['prijs'])} ({', '.join(keuze['inhoud'])})")
    regels += slot
    return regels
