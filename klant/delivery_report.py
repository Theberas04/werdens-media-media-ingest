"""Afleverbewijs (PDF) en hashlijst (CSV) bij een ingest.

Het afleverbewijs is bedoeld om mee te geven aan de klant, de eindregie of het
archief: welke kaart het was, welke productie, welke bestanden met welke
controlewaarde, naar welke bestemmingen, en een veld voor een handtekening. De
hashlijst is dezelfde lijst als spreadsheet.

Beide komen rechtstreeks uit het resultaat van `ingest_card`, zodat er geen
tweede administratie naast de ingest ontstaat.
"""
from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path

from naslag.simple_pdf import PdfDocument

CSV_KOLOMMEN = ["kaart_id", "productie", "bestand", "grootte_bytes", "sha256", "status",
                "organisatie", "gemaakt_utc"]


def _omvang(tekst: int) -> str:
    waarde = float(tekst or 0)
    for eenheid in ("B", "kB", "MB", "GB", "TB"):
        if waarde < 1024 or eenheid == "TB":
            return f"{waarde:.1f} {eenheid}" if eenheid != "B" else f"{int(waarde)} B"
        waarde /= 1024
    return f"{waarde:.1f} TB"


def _datum(iso: str) -> str:
    try:
        moment = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone().strftime("%d-%m-%Y %H:%M")


def hashlijst_csv(resultaat: dict, pad: str | Path) -> Path:
    """Schrijf de controlelijst als spreadsheet (puntkomma, UTF-8 met BOM)."""
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    manifest = resultaat.get("manifest") or {}
    kaart = str(manifest.get("card_id") or resultaat.get("card_id") or "")
    productie = str(manifest.get("shoot") or resultaat.get("shoot") or "")
    gemaakt = str(manifest.get("created_utc") or "")
    bestanden = manifest.get("files") or []
    mislukt = {str(item.get("path")) for item in (resultaat.get("failed_files") or [])}
    with pad.open("w", encoding="utf-8-sig", newline="") as bestand:
        schrijver = csv.writer(bestand, delimiter=";")
        schrijver.writerow(CSV_KOLOMMEN)
        for item in bestanden:
            rel = str(item.get("path", ""))
            schrijver.writerow([kaart, productie, rel, item.get("size", ""), item.get("sha256", ""),
                                "mislukt" if rel in mislukt else "gecontroleerd",
                                manifest.get("organization", "Werdens Media"), gemaakt])
        for item in (resultaat.get("failed_files") or []):
            schrijver.writerow([kaart, productie, item.get("path", ""), "", "",
                                "mislukt", manifest.get("organization", "Werdens Media"), gemaakt])
    return pad


