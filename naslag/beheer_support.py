"""Onderhoud, updates en support: groep M van het 250-boek (opties 204-219).

Deze module gaat over de vraag die na de ingebruikname terugkomt: *de machine
draait — hoe houd ik hem heel, hoe werk ik veilig bij, en waar vind ik hulp als
er iets misgaat?* Geen tabel met alleen tekst, maar functies die echt rekenen:
een update wordt tegen een controlesom gehouden voordat hij doorgaat, twee
versienummers worden naast elkaar gelegd, een serviceverzoek wordt geregistreerd
en aan de afgesproken responstijd getoetst, een diagnosebundel wordt als echt
ZIP-bestand weggeschreven, en uit draaiuren wordt een vervangingsadvies
berekend.

Wat al in `onderhoud.py` staat, wordt hier niet overgedaan maar aangeroepen:
optie 212 leunt op `onderhoud.urenteller`, en optie 217 schrijft en leest via
`onderhoud.Onderhoudslog`. Zo blijft er één waarheid voor het onderhoudslog.

Alleen de standaardbibliotheek wordt gebruikt; er wordt nooit iets van internet
gehaald. De functies werken met wat de aanroeper meegeeft.
"""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

from werkspoor import onderhoud
#: De afspraak waaraan een serviceverzoek wordt getoetst, in uren.
SERVICE_AFSPRAAK_UREN = 8.0
#: Standaard schrijfgrootte voor een controlesom; groter leest sneller in.
BLOK_BYTES = 1024 * 1024

#: De zestien opties van groep M, met per optie het nummer, de titel en de naam
#: van de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (204, "Updates met terugroloptie", "update_met_terugrol"),
    (205, "Updatekanaal", "updatekanaal"),
    (206, "Bijwerken buiten draaidagen", "bijwerken_buiten_draaidagen"),
    (207, "Zelftest bij opstarten", "zelftest"),
    (208, "Diagnosebundel", "diagnosebundel"),
    (209, "Foutcodes met uitleg", "verklaar_fout"),
    (210, "Hulp in de app", "hulp_zoeken"),
    (211, "Sneltoetsen", "sneltoets"),
    (212, "Onderhoudsherinnering", "vervangingsadvies_machine"),
    (213, "Vorige instellingen terugzetten", "instellingen_terugzetten"),
    (214, "Proefomgeving", "proefomgeving"),
    (215, "Fout melden met één klik", "serviceverzoek"),
    (216, "Herstelmodus", "herstel_instellingen"),
    (217, "Onderhoudslogboek", "machine_gebeurtenissen"),
    (218, "Reservekaartlezer", "lezer_overschakelen"),
    (219, "Testset voor de machine", "werkstation_keuren"),
)


# --------------------------------------------------------------------------
# Hulpmiddelen: versies vergelijken en een controlesom berekenen
# --------------------------------------------------------------------------

def _versiedelen(versie: str) -> tuple[int, ...]:
    """Splits '1.2.3-beta' in (1, 2, 3); niet-cijferige delen tellen niet mee."""
    return tuple(int(deel) for deel in re.split(r"[.\-+]", str(versie)) if deel.isdigit())


def vergelijk_versies(a: str, b: str) -> int:
    """Vergelijk twee versienummers: -1 als a ouder is, 0 gelijk, 1 als a nieuwer is."""
    delen_a, delen_b = _versiedelen(a), _versiedelen(b)
    lengte = max(len(delen_a), len(delen_b))
    delen_a += (0,) * (lengte - len(delen_a))
    delen_b += (0,) * (lengte - len(delen_b))
    return (delen_a > delen_b) - (delen_a < delen_b)


def _sha256(pad: str | Path) -> str:
    """De SHA-256 van een bestand, in blokken gelezen zodat grote pakketten passen."""
    zegel = hashlib.sha256()
    with Path(pad).open("rb") as stroom:
        while blok := stroom.read(BLOK_BYTES):
            zegel.update(blok)
    return zegel.hexdigest()


# --------------------------------------------------------------------------
# 204-206: bijwerken zelf
# --------------------------------------------------------------------------

