"""Archivering en bewaring: groep V van het 500-boek (opties 422-440).

Deze module gaat over de vraag die pas jaren later pijn doet: *wat bewaren we,
hoelang, en waar staat het dan?* Archiveren is geen map verplaatsen maar een
belofte dat iets op een afgesproken moment nog terug te vinden is — en dat het op
het juiste moment ook echt weg mag.

Wat de module per optie doet:

* **Opbouwen en bijhouden** (422): een archiefopdracht naar de cloud opbouwen en
  precies weten wat er al in het archief staat, zodat niets twee keer gaat en niets
  vergeten wordt. Het echte uploaden loopt via de diensten van `cloud.py`; hier
  wordt de opdracht samengesteld en het register bijgehouden.
* **Vastleggen op het etiket** (432): het archieflabel met de vaste gegevens
  (project, klant, datum, bewaartermijn) dat echt wordt opgemaakt.
* **De wet aan het woord** (433): een juridische bewaarplicht toetsen en uitrekenen
  tot welke datum iets bewaard moet blijven.
* **Netjes afsluiten** (434): een project afsluiten en kontroleren of alles er is
  voordat het het archief in gaat.
* **Zeggen wat er staat** (437, 438): een archiefrapport en een melding op grond
  van wat er in het archief staat — wat er verlopen is en wat er bijna aan toe is.
* **De ruimte** (439): de ruimte van het archief bijhouden en waarschuwen als het
  vol raakt.
* **De regels** (440): een archiefbeleid dat de termijnen per soort materiaal
  vastlegt en toetst of een partij eraan voldoet.

Alles rekent met de standaardbibliotheek; er komt geen pakket bij.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

from doorgifte import cloud
#: Standaard bewaartermijnen in jaren per soort materiaal. ``None`` betekent:
#: onbeperkt bewaren, er is geen moment waarop het weg mag.
STANDAARD_TERMIJNEN: dict[str, int | None] = {
    "boekhouding": 7,
    "factuur": 7,
    "loonstrook": 7,
    "overeenkomst": 10,
    "persoonsgegevens": 1,
    "beeldmateriaal": 2,
    "projectdossier": 5,
    "erfgoed": None,
}

#: De punten die bij het einde van een project nagekeken worden (434). De derde
#: waarde zegt of het punt noodzakelijk is: zonder dit mag het dossier niet dicht.
EINDE_PROJECT_PUNTEN: tuple[tuple[str, str, bool], ...] = (
    ("ruwe_opname", "Alle ruwe opnamebestanden zijn overgedragen aan het archief", True),
    ("montage", "De definitieve montage is opgeleverd en goedgekeurd", True),
    ("oplevering", "Het opleververslag is bijgevoegd", True),
    ("toestemming", "De toestemmingen en contracten van de klant zijn vastgelegd", True),
    ("eindfactuur", "De eindfactuur is verstuurd en de administratie is bijgewerkt", True),
    ("labels", "De archieflabels zijn opgemaakt", False),
)


class ArchiefError(ValueError):
    """Een archiefhandeling die niet kan of niet zou moeten — met uitleg."""


def _plus_jaren(vanaf: date, jaren: int) -> date:
    """Tel hele jaren bij een datum op, met 29 februari netjes opgevangen."""
    try:
        return vanaf.replace(year=vanaf.year + jaren)
    except ValueError:
        return vanaf.replace(year=vanaf.year + jaren, day=28)


def _als_datum(waarde: str | date | datetime) -> date:
    """Maak van tekst, datum of moment een datum; weiger iets anders luid."""
    if isinstance(waarde, datetime):
        return waarde.date()
    if isinstance(waarde, date):
        return waarde
    try:
        return date.fromisoformat(str(waarde))
    except ValueError as fout:
        raise ArchiefError(f"'{waarde}' is geen datum (gebruik jjjj-mm-dd)") from fout


def _bijschrijven(pad: Path, regel: dict) -> None:
    """Schrijf één JSON-regel bij, ook als een vorige schrijfactie half afliep.

    Eindigt het bestand niet op een nieuwe regel, zet die er dan eerst neer: anders
    plakt de nieuwe regel aan het halve record vast en gaan ze allebei verloren.
    """
    pad.parent.mkdir(parents=True, exist_ok=True)
    if pad.is_file():
        with pad.open("rb") as inp:
            inp.seek(0, 2)
            if inp.tell():
                inp.seek(-1, 2)
                if inp.read(1) != b"\n":
                    with pad.open("a", encoding="utf-8") as uit:
                        uit.write("\n")
    with pad.open("a", encoding="utf-8") as uit:
        uit.write(json.dumps(regel, ensure_ascii=False) + "\n")


def _lees_regels(pad: Path) -> list[dict]:
    """Lees JSON-regels; een half geschreven regel mag de rest niet onleesbaar maken."""
    if not pad.is_file():
        return []
    uit = []
    for regel in pad.read_text(encoding="utf-8").splitlines():
        if not regel.strip():
            continue
        try:
            uit.append(json.loads(regel))
        except json.JSONDecodeError:
            continue
    return uit


def _omlijnd(regels: list[str], *, breedte: int = 46) -> str:
    """Zet regels in een kader; het etiket en de rapporten gebruiken dit."""
    streep = "+" + "-" * breedte + "+"
    uit = [streep]
    for regel in regels:
        uit.append("| " + f"{regel:<{breedte - 2}}" + " |")
    uit.append(streep)
    return "\n".join(uit)


def archiefsleutel(project: str, naam: str) -> str:
    """De sleutel waaronder een bestand in het archief staat: ``project/naam``."""
    return f"{project}/{naam}"


# --------------------------------------------------------------------------
# 422: cloudarchief — de opdracht opbouwen en bijhouden wat er al staat
# --------------------------------------------------------------------------

class Cloudarchief:
    """422 — Een register van wat er al in het cloudarchief staat.

    Het register is een bestand met JSON-regels: één regel per bestand dat naar de
    cloud ging, met de sleutel, het project, de grootte en de bestemming. Zo is van
    buitenaf te zien wat er al staat zonder de cloud te hoeven bevragen, en kan een
    opdracht niets dubbel sturen.
    """

    def __init__(self, register_pad: str | Path):
        self.pad = Path(register_pad)

    def inhoud(self) -> list[dict]:
        """Alle regels uit het register, oud naar nieuw."""
        return _lees_regels(self.pad)

    def staat_al(self, sleutel: str) -> bool:
        """Staat dit bestand (op deze sleutel) al in het archief?"""
        return any(regel.get("sleutel") == sleutel for regel in self.inhoud())

    def noteer(self, *, sleutel: str, project: str, grootte: int,
               bestemming: str = "", nu: datetime | None = None) -> dict:
        """Schrijf één gearchiveerd bestand in het register."""
        moment = (nu or datetime.now()).isoformat(timespec="seconds")
        regel = {"datum": moment, "sleutel": sleutel, "project": project,
                 "grootte": int(grootte), "bestemming": bestemming}
        _bijschrijven(self.pad, regel)
        return regel

    def totaal(self) -> dict:
        """Hoeveel er in het archief staat: aantal bestanden en totale grootte."""
        regels = self.inhoud()
        return {"aantal": len(regels),
                "grootte": sum(int(r.get("grootte", 0)) for r in regels),
                "projecten": sorted({str(r.get("project", "")) for r in regels})}


def bouw_archiefopdracht(partij: dict, *, bestemming: str,
                         archief: Cloudarchief | None = None,
                         nu: datetime | None = None) -> dict:
    """422 — Bouw een archiefopdracht naar de cloud en houd bij wat er al staat.

    `partij` is een dossier met `project` en `bestanden` (elk met `naam` en
    `grootte`). Is er een `archief` meegegeven, dan wordt per bestand nagekeken of
    het er al staat op `project/naam`; wat er al is wordt overgeslagen en niet nog
    eens gestuurd. Zonder `archief` gaat alles mee (er is dan niets om tegen te
    vergelijken, en dat zegt de opdracht ook).
    """
    project = str(partij.get("project") or partij.get("naam") or "")
    if not project:
        raise ArchiefError("Een archiefopdracht vraagt een projectnaam.")
    nieuw, al_aanwezig = [], []
    for bestand in partij.get("bestanden", []):
        naam = str(bestand.get("naam", ""))
        item = {"sleutel": archiefsleutel(project, naam), "naam": naam,
                "grootte": int(bestand.get("grootte", 0))}
        if archief is not None and archief.staat_al(item["sleutel"]):
            al_aanwezig.append(item)
        else:
            nieuw.append(item)
    grootte_nieuw = sum(item["grootte"] for item in nieuw)
    opdracht = {
        "bestemming": bestemming,
        "project": project,
        "nieuw": nieuw,
        "overgeslagen": al_aanwezig,
        "aantal_nieuw": len(nieuw),
        "aantal_overgeslagen": len(al_aanwezig),
        "grootte_nieuw": grootte_nieuw,
        "moment": (nu or datetime.now()).isoformat(timespec="seconds"),
    }
    if archief is None:
        opdracht["tekst"] = (f"{len(nieuw)} bestand(en) naar {bestemming}; er is nog geen "
                             "register om tegen te vergelijken, dus alles gaat mee.")
    elif not nieuw:
        opdracht["tekst"] = (f"Niets te doen: alle {len(al_aanwezig)} bestand(en) van "
                             f"'{project}' staan al in het archief.")
    else:
        opdracht["tekst"] = (f"{len(nieuw)} nieuw bestand(en) naar {bestemming} "
                             f"({grootte_nieuw} bytes); {len(al_aanwezig)} stonden er al.")
    return opdracht


def verwerk_archiefopdracht(opdracht: dict, archief: Cloudarchief, *,
                            nu: datetime | None = None) -> dict:
    """422 — Na een geslaagde upload: schrijf de nieuwe bestanden in het register.

    Zo blijft bijgehouden wat er al in het archief staat. Er wordt niets in het
    register gezet wat niet in de opdracht als 'nieuw' stond.
    """
    geschreven = []
    for item in opdracht.get("nieuw", []):
        geschreven.append(archief.noteer(
            sleutel=item["sleutel"], project=opdracht.get("project", ""),
            grootte=item.get("grootte", 0), bestemming=opdracht.get("bestemming", ""), nu=nu))
    return {"genoteerd": len(geschreven), "regels": geschreven,
            "tekst": (f"{len(geschreven)} bestand(en) bijgeschreven in het register."
                      if geschreven else "Geen nieuwe bestanden om te registreren.")}


def archiefbestemming(naam: str) -> dict:
    """422 — De cloudbestemming voor het archief, via de dienstentabel van `cloud.py`.

    Zo staan de mapnaam en de aandachtspunten van de dienst op één plek en niet
    twee keer in de software.
    """
    dienst = cloud.dienst(naam)
    return {"naam": dienst.naam, "transport": cloud.TRANSPORT_LABELS[dienst.transport],
            "map": dienst.mapnaam, "koppelvlak": dienst.koppelvlak,
            "aandacht": list(dienst.advies), "bron": dienst.bron}


# --------------------------------------------------------------------------
# 432: archieflabel — de vaste gegevens, echt opgemaakt
# --------------------------------------------------------------------------

def archieflabel(project: str, klant: str, *, datum: str | date | datetime,
                 termijn_jaren: int | None, soort: str = "bewaring") -> dict:
    """432 — Maak het archieflabel op met de vaste gegevens.

    Hierop staan altijd dezelfde dingen: het project, de klant, de datum van
    archiveren en de bewaartermijn. Is de termijn onbeperkt (`None`), dan staat er
    geen einddatum maar 'onbeperkt'. Het label is meteen een lap tekst (`tekst`) die
    afgedrukt of aan het etiket gehangen kan worden.
    """
    vanaf = _als_datum(datum)
    if termijn_jaren is None:
        termijn_tekst, bewaar_tot = "onbeperkt", None
    else:
        if termijn_jaren < 0:
            raise ArchiefError("Een bewaartermijn kan niet negatief zijn.")
        termijn_tekst = f"{termijn_jaren} jaar"
        bewaar_tot = _plus_jaren(vanaf, termijn_jaren)
    velden = {
        "project": project,
        "klant": klant,
        "datum": vanaf.isoformat(),
        "soort": soort,
        "bewaartermijn": termijn_tekst,
        "bewaar_tot": bewaar_tot.isoformat() if bewaar_tot else "",
    }
    regels = [
        "ARCHIEVENVELOP",
        f"Project     : {project}",
        f"Klant       : {klant}",
        f"Soort       : {soort}",
        f"Gearchiveerd: {vanaf.isoformat()}",
        f"Bewaren     : {termijn_tekst}",
        f"Bewaren tot : {bewaar_tot.isoformat() if bewaar_tot else 'onbeperkt'}",
    ]
    label = dict(velden)
    label["tekst"] = _omlijnd(regels)
    return label


def schrijf_label(label: dict, pad: str | Path) -> Path:
    """432 — Zet een opgemaakt label als bestand neer, zodat het afgedrukt kan worden."""
    doel = Path(pad)
    doel.parent.mkdir(parents=True, exist_ok=True)
    doel.write_text(label["tekst"] + "\n", encoding="utf-8")
    return doel


# --------------------------------------------------------------------------
# 433: juridische bewaring — de bewaarplicht toetsen en uitrekenen
# --------------------------------------------------------------------------

def bewaartermijn(soort: str) -> int | None:
    """433 — De bewaartermijn in jaren voor een soort materiaal (``None`` = onbeperkt)."""
    kaal = (soort or "").strip().casefold()
    if kaal not in STANDAARD_TERMIJNEN:
        raise ArchiefError(f"Onbekende bewaarsoort '{soort}'. Bekend: "
                           + ", ".join(sorted(STANDAARD_TERMIJNEN)))
    return STANDAARD_TERMIJNEN[kaal]


def juridische_bewaarplicht(soort: str, *, vanaf: str | date | datetime,
                            nu: str | date | datetime | None = None) -> dict:
    """433 — Toets de bewaarplicht en reken uit tot welke datum bewaard moet blijven.

    Zonder einddatum (onbeperkte bewaring) meldt de functie dat er geen moment is
    waarop dit weg mag, in plaats van een verzonnen einddatum.
    """
    kaal = (soort or "").strip().casefold()
    jaren = bewaartermijn(kaal)  # gooit netjes op als de soort onbekend is
    begindatum = _als_datum(vanaf)
    vandaag = _als_datum(nu) if nu is not None else date.today()
    if jaren is None:
        return {"soort": kaal, "jaren": None, "vanaf": begindatum.isoformat(),
                "bewaar_tot": "", "mag_weg": False,
                "tekst": f"'{kaal}' wordt onbeperkt bewaard; er is geen moment waarop dit weg mag."}
    tot = _plus_jaren(begindatum, jaren)
    mag_weg = vandaag >= tot
    return {"soort": kaal, "jaren": jaren, "vanaf": begindatum.isoformat(),
            "bewaar_tot": tot.isoformat(), "mag_weg": mag_weg,
            "dagen_tot": (tot - vandaag).days,
            "tekst": (f"'{kaal}' van {begindatum.isoformat()} moet blijven tot "
                      f"{tot.isoformat()}." if not mag_weg else
                      f"'{kaal}' van {begindatum.isoformat()}: bewaartermijn verstreken op "
                      f"{tot.isoformat()}, mag weg.")}


def mag_verwijderd_worden(partij: dict, *, nu: str | date | datetime | None = None) -> dict:
    """433 — Mag deze partij weg, gegeven de bewaarplicht van zijn soort?"""
    soort = partij.get("soort")
    begin = partij.get("archiefdatum") or partij.get("datum")
    if not soort or not begin:
        return {"soort": soort, "mag_weg": False,
                "tekst": "Zonder soort en begindatum is de bewaarplicht niet te toetsen."}
    return juridische_bewaarplicht(soort, vanaf=begin, nu=nu)


# --------------------------------------------------------------------------
# 434: einde-project archivering — netjes afsluiten
# --------------------------------------------------------------------------

def einde_project_controle(project: dict) -> dict:
    """434 — Kijk na of alles er is voordat een project het archief in mag.

    `project` draagt per punt een ja/nee onder zijn eigen sleutel of onder
    `aanwezig`. Een noodzakelijk punt dat nog openstaat houdt het project tegen:
    een dossier dichtmaken waarin de eindfactuur nog niet verstuurd is, maakt het
    onvindbaar wat je later juist nodig hebt.
    """
    aanwezig = project.get("aanwezig", {})
    punten, ontbreekt, open_ = [], [], []
    for sleutel, omschrijving, noodzakelijk in EINDE_PROJECT_PUNTEN:
        gedaan = bool(aanwezig.get(sleutel, project.get(sleutel, False)))
        punten.append({"sleutel": sleutel, "punt": omschrijving,
                       "gedaan": gedaan, "noodzakelijk": noodzakelijk})
        if not gedaan:
            open_.append(omschrijving)
            if noodzakelijk:
                ontbreekt.append(sleutel)
    return {"punten": punten, "ontbreekt": ontbreekt, "open": open_,
            "klaar": not ontbreekt,
            "tekst": ("Alles is er: het project mag het archief in." if not ontbreekt else
                      f"Het project kan nog niet dicht: {len(ontbreekt)} noodzakelijk punt(en) "
                      "staan open.")}


def einde_project_archivering(project: dict, *, klant: str = "",
                              bestemming: str = "", archief: Cloudarchief | None = None,
                              nu: datetime | None = None) -> dict:
    """434 — Sluit een project af: keur na en maak op wat er gearchiveerd wordt.

    Zolang een noodzakelijk punt openstaat wordt er niets opgemaakt: geen label en
    geen opdracht. Is alles er, dan komen het label en de archiefopdracht mee.
    """
    projectnaam = str(project.get("project") or project.get("naam") or "")
    controle = einde_project_controle(project)
    if not controle["klaar"]:
        return {"klaar": False, "controle": controle, "label": None, "opdracht": None,
                "tekst": f"'{projectnaam}' wordt niet afgesloten: "
                         + ", ".join(controle["ontbreekt"]) + " staat nog open."}
    datum = project.get("datum") or project.get("archiefdatum")
    label = archieflabel(projectnaam or "zonder naam", klant, datum=datum or datetime.now(),
                         termijn_jaren=project.get("termijn_jaren", 5),
                         soort=project.get("soort", "projectdossier"))
    opdracht = bouw_archiefopdracht(project, bestemming=bestemming, archief=archief, nu=nu)
    return {"klaar": True, "controle": controle, "label": label, "opdracht": opdracht,
            "tekst": f"'{projectnaam}' is compleet: label opgemaakt en opdracht klaargezet."}


# --------------------------------------------------------------------------
# 437: archiefrapport — wat er in het archief staat
# --------------------------------------------------------------------------

def archiefrapport(partijen: list[dict], *, nu: str | date | datetime | None = None) -> dict:
    """437 — Een rapport op grond van wat er in het archief staat.

    Telt de partijen, de totale grootte, de verdeling per soort en welke partijen
    hun bewaartermijn al voorbij zijn.
    """
    vandaag = _als_datum(nu) if nu is not None else date.today()
    per_soort: dict[str, int] = {}
    grootte_per_soort: dict[str, int] = {}
    verlopen, onbeperkt = [], []
    totaal = 0
    for partij in partijen:
        soort = str(partij.get("soort") or "onbekend")
        per_soort[soort] = per_soort.get(soort, 0) + 1
        grootte = int(partij.get("grootte", 0))
        grootte_per_soort[soort] = grootte_per_soort.get(soort, 0) + grootte
        totaal += grootte
        naam = partij.get("project") or partij.get("sleutel") or "?"
        tot = partij.get("bewaar_tot")
        if not tot:
            onbeperkt.append(naam)
        elif _als_datum(tot) <= vandaag:
            verlopen.append(naam)
    return {
        "aantal": len(partijen),
        "grootte": totaal,
        "gigabyte": round(totaal / 1000 ** 3, 3),
        "per_soort": dict(sorted(per_soort.items())),
        "grootte_per_soort": dict(sorted(grootte_per_soort.items())),
        "verlopen": verlopen,
        "onbeperkt": onbeperkt,
        "tekst": (f"{len(partijen)} partij(en), {round(totaal / 1000 ** 3, 3)} GB; "
                  f"{len(verlopen)} verlopen, {len(onbeperkt)} onbeperkt."),
    }


# --------------------------------------------------------------------------
# 438: archiefmelding — zeggen wat er aan de hand is
# --------------------------------------------------------------------------

def archiefmelding(partijen: list[dict], *, nu: str | date | datetime | None = None,
                   waarschuw_binnen_dagen: int = 90) -> dict:
    """438 — Een melding op grond van wat er in het archief staat.

    Meldt wat verlopen is (weg mag of weg had gemoeten) en wat binnen de
    waarschuwingstermijn aan zijn eind komt, zodat het niet stilzwijgend blijft
    staan.
    """
    vandaag = _als_datum(nu) if nu is not None else date.today()
    grens = vandaag + timedelta(days=waarschuw_binnen_dagen)
    verlopen, bijna = [], []
    for partij in partijen:
        tot = partij.get("bewaar_tot")
        if not tot:
            continue  # onbeperkt bewaard: nooit verlopen, dus geen melding
        naam = partij.get("project") or partij.get("sleutel") or "?"
        einddatum = _als_datum(tot)
        if einddatum <= vandaag:
            verlopen.append({"project": naam, "bewaar_tot": einddatum.isoformat()})
        elif einddatum <= grens:
            bijna.append({"project": naam, "bewaar_tot": einddatum.isoformat(),
                          "dagen_tot": (einddatum - vandaag).days})
    dringend = bool(verlopen) or bool(bijna)
    if not dringend:
        tekst = "Niets aan de hand in het archief: geen verlopen en geen aflopende termijnen."
    else:
        stukken = []
        if verlopen:
            stukken.append(f"{len(verlopen)} partij(en) voorbij de bewaartermijn")
        if bijna:
            stukken.append(f"{len(bijna)} binnen {waarschuw_binnen_dagen} dagen aan hun eind")
        tekst = "Let op: " + " en ".join(stukken) + "."
    return {"verlopen": verlopen, "bijna_verlopen": bijna, "dringend": dringend, "tekst": tekst}


# --------------------------------------------------------------------------
# 439: archiefruimte — bijhouden en waarschuwen
# --------------------------------------------------------------------------

def archiefruimte(gebruikt: int, capaciteit: int, *, waarschuw_drempel: float = 0.8,
                  kritiek_drempel: float = 0.95) -> dict:
    """439 — Houd de ruimte van het archief bij en waarschuw als het vol raakt.

    Geeft de vrije ruimte, het gebruikte deel en een stand (``ruim``, ``waarschuwen``
    of ``kritiek``). Een capaciteit van nul of minder is geen ruimte om te bewaken.
    """
    if capaciteit <= 0:
        raise ArchiefError("De capaciteit van het archief moet groter dan nul zijn.")
    deel = gebruikt / capaciteit
    vrij = capaciteit - gebruikt
    if deel >= kritiek_drempel:
        stand = "kritiek"
    elif deel >= waarschuw_drempel:
        stand = "waarschuwen"
    else:
        stand = "ruim"
    if stand == "ruim":
        tekst = f"Ruim voldoende: {round(deel * 100, 1)}% in gebruik."
    elif stand == "waarschuwen":
        tekst = (f"Bijna vol: {round(deel * 100, 1)}% in gebruik — ruimte bijmaken of "
                 "opruimen voordat het schreeuwt.")
    else:
        tekst = (f"Kritiek: {round(deel * 100, 1)}% in gebruik, nog maar {max(vrij, 0)} bytes "
                 "vrij — nu ingrijpen.")
    return {"gebruikt": gebruikt, "capaciteit": capaciteit, "vrij": max(vrij, 0),
            "deel": round(deel, 4), "stand": stand, "tekst": tekst}


# --------------------------------------------------------------------------
# 440: archiefbeleid — de termijnen per soort, en de toets erop
# --------------------------------------------------------------------------

class Archiefbeleid:
    """440 — Het archiefbeleid: de termijnen per soort materiaal, met de toets.

    Het beleid is een tabel van soort naar bewaartermijn in jaren (``None`` =
    onbeperkt). Op grond daarvan kan van een partij getoetst worden of die eraan
    voldoet: staat er een bewaartermijn en is die nog niet verstreken, dan hoort de
    partij te blijven.
    """

    def __init__(self, termijnen: dict[str, int | None] | None = None):
        self.termijnen: dict[str, int | None] = dict(termijnen if termijnen is not None
                                                     else STANDAARD_TERMIJNEN)

    def termijn(self, soort: str) -> int | None:
        """De termijn in jaren voor een soort, of ``None`` als die niet vastligt."""
        return self.termijnen.get((soort or "").strip().casefold())

    def vastleggen(self, soort: str, jaren: int | None) -> dict:
        """Leg de termijn voor een soort vast (of verander die)."""
        if jaren is not None and jaren < 0:
            raise ArchiefError("Een bewaartermijn kan niet negatief zijn.")
        self.termijnen[(soort or "").strip().casefold()] = jaren
        return {"soort": soort, "jaren": jaren,
                "tekst": f"Termijn voor '{soort}' staat op "
                         + ("onbeperkt" if jaren is None else f"{jaren} jaar") + "."}

    def toets(self, partij: dict, *, nu: str | date | datetime | None = None) -> dict:
        """Toets of een partij voldoet aan het beleid.

        Voldoet betekent hier: het materiaal mag nog niet weg volgens zijn termijn.
        Staat de soort niet in het beleid, dan is er niets vastgelegd en voldoet de
        partij niet — dat wordt gezegd in plaats van stilzwijgend goedgekeurd.
        """
        soort = str(partij.get("soort") or "").strip().casefold()
        if soort not in self.termijnen:
            return {"soort": partij.get("soort"), "beleid": None, "voldoet": False,
                    "tekst": f"Geen termijn vastgelegd voor '{partij.get('soort')}'."}
        jaren = self.termijnen[soort]
        begin = partij.get("archiefdatum") or partij.get("datum")
        if jaren is None or not begin:
            return {"soort": soort, "beleid": jaren, "voldoet": True, "bewaar_tot": "",
                    "tekst": (f"'{soort}' wordt onbeperkt bewaard."
                              if jaren is None else
                              "Zonder begindatum niet te toetsen; voor de zekerheid bewaren.")}
        vandaag = _als_datum(nu) if nu is not None else date.today()
        tot = _plus_jaren(_als_datum(begin), jaren)
        voldoet = vandaag < tot
        return {"soort": soort, "beleid": jaren, "voldoet": voldoet,
                "bewaar_tot": tot.isoformat(),
                "tekst": (f"'{soort}': voldoet, bewaren tot {tot.isoformat()}."
                          if voldoet else
                          f"'{soort}': voldoet niet, termijn verstreken op {tot.isoformat()}.")}

    def tabel(self) -> list[str]:
        """De vastgelegde termijnen als regels voor op de opdrachtregel."""
        return [f"{soort:<18}{'onbeperkt' if jaren is None else f'{jaren} jaar'}"
                for soort, jaren in sorted(self.termijnen.items())]


# --------------------------------------------------------------------------
# beschrijving voor op de opdrachtregel
# --------------------------------------------------------------------------

#: De acht opties van groep V met de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str, str], ...] = (
    (422, "Cloudarchief", "bouw_archiefopdracht", "opdracht naar de cloud, met wat er al staat"),
    (432, "Archieflabel", "archieflabel", "etiket met project, klant, datum en termijn"),
    (433, "Juridische bewaring", "juridische_bewaarplicht", "toetst de plicht en rekent de einddatum uit"),
    (434, "Einde-project archivering", "einde_project_archivering", "sluit af na controle of alles er is"),
    (437, "Archiefrapport", "archiefrapport", "vertelt wat er in het archief staat"),
    (438, "Archiefmelding", "archiefmelding", "meldt wat verlopen is of bijna afloopt"),
    (439, "Archiefruimte", "archiefruimte", "houdt de ruimte bij en waarschuwt als het vol raakt"),
    (440, "Archiefbeleid", "Archiefbeleid.toets", "termijnen per soort, en de toets erop"),
)


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel."""
    regels = ["Archivering en bewaring (500-boek 422-440)", "",
              f"{'OPTIE':<6}{'ONDERDEEL':<30}{'FUNCTIE':<28}WAT HET DOET"]
    for optie, titel, functie, uitleg in OPTIES:
        regels.append(f"{optie:<6}{titel:<30}{functie:<28}{uitleg}")
    regels += ["", "Standaard bewaartermijnen per soort:"]
    regels += [f"  {regel}" for regel in Archiefbeleid().tabel()]
    return "\n".join(regels)
