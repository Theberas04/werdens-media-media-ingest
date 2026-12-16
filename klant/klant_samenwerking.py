"""Klant, samenwerking en goedkeuring: groep K van het 250-boek (opties 172-187).

Deze module gaat over de relatie met de klant rond een inname: wat staat er voor
hem klaar, wat keurt hij goed, wat merkt hij op, hoe is het afgesproken, en hoe
blijft dat allemaal vast te leggen.

Wat al elders staat, wordt hier niet nagebouwd maar aangeroepen — op dezelfde
manier als `onderhoud.py` dat met `drive_health` doet, zodat er één waarheid is:

* de **serviceafspraken** (181) leunen op `contracten.responstijden`, waar de
  responstijd al netjes gemeten wordt;
* de **kosten per productie** (179) komen uit `tarieven.bereken_kosten`, zodat er
  maar één prijslijst is om te onderhouden;
* de pagina **per geleverde kopie** — met de controlewaarde per bestand — staat
  in `klantportaal.py`; het portaal hier (172) is het overzicht daarboven: wat er
  in één blik klaarstaat voor deze klant.

Nieuw is de kant die daar nog niet zat: goedkeuringen vastleggen met wie en
wanneer (173), opmerkingen per tijdcode registreren en terugvinden (174),
leveringsafspraken en voorrang per klant (175, 176), de klantgeschiedenis (177),
contactpersonen (178), feedback (182), de gedeelde statuspagina (183), de melding
aan de klant (184), en de afscherming van gevoelig materiaal met een
geheimhoudingsbevestiging (185, 186) en klantspecifieke naamgeving (187).

De PDF's komen uit `simple_pdf`. Er wordt alleen geschreven in de map of op het
pad dat de aanroeper opgeeft; er wordt niets bijgehouden en niets verzonnen.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from pathlib import Path

from klant import contracten
from klant import tarieven
from naslag.simple_pdf import PdfDocument

#: De opties van groep K met titel en de functie of klasse die het werk doet.
#: Alleen de opties die nog niet `af` waren; 180 (klaarzetten voor facturatie)
#: is eerder gebouwd en komt hier niet terug.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (172, "Klantportaal", "klantportaal"),
    (173, "Goedkeuring door de klant", "Klantgoedkeuring"),
    (174, "Opmerkingen van de klant", "Klantopmerkingen"),
    (175, "Leveringsafspraken", "leveringsafspraken_per_klant"),
    (176, "Voorrang per klant", "voorrang_per_klant"),
    (177, "Klantgeschiedenis", "klantgeschiedenis"),
    (178, "Contactpersonen", "contactpersonen"),
    (179, "Kosten zichtbaar maken", "kosten_per_productie"),
    (181, "Serviceafspraken", "serviceafspraken_per_klant"),
    (182, "Klantfeedback", "klantfeedback"),
    (183, "Gedeelde statuspagina", "statuspagina"),
    (184, "Melding naar de klant", "melding_naar_klant"),
    (185, "Vertrouwelijkheid per productie", "vertrouwelijkheid"),
    (186, "Geheimhoudingsbevestiging", "geheimhoudingsbevestiging"),
    (187, "Klantspecifieke naamgeving", "klantspecifieke_naamgeving"),
)

#: De manieren waarop materiaal bij de klant kan komen.
LEVERWIJZEN = ("schijf", "upload", "netwerk")

#: De niveaus van vertrouwelijkheid, van open naar afgeschermd.
VERTROUWELIJKHEIDSNIVEAUS = ("openbaar", "intern", "vertrouwelijk", "geheim")


# --------------------------------------------------------------------------
# gedeelde hulpjes
# --------------------------------------------------------------------------

def _vandaag() -> str:
    """Het huidige moment als d-m-jjjj uu:mm."""
    return datetime.now().astimezone().strftime("%d-%m-%Y %H:%M")


def _omvang(aantal: object) -> str:
    """Bytes leesbaar maken in dezelfde stijl als de rest van de software."""
    waarde = float(aantal or 0)
    for eenheid in ("B", "kB", "MB", "GB", "TB", "PB"):
        if waarde < 1024 or eenheid == "PB":
            return f"{int(waarde)} B" if eenheid == "B" else f"{waarde:.1f} {eenheid}"
        waarde /= 1024
    return f"{waarde:.1f} PB"


def _euro(bedrag: float) -> str:
    """Een bedrag als leesbare euro-tekst met twee decimalen."""
    return f"€ {round(bedrag, 2):.2f}"


def _veilig(tekst: object) -> str:
    """Zet tekst om naar HTML zonder dat een bestandsnaam iets kan uitvoeren."""
    return (str(tekst if tekst is not None else "")
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def _schrijf_html(pad: str | Path, inhoud: str) -> Path:
    """Schrijf een zelfstandige HTML-pagina weg, zonder internet of script."""
    bestemming = Path(pad)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    bestemming.write_text(inhoud, encoding="utf-8")
    return bestemming


def _bijschrijven(pad: str | Path, regel: dict) -> Path:
    """Schrijf één JSON-regel bij een logbestand.

    Eindigt het bestand niet op een nieuwe regel (bijvoorbeeld omdat een vorige
    schrijfactie werd afgebroken), zet die er dan eerst neer: anders plakt de
    nieuwe regel aan het halve record vast en gaan ze allebei verloren.
    """
    pad = Path(pad)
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
    return pad


def _lees_jsonl(pad: str | Path) -> list[dict]:
    """Lees een JSON-regelbestand; een half geschreven regel mag de rest niet breken."""
    pad = Path(pad)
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


def _tc_seconden(tijdcode: str, *, fps: float = 25.0) -> float:
    """Zet een tijdcode 'uu:mm:ss' of 'uu:mm:ss:ff' om in seconden.

    Het beelddeel (ff) telt mee met het opgegeven aantal beelden per seconde;
    staat dat er niet bij, dan zijn het hele seconden.
    """
    delen = [int(stuk) for stuk in str(tijdcode).strip().split(":")]
    if len(delen) == 4:
        uur, minuut, seconde, beelden = delen
        return uur * 3600 + minuut * 60 + seconde + beelden / max(fps, 1.0)
    if len(delen) == 3:
        uur, minuut, seconde = delen
        return uur * 3600 + minuut * 60 + seconde
    if len(delen) == 2:
        minuut, seconde = delen
        return minuut * 60 + seconde
    raise ValueError(f"Onbekende tijdcode: {tijdcode!r}")


# --------------------------------------------------------------------------
# 172: het klantportaal — een overzicht van wat er klaarstaat
# --------------------------------------------------------------------------

def klantportaal(klant: str, producties: list[dict], pad: str | Path, *,
                 organisatie: str = "Werdens Media") -> Path:
    """172 — Eén pagina waarop de klant in een blik ziet wat er klaarstaat.

    `producties` zijn regels met `naam`, `status` (bijvoorbeeld 'klaar',
    'onderweg' of 'in behandeling'), `kaarten` en `bytes`. De pagina werkt
    zonder internet en zonder javascript; de pagina *per geleverde kopie* met de
    controlewaarde per bestand staat in `klantportaal.py`.
    """
    rijen, klaar = [], 0
    for productie in producties:
        naam = str(productie.get("naam") or productie.get("productie") or "-")
        status = str(productie.get("status") or "in behandeling")
        gereed = status.strip().lower() in ("klaar", "gereed", "geleverd", "af")
        klaar += 1 if gereed else 0
        rijen.append(
            "      <tr><td>{naam}</td><td>{status}</td><td class=\"aantal\">{kaarten}</td>"
            "<td class=\"aantal\">{omvang}</td></tr>".format(
                naam=_veilig(naam), status=_veilig(status),
                kaarten=_veilig(productie.get("kaarten") or 0),
                omvang=_veilig(_omvang(productie.get("bytes")))))
    inhoud = """<!DOCTYPE html>
