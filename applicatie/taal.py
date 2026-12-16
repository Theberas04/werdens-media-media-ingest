"""Tweetalige teksten (Nederlands en Engels) voor rapporten en documenten.

Alles wat de klant of de boekhouding leest, kan in het Nederlands, in het Engels
of in beide talen naast elkaar. Elke tekst staat één keer in ``TEKSTEN`` met een
Nederlandse en een Engelse versie; ontbreekt er een, dan zegt een test dat — een
half vertaald rapport is erger dan geen vertaling.

Gebruik::

    from applicatie.taal import t
    t("klant", "beide")        -> "Klant / Client"
    t("klant", "en")           -> "Client"
    t("aantal_bestanden", "nl", n=3) -> "3 bestand(en)"
"""
from __future__ import annotations

TALEN = ("nl", "en", "beide")

# Elke sleutel heeft een Nederlandse en een Engelse tekst. Plaatshouders tussen
# accolades worden met ``str.format`` gevuld.
TEKSTEN: dict[str, dict[str, str]] = {
    # Algemeen
    "gemaakt_op": {"nl": "Gemaakt op {moment}", "en": "Created on {moment}"},
    "bron": {"nl": "bron: {bron}", "en": "source: {bron}"},
    "onbekend": {"nl": "onbekend", "en": "unknown"},
    "geen_waarde": {"nl": "—", "en": "—"},
    "zonder_klant": {"nl": "zonder klant", "en": "without client"},
    "zonder_productie": {"nl": "zonder productienaam", "en": "without production name"},
    "zonder_kaart": {"nl": "zonder kaartnummer", "en": "without card number"},
    "alles": {"nl": "alles", "en": "everything"},
    # Rapportsoorten en kop
    "soort_maand": {"nl": "Maand", "en": "Month"},
    "soort_jaar": {"nl": "Jaar", "en": "Year"},
    "soort_klant": {"nl": "Klant", "en": "Client"},
    "soort_productie": {"nl": "Productie", "en": "Production"},
    "soort_kaart": {"nl": "Kaart", "en": "Card"},
    "titel_alles": {"nl": "Overzicht van alle opleveringen", "en": "Overview of all deliveries"},
    "geen_opleveringen": {"nl": "Geen opleveringen gevonden.", "en": "No deliveries found."},
    # Totalen
    "opleveringen": {"nl": "Opleveringen", "en": "Deliveries"},
    "bestanden": {"nl": "Bestanden", "en": "Files"},
    "samen": {"nl": "Samen", "en": "Total"},
    "kaarten": {"nl": "Kaarten", "en": "Cards"},
    "klanten": {"nl": "Klanten", "en": "Clients"},
    "periode": {"nl": "Periode", "en": "Period"},
    "plus_zonder_klant": {"nl": "plus {aantal} zonder klantnaam in het manifest",
                          "en": "plus {aantal} without a client name in the manifest"},
    "let_op_bestanden": {"nl": "Let op: {overgeslagen} overgeslagen en {mislukt} mislukt bestand(en)",
                         "en": "Note: {overgeslagen} skipped and {mislukt} failed file(s)"},
    # Tabelkoppen
    "kop_datum": {"nl": "Datum", "en": "Date"},
    "kop_klant": {"nl": "Klant", "en": "Client"},
    "kop_productie": {"nl": "Productie", "en": "Production"},
    "kop_kaart": {"nl": "Kaart", "en": "Card"},
    "kop_bestanden": {"nl": "Bestanden", "en": "Files"},
    "kop_omvang": {"nl": "Omvang", "en": "Size"},
    "kop_waar": {"nl": "Waar", "en": "Where"},
    "kop_status": {"nl": "Status", "en": "Status"},
    "kop_doel": {"nl": "Doel", "en": "Destination"},
    "kop_afgerond": {"nl": "Afgerond", "en": "Completed"},
    "kop_kopie": {"nl": "Kopie", "en": "Copy"},
    # Uploadbewijs
    "titel_uploadbewijs": {"nl": "Uploadbewijs", "en": "Upload confirmation"},
    "uploadbewijs_inleiding": {
        "nl": "Hieronder staat per afgeronde upload waar de kopie in de cloud staat en of die kopie nog klopt. {klaar} van {totaal} taak(en) is voltooid.",
        "en": "Below is, per completed upload, where the copy sits in the cloud and whether that copy is still correct. {klaar} of {totaal} task(s) completed."},
    "nog_geen_upload": {"nl": "Nog geen upload afgerond; er valt niets te bevestigen.",
                        "en": "No upload completed yet; there is nothing to confirm."},
    "doel_in_cloud": {"nl": "Doel in de cloud", "en": "Cloud destination"},
    "geupload": {"nl": "Geüpload", "en": "Uploaded"},
    "afgerond_op": {"nl": "Afgerond op", "en": "Completed on"},
    "kopie_nu": {"nl": "Kopie nu", "en": "Copy now"},
    "media_en_manifest": {"nl": "{media} mediabestand(en) en het manifest",
                          "en": "{media} media file(s) and the manifest"},
    "aantal_bestanden": {"nl": "{aantal} bestand(en)", "en": "{aantal} file(s)"},
    "doel_vastgelegd": {"nl": "vastgelegd bij de upload", "en": "recorded at upload time"},
    "doel_herberekend": {"nl": "opnieuw berekend uit het padsjabloon",
                         "en": "recalculated from the path template"},
    "doel_onbekend": {"nl": "onbekend (deze taak is van vóór het vastleggen van het doelpad; geef --onedrive-map mee)",
                      "en": "unknown (this task predates the recorded destination; pass --onedrive-map)"},
    "let_op_kopieen": {"nl": "Let op: niet elke kopie is nu als in orde bevestigd — {lijst}. Controleer dit voordat je de SSD-kopie als reserve laat vervallen.",
                       "en": "Note: not every copy is currently confirmed as correct — {lijst}. Check this before letting the SSD copy go as a reserve."},
    "certutil_uitleg": {"nl": "Met de controlewaarde in het manifest kun je dit zelf narekenen: open een opdrachtvenster in de map op de cloud en gebruik `certutil -hashfile \"bestandsnaam\" SHA256`.",
                        "en": "You can verify this yourself with the checksum in the manifest: open a command window in the cloud folder and use `certutil -hashfile \"filename\" SHA256`."},
    # Statussen van de cloudkopie
    "status_in_orde": {"nl": "in orde", "en": "in order"},
    "status_ontbreekt": {"nl": "ontbreekt", "en": "missing"},
    "status_zonder_manifest": {"nl": "zonder manifest", "en": "manifest missing"},
    "status_afwijking": {"nl": "afwijking", "en": "mismatch"},
    "status_onbekend": {"nl": "onbekend", "en": "unknown"},
    "status_niet_nagekeken": {"nl": "niet nagekeken", "en": "not checked"},
    "melding_in_orde": {"nl": "Alle bestanden komen overeen met het manifest.",
                        "en": "All files match the manifest."},
    "melding_ontbreekt": {"nl": "De map staat niet (meer) op deze computer: {pad}",
                          "en": "The folder is no longer on this computer: {pad}"},
    "melding_zonder_manifest": {"nl": "Wel de map, maar geen {manifest}; niet te controleren.",
                                "en": "The folder is there, but no {manifest}; cannot be checked."},
    "melding_afwijking": {"nl": "Er is een verschil met het manifest.",
                          "en": "There is a difference from the manifest."},
    "melding_geen_doel": {"nl": "Geen doelpad bekend.", "en": "No destination known."},
    # Verzendrapport
    "titel_verzendrapport": {"nl": "Verzendrapport", "en": "Transfer report"},
    "taken_in_wachtrij": {"nl": "Taken in de wachtrij", "en": "Tasks in the queue"},
    "verzonden": {"nl": "Verzonden", "en": "Sent"},
    "in_uploads": {"nl": "{aantal} upload(s)", "en": "{aantal} upload(s)"},
    "niet_gelukt": {"nl": "Niet gelukt", "en": "Unsuccessful"},
    "pogingen": {"nl": "pogingen: {aantal}", "en": "attempts: {aantal}"},
    "onbekende_fout": {"nl": "onbekende fout", "en": "unknown error"},
    # Statussen in de wachtrij
    "wachtrij_voltooid": {"nl": "voltooid", "en": "completed"},
    "wachtrij_wachtend": {"nl": "wachtend", "en": "waiting"},
    "wachtrij_mislukt": {"nl": "mislukt", "en": "failed"},
    # Prijzen
    "prijs_titel": {"nl": "Prijsindicatie", "en": "Price indication"},
    "prijs_dienst": {"nl": "Dienst", "en": "Service"},
    "prijs_tarief": {"nl": "Tarief", "en": "Rate"},
    "prijs_aantal": {"nl": "Aantal", "en": "Quantity"},
    "prijs_bedrag": {"nl": "Bedrag", "en": "Amount"},
    "prijs_subtotaal": {"nl": "Subtotaal", "en": "Subtotal"},
    "prijs_korting": {"nl": "Korting", "en": "Discount"},
    "prijs_btw": {"nl": "Btw", "en": "VAT"},
    "prijs_totaal": {"nl": "Totaal", "en": "Total"},
    "prijs_in": {"nl": "in euro", "en": "in euro"},
    "prijs_omgerekend": {"nl": "omgerekend in dollar tegen koers {koers}",
                         "en": "converted to dollar at rate {koers}"},
    "prijs_geen_koers": {"nl": "geen dollarkoers bekend; geef --koers of zet \"usd_koers\" in tarieven.json",
                         "en": "no dollar rate known; pass --koers or set \"usd_koers\" in tarieven.json"},
    # Klantoverzicht en facturatie
    "titel_klantoverzicht": {"nl": "Klantoverzicht", "en": "Client overview"},
    "kop_maand": {"nl": "Maand", "en": "Month"},
    "kop_tb": {"nl": "TB", "en": "TB"},
    "dienst_innemen": {"nl": "Innemen van kaarten", "en": "Card ingest"},
    "dienst_archiveren": {"nl": "Archiveren en bewaren", "en": "Archiving and storage"},
    "dienst_uploaden": {"nl": "Uploaden naar de cloud", "en": "Upload to the cloud"},
    "betaaltermijn": {"nl": "Te betalen binnen {dagen} dagen", "en": "Payable within {dagen} days"},
    "betaaltermijn_kort": {"nl": "Betaaltermijn (dagen)", "en": "Payment term (days)"},
    "facturatie_grens": {
        "nl": "Deze bedragen gaan over innemen, archiveren en uploaden per terabyte. Uren op locatie en voorrijkosten staan niet in het manifest en moeten er met de hand bij; een draaidag is geen kaart.",
        "en": "These amounts cover ingest, archiving and upload per terabyte. Hours on location and call-out charges are not in the manifest and must be added by hand; a shoot day is not a card."},
}


