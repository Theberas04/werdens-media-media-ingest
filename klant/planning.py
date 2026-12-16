"""Planning: draaidagen, kaarten en bestemmingen vooraf inlezen.

De innamesoftware hoeft niet over te typen wat al in de planning staat. Deze
module leest een planning uit een spreadsheet (CSV met puntkomma's, zoals Excel
die in het Nederlands schrijft) of uit een agenda-bestand (ICS), en haalt er per
draaidag de productie, de kaartnummers, de operator en de klant uit.

Er wordt niets aangenomen: een regel zonder datum of zonder productie wordt
overgeslagen en de reden komt in de meldingen terecht. Zo blijft zichtbaar wat de
software niet kon lezen in plaats van dat er stil iets verdwijnt.

Verwachte kolommen in de CSV (volgorde maakt niet uit, hoofdletters niet):
``datum`` (jjjj-mm-dd of dd-mm-jjjj), ``productie``, ``kaart`` (meerdere kaarten
mogen, gescheiden door een komma of een spatie), ``operator``, ``klant`` en
``bestemming``.

In een ICS-bestand komt de productie uit ``SUMMARY``, de datum uit ``DTSTART``,
de kaarten uit ``DESCRIPTION`` (regels als ``kaart: CAM-A-001``) en de bestemming
uit ``LOCATION``.
"""
from __future__ import annotations

import csv
import re
from datetime import date, datetime
from pathlib import Path

KOLOMMEN = ("datum", "productie", "kaart", "operator", "klant", "bestemming")
DATUM_VORMEN = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y%m%d", "%d.%m.%Y")
KAART_PATROON = re.compile(r"^(?P<kaart>[A-Za-z0-9][A-Za-z0-9._-]{1,40})$")


def datum_uit(tekst: str) -> str | None:
    """Lees een datum en geef hem als jjjj-mm-dd terug, of None als dat niet lukt."""
    schoon = (tekst or "").strip()
    if not schoon:
        return None
    if "T" in schoon:
        schoon = schoon.split("T", 1)[0]
    for vorm in DATUM_VORMEN:
        try:
            return datetime.strptime(schoon, vorm).date().isoformat()
        except ValueError:
            continue
    return None


def kaarten_uit(tekst: str) -> list[str]:
    """Haal kaartnummers uit één veld; meerdere mogen met een komma of spatie."""
    if not tekst:
        return []
    stukken = re.split(r"[,\s;]+", tekst.strip())
    uit: list[str] = []
    for stuk in stukken:
        if KAART_PATROON.match(stuk) and stuk not in uit:
            uit.append(stuk)
    return uit


def _regel(datum: str, productie: str, kaarten: list[str], operator: str = "",
           klant: str = "", bestemming: str = "") -> dict:
    return {"datum": datum, "productie": productie.strip(), "kaarten": kaarten,
            "operator": operator.strip(), "klant": klant.strip(),
            "bestemming": bestemming.strip()}


def lees_csv(pad: str | Path) -> tuple[list[dict], list[str]]:
    """Lees een planning uit een CSV-bestand met puntkomma's of komma's."""
    regels: list[dict] = []
    meldingen: list[str] = []
    tekst = Path(pad).read_text(encoding="utf-8-sig")
    scheiding = ";" if tekst.count(";") >= tekst.count(",") else ","
    lezer = csv.DictReader(tekst.splitlines(), delimiter=scheiding)
    if not lezer.fieldnames:
        return [], ["Het bestand heeft geen kopregel met kolomnamen."]
    koppen = {(naam or "").strip().lower(): naam for naam in lezer.fieldnames}

    def waarde(rij: dict, sleutel: str) -> str:
        echte = koppen.get(sleutel)
        return str(rij.get(echte, "") or "") if echte else ""

    for nummer, rij in enumerate(lezer, start=2):
        datum = datum_uit(waarde(rij, "datum"))
        productie = waarde(rij, "productie")
        if not datum:
            meldingen.append(f"Regel {nummer}: geen leesbare datum, overgeslagen.")
            continue
        if not productie.strip():
            meldingen.append(f"Regel {nummer}: geen productie, overgeslagen.")
            continue
        regels.append(_regel(datum, productie, kaarten_uit(waarde(rij, "kaart")),
                             waarde(rij, "operator"), waarde(rij, "klant"),
                             waarde(rij, "bestemming")))
    return regels, meldingen


