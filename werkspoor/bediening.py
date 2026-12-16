"""Gebruiksgemak en bediening: groep R van het 500-boek (opties 341-360).

Deze module gaat niet over de kaarten of de schijf, maar over de mens die achter
de computer zit. Alles wat het scherm aangenaam en bestuurbaar maakt, is hier als
rekenwerk uitgewerkt, zodat het te testen is zonder een venster te openen.

De negentien opties vallen in een paar groepen uiteen:

* **Snel bedienen** (341, 347-350): een tabel die toetsaanslagen, gesproken
  woorden, vingertikken en muisklikken aan dezelfde opdrachten koppelt, plus de
  volgorde waarin je met Tab door de bediening loopt.
* **Kleur en maat** (342-345): het thema als een echt woordenboek met kleuren en
  maten, dat op contrast en leesbaarheid wordt nagerekend.
* **Zien wat er gebeurt** (351-353): de voortgangsbalk, de voortgang per bestand
  en het pictogram met een tekstterugval als een pictogram ontbreekt.
* **Uitleggen en helpen** (354-356): uitleg per scherm, de eerste-keer-rondleiding
  en een functie die een technische fout in gewone taal omzet.
* **Terug kunnen** (357-360): een stapel omkeerbare handelingen, het
  bevestigingsvenster, de veilige naam voor een schermafdruk en het logboek als
  CSV-bestand.

Het scherm zelf wordt door andere modules gebouwd; hier staat alleen het
rekenkundige en tekstuele werk. Er wordt geen venster geopend.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# --------------------------------------------------------------------------
# Kleur- en contrastrekentrant (gedeeld door 342-345)
# --------------------------------------------------------------------------

def _kleur_naar_rgb(kleur: str) -> tuple[int, int, int]:
    """Zet een kleurcode als `#rrggbb` of `#rgb` om in drie getallen 0-255."""
    code = str(kleur).strip().lstrip("#")
    if len(code) == 3:
        code = "".join(teken * 2 for teken in code)
    if len(code) != 6:
        raise ValueError(f"Onbekende kleurcode: {kleur!r}")
    try:
        return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError as fout:
        raise ValueError(f"Onbekende kleurcode: {kleur!r}") from fout


def _kanaal(waarde: int) -> float:
    """De relatieve helderheid van één kleurkanaal, volgens de WCAG-formule."""
    deel = waarde / 255
    return deel / 12.92 if deel <= 0.03928 else ((deel + 0.055) / 1.055) ** 2.4


def _luminantie(kleur: str) -> float:
    """De relatieve luminantie van een kleur (0 = zwart, 1 = wit)."""
    rood, groen, blauw = _kleur_naar_rgb(kleur)
    return (0.2126 * _kanaal(rood) + 0.7152 * _kanaal(groen) + 0.0722 * _kanaal(blauw))


def contrast(voorgrond: str, achtergrond: str) -> float:
    """De contrastverhouding tussen twee kleuren, tussen 1 en 21.

    Een verhouding van 4,5 of hoger is leesbaar voor gewone tekst; 3,0 is de
    ondergrens voor grote letters.
    """
    licht = max(_luminantie(voorgrond), _luminantie(achtergrond))
    donker = min(_luminantie(voorgrond), _luminantie(achtergrond))
    return round((licht + 0.05) / (donker + 0.05), 2)


#: Onder deze verhouding is gewone tekst niet meer prettig leesbaar.
CONTRAST_MINIMAAL = 4.5


def _thema(naam: str, *, achtergrond: str, voorgrond: str, accent: str,
           waarschuwing: str, lettergrootte: float = 11.0,
           regelafstand: float = 1.4, knoppen_hoogte: int = 32) -> dict:
    """Bouw het thema als woordenboek op en reken meteen het contrast na."""
    thema = {
        "naam": naam,
        "achtergrond": achtergrond,
        "voorgrond": voorgrond,
        "accent": accent,
        "waarschuwing": waarschuwing,
        "lettergrootte": lettergrootte,
        "regelafstand": regelafstand,
        "knoppen_hoogte": knoppen_hoogte,
    }
    thema.update(thema_controleren(thema))
    return thema


def thema_controleren(thema: dict) -> dict:
    """342-345 — Reken alle contrasten van een thema na op leesbaarheid."""
    tekst = contrast(thema["voorgrond"], thema["achtergrond"])
    accent = contrast(thema["accent"], thema["achtergrond"])
    waarschuwing = contrast(thema["waarschuwing"], thema["achtergrond"])
    leesbaar = min(tekst, accent, waarschuwing) >= CONTRAST_MINIMAAL
    return {
        "contrast_tekst": tekst,
        "contrast_accent": accent,
        "contrast_waarschuwing": waarschuwing,
        "leesbaar": leesbaar,
        "tekst": (f"Alles boven {CONTRAST_MINIMAAL} — goed leesbaar."
                  if leesbaar else
                  f"Te weinig contrast (tekst {tekst}); donkere of lichtere kleuren kiezen."),
    }


# --------------------------------------------------------------------------
# 341: sneltoetsen
# --------------------------------------------------------------------------

#: De standaardkoppeling van toetsaanslagen aan opdrachten.
SNELTOETSEN: dict[str, str] = {
    "Ctrl+N": "nieuwe-import",
    "Ctrl+O": "kaart-openen",
    "Ctrl+S": "opslaan",
    "Ctrl+Z": "ongedaan-maken",
    "Ctrl+Shift+Z": "opnieuw",
    "Ctrl+E": "logboek-exporteren",
    "Ctrl+P": "schermafdruk",
    "F1": "uitleg",
    "F5": "vernieuwen",
    "Escape": "sluiten",
}

#: De volgorde waarin de toetsen op het scherm horen te staan.
_MODIFICATIEVEN = ("Ctrl", "Alt", "Shift")


def toets_normaliseren(combinatie: str) -> str:
    """341 — Schrijf een toetsaanslag op één vaste manier op: `Ctrl+Shift+Z`."""
    delen = [deel.strip() for deel in str(combinatie).split("+") if deel.strip()]
    modifiers, toets = [], ""
    for deel in delen:
        laag = deel.lower()
        if laag in ("ctrl", "control"):
            modifiers.append("Ctrl")
        elif laag in ("alt", "option"):
            modifiers.append("Alt")
        elif laag == "shift":
            modifiers.append("Shift")
        else:
            toets = deel.upper() if len(deel) == 1 else deel.capitalize()
    modifiers = [naam for naam in _MODIFICATIEVEN if naam in modifiers]
    return "+".join(modifiers + ([toets] if toets else []))


def sneltoetsen(tabel: dict[str, str] | None = None) -> dict:
    """341 — De koppeling van toetsaanslagen aan opdrachten, met dubbele eruit.

    Twee verschillende schrijfwijzen van dezelfde toets (bijvoorbeeld `ctrl+n`
    en `Ctrl+N`) worden op elkaar gelegd; komt dezelfde toets twee keer voor, dan
    wordt dat gemeld in plaats van stilletjes de laatste te kiezen.
    """
    tabel = tabel or SNELTOETSEN
    groepen: dict[str, list[str]] = defaultdict(list)
    for combinatie in tabel:
        groepen[toets_normaliseren(combinatie)].append(combinatie)
    genormaliseerd = {sleutel: tabel[groep[0]] for sleutel, groep in groepen.items()}
    conflicten = {sleutel: groep for sleutel, groep in groepen.items() if len(groep) > 1}
    return {
        "tabel": genormaliseerd,
        "aantal": len(genormaliseerd),
        "conflicten": conflicten,
        "tekst": (f"{len(genormaliseerd)} sneltoetsen, geen dubbele."
                  if not conflicten else
                  "Dubbele sneltoets(en): " + ", ".join(sorted(conflicten)) + "."),
    }


def opdracht_voor(aanvraag: str, tabel: dict[str, str] | None = None) -> dict:
    """341 — Wat deze toetsaanslag doet; onbekend wordt gezegd, niet geraden."""
    tabel = tabel or SNELTOETSEN
    genormaliseerd = {toets_normaliseren(combinatie): opdracht
                      for combinatie, opdracht in tabel.items()}
    sleutel = toets_normaliseren(aanvraag)
    opdracht = genormaliseerd.get(sleutel)
    return {
        "toets": sleutel,
        "opdracht": opdracht,
        "gevonden": opdracht is not None,
        "tekst": (f"{sleutel} hoort bij {opdracht}." if opdracht
                  else f"{sleutel} is niet toegewezen."),
    }


# --------------------------------------------------------------------------
# 342-345: thema's, letters en kleuren
# --------------------------------------------------------------------------

def donkere_modus() -> dict:
    """342 — Het donkere thema als woordenboek met kleuren en maten."""
    return _thema("donker", achtergrond="#1e1e1e", voorgrond="#ececec",
                  accent="#66b3ff", waarschuwing="#ffcc66")


def lichte_modus() -> dict:
    """343 — Het lichte thema als woordenboek met kleuren en maten."""
    return _thema("licht", achtergrond="#ffffff", voorgrond="#1a1a1a",
                  accent="#0057b8", waarschuwing="#8a4b00")


def grote_letters(basis: dict | None = None, *, factor: float = 1.5) -> dict:
    """344 — Hetzelfde thema, maar met grotere letters en ruimere regels.

    De letters, de regelafstand en de hoogte van de knoppen groeien met dezelfde
    factor mee, zodat het thema in verhouding blijft.
    """
    if factor <= 0:
        raise ValueError("De vergrotingsfactor moet groter dan nul zijn")
    basis = basis or donkere_modus()
    thema = dict(basis)
    thema["naam"] = f"{basis['naam']}-groot"
    thema["lettergrootte"] = round(basis["lettergrootte"] * factor, 1)
    thema["regelafstand"] = round(basis["regelafstand"] * factor, 2)
    thema["knoppen_hoogte"] = round(basis["knoppen_hoogte"] * factor)
    return thema


#: Een palet dat rood en groen niet als enige verschil gebruikt (op een lichte
#: achtergrond). De kleuren zijn donker genoeg om leesbaar te blijven.
KLEURENBLIND_PALET = {
    "accent": "#0060a0",
    "waarschuwing": "#8a5a00",
    "goed": "#007a5e",
    "fout": "#b3490f",
}

#: Hetzelfde palet in lichte tinten, voor een donkere achtergrond.
KLEURENBLIND_PALET_DONKER = {
    "accent": "#6cb6ff",
    "waarschuwing": "#ffb84d",
    "goed": "#4ecca3",
    "fout": "#ff9e80",
}


def kleurenblindvriendelijk(basis: dict | None = None) -> dict:
    """345 — Vervang de kleuren door een palet dat rood en groen niet verwart.

    Rood en groen lijken op elkaar voor veel mensen; dit palet onderscheidt de
    standen door blauw, oranje en oker. Op een donkere achtergrond worden de
    lichte tinten gebruikt, zodat het contrast goed blijft; daarna wordt het
    contrast opnieuw nagerekend.
    """
    basis = basis or lichte_modus()
    donker = _luminantie(basis["achtergrond"]) < 0.5
    palet = KLEURENBLIND_PALET_DONKER if donker else KLEURENBLIND_PALET
    thema = dict(basis)
    thema["naam"] = f"{basis['naam']}-kleurenblind"
    thema.update(palet)
    thema.update(thema_controleren(thema))
    return thema


# --------------------------------------------------------------------------
# 347-350: stem, vinger, muis en toetsenbord
# --------------------------------------------------------------------------

#: Wat je kunt zeggen, en welke opdracht erbij hoort.
SPRAAKOPDRACHTEN: dict[str, str] = {
    "nieuwe import starten": "nieuwe-import",
    "begin met importeren": "nieuwe-import",
    "stop": "stoppen",
    "pauzeer": "pauzeren",
    "ga verder": "verdergaan",
    "maak een schermafdruk": "schermafdruk",
    "exporteer het logboek": "logboek-exporteren",
    "maak ongedaan": "ongedaan-maken",
    "open de uitleg": "uitleg",
}


def spraakopdracht(uitgesproken: str) -> dict:
    """347 — Zet uitgesproken woorden om in een opdracht, met wat hij hoorde.

    De gesproken tekst wordt eerst opgeschoond (kleine letters, leestekens weg).
    Eerst wordt er precies vergeleken, daarna of de woorden ergens in de zin
    voorkomen. Wordt er niets herkend, dan wordt dat gezegd in plaats van gegokt.
    """
    schoon = " ".join(str(uitgesproken).lower().replace(",", " ").replace(".", " ").split())
    opdracht = SPRAAKOPDRACHTEN.get(schoon)
    herkend_op = schoon if opdracht is not None else None
    if opdracht is None:
        for label in sorted(SPRAAKOPDRACHTEN, key=len, reverse=True):
            if label in schoon:
                opdracht = SPRAAKOPDRACHTEN[label]
                herkend_op = label
                break
    return {
        "gehoord": schoon,
        "herkend": herkend_op,
        "opdracht": opdracht,
        "gevonden": opdracht is not None,
        "tekst": (f"Gehoord: '{schoon}' hoort bij {opdracht}." if opdracht
                  else f"Gehoord: '{schoon}' — geen bekende opdracht."),
    }


#: De kleinste maat die met een vinger prettig te raken is (in beeldpunten).
AANRAAK_MINIMAAL = 44


def aanraakdoel(breedte: float, hoogte: float, *, minimum: int = AANRAAK_MINIMAAL) -> dict:
    """348 — Of één knop groot genoeg is om met een vinger te raken."""
    te_klein = min(breedte, hoogte) < minimum
    return {
        "breedte": breedte,
        "hoogte": hoogte,
        "minimum": minimum,
        "groot_genoeg": not te_klein,
        "tekst": (f"{breedte:.0f} bij {hoogte:.0f} is groot genoeg."
                  if not te_klein else
                  f"Te klein ({breedte:.0f} bij {hoogte:.0f}); minimaal {minimum} beeldpunten."),
    }


def aanraakbediening(doelen: list[dict], *, minimum: int = AANRAAK_MINIMAAL) -> dict:
    """348 — Alle knoppen langs de vingermaat, met wat te klein is.

    `doelen` zijn regels met `naam`, `breedte` en `hoogte`.
    """
    beoordeeld = []
    for doel in doelen:
        uitkomst = aanraakdoel(doel["breedte"], doel["hoogte"], minimum=minimum)
        uitkomst["naam"] = doel.get("naam", "?")
        beoordeeld.append(uitkomst)
    te_klein = [d["naam"] for d in beoordeeld if not d["groot_genoeg"]]
    return {
        "doelen": beoordeeld,
        "te_klein": te_klein,
        "geschikt": not te_klein,
        "tekst": ("Alle knoppen zijn groot genoeg voor een vinger." if not te_klein
                  else "Te klein om te raken: " + ", ".join(te_klein) + "."),
    }


#: Wat elke muishandeling doet, en welk toetsalternatief erbij hoort.
MUISBEDIENING: dict[str, tuple[str, str]] = {
    "links": ("selecteren", "pijltoetsen"),
    "dubbel-links": ("openen", "Enter"),
    "rechts": ("contextmenu", "Menutoets"),
    "midden": ("in nieuw tabblad", "Ctrl+Enter"),
    "wiel": ("rollen", "PageUp/PageDown"),
    "slepen": ("verplaatsen", "Ctrl+Pijl"),
}


def muisbediening(gebeurtenis: str) -> dict:
    """349 — Wat een muishandeling doet, met het toetsalternatief erbij.

    Elke muishandeling heeft een gelijkwaardige toetsbediening, zodat niets
    alleen met de muis te doen is.
    """
    sleutel = str(gebeurtenis).strip().lower()
    actie, toets = MUISBEDIENING.get(sleutel, (None, None))
    return {
        "gebeurtenis": sleutel,
        "actie": actie,
        "toetsalternatief": toets,
        "gevonden": actie is not None,
        "tekst": (f"{sleutel}: {actie}, of met het toetsenbord {toets}." if actie
                  else f"Onbekende muishandeling: {sleutel}."),
    }


def toetsenbordnavigatie(onderdelen: list[dict]) -> dict:
    """350 — De tabvolgorde door de bediening, met de valstrikken eruit.

    `onderdelen` zijn regels met `naam`, optioneel `volgorde` (getal) en `uitweg`
    (waar/onwaar). Een onderdeel zonder uitweg is een valstrik: je komt er met Tab
    in vast te zitten. Verborgen onderdelen worden overgeslagen.
    """
    zichtbaar = [o for o in onderdelen if not o.get("verborgen")]
    geordend = sorted(zichtbaar, key=lambda o: (o.get("volgorde", 0), str(o.get("naam", ""))))
    valstrikken = [o["naam"] for o in geordend if o.get("uitweg") is False]
    return {
        "volgorde": [o.get("naam", "?") for o in geordend],
        "aantal": len(geordend),
        "valstrikken": valstrikken,
        "vrij": not valstrikken,
        "tekst": ("Elk onderdeel is met Tab te verlaten." if not valstrikken
                  else "Met Tab kom je vast te zitten in: " + ", ".join(valstrikken) + "."),
    }


# --------------------------------------------------------------------------
# 351-353: voortgang en pictogrammen
# --------------------------------------------------------------------------

def voortgangsbalk(gedaan: float, totaal: float, *, breedte: int = 20) -> dict:
    """351 — De voortgangsbalk: welk deel is gedaan, als cijfer en als streepjes.

    Waarden buiten het bereik worden naar de rand gebracht; een totaal van nul of
    minder kan niet en wordt geweigerd.
    """
    if totaal <= 0:
        raise ValueError("Het totaal moet groter dan nul zijn")
    grens = max(0.0, min(float(gedaan), float(totaal)))
    deel = grens / totaal
    gevuld = round(deel * breedte)
    balk = "█" * gevuld + "░" * (breedte - gevuld)
    percentage = round(deel * 100, 1)
    return {
        "percentage": percentage,
        "balk": balk,
        "gevuld": gevuld,
        "breedte": breedte,
        "klaar": grens >= totaal,
        "tekst": f"[{balk}] {percentage}%",
    }


def voortgang_per_bestand(bestanden: list[dict]) -> dict:
    """352 — De stand per bestand, met het geheel erboven.

    `bestanden` zijn regels met `naam`, `bytes` (de grootte) en `verwerkt` (het
    aantal bytes dat al gedaan is); `status` mag erbij staan. Zonder opgegeven
    status wordt die uit de cijfers afgeleid.
    """
    regels = []
    totaal_bytes = verwerkt_bytes = 0
    for bestand in bestanden:
        grootte = max(0, int(bestand.get("bytes", 0)))
        gedaan = max(0, min(int(bestand.get("verwerkt", 0)), grootte)) if grootte else 0
        totaal_bytes += grootte
        verwerkt_bytes += gedaan
        if grootte:
            percentage = round(gedaan / grootte * 100, 1)
        else:
            percentage = 100.0
        status = bestand.get("status")
        if status is None:
            if gedaan >= grootte or not grootte:
                status = "klaar" if gedaan else "wacht"
            else:
                status = "bezig" if gedaan else "wacht"
        regels.append({"naam": bestand.get("naam", "?"), "bytes": grootte,
                       "verwerkt": gedaan, "percentage": percentage, "status": status})
    geheel = round(verwerkt_bytes / totaal_bytes * 100, 1) if totaal_bytes else 0.0
    return {
        "bestanden": regels,
        "totaal_bytes": totaal_bytes,
        "verwerkt_bytes": verwerkt_bytes,
        "percentage": geheel,
        "tekst": f"{len(regels)} bestanden, {geheel}% gedaan.",
    }


#: Het pictogram bij een opdracht. Ontbreekt het teken, dan komt de naam als tekst.
PICTOGRAMMEN: dict[str, str] = {
    "importeren": "⬇",
    "opslaan": "🖫",
    "ongedaan-maken": "↶",
    "opnieuw": "↷",
    "uitleg": "?",
    "vernieuwen": "⟳",
    "schermafdruk": "📷",
    "logboek-exporteren": "⇩",
    "waarschuwing": "⚠",
    "sluiten": "✕",
}


def pictogram(naam: str, *, beschikbaar: set[str] | None = None) -> dict:
    """353 — Het pictogram bij een opdracht, met tekst als terugval.

    Is het tekensymbool niet beschikbaar in het lettertype (staat het niet in
    `beschikbaar`), dan wordt de opdrachtnaam zelf als tekst teruggegeven in
    plaats van een leeg vakje.
    """
    symbool = PICTOGRAMMEN.get(naam)
    if symbool is None:
        return {"naam": naam, "pictogram": None, "terugval": naam,
                "tekst": f"Geen pictogram bekend voor {naam}."}
    if beschikbaar is not None and symbool not in beschikbaar:
        return {"naam": naam, "pictogram": None, "terugval": naam,
                "tekst": f"Pictogram voor {naam} niet in het lettertype; tekst gebruikt."}
    return {"naam": naam, "pictogram": symbool, "terugval": None,
            "tekst": f"{naam} toont {symbool}."}


# --------------------------------------------------------------------------
# 354-356: uitleg en gewone taal
# --------------------------------------------------------------------------

#: De uitleg bij elk scherm, in één zin die de gebruiker begrijpt.
UITLEG: dict[str, str] = {
    "import": "Kies hier de camerakaart en de map waar de bestanden naartoe gaan.",
    "kaart": "Hier zie je wat er op de kaart staat voordat je gaat kopiëren.",
    "voortgang": "Deze balk laat zien hoe ver het kopiëren is.",
    "geschiedenis": "Hier staat wat er eerder is gekopieerd, met datum en tijd.",
    "instellingen": "Hier stel je in hoe de app werkt; wat je opslaat geldt meteen.",
    "logboek": "Hier staan alle gebeurtenissen; je kunt ze als bestand bewaren.",
}


def uitleg(scherm: str, *, uitleg_tabel: dict[str, str] | None = None) -> dict:
    """354 — De uitleg bij dit scherm, of een eerlijke boodschap als die er niet is."""
    tabel = uitleg_tabel if uitleg_tabel is not None else UITLEG
    tekst = tabel.get(scherm)
    return {
        "scherm": scherm,
        "uitleg": tekst,
        "gevonden": tekst is not None,
        "tekst": tekst if tekst else f"Voor het scherm '{scherm}' is nog geen uitleg geschreven.",
    }


#: De rondleiding die je de eerste keer door de app loodst.
RONDLEIDING: tuple[str, ...] = (
    "welkom",
    "kaart-kiezen",
    "doel-kiezen",
    "importeren",
    "voortgang-lezen",
    "logboek-bekijken",
)


def eerste_keer_uitleg(gezien: set[str] | list[str] | None = None) -> dict:
    """355 — De eerste-keer-rondleiding: wat is gedaan en wat is de volgende stap."""
    gezien = set(gezien or ())
    stappen = [{"stap": stap, "gedaan": stap in gezien} for stap in RONDLEIDING]
    volgende = next((s["stap"] for s in stappen if not s["gedaan"]), None)
    return {
        "stappen": stappen,
        "aantal": len(stappen),
        "gedaan": sum(1 for s in stappen if s["gedaan"]),
        "volgende": volgende,
        "klaar": volgende is None,
        "tekst": ("De rondleiding is helemaal gedaan." if volgende is None
                  else f"Volgende stap in de rondleiding: {volgende}."),
    }


#: Technische fouten en hoe je ze in gewone taal zegt, met een advies erbij.
FOUTTEKSTEN: dict[str, tuple[str, str]] = {
    "PermissionError": ("Het bestand is in gebruik of je hebt er geen rechten op.",
                         "Sluit het bestand in het andere programma of kies een andere map."),
    "FileNotFoundError": ("Het bestand of de map is niet gevonden.",
                           "Controleer of de kaart nog in de lezer zit en of het pad klopt."),
    "FileExistsError": ("Er staat al een bestand met die naam.",
                         "Kies een andere naam of laat het bestaande vervangen."),
    "IsADirectoryError": ("Er werd een bestand verwacht, maar het is een map.",
                           "Kies een bestand in plaats van een map."),
    "NotADirectoryError": ("Er werd een map verwacht, maar het is geen map.",
                            "Kies een bestaande map."),
    "TimeoutError": ("Er kwam geen antwoord binnen de tijd.",
                      "Controleer de kabel of het netwerk en probeer het opnieuw."),
    "OSError": ("Het systeem kon de opdracht niet uitvoeren.",
                 "Kijk of de schijf nog is aangesloten en probeer het opnieuw."),
    "ValueError": ("Een van de ingevulde waarden klopt niet.",
                    "Vul een geldige waarde in."),
    "KeyboardInterrupt": ("Je hebt de handeling zelf afgebroken.",
                           "Niets aan de hand; start opnieuw als je wilt."),
}


def gewone_taal(fout: Exception | str) -> dict:
    """356 — Zet een technische fout om in gewone taal, met een advies.

    Er wordt op de naam van de fout gezocht en, als die niet bekend is, op
    woorden in de tekst. Wordt er niets herkend, dan wordt de ruwe melding
    doorgegeven in plaats van een verzonnen uitleg.
    """
    if isinstance(fout, BaseException):
        naam = type(fout).__name__
        ruw = f"{naam}: {fout}"
    else:
        naam = ""
        ruw = str(fout)
    gewoon, advies = FOUTTEKSTEN.get(naam, (None, None))
    if gewoon is None:
        for sleutel, (uitleg_tekst, advies_tekst) in FOUTTEKSTEN.items():
            if sleutel in ruw:
                gewoon, advies = uitleg_tekst, advies_tekst
                break
    if gewoon is None:
        gewoon = f"Er ging iets mis: {ruw}"
        advies = "Neem contact op met de helpdesk met deze melding erbij."
    return {
        "ruw": ruw,
        "gewoon": gewoon,
        "advies": advies,
        "herkend": gewoon != f"Er ging iets mis: {ruw}",
    }


# --------------------------------------------------------------------------
# 357-360: terug kunnen en vastleggen
# --------------------------------------------------------------------------

class OngedaanMaken:
    """357 — Een stapel omkeerbare handelingen die echt terugdraait.

    Elke wijziging onthoudt de oude waarde. `maak_ongedaan` zet die oude waarde
    terug en legt de handeling opzij, zodat `opnieuw` hem opnieuw kan uitvoeren.
    Zo is niets voorgoed weg.
    """

    def __init__(self, toestand: dict | None = None):
        self.toestand: dict = dict(toestand or {})
        self._terug: list[tuple[str, object, object]] = []
        self._vooruit: list[tuple[str, object, object]] = []

    def wijzig(self, sleutel: str, waarde) -> dict:
        """Verander één waarde en onthoud de vorige, zodat het terug kan."""
        oud = self.toestand.get(sleutel)
        self.toestand[sleutel] = waarde
        self._terug.append((sleutel, oud, waarde))
        self._vooruit.clear()  # een nieuwe wijziging maakt de oude 'opnieuw' ongeldig
        return {"sleutel": sleutel, "oud": oud, "nieuw": waarde}

    def maak_ongedaan(self) -> dict | None:
        """Draai de laatste handeling terug; niets te doen geeft niets terug."""
        if not self._terug:
            return None
        sleutel, oud, nieuw = self._terug.pop()
        if oud is None:
            self.toestand.pop(sleutel, None)
        else:
            self.toestand[sleutel] = oud
        self._vooruit.append((sleutel, oud, nieuw))
        return {"sleutel": sleutel, "hersteld": self.toestand.get(sleutel),
                "ongedaan_gemaakt": nieuw}

    def opnieuw(self) -> dict | None:
        """Voer de laatst teruggedraaide handeling opnieuw uit."""
        if not self._vooruit:
            return None
        sleutel, oud, nieuw = self._vooruit.pop()
        self.toestand[sleutel] = nieuw
        self._terug.append((sleutel, oud, nieuw))
        return {"sleutel": sleutel, "nieuw": nieuw}

    def diepte(self) -> int:
        """Hoeveel handelingen er nog terug te draaien zijn."""
        return len(self._terug)


#: Handelingen die altijd een bevestiging vragen.
ONHERSTELBAAR = {"verwijderen", "overschrijven", "formatteren", "wissen", "eject"}


def bevestigingsvenster(handeling: str, *, aantal: int = 0,
                        onomkeerbaar: bool | None = None) -> dict:
    """358 — Of er een bevestiging nodig is, en met welke tekst erin.

    Er wordt om bevestiging gevraagd als de handeling in de lijst met
    onherstelbare dingen staat, of als je opgeeft dat het niet terug te draaien
    is. Bij een groot aantal in één keer wordt er ook gevraagd.
    """
    sleutel = str(handeling).strip().lower()
    gevaarlijk = sleutel in ONHERSTELBAAR
    if onomkeerbaar is not None:
        gevaarlijk = gevaarlijk or onomkeerbaar
    veel = aantal >= 5
    nodig = gevaarlijk or veel
    titel = "Weet je het zeker?"
    if veel and not gevaarlijk:
        titel = f"{aantal} dingen in één keer?"
    vraag = (f"Weet je zeker dat je '{sleutel}' wilt doen"
             + (f" voor {aantal} dingen" if aantal else "") + "?")
    return {
        "handeling": sleutel,
        "nodig": nodig,
        "onomkeerbaar": gevaarlijk,
        "titel": titel,
        "vraag": vraag if nodig else "",
        "tekst": (vraag if nodig else f"'{sleutel}' gaat zonder vragen door."),
    }


def schermafdruk_maken(venster: str, *, map_: str | Path | None = None,
                       nu: datetime | None = None) -> dict:
    """359 — Maak een veilige, unieke naam voor een schermafdruk klaar.

    Het scherm zelf wordt door de app vastgelegd; deze functie bepaalt waar het
    bestand hoort te komen. De naam van het venster wordt opgeschoond (geen
    schuine strepen of rare tekens), van een tijdstempel voorzien en, als die
    naam al bestaat, met een nummer uniek gemaakt. De map wordt aangemaakt.
    """
    nu = nu or datetime.now()
    map_ = Path(map_ or Path.cwd())
    map_.mkdir(parents=True, exist_ok=True)
    veilig = "".join(teken if (teken.isalnum() or teken in "-_") else "-"
                     for teken in str(venster).strip().lower())
    veilig = "-".join(deel for deel in veilig.split("-") if deel) or "scherm"
    stempel = nu.strftime("%Y%m%d-%H%M%S")
    naam = f"{veilig}-{stempel}.png"
    pad = map_ / naam
    nummer = 1
    while pad.exists():
        naam = f"{veilig}-{stempel}-{nummer}.png"
        pad = map_ / naam
        nummer += 1
    return {
        "venster": str(venster),
        "naam": naam,
        "pad": str(pad),
        "map": str(map_),
        "uniek": not pad.exists(),
        "tekst": f"Schermafdruk komt in {pad}.",
    }


def logboek_exporteren(regels: list[dict], pad: str | Path,
                       *, kolommen: list[str] | None = None) -> dict:
    """360 — Schrijf het logboek als CSV weg en meld wat er is geschreven.

    Zonder opgegeven kolommen worden alle sleutels uit de regels verzameld en op
    naam gesorteerd, zodat de volgorde vastligt. Ontbrekende velden blijven leeg.
    """
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    if kolommen is None:
        kolommen = sorted({sleutel for regel in regels for sleutel in regel})
    with pad.open("w", encoding="utf-8", newline="") as uit:
        schrijver = csv.DictWriter(uit, fieldnames=kolommen, extrasaction="ignore")
        schrijver.writeheader()
        for regel in regels:
            schrijver.writerow({kolom: regel.get(kolom, "") for kolom in kolommen})
    return {
        "pad": str(pad),
        "rijen": len(regels),
        "kolommen": list(kolommen),
        "tekst": f"{len(regels)} regels weggeschreven naar {pad.name}.",
    }


# --------------------------------------------------------------------------
# Overzicht
# --------------------------------------------------------------------------

#: De negentien opties van groep R, met de functie die het werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (341, "Sneltoetsen", "opdracht_voor"),
    (342, "Donkere modus", "donkere_modus"),
    (343, "Lichte modus", "lichte_modus"),
    (344, "Grote letters", "grote_letters"),
    (345, "Kleurenblindvriendelijk", "kleurenblindvriendelijk"),
    (347, "Spraakbediening", "spraakopdracht"),
    (348, "Aanraakbediening", "aanraakbediening"),
    (349, "Muisbediening", "muisbediening"),
    (350, "Toetsenbordnavigatie", "toetsenbordnavigatie"),
    (351, "Voortgangsbalk", "voortgangsbalk"),
    (352, "Voortgang per bestand", "voortgang_per_bestand"),
    (353, "Pictogrammen", "pictogram"),
    (354, "Uitleg in de app", "uitleg"),
    (355, "Eerste-keer-uitleg", "eerste_keer_uitleg"),
    (356, "Foutmeldingen in gewone taal", "gewone_taal"),
    (357, "Ongedaan maken", "OngedaanMaken.maak_ongedaan"),
    (358, "Bevestigingsvenster", "bevestigingsvenster"),
    (359, "Schermafdruk maken", "schermafdruk_maken"),
    (360, "Logboek exporteren", "logboek_exporteren"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de negentien opties en de functie erachter."""
    regels = ["Gebruiksgemak en bediening (500-boek 341-360)", "",
              f"Gewone tekst leesbaar vanaf contrast {CONTRAST_MINIMAAL}; "
              f"vingerdoel minimaal {AANRAAK_MINIMAAL} beeldpunten.", "",
              f"{'nr':>4}  {'optie':<26} {'functie':<26}"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>4}  {titel:<26} {functie:<26}")
    return "\n".join(regels)
