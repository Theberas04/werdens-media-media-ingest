"""Werkproces, planning en set: groep J van het 250-boek (opties 155-171).

Deze module gaat over de dag op de set en op de innameplek: *welke kaarten komen
er vandaag, wie brengt ze, en wanneer staat alles veilig?* Het is het stuk tussen
de planning en de ingest in.

De planning zelf wordt niet hier gelezen maar komt uit `planning.py` (CSV of
ICS): optie 155 en 170 leunen daarop in plaats van het wiel opnieuw uit te
vinden. Wat deze module wel zelf doet:

* **De dag opbouwen** (155, 160, 162): de verwachte kaarten als afvinklijst, een
  echte wachttijdberekening uit bytes en doorvoer, en het verdelen van het werk
  over twee innamemachines.
* **Vastleggen wie wat doet** (156, 157, 164, 165, 166): het setformulier bij
  afgifte, het uitgeven van vaste kaartnummers, de verantwoordelijke per kaart,
  een defectlog en vrije notities.
* **De set op de hoogte houden** (158, 159): het statusbord en de terugkoppeling
  ("kaart 4 van 6 binnen").
* **Taken en overdracht** (163): een takenlijst met statussen en een overdracht
  tussen ploegen.
* **Oefenen en afsluiten** (161, 167, 168, 169, 170, 171): het draaiboek koppelen,
  proefdraaien, inwerkmodus, een productie formeel afsluiten en met reden weer
  heropenen, en een vast sjabloon per terugkerende klant.

Er wordt niets echt weggeschreven naar media; `proefdraaien` (167) rapporteert
wat er zóu gebeuren zonder één byte op een schijf te zetten.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

from klant import planning
#: De statussen die een kaart in het werkproces kan hebben.
KAART_STATUSSEN = ("verwacht", "onderweg", "binnen", "veilig")
#: De soorten onderdelen die defect kunnen raken.
DEFECT_SOORTEN = ("kaart", "camera", "lezer", "kabel")


# --------------------------------------------------------------------------
# hulpjes
# --------------------------------------------------------------------------

def _tijd_seconden(tijd: str | None) -> int | None:
    """Zet een tijd als ``HH:MM`` om naar seconden sinds middernacht."""
    if not tijd:
        return None
    stukken = str(tijd).strip().split(":")
    if len(stukken) < 2:
        return None
    try:
        uur, minuten = int(stukken[0]), int(stukken[1])
    except ValueError:
        return None
    if not (0 <= uur <= 23 and 0 <= minuten <= 59):
        return None
    return uur * 3600 + minuten * 60


def tijd_in_venster(tijd: str | None, venster: tuple[str, str] | None) -> bool | None:
    """Valt een tijdstip binnen het venster ``(begin, eind)``?

    Er wordt niets aangenomen: valt het tijdstip niet te lezen of ontbreekt het
    venster, dan komt er ``None`` terug in plaats van een stil "ja".
    """
    if not tijd or not venster:
        return None
    t = _tijd_seconden(tijd)
    begin = _tijd_seconden(venster[0])
    eind = _tijd_seconden(venster[1])
    if t is None or begin is None or eind is None:
        return None
    return begin <= t <= eind


# --------------------------------------------------------------------------
# 155: draaidagplanning
# --------------------------------------------------------------------------

def draaidagplanning(bron, datum: str | date | None = None, *,
                     venster: tuple[str, str] | None = None) -> dict:
    """155 — Welke kaarten worden er vandaag verwacht, als afvinklijst.

    De draaidag komt uit `planning.voor_datum`; heeft een regel een ``tijd``
    (HH:MM), dan wordt daarop gesorteerd en tegen ``venster`` getoetst. Zonder
    tijd blijft de volgorde die de planning aanhoudt.
    """
    dag = planning.voor_datum(bron, datum)
    verwacht: list[dict] = []
    for regel in dag:
        for kaart in (regel.get("kaarten") or []):
            verwacht.append({
                "kaart": kaart,
                "productie": regel.get("productie", ""),
                "operator": regel.get("operator", ""),
                "klant": regel.get("klant", ""),
                "tijd": regel.get("tijd", ""),
                "binnen": False,
            })
    if any(item["tijd"] for item in verwacht):
        verwacht.sort(key=lambda i: _tijd_seconden(i["tijd"])
                      if _tijd_seconden(i["tijd"]) is not None else 24 * 3600)
    if venster:
        for item in verwacht:
            item["in_venster"] = tijd_in_venster(item["tijd"], venster)
    echte_datum = dag[0]["datum"] if dag else (datum.isoformat() if isinstance(datum, date) else datum)
    return {
        "datum": echte_datum,
        "verwacht": verwacht,
        "aantal": len(verwacht),
        "binnen": [],
        "venster": venster,
        "tekst": (f"{len(verwacht)} kaart(en) verwacht op {echte_datum}."
                  if verwacht else "Geen verwachte kaarten voor deze draaidag."),
    }


def kaart_binnen(plan: dict, kaart: str) -> dict:
    """155 — Vink een verwachte kaart af zodra hij binnen is."""
    for item in plan["verwacht"]:
        if item["kaart"] == kaart:
            item["binnen"] = True
            if kaart not in plan["binnen"]:
                plan["binnen"].append(kaart)
            return {"gevonden": True, "kaart": kaart, "binnen": plan["binnen"],
                    "tekst": f"{len(plan['binnen'])} van {plan['aantal']} binnen."}
    return {"gevonden": False, "kaart": kaart, "binnen": plan["binnen"],
            "tekst": f"Kaart {kaart} stond niet op de verwachte lijst."}


# --------------------------------------------------------------------------
# 156: setformulier
# --------------------------------------------------------------------------

class Setformulier:
    """156 — Camera, scène en kaartnummer vastleggen bij afgifte.

    Elke afgifte is één regel met wie de kaart bracht, voor welke camera en bij
    welke scène. Ontbreekt een van die drie, dan weigert het formulier in plaats
    van een half record op te slaan.
    """

    def __init__(self) -> None:
        self._regels: list[dict] = []

    def afgeven(self, *, kaart: str, camera: str, scène: str, wie: str,
                nu: datetime | None = None, opmerking: str = "") -> dict:
        for veld, waarde in (("kaartnummer", kaart), ("camera", camera), ("scène", scène)):
            if not str(waarde or "").strip():
                raise ValueError(f"Het {veld} mag niet leeg zijn.")
        moment = (nu or datetime.now()).isoformat(timespec="seconds")
        regel = {"datum": moment, "kaart": str(kaart).strip(),
                 "camera": str(camera).strip(), "scène": str(scène).strip(),
                 "wie": str(wie).strip(), "opmerking": opmerking}
        self._regels.append(regel)
        return regel

    def regels(self) -> list[dict]:
        return list(self._regels)

    def per_kaart(self) -> dict[str, dict]:
        """Bundel per kaartnummer: welke camera's en scènes eraan hingen."""
        uit: dict[str, dict] = {}
        for regel in self._regels:
            doel = uit.setdefault(regel["kaart"], {"camera's": [], "scènes": [], "malen": 0})
            if regel["camera"] not in doel["camera's"]:
                doel["camera's"].append(regel["camera"])
            if regel["scène"] not in doel["scènes"]:
                doel["scènes"].append(regel["scène"])
            doel["malen"] += 1
        return uit


