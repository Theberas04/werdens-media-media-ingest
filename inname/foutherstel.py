"""Foutherstel en herkansing: groep DA van het 3000-boek (opties 2041-2060).

Deze module gaat over wat je doet als het misgaat tijdens de inname: een bestand
dat niet leest, een kaart die halverwege losraakt, een lezer die blijft haperen.
Elke optie is een echte functie die narekent wat er aan de hand is en wat de
volgende stap is — geen tabel met losse tekst.

Wat de module per optie doet:

* **Opnieuw proberen** (2041, 2042, 2044): een leesfout een instelbaar aantal
  keren opnieuw proberen, een mislukte poging apart zetten, en met één handeling
  de wachtrij opnieuw afwerken.
* **De wachtrij en het beleid** (2043, 2045, 2046): de mislukte bestanden in een
  wachtrij tonen, per productie het aantal herkansingen instellen, en een blijvend
  probleembestand overslaan zodat de rest doorloopt.
* **Advies en stappen** (2047, 2055, 2060): een concrete tip bij een fout, een
  kort stappenplan bij een hardnekkige fout, en het onthouden welke lezer eerder
  goed werkte voor een kaarttype.
* **Hervatten en opnieuw beginnen** (2048, 2052, 2053): een halverwege gestopte
  inname hervatten, de kaart opnieuw inlezen, of met bevestiging helemaal opnieuw
  beginnen.
* **Apart zetten en lezen** (2049, 2051): een onleesbaar bestand met een notitie
  apart zetten, en een vermoedelijk beschadigd bestand opnieuw lezen om te
  vergelijken met de eerdere controlesom.
* **Bijhouden en bewaken** (2050, 2054, 2057, 2058, 2059): het herkansingslogboek,
  blijvende fouten definitief markeren, een herstelrapport per draaidag, automatisch
  pauzeren bij veel fouten op rij, en een bestand pas vrijgeven na volledige controle.

Hergebruik: het voortgangsjournaal en het herstelplan komen uit
`opslag.herstel` (groep Q, 500-boek 322-340) en de controlesom uit
`inname.verificatie` (groep K, 500-boek 201-220). Die worden hier niet
nagemaakt maar aangeroepen, zodat er één waarheid is over wat 'hervatten',
'journaal' en 'controlesom' betekenen.

Bewust eerlijk: wat de software niet kan vaststellen (een lezer die 'beter' is
zonder bewijs, de oorzaak van een beschadiging) wordt gemeld met een reden en
komt in `NOG_NA_TE_GAAN` te staan. Er wordt nooit een waarde verzonnen. Elke
functie levert een dict met in elk geval `status`, `bewijs` en `reden`.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from inname.verificatie import digest_van
from opslag.herstel import herstelplan_stroomuitval, lees_tussenstand

CHUNK = 4 * 1024 * 1024


class FoutherstelError(ValueError):
    """Een herstelhandeling die niet kan of niet zou moeten — met uitleg."""


#: Onderdelen die de software niet zelf kan vaststellen. Ze staan hier met de reden
#: erbij, in plaats van als verzonnen waarde in een uitkomst. De tests controleren
#: dat elk punt een onderdeel en een reden heeft.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderdeel": "2047 en 2055 — advies en stappenplan bij een onbekende fout",
     "reden": "De vaste tabellen dekken de foutsituaties uit de opleiding. Een "
              "onbekende foutsoort levert geen verzonnen advies op maar een "
              "verwijzing naar de handleiding."},
    {"onderdeel": "2052 — kaart opnieuw inlezen zonder eerdere bestandslijst",
     "reden": "Zonder een eerder opgenomen bestandslijst of controlesom is niet te "
              "controleren of de kaart nog hetzelfde is; de functie meldt dat dan "
              "als reden in plaats van een verschil te gokken."},
    {"onderdeel": "2060 — of een lezer echt beter is voor een kaarttype",
     "reden": "Het register onthoudt wat eerder werkte, maar niet waarom. Of een "
              "andere lezer een kaarttype aantoonbaar beter leest, is niet uit de "
              "kaart af te leiden en wordt niet beweerd."},
    {"onderdeel": "2049 en 2051 — de oorzaak van een beschadiging",
     "reden": "Een leesfout of beschadiging kan van de kaart, de lezer, de kabel of "
              "de voeding komen. De software constateert het verschil maar wijst "
              "geen oorzaak aan die ze niet kan bewijzen."},
)

#: Vaste hersteladviezen per foutsoort. De tip is concreet en in gewone taal, met de
#: bron erbij zodat een uitzondering te verantwoorden is.
HERSTELADVIEZEN: tuple[dict, ...] = (
    {"foutsoort": "leesfout",
     "advies": "Lees het bestand met een andere lezer opnieuw. Zit de fout op "
               "dezelfde plek, probeer dan een andere leespoort (USB-3 direct, niet "
               "via een hub).",
     "bron": "ervaring op de set"},
    {"foutsoort": "trage_lezer",
     "advies": "Gebruik een kortere of andere kabel en sluit de lezer direct aan; "
               "een hub of verlengkabel halveert vaak de doorvoer.",
     "bron": "ervaring op de set"},
    {"foutsoort": "kabel",
     "advies": "Vervang de kabel door een korte, bekende goede kabel en probeer "
               "het opnieuw voordat je aan de kaart twijfelt.",
     "bron": "ervaring op de set"},
    {"foutsoort": "stroomuitval",
     "advies": "Controleer de voeding van de koffer en zet de ingest opnieuw op; "
               "de tussenstand blijft staan en wordt hervat.",
     "bron": "ervaring op de set"},
    {"foutsoort": "schrijfbeveiliging",
     "advies": "Zet de schrijfbeveiligingsschakelaar van de lezer goed; bij een "
               "geborgde bronkaart weigert het systeem terecht elke schrijfactie.",
     "bron": "handleiding van de lezer"},
)

#: Korte stappenplannen per hardnekkige fout, in gewone taal.
STAPPENPLANNEN: tuple[dict, ...] = (
    {"foutsoort": "leesfout",
     "stappen": ("1. Stop de lopende poging en haal de kaart niet los.",
                 "2. Sluit de lezer direct op een USB-3-poort aan, zonder hub.",
                 "3. Kies 'Beschadigde bestanden opnieuw lezen' voor het bestand.",
                 "4. Lukt het nog niet, probeer dan een andere lezer.",
                 "5. Bewaar de kaart tot het materiaal gecontroleerd is.")},
    {"foutsoort": "trage_lezer",
     "stappen": ("1. Sluit de lezer direct op de koffer aan.",
                 "2. Gebruik een korte kabel.",
                 "3. Zet de ingest opnieuw op.",
                 "4. Blijft de doorvoer laag, meld dan de lezer als verdacht.")},
    {"foutsoort": "kaart_los",
     "stappen": ("1. Steek de kaart opnieuw in en wacht tot de lezer hem herkent.",
                 "2. Kies 'Kaart opnieuw inlezen'.",
                 "3. Vergelijk de bestandslijst met wat er al gekopieerd is.",
                 "4. Hervat de inname op het aangewezen bestand.")},
)

#: Het vaste leesadvies per kaarttype. Dit is wat de software standaard adviseert;
#: het register (2060) kan daar een bewezen afwijking aan toevoegen.
KAARTTYPE_ADVIES: tuple[dict, ...] = (
    {"kaarttype": "SxS", "lezer": "Sony SxS-lezer via ExpressCard",
     "gevoeligheid": "gevoelig voor een slechte ExpressCard-verbinding"},
    {"kaarttype": "CFast", "lezer": "CFast 2.0-lezer via USB 3 (UASP)",
     "gevoeligheid": "vraagt UASP; zonder UASP traag en storingsgevoelig"},
    {"kaarttype": "CFexpress", "lezer": "CFexpress Type B-lezer via USB 3.2 / Thunderbolt",
     "gevoeligheid": "wordt warm; lange sessies vragen een koele lezer"},
    {"kaarttype": "SD", "lezer": "SD UHS-II-lezer via USB 3",
     "gevoeligheid": "gevoelig voor een versleten contactstrip"},
)


# --------------------------------------------------------------------------
# Hulpmiddelen: kleine, pure functies
# --------------------------------------------------------------------------

def _uitkomst(nummer: int, status: str, bewijs, reden: str, **extra) -> dict:
    """Bouw het vaste antwoord: status, bewijs en reden, met optionele extra velden.

    Elke optie levert precies deze vorm, zodat een aanroeper nooit hoeft te raden
    welk veld een uitkomst draagt. ``bewijs`` is altijd een lijst met de feiten
    waarop de uitspraak steunt; ``reden`` is leeg als er niets te melden valt.
    """
    uit = {"nummer": nummer, "status": status,
           "bewijs": list(bewijs) if not isinstance(bewijs, str) else [bewijs],
           "reden": str(reden or "")}
    uit.update(extra)
    return uit


def _sha256(pad: str | Path) -> str:
    """De SHA-256 van een bestand, blok voor blok gelezen (raakt niets aan)."""
    digest = hashlib.sha256()
    with Path(pad).open("rb") as stroom:
        while blok := stroom.read(CHUNK):
            digest.update(blok)
    return digest.hexdigest()


def _leesbaar(pad: str | Path) -> tuple[bool, str, str]:
    """Is dit bestand leesbaar? Geeft (gelukt, digest-of-leeg, fout-of-leeg)."""
    try:
        return True, _sha256(pad), ""
    except OSError as fout:
        return False, "", str(fout)


def _bijschrijven(pad: str | Path, regel: dict) -> None:
    """Schrijf één JSON-regel bij, ook als een vorige schrijfactie half afliep.

    Eindigt het bestand niet op een nieuwe regel, dan wordt die er eerst neergezet;
    anders plakt de nieuwe regel aan het halve record vast en gaan beide verloren.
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


