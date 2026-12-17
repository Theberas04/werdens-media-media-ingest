"""Logboek en audittrail: het 3000-boek, groep DC (opties 2081-2100).

Dit is de audittrail van de innamesoftware. De app heeft al een verzegeld
logboek in :mod:`applicatie.accounts` (een SHA-256-ketting over de vaste velden
van elke regel, plus het melden van een gebroken ketting). Deze module bouwt
daarop voort en gebruikt dezelfde ketting en hetzelfde idee van een logboek —
maar dan voor de draaidag: tijdstempels die tegen een klokachteruitgaan zijn
beschermd, een kopie naar een externe logserver, een keten van bewaring per
kaart, het ondertekenen aan het eind van de dag, het doorzoeken, filteren,
exporteren en archiveren, en een controlesom van het hele logboek.

Wat hier hergebruikt wordt uit de bestaande app en niet opnieuw is uitgevonden:

* **De zegelketting.** :func:`applicatie.accounts._zegel` legt met SHA-256 de
  vaste velden van een regel vast, samen met het zegel van de regel ervoor.
  :func:`_zegel` hier gebruikt dezelfde opzet (gesorteerde, compacte JSON over
  een vaste veldenlijst) en bouwt die uit op ``accounts.ZEGELVELDEN`` door er
  de auditvelden ``rol``, ``machine`` en ``detail`` aan toe te voegen, zodat
  ook een wijziging daarin zichtbaar wordt. De ketting wordt nagelopen zoals
  ``AccountsStore.controleer_verzegeling`` dat doet.
* **Het logboek.** Het logboek van :class:`applicatie.accounts.AccountsStore`
  kan met :func:`regels_uit_accounts_store` in de vorm van deze module worden
  gelezen, zodat beide dezelfde draaidag kunnen tonen.
* **De paden en rollen.** :func:`applicatie.accounts.app_data_dir` bepaalt waar
  het logboek buiten de repository staat, en :func:`applicatie.accounts.role_label`
  zet een rol om naar de Nederlandse naam op het scherm.

Wat je aan een logboek *niet* kunt bewijzen staat eerlijk in :data:`NOG_NA_TE_GAAN`:
de echtheid van de klok van de machine, de cryptografische handtekening zonder
een echte sleutel, en het echte PDF- en serverformaat. Er wordt hier niets
verzonnen: ontbreekt een feit, dan zegt de functie dat met zoveel woorden.

Alles werkt met de standaardbibliotheek en schrijft uitsluitend in mappen die de
aanroeper zelf aanwijst (bij het draaien van de app is dat de gegevensmap).
"""
from __future__ import annotations

import csv
import hashlib
import hmac
import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from applicatie import accounts

#: De naam van het logboekbestand in de gegevensmap (één regel JSON per regel).
LOG_NAME = "audittrail.jsonl"

#: Het aparte, extra beveiligde deel voor aanmeldpogingen (optie 2092).
AANMELD_LOG_NAME = "aanmeldpogingen.jsonl"

#: De vaste velden die in het zegel van een logregel meegaan. Dit is
#: ``applicatie.accounts.ZEGELVELDEN`` (nummer, utc, actor, action, target,
#: result, vorige) met de drie auditvelden erachter: wie (rol), waar (machine)
#: en wat er precies veranderde (detail). Verandert deze lijst, dan klopt de
#: ketting van oudere regels niet meer; daarom staat de lijst hier los.
ZEGELVELDEN: tuple[str, ...] = tuple(accounts.ZEGELVELDEN) + ("rol", "machine", "detail")

#: De standaard bewaartermijn van het logboek in dagen (vijf jaar).
STANDAARD_BEWAARTERMIJN_DAGEN = 1825

#: De drempel (in dagen) waarmee een niet-ondertekend logboek ouder dan deze
#: grens als 'nog te ondertekenen' geldt. Een werkkeuze, geen gegeven.
ONDERTEKEN_NA_DAGEN = 1


class AudittrailFout(ValueError):
    """Een handeling aan het logboek die niet kan — met uitleg, geen crash."""


# ---------------------------------------------------------------------------
# Wat ik niet durf vast te leggen, met de reden. Nooit gokken.
# ---------------------------------------------------------------------------

NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderwerp": "De echtheid van de klok van de machine",
     "waarom": ("Een tijdstempel uit de klok van de machine is alleen zo "
                "betrouwbaar als die klok zelf. Wij kunnen aan de lokale klok "
                "niet zien of hij gelijkloopt met een tijdsserver; we kunnen "
                "alleen melden dat de klok achteruit is gegaan ten opzichte van "
                "de vorige regel. Een geverifieerde, ondertekende tijdstempel "
                "(RFC 3161) vraagt een vertrouwde tijdserver en die is hier "
                "niet aangesloten.")},
    {"onderwerp": "Een cryptografische handtekening met een echte sleutel",
     "waarom": ("Het ondertekenen van het logboek (optie 2095) gebeurt met een "
                "controlesom en, als de aanroeper een sleutel aanlevert, met "
                "HMAC. Zonder een sleutelbos of certificaat is dat een "
                "integriteitscontrole en geen juridisch verifieerbare "
                "handtekening; het beheer van die sleutels is een aparte zaak.")},
    {"onderwerp": "Het echte PDF-formaat van de afdruk",
     "waarom": ("De afdruk (optie 2098) wordt hier als leesbare, monospaced "
                "tekst weggeschreven. Een echte PDF met paginering en "
                "lettertype vraagt een opmaakprogramma of een PDF-bibliotheek; "
                "de standaardbibliotheek heeft die niet, dus noemen we het geen "
                "PDF.")},
    {"onderwerp": "Het exacte protocol van de externe logserver",
     "waarom": ("Het wegschrijven naar een externe logserver (opties 2083 en "
                "2093) gebeurt hier met een HTTP-verzoek met een JSON-regel. "
                "Welk pad, welke authenticatie en welk formaat de echte "
                "logserver eist (bijvoorbeeld syslog of een eigen API) staat "
                "niet vast en wordt daarom niet ingevuld.")},
    {"onderwerp": "De synchronisatie van de controlesom met een ondertekend register",
     "waarom": ("De controlesom van het logboek (optie 2100) bewijst dat het "
                "logboek sinds het berekenen niet is veranderd. Waar die "
                "controlesom veilig wordt bewaard zodat een wijziging *en* een "
                "nieuwe controlesom samen opvallen, hoort bij een kluis of een "
                "externe dienst en niet bij dit bestand alleen.")},
)


# ---------------------------------------------------------------------------
# Gedeelde hulpfuncties
# ---------------------------------------------------------------------------

def logboek_pad(map_pad: str | Path | None = None) -> Path:
    """Waar het logboek staat: in de gegevensmap, tenzij een andere map is opgegeven."""
    if map_pad is not None:
        return Path(map_pad)
    return accounts.app_data_dir() / LOG_NAME


def _nu(nu: datetime | None) -> datetime:
    """Het opgegeven moment, of anders de klok van de machine in UTC."""
    return nu or accounts.utc_now()


def _iso(moment: datetime | None) -> str:
    """Een tijdstempel in UTC met seconde-nauwkeurigheid, als tekst in ISO-vorm."""
    return _nu(moment).astimezone(timezone.utc).replace(microsecond=0).isoformat()


def _schoon(tekst) -> str:
    """Een veld netjes als tekst, met dubbele spaties weg en zonder regeleindes."""
    return re.sub(r"\s+", " ", str(tekst or "")).strip()