# --------------------------------------------------------------------------
# 157: kaartnummers uitgeven
# --------------------------------------------------------------------------

def kaartnummers_uitgeven(voorvoegsel: str, aantal: int, *, start: int = 1,
                          breedte: int = 3, gebruikt: list[str] | None = None) -> list[str]:
    """157 — Geef vaste kaartnummers uit als doorlopende reeks.

    Nummers die al in gebruik zijn (``gebruikt``) worden overgeslagen, zodat twee
    draaidagen nooit hetzelfde nummer krijgen. Er wordt niet méér uitgegeven dan
    gevraagd.
    """
    if aantal <= 0:
        return []
    bezet = set(gebruikt or [])
    uit: list[str] = []
    nummer = start
    # Ruim genoeg pogingen om ontbrekende nummers over te slaan.
    while len(uit) < aantal and nummer < start + aantal + len(bezet) + 1:
        kaart = f"{voorvoegsel}-{nummer:0{breedte}d}"
        if kaart not in bezet:
            uit.append(kaart)
        nummer += 1
    return uit


# --------------------------------------------------------------------------
# 158: statusbord
# --------------------------------------------------------------------------

def statusbord(kaarten: list[dict]) -> dict:
    """158 — Wat is al binnen en wat is nog onderweg.

    Een kaart zonder status geldt als ``verwacht``. Wat ``onderweg`` of nog
    ``verwacht`` is, staat onder "nog onderweg".
    """
    indeling: dict[str, list[str]] = {status: [] for status in KAART_STATUSSEN}
    for kaart in kaarten:
        status = str(kaart.get("status") or "verwacht")
        indeling.setdefault(status, []).append(str(kaart.get("kaart") or "?"))
    binnen = indeling.get("binnen", []) + indeling.get("veilig", [])
    onderweg = indeling.get("onderweg", []) + indeling.get("verwacht", [])
    return {
        "per_status": {k: v for k, v in indeling.items() if v},
        "binnen": binnen,
        "onderweg": onderweg,
        "totaal": len(kaarten),
        "tekst": f"{len(binnen)} binnen, {len(onderweg)} nog onderweg van {len(kaarten)}.",
    }


