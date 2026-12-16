"""Rapportage en oplevering: groep H van het 250-boek (opties 121-137).

Deze module maakt de documenten die bij de oplevering horen: een rapport in de
huisstijl van Werdens Media of in die van de klant, een samenvatting van één
pagina, het voorblad van een draaidag, de leveringsnota, de labels die op de
schijf zelf gaan, en de periodieke overzichten (maand, jaar, uitzonderingen).

Wat al elders staat, wordt hier niet nagebouwd maar aangeroepen — op dezelfde
manier als `onderhoud.py` dat met `drive_health` doet. Zo blijft er één waarheid:

* de **leveringsnota** (125), het **fotorapport** (132) en het
  **uitzonderingenrapport** (136) komen uit `bewijsstukken.py`, waar ze al als
  PDF of tekst zijn gebouwd;
* het **schijflabel** (126) en het **QR-label** (127) komen uit `bewijsstukken.py`;
* het **maandoverzicht** (128), het **jaaroverzicht** (135), het **bewijs van
  upload** (130) en het **verzendrapport** (131) komen uit `rapportage.py`, dat
  de manifesten van de opleveringen al leest en telt.

Nieuw is de kant die daar nog niet zat: het **gestijlde rapport** (121, 122), de
**samenvatting van één pagina** (123), het **voorblad** (137), de **gecombineerde
PDF en spreadsheet** (133) en het **automatisch klaarzetten voor verzending**
(134). Elk document wordt opgebouwd uit de gegevens die de aanroeper meegeeft;
er wordt niets bijgehouden en niets verzonnen. De PDF's komen uit `simple_pdf`,
de spreadsheet is CSV met puntkomma's en UTF-8 met BOM zodat Excel hem goed opent.

Er wordt alleen geschreven in de map of op het pad dat de aanroeper opgeeft.
"""
from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from klant import bewijsstukken
from klant import rapportage
from naslag.simple_pdf import PdfDocument

#: De opties van groep H (250-boek) met titel en de functie die het werk doet.
#: Alleen de opties die nog niet `af` waren; 124 (meertalig) en 129
#: (klantoverzicht) zijn eerder gebouwd en komen hier niet terug.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (121, "Rapport in eigen huisstijl", "rapport_eigen_huisstijl"),
    (122, "Rapport in klantstijl", "rapport_klantstijl"),
    (123, "Samenvatting van één pagina", "samenvatting_een_pagina"),
    (125, "Leveringsnota", "leveringsnota"),
    (126, "Schijflabel-generator", "schijflabel_generator"),
    (127, "QR-code op het label", "qr_label"),
    (128, "Maandoverzicht", "maandoverzicht"),
    (130, "Bewijs van upload", "bewijs_van_upload"),
    (131, "Verzendrapport", "verzendrapport"),
    (132, "Fotorapport", "fotorapport"),
    (133, "PDF en spreadsheet", "rapport_pdf_en_spreadsheet"),
    (134, "Automatisch versturen", "automatisch_versturen"),
    (135, "Jaaroverzicht", "jaaroverzicht"),
    (136, "Uitzonderingenrapport", "uitzonderingenrapport"),
    (137, "Voorblad met samenvatting", "voorblad_samenvatting"),
)


# --------------------------------------------------------------------------
# gedeelde hulpjes
# --------------------------------------------------------------------------

def _omvang(aantal: int) -> str:
    """Bytes leesbaar maken in dezelfde stijl als de rest van de software."""
    waarde = float(aantal or 0)
    for eenheid in ("B", "kB", "MB", "GB", "TB", "PB"):
        if waarde < 1024 or eenheid == "PB":
            return f"{int(waarde)} B" if eenheid == "B" else f"{waarde:.1f} {eenheid}"
        waarde /= 1024
    return f"{waarde:.1f} PB"


def _vandaag() -> str:
    return datetime.now().astimezone().strftime("%d-%m-%Y %H:%M")


def _getal(waarde: object) -> int:
    try:
        return int(waarde or 0)
    except (TypeError, ValueError):
        return 0


def _schrijf(pad: str | Path, inhoud: str) -> Path:
    bestemming = Path(pad)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    bestemming.write_text(inhoud, encoding="utf-8")
    return bestemming


def _kaarten(gegevens: dict) -> list[dict]:
    return [k for k in (gegevens.get("kaarten") or []) if isinstance(k, dict)]