def update_met_terugrol(nieuwe_versie: str, *, huidige_versie: str,
                        pakket_pad: str | Path | None = None,
                        verwachte_sha256: str | None = None) -> dict:
    """204 — Werk veilig bij en houd de weg terug naar de vorige versie open.

    De nieuwe versie wordt eerst gecontroleerd: is er een controlesom opgegeven
    en een pakketbestand, dan moet de SHA-256 daarvan precies kloppen, anders
    gaat de update niet door. Daarna wordt een updateplan opgebouwd met een
    bewaarstap, zodat terugrollen altijd kan.
    """
    vergelijking = vergelijk_versies(nieuwe_versie, huidige_versie)
    if vergelijking <= 0:
        return {"nodig": False, "uitvoeren": False, "huidig": huidige_versie,
                "nieuw": nieuwe_versie, "controle": None, "terugrol_mogelijk": False,
                "plan": [], "tekst": f"Versie {nieuwe_versie} is niet nieuwer dan "
                                     f"{huidige_versie}; er valt niets bij te werken."}

    controle: bool | None = None
    digest: str | None = None
    if pakket_pad is not None:
        digest = _sha256(pakket_pad)
        if verwachte_sha256 is not None:
            controle = digest.lower() == verwachte_sha256.lower()
    if controle is False:
        return {"nodig": True, "uitvoeren": False, "huidig": huidige_versie,
                "nieuw": nieuwe_versie, "controle": False, "sha256": digest,
                "terugrol_mogelijk": False, "plan": [],
                "tekst": "De controlesom van het pakket klopt niet; de update is "
                         "tegengehouden en er is niets veranderd."}

    plan = [
        f"Controleer het pakket van {nieuwe_versie}"
        + (" (controlesom klopt)" if controle else " (geen controlesom opgegeven)"),
        f"Bewaar de huidige versie {huidige_versie} als terugrolpunt",
        f"Installeer {nieuwe_versie}",
        "Herstart de innamesoftware",
        "Draai de zelftest bij het opstarten",
    ]
    return {"nodig": True, "uitvoeren": True, "huidig": huidige_versie,
            "nieuw": nieuwe_versie, "controle": controle, "sha256": digest,
            "terugrol_mogelijk": True, "terugrol_naar": huidige_versie, "plan": plan,
            "tekst": f"Bijwerken van {huidige_versie} naar {nieuwe_versie} kan doorgaan; "
                     f"terugrollen naar {huidige_versie} is geregeld."}


def updatekanaal(beschikbaar: dict[str, list[str]], kanaal: str) -> dict:
    """205 — Kies tussen de stabiele en de testversie, en welke versie daarbij hoort.

    `beschikbaar` koppelt elk kanaal ('stabiel', 'test') aan zijn versienummers.
    Uit het gekozen kanaal wordt de hoogste versie gekozen; een testversie wordt
    met een waarschuwing geleverd.
    """
    kanalen = {naam.lower(): versies for naam, versies in beschikbaar.items()}
    if kanaal.lower() not in kanalen:
        return {"kanaal": kanaal, "gekozen": None, "bekend": sorted(kanalen),
                "tekst": f"Kanaal '{kanaal}' bestaat niet; kies uit {sorted(kanalen)}."}
    versies = list(kanalen[kanaal.lower()])
    if not versies:
        return {"kanaal": kanaal, "gekozen": None, "bekend": sorted(kanalen),
                "tekst": f"Kanaal '{kanaal}' heeft nog geen versies."}
    hoogste = versies[0]
    for versie in versies[1:]:
        if vergelijk_versies(versie, hoogste) > 0:
            hoogste = versie
    test = kanaal.lower() == "test"
    return {"kanaal": kanaal, "gekozen": hoogste, "alle": versies,
            "testversie": test, "bekend": sorted(kanalen),
            "tekst": (f"Testkanaal: versie {hoogste} is de nieuwste, maar kan "
                      "onverwachte fouten bevatten." if test else
                      f"Stabiel kanaal: versie {hoogste} is de aanbevolen versie.")}