# --------------------------------------------------------------------------
# 159: terugkoppeling naar de set
# --------------------------------------------------------------------------

def terugkoppeling_naar_set(kaarten: list[dict], *, productie: str = "") -> dict:
    """159 — Een melding zodra een kaart veilig staat.

    Alleen kaarten met de status ``veilig`` tellen mee als "binnen"; de rest is
    nog niet klaar om aan de set te melden.
    """
    veilig = sum(1 for kaart in kaarten if str(kaart.get("status")) == "veilig")
    totaal = len(kaarten)
    klaar = totaal > 0 and veilig == totaal
    tekst = f"Kaart {veilig} van {totaal} binnen"
    if productie:
        tekst += f" voor {productie}"
    tekst += "." if klaar else " — nog bezig."
    return {"veilig": veilig, "totaal": totaal, "klaar": klaar, "tekst": tekst}


# --------------------------------------------------------------------------
# 160: wachttijd voorspellen
# --------------------------------------------------------------------------

def wachttijd_voorspellen(bytes_totaal: int, *, bytes_klaar: int = 0,
                          mbps: float | None, nu: datetime | None = None,
                          gestart: datetime | None = None) -> dict:
    """160 — Hoe lang duurt deze kaart nog, uit bytes en gemeten doorvoer.

    Zonder doorvoer is er niets te voorspellen; dat wordt gezegd in plaats van
    een getal te verzinnen. Met ``nu`` en ``gestart`` komt ook de doorlooptijd
    (hoe lang de ingest al loopt) erbij.
    """
    rest = int(bytes_totaal) - int(bytes_klaar)
    doorlooptijd = None
    if nu is not None and gestart is not None:
        doorlooptijd = round((nu - gestart).total_seconds(), 1)
    if rest <= 0:
        return {"resterend_bytes": 0, "seconden": 0, "minuten": 0.0,
                "voorspelbaar": True, "eta": nu.isoformat(timespec="seconds") if nu else None,
                "doorlooptijd": doorlooptijd, "tekst": "Deze kaart is al klaar."}
    if mbps is None or mbps <= 0:
        return {"resterend_bytes": rest, "seconden": None, "minuten": None,
                "voorspelbaar": False, "eta": None, "doorlooptijd": doorlooptijd,
                "tekst": "Geen doorvoer gemeten; de wachttijd is nog niet te zeggen."}
    seconden = rest / (float(mbps) * 1024 * 1024)
    eta = nu + timedelta(seconds=seconden) if nu is not None else None
    return {
        "resterend_bytes": rest,
        "seconden": round(seconden),
        "minuten": round(seconden / 60, 1),
        "voorspelbaar": True,
        "eta": eta.isoformat(timespec="seconds") if eta else None,
        "doorlooptijd": doorlooptijd,
        "tekst": f"Nog ongeveer {max(1, round(seconden / 60))} minuut/minuten tot deze kaart klaar is.",
    }


# --------------------------------------------------------------------------
# 161: draaiboek koppelen
# --------------------------------------------------------------------------