def _lees_regels(pad: str | Path) -> list[dict]:
    """Lees JSON-regels; één half geschreven regel mag de rest niet onleesbaar maken."""
    pad = Path(pad)
    if not pad.is_file():
        return []
    uit: list[dict] = []
    for regel in pad.read_text(encoding="utf-8", errors="replace").splitlines():
        if not regel.strip():
            continue
        try:
            gegevens = json.loads(regel)
        except json.JSONDecodeError:
            continue
        if isinstance(gegevens, dict):
            uit.append(gegevens)
    return uit


def _onleesbare_regels(pad: str | Path) -> list[str]:
    """De regels uit een JSONL-bestand die geen leesbaar object zijn, letterlijk.

    Een half geschreven regel of een regel met een leesfout hoort niet stil te verdwijnen als een
    functie het bestand opnieuw opbouwt: dan is de aanwijzing weg en weet niemand meer welk bestand
    er misging. Deze functie geeft ze terug zoals ze er stonden.
    """
    pad = Path(pad)
    if not pad.is_file():
        return []
    bewaard: list[str] = []
    for regel in pad.read_text(encoding="utf-8", errors="replace").splitlines():
        if not regel.strip():
            continue
        try:
            gegevens = json.loads(regel)
        except json.JSONDecodeError:
            bewaard.append(regel)
            continue
        if not isinstance(gegevens, dict):
            bewaard.append(regel)
    return bewaard


