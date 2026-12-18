"""Status van de flightcase: wat de innamesoftware op dit moment doet.

De koffer is een pc in een flightcase met kaartlezers en SSD's eraan, en die verhuist met de
productie mee. Juist dan wil je op afstand kunnen zien of hij nog werkt, wat hij aan het doen is en
of er iets misgaat. Deze module bouwt die status op, schrijft hem weg als klein JSON-bestand, leest
hem terug en kan hem publiceren naar een map die de koffer ook buiten het eigen netwerk bereikt —
bijvoorbeeld de map die naar de cloud synchroniseert.

Twee dingen zijn hier belangrijk en staan daarom in de vorm van de gegevens:

* **De leeftijd hoort bij de status.** Een status zonder tijdstip is een gok. Daarom geeft
  :func:`lees_status` altijd terug hoe oud het bericht is en of dat te oud is (:data:`VEROUDERD_NA_SECONDEN`),
  ook als de inhoud verder klopt.
* **Ontbreken is een uitkomst, geen fout.** Is er geen statusbestand of antwoordt de koffer niet,
  dan zegt de functie dat met een reden in plaats van met lege velden die op "alles in orde" lijken.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

#: De indeling van het statusbestand. Ophogen zodra er velden veranderen, zodat een ouder
#: dashboard niet stilzwijgend verkeerde dingen leest.
STATUSVERSIE = 1

#: Zonder bericht binnen deze tijd heet de status verouderd. Vijf minuten is ruimer dan de
#: hartslag (elke twintig seconden), zodat één gemiste ronde nog geen alarm is.
VEROUDERD_NA_SECONDEN = 300

#: Zo vaak schrijft de hartslag een nieuwe status weg.
HARTSLAG_SECONDEN = 20

#: De poort waarop de statusdienst van een koffer standaard staat. Eén bron voor zowel de dienst als
#: de adressen die het dashboard opvraagt.
STANDAARD_POORT = 8080


def _nu(nu: datetime | None = None) -> datetime:
    return nu or datetime.now(timezone.utc)


def _iso(moment: datetime | None = None) -> str:
    return _nu(moment).astimezone(timezone.utc).replace(microsecond=0).isoformat()


def _veilige_naam(tekst: str) -> str:
    """Een machinenaam die als bestandsnaam veilig is (geen pad, geen vreemde tekens).

    Reeksen vreemde tekens worden één streepje: ``Koffer 01 (set)`` wordt ``Koffer-01-set`` en niet
    ``Koffer-01--set``, zodat de bestandsnaam leesbaar blijft.
    """
    schoon = re.sub(r"[^0-9A-Za-z._-]+", "-", str(tekst).strip())
    return schoon.strip("-.") or "koffer"


def statushaam(machine: str) -> str:
    """De bestandsnaam van de status van deze machine, bijvoorbeeld ``kofferstatus-dit-01.json``."""
    return f"kofferstatus-{_veilige_naam(machine)}.json"


def bouw_status(*, machine: str, versie: str = "", nu: datetime | None = None,
                activiteit: str = "rust", kaart: str = "", productie: str = "",
                voortgang: dict | None = None, lezers=(), schijven=(), waarschuwingen=(),
                laatste_controle: dict | None = None, uploads: dict | None = None,
                temperatuur: float | None = None, gestart: datetime | None = None,
                locatie: dict | None = None) -> dict:
    """Bouw één statusbericht: wie, waar, wat doet hij, en wat valt op.

    ``voortgang`` is dezelfde stand die de inname doorgeeft (``files_done``, ``files_total``,
    ``percent``, ``bytes_done``, ``bytes_total``, ``mbps``). Alleen de velden die er echt zijn
    komen in het bericht; een ontbrekend veld wordt niet met een nul opgevuld, want een nul leest
    als "klaar" en dat is iets anders dan "onbekend".

    ``locatie`` is waar deze koffer staat (naam, adres en eventueel coördinaten). Elke koffer meldt
    zijn eigen plaats: alleen wie naast de koffer staat weet waar hij is, en de studio kan er dan de
    afstand en de richting bij uitrekenen. Is er geen locatie ingesteld, dan komt het veld niet in
    het bericht — een leeg vak leest als "hier" en dat weten we niet.
    """
    moment = _nu(nu)
    bericht: dict = {
        "statusversie": STATUSVERSIE,
        "machine": str(machine),
        "versie": str(versie),
        "tijd": _iso(moment),
        "activiteit": str(activiteit),
    }
    if locatie:
        schoon = {sleutel: waarde for sleutel, waarde in dict(locatie).items() if waarde not in ("", None)}
        if schoon:
            bericht["locatie"] = schoon
    if kaart:
        bericht["kaart"] = str(kaart)
    if productie:
        bericht["productie"] = str(productie)
    if gestart is not None:
        seconden = max(0.0, (moment - _nu(gestart)).total_seconds())
        bericht["bezig_seconden"] = round(seconden, 1)
    if voortgang:
        bekend = {sleutel: voortgang[sleutel] for sleutel in
                  ("files_done", "files_total", "percent", "bytes_done", "bytes_total", "mbps")
                  if sleutel in voortgang}
        if bekend:
            bericht["voortgang"] = bekend
    if lezers:
        bericht["lezers"] = [dict(lezer) if isinstance(lezer, dict) else {"naam": str(lezer)}
                             for lezer in lezers]
    if schijven:
        bericht["schijven"] = [dict(schijf) for schijf in schijven]
    if waarschuwingen:
        bericht["waarschuwingen"] = [str(w) for w in waarschuwingen]
    if laatste_controle:
        bericht["laatste_controle"] = dict(laatste_controle)
    if uploads:
        bericht["uploads"] = dict(uploads)
    if temperatuur is not None:
        bericht["temperatuur"] = round(float(temperatuur), 1)
    return bericht


def schrijf_status(pad: str | Path, status: dict) -> dict:
    """Schrijf de status weg zodat hij nooit half op schijf staat.

    Eerst naar een tijdelijk bestand in dezelfde map, dan omzetten. Een lezer ziet daardoor altijd
    een compleet bestand en nooit een half weggeschreven bericht. De naam van het tijdelijke bestand
    is per schrijver uniek (proces en draad), want twee schrijvers die hetzelfde tijdelijke bestand
    gebruiken kunnen elkaars werk overschrijven of een half bestand achterlaten; dat is precies
    gebeurd toen de hartslag en een handmatige tik naast elkaar liepen.
    """
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    tekst = json.dumps(status, ensure_ascii=False, indent=2, sort_keys=True)
    tijdelijk = pad.with_name(f"{pad.name}.{os.getpid()}.{threading.get_ident()}.deel")
    try:
        with open(tijdelijk, "w", encoding="utf-8") as bestand:
            bestand.write(tekst)
            bestand.flush()
            os.fsync(bestand.fileno())
        os.replace(tijdelijk, pad)
    finally:
        if tijdelijk.exists():  # alleen bij een fout blijft het tijdelijke bestand staan
            try:
                tijdelijk.unlink()
            except OSError:
                pass
    return {"pad": str(pad), "bytes": len(tekst.encode("utf-8")), "moment": _iso()}


def lees_status(pad: str | Path, *, nu: datetime | None = None) -> dict:
    """Lees een statusbestand en zeg eerlijk hoe oud het is.

    Geeft altijd ``gevonden`` terug. Ontbreekt het bestand of is het onleesbaar, dan staat de reden
    erbij en zijn de overige velden leeg; er wordt niets aangenomen.
    """
    pad = Path(pad)
    if not pad.is_file():
        return {"gevonden": False, "status": None, "leeftijd_seconden": None, "verouderd": True,
                "bron": "bestand", "pad": str(pad), "reden": "geen statusbestand gevonden"}
    try:
        status = json.loads(pad.read_text(encoding="utf-8"))
    except (OSError, ValueError) as fout:
        return {"gevonden": False, "status": None, "leeftijd_seconden": None, "verouderd": True,
                "bron": "bestand", "pad": str(pad), "reden": f"statusbestand onleesbaar: {fout}"}
    if not isinstance(status, dict):
        return {"gevonden": False, "status": None, "leeftijd_seconden": None, "verouderd": True,
                "bron": "bestand", "pad": str(pad), "reden": "statusbestand bevat geen bericht"}
    return _met_leeftijd(status, bron="bestand", pad=str(pad), nu=nu)


def _met_leeftijd(status: dict, *, bron: str, pad: str = "", nu: datetime | None = None) -> dict:
    """Zet de leeftijd van een bericht erbij: het hart van elke uitspraak over versheid."""
    leeftijd: float | None = None
    tijd = status.get("tijd")
    if isinstance(tijd, str) and tijd:
        try:
            moment = datetime.fromisoformat(tijd.replace("Z", "+00:00"))
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
            leeftijd = round((_nu(nu) - moment).total_seconds(), 1)
        except ValueError:
            leeftijd = None
    verouderd = leeftijd is None or leeftijd > VEROUDERD_NA_SECONDEN
    reden = ""
    if leeftijd is None:
        reden = "het bericht heeft geen leesbaar tijdstip"
    elif verouderd:
        reden = f"het laatste bericht is {_duur(leeftijd)} oud"
    return {"gevonden": True, "status": status, "leeftijd_seconden": leeftijd, "verouderd": verouderd,
            "bron": bron, "pad": pad, "reden": reden}


def _duur(seconden: float) -> str:
    """Een leesbare tijdsduur: 40 seconden, 12 minuten, 3 uur of 2 dagen."""
    seconden = max(0.0, float(seconden))
    if seconden < 90:
        return f"{int(round(seconden))} seconden"
    minuten = seconden / 60
    if minuten < 90:
        return f"{int(round(minuten))} minuten"
    uren = minuten / 60
    if uren < 36:
        return f"{int(round(uren))} uur"
    return f"{int(round(uren / 24))} dagen"


def duur_tekst(seconden: float) -> str:
    """Een leesbare tijdsduur; ook bruikbaar buiten dit bestand (het meldpunt, het dashboard)."""
    return _duur(seconden)


def nu_iso() -> str:
    """Het tijdstip van nu als leesbare tekst; ook bruikbaar buiten dit bestand."""
    return _iso()


def statusregel(gelezen: dict) -> str:
    """Eén regel voor het dashboard: wat de koffer doet en hoe vers dat bericht is."""
    if not gelezen.get("gevonden") or not gelezen.get("status"):
        return f"Geen bericht: {gelezen.get('reden') or 'onbekend'}"
    status = gelezen["status"]
    machine = status.get("machine") or "koffer"
    activiteit = str(status.get("activiteit") or "rust")
    stukken = [f"{machine}: {activiteit}"]
    voortgang = status.get("voortgang") or {}
    if voortgang.get("percent") is not None:
        stukken.append(f"{voortgang['percent']}%")
    elif voortgang.get("files_done") is not None and voortgang.get("files_total"):
        stukken.append(f"{voortgang['files_done']}/{voortgang['files_total']}")
    if status.get("kaart"):
        stukken.append(str(status["kaart"]))
    if status.get("productie"):
        stukken.append(str(status["productie"]))
    leeftijd = gelezen.get("leeftijd_seconden")
    if leeftijd is None:
        stukken.append("tijdstip onbekend")
    elif gelezen.get("verouderd"):
        stukken.append(f"laatste bericht {_duur(leeftijd)} oud")
    else:
        stukken.append(f"{int(round(leeftijd))} s geleden")
    if status.get("waarschuwingen"):
        stukken.append(f"{len(status['waarschuwingen'])} waarschuwing(en)")
    return " · ".join(stukken)


def schijf_naam(pad: str | Path) -> str:
    """De naam van een bestemming, ook als het pad op een scheidingsteken eindigt.

    ``Path('/mnt/ssd-b/').name`` is leeg; voor een lijst met schijven wil je dan ``ssd-b`` zien.
    """
    pad = Path(pad)
    return pad.name or pad.parent.name or str(pad)


def schijven_van(paden, *, drempel_procent: float = 10.0) -> list[dict]:
    """Ruimte per bestemming, met een oordeel erbij.

    Alleen echte meetwaarden: bestaat het pad niet of lukt meten niet, dan staat dat er als reden
    en niet als nul.
    """
    schijven = []
    for pad in paden:
        pad = Path(pad)
        naam = pad.name or str(pad)
        try:
            gebruik = shutil.disk_usage(pad)
        except OSError as fout:
            schijven.append({"pad": str(pad), "naam": naam, "meetbaar": False,
                             "reden": f"niet te meten: {fout}"})
            continue
        vrij_procent = round(gebruik.free / gebruik.total * 100, 1) if gebruik.total else 0.0
        if vrij_procent < drempel_procent:
            oordeel = "krap"
        elif vrij_procent < drempel_procent * 2:
            oordeel = "let op"
        else:
            oordeel = "ruim"
        schijven.append({"pad": str(pad), "naam": naam, "meetbaar": True, "vrij": gebruik.free,
                         "totaal": gebruik.total, "vrij_procent": vrij_procent, "oordeel": oordeel})
    return schijven


def publiceer_status(status: dict, doel: str | Path) -> dict:
    """Leg de status op een plek die de koffer ook buiten het eigen netwerk bereikt.

    Dat mag een map op een netwerkshare zijn of de map die naar de cloud synchroniseert; deze
    functie schrijft alleen weg en zegt waar. Of dat lukt hangt af van de verbinding, en dat is
    precies waarom de leeftijd wordt bewaard: een bestand dat blijft staan is geen bewijs dat de
    koffer nog leeft.
    """
    doel = Path(doel)
    pad = doel / statushaam(status.get("machine") or "koffer")
    uitkomst = schrijf_status(pad, status)
    uitkomst["doel"] = str(doel)
    return uitkomst


def haal_status_op(adres: str, *, timeout: float = 2.0, opener=None) -> dict:
    """Vraag de status op bij een koffer die nu bereikbaar is (zelfde netwerk).

    Antwoordt de koffer niet, dan komt dat als reden terug en niet als een leeg bericht.
    """
    opener = opener or urllib.request.urlopen
    moment = time.monotonic()
    try:
        with opener(adres, timeout=timeout) as antwoord:
            ruw = antwoord.read().decode("utf-8")
    except (urllib.error.URLError, OSError, ValueError) as fout:
        return {"gevonden": False, "status": None, "leeftijd_seconden": None, "verouderd": True,
                "bron": "netwerk", "pad": adres, "reden": f"geen antwoord van de koffer: {fout}"}
    try:
        status = json.loads(ruw)
    except ValueError as fout:
        return {"gevonden": False, "status": None, "leeftijd_seconden": None, "verouderd": True,
                "bron": "netwerk", "pad": adres, "reden": f"onleesbaar antwoord: {fout}"}
    if not isinstance(status, dict):
        return {"gevonden": False, "status": None, "leeftijd_seconden": None, "verouderd": True,
                "bron": "netwerk", "pad": adres, "reden": "het antwoord bevat geen statusbericht"}
    uitkomst = _met_leeftijd(status, bron="netwerk", pad=adres)
    uitkomst["reactietijd_seconden"] = round(time.monotonic() - moment, 3)
    return uitkomst


def status_url(adres: str, *, poort: int | None = STANDAARD_POORT) -> str:
    """Bouw het statusadres van een koffer.

    ``adres`` mag een kaal adres zijn (``192.168.1.40``), een adres met poort (``…:8080``) of een
    volledige url zijn. Zonder poort wordt de gegeven poort gebruikt en anders 8080.
    """
    adres = str(adres).strip().rstrip("/")
    if not adres:
        raise ValueError("Geen adres opgegeven voor de koffer.")
    schema, scheiding, rest = adres.partition("://")
    if not scheiding:
        schema, rest = "http", adres
    gastheer, _, pad = rest.partition("/")
    if pad:
        # Er staat al een pad in het adres: dat is het adres van de dienst zelf, dus niets aan
        # veranderen. Anders zou er een tweede /status.json achter komen.
        return f"{schema}://{gastheer}/{pad}"
    if poort and ":" not in gastheer:
        gastheer = f"{gastheer}:{poort}"
    return f"{schema}://{gastheer}/status.json"


def koffers_uit_instelling(tekst) -> list[dict]:
    """Lees de kofferlijst uit de instellingen: ``naam=adres``, gescheiden door komma's of punten.

    Een regel zonder ``=`` krijgt de naam "koffer". Onzin wordt overgeslagen en gemeld, zodat een
    typefout in de instellingen zichtbaar is in plaats van stil te verdwijnen.
    """
    if isinstance(tekst, (list, tuple)):
        regels = [str(deel) for deel in tekst]
    else:
        regels = [deel.strip() for deel in str(tekst or "").replace(";", ",").split(",")]
    koffers, fouten = [], []
    for regel in regels:
        if not regel:
            continue
        if "=" in regel:
            naam, _, adres = regel.partition("=")
            naam, adres = naam.strip(), adres.strip()
        else:
            naam, adres = "koffer", regel
        if not adres:
            fouten.append(f"'{regel}' heeft geen adres")
            continue
        try:
            koffers.append({"naam": naam or "koffer", "adres": adres,
                            "url": status_url(adres)})
        except ValueError as fout:
            fouten.append(f"'{regel}': {fout}")
    return koffers if not fouten else koffers + [{"fout": fout} for fout in fouten]


class Hartslag:
    """Houdt de status van deze koffer bij en schrijft hem met vaste tussenpozen weg.

    De hartslag loopt in een eigen draad en schrijft naar het lokale statusbestand; is er een
    publiceerdoel ingesteld, dan gaat dezelfde status ook daarheen. ``bijwerken`` mag uit elke draad
    komen, zodat de inname zijn voortgang kan doorgeven zonder op de hartslag te wachten.
    """

    def __init__(self, pad: str | Path, *, machine: str, versie: str = "", doel: str | Path | None = None,
                 interval: float = HARTSLAG_SECONDEN, klok=time.monotonic, schrijver=None,
                 meld_adres: str | None = None, meld_sleutel: str = "") -> None:
        self.pad = Path(pad)
        self.machine = machine
        self.versie = versie
        self.doel = Path(doel) if doel else None
        self.meld_adres = str(meld_adres or "").strip()
        self.meld_sleutel = str(meld_sleutel or "")
        self.interval = max(1.0, float(interval))
        self._klok = klok
        self._schrijver = schrijver or self._schrijf
        self._velden: dict = {"activiteit": "rust"}
        self._gestart: datetime | None = None
        self._laatste = 0.0
        self._stop = threading.Event()
        self._draad: threading.Thread | None = None
        self._schrijfslot = threading.Lock()
        self.fouten: list[str] = []

    def bijwerken(self, **velden) -> None:
        """Geef door wat er veranderd is (activiteit, kaart, productie, voortgang, lezers, …)."""
        self._velden.update(velden)

    def tik(self, *, nu: datetime | None = None) -> dict:
        """Schrijf nu één status weg (de hartslag doet dit op zijn beurt ook).

        Twee schrijvers tegelijk (de hartslagronde en bijvoorbeeld een handmatige tik na een ingest)
        mogen elkaar niet in de weg zitten; daarom staat er een slot omheen. Zonder dat slot kan het
        ene bericht het andere overschrijven en leest een kijker op afstand een verkeerde stand.
        """
        with self._schrijfslot:
            status = bouw_status(machine=self.machine, versie=self.versie, nu=nu,
                                 gestart=self._gestart, **self._velden)
            return self._schrijver(status)

    def _schrijf(self, status: dict) -> dict:
        uitkomst = schrijf_status(self.pad, status)
        if self.doel is not None:
            try:
                uitkomst["gepubliceerd"] = publiceer_status(status, self.doel)
            except OSError as fout:
                self.fouten.append(f"publiceren mislukt: {fout}")
        if self.meld_adres:
            # Het meldpunt in de studio staat op een vreemd netwerk; de koffer moet er dus zelf
            # naartoe sturen. Lukt dat niet, dan gaat de inname gewoon door en staat de reden in
            # ``fouten`` — een onbereikbaar meldpunt mag nooit het innemen van materiaal stoppen.
            from applicatie.koffermeldpunt import meld_status  # pas bij gebruik: het meldpunt
            # gebruikt dit bestand, dus een import bovenaan zou ronddraaien.
            uitkomst["gemeld"] = meld_status(status, self.meld_adres, sleutel=self.meld_sleutel)
            if not uitkomst["gemeld"].get("gemeld"):
                self.fouten.append(f"melden bij het meldpunt mislukt: {uitkomst['gemeld'].get('reden')}")
        return uitkomst

    def start(self) -> "Hartslag":
        if self._draad is not None:
            return self
        self._gestart = datetime.now(timezone.utc)
        self._stop.clear()
        self._draad = threading.Thread(target=self._lus, name="hartslag", daemon=True)
        self._draad.start()
        return self

    def _lus(self) -> None:
        while not self._stop.is_set():
            try:
                self.tik()
            except OSError as fout:  # een volle of losgeraakte schijf mag de inname niet stoppen
                self.fouten.append(f"status wegschrijven mislukt: {fout}")
            self._stop.wait(self.interval)

    def stop(self, *, nog_een_keer: bool = True) -> None:
        self._stop.set()
        if self._draad is not None:
            self._draad.join(timeout=5)
            self._draad = None
        if nog_een_keer:
            try:
                self.bijwerken(activiteit="rust")
                self.tik()
            except OSError as fout:
                self.fouten.append(f"afsluitende status mislukt: {fout}")
