"""Opslag, RAID en archief: groep C van het 250-boek (opties 37-53).

Deze module gaat over de vraag waar het materiaal *blijft*: niet alleen of een
kaart goed is ingelezen, maar of het ergens staat waar het tegen een kapotte schijf
bestand is en waar het jaren later nog terug te vinden is.

Per optie doet de module echt werk:

* **Hardware als bestemming** (37, 47, 53): twee schijven als één bestemming
  uitrekenen (bruikbare ruimte, spiegel, doorvoer), behuizingen op verbindingsfouten
  nakijken en vaste stationsletters en labels toewijzen.
* **Naar het archief toe** (38, 39, 49, 52): materiaal na goedkeuring naar een
  langzame archiefschijf verplaatsen, naar LTO-tape wegschrijven volgens een vaste
  catalogus, een productie terugzetten naar SSD, en warm/koud/offsite met eigen
  regels onderscheiden. Verplaatsen en terugzetten gebeurt met echte bestanden, maar
  uitsluitend in mappen die de aanroeper aanwijst.
* **Vastleggen** (40, 42, 43, 44, 45, 50): een bewaarbeleid per productie, een
  leesbaar opslaglabel, een vaste mapstructuur per klant, een archiefindex als
  bestand, een opslagrapport per maand, en een quarantainemap in plaats van direct
  weggooien.
* **Hercontrole** (46, 48, 52): twee schijven naast elkaar vergelijken en een
  geplande controle van oudere kopieën na een jaar.

Alles rekent met de standaardbibliotheek; er komt geen pakket bij.
"""
from __future__ import annotations

import json
import os
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path

#: Een terabyte zoals schijven hem opgeven (decimaal) en zoals het systeem hem telt.
TB = 1000 ** 4
TIB = 1024 ** 4
GB = 1000 ** 3


class OpslagError(ValueError):
    """Een opslag- of archiefhandeling die niet kan of niet zou moeten — met uitleg."""


def _als_datum(waarde: str | date | datetime) -> date:
    """Maak van tekst, datum of moment een datum; weiger iets anders luid."""
    if isinstance(waarde, datetime):
        return waarde.date()
    if isinstance(waarde, date):
        return waarde
    try:
        return date.fromisoformat(str(waarde))
    except ValueError as fout:
        raise OpslagError(f"'{waarde}' is geen datum (gebruik jjjj-mm-dd)") from fout


def _plus_dagen(vanaf: date, dagen: int) -> date:
    """Tel hele dagen bij een datum op."""
    return vanaf + timedelta(days=dagen)


def _tb(waarde: int) -> float:
    """Bytes naar terabytes, decimaal afgerond (zoals een schijf ze opgeeft)."""
    return round(waarde / TB, 3)


def _kader(regels: list[str], *, breedte: int = 48) -> str:
    """Zet regels in een kader; het label gebruikt dit."""
    streep = "+" + "-" * breedte + "+"
    uit = [streep]
    for regel in regels:
        uit.append("| " + f"{regel:<{breedte - 2}}" + " |")
    uit.append(streep)
    return "\n".join(uit)


# --------------------------------------------------------------------------
# 37: RAID-1 als bestemming — twee schijven als één, met dubbele veiligheid
# --------------------------------------------------------------------------

def raid1_bestemming(schijven: list[dict]) -> dict:
    """37 — Reken twee schijven om tot één RAID-1-bestemming.

    Elke schijf is een regel met `naam` en `capaciteit` (bytes) en eventueel `vrij`
    (bytes) en `snelheid_mbps`. De bruikbare ruimte van een spiegel is die van de
    *kleinste* schijf — de rest is verspilde ruimte. Bij schrijven is de doorvoer die
    van de traagste schijf (beide moeten immers alles wegschrijven); bij lezen mag de
    som van beide, omdat het lezen over de twee verdeeld kan worden.
    """
    if len(schijven) != 2:
        raise OpslagError("RAID-1 vraagt precies twee schijven.")
    a, b = schijven
    cap_a, cap_b = int(a.get("capaciteit", 0)), int(b.get("capaciteit", 0))
    if cap_a <= 0 or cap_b <= 0:
        raise OpslagError("Beide schijven hebben een capaciteit groter dan nul nodig.")
    bruikbaar = min(cap_a, cap_b)
    vrij = min(int(a.get("vrij", cap_a)), int(b.get("vrij", cap_b)))
    snel_a = float(a.get("snelheid_mbps", 0) or 0)
    snel_b = float(b.get("snelheid_mbps", 0) or 0)
    schrijven = min(snel_a, snel_b) if snel_a and snel_b else max(snel_a, snel_b)
    lezen = (snel_a + snel_b) if (snel_a and snel_b) else max(snel_a, snel_b)
    verspild = abs(cap_a - cap_b)
    return {
        "schijven": [a.get("naam", "?"), b.get("naam", "?")],
        "capaciteit_bytes": bruikbaar,
        "capaciteit_tb": _tb(bruikbaar),
        "vrij_bytes": vrij,
        "vrij_tb": _tb(vrij),
        "spiegelfactor": 2,
        "verspilde_bytes": verspild,
        "schrijven_mbps": round(schrijven, 1),
        "lezen_mbps": round(lezen, 1),
        "tekst": (f"RAID-1 van {a.get('naam', '?')} en {b.get('naam', '?')}: "
                  f"{_tb(bruikbaar)} TB bruikbaar, veilig tegen één kapotte schijf; "
                  f"schrijven {round(schrijven, 1)} MB/s, lezen {round(lezen, 1)} MB/s."),
    }