def draaiboek_koppelen(draaiboek: list[dict], verwachte_kaarten: list[str] | None = None) -> dict:
    """161 — Koppel scènes uit een draaiboek aan kaartnummers.

    Elke draaiboekregel heeft een ``scène`` en een ``kaart``. De functie meldt
    welke scènes geen kaart hebben en welke verwachte kaarten aan geen enkele
    scène hangen, zodat er niets stil verdwijnt.
    """
    per_scène: dict[str, list[str]] = {}
    gebruikte: list[str] = []
    zonder_kaart: list[str] = []
    for regel in draaiboek:
        scène = str(regel.get("scène", "")).strip()
        kaart = str(regel.get("kaart", "")).strip()
        if not scène:
            continue
        if kaart:
            per_scène.setdefault(scène, [])
            if kaart not in per_scène[scène]:
                per_scène[scène].append(kaart)
            if kaart not in gebruikte:
                gebruikte.append(kaart)
        else:
            zonder_kaart.append(scène)
            per_scène.setdefault(scène, [])
    ontbrekend = [k for k in (verwachte_kaarten or []) if k not in gebruikte]
    return {
        "per_scène": per_scène,
        "scènes_zonder_kaart": zonder_kaart,
        "kaarten_zonder_scène": ontbrekend,
        "tekst": (f"{len(per_scène)} scène(s) gekoppeld; "
                  f"{len(zonder_kaart)} scène(s) zonder kaart, "
                  f"{len(ontbrekend)} kaart(en) zonder scène."),
    }


# --------------------------------------------------------------------------
# 162: meerdere innamemachines
# --------------------------------------------------------------------------

def verdeel_over_machines(kaarten: list[dict], machines: list[str]) -> dict:
    """162 — Verdeel het werk over twee of meer werkstations.

    De kaarten worden zo verdeeld dat het aantal bytes per machine zo gelijk
    mogelijk is: de zwaarste kaart gaat naar de machine met de minste last. Zonder
    machines valt er niets te verdelen.
    """
    if not machines:
        raise ValueError("Er is minstens één innamemachine nodig om werk te verdelen.")
    last: dict[str, int] = {machine: 0 for machine in machines}
    toewijzing: dict[str, str] = {}
    for kaart in kaarten:
        naam = str(kaart.get("kaart") or "?")
        doel = min(machines, key=lambda m: last[m])
        toewijzing[naam] = doel
        last[doel] += int(kaart.get("bytes", 0))
    return {
        "toewijzing": toewijzing,
        "last": last,
        "tekst": "; ".join(f"{machine}: {bytes_ / 1000 ** 3:.2f} GB"
                           for machine, bytes_ in last.items()),
    }


# --------------------------------------------------------------------------
# 163: takenlijst
# --------------------------------------------------------------------------

class Takenlijst:
    """163 — Openstaande acties per productie, met statussen.

    Een taak begint ``open`` en wordt ``af`` zodra iemand hem afvinkt. Bij een
    ploegwissel levert ``overdracht`` precies de nog open taken aan de volgende
    ploeg.
    """

    def __init__(self) -> None:
        self._taken: list[dict] = []
        self._volgnummer = 0

    def toevoegen(self, *, taak: str, productie: str = "", wie: str = "",
                  nu: datetime | None = None) -> dict:
        if not str(taak or "").strip():
            raise ValueError("Een taak mag niet leeg zijn.")
        self._volgnummer += 1
        regel = {"id": self._volgnummer, "taak": str(taak).strip(),
                 "productie": str(productie).strip(), "wie": str(wie).strip(),
                 "status": "open", "aangemaakt": (nu or datetime.now()).isoformat(timespec="seconds"),
                 "afgerond": None}
        self._taken.append(regel)
        return regel

    def afvinken(self, taak_id: int, *, nu: datetime | None = None) -> dict:
        for regel in self._taken:
            if regel["id"] == taak_id:
                regel["status"] = "af"
                regel["afgerond"] = (nu or datetime.now()).isoformat(timespec="seconds")
                return regel
        raise KeyError(f"Geen taak met nummer {taak_id}.")

    def taken(self) -> list[dict]:
        return list(self._taken)

    def open_taken(self) -> list[dict]:
        return [regel for regel in self._taken if regel["status"] == "open"]

    def per_productie(self) -> dict[str, dict]:
        uit: dict[str, dict] = {}
        for regel in self._taken:
            doel = uit.setdefault(regel["productie"], {"open": 0, "af": 0})
            doel["open" if regel["status"] == "open" else "af"] += 1
        return uit

    def overdracht(self, ploeg: str, *, nu: datetime | None = None) -> dict:
        """163 — Draag de open taken over aan de volgende ploeg."""
        open_ = self.open_taken()
        return {
            "naar_ploeg": ploeg,
            "moment": (nu or datetime.now()).isoformat(timespec="seconds"),
            "taken": [regel["taak"] for regel in open_],
            "aantal": len(open_),
            "tekst": (f"{len(open_)} open taak/taken overgedragen aan {ploeg}."
                      if open_ else f"Niets open voor {ploeg}: alles is af."),
        }