def bijwerken_buiten_draaidagen(draaidagen: list[str], *, nu: datetime | None = None,
                                venster: tuple[int, int] = (22, 6)) -> dict:
    """206 — Mag er nu bijgewerkt worden, of staat er nog een draaidag op het spel?

    Bijwerken mag alleen op een dag zonder draaidag én binnen het opgegeven
    venster (standaard tussen 22:00 en 06:00, dus over middernacht heen).
    """
    nu = nu or datetime.now()
    start, eind = venster
    uur = nu.hour
    if start <= eind:
        binnen_venster = start <= uur < eind
    else:
        binnen_venster = uur >= start or uur < eind
    vandaag = nu.date().isoformat()
    op_draaidag = vandaag in set(draaidagen)
    mag = binnen_venster and not op_draaidag
    if op_draaidag:
        reden = "Er staat vandaag nog een draaidag gepland."
    elif not binnen_venster:
        reden = f"Het is nu buiten het venster {start:02d}:00-{eind:02d}:00."
    else:
        reden = "Geen draaidag en binnen het rustige venster."
    return {"mag_bijwerken": mag, "op_draaidag": op_draaidag,
            "binnen_venster": binnen_venster, "uur": uur, "tekst": reden}


# --------------------------------------------------------------------------
# 207-211: gezond houden en hulp
# --------------------------------------------------------------------------

#: Wat er bij het opstarten standaard wordt nagelopen.
ZELFTEST_ONDERDELEN = ("Kaartlezer", "Schijf A", "Schijf B", "Netwerk")


def zelftest(metingen: dict[str, object] | None = None, *,
             verwacht: tuple[str, ...] = ZELFTEST_ONDERDELEN) -> dict:
    """207 — Controleer kaartlezer, schijven en netwerk bij het opstarten.

    `metingen` geeft per onderdeel `True` (in orde), `False` (storing) of niets
    (niet gemeten). Wat niet gemeten is wordt als onbekend gemeld, niet als goed.
    """
    metingen = metingen or {}
    regels = []
    for naam in verwacht:
        waarde = metingen.get(naam)
        if waarde is None:
            ok: bool | None = None
            oordeel = "niet gemeten"
        else:
            ok = bool(waarde)
            oordeel = "in orde" if ok else "storing"
        regels.append({"naam": naam, "ok": ok, "oordeel": oordeel})
    geslaagd = all(r["ok"] is True for r in regels)
    open_ = [r["naam"] for r in regels if r["ok"] is not True]
    return {"regels": regels, "geslaagd": geslaagd, "open": open_,
            "tekst": ("Zelftest geslaagd: alles draait." if geslaagd else
                      "Zelftest niet volledig: " + ", ".join(open_) + " vragen aandacht.")}


def diagnosebundel(logbestanden: list[str | Path], status: dict,
                   *, doel_pad: str | Path) -> dict:
    """208 — Bundel logboeken en status in één ZIP-bestand voor support.

    De opgegeven logbestanden worden ingelezen en onder hun eigen naam in het
    archief gezet, samen met `status.json`. Het archief wordt echt weggeschreven
    naar `doel_pad`.
    """
    doel_pad = Path(doel_pad)
    doel_pad.parent.mkdir(parents=True, exist_ok=True)
    opgenomen: list[str] = []
    ontbreekt: list[str] = []
    with zipfile.ZipFile(doel_pad, "w", zipfile.ZIP_DEFLATED) as archief:
        for pad in logbestanden:
            pad = Path(pad)
            if pad.is_file():
                archief.write(pad, arcname=pad.name)
                opgenomen.append(pad.name)
            else:
                ontbreekt.append(str(pad))
        archief.writestr("status.json",
                         json.dumps(status, ensure_ascii=False, indent=2))
    grootte = doel_pad.stat().st_size
    return {"bestand": str(doel_pad), "opgenomen": opgenomen, "ontbreekt": ontbreekt,
            "bytes": grootte, "sha256": _sha256(doel_pad),
            "tekst": (f"Diagnosebundel met {len(opgenomen)} logbestand(en) geschreven "
                      f"naar {doel_pad} ({grootte} bytes).")}