# --------------------------------------------------------------------------
# 38, 49, 50: echt verplaatsen of terugzetten — alleen in de opgegeven mappen
# --------------------------------------------------------------------------

def _kopieer_bomen(bron: Path, doel: Path, *, verplaatsen: bool) -> dict:
    """Kopieer (of verplaats) alle bestanden onder `bron` naar `doel`, met de mappen.

    Er wordt alleen geschreven onder `doel`; dat is de map die de aanroeper opgeeft.
    Bij `verplaatsen` worden de bronbestanden daarna verwijderd en blijven de lege
    mappen niet achter.
    """
    aantal, totaal = 0, 0
    for wortel, _, bestanden in os.walk(bron):
        for naam in bestanden:
            bronbestand = Path(wortel) / naam
            doelbestand = doel / bronbestand.relative_to(bron)
            doelbestand.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(bronbestand, doelbestand)
            totaal += bronbestand.stat().st_size
            if verplaatsen:
                bronbestand.unlink()
            aantal += 1
    if verplaatsen:
        for wortel, mappen, _ in os.walk(bron, topdown=False):
            for naam in mappen:
                try:
                    (Path(wortel) / naam).rmdir()
                except OSError:
                    pass  # niet leeg (bijvoorbeeld een reeds aanwezige map): laten staan
        try:
            bron.rmdir()  # de productiemap zelf mag weg als hij leeg is
        except OSError:
            pass
    return {"aantal": aantal, "bytes": totaal}


def naar_archiefschijf(productie: str, *, bron: str | Path, archief: str | Path,
                       goedgekeurd: bool = False) -> dict:
    """38 — Verplaats een goedgekeurde productie naar de langzame archiefschijf.

    Zonder goedkeuring wordt er niets verplaatst: het materiaal mag pas van de snelle
    SSD af als iemand heeft gezegd dat het klaar is. Bij goedkeuring worden alle
    bestanden onder `bron` naar `archief/<productie>` verplaatst en blijft het
    archief de enige plek waar ze staan.
    """
    bron, archief = Path(bron), Path(archief)
    if not goedgekeurd:
        return {"verplaatst": 0, "bytes": 0, "goedgekeurd": False,
                "tekst": f"'{productie}' gaat niet naar het archief: er is nog geen goedkeuring."}
    if not bron.is_dir():
        raise OpslagError(f"{bron} is geen map; er is niets om te verplaatsen.")
    doel = archief / productie
    uit = _kopieer_bomen(bron, doel, verplaatsen=True)
    return {"goedgekeurd": True, "verplaatst": uit["aantal"], "bytes": uit["bytes"],
            "tb": _tb(uit["bytes"]), "bestemming": str(doel),
            "tekst": (f"'{productie}' verplaatst naar het archief: {uit['aantal']} bestand(en), "
                      f"{_tb(uit['bytes'])} TB.")}


def zet_terug_uit_archief(productie: str, *, archief: str | Path, doel: str | Path) -> dict:
    """49 — Zet een productie vanuit het archief terug naar een SSD.

    Het archief blijft intact: er wordt gekopieerd, niet verplaatst. Zo blijft de
    archiefkopie de veilige plek, terwijl er tijdelijk een snelle werkkopie op de SSD
    staat.
    """
    archief, doel = Path(archief), Path(doel)
    bron = archief / productie
    if not bron.is_dir():
        raise OpslagError(f"'{productie}' staat niet in het archief ({bron}).")
    uit = _kopieer_bomen(bron, doel, verplaatsen=False)
    return {"aantal": uit["aantal"], "bytes": uit["bytes"], "tb": _tb(uit["bytes"]),
            "doel": str(doel),
            "tekst": (f"'{productie}' teruggezet naar {doel}: {uit['aantal']} bestand(en), "
                      f"{_tb(uit['bytes'])} TB; het archief blijft staan.")}


def verplaats_naar_quarantaine(bestanden: list[str | Path], *, quarantaine_map: str | Path,
                               nu: datetime | None = None) -> dict:
    """50 — Zet te verwijderen bestanden eerst apart in plaats van direct weg.

    Elk bestand wordt naar de quarantainemap verplaatst, met een tijdstempel vóór de
    naam zodat een tweede bestand met dezelfde naam de eerste niet overschrijft. Er
    wordt niets weggegooid; opruimen is een aparte, bewuste stap.
    """
    quarantaine_map = Path(quarantaine_map)
    quarantaine_map.mkdir(parents=True, exist_ok=True)
    moment = (nu or datetime.now()).strftime("%Y%m%d-%H%M%S")
    verplaatst, totaal = [], 0
    for bestand in bestanden:
        bron = Path(bestand)
        if not bron.is_file():
            continue
        doel = quarantaine_map / f"{moment}__{bron.name}"
        while doel.exists():
            doel = doel.with_name("_" + doel.name)
        shutil.move(str(bron), str(doel))
        totaal += doel.stat().st_size
        verplaatst.append({"bron": str(bron), "quarantaine": str(doel)})
    return {"verplaatst": verplaatst, "aantal": len(verplaatst), "bytes": totaal,
            "tekst": (f"{len(verplaatst)} bestand(en) in quarantaine gezet onder "
                      f"{quarantaine_map}; niets weggegooid.")}