def _lees_json(pad: str | Path):
    """Lees een JSON-bestand; geeft ``None`` als het er niet is of onleesbaar is."""
    pad = Path(pad)
    if not pad.is_file():
        return None
    try:
        return json.loads(pad.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _schrijf_json(pad: str | Path, gegevens) -> None:
    """Schrijf een JSON-bestand weg zonder dat het ooit half op schijf staat."""
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    tijdelijk = pad.with_name(pad.name + ".tmp")
    tijdelijk.write_text(json.dumps(gegevens, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tijdelijk, pad)


def _nu() -> str:
    """Het huidige moment als ISO-tekst in UTC."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# --------------------------------------------------------------------------
# 2041: automatisch opnieuw proberen
# --------------------------------------------------------------------------

def automatisch_opnieuw_proberen(pad: str | Path, *, max_pogingen: int = 3) -> dict:
    """2041 — Bij een leesfout het bestand een instelbaar aantal keren opnieuw lezen.

    WAT: probeert het bestand tot ``max_pogingen`` keer te lezen en meldt bij welke
    poging het lukte, of dat geen enkele poging lukte.
    HOE: per poging wordt het bestand blok voor blok gelezen en de SHA-256 berekend;
    een ``OSError`` (bijvoorbeeld een verdwenen bestand) telt als mislukking en de
    volgende poging volgt. Er wordt nooit een uitkomst verzonnen: lukt niets, dan is
    de status ``mislukt``.
    """
    pad = Path(pad)
    if max_pogingen < 1:
        raise FoutherstelError("max_pogingen moet minstens 1 zijn")
    pogingen: list[dict] = []
    for nummer in range(1, max_pogingen + 1):
        gelukt, digest, fout = _leesbaar(pad)
        if not gelukt:
            pogingen.append({"poging": nummer, "gelukt": False, "fout": fout})
            continue
        pogingen.append({"poging": nummer, "gelukt": True, "digest": digest,
                         "bytes": pad.stat().st_size})
        return _uitkomst(2041, "gelezen", [f"gelezen bij poging {nummer}"], "",
                         bestand=str(pad), digest=digest, poging=nummer, pogingen=pogingen)
    return _uitkomst(2041, "mislukt", [f"{max_pogingen} poging(en) mislukt"],
                     f"Het bestand bleef onleesbaar na {max_pogingen} poging(en); "
                     "een andere lezer of kabel is nodig.",
                     bestand=str(pad), pogingen=pogingen)


# --------------------------------------------------------------------------
# 2042: herkansing bij leesfout
# --------------------------------------------------------------------------

def herkansing_bij_leesfout(pad: str | Path, *, wachtrij_pad: str | Path,
                            moment: str | None = None) -> dict:
    """2042 — Een mislukte leespoging apart zetten voor herkansing op een rustig moment.

    WAT: zet een niet te lezen bestand in de herkanswachtrij zodat het later opnieuw
    geprobeerd kan worden zonder de lopende inname te blokkeren.
    HOE: eerst wordt vastgesteld of het bestand nu leesbaar is; is het leesbaar, dan
    hoeft er niets in de wachtrij (status ``niet_nodig``). Is het onleesbaar, dan komt
    er één regel met bestand, fout en moment in het wachtrijbestand (JSONL).
    """
    gelukt, _digest, fout = _leesbaar(pad)
    if gelukt:
        return _uitkomst(2042, "niet_nodig", ["bestand is leesbaar"], "",
                         bestand=str(pad))
    regel = {"bestand": str(pad), "fout": fout, "moment": moment or _nu()}
    _bijschrijven(wachtrij_pad, regel)
    return _uitkomst(2042, "in_wachtrij", [f"in wachtrij gezet: {Path(pad).name}"],
                     f"Onleesbaar ({fout}); opnieuw proberen op een rustig moment.",
                     bestand=str(pad), wachtrij=str(wachtrij_pad))


# --------------------------------------------------------------------------
# 2043: wachtrij mislukte bestanden
# --------------------------------------------------------------------------

def wachtrij_mislukte_bestanden(wachtrij_pad: str | Path) -> dict:
    """2043 — De wachtrij van mislukte bestanden tonen.

    WAT: telt en toont de bestanden die op een herkansing wachten.
    HOE: het wachtrijbestand is een JSONL-journaal; het wordt met de tolerante
    journaallezer van ``opslag.herstel`` gelezen, zodat een half geschreven laatste
    regel de rest niet onleesbaar maakt. Elk bestand komt maar één keer in de lijst.
    """
    tussenstand = lees_tussenstand(wachtrij_pad)
    gezien: set[str] = set()
    namen: list[str] = []
    for regel in tussenstand["regels"]:
        naam = str(regel.get("bestand") or "")
        if naam and naam not in gezien:
            gezien.add(naam)
            namen.append(naam)
    if not namen:
        return _uitkomst(2043, "leeg", [tussenstand["tekst"]],
                         "Geen mislukte bestanden in de wachtrij.",
                         wachtrij=str(wachtrij_pad), aantal=0, bestanden=[])
    return _uitkomst(2043, "gevuld", [f"{len(namen)} bestand(en) in de wachtrij"],
                     f"{len(namen)} bestand(en) wachten op een herkansing.",
                     wachtrij=str(wachtrij_pad), aantal=len(namen), bestanden=namen,
                     onleesbare_regels=tussenstand["onleesbaar"])


# --------------------------------------------------------------------------
# 2044: handmatige herkansing starten
# --------------------------------------------------------------------------

def handmatige_herkansing(wachtrij_pad: str | Path, *,
                          logboek_pad: str | Path | None = None) -> dict:
    """2044 — Met één handeling een nieuwe poging starten voor de wachtrij.

    WAT: probeert elk bestand in de wachtrij opnieuw te lezen en laat in de wachtrij
    alleen staan wat het nog niet doet.
    HOE: per bestand wordt geprobeerd de SHA-256 te berekenen; lukt dat, dan is het
    bestand ``gelukt``, anders blijft het in de wachtrij. Elke uitkomst wordt in het
    herkansingslogboek bijgeschreven (als dat is opgegeven), zodat 2050 en 2057 er
    later een rapport van kunnen maken.
    """
    regels = lees_tussenstand(wachtrij_pad)["regels"]
    # Regels die niet te lezen zijn worden bewaard en niet weggegooid: het bestand wordt hier
    # opnieuw opgebouwd en zonder deze regel zou de aanwijzing stil verdwijnen.
    bewaard = _onleesbare_regels(wachtrij_pad)
    gezien: set[str] = set()
    gelukt: list[str] = []
    mislukt: list[dict] = []
    for regel in regels:
        naam = str(regel.get("bestand") or "")
        if not naam or naam in gezien:
            continue
        gezien.add(naam)
        ok, digest, fout = _leesbaar(naam)
        if ok:
            gelukt.append(naam)
            if logboek_pad is not None:
                _bijschrijven(logboek_pad, {"bestand": naam, "gelukt": True,
                                            "moment": _nu()})
        else:
            mislukt.append({"bestand": naam, "fout": fout})
            if logboek_pad is not None:
                _bijschrijven(logboek_pad, {"bestand": naam, "gelukt": False,
                                            "fout": fout, "moment": _nu()})
    # Schrijf de wachtrij terug met alleen wat nog openstaat, plus de regels die niet te lezen waren.
    pad = Path(wachtrij_pad)
    nieuwe_regels = [json.dumps(item, ensure_ascii=False) for item in mislukt] + bewaard
    if nieuwe_regels:
        pad.parent.mkdir(parents=True, exist_ok=True)
        pad.write_text("\n".join(nieuwe_regels) + "\n", encoding="utf-8")
    elif pad.is_file():
        pad.unlink()
    rest = f"; {len(bewaard)} regel(s) bleven ongelezen staan" if bewaard else ""
    if not regels:
        if bewaard:
            return _uitkomst(2044, "onleesbaar",
                             [f"{len(bewaard)} regel(s) in {pad} niet te lezen"],
                             ("Uit deze wachtrij is geen enkel bestand te herkansen: de regels zijn "
                              f"niet te lezen{rest}. De wachtrij is ongewijzigd gelaten."),
                             gelukt=[], mislukt=[], ongelezen=len(bewaard))
        return _uitkomst(2044, "leeg", ["de wachtrij was leeg"],
                         "Er stond niets in de wachtrij om te herkansen.",
                         gelukt=[], mislukt=[])
    return _uitkomst(2044, "klaar", [f"{len(gelukt)} gelukt, {len(mislukt)} nog mislukt" + rest],
                     (f"{len(gelukt)} bestand(en) nu leesbaar, {len(mislukt)} blijven in "
                      f"de wachtrij{rest}."),
                     gelukt=gelukt, mislukt=mislukt, ongelezen=len(bewaard))


# --------------------------------------------------------------------------
# 2045: aantal herkansingen instellen
# --------------------------------------------------------------------------

def aantal_herkansingen_instellen(productie: str, aantal: int, *,
                                  beleid_pad: str | Path) -> dict:
    """2045 — Per productie instellen hoe vaak een bestand opnieuw mag worden geprobeerd.

    WAT: zet het herkansaantal voor deze productie en levert de nieuwe beleidsinhoud op.
    HOE: het beleid staat in een klein JSON-bestand (productie -> aantal). Een negatief
    aantal wordt geweigerd: dat is geen beleid maar een fout. Wordt het bestand niet
    genoemd, dan geldt het standaardbeleid van 3 pogingen.
    """
    if aantal < 1:
        return _uitkomst(2045, "geweigerd", [f"aantal={aantal}"],
                         "Het aantal herkansingen moet minstens 1 zijn.",
                         productie=productie, aantal=None)
    beleid = _lees_json(beleid_pad)
    if not isinstance(beleid, dict):
        beleid = {}
    beleid[str(productie)] = int(aantal)
    _schrijf_json(beleid_pad, beleid)
    return _uitkomst(2045, "ingesteld", [f"{productie} -> {aantal}"],
                     f"Voor '{productie}' worden {aantal} herkansing(en) toegestaan.",
                     productie=productie, aantal=int(aantal), beleid=beleid)


def herkans_beleid_voor(productie: str, *, beleid_pad: str | Path,
                        standaard: int = 3) -> int:
    """2045 — Het ingestelde herkansaantal voor een productie (of het standaardbeleid)."""
    beleid = _lees_json(beleid_pad)
    if isinstance(beleid, dict) and productie in beleid:
        try:
            return int(beleid[productie])
        except (TypeError, ValueError):
            return standaard
    return standaard


# --------------------------------------------------------------------------
# 2046: overslaan en doorgaan
# --------------------------------------------------------------------------

def overslaan_en_doorgaan(bestanden, probleembestand: str, *,
                          logboek_pad: str | Path | None = None) -> dict:
    """2046 — Een blijvend probleembestand overslaan zodat de rest doorloopt.

    WAT: haalt het probleembestand uit de te verwerken lijst en meldt dat de andere
    bestanden ongehinderd doorgaan.
    HOE: de lijst wordt gefilterd op naam; vóór het filteren wordt gekeken of het
    bestand er echt in zit (anders valt er niets over te slaan). De overslag wordt,
    als een logboek is opgegeven, met moment genoteerd.
    """
    lijst = [str(b) for b in bestanden]
    if probleembestand not in lijst:
        return _uitkomst(2046, "niet_in_lijst", [f"{probleembestand} staat niet in de lijst"],
                         "Dit bestand staat niet in de te verwerken lijst; niets overgeslagen.",
                         overgeslagen=None, doorgaan=lijst)
    doorgaan = [b for b in lijst if b != probleembestand]
    if logboek_pad is not None:
        _bijschrijven(logboek_pad, {"bestand": probleembestand, "actie": "overgeslagen",
                                    "moment": _nu()})
    return _uitkomst(2046, "overgeslagen", [f"{probleembestand} overgeslagen",
                                            f"{len(doorgaan)} bestand(en) gaan door"],
                     f"'{probleembestand}' is overgeslagen; de rest loopt door.",
                     overgeslagen=probleembestand, doorgaan=doorgaan)


# --------------------------------------------------------------------------
# 2047: hersteladvies bij fout
# --------------------------------------------------------------------------

def hersteladvies_bij_fout(foutsoort: str) -> dict:
    """2047 — Een concrete tip bij een fout, zoals een andere lezer of een kortere kabel.

    WAT: geeft het vaste hersteladvies voor een foutsituatie.
    HOE: de tip komt uit de tabel ``HERSTELADVIEZEN`` (met de bron erbij). Een
    onbekende foutsoort levert geen verzonnen advies op maar een reden met een
    verwijzing naar de handleiding (zie ``NOG_NA_TE_GAAN``).
    """
    kaal = (foutsoort or "").strip().casefold()
    for rij in HERSTELADVIEZEN:
        if rij["foutsoort"] == kaal:
            return _uitkomst(2047, "advies", [f"foutsoort '{rij['foutsoort']}'"],
                             "", foutsoort=rij["foutsoort"], advies=rij["advies"],
                             bron=rij["bron"])
    return _uitkomst(2047, "onbekend", [f"onbekende foutsoort '{foutsoort}'"],
                     "Voor deze foutsoort is geen vast advies bekend; raadpleeg de "
                     "handleiding in plaats van te gokken.",
                     foutsoort=foutsoort, advies="", bron="")


# --------------------------------------------------------------------------
# 2048: gedeeltelijke inname hervatten
# --------------------------------------------------------------------------

def gedeeltelijke_inname_hervatten(tussenstand, *, verwacht: list[str] | None = None) -> dict:
    """2048 — Een halverwege gestopte inname hervatten zonder alles opnieuw te kopiëren.

    WAT: bepaalt wat al klaar is, welk bestand als onbetrouwbaar geldt en waar de
    inname hervat wordt.
    HOE: de tussenstand is het voortgangsjournaal (JSONL). Die wordt — net als in
    groep Q — met ``opslag.herstel`` gelezen en via ``herstelplan_stroomuitval``
    omgezet: ``klaar`` betekent echt gekopieerd (stand ``klaar`` én genoeg bytes),
    en het laatst geschreven bestand geldt als onbetrouwbaar en moet opnieuw.
    Ontbreekt het journaal, dan is er niets te hervatten en dat wordt gemeld.
    """
    if isinstance(tussenstand, (str, Path)) and not Path(tussenstand).is_file():
        return _uitkomst(2048, "geen_tussenstand", [f"geen journaal op {tussenstand}"],
                         "Er is geen tussenstand om te hervatten; begin opnieuw of "
                         "kies het juiste journaal.", hervat_bij=None,
                         klaar=[], onbetrouwbaar=[], mogelijk_nog_te_doen=[])
    plan = herstelplan_stroomuitval(tussenstand, verwacht=verwacht)
    if plan["hervat_bij"] is None and not plan["onbetrouwbaar"]:
        return _uitkomst(2048, "niets_te_hervatten", [plan["tekst"]],
                         "Volgens de tussenstand is er niets meer te hervatten.",
                         hervat_bij=None, klaar=plan["klaar"],
                         onbetrouwbaar=plan["onbetrouwbaar"],
                         mogelijk_nog_te_doen=plan["mogelijk_nog_te_doen"])
    return _uitkomst(2048, "hervatten",
                     [f"{len(plan['klaar'])} klaar", f"hervat bij {plan['hervat_bij']}"],
                     plan["tekst"], hervat_bij=plan["hervat_bij"], klaar=plan["klaar"],
                     onbetrouwbaar=plan["onbetrouwbaar"],
                     mogelijk_nog_te_doen=plan["mogelijk_nog_te_doen"],
                     niet_te_controleren=plan["niet_te_controleren"])


# --------------------------------------------------------------------------
# 2049: foutbestand apart zetten
# --------------------------------------------------------------------------

def foutbestand_apart_zetten(bron: str | Path, doelmap: str | Path, *,
                             notitie: str = "", moment: str | None = None) -> dict:
    """2049 — Een onleesbaar bestand in een aparte map zetten, met een notitie erbij.

    WAT: verplaatst het bestand naar de foutmap en schrijft een ``.txt``-notitie met
    naam, moment en reden, zodat de fout later te reconstrueren is.
    HOE: het bestand wordt met ``Path.rename`` verplaatst (niet gekopieerd): een half
    leesbaar bestand hoort niet op twee plekken te staan. Bestaat de bron niet, dan
    wordt er niets verzonnen en blijft de status ``mislukt``.
    """
    bron = Path(bron)
    doelmap = Path(doelmap)
    if not bron.is_file():
        return _uitkomst(2049, "mislukt", [f"{bron} bestaat niet"],
                         "Het op te bergen bestand is er niet; niets verplaatst.",
                         apart=None, notitie_pad=None)
    doelmap.mkdir(parents=True, exist_ok=True)
    doel = doelmap / bron.name
    bron.rename(doel)
    notitie_pad = doelmap / (bron.name + ".txt")
    tekst = (f"Naam: {bron.name}\n"
             f"Moment: {moment or _nu()}\n"
             f"Reden: {notitie or 'onleesbaar bij de inname'}\n")
    notitie_pad.write_text(tekst, encoding="utf-8")
    return _uitkomst(2049, "apart_gezet", [f"{bron.name} verplaatst naar {doelmap}"],
                     f"'{bron.name}' staat met notitie in de foutmap.",
                     apart=str(doel), notitie_pad=str(notitie_pad))


# --------------------------------------------------------------------------
# 2050: herkansingslogboek bekijken
# --------------------------------------------------------------------------

def herkansingslogboek(logboek_pad: str | Path) -> dict:
    """2050 — Het logboek van herkansingen bekijken.

    WAT: toont welke bestanden zijn herkanst en met welk resultaat.
    HOE: het logboek is een JSONL-bestand met per regel ``bestand``, ``gelukt`` en
    ``moment``; het wordt met de tolerante lezer ingelezen en per bestand samengevat
    tot het laatste resultaat. Ontbreekt het logboek, dan is het logboek leeg met reden.
    """
    regels = _lees_regels(logboek_pad)
    if not regels:
        return _uitkomst(2050, "leeg", [f"geen logboek op {logboek_pad}"],
                         "Er zijn nog geen herkansingen geregistreerd.",
                         bestanden=[])
    per_bestand: dict[str, dict] = {}
    for regel in regels:
        naam = str(regel.get("bestand") or "")
        if not naam:
            continue
        vak = per_bestand.setdefault(naam, {"bestand": naam, "pogingen": 0,
                                            "gelukt": False})
        vak["pogingen"] += 1
        vak["gelukt"] = bool(regel.get("gelukt"))
        vak["laatste_moment"] = regel.get("moment", "")
    overzicht = [per_bestand[naam] for naam in sorted(per_bestand)]
    gelukt = [v["bestand"] for v in overzicht if v["gelukt"]]
    return _uitkomst(2050, "gevuld", [f"{len(overzicht)} bestand(en) in het logboek",
                                      f"{len(gelukt)} herkanst met succes"],
                     f"{len(overzicht)} bestand(en) zijn wel eens herkanst; "
                     f"{len(gelukt)} daarvan lukt nu.",
                     bestanden=overzicht)


# --------------------------------------------------------------------------
# 2051: beschadigde bestanden opnieuw lezen
# --------------------------------------------------------------------------

def beschadigde_bestanden_opnieuw_lezen(pad: str | Path, *,
                                        verwachte_digest: str | None = None) -> dict:
    """2051 — Bij een vermoeden van beschadiging het bestand opnieuw van de kaart lezen.

    WAT: leest het bestand opnieuw en vergelijkt de nieuwe controlesom met de eerder
    vastgelegde; een verschil betekent echte beschadiging.
    HOE: de controlesom wordt met ``inname.verificatie.digest_van`` (SHA-256) berekend.
    Zonder ``verwachte_digest`` is er niets om tegen te vergelijken en dat wordt gezegd;
    een ontbrekend of onleesbaar bestand geldt als ``onleesbaar``.
    """
    pad = Path(pad)
    if not pad.is_file():
        return _uitkomst(2051, "onleesbaar", [f"{pad} bestaat niet"],
                         "Het bestand kon niet opnieuw gelezen worden.",
                         digest=None, verwacht=verwachte_digest)
    try:
        nieuw = digest_van(pad, "sha256")
    except OSError as fout:
        return _uitkomst(2051, "onleesbaar", [str(fout)],
                         "Het bestand is niet leesbaar; beschadiging niet vast te stellen.",
                         digest=None, verwacht=verwachte_digest)
    if not verwachte_digest:
        return _uitkomst(2051, "niet_te_vergelijken", [f"nieuwe digest {nieuw}"],
                         "Er is geen eerdere controlesom om mee te vergelijken; of het "
                         "bestand beschadigd is, is met deze gegevens niet vast te stellen.",
                         digest=nieuw, verwacht=None)
    if nieuw == verwachte_digest:
        return _uitkomst(2051, "onveranderd", [f"digest gelijk: {nieuw}"],
                         "", digest=nieuw, verwacht=verwachte_digest)
    return _uitkomst(2051, "gewijzigd", [f"nieuw {nieuw}", f"eerder {verwachte_digest}"],
                     "De controlesom is anders dan eerder: het bestand is beschadigd of "
                     "opnieuw geschreven. Lees de kaart opnieuw voordat je hem wist.",
                     digest=nieuw, verwacht=verwachte_digest)


# --------------------------------------------------------------------------
# 2052: kaart opnieuw inlezen
# --------------------------------------------------------------------------

def kaart_opnieuw_inlezen(kaartmap: str | Path) -> dict:
    """2052 — Een volledige nieuwe leespoging van de kaart.

    WAT: leest de hele kaartmap opnieuw in en meldt hoeveel bestanden en bytes er nu
    staan, bijvoorbeeld na het opnieuw insteken van de kaart.
    HOE: de map wordt recursief doorlopen; elk bestand telt mee met zijn grootte. Een
    ontbrekende of lege kaartmap levert geen geschat aantal op maar een reden.
    """
    kaartmap = Path(kaartmap)
    if not kaartmap.is_dir():
        return _uitkomst(2052, "geen_kaart", [f"{kaartmap} is geen map"],
                         "De kaartmap is niet gevonden; steek de kaart opnieuw in.",
                         aantal=0, bytes=0, bestanden=[])
    bestanden: list[str] = []
    totaal = 0
    for pad in sorted(kaartmap.rglob("*")):
        if pad.is_file():
            bestanden.append(pad.relative_to(kaartmap).as_posix())
            totaal += pad.stat().st_size
    if not bestanden:
        return _uitkomst(2052, "leeg", [f"{kaartmap} bevat geen bestanden"],
                         "De kaart lijkt leeg; controleer of hij goed ingestoken is.",
                         aantal=0, bytes=0, bestanden=[])
    return _uitkomst(2052, "gelezen", [f"{len(bestanden)} bestand(en)",
                                       f"{totaal} bytes"],
                     f"De kaart is opnieuw ingelezen: {len(bestanden)} bestand(en), "
                     f"{totaal} bytes.", aantal=len(bestanden), bytes=totaal,
                     bestanden=bestanden)


# --------------------------------------------------------------------------
# 2053: nieuwe poging vanaf begin
# --------------------------------------------------------------------------

def nieuwe_poging_vanaf_begin(stage_map: str | Path, *, bevestig: bool = False) -> dict:
    """2053 — Een inname volledig opnieuw starten als de eerste poging onbetrouwbaar bleek.

    WAT: maakt de tussenstand van de vorige poging leeg zodat schoon opnieuw begonnen
    wordt.
    HOE: zonder ``bevestig=True`` wordt niets verwijderd — een vergissing mag geen werk
    kosten. Met bevestiging worden alleen de bestanden en mappen *in* de opgegeven
    stagemap weggehaald; de stagemap zelf blijft bestaan. Bestaat de map niet, dan is
    er niets te wissen en dat wordt gemeld.
    """
    stage_map = Path(stage_map)
    if not bevestig:
        return _uitkomst(2053, "geweigerd", ["geen bevestiging gegeven"],
                         "Er is niets gewist; bevestig opnieuw beginnen met bevestig=True.",
                         gewist=[])
    if not stage_map.is_dir():
        return _uitkomst(2053, "niets_te_wissen", [f"{stage_map} is geen map"],
                         "Er is geen stagemap om leeg te maken.",
                         gewist=[])
    gewist: list[str] = []
    for kind in sorted(stage_map.iterdir()):
        if kind.is_dir():
            shutil.rmtree(kind)
        else:
            kind.unlink()
        gewist.append(kind.name)
    return _uitkomst(2053, "gewist", [f"{len(gewist)} item(s) verwijderd"],
                     f"De tussenstand is leeggemaakt ({len(gewist)} item(s)); "
                     "de inname kan schoon opnieuw beginnen.", gewist=gewist)


# --------------------------------------------------------------------------
# 2054: blijvende fouten markeren
# --------------------------------------------------------------------------

def blijvende_fouten_markeren(historie: list[dict], *, grens: int = 3) -> dict:
    """2054 — Bestanden die ook na meerdere pogingen niet lukken definitief markeren.

    WAT: splitst de historie in definitieve probleembestanden en bestanden die nog
    kans maken.
    HOE: per bestand wordt het aantal mislukte pogingen bekeken; is dat groter dan of
    gelijk aan ``grens`` én is het bestand nog niet gelukt, dan geldt het als blijvend
    probleem. Er wordt niets aangenomen over de oorzaak.
    """
    blijvend: list[str] = []
    hoopvol: list[str] = []
    for regel in historie:
        naam = str(regel.get("bestand") or "")
        if not naam:
            continue
        pogingen = int(regel.get("pogingen") or 0)
        if regel.get("gelukt"):
            hoopvol.append(naam)
        elif pogingen >= grens:
            blijvend.append(naam)
        else:
            hoopvol.append(naam)
    if not blijvend:
        return _uitkomst(2054, "geen_blijvende", [f"grens={grens}"],
                         "Geen bestand heeft de grens van mislukte pogingen gehaald.",
                         blijvend=[], kansrijk=sorted(hoopvol))
    return _uitkomst(2054, "gemarkeerd", [f"{len(blijvend)} blijvend probleem",
                                          f"grens={grens}"],
                     f"{len(blijvend)} bestand(en) lukken ook na {grens} pogingen niet "
                     "en zijn als probleem gemarkeerd.",
                     blijvend=sorted(blijvend), kansrijk=sorted(hoopvol))


# --------------------------------------------------------------------------
# 2055: foutmelding met stappenplan
# --------------------------------------------------------------------------

def foutmelding_met_stappenplan(foutsoort: str) -> dict:
    """2055 — Bij een hardnekkige fout een kort stappenplan tonen.

    WAT: geeft een stappenplan in gewone taal om de fout zelf op te lossen.
    HOE: het plan komt uit de tabel ``STAPPENPLANNEN`` per foutsoort. Een onbekende
    foutsoort levert geen verzonnen plan op maar een verwijzing naar de handleiding.
    """
    kaal = (foutsoort or "").strip().casefold()
    for rij in STAPPENPLANNEN:
        if rij["foutsoort"] == kaal:
            return _uitkomst(2055, "stappenplan", [f"foutsoort '{rij['foutsoort']}'",
                                                   f"{len(rij['stappen'])} stappen"],
                             "", foutsoort=rij["foutsoort"], stappen=list(rij["stappen"]))
    return _uitkomst(2055, "onbekend", [f"onbekende foutsoort '{foutsoort}'"],
                     "Voor deze foutsoort is geen stappenplan; volg de handleiding.",
                     foutsoort=foutsoort, stappen=[])


# --------------------------------------------------------------------------
# 2056: terugval naar vorige versie
# --------------------------------------------------------------------------

def terugval_naar_vorige_versie(instelling_pad: str | Path, *,
                                geschiedenis_pad: str | Path) -> dict:
    """2056 — Met één klik terug naar de vorige lezer of instelling.

    WAT: zet de instellingen terug op de laatst bewaarde vorige versie.
    HOE: de geschiedenis is een JSONL-bestand met eerdere instellingen. De laatste
    regel wordt teruggezet naar het instellingenbestand, en de huidige inhoud wordt
    eerst aan de geschiedenis toegevoegd zodat de stap omkeerbaar blijft. Is er geen
    geschiedenis, dan valt er niets terug te zetten en dat wordt gemeld.
    """
    regels = _lees_regels(geschiedenis_pad)
    if not regels:
        return _uitkomst(2056, "geen_geschiedenis", [f"geen geschiedenis op {geschiedenis_pad}"],
                         "Er is geen eerdere versie om naar terug te vallen.",
                         teruggezet=None)
    vorige = dict(regels[-1])
    vorige.pop("moment", None)
    huidige = _lees_json(instelling_pad)
    if isinstance(huidige, dict):
        _bijschrijven(geschiedenis_pad, {**huidige, "moment": _nu()})
    _schrijf_json(instelling_pad, vorige)
    return _uitkomst(2056, "teruggezet", [f"terug naar versie van {regels[-1].get('moment', '?')}"],
                     "De vorige instelling is teruggezet; de tussenliggende is bewaard.",
                     teruggezet=vorige)


# --------------------------------------------------------------------------
# 2057: herstelrapport per draaidag
# --------------------------------------------------------------------------

def herstelrapport_per_draaidag(logboek_pad: str | Path, *, draaidag: str) -> dict:
    """2057 — Een overzicht per draaidag van alle fouten, herkansingen en resultaten.

    WAT: filtert het herkansingslogboek op één draaidag en vat fouten en resultaten
    samen.
    HOE: elke logregel draagt een ``moment`` (ISO) en een ``gelukt``-vlag; de regels
    waarvan het moment met ``draaidag`` (jjjj-mm-dd) begint, worden geteld. Zonder
    regels voor die dag is het rapport leeg met een reden.
    """
    regels = _lees_regels(logboek_pad)
    van_dag = [r for r in regels if str(r.get("moment", "")).startswith(str(draaidag))]
    if not van_dag:
        return _uitkomst(2057, "leeg", [f"geen regels voor {draaidag}"],
                         f"Voor {draaidag} zijn geen herkansingen geregistreerd.",
                         draaidag=draaidag, aantal=0)
    gelukt = [r for r in van_dag if r.get("gelukt")]
    mislukt = [r for r in van_dag if not r.get("gelukt")]
    bestanden = sorted({str(r.get("bestand")) for r in van_dag if r.get("bestand")})
    return _uitkomst(2057, "gevuld",
                     [f"{len(van_dag)} herkansing(en)", f"{len(gelukt)} gelukt",
                      f"{len(mislukt)} mislukt"],
                     f"Op {draaidag}: {len(van_dag)} herkansing(en) over "
                     f"{len(bestanden)} bestand(en), {len(gelukt)} met succes.",
                     draaidag=draaidag, aantal=len(van_dag), gelukt=len(gelukt),
                     mislukt=len(mislukt), bestanden=bestanden)


# --------------------------------------------------------------------------
# 2058: automatische pauze bij fouten
# --------------------------------------------------------------------------

def automatische_pauze_bij_fouten(fouten_op_rij: int, *, drempel: int = 5) -> dict:
    """2058 — Automatisch pauzeren bij veel fouten op rij om schade aan de kaart te voorkomen.

    WAT: beslist of de inname moet pauzeren op grond van het aantal fouten op rij.
    HOE: is het aantal groter dan of gelijk aan ``drempel``, dan is het advies
    ``pauzeren``; daaronder ``doorgaan``. De drempel is instelbaar en wordt met de
    uitkomst meegegeven zodat de grens zichtbaar is.
    """
    aantal = int(fouten_op_rij)
    if aantal >= drempel:
        return _uitkomst(2058, "pauzeren", [f"{aantal} fouten op rij", f"drempel {drempel}"],
                         f"{aantal} fouten op rij; pauzeer de inname en controleer de kaart "
                         "en de lezer voordat je verdergaat.",
                         fouten_op_rij=aantal, drempel=drempel)
    return _uitkomst(2058, "doorgaan", [f"{aantal} fouten op rij", f"drempel {drempel}"],
                     "", fouten_op_rij=aantal, drempel=drempel)


# --------------------------------------------------------------------------
# 2059: controle na herstel
# --------------------------------------------------------------------------

def controle_na_herstel(bron: str | Path, *, verwachte_digest: str | None = None) -> dict:
    """2059 — Na een herstelactie het bestand opnieuw volledig verifiëren.

    WAT: vergelijkt het herstelde bestand met de verwachte controlesom en geeft het
    pas vrij als het klopt.
    HOE: de controlesom van het herstelde bestand wordt met SHA-256 berekend
    (``inname.verificatie.digest_van``) en met ``verwachte_digest`` vergeleken. Zonder
    verwachte waarde wordt niets vrijgegeven: dan is er geen bewijs van goedheid.
    """
    bron = Path(bron)
    if not bron.is_file():
        return _uitkomst(2059, "geweigerd", [f"{bron} bestaat niet"],
                         "Het herstelde bestand ontbreekt; niets wordt vrijgegeven.",
                         digest=None)
    try:
        digest = digest_van(bron, "sha256")
    except OSError as fout:
        return _uitkomst(2059, "geweigerd", [str(fout)],
                         "Het bestand is niet te lezen; niet vrijgegeven.", digest=None)
    if not verwachte_digest:
        return _uitkomst(2059, "geweigerd", [f"digest {digest}"],
                         "Er is geen verwachte controlesom opgegeven; zonder bewijs "
                         "wordt het bestand niet vrijgegeven.",
                         digest=digest)
    if digest == verwachte_digest:
        return _uitkomst(2059, "vrijgegeven", [f"digest gelijk: {digest}"],
                         "", digest=digest)
    return _uitkomst(2059, "geweigerd", [f"nieuw {digest}", f"verwacht {verwachte_digest}"],
                     "De controlesom klopt niet; het bestand wordt niet vrijgegeven. "
                     "Herstel het opnieuw voordat het doorgaat.", digest=digest)


# --------------------------------------------------------------------------
# 2060: hersteladvies per kaarttype
# --------------------------------------------------------------------------

def hersteladvies_per_kaarttype(kaarttype: str, *, register_pad: str | Path | None = None,
                                werkte_lezer: str | None = None) -> dict:
    """2060 — Onthouden welke lezer eerder goed werkte voor dit kaarttype.

    WAT: geeft het bewezen goede leesadvies voor een kaarttype terug, of het vaste
    advies als er nog niets bewezen is.
    HOE: de vaste tabel ``KAARTTYPE_ADVIES`` noemt de gevoeligheid per kaarttype. Een
    registerbestand (JSONL) onthoudt per kaarttype welke lezer het laatst werkte; meldt
    de operator een nieuwe die werkte, dan wordt die vastgelegd. Of een lezer
    aantoonbaar *beter* is, wordt niet beweerd (zie ``NOG_NA_TE_GAAN``).
    """
    kaal = (kaarttype or "").strip()
    basis = next((rij for rij in KAARTTYPE_ADVIES
                  if rij["kaarttype"].casefold() == kaal.casefold()), None)
    bekend: dict | None = None
    if register_pad is not None:
        for regel in _lees_regels(register_pad):
            if str(regel.get("kaarttype", "")).casefold() == kaal.casefold():
                bekend = regel
        if werkte_lezer:
            _bijschrijven(register_pad, {"kaarttype": kaal, "lezer": str(werkte_lezer),
                                         "moment": _nu()})
            bekend = {"kaarttype": kaal, "lezer": str(werkte_lezer)}
    if basis is None and bekend is None:
        return _uitkomst(2060, "onbekend", [f"onbekend kaarttype '{kaarttype}'"],
                         "Voor dit kaarttype is geen leesadvies bekend; gebruik een "
                         "universele lezer.", kaarttype=kaarttype, lezer="")
    lezer = (bekend or {}).get("lezer") or (basis or {}).get("lezer", "")
    bron = "eerder bewezen in dit register" if bekend else "vast advies per kaarttype"
    return _uitkomst(2060, "advies",
                     [f"kaarttype '{kaal}'", f"lezer: {lezer}", f"bron: {bron}"],
                     "", kaarttype=kaal, lezer=lezer,
                     gevoeligheid=(basis or {}).get("gevoeligheid", ""), bron=bron)


# --------------------------------------------------------------------------
# beschrijving voor op de opdrachtregel
# --------------------------------------------------------------------------

#: De twintig opties van groep DA, met per rij het nummer, de titel en de functie
#: die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (2041, "Automatisch opnieuw proberen", "automatisch_opnieuw_proberen"),
    (2042, "Herkansing bij leesfout", "herkansing_bij_leesfout"),
    (2043, "Wachtrij mislukte bestanden", "wachtrij_mislukte_bestanden"),
    (2044, "Handmatige herkansing starten", "handmatige_herkansing"),
    (2045, "Aantal herkansingen instellen", "aantal_herkansingen_instellen"),
    (2046, "Overslaan en doorgaan", "overslaan_en_doorgaan"),
    (2047, "Hersteladvies bij fout", "hersteladvies_bij_fout"),
    (2048, "Gedeeltelijke inname hervatten", "gedeeltelijke_inname_hervatten"),
    (2049, "Foutbestand apart zetten", "foutbestand_apart_zetten"),
    (2050, "Herkansingslogboek bekijken", "herkansingslogboek"),
    (2051, "Beschadigde bestanden opnieuw lezen", "beschadigde_bestanden_opnieuw_lezen"),
    (2052, "Kaart opnieuw inlezen", "kaart_opnieuw_inlezen"),
    (2053, "Nieuwe poging vanaf begin", "nieuwe_poging_vanaf_begin"),
    (2054, "Blijvende fouten markeren", "blijvende_fouten_markeren"),
    (2055, "Foutmelding met stappenplan", "foutmelding_met_stappenplan"),
    (2056, "Terugval naar vorige versie", "terugval_naar_vorige_versie"),
    (2057, "Herstelrapport per draaidag", "herstelrapport_per_draaidag"),
    (2058, "Automatische pauze bij fouten", "automatische_pauze_bij_fouten"),
    (2059, "Controle na herstel", "controle_na_herstel"),
    (2060, "Hersteladvies per kaarttype", "hersteladvies_per_kaarttype"),
)


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel."""
    regels = ["Foutherstel en herkansing (3000-boek DA, 2041-2060)", "",
              f"{'OPTIE':<7}{'ONDERDEEL':<40}FUNCTIE"]
    for optie, titel, functie in OPTIES:
        regels.append(f"{optie:<7}{titel:<40}{functie}")
    regels += ["", "Wat de software niet zelf kan vaststellen:"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderdeel']}")
    return "\n".join(regels)