#: Foutcodes met de vaste uitleg en het advies dat in de app verschijnt.
FOUTCODES: dict[str, dict[str, str]] = {
    "K001": {"titel": "Kaartlezer niet gevonden",
             "uitleg": "De software ziet de kaartlezer niet.",
             "advies": "Controleer de kabel, probeer een andere poort, en kies dan "
                       "opnieuw de lezer."},
    "K002": {"titel": "Kaart wordt niet herkend",
             "uitleg": "De kaart is aangesloten maar het bestandssysteem is onbekend.",
             "advies": "Haal de kaart eruit en er weer in, of controleer de kaart in "
                       "een andere lezer."},
    "S001": {"titel": "Doelschijf vol",
             "uitleg": "De bestemmingsschijf heeft niet genoeg vrije ruimte.",
             "advies": "Maak ruimte vrij of kies een andere bestemming voordat je begint."},
    "N001": {"titel": "Netwerk onbereikbaar",
             "uitleg": "De doelserver antwoordt niet.",
             "advies": "Controleer de verbinding en de inloggegevens van de share."},
    "V001": {"titel": "Controlesom klopt niet",
             "uitleg": "Het gekopieerde bestand is niet gelijk aan het origineel.",
             "advies": "Kopieer het bestand opnieuw; vertrouw de eerste kopie niet."},
}


def verklaar_fout(code: str) -> dict:
    """209 — Geef bij een foutcode de vaste uitleg en het advies."""
    sleutel = str(code).strip().upper()
    gegevens = FOUTCODES.get(sleutel)
    if gegevens is None:
        return {"code": sleutel, "bekend": False, "titel": None, "uitleg": None,
                "advies": None,
                "tekst": f"Foutcode {sleutel} is onbekend; raadpleeg de support."}
    return {"code": sleutel, "bekend": True, "titel": gegevens["titel"],
            "uitleg": gegevens["uitleg"], "advies": gegevens["advies"],
            "tekst": f"{sleutel} — {gegevens['titel']}: {gegevens['uitleg']} "
                     f"Advies: {gegevens['advies']}"}


#: De onderwerpen van de hulp in de app.
HULPONDERWERPEN: tuple[dict[str, str], ...] = (
    {"titel": "Een kaart innemen", "tekst": "Steek de kaart in de lezer, kies de "
     "productie en druk op Start. De software kopieert en controleert alles."},
    {"titel": "Bijwerken", "tekst": "Via Instellingen kies je het updatekanaal en "
     "werk je bij op een rustig moment; terugrollen kan altijd."},
    {"titel": "Schijf vol", "tekst": "Verschijnt de melding dat de schijf vol is, "
     "maak dan ruimte vrij of kies een andere bestemming."},
    {"titel": "Een diagnose sturen", "tekst": "Kies Fout melden met één klik; de "
     "logboeken gaan dan gebundeld naar de support."},
)


def hulp_zoeken(term: str, *, onderwerpen: tuple[dict[str, str], ...] = HULPONDERWERPEN) -> dict:
    """210 — Zoek een onderwerp in de hulp, zodat niemand een pdf hoeft te zoeken."""
    gezocht = term.strip().lower()
    treffers = [onderwerp for onderwerp in onderwerpen
                if gezocht in onderwerp["titel"].lower()
                or gezocht in onderwerp["tekst"].lower()]
    return {"term": term, "treffers": treffers, "aantal": len(treffers),
            "tekst": (f"Geen hulp gevonden bij '{term}'." if not treffers else
                      f"{len(treffers)} onderwerp(en) gevonden bij '{term}'.")}


#: De sneltoetsen voor ervaren gebruikers.
SNELTOETSEN: dict[str, str] = {
    "ingest_starten": "Ctrl+Enter",
    "ingest_pauzeren": "Ctrl+P",
    "kaart_uitwerpen": "Ctrl+U",
    "hulp_openen": "F1",
    "volgend_scherm": "Ctrl+Tab",
}


def sneltoets(actie: str, *, toetsen: dict[str, str] = SNELTOETSEN) -> dict:
    """211 — Geef de sneltoets bij een actie, of alle sneltoetsen als er niets gevraagd is."""
    if not actie:
        return {"actie": None, "toets": None, "alle": dict(toetsen),
                "tekst": "Alle sneltoetsen: " + ", ".join(
                    f"{naam} = {comb}" for naam, comb in sorted(toetsen.items()))}
    toets = toetsen.get(actie)
    if toets is None:
        return {"actie": actie, "toets": None, "alle": dict(toetsen),
                "tekst": f"Actie '{actie}' heeft geen sneltoets."}
    return {"actie": actie, "toets": toets, "alle": dict(toetsen),
            "tekst": f"{actie} = {toets}"}