<html lang="nl">
<head>
<meta charset="utf-8">
<title>Klantportaal {klant} — {organisatie}</title>
<style>
  body {{ font-family: "Segoe UI", Calibri, sans-serif; color: #1d2634; margin: 0; padding: 32px; background: #f4f7fb; }}
  .kaart {{ background: #fff; border: 1px solid #d9e2ec; border-radius: 10px; padding: 28px; max-width: 880px; margin: 0 auto; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; }}
  .kop {{ color: #55657f; font-size: 13px; letter-spacing: .08em; text-transform: uppercase; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 13px; margin-top: 14px; }}
  th, td {{ text-align: left; padding: 7px 9px; border-bottom: 1px solid #e6ecf3; }}
  th {{ background: #f0f5fa; font-size: 11px; text-transform: uppercase; }}
  .aantal {{ text-align: right; }}
  .voet {{ color: #55657f; font-size: 11px; margin-top: 18px; }}
</style>
</head>
<body>
  <div class="kaart">
    <div class="kop">{organisatie} · klantportaal</div>
    <h1>{klant}</h1>
    <p>{klaar} van {aantal} productie(s) staan klaar. Hieronder staat wat er al klaar
    is en wat nog loopt.</p>
    <table>
      <tr><th>Productie</th><th>Status</th><th>Kaarten</th><th>Omvang</th></tr>
{rijen}
    </table>
    <div class="voet">Deze pagina werkt zonder internet. Vraag het detail per kopie op
    als je de bestanden per stuk wilt nakijken.</div>
  </div>
</body>
</html>
""".format(organisatie=_veilig(organisatie), klant=_veilig(klant or "opdrachtgever"),
           klaar=klaar, aantal=len(producties), rijen="\n".join(rijen))
    return _schrijf_html(pad, inhoud)


# --------------------------------------------------------------------------
# 173: goedkeuring door de klant, met wie en wanneer
# --------------------------------------------------------------------------

class Klantgoedkeuring:
    """173 — Een register dat bijhoudt wie wanneer een productie goedkeurde.

    Elke handeling (goedkeuren of intrekken) is één regel met datum, wie en een
    opmerking, als JSON-regels bijgeschreven. Een half geschreven regel kan de
    rest niet onleesbaar maken. De laatste regel per productie bepaalt de stand.
    """

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def keur_goed(self, productie: str, wie: str, *, wanneer: datetime | None = None,
                  opmerking: str = "") -> dict:
        """Leg vast dat `wie` deze productie heeft goedgekeurd."""
        regel = {"productie": str(productie), "actie": "goedgekeurd", "wie": str(wie),
                 "wanneer": (wanneer or datetime.now()).isoformat(timespec="seconds"),
                 "opmerking": opmerking}
        _bijschrijven(self.pad, regel)
        return regel

    def trek_in(self, productie: str, wie: str, *, wanneer: datetime | None = None,
                reden: str = "") -> dict:
        """Leg vast dat de goedkeuring is ingetrokken, met de reden erbij."""
        regel = {"productie": str(productie), "actie": "ingetrokken", "wie": str(wie),
                 "wanneer": (wanneer or datetime.now()).isoformat(timespec="seconds"),
                 "opmerking": reden}
        _bijschrijven(self.pad, regel)
        return regel

    def regels(self) -> list[dict]:
        """Alle vastgelegde handelingen, in de volgorde waarin ze zijn gedaan."""
        return _lees_jsonl(self.pad)

    def status(self, productie: str) -> dict:
        """De stand van één productie: goedgekeurd, en zo ja door wie en wanneer."""
        regels = [r for r in self.regels() if r.get("productie") == str(productie)]
        if not regels:
            return {"productie": str(productie), "goedgekeurd": False, "wie": None,
                    "wanneer": None, "aantal": 0,
                    "tekst": f"Voor {productie} is nog geen goedkeuring vastgelegd."}
        laatste = max(regels, key=lambda r: r.get("wanneer", ""))
        goedgekeurd = laatste.get("actie") == "goedgekeurd"
        return {"productie": str(productie), "goedgekeurd": goedgekeurd,
                "wie": laatste.get("wie"), "wanneer": laatste.get("wanneer"),
                "aantal": len(regels),
                "tekst": (f"{productie} is goedgekeurd door {laatste.get('wie')} "
                          f"op {laatste.get('wanneer')}." if goedgekeurd else
                          f"De goedkeuring van {productie} is ingetrokken door "
                          f"{laatste.get('wie')} op {laatste.get('wanneer')}.")}

    def per_productie(self) -> dict[str, dict]:
        """De stand van elke productie waar iets over is vastgelegd."""
        namen = sorted({r.get("productie") for r in self.regels() if r.get("productie")})
        return {naam: self.status(naam) for naam in namen}


def goedkeuringsbewijs(register: Klantgoedkeuring | list[dict], productie: str,
                       pad: str | Path, *, klant: str = "") -> Path:
    """173 — Een goedkeuringsbewijs als PDF, op te bergen bij de oplevering.

    `register` mag een `Klantgoedkeuring` zijn of een lijst regels. Het bewijs
    toont alle handelingen rond deze productie met wie en wanneer, en of de stand
    nu goedgekeurd is.
    """
    regels = register.regels() if isinstance(register, Klantgoedkeuring) else list(register)
    regels = [r for r in regels if r.get("productie") == str(productie)]
    document = PdfDocument(titel="Goedkeuringsbewijs")
    document.kop("Goedkeuringsbewijs")
    document.regel(f"Werdens Media · {_vandaag()}", grootte=9)
    document.lijn()
    document.regel(f"Klant: {klant or '-'}   Productie: {productie or '-'}",
                   grootte=10, vet=True)
    document.ruimte(4)
    document.tabel(
        ["Wanneer", "Wie", "Handeling", "Opmerking"],
        [[str(r.get("wanneer") or "-"), str(r.get("wie") or "-"),
          str(r.get("actie") or "-"), str(r.get("opmerking") or "")] for r in regels],
        breedtes=[130.0, 110.0, 100.0, 143.0], grootte=9)
    document.ruimte(6)
    if regels:
        laatste = max(regels, key=lambda r: r.get("wanneer", ""))
        document.regel(f"Stand: {laatste.get('actie')} door {laatste.get('wie')}",
                       grootte=9.5, vet=True)
    else:
        document.regel("Er is nog geen goedkeuring vastgelegd.", grootte=9.5)
    document.ruimte(10)
    document.alinea("Dit bewijs hoort bij de oplevering van deze productie en is "
                    "opgesteld uit de vastgelegde goedkeuringen.", grootte=9)
    return document.opslaan(pad)


# --------------------------------------------------------------------------
# 174: opmerkingen van de klant, per tijdcode
# --------------------------------------------------------------------------

class Klantopmerkingen:
    """174 — Opmerkingen van de klant per clip en per tijdcode vastleggen.

    Elke opmerking hoort bij een clip en een tijdcode ('uu:mm:ss' of
    'uu:mm:ss:ff'); de klasse schrijft ze weg als JSON-regels en kan ze per clip
    en per tijdvak terugvinden, op tijdcode gesorteerd.
    """

    def __init__(self, pad: str | Path, *, fps: float = 25.0):
        self.pad = Path(pad)
        self.fps = fps

    def noteer(self, clip: str, tijdcode: str, tekst: str, wie: str, *,
               wanneer: datetime | None = None, productie: str = "") -> dict:
        """Leg één opmerking vast; de tijdcode wordt meteen in seconden omgezet."""
        seconden = _tc_seconden(tijdcode, fps=self.fps)
        regel = {"clip": str(clip), "tijdcode": str(tijdcode), "seconden": round(seconden, 3),
                 "tekst": str(tekst), "wie": str(wie), "productie": str(productie),
                 "wanneer": (wanneer or datetime.now()).isoformat(timespec="seconds")}
        _bijschrijven(self.pad, regel)
        return regel

    def regels(self) -> list[dict]:
        """Alle opmerkingen, in de volgorde waarin ze zijn vastgelegd."""
        return _lees_jsonl(self.pad)

    def bij_clip(self, clip: str) -> list[dict]:
        """Alle opmerkingen bij één clip, op tijdcode gesorteerd."""
        regels = [r for r in self.regels() if r.get("clip") == str(clip)]
        return sorted(regels, key=lambda r: r.get("seconden", 0.0))

    def tussen(self, clip: str, van_tijdcode: str, tot_tijdcode: str) -> list[dict]:
        """De opmerkingen bij één clip binnen een tijdvak [van, tot)."""
        van = _tc_seconden(van_tijdcode, fps=self.fps)
        tot = _tc_seconden(tot_tijdcode, fps=self.fps)
        return [r for r in self.bij_clip(clip) if van <= r.get("seconden", 0.0) < tot]

    def per_clip(self) -> dict[str, int]:
        """Hoeveel opmerkingen er per clip zijn vastgelegd."""
        uit: dict[str, int] = {}
        for regel in self.regels():
            clip = str(regel.get("clip") or "-")
            uit[clip] = uit.get(clip, 0) + 1
        return dict(sorted(uit.items()))


# --------------------------------------------------------------------------
# 175: leveringsafspraken per klant
# --------------------------------------------------------------------------

def leveringsafspraken_per_klant(klanten: list[dict]) -> dict:
    """175 — Per klant hoe materiaal wordt aangeleverd, en aan wie.

    Elke klant is een regel met `naam`, `wijze` (schijf, upload of netwerk),
    `doel` (pad, share of adres) en `termijn_dagen` (de afspraak hoe lang het
    mag duren). Een onbekende wijze wordt gemeld in plaats van stil aangenomen.
    """
    per_klant, ongeldig = {}, []
    for klant in klanten:
        naam = str(klant.get("naam") or "?")
        wijze = str(klant.get("wijze") or "").strip().lower()
        doel = str(klant.get("doel") or "")
        termijn = klant.get("termijn_dagen")
        try:
            termijn = int(termijn) if termijn is not None else None
        except (TypeError, ValueError):
            termijn = None
        geldig = wijze in LEVERWIJZEN
        if not geldig:
            ongeldig.append(naam)
        per_klant[naam] = {"wijze": wijze, "doel": doel, "termijn_dagen": termijn,
                           "geldig": geldig, "van": str(klant.get("van") or ""),
                           "naar": str(klant.get("naar") or naam)}
    return {"per_klant": per_klant, "ongeldig": ongeldig, "wijzen": list(LEVERWIJZEN),
            "tekst": (f"{len(per_klant)} leveringsafspra(a)k(en) vastgelegd"
                      + (f"; onbekende wijze bij: {', '.join(ongeldig)}." if ongeldig
                         else "; elke wijze is bekend."))}


# --------------------------------------------------------------------------
# 176: voorrang per klant
# --------------------------------------------------------------------------

def voorrang_per_klant(producties: list[dict]) -> dict:
    """176 — Zet spoedopdrachten vooraan in de rij.

    Elke productie is een regel met `naam`, `klant`, `spoed` (waar/onwaar) en
    `aangevraagd` (jjjj-mm-dd). De volgorde laat spoed voorgaan en zet binnen
    spoed en binnen de rest de oudste aanvraag voorop.
    """
    verrijkt = []
    for index, productie in enumerate(producties):
        verrijkt.append({
            "naam": str(productie.get("naam") or productie.get("productie") or "-"),
            "klant": str(productie.get("klant") or "-"),
            "spoed": bool(productie.get("spoed")),
            "aangevraagd": str(productie.get("aangevraagd") or ""),
            "_volgorde": index,
        })
    verrijkt.sort(key=lambda r: (not r["spoed"], r["aangevraagd"], r["_volgorde"]))
    volgorde = [{"positie": nummer, "naam": r["naam"], "klant": r["klant"],
                 "spoed": r["spoed"], "aangevraagd": r["aangevraagd"]}
                for nummer, r in enumerate(verrijkt, start=1)]
    spoed = [r["naam"] for r in verrijkt if r["spoed"]]
    return {"volgorde": volgorde, "spoed_vooraan": spoed,
            "tekst": (f"{len(volgorde)} productie(s) op volgorde"
                      + (f"; spoed vooraan: {', '.join(spoed)}." if spoed
                         else "; geen spoedopdrachten."))}


# --------------------------------------------------------------------------
# 177: klantgeschiedenis
# --------------------------------------------------------------------------

def klantgeschiedenis(leveringen: list[dict]) -> dict:
    """177 — Wat er eerder aan een klant is geleverd, en hoe dat ging.

    Elke levering is een regel met `klant`, `datum` (jjjj-mm-dd), `bytes` en
    `kaarten`. Per klant worden het aantal leveringen, de totale omvang, de
    eerste en laatste leverdatum en het gemiddelde per levering uitgerekend.
    """
    per_klant: dict[str, dict] = {}
    for levering in leveringen:
        klant = str(levering.get("klant") or "?")
        gegevens = per_klant.setdefault(klant, {"aantal": 0, "bytes": 0, "kaarten": 0,
                                                "datums": []})
        gegevens["aantal"] += 1
        gegevens["bytes"] += int(levering.get("bytes") or 0)
        gegevens["kaarten"] += int(levering.get("kaarten") or 0)
        datum = str(levering.get("datum") or "")
        if datum:
            gegevens["datums"].append(datum)
    uit = {}
    for klant, gegevens in sorted(per_klant.items()):
        datums = sorted(gegevens["datums"])
        gemiddelde = gegevens["bytes"] // gegevens["aantal"] if gegevens["aantal"] else 0
        uit[klant] = {"aantal": gegevens["aantal"], "bytes": gegevens["bytes"],
                      "omvang": _omvang(gegevens["bytes"]), "kaarten": gegevens["kaarten"],
                      "eerste": datums[0] if datums else None,
                      "laatste": datums[-1] if datums else None,
                      "gemiddeld_bytes": gemiddelde}
    return {"per_klant": uit,
            "tekst": (f"Geschiedenis van {len(uit)} klant(en) over "
                      f"{sum(k['aantal'] for k in uit.values())} levering(en)."
                      if uit else "Nog geen leveringen in de geschiedenis.")}


# --------------------------------------------------------------------------
# 178: contactpersonen
# --------------------------------------------------------------------------

def contactpersonen(klant: str, contacten: list[dict], *,
                    rollen: tuple[str, ...] = ("productie", "techniek", "facturatie")) -> dict:
    """178 — Wie te bellen bij vragen over een productie, per rol.

    Elke contact is een regel met `rol`, `naam` en `bereikbaar` (telefoon of
    e-mail). Een contact zonder bereikbaarheid wordt gemeld; ontbrekende rollen
    worden eveneens gemeld, zodat te zien is waar een gat zit.
    """
    per_rol: dict[str, list[dict]] = {}
    zonder_bereik: list[str] = []
    for contact in contacten:
        rol = str(contact.get("rol") or "").strip()
        naam = str(contact.get("naam") or "")
        bereikbaar = str(contact.get("bereikbaar") or "").strip()
        if not bereikbaar:
            zonder_bereik.append(naam or rol or "?")
        if rol:
            per_rol.setdefault(rol, []).append({"naam": naam, "bereikbaar": bereikbaar})
    ontbreekt = [rol for rol in rollen if rol not in per_rol]
    return {"klant": klant, "per_rol": per_rol, "ontbreekt": ontbreekt,
            "zonder_bereikbaarheid": zonder_bereik,
            "compleet": not ontbreekt and not zonder_bereik,
            "tekst": (f"Vragen over {klant or 'de klant'} gaan naar "
                      + (", ".join(f"{rol}: {per_rol[rol][0]['naam']}" for rol in rollen
                                   if rol in per_rol) or "niemand")
                      + (f"; nog zonder contact: {', '.join(ontbreekt)}" if ontbreekt else "")
                      + (f"; let op bereikbaarheid van {', '.join(zonder_bereik)}"
                         if zonder_bereik else "") + ".")}


# --------------------------------------------------------------------------
# 179: kosten zichtbaar maken per productie
# --------------------------------------------------------------------------

def kosten_per_productie(producties: list[dict], *,
                         tarieven_lijst: dict | None = None) -> dict:
    """179 — De opslag- en uploadkosten per productie, uit de prijslijst.

    Elke productie is een regel met `naam`, `terabytes`, `uren` en
    `voorrijkosten` (waar/onwaar). De berekening gebeurt door
    `tarieven.bereken_kosten`, zodat er maar één prijslijst is.
    """
    regels, totaal = [], 0.0
    for productie in producties:
        naam = str(productie.get("naam") or productie.get("productie") or "-")
        bron = tarieven.bereken_kosten(
            terabytes=float(productie.get("terabytes") or 0.0),
            uren=float(productie.get("uren") or 0.0),
            voorrijkosten=bool(productie.get("voorrijkosten")),
            tarieven=tarieven_lijst)
        totaal = round(totaal + bron["totaal"], 2)
        regels.append({"naam": naam, "klant": str(productie.get("klant") or "-"),
                       "terabytes": productie.get("terabytes") or 0.0,
                       "totaal": bron["totaal"], "bedrag": _euro(bron["totaal"]),
                       "posten": bron["posten"]})
    return {"per_productie": regels, "totaal": totaal, "totaal_tekst": _euro(totaal),
            "tekst": (f"{len(regels)} productie(s) voor samen {_euro(totaal)} aan "
                      "opslag- en uploadkosten." if regels else
                      "Geen producties om te berekenen.")}


# --------------------------------------------------------------------------
# 181: serviceafspraken per klant (responstijd), op contracten.py
# --------------------------------------------------------------------------

def serviceafspraken_per_klant(klanten: list[dict], *,
                               nu: datetime | None = None) -> dict:
    """181 — Responstijd en beschikbaarheid per klant, met de toets erbij.

    Elke klant is een regel met `naam`, `responstijd_uren`, `beschikbaarheid`
    (bijvoorbeeld 'kantooruren'), `aanvraag` en optioneel `reactie` (ISO-moment).
    De meting zelf gebeurt door `contracten.responstijden`, zodat er één waarheid
    is; zonder reactie wordt aan `nu` getoetst.
    """
    per_klant, te_laat = {}, []
    for klant in klanten:
        naam = str(klant.get("naam") or "?")
        afspraak = float(klant.get("responstijd_uren") or 0.0)
        aanvraag = datetime.fromisoformat(str(klant["aanvraag"]))
        reactie_ruw = klant.get("reactie")
        reactie = datetime.fromisoformat(str(reactie_ruw)) if reactie_ruw else None
        meting = contracten.responstijden(afspraak, aanvraag, reactie, nu=nu)
        if meting["te_laat"]:
            te_laat.append(naam)
        per_klant[naam] = {"responstijd_uren": afspraak,
                           "beschikbaarheid": str(klant.get("beschikbaarheid") or ""),
                           "binnen_tijd": meting["binnen_tijd"],
                           "verstreken_uren": meting["verstreken_uren"],
                           "tekst": meting["tekst"]}
    return {"per_klant": per_klant, "te_laat": te_laat,
            "tekst": ("Alle reactietijden zijn gehaald." if not te_laat else
                      "Buiten de afspraak: " + ", ".join(te_laat) + ".")}


# --------------------------------------------------------------------------
# 182: klantfeedback
# --------------------------------------------------------------------------

def klantfeedback(beoordelingen: list[dict]) -> dict:
    """182 — Een korte beoordeling na een levering, verzameld per klant.

    Elke beoordeling is een regel met `klant`, `cijfer` (1 tot 5) en optioneel
    `datum` en `opmerking`. Per klant wordt het gemiddelde uitgerekend; ook het
    totaal en de verdeling over de cijfers komen eruit. Onmogelijke cijfers worden
    geweigerd in plaats van meegerekend.
    """
    per_klant: dict[str, list[float]] = {}
    verdeling = {n: 0 for n in range(1, 6)}
    for beoordeling in beoordelingen:
        cijfer = beoordeling.get("cijfer")
        if not isinstance(cijfer, (int, float)) or not 1 <= cijfer <= 5:
            raise ValueError(f"Cijfer hoort tussen 1 en 5 te liggen, niet {cijfer!r}.")
        cijfer = float(cijfer)
        klant = str(beoordeling.get("klant") or "?")
        per_klant.setdefault(klant, []).append(cijfer)
        verdeling[int(round(cijfer))] += 1
    alle = [c for lijst in per_klant.values() for c in lijst]
    gemiddelde = round(sum(alle) / len(alle), 2) if alle else None
    per_klant_uit = {klant: {"aantal": len(lijst), "gemiddelde": round(sum(lijst) / len(lijst), 2)}
                     for klant, lijst in sorted(per_klant.items())}
    return {"per_klant": per_klant_uit, "gemiddelde": gemiddelde, "aantal": len(alle),
            "verdeling": verdeling,
            "tekst": (f"{len(alle)} beoordeling(en), gemiddeld {gemiddelde}."
                      if alle else "Nog geen beoordelingen.")}


# --------------------------------------------------------------------------
# 183: de gedeelde statuspagina
# --------------------------------------------------------------------------

def statuspagina(productie: dict, pad: str | Path, *,
                 organisatie: str = "Werdens Media") -> Path:
    """183 — Een zelfstandige statuspagina die de klant zonder software opent.

    `productie` heeft `naam`, `klant`, `datum` en `stappen` (regels met `stap` en
    `gedaan`). De pagina toont de voortgang als een afvinklijst en rekent het
    percentage uit; ze werkt zonder internet, script of extern beeldbestand.
    """
    stappen = [s for s in (productie.get("stappen") or []) if isinstance(s, dict)]
    gedaan = sum(1 for s in stappen if s.get("gedaan"))
    percentage = round(gedaan / len(stappen) * 100) if stappen else 0
    rijen = "\n".join(
        "      <li class=\"{klasse}\">{merk}{stap}</li>".format(
            klasse="klaar" if s.get("gedaan") else "open",
            merk="&#10003; " if s.get("gedaan") else "&#9744; ",
            stap=_veilig(s.get("stap") or "-"))
        for s in stappen)
    inhoud = """<!DOCTYPE html>
<html lang="nl">
<head>
<meta charset="utf-8">
<title>Status {productie} — {organisatie}</title>
<style>
  body {{ font-family: "Segoe UI", Calibri, sans-serif; color: #1d2634; margin: 0; padding: 32px; background: #f4f7fb; }}
  .kaart {{ background: #fff; border: 1px solid #d9e2ec; border-radius: 10px; padding: 28px; max-width: 720px; margin: 0 auto; }}
  .kop {{ color: #55657f; font-size: 13px; letter-spacing: .08em; text-transform: uppercase; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; }}
  .balk {{ height: 14px; background: #e6ecf3; border-radius: 7px; overflow: hidden; margin: 14px 0; }}
  .balk span {{ display: block; height: 100%; background: #1d7a4d; width: {percentage}%; }}
  ul {{ list-style: none; padding: 0; font-size: 14px; }}
  li {{ padding: 6px 0; border-bottom: 1px solid #eef2f7; }}
  li.klaar {{ color: #1d7a4d; }} li.open {{ color: #55657f; }}
  .voet {{ color: #55657f; font-size: 11px; margin-top: 16px; }}
</style>
</head>
<body>
  <div class="kaart">
    <div class="kop">{organisatie} · status</div>
    <h1>{productie}</h1>
    <div class="kop">Klant: {klant} · {datum}</div>
    <div class="balk"><span></span></div>
    <p>{gedaan} van {aantal} stappen gereed ({percentage}%).</p>
    <ul>
{rijen}
    </ul>
    <div class="voet">Deze pagina werkt zonder internet. Ververs hem opnieuw om de
    laatste stand te zien.</div>
  </div>
</body>
</html>
""".format(percentage=percentage, organisatie=_veilig(organisatie),
           productie=_veilig(productie.get("naam") or "productie"),
           klant=_veilig(productie.get("klant") or "-"),
           datum=_veilig(productie.get("datum") or _vandaag()),
           gedaan=gedaan, aantal=len(stappen), rijen=rijen)
    return _schrijf_html(pad, inhoud)


# --------------------------------------------------------------------------
# 184: melding naar de klant
# --------------------------------------------------------------------------

def melding_naar_klant(gegevens: dict, uitmap: str | Path, *, ontvanger: str = "",
                       kanaal: str = "e-mail") -> dict:
    """184 — Zet een bericht klaar zodra een levering gereedstaat.

    Er wordt geen bericht verstuurd — de software doet geen netwerk zonder dat je
    het vraagt. In plaats daarvan komt het bericht als bestand in
    `uitmap/berichten` en wordt elke melding bijgeschreven in
    `uitmap/klantmeldingen.jsonl` met tijd, ontvanger en kanaal.
    """
    uit = Path(uitmap)
    berichten = uit / "berichten"
    berichten.mkdir(parents=True, exist_ok=True)
    klant = str(gegevens.get("klant") or "opdrachtgever")
    productie = str(gegevens.get("productie") or "-")
    onderwerp = str(gegevens.get("onderwerp") or f"Uw materiaal van {productie} staat klaar")
    tekst = str(gegevens.get("tekst") or
                f"Beste {klant},\n\nHet materiaal van {productie} staat voor u klaar. "
                "U kunt het ophalen volgens de gemaakte afspraak.\n\n"
                "Met vriendelijke groet,\nWerdens Media")
    veilige_naam = "".join(c if c.isalnum() or c in " ._-" else "_" for c in productie).strip()
    bestand = berichten / f"{veilige_naam or 'melding'}.txt"
    bestand.write_text(f"Onderwerp: {onderwerp}\nAan: {ontvanger or klant}\n\n{tekst}\n",
                       encoding="utf-8")
    moment = datetime.now().astimezone().isoformat(timespec="seconds")
    log = uit / "klantmeldingen.jsonl"
    record = {"datum": moment, "klant": klant, "productie": productie,
              "ontvanger": ontvanger or klant, "kanaal": kanaal, "onderwerp": onderwerp,
              "bestand": str(bestand)}
    _bijschrijven(log, record)
    return {"bestand": str(bestand), "log": str(log), "kanaal": kanaal,
            "onderwerp": onderwerp, "moment": moment}


# --------------------------------------------------------------------------
# 185: vertrouwelijkheid per productie
# --------------------------------------------------------------------------

def vertrouwelijkheid(productie: str, *, niveau: str = "vertrouwelijk",
                      toegestaan: tuple[str, ...] = (), vraagt: str | None = None) -> dict:
    """185 — Leg het afschermingsniveau van een productie vast, en toets toegang.

    Het niveau loopt van 'openbaar' tot 'geheim'. Alleen wie in `toegestaan`
    staat mag een afgeschermde productie inzien; bij 'openbaar' geldt de lijst
    niet. Met `vraagt` wordt gekeken of die persoon erbij mag.
    """
    niveau = str(niveau).strip().lower()
    if niveau not in VERTROUWELIJKHEIDSNIVEAUS:
        raise ValueError(f"Niveau hoort een van {', '.join(VERTROUWELIJKHEIDSNIVEAUS)} te zijn.")
    lijst = tuple(str(naam) for naam in toegestaan)
    afgeschermd = niveau != "openbaar"
    mag = True
    if vraagt is None:
        mag = None
    elif afgeschermd:
        mag = vraagt in lijst
    return {"productie": str(productie), "niveau": niveau, "afgeschermd": afgeschermd,
            "toegestaan": list(lijst), "vraagt": vraagt, "toegang": mag,
            "tekst": (f"{productie} is {niveau}." if vraagt is None else
                      (f"{vraagt} mag {productie} ({niveau}) inzien."
                       if mag else
                       f"{vraagt} mag {productie} ({niveau}) niet inzien."))}


# --------------------------------------------------------------------------
# 186: geheimhoudingsbevestiging
# --------------------------------------------------------------------------

def geheimhoudingsbevestiging(productie: str, partijen: list[str], *,
                              wie: str = "", wanneer: datetime | None = None,
                              onderwerp: str = "") -> dict:
    """186 — Leg vast dat geheimhouding is afgesproken, met een controlesom.

    Over de gesorteerde partijen, de productie, wie het vastlegde en het moment
    wordt een SHA-256-controlesom gerekend. Zo is later aantoonbaar dat de
    bevestiging niet is aangepast: één teken anders en de som klopt niet meer.
    """
    lijst = sorted(str(partij) for partij in partijen)
    moment = (wanneer or datetime.now()).isoformat(timespec="seconds")
    ruw = "\n".join([str(productie), onderwerp or "", wie or "", moment, *lijst])
    som = hashlib.sha256(ruw.encode("utf-8")).hexdigest()
    return {"productie": str(productie), "onderwerp": onderwerp, "partijen": lijst,
            "wie": wie, "wanneer": moment, "controlesom": som,
            "tekst": (f"Geheimhouding voor {productie} vastgelegd door {wie or '-'} op "
                      f"{moment} met {len(lijst)} partij(en); controlesom {som[:12]}….")}


def controleer_geheimhouding(bewijs: dict) -> dict:
    """186 — Herreken de controlesom en zeg of de bevestiging nog klopt."""
    lijst = list(bewijs.get("partijen", []))
    ruw = "\n".join([str(bewijs.get("productie", "")), bewijs.get("onderwerp") or "",
                     bewijs.get("wie") or "", str(bewijs.get("wanneer", "")), *lijst])
    verwacht = hashlib.sha256(ruw.encode("utf-8")).hexdigest()
    klopt = verwacht == bewijs.get("controlesom")
    return {"klopt": klopt, "verwacht": verwacht,
            "tekst": ("De geheimhoudingsbevestiging is onveranderd." if klopt else
                      "De controlesom klopt niet: de bevestiging is aangepast.")}


# --------------------------------------------------------------------------
# 187: klantspecifieke naamgeving
# --------------------------------------------------------------------------

def klantspecifieke_naamgeving(bestanden: list[dict], patroon: str, *, klant: str = "",
                               productie: str = "", datum: str = "",
                               versie: str = "") -> dict:
    """187 — Hernoem bestanden volgens de afspraak van de klant.

    `patroon` is een opmaakreeks met velden tussen accolades, bijvoorbeeld
    '{klant}_{productie}_{datum}_{volgnummer}'. Velden komen uit `klant`,
    `productie`, `datum`, `versie` en uit elk bestand zelf; ontbreekt het
    volgnummer, dan wordt het automatisch gevuld. De functie levert het plan en
    meldt dubbele namen, zodat niets stil overschreven wordt.
    """
    basis = {"klant": klant, "productie": productie, "datum": datum, "versie": versie}
    regels, nieuwe_namen = [], []
    for nummer, bestand in enumerate(bestanden, start=1):
        velden = {sleutel: str(waarde) for sleutel, waarde in basis.items()}
        for sleutel, waarde in bestand.items():
            velden[sleutel] = str(waarde)
        velden.setdefault("volgnummer", f"{nummer:03d}")
        try:
            nieuw = patroon.format(**velden)
        except KeyError as ontbreekt:
            raise ValueError(f"Onbekend veld in het patroon: {ontbreekt}.") from None
        nieuw = "".join(c if c.isalnum() or c in " ._-" else "_" for c in nieuw).strip()
        oud = str(bestand.get("naam") or bestand.get("bestand") or "")
        regels.append({"oud": oud, "nieuw": nieuw})
        nieuwe_namen.append(nieuw)
    dubbelen = sorted({naam for naam in nieuwe_namen if nieuwe_namen.count(naam) > 1})
    return {"regels": regels, "dubbelen": dubbelen, "aantal": len(regels),
            "tekst": (f"{len(regels)} bestand(en) hernoemd volgens het patroon."
                      if not dubbelen else
                      f"Let op: dubbele namen: {', '.join(dubbelen)}.")}


# --------------------------------------------------------------------------
# beschrijving
# --------------------------------------------------------------------------

def beschrijf() -> str:
    """Een leesbare tabel van de vijftien opties van groep K voor de opdrachtregel."""
    regels = ["Klant, samenwerking en goedkeuring (250-boek 172-187)", "",
              f"{'optie':<7}{'omschrijving':<34}{'functie':<30}",
              f"{'-' * 6:<7}{'-' * 33:<34}{'-' * 29:<30}"]
    for nummer, omschrijving, functie in OPTIES:
        regels.append(f"{nummer:<7}{omschrijving:<34}{functie:<30}")
    return "\n".join(regels)


if __name__ == "__main__":
    print(beschrijf())