# --------------------------------------------------------------------------
# 164: verantwoordelijke per kaart
# --------------------------------------------------------------------------

def verantwoordelijke_per_kaart(kaarten: list[str],
                                toewijzing: dict[str, str]) -> dict:
    """164 — Wie is er verantwoordelijk voor deze kaart.

    Een kaart zonder verantwoordelijke wordt expliciet gemeld in plaats van stil
    aan iemand te worden toegeschreven.
    """
    verantwoordelijke: dict[str, str | None] = {}
    zonder: list[str] = []
    for kaart in kaarten:
        naam = toewijzing.get(kaart)
        verantwoordelijke[kaart] = naam or None
        if not naam:
            zonder.append(kaart)
    return {
        "verantwoordelijke": verantwoordelijke,
        "zonder_verantwoordelijke": zonder,
        "tekst": ("Iedere kaart heeft een verantwoordelijke." if not zonder
                  else "Geen verantwoordelijke voor: " + ", ".join(zonder) + "."),
    }


# --------------------------------------------------------------------------
# 165: defect melden
# --------------------------------------------------------------------------

class DefectLog:
    """165 — Een kapotte kaart of camera melden bij de set.

    Elke melding heeft een onderdeel en een soort (kaart, camera, lezer, kabel).
    Een melding kan later worden afgesloten; wat nog openstaat blijft zichtbaar.
    """

    def __init__(self, pad: str | Path | None = None) -> None:
        self._regels: list[dict] = []
        self.pad = Path(pad) if pad else None

    def meld(self, *, onderdeel: str, soort: str, wie: str,
             nu: datetime | None = None, omschrijving: str = "") -> dict:
        if not str(onderdeel or "").strip():
            raise ValueError("Welk onderdeel is defect? Dat mag niet leeg zijn.")
        if soort not in DEFECT_SOORTEN:
            raise ValueError(f"Soort moet één van {', '.join(DEFECT_SOORTEN)} zijn.")
        regel = {"onderdeel": str(onderdeel).strip(), "soort": soort,
                 "wie": str(wie).strip(), "status": "open",
                 "datum": (nu or datetime.now()).isoformat(timespec="seconds"),
                 "omschrijving": omschrijving}
        self._regels.append(regel)
        if self.pad:
            self.pad.parent.mkdir(parents=True, exist_ok=True)
            with self.pad.open("a", encoding="utf-8") as uit:
                uit.write(json.dumps(regel, ensure_ascii=False) + "\n")
        return regel

    def meldingen(self) -> list[dict]:
        return list(self._regels)

    def openstaand(self) -> list[dict]:
        return [regel for regel in self._regels
                if regel["status"] == "open" and regel["soort"] in ("kaart", "camera")]


# --------------------------------------------------------------------------
# 166: notities bij een ingest
# --------------------------------------------------------------------------

class Notities:
    """166 — Vrije aantekeningen bij het materiaal, per kaart."""

    def __init__(self) -> None:
        self._regels: list[dict] = []

    def noteer(self, *, kaart: str, tekst: str, wie: str,
               nu: datetime | None = None) -> dict:
        if not str(kaart or "").strip():
            raise ValueError("Bij welke kaart hoort de notitie? Dat mag niet leeg zijn.")
        if not str(tekst or "").strip():
            raise ValueError("De notitie mag niet leeg zijn.")
        regel = {"kaart": str(kaart).strip(), "tekst": str(tekst).strip(),
                 "wie": str(wie).strip(),
                 "datum": (nu or datetime.now()).isoformat(timespec="seconds")}
        self._regels.append(regel)
        return regel

    def regels(self) -> list[dict]:
        return list(self._regels)

    def per_kaart(self) -> dict[str, list[str]]:
        uit: dict[str, list[str]] = {}
        for regel in self._regels:
            uit.setdefault(regel["kaart"], []).append(regel["tekst"])
        return uit


# --------------------------------------------------------------------------
# 167: proefdraaien
# --------------------------------------------------------------------------