# --------------------------------------------------------------------------
# 212-213: levensduur en instellingen
# --------------------------------------------------------------------------

def vervangingsadvies_machine(standen: list[dict], *, nu: datetime | None = None,
                              interval_dagen: int = 365) -> dict:
    """212 — Bereken uit de draaiuren welk onderdeel aan vervanging toe is.

    Per onderdeel wordt `onderhoud.urenteller` aangeroepen, zodat de grens op één
    plek belegd blijft. `standen` zijn regels met `naam` en `uren`. Met
    `laatste_onderhoud` (jjjj-mmdd, optioneel) wordt ook de volgende
    onderhoudsbeurt gepland.
    """
    nu = nu or datetime.now()
    advies, aan_de_beurt = [], []
    for regel in standen:
        naam = str(regel.get("naam", "?"))
        telling = onderhoud.urenteller({"hours": regel.get("uren")})
        toe = telling.get("resterend") is not None and telling["resterend"] <= 0
        advies.append({"naam": naam, "uren": telling.get("uren"), "toe": toe,
                       "tekst": telling["tekst"]})
        if toe:
            aan_de_beurt.append(naam)
    volgende_beurt = None
    for regel in standen:
        vorige = regel.get("laatste_onderhoud")
        if vorige:
            moment = datetime.strptime(str(vorige), "%Y-%m-%d")
            volgende_beurt = (moment + timedelta(days=interval_dagen)).date().isoformat()
            break
    return {"advies": advies, "aan_de_beurt": aan_de_beurt,
            "volgende_beurt": volgende_beurt,
            "tekst": ("Nog geen onderdeel aan vervanging toe." if not aan_de_beurt else
                      "Aan vervanging toe: " + ", ".join(aan_de_beurt) + ".")}


def instellingen_terugzetten(geschiedenis: list[dict], doel_datum: str) -> dict:
    """213 — Zet de instellingen terug naar de stand van vóór `doel_datum`.

    `geschiedenis` zijn momentopnamen met `datum` (jjjj-mmdd) en `instellingen`.
    Er wordt de nieuwste momentopname gekozen die strikt vóór `doel_datum` ligt,
    dus precies de stand van 'gisteren'.
    """
    bruikbaar = [m for m in geschiedenis if str(m.get("datum", "")) < doel_datum]
    if not bruikbaar:
        return {"gevonden": False, "datum": None, "instellingen": {},
                "tekst": f"Geen momentopname van vóór {doel_datum} gevonden."}
    gekozen = max(bruikbaar, key=lambda m: str(m.get("datum", "")))
    return {"gevonden": True, "datum": gekozen.get("datum"),
            "instellingen": dict(gekozen.get("instellingen", {})),
            "tekst": f"Instellingen teruggezet naar de stand van {gekozen.get('datum')}."}


# --------------------------------------------------------------------------
# 214-216: veilig proberen, melden en herstellen
# --------------------------------------------------------------------------

def proefomgeving(doel_pad: str | Path, inhoud: str, *, proef: bool = True) -> dict:
    """214 — Schrijf iets weg in de proefomgeving, of juist niet.

    Staat `proef` op True (het uitgangspunt), dan wordt er niets op schijf gezet
    en blijft de echte omgeving ongemoeid. Alleen met `proef=False` wordt het
    bestand daadwerkelijk geschreven.
    """
    doel_pad = Path(doel_pad)
    if proef:
        return {"geschreven": False, "proef": True, "pad": str(doel_pad),
                "bytes": 0,
                "tekst": f"Proefomgeving: {doel_pad} zou zijn geschreven, maar er "
                         "is niets op schijf gezet."}
    doel_pad.parent.mkdir(parents=True, exist_ok=True)
    doel_pad.write_text(inhoud, encoding="utf-8")
    return {"geschreven": True, "proef": False, "pad": str(doel_pad),
            "bytes": len(inhoud.encode("utf-8")),
            "tekst": f"{doel_pad} is echt geschreven in de echte omgeving."}