# --------------------------------------------------------------------------
# 39: LTO-tapekoppeling — naar tape volgens een vaste catalogus
# --------------------------------------------------------------------------

def lto_catalogus(partijen: list[dict], *, tape_capaciteit_bytes: int) -> dict:
    """39 — Vul LTO-tapes in vaste volgorde en houd de catalogus bij.

    De partijen gaan in de gegeven volgorde op de tape; past de volgende niet meer,
    dan begint een nieuwe tape. Zo is van buitenaf te zien welke productie op welke
    tape staat — dat is precies wat een tapecatalogus moet weten, want een tape is
    zonder catalogus een blinde doos.
    """
    if tape_capaciteit_bytes <= 0:
        raise OpslagError("De capaciteit van een tape moet groter dan nul zijn.")
    tapes: list[dict] = []
    huidige = {"nummer": 1, "inhoud": [], "gebruikt_bytes": 0}
    for partij in partijen:
        grootte = int(partij.get("grootte", 0))
        if grootte > tape_capaciteit_bytes:
            raise OpslagError(f"'{partij.get('productie', '?')}' is groter dan één tape "
                              f"({_tb(grootte)} TB); splitsen is nodig.")
        if huidige["gebruikt_bytes"] + grootte > tape_capaciteit_bytes:
            tapes.append(huidige)
            huidige = {"nummer": len(tapes) + 1, "inhoud": [], "gebruikt_bytes": 0}
        huidige["inhoud"].append({"productie": partij.get("productie", "?"),
                                  "klant": partij.get("klant", ""), "grootte": grootte})
        huidige["gebruikt_bytes"] += grootte
    if huidige["inhoud"]:
        tapes.append(huidige)
    for tape in tapes:
        tape["vrij_bytes"] = tape_capaciteit_bytes - tape["gebruikt_bytes"]
        tape["gebruikt_tb"] = _tb(tape["gebruikt_bytes"])
        tape["vulgraad"] = round(tape["gebruikt_bytes"] / tape_capaciteit_bytes, 3)
    return {"tape_capaciteit_bytes": tape_capaciteit_bytes, "tape_capaciteit_tb":
            _tb(tape_capaciteit_bytes), "tapes": tapes, "aantal_tapes": len(tapes),
            "tekst": (f"{len(partijen)} partij(en) op {len(tapes)} tape(s) van "
                      f"{_tb(tape_capaciteit_bytes)} TB.")}


def schrijf_catalogus(catalogus: dict, pad: str | Path) -> Path:
    """39 — Zet de tape-catalogus als leesbaar bestand neer."""
    doel = Path(pad)
    doel.parent.mkdir(parents=True, exist_ok=True)
    regels = [f"LTO-catalogus — {catalogus['aantal_tapes']} tape(s) van "
              f"{catalogus['tape_capaciteit_tb']} TB", ""]
    for tape in catalogus["tapes"]:
        regels.append(f"Tape {tape['nummer']} ({tape['gebruikt_tb']} TB, "
                      f"{round(tape['vulgraad'] * 100, 1)}% vol):")
        for item in tape["inhoud"]:
            regels.append(f"  - {item['productie']}  [{item.get('klant', '')}]  "
                          f"{_tb(item['grootte'])} TB")
    doel.write_text("\n".join(regels) + "\n", encoding="utf-8")
    return doel


# --------------------------------------------------------------------------
# 40: bewaarbeleid per productie — hoe lang blijft het op de SSD?
# --------------------------------------------------------------------------

def bewaarbeleid(productie: str, *, dagen: int, vanaf: str | date | datetime,
                 nu: str | date | datetime | None = None) -> dict:
    """40 — Stel in hoe lang een productie op de snelle SSD blijft staan.

    Rekent uit tot welke datum het materiaal op de SSD blijft en of het nu al weg
    mag. Een negatieve termijn is onmogelijk en wordt geweigerd in plaats van stil
    als 'meteen weg' gelezen.
    """
    if dagen < 0:
        raise OpslagError("Een bewaartermijn kan niet negatief zijn.")
    begin = _als_datum(vanaf)
    vandaag = _als_datum(nu) if nu is not None else date.today()
    tot = _plus_dagen(begin, dagen)
    mag_weg = vandaag >= tot
    return {"productie": productie, "dagen": dagen, "vanaf": begin.isoformat(),
            "vervalt_op": tot.isoformat(), "mag_weg": mag_weg,
            "dagen_tot": (tot - vandaag).days,
            "tekst": (f"'{productie}' mag van de SSD: bewaartermijn van {dagen} dagen "
                      f"verstreken op {tot.isoformat()}."
                      if mag_weg else
                      f"'{productie}' blijft nog {dagen} dagen op de SSD tot "
                      f"{tot.isoformat()}.")}