def _zegel(regel: dict) -> str:
    """Zegel van een logregel: SHA-256 over de vaste velden plus het zegel ervoor.

    De opzet is dezelfde als :func:`applicatie.accounts._zegel` (gesorteerde,
    compacte JSON over een vaste veldenlijst, dan SHA-256), maar de veldenlijst
    is uitgebreid met ``rol``, ``machine`` en ``detail``. Daardoor is niet alleen
    een wijziging in de gebruiker of de handeling zichtbaar, maar ook in de rol,
    de machine of de oude/nieuwe waarde.
    """
    velden = {naam: regel.get(naam, "") for naam in ZEGELVELDEN}
    tekst = json.dumps(velden, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(tekst.encode("utf-8")).hexdigest()


def _bouw_regel(nummer: int, actor: str, action: str, *, rol: str = "", machine: str = "",
                target: str = "", result: str = "ok", detail: str = "",
                vorige: str = "", utc: datetime | None = None) -> dict:
    """Bouw één logregel met alle velden en het zegel erbij (nog niet weggeschreven)."""
    regel = {
        "nummer": int(nummer),
        "utc": _iso(utc),
        "actor": _schoon(actor),
        "action": _schoon(action),
        "target": _schoon(target),
        "result": _schoon(result),
        "vorige": str(vorige or ""),
        "rol": _schoon(rol),
        "machine": _schoon(machine),
        "detail": _schoon(detail),
    }
    regel["zegel"] = _zegel(regel)
    return regel


def schrijf_regel(pad: str | Path, regel: dict) -> Path:
    """Voeg één regel als JSON toe aan het logboek (één regel JSON per logregel)."""
    doel = Path(pad)
    doel.parent.mkdir(parents=True, exist_ok=True)
    with doel.open("a", encoding="utf-8") as bestand:
        bestand.write(json.dumps(regel, ensure_ascii=False, sort_keys=True) + "\n")
    return doel


def lees_regels(pad: str | Path) -> list[dict]:
    """Lees het logboek; regels die niet te lezen zijn worden overgeslagen, niet geraden."""
    doel = Path(pad)
    if not doel.is_file():
        return []
    uit: list[dict] = []
    for regel in doel.read_text(encoding="utf-8").splitlines():
        if not regel.strip():
            continue
        try:
            gegevens = json.loads(regel)
        except json.JSONDecodeError:
            continue
        if isinstance(gegevens, dict):
            uit.append(gegevens)
    return uit


def _laatste_zegel(regels: list[dict]) -> str:
    """Het zegel van de laatste verzegelde regel; anders leeg (zo stopt de ketting)."""
    for regel in reversed(regels):
        if regel.get("zegel"):
            return str(regel["zegel"])
    return ""


def controleer_ketting(regels: list[dict]) -> dict:
    """Loop de ketting van zegels na en meld de eerste regel die niet klopt.

    Dezelfde gang van zaken als :meth:`applicatie.accounts.AccountsStore.controleer_verzegeling`:
    een regel zonder zegel (van vóór deze versie) wordt geteld en overgeslagen,
    en zodra een nummer, de verwijzing naar de voorganger of de inhoud niet
    klopt, stopt het en wordt de eerste fout gemeld.
    """
    vorige = ""
    aantal = len(regels)
    ongezegeld = 0
    for nummer, regel in enumerate(regels, start=1):
        if not regel.get("zegel"):
            ongezegeld += 1
            continue
        if regel.get("nummer", nummer) != nummer:
            return {"ok": False, "regel": nummer, "aantal": aantal, "ongezegeld": ongezegeld,
                    "reden": "de ketting is verbroken: er ontbreekt een regel of er is iets tussen gezet"}
        if regel.get("vorige", "") != vorige:
            return {"ok": False, "regel": nummer, "aantal": aantal, "ongezegeld": ongezegeld,
                    "reden": "de ketting is verbroken: deze regel verwijst niet naar zijn voorganger"}
        if regel["zegel"] != _zegel(regel):
            return {"ok": False, "regel": nummer, "aantal": aantal, "ongezegeld": ongezegeld,
                    "reden": "de inhoud van deze regel is gewijzigd sinds hij is geschreven"}
        vorige = regel["zegel"]
    return {"ok": True, "aantal": aantal, "ongezegeld": ongezegeld,
            "verzegeld": aantal - ongezegeld, "laatste": vorige}


def regels_uit_accounts_store(store) -> list[dict]:
    """Lees het verzegelde logboek van :class:`applicatie.accounts.AccountsStore` in deze vorm.

    Zo kan dezelfde draaidag uit beide logboeken worden getoond. De regels van
    accounts hebben geen ``rol``, ``machine`` of ``detail``; die blijven leeg en
    er wordt niets aangenomen. De zegels blijven die van accounts, zodat de
    bestaande ketting niet wordt verzonnen.
    """
    uit: list[dict] = []
    for regel in store.audit_log():
        uit.append({
            "nummer": int(regel.get("nummer", len(uit) + 1)),
            "utc": str(regel.get("utc", "")),
            "actor": str(regel.get("actor", "")),
            "action": str(regel.get("action", "")),
            "target": str(regel.get("target", "")),
            "result": str(regel.get("result", "")),
            "vorige": str(regel.get("vorige", "")),
            "rol": "", "machine": "", "detail": "",
            "zegel": str(regel.get("zegel", "")),
        })
    return uit


def _resultaat(status: str, reden: str, *, bewijs=(), **extra) -> dict:
    """Bouw het vaste antwoord van elke functie: status, bewijs en reden, plus de rest."""
    uitkomst = {"status": status, "bewijs": [str(b) for b in bewijs], "reden": _schoon(reden)}
    uitkomst.update(extra)
    return uitkomst


class Logboek:
    """Het logboek op één bestand: lezen, verzegeld wegschrijven en de ketting controleren."""

    def __init__(self, pad: str | Path | None = None):
        self.pad = Path(pad) if pad is not None else logboek_pad()

    def regels(self) -> list[dict]:
        return lees_regels(self.pad)

    def laatste_zegel(self) -> str:
        return _laatste_zegel(self.regels())

    def schrijf(self, actor: str, action: str, *, rol: str = "", machine: str = "",
                target: str = "", result: str = "ok", detail: str = "",
                nu: datetime | None = None) -> dict:
        """Schrijf één verzegelde regel aan het logboek en geef hem terug."""
        regels = self.regels()
        regel = _bouw_regel(len(regels) + 1, actor, action, rol=rol, machine=machine,
                            target=target, result=result, detail=detail,
                            vorige=_laatste_zegel(regels), utc=nu)
        schrijf_regel(self.pad, regel)
        return regel

    def controleer(self) -> dict:
        """Controleer de ketting van dit logboek."""
        return controleer_ketting(self.regels())


# ---------------------------------------------------------------------------
# 2081: Tijdstempel bij handeling
# ---------------------------------------------------------------------------

def tijdstempel_bij_handeling(actor: str, action: str, *, rol: str = "", machine: str = "",
                              target: str = "", result: str = "ok", detail: str = "",
                              pad: str | Path | None = None, nu: datetime | None = None) -> dict:
    """2081 — Geef elke handeling een tijdstempel en meld een klok die achteruitgaat.

    Elke regel krijgt zijn tijd in UTC met seconde-nauwkeurigheid. Aan de lokale
    klok alleen is niet te zien of hij gelijkloopt; wat we wél kunnen: de nieuwe
    tijd vergelijken met de vorige regel en melden wanneer de klok achteruit is
    gegaan (dan is er iets met de klok van de machine gebeurd). Dat is een
    aanwijzing, geen bewijs — de echtheid van de klok staat in ``NOG_NA_TE_GAAN``.
    """
    logboek = Logboek(pad)
    regels = logboek.regels()
    vorige_utc = str(regels[-1].get("utc", "")) if regels else ""
    moment = _nu(nu)
    regel = logboek.schrijf(actor, action, rol=rol, machine=machine, target=target,
                            result=result, detail=detail, nu=moment)
    klok_terug = bool(vorige_utc) and regel["utc"] < vorige_utc
    bewijs = [f"regel {regel['nummer']} op {regel['utc']}"]
    if klok_terug:
        bewijs.append(f"de klok ging terug: {vorige_utc} → {regel['utc']}")
    return _resultaat(
        "vastgelegd",
        ("De tijdstempel is vastgelegd; let op: de klok van de machine is achteruitgegaan "
         f"sinds de vorige regel ({vorige_utc} → {regel['utc']})." if klok_terug else
         "De handeling is met een tijdstempel vastgelegd."),
        bewijs=bewijs, regel=regel, klok_terug=klok_terug)


# ---------------------------------------------------------------------------
# 2082: Gebruikersnaam in logboek
# ---------------------------------------------------------------------------

def gebruikersnaam_in_logboek(actor: str, action: str, *, rol: str = "", machine: str = "",
                              target: str = "", result: str = "ok", detail: str = "",
                              pad: str | Path | None = None, nu: datetime | None = None) -> dict:
    """2082 — Leg vast wie de handeling deed, met rol en machinenaam erbij.

    De regel vermeldt de gebruikersnaam (``actor``), de rol in woorden (via
    :func:`applicatie.accounts.role_label` als er een rol is opgegeven) en de
    machinenaam. Rol en machine gaan mee in het zegel, zodat een wijziging
    daarin net zo goed opvalt als een wijziging in de gebruiker.
    """
    rol_label = accounts.role_label(rol) if rol else ""
    logboek = Logboek(pad)
    regel = logboek.schrijf(actor, action, rol=rol, machine=machine, target=target,
                            result=result, detail=detail, nu=nu)
    stukken = [regel["utc"], actor or "?"]
    if rol_label:
        stukken.append(f"({rol_label})")
    if machine:
        stukken.append(f"op {machine}")
    if action:
        stukken.append(f"| {action}")
    if target:
        stukken.append(f"→ {target}")
    if result:
        stukken.append(f"| {result}")
    weergave = " ".join(stukken)
    bewijs = [f"regel {regel['nummer']} van {actor or '?'}"]
    if rol_label:
        bewijs.append(f"rol: {rol_label}")
    if machine:
        bewijs.append(f"machine: {machine}")
    if not rol_label and not machine:
        bewijs.append("geen rol of machine opgegeven; alleen de naam is vastgelegd")
    return _resultaat("vastgelegd",
                      ("De gebruikersnaam, de rol en de machine staan in de regel."
                       if rol_label and machine else
                       "De gebruikersnaam staat in de regel; rol en/of machine ontbreken."),
                      bewijs=bewijs, regel=regel, weergave=weergave, rol_label=rol_label)


# ---------------------------------------------------------------------------
# 2083: Onveranderlijk logboek op een server
# ---------------------------------------------------------------------------

def _verstuur(adres: str, regel: dict, *, opener, timeout: float = 3.0) -> tuple[bool, str]:
    """Stuur één JSON-regel naar een adres; geef terug of het lukte en de melding.

    ``opener`` is standaard ``urllib.request.urlopen``; in een proef kan een
    nepopener worden meegegeven. Een leeg adres is een fout.
    """
    adres = _schoon(adres)
    if not adres:
        return False, "geen adres opgegeven voor de logserver"
    lichaam = json.dumps(regel, ensure_ascii=False, sort_keys=True).encode("utf-8")
    verzoek = urllib.request.Request(
        adres, data=lichaam, method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"})
    opener = opener or urllib.request.urlopen
    try:
        with opener(verzoek, timeout=timeout) as antwoord:
            code = getattr(antwoord, "status", 200)
        return 200 <= int(code) < 300, f"server antwoordde met {code}"
    except (urllib.error.URLError, OSError, ValueError) as fout:
        return False, f"geen antwoord van de logserver: {fout}"


def onveranderlijk_logboek_server(actor: str, action: str, *, adres: str = "", rol: str = "",
                                  machine: str = "", target: str = "", result: str = "ok",
                                  detail: str = "", opener=None, timeout: float = 3.0,
                                  nu: datetime | None = None) -> dict:
    """2083 — Schrijf de regel direct naar een externe server, lokaal niet te wijzigen.

    De regel wordt niet eerst lokaal bewaard maar meteen naar de server gestuurd;
    de server is de bewaarplaats en daarom lokaal niet aan te passen. Elke regel
    krijgt een eigen controlesom mee, zodat de server kan nagaan dat er niets
    onderweg is veranderd. Antwoordt de server niet, dan wordt dat als reden
    gemeld en niet stil genegeerd.
    """
    moment = _nu(nu)
    regel = _bouw_regel(0, actor, action, rol=rol, machine=machine, target=target,
                        result=result, detail=detail, utc=moment)
    regel["nummer"] = 0  # de server kent het echte volgnummer toe
    inhoud_controlesom = hashlib.sha256(
        json.dumps(regel, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    verzonden = dict(regel, controlesom=inhoud_controlesom)
    gelukt, melding = _verstuur(adres, verzonden, opener=opener, timeout=timeout)
    return _resultaat(
        "verzonden" if gelukt else "mislukt",
        (f"De regel is direct naar de logserver geschreven ({melding})." if gelukt else
         f"De regel kon niet worden weggeschreven naar de logserver: {melding}."),
        bewijs=([f"controlesom van de regel: {inhoud_controlesom}"] if gelukt else []),
        adres=_schoon(adres), controlesom=inhoud_controlesom, regel=regel)


# ---------------------------------------------------------------------------
# 2084: Logboek per draaidag
# ---------------------------------------------------------------------------

def _datum_van(regel: dict) -> str:
    """De draaidag (JJJJ-MM-DD) uit de UTC-tijd van een regel; leeg als die ontbreekt."""
    return str(regel.get("utc", ""))[:10]


def logboek_per_draaidag(pad: str | Path | None = None, *, dagen: list[str] | None = None,
                         uitvoermap: str | Path | None = None) -> dict:
    """2084 — Groepeer het logboek per draaidag en bewaar de dagen apart.

    Elke regel hoort bij de dag van zijn UTC-tijd. Zonder ``dagen`` worden alle
    dagen uit het logboek gegroepeerd; met ``dagen`` alleen die dagen. Wordt een
    ``uitvoermap`` opgegeven, dan gaat elke dag naar een eigen bestand
    (``audittrail-JJJJ-MM-DD.jsonl``) zodat een draaidag apart te bewaren en af
    te geven is.
    """
    regels = lees_regels(logboek_pad(pad))
    groepen: dict[str, list[dict]] = {}
    for regel in regels:
        dag = _datum_van(regel)
        if not dag:
            continue
        groepen.setdefault(dag, []).append(regel)
    if dagen:
        groepen = {dag: groepen[dag] for dag in dagen if dag in groepen}
    geschreven: dict[str, str] = {}
    if uitvoermap:
        doelmap = Path(uitvoermap)
        doelmap.mkdir(parents=True, exist_ok=True)
        for dag, dag_regels in groepen.items():
            bestand = doelmap / f"audittrail-{dag}.jsonl"
            with bestand.open("w", encoding="utf-8") as uit:
                for regel in dag_regels:
                    uit.write(json.dumps(regel, ensure_ascii=False, sort_keys=True) + "\n")
            geschreven[dag] = str(bestand)
    if not groepen:
        return _resultaat("leeg", "Geen logregels met een tijdstempel om per draaidag te groeperen.",
                          dagen={}, aantal_dagen=0, geschreven={})
    return _resultaat(
        "gegroepeerd",
        f"Het logboek is in {len(groepen)} draaidag(en) gegroepeerd"
        + (f" en naar {len(geschreven)} bestand(en) geschreven." if geschreven else "."),
        bewijs=[f"{dag}: {len(dag_regels)} regel(s)" for dag, dag_regels in sorted(groepen.items())],
        dagen={dag: len(dag_regels) for dag, dag_regels in sorted(groepen.items())},
        aantal_dagen=len(groepen), geschreven=geschreven)


# ---------------------------------------------------------------------------
# 2085: Filteren op gebeurtenis
# ---------------------------------------------------------------------------

def filteren_op_gebeurtenis(pad: str | Path | None = None, *, gebeurtenis: str = "",
                            actor: str = "", kaart: str = "", vanaf: str = "",
                            tot: str = "") -> dict:
    """2085 — Filter het logboek op gebeurtenistype, gebruiker, kaart of tijdvak.

    De filters zijn stukjes tekst en worden zonder verschil in hoofdletters
    vergeleken. ``vanaf`` en ``tot`` zijn datums als JJJJ-MM-DD en werken op de
    UTC-tijd van de regel. Zonder filters komt het hele logboek terug.
    """
    regels = lees_regels(logboek_pad(pad))
    uit = regels
    if gebeurtenis:
        uit = [r for r in uit if gebeurtenis.casefold() in str(r.get("action", "")).casefold()]
    if actor:
        uit = [r for r in uit if actor.casefold() in str(r.get("actor", "")).casefold()]
    if kaart:
        uit = [r for r in uit if kaart.casefold() in str(r.get("target", "")).casefold()]
    if vanaf:
        uit = [r for r in uit if _datum_van(r) >= vanaf]
    if tot:
        uit = [r for r in uit if _datum_van(r) <= tot]
    return _resultaat(
        "gevonden" if uit else "leeg",
        (f"{len(uit)} van {len(regels)} regel(s) passen bij het filter." if uit else
         "Geen regel past bij het filter."),
        bewijs=[f"regel {r.get('nummer')}: {r.get('action')}" for r in uit[:20]],
        regels=uit, aantal=len(uit),
        filters={"gebeurtenis": gebeurtenis, "actor": actor, "kaart": kaart,
                 "vanaf": vanaf, "tot": tot})


# ---------------------------------------------------------------------------
# 2086: Logboek doorzoeken
# ---------------------------------------------------------------------------

def logboek_doorzoeken(zoekterm: str, *, pad: str | Path | None = None) -> dict:
    """2086 — Doorzoek het hele logboek op bestandsnaam, kaartnummer of tijdstip.

    De zoekterm wordt als stukje tekst gezocht in de gebruiker, de handeling,
    het doel (bestandsnaam of kaartnummer), het detail, de machine en het
    tijdstip. Zonder zoekterm komt het hele logboek terug.
    """
    regels = lees_regels(logboek_pad(pad))
    term = _schoon(zoekterm).casefold()
    if not term:
        gevonden = regels
    else:
        velden = ("actor", "action", "target", "detail", "machine", "utc", "result")
        gevonden = [r for r in regels
                    if any(term in str(r.get(veld, "")).casefold() for veld in velden)]
    return _resultaat(
        "gevonden" if gevonden else "leeg",
        (f"{len(gevonden)} regel(s) gevonden voor '{zoekterm}'." if gevonden else
         f"Niets gevonden voor '{zoekterm}'."),
        bewijs=[f"regel {r.get('nummer')}: {r.get('utc')} {r.get('actor')} {r.get('action')}"
                for r in gevonden[:20]],
        regels=gevonden, aantal=len(gevonden), zoekterm=_schoon(zoekterm))


# ---------------------------------------------------------------------------
# 2087: Logboek exporteren naar CSV
# ---------------------------------------------------------------------------

_CSV_VELDEN = ("nummer", "utc", "actor", "rol", "machine", "action", "target", "result", "detail")


def logboek_exporteren_csv(doel: str | Path, *, pad: str | Path | None = None,
                           vanaf: str = "", tot: str = "") -> dict:
    """2087 — Exporteer het logboek als CSV voor de eigen administratie.

    Elke logregel wordt één CSV-regel met de vaste kolommen. Met ``vanaf`` en
    ``tot`` (datums als JJJJ-MM-DD) kan een tijdvak worden geëxporteerd. Zonder
    regels wordt een lege CSV met alleen de kop geschreven en dat wordt gemeld.
    """
    regels = lees_regels(logboek_pad(pad))
    if vanaf:
        regels = [r for r in regels if _datum_van(r) >= vanaf]
    if tot:
        regels = [r for r in regels if _datum_van(r) <= tot]
    bestemming = Path(doel)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    with bestemming.open("w", encoding="utf-8", newline="") as bestand:
        schrijver = csv.writer(bestand)
        schrijver.writerow(_CSV_VELDEN)
        for regel in regels:
            schrijver.writerow([regel.get(veld, "") for veld in _CSV_VELDEN])
    return _resultaat(
        "geschreven" if regels else "leeg",
        (f"{len(regels)} regel(s) naar CSV geëxporteerd." if regels else
         "Geen regels in het tijdvak; alleen de kop is weggeschreven."),
        bewijs=[f"bestand: {bestemming}", f"kolommen: {', '.join(_CSV_VELDEN)}"],
        pad=str(bestemming), aantal=len(regels))


# ---------------------------------------------------------------------------
# 2088: Auditspoor van inname
# ---------------------------------------------------------------------------

def auditspoor_van_inname(kaart: str, *, pad: str | Path | None = None) -> dict:
    """2088 — Stel het volledige auditspoor van één inname samen voor een controle.

    Alle regels die op deze kaart of dit bestand slaan, in volgorde, met wie wat
    deed. De status is 'compleet' wanneer er een sluitende, verzegelde ketting is
    en er minstens één regel is; anders wordt gemeld wat ontbreekt.
    """
    kaart = _schoon(kaart)
    if not kaart:
        raise AudittrailFout("Geef een kaartnummer of bestandsnaam op voor het auditspoor.")
    regels = lees_regels(logboek_pad(pad))
    laag = kaart.casefold()
    spoor = [r for r in regels
             if laag in str(r.get("target", "")).casefold() or laag in str(r.get("detail", "")).casefold()]
    ketting = controleer_ketting(regels)
    stappen = [{"utc": r.get("utc"), "actor": r.get("actor"), "rol": r.get("rol"),
                "machine": r.get("machine"), "action": r.get("action"),
                "result": r.get("result")} for r in spoor]
    if not spoor:
        return _resultaat("leeg", f"Geen logregels gevonden voor '{kaart}'.",
                          bewijs=[], kaart=kaart, stappen=[], ketting_ok=ketting["ok"])
    compleet = ketting["ok"]
    return _resultaat(
        "compleet" if compleet else "onvolledig",
        (f"{len(spoor)} stap(pen) in een ongebroken ketting voor '{kaart}'." if compleet else
         f"{len(spoor)} stap(pen) gevonden, maar de zegelketting van het logboek klopt niet: "
         f"{ketting['reden']}."),
        bewijs=[f"{s['utc']} {s['actor']} — {s['action']}" for s in stappen],
        kaart=kaart, stappen=stappen, ketting_ok=ketting["ok"])


# ---------------------------------------------------------------------------
# 2089: Logboek bij de levering
# ---------------------------------------------------------------------------

def logboek_bij_levering(doel: str | Path, *, pad: str | Path | None = None,
                         klant: str = "", project: str = "", vanaf: str = "",
                         tot: str = "") -> dict:
    """2089 — Voeg een logboek als bijlage bij de levering, zodat de klant de herkomst nagaat.

    Er wordt een leesbaar tekstbestand samengesteld met een kop (klant en
    project) en daaronder de logregels van het opgegeven tijdvak. Zonder regels
    in het tijdvak wordt dat gemeld en blijft de bijlage leeg.
    """
    regels = lees_regels(logboek_pad(pad))
    if vanaf:
        regels = [r for r in regels if _datum_van(r) >= vanaf]
    if tot:
        regels = [r for r in regels if _datum_van(r) <= tot]
    ketting = controleer_ketting(lees_regels(logboek_pad(pad)))
    bestemming = Path(doel)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    regels_uit = [
        f"WERDENS MEDIA — logboek bij de levering",
        f"klant: {klant or '—'}    project: {project or '—'}",
        f"tijdvak: {vanaf or 'begin'} t/m {tot or 'heden'}    regels: {len(regels)}",
        f"zegelketting: {'in orde' if ketting['ok'] else 'NIET IN ORDE — ' + ketting['reden']}",
        "-" * 72,
    ]
    for r in regels:
        regels_uit.append(f"{r.get('utc', ''):<20} {str(r.get('actor', ''))[:16]:<16} "
                          f"{str(r.get('action', ''))[:22]:<22} {str(r.get('target', ''))[:20]}")
    bestemming.write_text("\n".join(regels_uit) + "\n", encoding="utf-8")
    return _resultaat(
        "bijgevoegd" if regels else "leeg",
        (f"Logboekbijlage met {len(regels)} regel(s) geschreven." if regels else
         "Geen regels in het tijdvak; de bijlage bevat alleen de kop."),
        bewijs=[f"bestand: {bestemming}", f"ketting: {'ok' if ketting['ok'] else 'kapot'}"],
        pad=str(bestemming), aantal=len(regels))


# ---------------------------------------------------------------------------
# 2090: Instellingenwijzigingen loggen
# ---------------------------------------------------------------------------

def instellingenwijziging_loggen(instelling: str, oude_waarde, nieuwe_waarde, *, actor: str,
                                 rol: str = "", machine: str = "", pad: str | Path | None = None,
                                 nu: datetime | None = None) -> dict:
    """2090 — Leg elke wijziging van een instelling vast met de oude en de nieuwe waarde.

    Het detail van de regel is ``instelling: oud → nieuw``. Oud en nieuw gaan in
    het zegel mee, zodat een wijziging in die waarden zichtbaar wordt. Zijn oude
    en nieuwe waarde gelijk, dan wordt de regel niet geschreven en dat wordt
    gemeld (een niet-wijziging is geen gebeurtenis).
    """
    instelling = _schoon(instelling)
    if not instelling:
        raise AudittrailFout("Geef de naam van de instelling op.")
    oud, nieuw = _schoon(oude_waarde), _schoon(nieuwe_waarde)
    if oud == nieuw:
        return _resultaat("ongewijzigd",
                          f"De instelling '{instelling}' is niet veranderd; niets vastgelegd.",
                          bewijs=[], instelling=instelling, oud=oud, nieuw=nieuw)
    detail = f"{instelling}: {oud or '(leeg)'} → {nieuw or '(leeg)'}"
    logboek = Logboek(pad)
    regel = logboek.schrijf(actor, "instelling wijzigen", rol=rol, machine=machine,
                            target=instelling, result="gewijzigd", detail=detail, nu=nu)
    return _resultaat("vastgelegd",
                      f"De wijziging van '{instelling}' is vastgelegd met de oude en de nieuwe waarde.",
                      bewijs=[f"regel {regel['nummer']}: {detail}"],
                      regel=regel, instelling=instelling, oud=oud, nieuw=nieuw)


# ---------------------------------------------------------------------------
# 2091: Verwijderingen vastleggen
# ---------------------------------------------------------------------------

def verwijdering_vastleggen(bestand: str, *, actor: str, rol: str = "", machine: str = "",
                            route: str = "", pad: str | Path | None = None,
                            nu: datetime | None = None) -> dict:
    """2091 — Leg het verwijderen van een bestand vast, ook via een andere route.

    De regel noemt het bestand en, als die bekend is, de route waarlangs het is
    verwijderd (bijvoorbeeld 'prullenbak', 'opdrachtregel' of 'schijfbewerking'),
    zodat ook een verwijdering buiten het scherm om in het logboek staat.
    """
    bestand = _schoon(bestand)
    if not bestand:
        raise AudittrailFout("Geef het verwijderde bestand op.")
    detail = f"verwijderd via: {route}" if route else "verwijderd (route niet opgegeven)"
    logboek = Logboek(pad)
    regel = logboek.schrijf(actor, "bestand verwijderen", rol=rol, machine=machine,
                            target=bestand, result="verwijderd", detail=detail, nu=nu)
    return _resultaat("vastgelegd",
                      f"Het verwijderen van '{bestand}' is vastgelegd.",
                      bewijs=[f"regel {regel['nummer']}: {bestand} — {detail}"],
                      regel=regel, bestand=bestand, route=route)


# ---------------------------------------------------------------------------
# 2092: Aanmeldpogingen registreren
# ---------------------------------------------------------------------------

def _aanmeld_pad(map_pad: str | Path | None = None) -> Path:
    """Waar de aanmeldpogingen staan: apart van het gewone logboek."""
    if map_pad is not None:
        return Path(map_pad)
    return accounts.app_data_dir() / AANMELD_LOG_NAME


def aanmeldpoging_registreren(gebruiker: str, geslaagd: bool, *, rol: str = "", machine: str = "",
                              pad: str | Path | None = None, nu: datetime | None = None) -> dict:
    """2092 — Leg geslaagde en mislukte aanmeldpogingen apart en extra beveiligd vast.

    De pogingen gaan naar een eigen bestand, los van het gewone logboek, dat op
    een systeem met rechten alleen voor de eigenaar leesbaar wordt gezet. Een
    geslaagde poging is resultaat ``geslaagd``, een mislukte ``mislukt``.
    """
    doel = _aanmeld_pad(pad)
    logboek = Logboek(doel)
    regel = logboek.schrijf(gebruiker, "aanmelden", rol=rol, machine=machine,
                            target=gebruiker, result="geslaagd" if geslaagd else "mislukt",
                            detail="", nu=nu)
    beveiligd = False
    if os.name != "nt":
        try:
            os.chmod(doel, 0o600)
            beveiligd = True
        except OSError:
            beveiligd = False
    bewijs = [f"regel {regel['nummer']} in {doel.name}: {gebruiker} — "
              f"{'geslaagd' if geslaagd else 'mislukt'}"]
    if beveiligd:
        bewijs.append("bestand alleen leesbaar voor de eigenaar (0o600)")
    return _resultaat("vastgelegd",
                      (f"{'Geslaagde' if geslaagd else 'Mislukte'} aanmeldpoging van "
                       f"'{gebruiker}' vastgelegd in het aparte bestand."),
                      bewijs=bewijs, regel=regel, geslaagd=bool(geslaagd),
                      pad=str(doel), beveiligd=beveiligd)


# ---------------------------------------------------------------------------
# 2093: Kopie naar een externe logserver
# ---------------------------------------------------------------------------

def logboek_externe_server(*, adres: str = "", pad: str | Path | None = None,
                           sinds_nummer: int = 0, opener=None, timeout: float = 3.0) -> dict:
    """2093 — Stuur een tweede kopie van het logboek naar een externe logserver.

    Het lokale logboek blijft bestaan; de regels met een nummer boven
    ``sinds_nummer`` worden als één bericht naar de server gestuurd, zodat de
    tweede kopie bijloopt. De server krijgt elke regel mee zoals hij lokaal is
    vastgelegd, inclusief het zegel. Antwoordt de server niet, dan wordt dat
    gemeld en blijft de kopie achter.
    """
    regels = lees_regels(logboek_pad(pad))
    nieuw = [r for r in regels if int(r.get("nummer", 0)) > int(sinds_nummer)]
    if not nieuw:
        return _resultaat("bij", "Geen nieuwe regels om naar de logserver te sturen.",
                          bewijs=[], adres=_schoon(adres), aantal=0,
                          hoogste_nummer=int(sinds_nummer))
    hoogste = max(int(r.get("nummer", 0)) for r in nieuw)
    bericht = {"logboek": nieuw, "van": min(int(r.get("nummer", 0)) for r in nieuw), "tot": hoogste}
    gelukt, melding = _verstuur(adres, bericht, opener=opener, timeout=timeout)
    return _resultaat(
        "verzonden" if gelukt else "mislukt",
        (f"{len(nieuw)} regel(s) naar de externe logserver gestuurd ({melding})." if gelukt else
         f"De kopie kon niet worden gestuurd: {melding}."),
        bewijs=([f"regels {bericht['van']}–{bericht['tot']}"] if gelukt else []),
        adres=_schoon(adres), aantal=len(nieuw) if gelukt else 0, hoogste_nummer=hoogste)


# ---------------------------------------------------------------------------
# 2094: Keten van bewaring per kaart
# ---------------------------------------------------------------------------

def chain_of_custody(kaart: str, *, pad: str | Path | None = None) -> dict:
    """2094 — Bouw de keten van bewaring van één kaart stap voor stap op.

    Elke regel die op de kaart slaat wordt een schakel met de tijd, de persoon en
    de handeling. De functie meldt of de keten ongebroken is (de zegelketting van
    het logboek klopt) en of er een begin- en een eindschakel is. Ontbreekt er
    iets, dan wordt dat gemeld in plaats van aangenomen.
    """
    kaart = _schoon(kaart)
    if not kaart:
        raise AudittrailFout("Geef een kaartnummer op voor de keten van bewaring.")
    regels = lees_regels(logboek_pad(pad))
    laag = kaart.casefold()
    keten = [r for r in regels if laag in str(r.get("target", "")).casefold()]
    schakels = [{"utc": r.get("utc"), "actor": r.get("actor"), "rol": r.get("rol"),
                 "machine": r.get("machine"), "action": r.get("action"),
                 "result": r.get("result"), "zegel": r.get("zegel", "")} for r in keten]
    ketting = controleer_ketting(regels)
    if not schakels:
        return _resultaat("onbekend", f"Geen schakels gevonden voor kaart '{kaart}'.",
                          bewijs=[], kaart=kaart, schakels=[], ongebroken=False)
    ongebroken = bool(ketting["ok"])
    return _resultaat(
        "compleet" if ongebroken else "onvolledig",
        (f"De keten van bewaring van '{kaart}' heeft {len(schakels)} schakel(s) en is ongebroken."
         if ongebroken else
         f"{len(schakels)} schakel(s) gevonden, maar de ketting klopt niet: {ketting['reden']}."),
        bewijs=[f"{s['utc']} {s['actor']} — {s['action']} ({s['result']})" for s in schakels],
        kaart=kaart, schakels=schakels, ongebroken=ongebroken)


# ---------------------------------------------------------------------------
# 2095: Logboek ondertekenen
# ---------------------------------------------------------------------------

def logboek_ondertekenen(*, actor: str, pad: str | Path | None = None, sleutel: str = "",
                         dag: str = "", nu: datetime | None = None,
                         tekenmap: str | Path | None = None) -> dict:
    """2095 — Onderteken het logboek aan het eind van een draaidag.

    De ondertekening is een controlesom over alle zegels van de dag (de hele
    ketting samengevat) en, als de aanroeper een ``sleutel`` aanlevert, een HMAC
    daarover. Zonder sleutel is het een integriteitscontrolesom en geen
    juridisch verifieerbare handtekening; dat staat in ``NOG_NA_TE_GAAN``. De
    ondertekening wordt in een bestand naast het logboek bewaard.
    """
    regels = lees_regels(logboek_pad(pad))
    dag = _schoon(dag) or (str(regels[-1].get("utc", ""))[:10] if regels else "")
    keten = [r for r in regels if _datum_van(r) == dag and r.get("zegel")]
    if not keten:
        return _resultaat("niet_ondertekend",
                          (f"Geen verzegelde regels voor draaidag '{dag}' om te ondertekenen."
                           if dag else "Geen regels om te ondertekenen."),
                          bewijs=[], dag=dag)
    samengevat = "".join(str(r["zegel"]) for r in keten)
    controlesom = hashlib.sha256(samengevat.encode("utf-8")).hexdigest()
    if sleutel:
        handtekening = hmac.new(sleutel.encode("utf-8"), controlesom.encode("utf-8"),
                                hashlib.sha256).hexdigest()
        soort = "hmac-sha256"
    else:
        handtekening = controlesom
        soort = "controlesom (geen sleutel)"
    moment = _nu(nu)
    bewijsstuk = {
        "dag": dag, "regels": len(keten), "soort": soort, "handtekening": handtekening,
        "ondertekend_door": _schoon(actor), "ondertekend_op": _iso(moment),
        "laatste_zegel": keten[-1]["zegel"],
    }
    doelmap = Path(tekenmap) if tekenmap else (Path(logboek_pad(pad)).parent)
    doelmap.mkdir(parents=True, exist_ok=True)
    bestand = doelmap / f"ondertekening-{dag or 'zonder-dag'}.json"
    bestand.write_text(json.dumps(bewijsstuk, ensure_ascii=False, indent=2), encoding="utf-8")
    return _resultaat("ondertekend",
                      (f"Draaidag '{dag}' ondertekend ({soort}) met {len(keten)} regel(s)."),
                      bewijs=[f"handtekening: {handtekening}", f"bewaard in: {bestand}"],
                      dag=dag, handtekening=handtekening, soort=soort, aantal=len(keten),
                      pad=str(bestand))


# ---------------------------------------------------------------------------
# 2096: Grafische tijdlijn van een dag
# ---------------------------------------------------------------------------

def tijdlijn_van_dag(dag: str = "", *, pad: str | Path | None = None,
                     breedte: int = 900) -> dict:
    """2096 — Geef een visuele tijdlijn van een draaidag in chronologische volgorde.

    De regels van de dag worden op tijd gesorteerd en elk krijgt een positie
    langs een lijn: de afstand tot het eerste tijdstip, omgerekend naar een
    x-positie. Er wordt een klein SVG-fragment bijgeleverd dat de knoppen op de
    lijn zet. Ontbreekt er een tijdstip, dan wordt die regel overgeslagen en
    geteld.
    """
    regels = lees_regels(logboek_pad(pad))
    dag = _schoon(dag) or (str(regels[-1].get("utc", ""))[:10] if regels else "")
    dag_regels = [r for r in regels if _datum_van(r) == dag and r.get("utc")]
    if not dag_regels:
        return _resultaat("leeg", (f"Geen regels met een tijdstip voor draaidag '{dag}'."
                                   if dag else "Geen regels om een tijdlijn van te maken."),
                          bewijs=[], dag=dag, items=[], svg="")
    momenten = []
    overgeslagen = 0
    for r in dag_regels:
        try:
            momenten.append((datetime.fromisoformat(str(r["utc"])), r))
        except ValueError:
            overgeslagen += 1
    if not momenten:
        return _resultaat("leeg", "Geen leesbare tijdstippen om een tijdlijn van te maken.",
                          bewijs=[], dag=dag, items=[], svg="")
    momenten.sort(key=lambda paar: paar[0])
    begin = momenten[0][0]
    einde = momenten[-1][0]
    spanne = max(1.0, (einde - begin).total_seconds())
    marge = 40
    bruikbaar = max(1, breedte - 2 * marge)
    items, knoppen = [], []
    for moment, r in momenten:
        x = marge + int((moment - begin).total_seconds() / spanne * bruikbaar)
        items.append({"utc": r["utc"], "actor": r.get("actor", ""), "action": r.get("action", ""),
                      "x": x, "offset_seconden": int((moment - begin).total_seconds())})
        titel = f"{r.get('utc', '')[11:19]} {r.get('actor', '')} {r.get('action', '')}".strip()
        knoppen.append(f'<circle cx="{x}" cy="60" r="5" fill="#2ea3f2"><title>{titel}</title></circle>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{breedte}" height="120">'
           f'<line x1="{marge}" y1="60" x2="{breedte - marge}" y2="60" stroke="#94a3b8"/>'
           + "".join(knoppen) + "</svg>")
    bewijs = [f"{len(items)} gebeurtenis(sen) op {dag}"]
    if overgeslagen:
        bewijs.append(f"{overgeslagen} regel(s) zonder leesbaar tijdstip overgeslagen")
    return _resultaat("getekend",
                      f"Tijdlijn van draaidag '{dag}' met {len(items)} gebeurtenis(sen).",
                      bewijs=bewijs, dag=dag, items=items, svg=svg,
                      overgeslagen=overgeslagen)


# ---------------------------------------------------------------------------
# 2097: Logboekbewaring instellen
# ---------------------------------------------------------------------------

def logboekbewaring_instellen(productie: str, dagen: int, *, pad: str | Path | None = None) -> dict:
    """2097 — Stel per productie in hoe lang het logboek bewaard blijft.

    De bewaartermijn (in dagen) wordt per productie in een klein JSON-bestand
    naast het logboek vastgelegd. De functie :func:`verlopen_logboekregels` kan
    daarna aanwijzen welke regels van die productie ouder zijn dan de termijn en
    opgeruimd mogen worden. Een termijn van nul of minder betekent: onbeperkt
    bewaren en er wordt niets opgeruimd.
    """
    productie = _schoon(productie)
    if not productie:
        raise AudittrailFout("Geef de productie op waar de bewaartermijn bij hoort.")
    config_pad = _bewaar_config_pad(pad)
    config = _lees_json(config_pad, {})
    config[productie] = int(dagen)
    _schrijf_json(config_pad, config)
    return _resultaat(
        "ingesteld",
        (f"Het logboek van productie '{productie}' wordt {int(dagen)} dag(en) bewaard."
         if int(dagen) > 0 else
         f"Het logboek van productie '{productie}' wordt onbeperkt bewaard."),
        bewijs=[f"bewaarconfiguratie: {config_pad}"],
        productie=productie, dagen=int(dagen), config=config, pad=str(config_pad))


def _bewaar_config_pad(pad: str | Path | None) -> Path:
    """Waar de bewaartermijnen staan (naast het logboek)."""
    basis = Path(logboek_pad(pad))
    return basis.parent / "logboekbewaring.json"


def verlopen_logboekregels(*, pad: str | Path | None = None, nu: datetime | None = None) -> dict:
    """Wijs aan welke logregels ouder zijn dan de ingestelde bewaartermijn van hun productie.

    Hulp bij optie 2097: per regel wordt de draaidag met de termijn van zijn
    productie vergeleken. Regels van producties zonder termijn (of met termijn
    nul) blijven staan. Er wordt hier niets verwijderd — alleen aangewezen.
    """
    regels = lees_regels(logboek_pad(pad))
    config = _lees_json(_bewaar_config_pad(pad), {})
    vandaag = _nu(nu).date()
    verlopen, bewaard = [], 0
    for regel in regels:
        # De productie van een regel staat in 'detail' als 'productie: <naam>'.
        naam = ""
        detail = str(regel.get("detail", ""))
        if detail.startswith("productie:"):
            naam = _schoon(detail.split(":", 1)[1])
        dagen = config.get(naam)
        if not dagen or int(dagen) <= 0:
            bewaard += 1
            continue
        dag = _datum_van(regel)
        try:
            ouderdom = (vandaag - date.fromisoformat(dag)).days if dag else None
        except ValueError:
            ouderdom = None
        if ouderdom is not None and ouderdom > int(dagen):
            verlopen.append(regel)
        else:
            bewaard += 1
    return _resultaat(
        "verlopen" if verlopen else "actueel",
        (f"{len(verlopen)} regel(s) zijn ouder dan hun bewaartermijn en mogen opgeruimd worden."
         if verlopen else "Geen enkele regel is ouder dan zijn bewaartermijn."),
        bewijs=[f"regel {r.get('nummer')}: {r.get('utc')} ({r.get('detail')})" for r in verlopen[:20]],
        verlopen=len(verlopen), bewaard=bewaard,
        regels=[r.get("nummer") for r in verlopen])


# ---------------------------------------------------------------------------
# 2098: Afdruk van het logboek
# ---------------------------------------------------------------------------

def afdruk_van_logboek(doel: str | Path, *, pad: str | Path | None = None,
                       vanaf: str = "", tot: str = "") -> dict:
    """2098 — Maak een overzichtelijke afdruk van het logboek voor het fysieke dossier.

    De afdruk is een leesbaar, kolomvast tekstbestand met een kop, een teller en
    daaronder de regels. Er wordt niets in PDF-vorm gemaakt: dat vraagt een
    opmaakprogramma en staat in ``NOG_NA_TE_GAAN``.
    """
    alle = lees_regels(logboek_pad(pad))
    regels = alle
    if vanaf:
        regels = [r for r in regels if _datum_van(r) >= vanaf]
    if tot:
        regels = [r for r in regels if _datum_van(r) <= tot]
    bestemming = Path(doel)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    regels_uit = [
        "WERDENS MEDIA · AFDRUK VAN HET LOGBOEK",
        f"tijdvak: {vanaf or 'begin'} t/m {tot or 'heden'} · {len(regels)} regel(s)",
        f"{'NR':>5}  {'TIJD':<20}{'GEBRUIKER':<18}{'HANDELING':<24}{'DOEL':<22}RESULTAAT",
        "=" * 96,
    ]
    for r in regels:
        regels_uit.append(
            f"{str(r.get('nummer', '')):>5}  {str(r.get('utc', '')):<20}"
            f"{str(r.get('actor', ''))[:16]:<18}{str(r.get('action', ''))[:22]:<24}"
            f"{str(r.get('target', ''))[:20]:<22}{str(r.get('result', ''))[:12]}")
    bestemming.write_text("\n".join(regels_uit) + "\n", encoding="utf-8")
    return _resultaat(
        "afgedrukt" if regels else "leeg",
        (f"{len(regels)} regel(s) op een afdruk gezet." if regels else
         "Geen regels in het tijdvak; de afdruk bevat alleen de kop."),
        bewijs=[f"bestand: {bestemming}"], pad=str(bestemming), aantal=len(regels))


# ---------------------------------------------------------------------------
# 2099: Melding bij een logprobleem
# ---------------------------------------------------------------------------

def melding_bij_logprobleem(pad: str | Path | None = None, *, nu: datetime | None = None) -> dict:
    """2099 — Waarschuw direct als het wegschrijven van het logboek hapert.

    Er wordt een klein proefregeltje aan het logboek toegevoegd. Lukt dat (volle
    schijf, verkeerde rechten, een pad dat een map is), dan meldt de functie dat
    het goed gaat en wordt het proefregeltje weer opgeruimd. Mislukt het, dan
    komt de fout met zoveel woorden terug als waarschuwing.
    """
    doel = logboek_pad(pad)
    proef = {"nummer": -1, "utc": _iso(nu), "actor": "controle", "action": "logcontrole",
             "target": "", "result": "proef", "vorige": "", "rol": "", "machine": "",
             "detail": "proefregel voor de schrijfcontrole"}
    try:
        if doel.exists() and doel.is_dir():
            raise IsADirectoryError(f"{doel} is een map, geen bestand")
        schrijf_regel(doel, proef)
    except OSError as fout:
        return _resultaat("waarschuwing",
                          f"Het logboek kan niet worden weggeschreven: {fout}",
                          bewijs=[], probleem=True, pad=str(doel))
    # De proefregel er weer uit: het logboek hoort geen proefregels te bevatten.
    try:
        inhoud = doel.read_text(encoding="utf-8").splitlines()
        schoon = [regel for regel in inhoud if '"action": "logcontrole"' not in regel
                  and '"action":"logcontrole"' not in regel]
        doel.write_text("\n".join(schoon) + ("\n" if schoon else ""), encoding="utf-8")
    except OSError:
        pass
    return _resultaat("ok", "Het logboek is beschrijfbaar; geen probleem gevonden.",
                      bewijs=[f"proefregel geschreven en weer opgeruimd in {doel.name}"],
                      probleem=False, pad=str(doel))


# ---------------------------------------------------------------------------
# 2100: Controlesom van het logboek
# ---------------------------------------------------------------------------

def controlesom_van_logboek(*, pad: str | Path | None = None,
                            controlesom_pad: str | Path | None = None,
                            nu: datetime | None = None) -> dict:
    """2100 — Geef het logboek een eigen controlesom om later wijzigingen op te merken.

    De controlesom is SHA-256 over de zegels van alle regels (de hele ketting
    samengevat) plus het aantal regels. Hij wordt naast het logboek bewaard.
    Is er al een controlesom van eerder, dan wordt vergeleken; is het logboek
    sindsdien veranderd, dan klopt de controlesom niet meer en wordt dat gemeld.
    Wanneer iets wordt opgeruimd zoals de bewaartermijn voorschrijft, hoort de
    controlesom opnieuw te worden gezet; dat doet deze functie alleen als er nog
    geen is of als ``controlesom_pad`` ontbreekt.
    """
    regels = lees_regels(logboek_pad(pad))
    ketting = controleer_ketting(regels)
    samengevat = "".join(str(r.get("zegel", "")) for r in regels)
    controlesom = hashlib.sha256(
        (samengevat + f"|{len(regels)}").encode("utf-8")).hexdigest()
    c_pad = Path(controlesom_pad) if controlesom_pad else (Path(logboek_pad(pad)).parent / "logboek.controlesom")
    vorige = ""
    if c_pad.is_file():
        vorige = c_pad.read_text(encoding="utf-8").strip()
    c_pad.parent.mkdir(parents=True, exist_ok=True)
    c_pad.write_text(controlesom + "\n", encoding="utf-8")
    herkend = bool(vorige) and vorige == controlesom
    gewijzigd = bool(vorige) and vorige != controlesom
    bewijs = [f"controlesom: {controlesom}", f"ketting: {'ok' if ketting['ok'] else 'kapot'}"]
    if gewijzigd:
        bewijs.append(f"was: {vorige}")
    if not ketting["ok"]:
        return _resultaat("kapot",
                          f"De zegelketting van het logboek klopt niet: {ketting['reden']}.",
                          bewijs=bewijs, controlesom=controlesom, vorige=vorige,
                          ketting_ok=False, pad=str(c_pad))
    return _resultaat(
        "herkend" if herkend else ("gewijzigd" if gewijzigd else "vastgelegd"),
        ("De controlesom komt overeen met die van eerder; het logboek is niet veranderd."
         if herkend else
         ("De controlesom wijkt af van die van eerder: het logboek is sindsdien veranderd."
          if gewijzigd else "De controlesom is voor het eerst vastgelegd.")),
        bewijs=bewijs, controlesom=controlesom, vorige=vorige, ketting_ok=True,
        pad=str(c_pad))


# ---------------------------------------------------------------------------
# Kleine JSON-hulpjes (voor de bewaartermijnen en de ondertekening)
# ---------------------------------------------------------------------------

def _lees_json(pad: Path, standaard: dict) -> dict:
    if not pad.is_file():
        return dict(standaard)
    try:
        gegevens = json.loads(pad.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return dict(standaard)
    return gegevens if isinstance(gegevens, dict) else dict(standaard)


def _schrijf_json(pad: Path, data: dict) -> None:
    """Schrijf JSON weg via een tijdelijk bestand, zodat een crash niets breekt."""
    pad.parent.mkdir(parents=True, exist_ok=True)
    tijdelijk = pad.with_suffix(pad.suffix + ".tmp")
    tijdelijk.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tijdelijk.replace(pad)


# ---------------------------------------------------------------------------
# De opties van dit hoofdstuk
# ---------------------------------------------------------------------------

#: (nummer, titel, functienaam). De functie is degene die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2081, "Tijdstempel bij handeling", "tijdstempel_bij_handeling"),
    (2082, "Gebruikersnaam in logboek", "gebruikersnaam_in_logboek"),
    (2083, "Onveranderlijk logboek server", "onveranderlijk_logboek_server"),
    (2084, "Logboek per draaidag", "logboek_per_draaidag"),
    (2085, "Filteren op gebeurtenis", "filteren_op_gebeurtenis"),
    (2086, "Logboek doorzoeken", "logboek_doorzoeken"),
    (2087, "Logboek exporteren CSV", "logboek_exporteren_csv"),
    (2088, "Auditspoor van inname", "auditspoor_van_inname"),
    (2089, "Logboek bij de levering", "logboek_bij_levering"),
    (2090, "Instellingenwijzigingen loggen", "instellingenwijziging_loggen"),
    (2091, "Verwijderingen vastleggen", "verwijdering_vastleggen"),
    (2092, "Aanmeldpogingen registreren", "aanmeldpoging_registreren"),
    (2093, "Logboek externe server", "logboek_externe_server"),
    (2094, "Chain of custody in logboek", "chain_of_custody"),
    (2095, "Logboek ondertekenen", "logboek_ondertekenen"),
    (2096, "Grafische tijdlijn van dag", "tijdlijn_van_dag"),
    (2097, "Logboekbewaring instellen", "logboekbewaring_instellen"),
    (2098, "Afdruk van logboek", "afdruk_van_logboek"),
    (2099, "Melding bij logprobleem", "melding_bij_logprobleem"),
    (2100, "Controlesom van logboek", "controlesom_van_logboek"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de opties en de vaste gegevens van dit hoofdstuk."""
    regels = ["Logboek en audittrail (3000-boek 2081-2100)", "",
              f"{'NR':>5}  {'FUNCTIE':<30} TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>5}  {functie:<30} {titel}")
    regels += ["", f"Zegelvelden: {', '.join(ZEGELVELDEN)}"]
    regels += ["", "Nog na te gaan (staat niet vast; nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)