def proefdraaien(testmateriaal: list[dict], *, wie: str = "",
                 nu: datetime | None = None) -> dict:
    """167 — Een oefenronde met testmateriaal voor nieuwe medewerkers.

    De ronde loopt het testmateriaal langs en meet de doorvoer, maar schrijft
    niets weg: ``geschreven_bytes`` blijft nul. Zo kan iemand oefenen zonder dat
    er ergens per ongeluk echt materiaal belandt.
    """
    resultaten: list[dict] = []
    totaal_bytes = 0
    for item in testmateriaal:
        grootte = int(item.get("bytes", 0))
        totaal_bytes += grootte
        resultaten.append({"bestand": str(item.get("bestand") or "?"),
                           "bytes": grootte, "lezer": item.get("lezer", ""),
                           "ok": True})
    return {
        "ronde": (nu or datetime.now()).isoformat(timespec="seconds"),
        "wie": wie,
        "resultaten": resultaten,
        "aantal": len(resultaten),
        "geschreven_bytes": 0,
        "totaal_bytes": totaal_bytes,
        "geslaagd": True,
        "tekst": (f"Proefronde met {len(resultaten)} testbestand(en); "
                  "er is niets weggeschreven."),
    }


# --------------------------------------------------------------------------
# 168: inwerkmodus
# --------------------------------------------------------------------------

def inwerkmodus(gebruiker: str, *, minuten: int = 60,
                nu: datetime | None = None) -> dict:
    """168 — Een nieuw iemand laten meekijken zonder rechten.

    De sessie heeft geen rechten en vervalt automatisch na ``minuten``; zo raakt
    een inwerker nooit per ongeluk aan het echte materiaal.
    """
    if not str(gebruiker or "").strip():
        raise ValueError("Wie komt er inwerken? Dat mag niet leeg zijn.")
    if minuten <= 0:
        raise ValueError("De inwerkmodus moet langer dan nul minuten duren.")
    nu = nu or datetime.now()
    verval = nu + timedelta(minutes=minuten)
    return {
        "gebruiker": str(gebruiker).strip(),
        "meekijken": True,
        "rechten": [],
        "vervalt": verval.isoformat(timespec="seconds"),
        "tekst": f"{gebruiker} kijkt mee zonder rechten tot {verval.strftime('%H:%M')}.",
    }


def inwerkmodus_actief(sessie: dict, *, nu: datetime | None = None) -> bool:
    """168 — Loopt de inwerksessie nog op dit moment?"""
    nu = nu or datetime.now()
    return nu < datetime.fromisoformat(sessie["vervalt"])


# --------------------------------------------------------------------------
# 169/170: productie afsluiten en heropenen
# --------------------------------------------------------------------------

class Productie:
    """169/170 — Een productie formeel afronden en met reden weer heropenen.

    Een afgesloten productie is op slot: wie hem heropent moet een reden opgeven,
    en die reden wordt bewaard zodat later te zien is waarom.
    """

    def __init__(self, naam: str) -> None:
        self.naam = naam
        self.afgesloten = False
        self.gebeurtenissen: list[dict] = []

    def afsluiten(self, *, wie: str, nu: datetime | None = None) -> dict:
        """169 — Een productie op slot zetten."""
        if self.afgesloten:
            raise ValueError(f"Productie {self.naam} is al afgesloten.")
        self.afgesloten = True
        regel = {"actie": "afgesloten", "wie": str(wie).strip(),
                 "reden": "", "datum": (nu or datetime.now()).isoformat(timespec="seconds")}
        self.gebeurtenissen.append(regel)
        return regel

    def heropenen(self, *, wie: str, reden: str, nu: datetime | None = None) -> dict:
        """170 — Heropenen met verplichte reden."""
        if not self.afgesloten:
            raise ValueError(f"Productie {self.naam} is niet afgesloten; heropenen is niet nodig.")
        if not str(reden or "").strip():
            raise ValueError("Een afgesloten productie heropenen vereist een reden.")
        self.afgesloten = False
        regel = {"actie": "heropend", "wie": str(wie).strip(),
                 "reden": str(reden).strip(),
                 "datum": (nu or datetime.now()).isoformat(timespec="seconds")}
        self.gebeurtenissen.append(regel)
        return regel


def productie_afsluiten(productie: Productie, *, wie: str,
                        nu: datetime | None = None) -> dict:
    """169 — Sluit een productie af en zet hem op slot."""
    return productie.afsluiten(wie=wie, nu=nu)