# --------------------------------------------------------------------------
# 42: opslaglabel genereren — productie, datum en kaartnummers
# --------------------------------------------------------------------------

def opslaglabel(productie: str, klant: str, *, datum: str | date | datetime,
                kaartnummers: list[str], termijn_jaren: int | None = None) -> dict:
    """42 — Maak een leesbaar opslaglabel met productie, datum en kaartnummers.

    Het label is meteen een lap tekst (`tekst`) die afgedrukt of op de schijf
    geplakt kan worden, plus de losse velden zodat de gegevens ook in een bestand
    gezet kunnen worden.
    """
    vanaf = _als_datum(datum)
    kaarten = ", ".join(str(k) for k in kaartnummers) or "—"
    termijn = "onbeperkt" if termijn_jaren is None else f"{termijn_jaren} jaar"
    velden = {"productie": productie, "klant": klant, "datum": vanaf.isoformat(),
              "kaartnummers": list(kaartnummers), "termijn": termijn}
    regels = [
        "OPSLAGLABEL",
        f"Productie : {productie}",
        f"Klant     : {klant}",
        f"Datum     : {vanaf.isoformat()}",
        f"Kaarten   : {kaarten}",
        f"Bewaren   : {termijn}",
    ]
    label = dict(velden)
    label["tekst"] = _kader(regels)
    return label


def schrijf_opslaglabel(label: dict, pad: str | Path) -> Path:
    """42 — Zet een opgemaakt opslaglabel als bestand neer, zodat het afgedrukt kan worden."""
    doel = Path(pad)
    doel.parent.mkdir(parents=True, exist_ok=True)
    doel.write_text(label["tekst"] + "\n", encoding="utf-8")
    return doel


# --------------------------------------------------------------------------
# 43: mapstructuur per klant — een vaste structuur die alles terugvindbaar maakt
# --------------------------------------------------------------------------

#: De vaste mappen onder elke productie. De nummers houden de volgorde in de
#: bestandsbeheerder gelijk, wat zoeken met het oog sneller maakt.
KLANT_MAPPEN: tuple[str, ...] = ("01_RAW", "02_AUDIO", "03_PROXY", "04_MONTAGE",
                                 "05_DOCUMENTEN", "06_ARCHIEF")


def maak_klantstructuur(wortel: str | Path, klant: str, *, productie: str,
                        mappen: tuple[str, ...] = KLANT_MAPPEN) -> dict:
    """43 — Dwing de vaste mapstructuur af onder een klant en een productie.

    Er wordt uitsluitend onder `wortel` geschreven (de map die de aanroeper opgeeft).
    Wat al bestond blijft staan; wat nieuw is, wordt gemeld, zodat een tweede keer
    draaien geen kwaad kan.
    """
    wortel = Path(wortel)
    vindplaats = wortel / klant / productie
    aangemaakt, bestond_al = [], []
    for naam in mappen:
        doel = vindplaats / naam
        if doel.is_dir():
            bestond_al.append(str(doel))
        else:
            doel.mkdir(parents=True, exist_ok=True)
            aangemaakt.append(str(doel))
    return {"klant": klant, "productie": productie, "vindplaats": str(vindplaats),
            "aangemaakt": aangemaakt, "bestond_al": bestond_al,
            "tekst": (f"Structuur voor '{klant}/{productie}': {len(aangemaakt)} map(pen) "
                      f"aangemaakt, {len(bestond_al)} bestonden al.")}


# --------------------------------------------------------------------------
# 44: archiefindex — één bestand met alle producties, kaarten en locaties
# --------------------------------------------------------------------------