def t(sleutel: str, taal: str = "nl", **waarden) -> str:
    """Geef de tekst in één taal, of beide talen naast elkaar.

    ``taal`` is ``nl``, ``en`` of ``beide``; bij ``beide`` komen de twee teksten
    naast elkaar te staan, gescheiden door `` / ``.
    """
    if taal not in TALEN:
        raise ValueError(f"Onbekende taal: {taal}. Kies nl, en of beide.")
    if sleutel not in TEKSTEN:
        raise KeyError(f"Onbekende tekstsleutel: {sleutel}")
    stukken = {}
    for naam in ("nl", "en"):
        ruw = TEKSTEN[sleutel][naam]
        stukken[naam] = ruw.format(**waarden) if waarden else ruw
    if taal == "beide":
        if stukken["nl"] == stukken["en"]:
            return stukken["nl"]
        return f"{stukken['nl']} / {stukken['en']}"
    return stukken[taal]


def controleer_talen() -> list[str]:
    """Keur de teksten: elke sleutel moet in beide talen gevuld zijn."""
    problemen: list[str] = []
    for sleutel, versies in TEKSTEN.items():
        for naam in ("nl", "en"):
            if not str(versies.get(naam, "")).strip():
                problemen.append(f"{sleutel} mist de tekst in het {naam}")
    return problemen