def serviceverzoek(omschrijving: str, *, gemeld: datetime,
                   gereageerd: datetime | None = None,
                   verzoeken: list[dict] | None = None,
                   afspraak_uren: float = SERVICE_AFSPRAAK_UREN) -> dict:
    """215 — Registreer een foutmelding en toets de responstijd aan de afspraak.

    Het verzoek wordt aan de lijst toegevoegd met een volgnummer. Is er al
    gereageerd, dan wordt de doorlooptijd in uren berekend en aan `afspraak_uren`
    getoetst; zo niet, dan staat het verzoek nog open en is de responstijd
    onbekend.
    """
    verzoeken = list(verzoeken or [])
    nummer = len(verzoeken) + 1
    record = {"nummer": nummer, "omschrijving": omschrijving,
              "gemeld": gemeld.isoformat(timespec="seconds"),
              "gereageerd": gereageerd.isoformat(timespec="seconds") if gereageerd else None}
    doorlooptijd = None
    binnen_afspraak: bool | None = None
    if gereageerd is not None:
        doorlooptijd = round((gereageerd - gemeld).total_seconds() / 3600.0, 2)
        binnen_afspraak = doorlooptijd <= afspraak_uren
    record["doorlooptijd_uren"] = doorlooptijd
    record["binnen_afspraak"] = binnen_afspraak
    verzoeken.append(record)
    if binnen_afspraak is None:
        tekst = f"Serviceverzoek {nummer} geregistreerd; nog geen reactie, dus nog open."
    elif binnen_afspraak:
        tekst = f"Serviceverzoek {nummer} is binnen {doorlooptijd} uur beantwoord (afspraak {afspraak_uren} uur)."
    else:
        tekst = (f"Serviceverzoek {nummer} duurde {doorlooptijd} uur en is daarmee "
                 f"over de afspraak van {afspraak_uren} uur heen.")
    return {"record": record, "verzoeken": verzoeken, "nummer": nummer,
            "binnen_afspraak": binnen_afspraak, "tekst": tekst}


def herstel_instellingen(huidig: dict, standaard: dict[str, object]) -> dict:
    """216 — Herstel beschadigde instellingen aan de hand van de standaardwaarden.

    Ontbreekt een sleutel, of heeft hij het verkeerde type, dan komt de
    standaardwaarde ervoor in de plaats. Wat goed was blijft staan; wat hersteld
    is wordt met naam en al gemeld.
    """
    nieuw = dict(huidig)
    hersteld = []
    for sleutel, waarde in standaard.items():
        huidige_waarde = nieuw.get(sleutel, None)
        if sleutel not in nieuw or not isinstance(huidige_waarde, type(waarde)):
            nieuw[sleutel] = waarde
            hersteld.append(sleutel)
    return {"instellingen": nieuw, "hersteld": hersteld,
            "tekst": ("Alle instellingen waren in orde." if not hersteld else
                      "Hersteld naar de standaardwaarde: " + ", ".join(hersteld) + ".")}


# --------------------------------------------------------------------------
# 217-219: het logboek en de keuring van de machine
# --------------------------------------------------------------------------

def machine_gebeurtenissen(pad: str | Path) -> dict:
    """217 — Wat is er aan de machine gebeurd, gelezen uit het onderhoudslog.

    Er wordt gebruikgemaakt van `onderhoud.Onderhoudslog`, zodat dit log en het
    log van groep P hetzelfde formaat houden. Er wordt geteld per soort
    handeling ('wat') en de laatste regel wordt bovenaan gezet.
    """
    log = onderhoud.Onderhoudslog(pad)
    regels = log.regels()
    per_soort: dict[str, int] = {}
    for regel in regels:
        soort = str(regel.get("wat", "?"))
        per_soort[soort] = per_soort.get(soort, 0) + 1
    laatste = max(regels, key=lambda r: r.get("datum", "")) if regels else None
    return {"aantal": len(regels), "per_soort": per_soort, "laatste": laatste,
            "tekst": ("Nog niets gebeurd aan deze machine." if not regels else
                      f"{len(regels)} handeling(en); laatst: {laatste.get('wat', '?')} "
                      f"op {laatste.get('datum', '?')}.")}