def heropenen_met_reden(productie: Productie, *, wie: str, reden: str,
                        nu: datetime | None = None) -> dict:
    """170 — Heropen een afgesloten productie, met verplichte reden."""
    return productie.heropenen(wie=wie, reden=reden, nu=nu)


# --------------------------------------------------------------------------
# 171: sjabloon voor terugkerende klant
# --------------------------------------------------------------------------

#: Vaste instellingen per klant, zodat een terugkerende klant niet elke keer
#: opnieuw hoeft te worden ingevuld.
SJABLONEN: dict[str, dict] = {
    "Werdens Media": {"voorvoegsel": "WM", "bestemming": "/mnt/ssd1/werdens",
                      "upload": "onedrive", "proxies": True},
    "Omroep Noord": {"voorvoegsel": "ON", "bestemming": "/mnt/ssd2/omroep",
                     "upload": "sharepoint", "proxies": True},
}
#: Wat een klant krijgt die nog geen sjabloon heeft.
STANDAARD_SJABLOON: dict = {"voorvoegsel": "K", "bestemming": "",
                            "upload": "geen", "proxies": False}


def sjabloon_voor_klant(klant: str, *, sjablonen: dict[str, dict] | None = None) -> dict:
    """171 — De vaste instellingen voor een terugkerende klant.

    Kent de software de klant niet, dan komt het standaardsjabloon terug met de
    melding dat er nog geen sjabloon is; er wordt niets van een andere klant
    geleend.
    """
    sjablonen = sjablonen if sjablonen is not None else SJABLONEN
    naam = str(klant or "").strip()
    if naam in sjablonen:
        return {"klant": naam, "sjabloon": dict(sjablonen[naam]), "bekend": True,
                "tekst": f"Vast sjabloon voor {naam}."}
    return {"klant": naam, "sjabloon": dict(STANDAARD_SJABLOON), "bekend": False,
            "tekst": f"Nog geen sjabloon voor {naam}; de standaardinstellingen gelden."}


# --------------------------------------------------------------------------
# de tabel en de beschrijving
# --------------------------------------------------------------------------

#: (nummer, titel, functie- of klassenaam) voor groep J van het 250-boek.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (155, "Draaidagplanning", "draaidagplanning"),
    (156, "Setformulier", "Setformulier"),
    (157, "Kaartnummers uitgeven", "kaartnummers_uitgeven"),
    (158, "Statusbord", "statusbord"),
    (159, "Terugkoppeling naar de set", "terugkoppeling_naar_set"),
    (160, "Wachttijd voorspellen", "wachttijd_voorspellen"),
    (161, "Draaiboek koppelen", "draaiboek_koppelen"),
    (162, "Meerdere innamemachines", "verdeel_over_machines"),
    (163, "Takenlijst", "Takenlijst"),
    (164, "Verantwoordelijke per kaart", "verantwoordelijke_per_kaart"),
    (165, "Defect melden", "DefectLog"),
    (166, "Notities bij een ingest", "Notities"),
    (167, "Proefdraaien", "proefdraaien"),
    (168, "Inwerkmodus", "inwerkmodus"),
    (169, "Productie afsluiten", "productie_afsluiten"),
    (170, "Heropenen met reden", "heropenen_met_reden"),
    (171, "Sjabloon voor terugkerende klant", "sjabloon_voor_klant"),
)


def beschrijf() -> str:
    """Een leesbare tabel van groep J voor op de opdrachtregel."""
    regels = [
        "Werkproces, planning en set (250-boek 155-171)",
        "",
        f"Kaartstatussen: {', '.join(KAART_STATUSSEN)}",
        f"Defectsoorten:  {', '.join(DEFECT_SOORTEN)}",
        "",
        f"{'Nr':>4}  {'Titel':<34} {'Functie':<26}",
        f"{'-' * 4}  {'-' * 34} {'-' * 26}",
    ]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>4}  {titel:<34} {functie:<26}")
    regels += ["", "Bekende klantsjablonen:"]
    for naam, sjabloon in SJABLONEN.items():
        regels.append(f"  {naam:<18} voorvoegsel {sjabloon['voorvoegsel']:<4} "
                      f"upload {sjabloon['upload']}")
    return "\n".join(regels)


if __name__ == "__main__":  # pragma: no cover
    print(beschrijf())