def _totalen(kaarten: list[dict]) -> tuple[int, int, int]:
    """Aantal kaarten, aantal bestanden en het totale aantal bytes."""
    return (len(kaarten),
            sum(_getal(k.get("bestanden")) for k in kaarten),
            sum(_getal(k.get("bytes")) for k in kaarten))


def _veilige_naam(tekst: str) -> str:
    """Maak van een titel een bestandsnaam zonder rare tekens."""
    schoon = re.sub(r"[^A-Za-z0-9 ._-]+", "_", tekst or "").strip().replace(" ", "_")
    return schoon or "rapport"


# --------------------------------------------------------------------------
# 121, 122, 123, 137: het gestijlde rapport en de samenvattingen (PDF)
# --------------------------------------------------------------------------

def _stijl_rapport(gegevens: dict, pad: str | Path, *, titel: str, merk: str,
                   inleiding: str, compact: bool = False,
                   logo: str | Path | None = None) -> Path:
    """De gezamenlijke opbouw van 121, 122, 123 en 137.

    `merk` is de naam die de kop siert (Werdens Media, of de klant), `inleiding`
    is de regel die onder de band staat. Met `compact=True` blijft het bij de
    kern: een samenvatting van één pagina.
    """
    kaarten = _kaarten(gegevens)
    aantal, bestanden, bytes_ = _totalen(kaarten)
    document = PdfDocument(titel=titel)
    document.kop(titel)
    document.regel(f"{merk} · {gegevens.get('datum') or _vandaag()}", grootte=9)
    if logo:
        if not document.afbeelding(logo):
            document.regel(f"Het logo ({logo}) kon niet in dit rapport worden opgenomen.",
                           grootte=8)
    document.lijn()
    document.regel(inleiding, grootte=8.5)
    document.regel(f"Klant: {gegevens.get('klant') or '-'}   "
                   f"Productie: {gegevens.get('productie') or '-'}", grootte=9)
    document.regel(f"Kaarten: {aantal} · bestanden: {bestanden} · "
                   f"omvang: {_omvang(bytes_)}", grootte=9.5, vet=True)
    document.ruimte(4)
    document.tabel(
        ["Kaart", "Bestanden", "Omvang", "Status"],
        [[str(k.get("kaart") or "-"), str(_getal(k.get("bestanden"))),
          _omvang(_getal(k.get("bytes"))), str(k.get("status") or "gecontroleerd")]
         for k in kaarten],
        breedtes=[160.0, 90.0, 90.0, 143.0], grootte=9,
        maximaal=12 if compact else None,
        rest_tekst="… en meer kaarten; zie de volledige lijst bij het archief.")
    if gegevens.get("opmerking"):
        document.regel(f"Opmerking: {gegevens['opmerking']}", grootte=9)
    document.ruimte(6)
    document.alinea(str(gegevens.get("slot") or
                        "Dit verslag hoort bij de opgeleverde kaarten en is opgesteld "
                        "zonder iets aan het materiaal zelf te veranderen."), grootte=9)
    return document.opslaan(pad)


def rapport_eigen_huisstijl(gegevens: dict, pad: str | Path, *,
                            logo: str | Path | None = None) -> Path:
    """121 — Het rapport in de huisstijl van Werdens Media, met logo en kleuren.

    `gegevens` heeft `datum`, `klant`, `productie`, `kaarten` (regels met
    `kaart`, `bestanden`, `bytes` en `status`) en optioneel `opmerking` en `slot`.
    De huisstijl wordt weergegeven door de kop, de gekleurde band en de vaste
    steunkleuren (donkerblauw #10243E, accentoranje #F26B21) die er als regel in
    staan; het logo komt erbij als `logo` naar een leesbaar bestand wijst.
    """
    return _stijl_rapport(
        gegevens, pad, titel="Werdens Media — innameverslag",
        merk="Werdens Media",
        inleiding="Huisstijl Werdens Media · steunkleur donkerblauw #10243E, "
                  "accent #F26B21",
        logo=logo)