class Archiefindex:
    """44 — Eén bestand met alle gearchiveerde producties, kaarten en locaties.

    De index is een JSON-bestand met één regel per productie: klant, productie, de
    kaartnummers, de locatie (welke schijf of tape) en de grootte. Zo is met één blik
    te zien waar iets staat zonder elke schijf af te lopen.
    """

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def inhoud(self) -> list[dict]:
        """De hele index, oud naar nieuw."""
        if not self.pad.is_file():
            return []
        try:
            gegevens = json.loads(self.pad.read_text(encoding="utf-8"))
        except json.JSONDecodeError as fout:
            raise OpslagError(f"De archiefindex {self.pad} is onleesbaar: {fout}") from fout
        return list(gegevens) if isinstance(gegevens, list) else []

    def _bewaar(self, regels: list[dict]) -> None:
        self.pad.parent.mkdir(parents=True, exist_ok=True)
        self.pad.write_text(json.dumps(regels, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")

    def voeg_toe(self, *, productie: str, klant: str, kaarten: list[str], locatie: str,
                 grootte: int, nu: datetime | None = None) -> dict:
        """Schrijf één gearchiveerde productie in de index."""
        regel = {"productie": productie, "klant": klant,
                 "kaarten": [str(k) for k in kaarten], "locatie": locatie,
                 "grootte": int(grootte),
                 "datum": (nu or datetime.now()).isoformat(timespec="seconds")}
        regels = self.inhoud()
        regels.append(regel)
        self._bewaar(regels)
        return regel

    def zoek(self, *, klant: str = "", productie: str = "") -> list[dict]:
        """Zoek in de index op klant en/of productie."""
        uit = self.inhoud()
        if klant:
            uit = [r for r in uit if r.get("klant") == klant]
        if productie:
            uit = [r for r in uit if r.get("productie") == productie]
        return uit

    def totaal(self) -> dict:
        """Hoeveel er in de index staat: aantal producties en totale grootte."""
        regels = self.inhoud()
        return {"aantal": len(regels),
                "grootte": sum(int(r.get("grootte", 0)) for r in regels),
                "tb": _tb(sum(int(r.get("grootte", 0)) for r in regels)),
                "klanten": sorted({str(r.get("klant", "")) for r in regels})}


# --------------------------------------------------------------------------
# 45: opslagrapport per maand — groei per klant en per productie
# --------------------------------------------------------------------------

def _vorige_maand(maand: str) -> str:
    """De maand vóór 'jjjj-mm'."""
    jaar, nummer = int(maand[:4]), int(maand[5:7])
    if nummer == 1:
        return f"{jaar - 1:04d}-12"
    return f"{jaar:04d}-{nummer - 1:02d}"


def opslagrapport_per_maand(gebeurtenissen: list[dict], *, maand: str,
                            pad: str | Path | None = None) -> dict:
    """45 — Breng de groei per klant en per productie in één maand in beeld.

    `gebeurtenissen` zijn regels met `datum` (jjjj-mm-dd), `klant`, `productie` en
    `bytes`. Alleen de opgegeven maand telt mee; de groei is het verschil met de maand
    ervoor. Is er een `pad`, dan wordt het rapport ook als leesbaar bestand neergezet.
    """
    if "datum" in maand or len(maand) != 7:
        raise OpslagError("Geef de maand als 'jjjj-mm'.")
    vorige = _vorige_maand(maand)

    def per_klant(gekozen: str) -> dict[str, int]:
        uit: dict[str, int] = {}
        for regel in gebeurtenissen:
            if str(regel.get("datum", ""))[:7] != gekozen:
                continue
            naam = str(regel.get("klant") or "onbekend")
            uit[naam] = uit.get(naam, 0) + int(regel.get("bytes", 0))
        return uit

    def per_productie(gekozen: str) -> dict[str, int]:
        uit: dict[str, int] = {}
        for regel in gebeurtenissen:
            if str(regel.get("datum", ""))[:7] != gekozen:
                continue
            naam = str(regel.get("productie") or "onbekend")
            uit[naam] = uit.get(naam, 0) + int(regel.get("bytes", 0))
        return uit

    deze_klant, vorige_klant = per_klant(maand), per_klant(vorige)
    deze_prod = per_productie(maand)
    groei = {klant: deze_klant[klant] - vorige_klant.get(klant, 0) for klant in deze_klant}
    totaal = sum(deze_klant.values())

    regels = [f"Opslagrapport {maand}", "",
              f"Totaal deze maand: {_tb(totaal)} TB", "",
              f"{'KLANT':<24}{'DEZE MAAND':>12}{'VORIGE':>12}{'GROEI':>12}"]
    for klant in sorted(deze_klant):
        vorige_bytes = vorige_klant.get(klant, 0)
        regels.append(f"{klant:<24}{_tb(deze_klant[klant]):>12}{_tb(vorige_bytes):>12}"
                      f"{_tb(groei[klant]):>12}")
    regels += ["", "Per productie:"]
    for naam in sorted(deze_prod):
        regels.append(f"  {naam:<24}{_tb(deze_prod[naam]):>12} TB")
    tekst = "\n".join(regels)

    resultaat = {"maand": maand, "vorige_maand": vorige, "totaal_bytes": totaal,
                 "totaal_tb": _tb(totaal), "per_klant": dict(sorted(deze_klant.items())),
                 "per_productie": dict(sorted(deze_prod.items())),
                 "groei_per_klant": dict(sorted(groei.items())), "tekst": tekst}
    if pad is not None:
        doel = Path(pad)
        doel.parent.mkdir(parents=True, exist_ok=True)
        doel.write_text(tekst + "\n", encoding="utf-8")
        resultaat["rapport_pad"] = str(doel)
    return resultaat


# --------------------------------------------------------------------------
# 46: schijfvergelijking — twee SSD's naast elkaar
# --------------------------------------------------------------------------

#: De punten waarop twee schijven vergeleken worden en of hoger beter is.
VERGELIJK_PUNTEN: tuple[tuple[str, str, bool], ...] = (
    ("capaciteit_bytes", "capaciteit", True),
    ("vrij_bytes", "vrije ruimte", True),
    ("lees_mbps", "leessnelheid", True),
    ("schrijf_mbps", "schrijfsnelheid", True),
    ("leeftijd_jaren", "leeftijd", False),
    ("fouten", "fouten", False),
)


def vergelijk_schijven(schijf_a: dict, schijf_b: dict) -> dict:
    """46 — Zet twee SSD's naast elkaar op snelheid, leeftijd en vrije ruimte.

    Per punt wordt bepaald wie wint ('a', 'b' of 'gelijk'), en op het eind welk van de
    twee schijven het eerst aan vervanging toe is: de oudste met de meeste fouten.
    """
    regels, punten_winst = [], {"a": 0, "b": 0, "gelijk": 0}
    for sleutel, label, hoger_beter in VERGELIJK_PUNTEN:
        waarde_a = schijf_a.get(sleutel)
        waarde_b = schijf_b.get(sleutel)
        if waarde_a is None or waarde_b is None:
            winnaar = "gelijk"
        elif waarde_a == waarde_b:
            winnaar = "gelijk"
        elif (waarde_a > waarde_b) == hoger_beter:
            winnaar = "a"
        else:
            winnaar = "b"
        punten_winst[winnaar] += 1
        regels.append({"punt": label, "a": waarde_a, "b": waarde_b, "winnaar": winnaar})

    leeftijd_a = float(schijf_a.get("leeftijd_jaren", 0) or 0)
    leeftijd_b = float(schijf_b.get("leeftijd_jaren", 0) or 0)
    fouten_a = int(schijf_a.get("fouten", 0) or 0)
    fouten_b = int(schijf_b.get("fouten", 0) or 0)
    risico_a, risico_b = leeftijd_a + fouten_a, leeftijd_b + fouten_b
    vervangen = "a" if risico_a > risico_b else ("b" if risico_b > risico_a else "geen")
    naam_a = schijf_a.get("naam", "A")
    naam_b = schijf_b.get("naam", "B")
    vervang_naam = naam_a if vervangen == "a" else (naam_b if vervangen == "b" else "")
    return {"punten": regels, "winst": punten_winst, "vervangen_eerst": vervangen,
            "naam_a": naam_a, "naam_b": naam_b,
            "tekst": (f"{naam_a} wint {punten_winst['a']} punt(en), {naam_b} "
                      f"{punten_winst['b']}; " +
                      (f"{vervang_naam} is het eerst aan vervanging toe."
                       if vervang_naam else "geen van beide steekt eruit."))}


# --------------------------------------------------------------------------
# 47: behuizingen monitoren — verbindingsfouten op USB en Thunderbolt
# --------------------------------------------------------------------------

def monitor_behuizingen(metingen: list[dict], *, fout_grens: int = 3) -> dict:
    """47 — Controleer USB- en Thunderbolt-behuizingen op verbindingsfouten.

    `metingen` zijn regels met `behuizing`, `verbinding` (usb/thunderbolt) en `fouten`.
    Een behuizing met meer dan `fout_grens` fouten, of met herverbindingen, is
    verdacht: een haperende behuizing lijkt op een haperende schijf en kost zo een
    halve dag zoeken.
    """
    per_behuizing: dict[str, dict] = {}
    for regel in metingen:
        naam = str(regel.get("behuizing", "?"))
        staat = per_behuizing.setdefault(naam, {
            "verbinding": str(regel.get("verbinding", "")), "fouten": 0, "herverbindingen": 0})
        staat["fouten"] += int(regel.get("fouten", 0) or 0)
        staat["herverbindingen"] += int(regel.get("herverbindingen", 0) or 0)
    verdacht = [naam for naam, staat in per_behuizing.items()
                if staat["fouten"] > fout_grens or staat["herverbindingen"] > 0]
    return {"per_behuizing": dict(sorted(per_behuizing.items())), "verdacht": verdacht,
            "tekst": ("Alle behuizingen doen het rustig." if not verdacht else
                      "Verdachte behuizing(en): " + ", ".join(verdacht) +
                      " — kabel of poort nakijken.")}


# --------------------------------------------------------------------------
# 48: controle na een jaar — een geplande hercontrole van oudere kopieën
# --------------------------------------------------------------------------

def controle_na_een_jaar(partijen: list[dict], *, nu: str | date | datetime | None = None,
                         jaren: int = 1) -> dict:
    """48 — Kijk welke oudere kopieën na een jaar weer gecontroleerd moeten worden.

    Elke partij draagt `productie` en `laatste_controle` (jjjj-mm-dd). Is die langer
    dan `jaren` geleden, dan staat de partij op de lijst om opnieuw te controleren —
    een kopie die niemand nakijkt is geen bewezen kopie.
    """
    if jaren <= 0:
        raise OpslagError("Het controle-interval moet groter dan nul zijn.")
    vandaag = _als_datum(nu) if nu is not None else date.today()
    grens_dagen = int(round(jaren * 365))
    aan_de_beurt, op_tijd = [], []
    for partij in partijen:
        naam = str(partij.get("productie", "?"))
        laatste = partij.get("laatste_controle")
        if not laatste:
            aan_de_beurt.append({"productie": naam, "laatste_controle": "",
                                 "dagen_geleden": None})
            continue
        moment = _als_datum(laatste)
        verstreken = (vandaag - moment).days
        regel = {"productie": naam, "laatste_controle": moment.isoformat(),
                 "dagen_geleden": verstreken}
        (aan_de_beurt if verstreken >= grens_dagen else op_tijd).append(regel)
    return {"aan_de_beurt": aan_de_beurt, "op_tijd": op_tijd, "interval_dagen": grens_dagen,
            "tekst": (f"{len(aan_de_beurt)} van de {len(partijen)} kopie(ën) toe aan een "
                      f"hercontrole.")}


# --------------------------------------------------------------------------
# 52: meerdere archieflagen — warm, koud en offsite met eigen regels
# --------------------------------------------------------------------------

#: De drie archieflagen. Elke laag heeft een eigen medium, een eigen termijn en een
#: eigen kostenpost per terabyte, zodat een keuze niet op gevoel hoeft.
ARCHIEF_LAGEN: dict[str, dict] = {
    "warm": {"medium": "SSD-archiefschijf", "toegang": "direct",
             "kosten_per_tb": 40.0, "toegangstermijn_dagen": 90},
    "koud": {"medium": "LTO-tape", "toegang": "binnen een dag",
             "kosten_per_tb": 8.0, "toegangstermijn_dagen": 30},
    "offsite": {"medium": "tape buiten het pand", "toegang": "binnen een week",
                "kosten_per_tb": 12.0, "toegangstermijn_dagen": 365},
}


def archieflaag(naam: str) -> dict:
    """52 — De regels van één archieflaag (warm, koud of offsite)."""
    kaal = (naam or "").strip().casefold()
    if kaal not in ARCHIEF_LAGEN:
        raise OpslagError(f"Onbekende archieflaag '{naam}'. Kies uit: "
                          + ", ".join(sorted(ARCHIEF_LAGEN)) + ".")
    return {"naam": kaal, **ARCHIEF_LAGEN[kaal]}


def kies_archieflaag(dagen_onbekeken: int, *, kritiek: bool = False) -> dict:
    """52 — Kies de juiste archieflaag op grond van hoe recent iets nodig is.

    Materiaal dat vaak terugkomt hoort warm te staan; wat lang onbekeken bleef mag
    koud, en kritieke of gevoelige partijen horen offsite. Zo krijgen de lagen elk hun
    eigen regel in plaats van dat alles op één hoop terechtkomt.
    """
    if dagen_onbekeken <= ARCHIEF_LAGEN["warm"]["toegangstermijn_dagen"]:
        laag = "warm"
    elif dagen_onbekeken <= ARCHIEF_LAGEN["offsite"]["toegangstermijn_dagen"]:
        laag = "koud"
    else:
        laag = "offsite"
    if kritiek:
        laag = "offsite"
    keuze = archieflaag(laag)
    return {"laag": laag, "dagen_onbekeken": dagen_onbekeken, "kritiek": kritiek,
            **keuze,
            "tekst": (f"{dagen_onbekeken} dagen onbekeken"
                      + (", kritieke partij" if kritiek else "")
                      + f": laag '{laag}' ({keuze['medium']}).")}


# --------------------------------------------------------------------------
# 53: vaste stationsletters — vaste letters en labels per SSD
# --------------------------------------------------------------------------

def stationsletter_toewijzen(schijven: list[dict], *,
                             letters: tuple[str, ...] = ("S", "T", "U", "V")) -> dict:
    """53 — Dwing vaste stationsletters en labels af per SSD.

    Elke schijf is een regel met `label` (een vaste naam, bijvoorbeeld 'SSD-A') en
    eventueel `station`. Er wordt een vaste letter per label toegewezen; twee schijven
    mogen nooit dezelfde letter krijgen, want dan schrijft de ingest naar de verkeerde
    schijf. Een al bezette of dubbel gebruikte letter wordt geweigerd.
    """
    if len(schijven) > len(letters):
        raise OpslagError(f"Er zijn {len(schijven)} schijven maar {len(letters)} letters "
                          f"beschikbaar.")
    toewijzing: dict[str, str] = {}
    gebruikt: set[str] = set()
    for index, schijf in enumerate(schijven):
        label = str(schijf.get("label", f"SSD-{index + 1}"))
        if schijf.get("station"):
            station = str(schijf["station"]).upper()
        else:
            station = next((letter for letter in letters if letter not in gebruikt), "")
        if station not in letters:
            raise OpslagError(f"'{station}' is geen vaste letter; kies uit "
                              + ", ".join(letters) + ".")
        if station in gebruikt:
            raise OpslagError(f"Letter {station} wordt al gebruikt; twee schijven mogen "
                              "niet dezelfde letter hebben.")
        gebruikt.add(station)
        toewijzing[label] = station
    return {"toewijzing": toewijzing, "letters": sorted(toewijzing.values()),
            "tekst": "; ".join(f"{label} → {station}" for label, station in toewijzing.items())
                    or "Geen schijven om een letter aan te geven."}


# --------------------------------------------------------------------------
# beschrijving voor op de opdrachtregel
# --------------------------------------------------------------------------

#: De vijftien opties van groep C met de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (37, "RAID-1 als bestemming", "raid1_bestemming"),
    (38, "Archiefschijf na goedkeuring", "naar_archiefschijf"),
    (39, "LTO-tapekoppeling", "lto_catalogus"),
    (40, "Bewaarbeleid per productie", "bewaarbeleid"),
    (42, "Opslaglabel genereren", "opslaglabel"),
    (43, "Mapstructuur per klant", "maak_klantstructuur"),
    (44, "Archiefindex", "Archiefindex"),
    (45, "Opslagrapport per maand", "opslagrapport_per_maand"),
    (46, "Schijfvergelijking", "vergelijk_schijven"),
    (47, "Behuizingen monitoren", "monitor_behuizingen"),
    (48, "Controle na een jaar", "controle_na_een_jaar"),
    (49, "Terugzetten uit archief", "zet_terug_uit_archief"),
    (50, "Quarantainemap", "verplaats_naar_quarantaine"),
    (52, "Meerdere archieflagen", "kies_archieflaag"),
    (53, "Vaste stationsletters", "stationsletter_toewijzen"),
)


def beschrijf() -> str:
    """Een leesbare tabel van de groep, voor op de opdrachtregel."""
    regels = ["Opslag, RAID en archief (250-boek 37-53)", "",
              f"{'OPTIE':<7}{'ONDERDEEL':<30}FUNCTIE"]
    for optie, titel, functie in OPTIES:
        regels.append(f"{optie:<7}{titel:<30}{functie}")
    regels += ["", "Archieflagen:"]
    for naam in sorted(ARCHIEF_LAGEN):
        laag = ARCHIEF_LAGEN[naam]
        regels.append(f"  {naam:<9}{laag['medium']:<24}"
                      f"EUR {laag['kosten_per_tb']:.0f}/TB  ({laag['toegang']})")
    return "\n".join(regels)


def reserveschijf(schijven: list[dict], *, nu: "str | date | datetime | None" = None,
                  max_leeftijd_dagen: int = 180) -> dict:
    """315 (500-boek) — Een geteste schijf op voorraad, klaar om een kapotte te vervangen.

    Alleen schijven die als reserve staan en waarvan de laatste test niet te oud is, komen
    in aanmerking. Is er geen bruikbare reserve, dan zegt de functie dat met zoveel woorden
    in plaats van een schijf aan te wijzen die nooit getest is: een reserve die je niet
    getest hebt, is geen reserve.
    """
    if not schijven:
        raise OpslagError("Geef minstens één schijf mee om een reserve uit te kiezen.")
    nu_datum = _als_datum(nu) if nu else date.today()
    reserves, verouderd, bruikbaar = [], [], []
    for schijf in schijven:
        naam = str(schijf.get("naam") or "?")
        if not schijf.get("reserve"):
            continue
        laatste = _als_datum(schijf["laatste_test"]) if schijf.get("laatste_test") else None
        leeftijd = (nu_datum - laatste).days if laatste else None
        getest = bool(schijf.get("getest_ok"))
        regel = {"naam": naam, "laatste_test": laatste.isoformat() if laatste else None,
                 "leeftijd_dagen": leeftijd, "getest_ok": getest}
        reserves.append(regel)
        if laatste is None:
            verouderd.append({**regel, "reden": "nooit getest"})
        elif leeftijd is not None and leeftijd > max_leeftijd_dagen:
            verouderd.append({**regel, "reden": f"test is {leeftijd} dagen oud, grens is "
                                               f"{max_leeftijd_dagen}"})
        elif not getest:
            verouderd.append({**regel, "reden": "de laatste test is niet geslaagd"})
        else:
            bruikbaar.append(regel)

    if not reserves:
        return {"gekozen": None, "bruikbaar": [], "verouderd": [], "reserves": 0,
                "tekst": "Er staat geen enkele schijf als reserve geregistreerd; zet er één klaar "
                         "en test hem voordat je hem nodig hebt."}
    if not bruikbaar:
        return {"gekozen": None, "bruikbaar": [], "verouderd": verouderd, "reserves": len(reserves),
                "tekst": f"Alle {len(reserves)} gereserveerde schijf(en) zijn onbruikbaar "
                         f"({'; '.join(v['reden'] for v in verouderd)}). Test een schijf voordat "
                         f"je erop vertrouwt."}

    bruikbaar.sort(key=lambda r: (r["leeftijd_dagen"], r["naam"]))
    gekozen = bruikbaar[0]
    tekst = (f"Reserve '{gekozen['naam']}' is het meest recent getest "
             f"({gekozen['leeftijd_dagen']} dagen geleden) en mag een kapotte schijf vervangen.")
    if verouderd:
        tekst += (f" Let op: {len(verouderd)} andere reserve(s) zijn niet meer bruikbaar: "
                  f"{'; '.join(v['naam'] + ' — ' + v['reden'] for v in verouderd)}.")
    return {"gekozen": gekozen["naam"], "bruikbaar": bruikbaar, "verouderd": verouderd,
            "reserves": len(reserves), "tekst": tekst}