def lees_ics(pad: str | Path) -> tuple[list[dict], list[str]]:
    """Lees een planning uit een agenda-bestand (ICS)."""
    regels: list[dict] = []
    meldingen: list[str] = []
    tekst = Path(pad).read_text(encoding="utf-8", errors="replace")
    tekst = re.sub(r"\r\n[ \t]", "", tekst)  # gevouwen regels aan elkaar plakken
    blokken = re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", tekst, flags=re.DOTALL)
    if not blokken:
        return [], ["Geen afspraken (VEVENT) in dit agendabestand gevonden."]
    for nummer, blok in enumerate(blokken, start=1):
        velden: dict[str, str] = {}
        for regel in blok.splitlines():
            if ":" not in regel:
                continue
            naam, _, waarde = regel.partition(":")
            velden[naam.split(";")[0].strip().upper()] = waarde.strip()
        datum = datum_uit(velden.get("DTSTART", ""))
        productie = velden.get("SUMMARY", "").strip()
        if not datum or not productie:
            meldingen.append(f"Afspraak {nummer}: datum of titel ontbreekt, overgeslagen.")
            continue
        kaarten: list[str] = []
        for regel in (velden.get("DESCRIPTION", "") or "").replace("\\n", "\n").splitlines():
            if ":" in regel and regel.split(":", 1)[0].strip().lower().startswith("kaart"):
                kaarten.extend(kaarten_uit(regel.split(":", 1)[1]))
        locatie = velden.get("LOCATION", "").strip()
        bestemming = locatie
        if not kaarten:
            # Staat er geen kaart in de beschrijving, dan is de locatie vaak het kaartnummer.
            kaarten = kaarten_uit(locatie)
            if kaarten:
                bestemming = ""
        regels.append(_regel(datum, productie, kaarten,
                             operator=velden.get("ORGANIZER", ""),
                             klant=velden.get("X-KLANT", ""),
                             bestemming=bestemming))
    return regels, meldingen


def lees_planning(pad: str | Path) -> dict:
    """Lees een planning, ongeacht of het een CSV- of een ICS-bestand is."""
    bestand = Path(pad).expanduser()
    if not bestand.is_file():
        raise ValueError(f"Planningsbestand niet gevonden: {bestand}")
    inhoud = bestand.read_text(encoding="utf-8", errors="replace")[:400]
    if bestand.suffix.lower() == ".ics" or inhoud.lstrip().startswith("BEGIN:VCALENDAR"):
        regels, meldingen = lees_ics(bestand)
        soort = "ics"
    else:
        regels, meldingen = lees_csv(bestand)
        soort = "csv"
    return {"bestand": str(bestand), "soort": soort, "regels": regels,
            "warnings": meldingen, "aantal": len(regels)}


def voor_datum(planning: dict | list[dict], datum: str | date | None = None) -> list[dict]:
    """De draaidagen van één dag (standaard vandaag)."""
    regels = planning["regels"] if isinstance(planning, dict) else planning
    if datum is None:
        doel = date.today().isoformat()
    elif isinstance(datum, date):
        doel = datum.isoformat()
    else:
        doel = datum_uit(str(datum)) or str(datum)
    return sorted([regel for regel in regels if regel["datum"] == doel],
                  key=lambda r: (r["productie"], r["kaarten"]))


def samenvatting(planning: dict | list[dict], datum: str | date | None = None) -> dict:
    """Wat staat er die dag te gebeuren: producties, kaarten, mensen en klanten."""
    dag = voor_datum(planning, datum)
    kaarten: list[str] = []
    for regel in dag:
        for kaart in regel["kaarten"]:
            if kaart not in kaarten:
                kaarten.append(kaart)
    return {
        "datum": dag[0]["datum"] if dag else (datum_uit(str(datum)) if datum else date.today().isoformat()),
        "producties": [regel["productie"] for regel in dag],
        "kaarten": kaarten,
        "operators": sorted({regel["operator"] for regel in dag if regel["operator"]}),
        "klanten": sorted({regel["klant"] for regel in dag if regel["klant"]}),
        "aantal": len(dag),
    }


def voorstel_voor_ingest(planning: dict | list[dict], *, datum: str | date | None = None,
                         productie: str = "", kaart: str = "") -> dict:
    """Vul kaart-ID en productienaam aan vanuit de planning, zonder iets te forceren.

    Wat de gebruiker al heeft ingevuld blijft staan; alleen wat leeg is wordt
    aangevuld. De melding zegt waar het vandaan komt.
    """
    dag = voor_datum(planning, datum)
    gekozen = None
    for regel in dag:
        if productie and regel["productie"].lower() == productie.strip().lower():
            gekozen = regel
            break
        if kaart and kaart.strip() in regel["kaarten"]:
            gekozen = regel
            break
    if gekozen is None and len(dag) == 1:
        gekozen = dag[0]
    if gekozen is None:
        return {"gevonden": False,
                "melding": ("Geen eenduidige draaidag gevonden in de planning; vul kaart-ID en "
                            "productie zelf in.")}
    nieuwe_kaart = kaart.strip() or (gekozen["kaarten"][0] if gekozen["kaarten"] else "")
    nieuwe_productie = productie.strip() or gekozen["productie"]
    return {"gevonden": True, "kaart": nieuwe_kaart, "productie": nieuwe_productie,
            "kaarten": gekozen["kaarten"], "operator": gekozen["operator"],
            "klant": gekozen["klant"], "bestemming": gekozen["bestemming"],
            "datum": gekozen["datum"],
            "melding": f"Uit de planning: {gekozen['productie']} op {gekozen['datum']}"
                       + (f", kaart {nieuwe_kaart}" if nieuwe_kaart else "")}