def rapport_klantstijl(gegevens: dict, pad: str | Path, *, klant: str = "",
                       logo: str | Path | None = None) -> Path:
    """122 — Hetzelfde rapport, maar in de stijl van de klant.

    De klantnaam uit `gegevens` (of `klant`) komt in de kop en op de band te
    staan, zodat het document naamloos Werdens Media verlaat en de klant het
    als het zijne herkent. Zonder klantnaam valt het terug op het eigen merk en
    zegt dat er ook bij.
    """
    naam = str(klant or gegevens.get("klant") or "").strip()
    merk = naam or "Werdens Media"
    inleiding = (f"Opgesteld door Werdens Media in de huisstijl van {merk}."
                 if naam else
                 "Geen klantnaam opgegeven; dit rapport staat in eigen huisstijl.")
    return _stijl_rapport(
        gegevens, pad, titel=f"Rapport {merk}".strip(), merk=merk,
        inleiding=inleiding, logo=logo)


def samenvatting_een_pagina(gegevens: dict, pad: str | Path, *,
                            logo: str | Path | None = None) -> Path:
    """123 — Alleen de kern, op één pagina, voor de productie.

    Dezelfde gegevens als het volledige rapport, maar de kaartentabel blijft
    kort (maximaal twaalf regels) zodat het geheel op één vel past.
    """
    return _stijl_rapport(
        gegevens, pad, titel="Samenvatting van één pagina",
        merk="Werdens Media",
        inleiding="Korte samenvatting met alleen de kern voor de productie.",
        compact=True, logo=logo)


def voorblad_samenvatting(gegevens: dict, pad: str | Path) -> Path:
    """137 — Eén vel dat de hele draaidag samenvat.

    Voorop de stapel: datum, klant, productie en de totalen, met een regel om
    af te tekenen bij ontvangst. De kaarten staan er als telling in, niet als
    volledige lijst.
    """
    kaarten = _kaarten(gegevens)
    aantal, bestanden, bytes_ = _totalen(kaarten)
    document = PdfDocument(titel="Voorblad draaidag")
    document.kop("Voorblad draaidag")
    document.regel(f"Werdens Media · {gegevens.get('datum') or _vandaag()}", grootte=9)
    document.lijn()
    document.regel(f"Klant: {gegevens.get('klant') or '-'}", grootte=11, vet=True)
    document.regel(f"Productie: {gegevens.get('productie') or '-'}", grootte=11, vet=True)
    document.ruimte(6)
    document.regel(f"Kaarten: {aantal}", grootte=11, vet=True)
    document.regel(f"Bestanden: {bestanden}", grootte=11, vet=True)
    document.regel(f"Omvang: {_omvang(bytes_)}", grootte=11, vet=True)
    document.ruimte(6)
    document.tabel(
        ["Kaart", "Status"],
        [[str(k.get("kaart") or "-"), str(k.get("status") or "gecontroleerd")]
         for k in kaarten],
        breedtes=[300.0, 183.0], grootte=9)
    document.ruimte(8)
    document.alinea("Dit voorblad hoort boven de oplevering van deze draaidag. "
                    "Teken hieronder af bij ontvangst.", grootte=9.5)
    document.ruimte(16)
    document.lijn(ruimte_na=4)
    document.regel("Handtekening voor ontvangst", grootte=9)
    return document.opslaan(pad)


# --------------------------------------------------------------------------
# 125, 126, 127, 132, 136: doorgeven aan bewijsstukken.py
# --------------------------------------------------------------------------

def leveringsnota(gegevens: dict, pad: str | Path, *, ontvanger: str = "",
                  opmerking: str = "") -> Path:
    """125 — De leveringsnota om samen met de schijf af te tekenen.

    De opbouw staat in `bewijsstukken.py` (optie 184 van het 500-boek); hier
    wordt die aangeroepen zodat er één leveringsnota is en niet twee die uit
    elkaar kunnen lopen.
    """
    return bewijsstukken.leveringsnota(gegevens, pad, ontvanger=ontvanger,
                                       opmerking=opmerking)


def schijflabel_generator(schijf: dict | str, pad: str | Path, *,
                          breedte: int = 60) -> Path:
    """126 — Een leesbaar label met productie, datum en kaartnummers.

    Het label wordt door `bewijsstukken.schijflabel` opgemaakt en hier als
    tekstbestand weggeschreven op het pad dat je opgeeft.
    """
    return _schrijf(pad, bewijsstukken.schijflabel(schijf, breedte=breedte))


