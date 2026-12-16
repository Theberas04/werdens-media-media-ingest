"""Randapparatuur en levensbehoud: groep van het 500-boek met de opties 235, 285 en 310.

Drie dingen die de innamesoftware tot nu toe aan de buitenwereld overlaat, worden
hier echt gedaan in plaats van beschreven:

* **285 Labelprinter** — de opdracht voor een schijflabel wordt echt opgebouwd, in
  twee talen (ZPL II voor Zebra-achtige printers en ESC/POS-achtige tekst voor de
  rest). De bytes worden via een instelbare transportlaag weggezet: naar een
  bestand (een proefdruk) of naar een aanroeper die een echte poort opent.
* **310 Updates** — een updatemaniest wordt echt via HTTP opgehaald en de versies
  worden eerlijk naast elkaar gelegd: nieuwer, gelijk, ouder of niet te vergelijken.
* **235 Automatische herstart** — een beleid voor opnieuw proberen dat een herstart
  overleeft: oplopende wachttijd, een maximum aantal pogingen en een bewaarbare
  toestand. Alle functies krijgen het tijdstip mee in plaats van de systeemklok,
  zodat het hele verloop in een test in een tel doorlopen kan worden.

Wat al in `beheer_support.py` staat, wordt hier niet overgedaan maar aangeroepen:
de versievergelijking komt daar vandaan, zodat er één waarheid is voor "wat is
nieuwer". Het updatekanaal zelf wordt daar ook al gekozen; deze module vult het gat
dat daar nog zat — het manifest echt ophalen via het net.

Alleen de standaardbibliotheek wordt gebruikt. Er wordt nooit iets geïnstalleerd:
optie 310 meldt alleen wat er te vinden is en bewaart het manifest op zijn hoogst
in een map die de aanroeper zelf aanwijst.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from naslag import beheer_support
#: De drie opties van deze module, met nummer, titel en de functie die het werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (235, "Automatische herstart", "volgende_poging"),
    (285, "Labelprinter", "stuur_label"),
    (310, "Updates", "controleer_update"),
)

#: Hoeveel tekens elk labelveld hoogstens mag hebben voordat het wordt afgekapt.
KAART_ID_LENGTE = 24
PRODUCTIE_LENGTE = 20
DATUM_LENGTE = 10
CONTROLESOM_LENGTE = 16
AANTAL_LENGTE = 8

#: Standaardwaarden voor het herstartbeleid (optie 235).
BASIS_WACHTTIJD = 30
MAX_WACHTTIJD = 3600
MAX_POGINGEN = 5


# --------------------------------------------------------------------------
# 285: de labelprinter
# --------------------------------------------------------------------------

def _kort(waarde: object, lengte: int) -> str:
    """Maak van een veld een veilige tekenreeks van hoogstens `lengte` tekens.

    Regeleinden en de stuurtekens van ZPL (`^` en `~`) halen we eruit: een veld mag
    de opdracht nooit kunnen breken. Is het veld te lang, dan kappen we het netjes af
    in plaats van de hele opdracht te laten mislukken.
    """
    tekst = str(waarde if waarde is not None else "")
    for teken in ("\r", "\n", "\t", "^", "~"):
        tekst = tekst.replace(teken, " ")
    return tekst.strip()[:lengte]


def labelregels(gegevens: dict) -> list[str]:
    """Zet de labelgegevens om in de regels die op het label komen te staan.

    Verwacht `kaart_id`, `productie`, `datum`, `controlesom` en `aantal_bestanden`;
    elk veld wordt afgekapt op zijn eigen lengte zodat een te lang veld de opdracht
    niet breekt.
    """
    kaart_id = _kort(gegevens.get("kaart_id"), KAART_ID_LENGTE)
    productie = _kort(gegevens.get("productie"), PRODUCTIE_LENGTE)
    datum = _kort(gegevens.get("datum"), DATUM_LENGTE)
    controlesom = _kort(gegevens.get("controlesom"), CONTROLESOM_LENGTE)
    aantal = gegevens.get("aantal_bestanden")
    aantal_tekst = str(aantal) if isinstance(aantal, int) else _kort(aantal, AANTAL_LENGTE)
    return [
        f"Kaart: {kaart_id}",
        f"Productie: {productie}",
        f"Datum: {datum}",
        f"Controle: {controlesom}",
        f"Bestanden: {aantal_tekst}",
    ]


def maak_zpl(gegevens: dict) -> bytes:
    """Bouw de labelopdracht in ZPL II op, zoals een Zebra-achtige printer die leest.

    Elke regel wordt een eigen veld (`^FO` positie, `^A0N` lettertype, `^FD` inhoud,
    `^FS` einde veld); het geheel staat tussen `^XA` en `^XZ`.
    """
    uit = ["^XA", "^CI0"]
    y = 20
    for regel in labelregels(gegevens):
        uit.append(f"^FO20,{y}^A0N,28,28^FD{regel}^FS")
        y += 34
    uit.append("^XZ")
    return ("\n".join(uit) + "\n").encode("ascii", "replace")


def maak_escpos(gegevens: dict) -> bytes:
    """Bouw de labelopdracht als ESC/POS-achtige tekst op.

    Eerst de printer vrijmaken (`ESC @`), dan de regels als platte tekst, daarna
    doorvoeren en het label snijden.
    """
    stukken = [b"\x1b@", b"\x1ba\x00"]  # vrijmaken, links uitlijnen
    for regel in labelregels(gegevens):
        stukken.append(regel.encode("cp437", "replace") + b"\n")
    stukken.append(b"\x1bd\x03")            # drie regels doorvoeren
    stukken.append(b"\x1dV\x42\x00")        # label snijden
    return b"".join(stukken)


def maak_label(gegevens: dict, *, taal: str = "zpl") -> bytes:
    """Kies de juiste taal en geef de kant-en-klare labelopdracht als bytes terug.

    `taal` is 'zpl' (of 'zebra') voor ZPL II, of 'escpos' (of 'tekst') voor de
    ESC/POS-achtige opdracht. Een onbekende taal wordt geweigerd in plaats van dat
    er iets willekeurigs verstuurd wordt.
    """
    sleutel = str(taal).lower()
    if sleutel in ("zpl", "zpl2", "zebra"):
        return maak_zpl(gegevens)
    if sleutel in ("escpos", "esc/pos", "epos", "tekst"):
        return maak_escpos(gegevens)
    raise ValueError(f"Onbekende labeltaal '{taal}'; kies uit 'zpl' of 'escpos'")


def stuur_label(gegevens: dict, doel, *, taal: str = "zpl") -> dict:
    """Option 285 — Bouw het label en zet het weg via de transportlaag.

    `doel` is ofwel een pad (str of Path): dan wordt er een proefdruk als bestand
    geschreven — de enige plek waar deze functie ooit schrijft; ofwel een aanroeper
    die de bytes naar een echte poort stuurt (bijvoorbeeld `serial.Serial(...).write`
    of een netwerk-socket); die aanroeper krijgt de volledige opdracht mee. Zo is de
    transportlaag instelbaar zonder de opbouw te raken.
    """
    opdracht = maak_label(gegevens, taal=taal)
    if callable(doel):
        uitkomst = doel(opdracht)
        return {"transport": "poort", "taal": taal, "bytes": len(opdracht),
                "resultaat": uitkomst,
                "tekst": f"{len(opdracht)} bytes ({taal}) naar de poort gestuurd."}
    pad = Path(doel)
    pad.parent.mkdir(parents=True, exist_ok=True)
    pad.write_bytes(opdracht)
    return {"transport": "bestand", "pad": str(pad), "taal": taal, "bytes": len(opdracht),
            "tekst": f"Proefdruk van {len(opdracht)} bytes ({taal}) naar {pad} geschreven."}


# --------------------------------------------------------------------------
# 310: updates
# --------------------------------------------------------------------------

def haal_manifest(adres: str, *, timeout: float = 10.0, bewaarmap: str | Path | None = None,
                  opener=None) -> dict:
    """Option 310 — Haal het updatemaniest echt op via HTTP.

    `adres` is de volledige URL van het JSON-manifest. Met `opener` is de transportlaag
    te vervangen (standaard `urllib.request.urlopen`). Lukt het ophalen niet, dan komt
    er een eerlijke melding en geen gok. Het opgehaalde ruwe manifest wordt alleen
    bewaard als `bewaarmap` is opgegeven, en dan uitsluitend daar — deze functie
    installeert nooit iets.
    """
    opener = opener or urllib.request.urlopen
    try:
        with opener(adres, timeout=timeout) as antwoord:
            ruw = antwoord.read()
    except (urllib.error.URLError, OSError, ValueError) as fout:
        return {"gelukt": False, "manifest": None, "bewaard": None, "ruw": None,
                "tekst": f"Geen verbinding met {adres}: {fout}."}
    try:
        manifest = json.loads(ruw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {"gelukt": False, "manifest": None, "bewaard": None, "ruw": None,
                "tekst": f"{adres} leverde geen leesbare JSON op."}
    if not isinstance(manifest, dict):
        return {"gelukt": False, "manifest": None, "bewaard": None, "ruw": None,
                "tekst": f"{adres} leverde geen manifest-object op."}
    bewaard = None
    if bewaarmap is not None:
        map_ = Path(bewaarmap)
        map_.mkdir(parents=True, exist_ok=True)
        pad = map_ / "updatemaniest.json"
        pad.write_bytes(ruw)
        bewaard = str(pad)
    return {"gelukt": True, "manifest": manifest, "bewaard": bewaard, "ruw": ruw,
            "tekst": f"Updatemaniest van {adres} gelezen."}


def vergelijk_update(manifest: dict, kanaal: str, huidige_versie: str | None) -> dict:
    """Option 310 — Vergelijk de verse uit het manifest eerlijk met wat er draait.

    Het manifest heeft per kanaal een `versie` (en `adres`); dat mag onder `kanalen`
    staan of direct bovenaan. De uitkomst is `nieuwer`, `gelijk`, `ouder` of
    `niet_te_vergelijken` — bij een onbekend kanaal of een ontbrekende versie wordt er
    niets geraden maar gezegd wat er ontbreekt.
    """
    binnen = manifest.get("kanalen")
    kanalen = binnen if isinstance(binnen, dict) else manifest
    if kanaal not in kanalen:
        return {"kanaal": kanaal, "vergelijking": "niet_te_vergelijken", "laatste": None,
                "adres": None, "bekend": sorted(str(k) for k in kanalen),
                "tekst": f"Kanaal '{kanaal}' staat niet in het manifest; "
                         f"kies uit {sorted(str(k) for k in kanalen)}."}
    info = kanalen[kanaal]
    laatste = info.get("versie") if isinstance(info, dict) else None
    adres = info.get("adres") if isinstance(info, dict) else None
    if not laatste:
        return {"kanaal": kanaal, "vergelijking": "niet_te_vergelijken", "laatste": None,
                "adres": adres, "bekend": sorted(str(k) for k in kanalen),
                "tekst": f"Kanaal '{kanaal}' heeft geen versie in het manifest om mee te vergelijken."}
    if not huidige_versie:
        return {"kanaal": kanaal, "vergelijking": "niet_te_vergelijken", "laatste": str(laatste),
                "adres": adres, "bekend": sorted(str(k) for k in kanalen),
                "tekst": "De draaiende versie is niet opgegeven; er valt niets te vergelijken."}
    teken = beheer_support.vergelijk_versies(str(laatste), str(huidige_versie))
    vergelijking = "nieuwer" if teken > 0 else ("gelijk" if teken == 0 else "ouder")
    teksten = {
        "nieuwer": f"Er is een nieuwere versie: {laatste} (nu {huidige_versie}); "
                   f"die staat op {adres}." if adres else
                   f"Er is een nieuwere versie: {laatste} (nu {huidige_versie}).",
        "gelijk": f"Bij: {huidige_versie} is de laatste versie in kanaal '{kanaal}'.",
        "ouder": f"Het manifest is ouder ({laatste}) dan de draaiende versie "
                 f"({huidige_versie}); niets te doen.",
    }
    return {"kanaal": kanaal, "vergelijking": vergelijking, "laatste": str(laatste),
            "huidig": str(huidige_versie), "adres": adres,
            "bekend": sorted(str(k) for k in kanalen), "tekst": teksten[vergelijking]}


def controleer_update(adres: str, huidige_versie: str | None, kanaal: str = "stabiel", *,
                      bewaarmap: str | Path | None = None, timeout: float = 10.0,
                      opener=None) -> dict:
    """Option 310 — Haal het manifest op en vergelijk in één gang.

    Dit is de functie die het echte werk van optie 310 doet. Er wordt **niets**
    geïnstalleerd en niets stilletjes uitgevoerd: de functie haalt het manifest op,
    vergelijkt de versies en meldt de uitkomst. Het opgehaalde manifest wordt op zijn
    hoogst bewaard in `bewaarmap` als de aanroeper die opgeeft.
    """
    opgehaald = haal_manifest(adres, timeout=timeout, bewaarmap=bewaarmap, opener=opener)
    if not opgehaald["gelukt"]:
        return {"gelukt": False, "vergelijking": "niet_te_vergelijken", "bewaard": opgehaald["bewaard"],
                "tekst": opgehaald["tekst"]}
    uit = vergelijk_update(opgehaald["manifest"], kanaal, huidige_versie)
    uit["gelukt"] = True
    uit["bewaard"] = opgehaald["bewaard"]
    return uit


# --------------------------------------------------------------------------
# 235: automatische herstart
# --------------------------------------------------------------------------

def nieuw_beleid(*, basis_seconden: int = BASIS_WACHTTIJD, max_seconden: int = MAX_WACHTTIJD,
                 max_pogingen: int = MAX_POGINGEN) -> dict:
    """Option 235 — Een verse toestand voor het herstartbeleid.

    De wachttijd verdubbelt vanaf `basis_seconden` bij elke volgende poging, maar komt
    nooit boven `max_seconden` uit; na `max_pogingen` wordt er niet meer geprobeerd.
    De toestand is een gewoon dict zodat hij eenvoudig te bewaren en terug te lezen is.
    """
    if basis_seconden <= 0 or max_seconden <= 0 or max_pogingen <= 0:
        raise ValueError("Wachttijden en het aantal pogingen moeten groter dan nul zijn")
    return {"basis_seconden": basis_seconden, "max_seconden": max_seconden,
            "max_pogingen": max_pogingen, "pogingen": 0, "laatste_poging": None}


def wachttijd(beleid: dict) -> int:
    """Option 235 — De wachttijd vóór de volgende poging, oplopend tot het maximum."""
    berekend = beleid["basis_seconden"] * (2 ** beleid["pogingen"])
    return min(berekend, beleid["max_seconden"])


def moet_doorgaan(beleid: dict) -> bool:
    """Option 235 — Mag er nog een poging gedaan worden, of is het maximum bereikt?"""
    return beleid["pogingen"] < beleid["max_pogingen"]


def volgende_poging(beleid: dict, nu: datetime) -> dict:
    """Option 235 — Het moment van de volgende poging, of de melding dat het klaar is.

    `nu` is het tijdstip van de aanroeper in plaats van de systeemklok, zodat een test
    het hele verloop in een tel kan doorlopen. Is het maximum bereikt, dan komt er geen
    moment meer terug maar de mededeling dat er niet verder wordt geprobeerd.
    """
    if not moet_doorgaan(beleid):
        return {"klaar": True, "moment": None, "wachttijd": None,
                "pogingen": beleid["pogingen"], "maximum": beleid["max_pogingen"],
                "tekst": f"Het maximum van {beleid['max_pogingen']} pogingen is bereikt; "
                         "er wordt niet meer automatisch herstart."}
    seconden = wachttijd(beleid)
    return {"klaar": False, "moment": nu + timedelta(seconds=seconden), "wachttijd": seconden,
            "pogingen": beleid["pogingen"] + 1, "maximum": beleid["max_pogingen"],
            "tekst": f"Poging {beleid['pogingen'] + 1} van {beleid['max_pogingen']} "
                     f"over {seconden} seconden; wachten tot "
                     f"{(nu + timedelta(seconds=seconden)).isoformat(timespec='seconds')}."}


def registreer_poging(beleid: dict, nu: datetime) -> dict:
    """Option 235 — Leg vast dat er een poging gedaan is, met het tijdstip erbij."""
    beleid["pogingen"] += 1
    beleid["laatste_poging"] = nu.isoformat(timespec="seconds")
    return beleid


def bewaar_beleid(beleid: dict, pad: str | Path) -> str:
    """Option 235 — Schrijf de toestand weg zodat een herstart doorgaat waar hij bleef.

    Er wordt alleen in het opgegeven bestand geschreven; de ouder-map wordt zo nodig
    aangemaakt.
    """
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    pad.write_text(json.dumps(beleid, ensure_ascii=False), encoding="utf-8")
    return str(pad)


def laad_beleid(pad: str | Path) -> dict:
    """Option 235 — Lees een bewaarde toestand terug, of begin met een vers beleid.

    Ontbreekt het bestand of is het onleesbaar, dan komt er een vers beleid terug in
    plaats van een fout: een herstart mag nooit stranden op een kapot toestandsbestand.
    """
    pad = Path(pad)
    if not pad.is_file():
        return nieuw_beleid()
    try:
        gelezen = json.loads(pad.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return nieuw_beleid()
    vers = nieuw_beleid()
    vers.update({sleutel: gelezen[sleutel] for sleutel in vers if sleutel in gelezen})
    return vers


# --------------------------------------------------------------------------
# De tabel voor op de opdrachtregel
# --------------------------------------------------------------------------

def tabel() -> list[dict]:
    """De drie opties op een rij, met per stuk het nummer, de titel en de functie."""
    return [{"nummer": nummer, "titel": titel, "functie": functie}
            for nummer, titel, functie in OPTIES]


def beschrijf() -> str:
    """Een leesbare tabel met de drie opties van deze module."""
    regels = ["Randapparatuur en levensbehoud (500-boek 235/285/310)", "",
              f"{'nr':>3}  {'onderwerp':<22} {'functie':<20}"]
    regels.append("-" * 50)
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {titel:<22} {functie:<20}")
    regels += ["",
               f"Labeltalen: ZPL II en ESC/POS-achtig; afkap: kaart-ID {KAART_ID_LENGTE}, "
               f"controlesom {CONTROLESOM_LENGTE} tekens",
               f"Herstartbeleid: vanaf {BASIS_WACHTTIJD} s verdubbelen tot hoogstens "
               f"{MAX_WACHTTIJD} s, hoogstens {MAX_POGINGEN} pogingen",
               "Updates worden nooit stilletjes geïnstalleerd; alleen gemeld."]
    return "\n".join(regels)