def afleverbewijs_pdf(resultaat: dict, pad: str | Path, *, schermafdruk: str | Path | None = None,
                      ontvanger: str = "", opmerking: str = "") -> Path:
    """Schrijf het afleverbewijs als PDF, met ruimte voor een handtekening."""
    pad = Path(pad)
    manifest = resultaat.get("manifest") or {}
    kaart = str(manifest.get("card_id") or resultaat.get("card_id") or "")
    productie = str(manifest.get("shoot") or resultaat.get("shoot") or "")
    bestanden = manifest.get("files") or []
    mislukt = resultaat.get("failed_files") or []
    overgeslagen = resultaat.get("skipped_files") or []
    bestemmingen = resultaat.get("destinations") or []
    document = PdfDocument(titel="Afleverbewijs media-inname")

    document.kop("Afleverbewijs media-inname")
    document.regel(f"Werdens Media · {_datum(str(manifest.get('created_utc', '')))}",
                   grootte=9)
    document.lijn()
    document.tabel(
        ["Kaart", "Productie", "Status", "Bestanden", "Omvang"],
        [[kaart, productie, "gecontroleerd" if resultaat.get("status") == "verified" else
          str(resultaat.get("status", "")), str(resultaat.get("file_count", 0)),
          _omvang(int(resultaat.get("bytes") or 0))]],
        breedtes=[100.0, 150.0, 90.0, 70.0, 73.0], grootte=9)
    document.ruimte(4)
    document.regel("Bestemmingen en controle", vet=True)
    for nummer, bestemming in enumerate(bestemmingen, start=1):
        document.regel(f"  {nummer}. {bestemming}", grootte=9)
    document.regel(f"  Controle: SHA-256, elke bestemming teruggelezen; "
                   f"{len(bestemmingen)} onafhankelijke kopie(ën) gecontroleerd.", grootte=9)
    if resultaat.get("resumed_files"):
        document.regel(f"  Hergebruikt uit een eerdere poging: {resultaat['resumed_files']} bestand(en).",
                       grootte=9)
    if overgeslagen:
        document.regel(f"  Overgeslagen: {len(overgeslagen)} systeembestand(en) of thumbnail(s).",
                       grootte=9)
    if mislukt:
        document.regel(f"  Niet gelukt: {len(mislukt)} bestand(en); zie de regel eronder.", grootte=9)
        for item in mislukt[:10]:
            document.regel(f"    - {item.get('path', '')}: {item.get('reason', '')}", grootte=8)
    temperatuur = resultaat.get("temperature") or {}
    if temperatuur.get("hoogste_temperatuur_c") is not None:
        document.regel(f"  Hoogste gemeten schijftemperatuur tijdens de ingest: "
                       f"{temperatuur['hoogste_temperatuur_c']:.0f} °C.", grootte=9)
    for waarschuwing in (resultaat.get("warnings") or []):
        document.regel(f"  Let op: {waarschuwing}", grootte=9)
    document.ruimte(6)
    document.regel("Controlelijst (SHA-256 per bestand)", vet=True)
    document.regel("De volledige controlewaarden staan in de bijbehorende hashlijst (CSV).",
                   grootte=8)
    document.tabel(["#", "Bestand", "Grootte", "SHA-256"],
                   [[str(index), str(item.get("path", "")), _omvang(int(item.get("size") or 0)),
                     str(item.get("sha256", ""))[:24] + "…"]
                    for index, item in enumerate(bestanden, start=1)],
                   breedtes=[24.0, 235.0, 60.0, 164.0], grootte=7.5)
    if schermafdruk:
        document.pagina_einde()
        document.regel("Schermafdruk van het resultaat", vet=True)
        if not document.afbeelding(schermafdruk):
            document.alinea("De schermafdruk kon niet in dit bewijs worden opgenomen; het bestand "
                            f"staat naast dit bewijs: {schermafdruk}", grootte=9)
    document.pagina_einde()
    document.kop("Ondertekening", grootte=14)
    document.alinea("Hiermee wordt verklaard dat de hierboven genoemde bestanden van de kaart zijn "
                    "overgezet en dat elke bestemming is teruggelezen en met SHA-256 is vergeleken. "
                    "De originele kaart blijft ongewijzigd bewaard tot een extra onafhankelijke "
                    "kopie is gecontroleerd.", grootte=9.5)
    document.ruimte(10)
    document.regel(f"Naam ontvanger: {ontvanger}", grootte=10)
    document.ruimte(24)
    document.lijn(ruimte_na=4)
    document.regel("Handtekening ontvanger", grootte=9)
    document.ruimte(20)
    document.lijn(ruimte_na=4)
    document.regel("Datum", grootte=9)
    if opmerking:
        document.ruimte(10)
        document.regel(f"Opmerking: {opmerking}", grootte=9)
    return document.opslaan(pad)


def bewijs_bij_ingest(resultaat: dict, map_pad: str | Path, *, schermafdruk: str | Path | None = None,
                      ontvanger: str = "", opmerking: str = "") -> dict:
    """Schrijf zowel de hashlijst als het afleverbewijs in één map."""
    doel = Path(map_pad)
    doel.mkdir(parents=True, exist_ok=True)
    kaart = str((resultaat.get("manifest") or {}).get("card_id") or resultaat.get("card_id") or "kaart")
    productie = str((resultaat.get("manifest") or {}).get("shoot")
                    or resultaat.get("shoot") or "productie")
    basis = f"{kaart}_{productie}".replace(" ", "_")
    csv_pad = hashlijst_csv(resultaat, doel / f"{basis}_hashlijst.csv")
    pdf_pad = afleverbewijs_pdf(resultaat, doel / f"{basis}_afleverbewijs.pdf",
                                schermafdruk=schermafdruk, ontvanger=ontvanger, opmerking=opmerking)
    return {"csv": str(csv_pad), "pdf": str(pdf_pad), "folder": str(doel)}