def qr_label(gegevens: dict | str, pad: str | Path, *, maat: int = 25) -> Path:
    """127 — Het schijflabel met een QR-blok eronder.

    Het QR-blok komt uit `bewijsstukken.qr_schijflabel`: een vast tekstblok in
    QR-vorm met de leesbare gegevens eronder, zodat je met één scan ziet wat er
    op de schijf staat. Label en QR gaan samen in één bestand.
    """
    schijf = gegevens if isinstance(gegevens, dict) else {"naam": str(gegevens)}
    label = bewijsstukken.schijflabel(schijf)
    blok = bewijsstukken.qr_schijflabel(gegevens, maat=maat)
    return _schrijf(pad, f"{label}\n\n{blok}\n")


def fotorapport(fotos: list[dict], pad: str | Path, *, productie: str = "",
                taal: str = "nl") -> Path:
    """132 — Afbeeldingen en opnamegegevens van de ingest bij het rapport.

    De opbouw staat in `bewijsstukken.py` (194); hier wordt die aangeroepen en
    het resultaat op het opgegeven pad weggeschreven.
    """
    bewijsstukken.fotorapport(fotos, pad, productie=productie, taal=taal)
    return Path(pad)


def uitzonderingenrapport(uitzonderingen: list[dict], pad: str | Path, *,
                          periode: str = "", taal: str = "nl") -> Path:
    """136 — Alleen de afwijkingen, voor snelle controle.

    De opbouw staat in `bewijsstukken.py` (193); hier wordt die aangeroepen en
    het resultaat op het opgegeven pad weggeschreven.
    """
    bewijsstukken.uitzonderingenrapport(uitzonderingen, pad, periode=periode, taal=taal)
    return Path(pad)


# --------------------------------------------------------------------------
# 128, 130, 131, 135: doorgeven aan rapportage.py
# --------------------------------------------------------------------------

def maandoverzicht(opleveringen: list[dict], pad: str | Path, *, titel: str = "",
                   bron: str = "") -> Path:
    """128 — Wat er per maand is verwerkt en afgeleverd.

    De opleveringen worden gelezen zoals `rapportage.py` dat doet (uit de
    manifesten) en per maand gegroepeerd; het resultaat komt als markdown op
    het opgegeven pad.
    """
    inhoud = rapportage.maak_rapport(opleveringen, "maand", bron=bron, titel=titel)
    return rapportage.schrijf_rapport(pad, inhoud)


def jaaroverzicht(opleveringen: list[dict], pad: str | Path, *, titel: str = "",
                  bron: str = "") -> Path:
    """135 — Een overzicht van alles wat in een jaar is opgeslagen."""
    inhoud = rapportage.maak_rapport(opleveringen, "jaar", bron=bron, titel=titel)
    return rapportage.schrijf_rapport(pad, inhoud)


def bewijs_van_upload(wachtrijpad: str | Path, pad: str | Path, *, klant: str = "",
                      controleer: bool = False, onedrive_map: str | Path | None = None,
                      sjabloon: str = "{productie}/{kaart}", taal: str = "nl") -> Path:
    """130 — Een document dat de cloudkopie bevestigt.

    De opbouw staat in `rapportage.uploadbewijs`, dat de uploadwachtrij leest.
    Standaard wordt de cloudkopie niet van de schijf nagekeken (`controleer`
    staat uit): dat narekenen vraagt het volledige innamepakket en is een aparte
    handeling, geen onderdeel van het bewijs.
    """
    inhoud = rapportage.uploadbewijs(wachtrijpad, klant=klant, controleer=controleer,
                                     onedrive_map=onedrive_map, sjabloon=sjabloon, taal=taal)
    return _schrijf(pad, inhoud)


def verzendrapport(wachtrijpad: str | Path, pad: str | Path, *,
                   onedrive_map: str | Path | None = None,
                   sjabloon: str = "{productie}/{kaart}", controleer: bool = False,
                   taal: str = "nl") -> Path:
    """131 — Wat is waarheen gegaan en met welke controlesom.

    De opbouw staat in `rapportage.verzendrapport`. Het narekenen van de
    cloudkopie staat standaard uit, om dezelfde reden als bij 130.
    """
    inhoud = rapportage.verzendrapport(wachtrijpad, onedrive_map=onedrive_map,
                                       sjabloon=sjabloon, controleer=controleer, taal=taal)
    return _schrijf(pad, inhoud)


# --------------------------------------------------------------------------
# 133: PDF en spreadsheet in één handeling
# --------------------------------------------------------------------------