def lezer_overschakelen(lezers: list[dict]) -> dict:
    """218 — Kies de kaartlezer, en val terug op de reserve als de eerste hapert.

    `lezers` staan op volgorde van voorkeur: de eerste is de hoofdlezer. Vanaf de
    eerste die in orde is wordt teruggevallen; is dat niet de hoofdlezer, dan is
    er overgeschakeld naar de reserve.
    """
    if not lezers:
        return {"gekozen": None, "overgeschakeld": False, "uitgevallen": [],
                "tekst": "Geen lezers bekend."}
    hoofdlezer = lezers[0].get("naam", "?")
    uitgevallen = [str(l.get("naam", "?")) for l in lezers if l.get("ok") is not True]
    gekozen = next((l for l in lezers if l.get("ok") is True), None)
    if gekozen is None:
        return {"gekozen": None, "hoofdlezer": hoofdlezer, "overgeschakeld": False,
                "uitgevallen": uitgevallen,
                "tekst": "Geen enkele lezer is in orde; er kan niet worden overgeschakeld."}
    naam = gekozen.get("naam", "?")
    over = naam != hoofdlezer
    return {"gekozen": naam, "hoofdlezer": hoofdlezer, "overgeschakeld": over,
            "uitgevallen": uitgevallen,
            "tekst": (f"Overgeschakeld naar de reservelezer '{naam}'." if over else
                      f"De hoofdlezer '{naam}' is in orde.")}


#: De eisen waarmee een werkstation wordt gekeurd: minimumsnelheden en het
#: maximum aantal leesfouten.
TESTSET: tuple[dict[str, object], ...] = (
    {"naam": "leesSnelheid", "eenheid": "MB/s", "minimum": 800.0, "maximum": None},
    {"naam": "schrijfSnelheid", "eenheid": "MB/s", "minimum": 700.0, "maximum": None},
    {"naam": "netwerkSnelheid", "eenheid": "MB/s", "minimum": 100.0, "maximum": None},
    {"naam": "leesfouten", "eenheid": "", "minimum": None, "maximum": 0},
)


def werkstation_keuren(metingen: dict[str, float], *,
                       eisen: tuple[dict[str, object], ...] = TESTSET) -> dict:
    """219 — Keur een werkstation met de testset: haalt het de eisen of niet?

    `metingen` geeft per eis de gemeten waarde. Ontbreekt een meting, dan geldt de
    eis als niet gehaald (en dus als reden om het station af te keuren), net zoals
    bij een echte keuring.
    """
    regels, niet_gehaald = [], []
    for eis in eisen:
        naam = str(eis["naam"])
        waarde = metingen.get(naam)
        ok = False
        if isinstance(waarde, (int, float)):
            minimum, maximum = eis.get("minimum"), eis.get("maximum")
            ok = ((minimum is None or waarde >= minimum)
                  and (maximum is None or waarde <= maximum))
        if not ok:
            niet_gehaald.append(naam)
        regels.append({"naam": naam, "waarde": waarde, "eenheid": eis["eenheid"],
                       "minimum": eis.get("minimum"), "maximum": eis.get("maximum"),
                       "ok": ok})
    geslaagd = not niet_gehaald
    return {"regels": regels, "geslaagd": geslaagd, "niet_gehaald": niet_gehaald,
            "tekst": ("Werkstation doorstaat de keuring." if geslaagd else
                      "Keuring niet gehaald op: " + ", ".join(niet_gehaald) + ".")}


# --------------------------------------------------------------------------
# De tabel voor op de opdrachtregel
# --------------------------------------------------------------------------

def tabel() -> list[dict]:
    """De zestien opties op een rij, met per stuk het nummer, de titel en de functie."""
    return [{"nummer": nummer, "titel": titel, "functie": functie}
            for nummer, titel, functie in OPTIES]


def beschrijf() -> str:
    """Een leesbare tabel met de zestien opties van groep M."""
    regels = ["Onderhoud, updates en support (250-boek 204-219)", "",
              f"{'nr':>3}  {'onderwerp':<32} {'functie':<30}"]
    regels.append("-" * 68)
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {titel:<32} {functie:<30}")
    regels += ["", f"Serviceafspraak: {SERVICE_AFSPRAAK_UREN:.0f} uur responstijd",
               f"Bekende foutcodes: {', '.join(sorted(FOUTCODES))}",
               f"Geteste onderdelen bij opstart: {', '.join(ZELFTEST_ONDERDELEN)}"]
    return "\n".join(regels)