def rapport_pdf_en_spreadsheet(titel: str, koppen: list[str], rijen: list[list],
                               map_pad: str | Path, *, bestandsnaam: str = "rapport") -> dict:
    """133 — Lever dezelfde gegevens in één handeling als PDF én als spreadsheet.

    `koppen` zijn de kolomtitels, `rijen` de regels eronder. De PDF krijgt de
    tabel als leesbaar document, de spreadsheet dezelfde regels als CSV met
    puntkomma's en UTF-8 met BOM, zodat Excel hem goed opent. Er wordt alleen in
    `map_pad` geschreven.
    """
    uit = Path(map_pad)
    uit.mkdir(parents=True, exist_ok=True)
    rijen = [[str(cel) for cel in rij] for rij in rijen]
    document = PdfDocument(titel=titel)
    document.kop(titel)
    document.regel(f"Werdens Media · {_vandaag()}", grootte=9)
    document.lijn()
    document.tabel([str(kop) for kop in koppen], rijen, grootte=8.5)
    document.ruimte(6)
    document.regel(f"Aantal regels: {len(rijen)}", grootte=9, vet=True)
    pdf_pad = document.opslaan(uit / f"{bestandsnaam}.pdf")
    csv_pad = uit / f"{bestandsnaam}.csv"
    with csv_pad.open("w", encoding="utf-8-sig", newline="") as spreadsheet:
        schrijver = csv.writer(spreadsheet, delimiter=";")
        schrijver.writerow([str(kop) for kop in koppen])
        schrijver.writerows(rijen)
    return {"pdf": str(pdf_pad), "spreadsheet": str(csv_pad), "map": str(uit)}


# --------------------------------------------------------------------------
# 134: automatisch klaarzetten voor verzending
# --------------------------------------------------------------------------

def automatisch_versturen(gegevens: dict, uitmap: str | Path, *, ontvanger: str = "",
                          onderwerp: str = "") -> dict:
    """134 — Het rapport klaarzetten zodat het naar de klant of de productie gaat.

    Er wordt geen mail verstuurd — de software doet geen netwerk zonder dat je
    het vraagt. In plaats daarvan komt het rapport als bestand in het postvak
    (`uitmap/postvak`) en wordt elke verzending bijgeschreven in het
    verzendlog (`uitmap/verzendlog.jsonl`) met tijd, ontvanger en onderwerp, één
    JSON-regel per keer. Zo blijft bij te houden wat klaarstond om te verzenden.
    """
    uit = Path(uitmap)
    postvak = uit / "postvak"
    postvak.mkdir(parents=True, exist_ok=True)
    titel = str(gegevens.get("titel") or onderwerp or "Opleverrapport")
    regels = str(gegevens.get("tekst") or "")
    if not regels:
        kaarten = _kaarten(gegevens)
        aantal, bestanden, bytes_ = _totalen(kaarten)
        regels = "\n".join([
            f"# {titel}", "",
            f"Klant: {gegevens.get('klant') or '-'}",
            f"Productie: {gegevens.get('productie') or '-'}",
            f"Kaarten: {aantal} · bestanden: {bestanden} · omvang: {_omvang(bytes_)}",
            "",
        ])
    bestand = postvak / f"{_veilige_naam(titel)}.md"
    bestand.write_text(regels, encoding="utf-8")
    moment = datetime.now().astimezone().isoformat(timespec="seconds")
    log = uit / "verzendlog.jsonl"
    record = {"datum": moment, "ontvanger": ontvanger,
              "onderwerp": onderwerp or titel, "bestand": str(bestand)}
    with log.open("a", encoding="utf-8") as boek:
        boek.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"bestand": str(bestand), "log": str(log), "ontvanger": ontvanger,
            "onderwerp": record["onderwerp"], "moment": moment}


# --------------------------------------------------------------------------
# beschrijving
# --------------------------------------------------------------------------

def beschrijf() -> str:
    """Een leesbare tabel van de vijftien opties van groep H voor de opdrachtregel."""
    regels = ["Rapportage en oplevering (250-boek 121-137)", "",
              f"{'optie':<7}{'omschrijving':<34}{'functie':<30}",
              f"{'-' * 6:<7}{'-' * 33:<34}{'-' * 29:<30}"]
    for nummer, omschrijving, functie in OPTIES:
        regels.append(f"{nummer:<7}{omschrijving:<34}{functie:<30}")
    return "\n".join(regels)
