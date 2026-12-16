"""Bedrijfscontinuïteit en groei: groepen X en Z van het 500-boek (464-499).

Deze module gaat over twee vragen die een innameset gaande houden: *blijft het
werk doorgaan als er iets uitvalt?* (groep X, bedrijfscontinuïteit) en *groeit de
set mee als er meer of zwaarder materiaal langskomt?* (groep Z, toekomst en groei).

Geen van de veertien opties is een tabel met enkel tekst. Elke optie is een
functie die echt iets doet of echt iets uitrekent:

* **Rekenen aan noodstroom** (464): uit het gemeten verbruik en de accucapaciteit
  volgt de overbrugtijd, met de vraag of dat lang genoeg is om veilig af te ronden.
* **Een back-up die je terugleest** (476, 477): de instellingen en het logboek
  worden als JSON weggeschreven en meteen weer ingelezen en vergeleken; klopt het
  niet, dan zegt de functie dat in plaats van te doen alsof.
* **Een hersteltest** (478): een back-up wordt in een proefmap teruggezet en
  nagekeken; er wordt nergens anders geschreven dan in de map die je aanwijst.
* **De grenzen opzoeken** (485-488): of de machine, het bestandssysteem en het
  netwerk een groter volume, een sneller netwerk, 8K of een HDR-stroom aankunnen,
  met de echte eisen per geval (bestandslimieten, de traagste schakel, de
  bitdiepte).
* **Eerlijk zijn over wat nog niet bestaat** (489, 490, 491, 498, 499): deze
  functies leveren een plan en de grenzen — wat kan wél, wat niet — en beweren
  nergens dat de software het al doet; het veld ``gebouwd`` staat op ``False``.
* **Een koppelvlak als contract** (496): de beschikbare opdrachten worden uit de
  echte opdrachtregel gelezen, niet overgetypt.

De schrijf- en terugleesfuncties (476, 477, 478) schrijven uitsluitend in de map
die de aanroeper opgeeft en raken geen bestaande administratie aan.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

from applicatie import app_settings
#: De map waarin deze module staat; de opdrachtregel wordt hiernaast gezocht.
REPO = Path(__file__).resolve().parents[1]  # de wortel van het project, niet de map

#: De veertien opties van groep X en Z, in nummervolgorde. Per optie het nummer,
#: de titel uit het optieboek en de naam van de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (464, "Noodstroom", "overbrugtijd"),
    (476, "Back-up van instellingen", "backup_instellingen"),
    (477, "Back-up van het logboek", "backup_logboek"),
    (478, "Hersteltest", "hersteltest"),
    (485, "Grotere volumes", "toets_groot_volume"),
    (486, "Snellere netwerken", "toets_sneller_netwerk"),
    (487, "8K-materiaal", "toets_8k"),
    (488, "HDR-workflow", "toets_hdr"),
    (489, "Automatische transcriptie", "plan_transcriptie"),
    (490, "Beeldherkenning", "plan_beeldherkenning"),
    (491, "Scènedetectie", "plan_scenedetectie"),
    (496, "Eigen koppelvlak", "koppelvlak_contract"),
    (498, "Mobiele app", "mobiel_toegang"),
    (499, "Status op afstand", "status_op_afstand"),
)

#: Welke opties tot welke groep horen, zodat de tabel ze gescheiden kan tonen.
GROEP_X: tuple[int, ...] = (464, 476, 477, 478)
GROEP_Z: tuple[int, ...] = (485, 486, 487, 488, 489, 490, 491, 496, 498, 499)

GIB = 1024 ** 3
TIB = 1024 ** 4
PIB = 1024 ** 5
EIB = 1024 ** 6


class ContinuiteitError(ValueError):
    """Een handeling die niet kan, of een waarde die niet klopt, met de reden erbij."""


# --------------------------------------------------------------------------
# Hulpmiddelen
# --------------------------------------------------------------------------

def _ruimte(waarde: float) -> str:
    """Zet bytes om naar een leesbare maat, zonder 40 MB als '0,0 GB' te tonen."""
    grootte = float(waarde)
    for eenheid in ("B", "kB", "MB", "GB", "TB", "PB"):
        if abs(grootte) < 1024.0 or eenheid == "PB":
            return f"{grootte:.1f} {eenheid}"
        grootte /= 1024.0
    return f"{grootte:.1f} PB"


# --------------------------------------------------------------------------
# 464: noodstroom
# --------------------------------------------------------------------------

def overbrugtijd(verbruik_watt: float, accu_wattuur: float, *,
                 rendement: float = 0.85, nodige_minuten: float | None = None) -> dict:
    """464 — Reken uit hoe lang een noodstroomvoorziening deze set overbrugt.

    ``verbruik_watt`` is het gemeten verbruik van de set (lees het af met een
    verbruiksmeter of een stekker die het vermogen meet), ``accu_wattuur`` is de
    capaciteit van de accu in de voorziening. ``rendement`` is het deel van de
    accu-energie dat werkelijk bij de apparatuur komt; een dubbele conversie
    (accu → gelijkstroom → wisselstroom) kost gauw tien tot vijftien procent.

    Met ``nodige_minuten`` vergelijkt de functie de uitkomst met de tijd die nodig
    is om een ingest netjes af te ronden; is de overbrugtijd korter, dan zegt de
    functie dat er te weinig tijd is in plaats van te doen alsof het past.
    """
    if verbruik_watt <= 0:
        raise ContinuiteitError("Het verbruik moet groter dan nul zijn om iets te kunnen rekenen.")
    if accu_wattuur <= 0:
        raise ContinuiteitError("De accucapaciteit moet groter dan nul zijn.")
    if not 0 < rendement <= 1:
        raise ContinuiteitError("Het rendement hoort tussen nul en één te liggen.")

    beschikbaar_wattuur = accu_wattuur * rendement
    uren = beschikbaar_wattuur / verbruik_watt
    seconden = uren * 3600.0
    uit = {
        "verbruik_watt": verbruik_watt,
        "accu_wattuur": accu_wattuur,
        "rendement": rendement,
        "beschikbaar_wattuur": round(beschikbaar_wattuur, 2),
        "seconden": round(seconden, 1),
        "minuten": round(seconden / 60.0, 1),
        "uren": round(uren, 2),
    }
    if nodige_minuten is None:
        uit["genoeg"] = None
        uit["tekst"] = (f"Bij {verbruik_watt:.0f} W verbruik overbrugt een accu van "
                        f"{accu_wattuur:.0f} Wh ongeveer {seconden / 60.0:.0f} minuten.")
        return uit
    genoeg = seconden >= nodige_minuten * 60.0
    uit["nodige_minuten"] = nodige_minuten
    uit["genoeg"] = genoeg
    uit["tekst"] = (
        f"Bij {verbruik_watt:.0f} W verbruik overbrugt de voorziening ongeveer "
        f"{seconden / 60.0:.0f} minuten; dat is "
        + ("genoeg" if genoeg else "te kort")
        + f" voor de {nodige_minuten:.0f} minuten die nodig zijn om netjes af te ronden.")
    return uit


# --------------------------------------------------------------------------
# 476-478: back-up en hersteltest
# --------------------------------------------------------------------------

#: De vaste bestandsnamen van de back-ups.
INSTELLINGEN_BACKUP = "instellingen-backup.json"
LOGBOEK_BACKUP = "logboek-backup.json"


def _schrijf_en_lees_terug(gegevens, pad: Path) -> dict:
    """Schrijf JSON weg en lees het meteen terug; klopt het niet, dan blijkt dat hier.

    Zo is de belofte 'de back-up is geschreven' een nagekeken feit en geen aanname:
    blijkt het bestand op schijf anders te zijn dan wat we schreven, dan zegt de
    functie dat met zoveel woorden.
    """
    tekst = json.dumps(gegevens, ensure_ascii=False, indent=2, sort_keys=True)
    pad.write_text(tekst, encoding="utf-8")
    terug = json.loads(pad.read_text(encoding="utf-8"))
    return {
        "pad": str(pad),
        "bytes": len(tekst.encode("utf-8")),
        "sha256": hashlib.sha256(tekst.encode("utf-8")).hexdigest(),
        "gecontroleerd": terug == gegevens,
    }


def backup_instellingen(instellingen, map_: str | Path, *, naam: str = INSTELLINGEN_BACKUP) -> dict:
    """476 — Schrijf een back-up van de instellingen als JSON weg en lees hem terug.

    ``instellingen`` is een woordenboek (of een :class:`app_settings.SettingsStore`,
    waarvan de stand dan wordt gebruikt). Er wordt alleen in ``map_`` geschreven; de
    bestaande instellingen van de app worden niet aangeraakt. De terugleescontrole
    zit in de uitkomst: ``gecontroleerd`` is alleen waar als het weggeschreven
    bestand precies dezelfde sleutels en waarden teruggeeft.
    """
    gegevens = instellingen.as_dict() if hasattr(instellingen, "as_dict") else dict(instellingen)
    map_ = Path(map_)
    if not map_.is_dir():
        raise ContinuiteitError(f"{map_} bestaat niet; de back-up schrijft nergens anders.")
    uit = _schrijf_en_lees_terug(gegevens, map_ / naam)
    uit.update({"sleutels": len(gegevens), "naam": naam})
    uit["tekst"] = (f"Instellingenback-up geschreven naar {uit['pad']} "
                    f"({len(gegevens)} sleutels, "
                    + ("nagekeken en gelijk" if uit["gecontroleerd"] else "maar het teruglezen WIJKT AF")
                    + ").")
    return uit


def herstel_instellingen(pad: str | Path) -> dict:
    """476 — Lees een instellingenback-up terug en vergelijk hem met de standaardinstellingen.

    Zo is te zien of een back-up bij deze versie van de software hoort: een sleutel
    die de software niet kent heet ``onbekend``, en een standaardinstelling die in de
    back-up ontbreekt heet ``ontbreekt``. Er wordt niets stil ingevuld.
    """
    pad = Path(pad)
    if not pad.is_file():
        raise ContinuiteitError(f"Geen instellingenback-up gevonden op {pad}.")
    gegevens = json.loads(pad.read_text(encoding="utf-8"))
    if not isinstance(gegevens, dict):
        raise ContinuiteitError(f"{pad} is geen instellingenback-up (geen JSON-object).")
    standaard = app_settings.DEFAULTS
    onbekend = sorted(sleutel for sleutel in gegevens if sleutel not in standaard)
    ontbreekt = sorted(sleutel for sleutel in standaard if sleutel not in gegevens)
    return {
        "pad": str(pad),
        "instellingen": gegevens,
        "aantal": len(gegevens),
        "onbekend": onbekend,
        "ontbreekt": ontbreekt,
        "tekst": (f"{len(gegevens)} instellingen gelezen"
                  + (f"; onbekend bij deze versie: {', '.join(onbekend)}" if onbekend else "")
                  + (f"; ontbreekt: {', '.join(ontbreekt)}" if ontbreekt else "") + "."),
    }


def backup_logboek(regels: list[dict], map_: str | Path, *, naam: str = LOGBOEK_BACKUP) -> dict:
    """477 — Schrijf een back-up van het logboek als JSON weg en lees hem terug.

    ``regels`` is de logboekinhoud (bijvoorbeeld ``AccountsStore.audit_log()``). De
    regels worden genummerd bewaard, zodat na een herstel te zien is dat er niets
    tussenuit is gevallen. Het schrijven en teruglezen gebeurt in ``map_`` en nergens
    anders; ``gecontroleerd`` meldt of de teruggelezen inhoud gelijk is aan wat er
    werd geschreven.
    """
    lijst = [dict(regel) for regel in regels]
    map_ = Path(map_)
    if not map_.is_dir():
        raise ContinuiteitError(f"{map_} bestaat niet; de back-up schrijft nergens anders.")
    uit = _schrijf_en_lees_terug(lijst, map_ / naam)
    uit.update({"regels": len(lijst), "naam": naam})
    uit["tekst"] = (f"Logboekback-up geschreven naar {uit['pad']} "
                    f"({len(lijst)} regel(s), "
                    + ("nagekeken en gelijk" if uit["gecontroleerd"] else "maar het teruglezen WIJKT AF")
                    + ").")
    return uit


def hersteltest(backup_pad: str | Path, proef_map: str | Path) -> dict:
    """478 — Zet een back-up terug in een proefmap en kijk of alles er weer is.

    De back-up wordt gelezen, in ``proef_map`` opnieuw weggeschreven en daaruit
    teruggelezen. Klopt de teruggelezen inhoud met de bron, dan is de back-up te
    gebruiken. Ontbreekt er iets (een sleutel bij de instellingen, een regel bij het
    logboek), dan staat dat in ``verschillen``. Er wordt uitsluitend in ``proef_map``
    geschreven; de echte administratie blijft ongemoeid.
    """
    backup_pad = Path(backup_pad)
    if not backup_pad.is_file():
        raise FileNotFoundError(f"Geen back-up gevonden op {backup_pad}.")
    proef_map = Path(proef_map)
    if not proef_map.is_dir():
        raise ContinuiteitError(f"{proef_map} bestaat niet; de hersteltest schrijft nergens anders.")

    bron = json.loads(backup_pad.read_text(encoding="utf-8"))
    doel = proef_map / backup_pad.name
    gezet = _schrijf_en_lees_terug(bron, doel)
    terug = json.loads(doel.read_text(encoding="utf-8"))

    verschillen: list[str] = []
    if isinstance(bron, dict) and isinstance(terug, dict):
        for sleutel in sorted(set(bron) | set(terug)):
            if sleutel not in terug:
                verschillen.append(f"sleutel ontbreekt: {sleutel}")
            elif sleutel not in bron:
                verschillen.append(f"onverwachte sleutel: {sleutel}")
            elif bron[sleutel] != terug[sleutel]:
                verschillen.append(f"andere waarde bij: {sleutel}")
        aantal_bron = len(bron)
    elif isinstance(bron, list) and isinstance(terug, list):
        if len(bron) != len(terug):
            verschillen.append(f"aantal regels wijkt af: {len(bron)} tegen {len(terug)}")
        for nummer, (verwacht, gevonden) in enumerate(zip(bron, terug), start=1):
            if verwacht != gevonden:
                verschillen.append(f"regel {nummer} wijkt af")
        aantal_bron = len(bron)
    else:
        verschillen.append("de back-up en het teruggelezen bestand zijn niet van hetzelfde soort")
        aantal_bron = 0

    klopt = not verschillen
    return {
        "backup": str(backup_pad),
        "proef_map": str(proef_map),
        "gezet": gezet["pad"],
        "aantal_bron": aantal_bron,
        "verschillen": verschillen,
        "klopt": klopt,
        "tekst": (f"Hersteltest in {proef_map}: "
                  + ("alles kwam terug zoals het er was."
                     if klopt else f"{len(verschillen)} verschil(len) gevonden.")),
    }


# --------------------------------------------------------------------------
# 485-488: de grenzen van machine, netwerk en formaat
# --------------------------------------------------------------------------

#: Wat elk bestandssysteem aankan. De waarden zijn de grenzen die de fabrikant en de
#: specificatie noemen; ze staan hier zodat de software niet hoeft te gokken.
BESTANDSSYSTEMEN: dict[str, dict] = {
    "fat32": {"max_bestand_bytes": 4 * GIB - 1, "max_volume_bytes": 2 * TIB,
              "let_op": "Een bestand groter dan 4 GiB past niet op FAT32."},
    "exfat": {"max_bestand_bytes": 16 * EIB, "max_volume_bytes": 128 * PIB,
              "let_op": "Bedacht voor kaarten en losse schijven; prima voor grote bestanden."},
    "ntfs": {"max_bestand_bytes": 16 * TIB, "max_volume_bytes": 256 * TIB,
             "let_op": "Heeft de grootste bestanden van de gangbare Windows-bestandssystemen."},
    "ext4": {"max_bestand_bytes": 16 * TIB, "max_volume_bytes": 1 * EIB,
             "let_op": "De standaard op Linux; grote bestanden zijn geen probleem."},
    "apfs": {"max_bestand_bytes": 8 * EIB, "max_volume_bytes": 8 * EIB,
             "let_op": "De standaard op de Mac; ruim genoeg voor groot materiaal."},
}


def toets_groot_volume(omvang_bytes: float, vrije_ruimte_bytes: float, *,
                       bestandssysteem: str = "exfat",
                       grootste_bestand_bytes: float | None = None) -> dict:
    """485 — Kan deze machine een groter volume aan, en dit bestandssysteem dat ook?

    De functie kijkt naar drie echte eisen: is er genoeg vrije ruimte voor het hele
    volume, past het grootste losse bestand binnen de bestandslimiet van het
    bestandssysteem, en past het volume binnen de volumelimiet ervan. Een onbekend
    bestandssysteem wordt eerlijk als ``niet te beoordelen`` gemeld.
    """
    knelpunten: list[str] = []
    tekort = float(omvang_bytes) - float(vrije_ruimte_bytes)
    if tekort > 0:
        knelpunten.append(f"Te weinig vrije ruimte: {_ruimte(tekort)} tekort.")

    fs = BESTANDSSYSTEMEN.get(str(bestandssysteem).lower())
    onbekend = fs is None
    if fs is not None:
        if grootste_bestand_bytes is not None and grootste_bestand_bytes > fs["max_bestand_bytes"]:
            knelpunten.append(
                f"Een bestand van {_ruimte(grootste_bestand_bytes)} past niet op "
                f"{bestandssysteem} (maximaal {_ruimte(fs['max_bestand_bytes'])}).")
        if omvang_bytes > fs["max_volume_bytes"]:
            knelpunten.append(
                f"Het volume van {_ruimte(omvang_bytes)} is groter dan "
                f"{bestandssysteem} aankan ({_ruimte(fs['max_volume_bytes'])}).")

    kan = None if onbekend else not knelpunten
    return {
        "omvang_bytes": float(omvang_bytes),
        "vrije_ruimte_bytes": float(vrije_ruimte_bytes),
        "bestandssysteem": bestandssysteem,
        "onbekend_bestandssysteem": onbekend,
        "knelpunten": knelpunten,
        "kan": kan,
        "let_op": fs["let_op"] if fs else "Dit bestandssysteem staat niet in de lijst.",
        "tekst": ("Geen gegevens om te beoordelen: dit bestandssysteem is onbekend."
                  if onbekend else
                  ("Dit volume kan erop." if kan else "Knelpunten: " + " ".join(knelpunten))),
    }


def toets_sneller_netwerk(nodige_mbps: float, *, netwerkkaart_mbps: float | None = None,
                          kabel_mbps: float | None = None, schijf_mbps: float | None = None) -> dict:
    """486 — Kan deze set een sneller netwerk aan, of is een schakel te traag?

    De doorvoer van een keten is nooit sneller dan de traagste schakel: een
    10-gigabit-netwerkkaart haalt niets boven een 1-gigabit-kabel. Deze functie
    vergelijkt de gewenste doorvoer met elke schakel die je opgeeft en wijst de
    traagste aan als knelpunt. Vergelijk megabit met megabit (de netwerkkaart) en
    megabyte met megabyte (de schijf); door elkaar halen scheelt een factor acht.
    """
    schakels = {
        "netwerkkaart": netwerkkaart_mbps,
        "kabel": kabel_mbps,
        "schijf": schijf_mbps,
    }
    bekend = {naam: float(waarde) for naam, waarde in schakels.items() if waarde is not None}
    if not bekend:
        raise ContinuiteitError("Geef minstens één snelheid op om mee te vergelijken.")
    if nodige_mbps <= 0:
        raise ContinuiteitError("De gewenste doorvoer moet groter dan nul zijn.")
    traagste_naam = min(bekend, key=lambda naam: bekend[naam])
    traagste_mbps = bekend[traagste_naam]
    kan = traagste_mbps >= nodige_mbps
    return {
        "benodigd_mbps": nodige_mbps,
        "traagste_schakel": traagste_naam,
        "traagste_mbps": traagste_mbps,
        "schakels": bekend,
        "kan": kan,
        "tekst": (f"De traagste schakel is de {traagste_naam} op {traagste_mbps:.0f} Mb/s; dat is "
                  + ("genoeg" if kan else "te weinig")
                  + f" voor de gevraagde {nodige_mbps:.0f} Mb/s."),
    }


#: Wat 8K-materiaal per opnamesoort door de keten vraagt, in megabytes per seconde
#: (één megabyte is acht megabit). Zo hoeft er niets geraden te worden.
_8K_BRONSEN: dict[str, dict] = {
    "8K H.265": {"mbps": 12.5, "bitdiepte": 10,
                 "let_op": "Leveringsbestand; past ruim op een 10-gigabit-netwerk."},
    "8K H.266/VVC": {"mbps": 7.5, "bitdiepte": 10,
                     "let_op": "Nog zuiniger, maar nog weinig camera's leveren het."},
    "8K ProRes 422 HQ": {"mbps": 377.0, "bitdiepte": 10,
                         "let_op": "Montageformaat; vraagt een 10-gigabit-netwerk of sneller."},
    "8K RAW (compressieloos)": {"mbps": 1791.0, "bitdiepte": 12,
                                "let_op": "Alleen over 25-gigabit of sneller net te verwerken."},
}


def toets_8k(bron: str = "8K H.265", *, opname_uren: float = 1.0,
             schijf_mbps: float | None = None, netwerk_mbps: float | None = None,
             vrije_ruimte_bytes: float | None = None) -> dict:
    """487 — Kan deze set 8K-materiaal aan, en zo ja hoe zwaar is het?

    Per opnamesoort staat de echte doorvoer vast (zie ``_8K_BRONSEN``). De functie
    rekent uit hoeveel opslag een opname kost en toetst of de schijf en het netwerk
    die doorvoer halen. Een onbekende bron wordt geweigerd met de lijst van bekende
    soorten erbij, in plaats van een getal te gokken.
    """
    soort = _8K_BRONSEN.get(bron)
    if soort is None:
        raise ContinuiteitError(
            f"Onbekende 8K-bron '{bron}'. Kies uit: {', '.join(_8K_BRONSEN)}.")
    benodigde_mbps = soort["mbps"]
    benodigde_bytes = benodigde_mbps * 1_000_000 * opname_uren * 3600.0

    kan_schijf = None if schijf_mbps is None else schijf_mbps >= benodigde_mbps
    kan_netwerk = None if netwerk_mbps is None else netwerk_mbps >= benodigde_mbps
    past = None if vrije_ruimte_bytes is None else vrije_ruimte_bytes >= benodigde_bytes

    knelpunten = []
    if kan_schijf is False:
        knelpunten.append(f"De schijf haalt {schijf_mbps:.0f} MB/s en heeft "
                          f"{benodigde_mbps:.0f} MB/s nodig.")
    if kan_netwerk is False:
        knelpunten.append(f"Het netwerk haalt {netwerk_mbps:.0f} MB/s en heeft "
                          f"{benodigde_mbps:.0f} MB/s nodig.")
    if past is False:
        knelpunten.append(f"Te weinig ruimte: {_ruimte(benodigde_bytes)} nodig en "
                          f"{_ruimte(vrije_ruimte_bytes)} vrij.")
    oordelen = [waarde for waarde in (kan_schijf, kan_netwerk, past) if waarde is not None]
    kan = all(oordelen) if oordelen else None
    return {
        "bron": bron,
        "bitdiepte": soort["bitdiepte"],
        "benodigde_mbps": benodigde_mbps,
        "opname_uren": opname_uren,
        "benodigde_opslag_bytes": benodigde_bytes,
        "kan_schijf": kan_schijf,
        "kan_netwerk": kan_netwerk,
        "past": past,
        "knelpunten": knelpunten,
        "kan": kan,
        "let_op": soort["let_op"],
        "tekst": (f"{bron}: {benodigde_mbps:.0f} MB/s en {_ruimte(benodigde_bytes)} "
                  f"per {opname_uren:.1f} uur; "
                  + ("dit kan de set aan." if kan else
                     ("niet te beoordelen." if kan is None else "knelpunten: " + " ".join(knelpunten)))),
    }


#: De echte eisen die een HDR-workflow aan de innamekant stelt. Wat hier niet in
#: staat, valt buiten de software en wordt als grens gemeld.
def toets_hdr(*, bitdiepte: int = 8, kleurruimte: str = "rec709",
              benodigde_mbps: float | None = None, doorvoer_mbps: float | None = None) -> dict:
    """488 — Kan de innameketen een HDR-workflow aan, en wat valt erbuiten?

    HDR vraagt in ieder geval tien bits per kanaal (acht bits gaat banden geven) en
    een kleurruimte als Rec.2020 (of Rec.2100). Lukt de doorvoer niet, dan komt dat
    er als eis bij. Wat de software niet doet — namenlijk graderen en bewaken op een
    HDR-scherm — staat onder ``grenzen``; daar wordt niet over gedaan alsof.
    """
    eisen: list[str] = []
    if bitdiepte < 10:
        eisen.append(f"Bitdiepte {bitdiepte} is te laag; HDR vraagt minstens 10 bits.")
    if str(kleurruimte).lower() not in ("rec2020", "rec2100", "dci-p3", "p3"):
        eisen.append(f"Kleurruimte {kleurruimte} is geen HDR-kleurruimte; "
                     "kies Rec.2020, Rec.2100 of DCI-P3.")
    if benodigde_mbps is not None and doorvoer_mbps is not None and doorvoer_mbps < benodigde_mbps:
        eisen.append(f"De doorvoer van {doorvoer_mbps:.0f} MB/s haalt de benodigde "
                     f"{benodigde_mbps:.0f} MB/s niet.")
    grenzen = [
        "De software bewaart en controleert de bestanden; hij gradeert niets.",
        "Voor het beoordelen van HDR is een HDR-scherm met de juiste kalibratie nodig; "
        "dat valt buiten deze software.",
        "Tonemapping van HDR naar SDR gebeurt in de nabewerking, niet bij de inname.",
    ]
    return {
        "bitdiepte": bitdiepte,
        "kleurruimte": kleurruimte,
        "eisen_niet_gehaald": eisen,
        "kan_innemen": not eisen,
        "grenzen": grenzen,
        "tekst": ("Aan de eisen voor HDR-inname is voldaan."
                  if not eisen else "Nog niet klaar voor HDR: " + " ".join(eisen)),
    }


# --------------------------------------------------------------------------
# 489-491: plannen met grenzen (nog niet gebouwd)
# --------------------------------------------------------------------------

def _plan(onderwerp: str, plan: list[str], grenzen: list[str], nodig: list[str]) -> dict:
    """Maak één plan met zijn grenzen en het gereedschap dat ervoor nodig is.

    ``gebouwd`` staat bewust op ``False``: deze onderdelen bestaan nog niet in de
    software. De functie levert het plan en de grenzen, en beweert nergens dat het
    werk al gedaan wordt.
    """
    return {
        "onderwerp": onderwerp,
        "plan": plan,
        "grenzen": grenzen,
        "nodig": nodig,
        "gebouwd": False,
        "tekst": (f"Plan voor {onderwerp}. Let op: dit zit nog niet in de software; "
                  "deze functie beschrijft het plan en de grenzen, hij voert het niet uit."),
    }


def plan_transcriptie(*, opname_uren: float | None = None, versnelling: float = 8.0) -> dict:
    """489 — Een plan voor automatische transcriptie, met de grenzen erbij.

    Geeft, als het aantal opname-uren bekend is, een schatting van de verwerkingstijd
    bij een gekozen versnelling. De software doet dit nog niet: onder ``gebouwd``
    staat ``False`` en dat wordt in de tekst herhaald.
    """
    uit = _plan(
        "automatische transcriptie",
        plan=[
            "Het geluidsspoor uit het beeldmateriaal halen (bijvoorbeeld met ffmpeg).",
            "Een spraakmodel laten lopen op een machine met genoeg rekenkracht.",
            "De tekst met tijdcodes bewaren, naast het beeldmateriaal.",
            "De taal en de modelkeuze per productie vastleggen.",
        ],
        grenzen=[
            "Er is geen spraakmodel in de software aanwezig; dat moet apart geïnstalleerd worden.",
            "Zonder rekenkracht (grafische kaart) duurt het transcript uitlopen van de opname vaak langer dan de opname zelf.",
            "Materiaal met meerdere sprekers of veel achtergrondgeluid geeft fouten; de tekst is een hulpmiddel, geen bewijs.",
            "Gaat het materiaal naar een dienst op internet, dan verlaat het de machine; dat is een keuze die je zelf moet maken.",
        ],
        nodig=["ffmpeg", "een spraakmodel", "een machine met genoeg rekenkracht", "opslag voor de tekst"],
    )
    if opname_uren is not None:
        seconden = opname_uren * 3600.0 / versnelling
        uit["opname_uren"] = opname_uren
        uit["versnelling"] = versnelling
        uit["verwerking_minuten"] = round(seconden / 60.0, 1)
    return uit


def plan_beeldherkenning() -> dict:
    """490 — Een plan voor beeldherkenning, met de grenzen erbij.

    Beeldherkenning kan gezichten, tekst in beeld en voorwerpen labelen. De software
    doet dit nog niet (``gebouwd`` is ``False``); privacygevoelig materiaal maakt de
    keuze tussen lokaal en online rekenen belangrijk.
    """
    return _plan(
        "beeldherkenning",
        plan=[
            "Beeldjes uit de clips halen (om de paar seconden een stilstaand beeld).",
            "Een herkenningsmodel laten lopen voor gezichten, tekst in beeld en voorwerpen.",
            "De uitkomsten als trefwoorden aan het materiaal hangen, zodat het doorzoekbaar wordt.",
            "Vastleggen wie de uitkomsten mag zien en hoe lang ze bewaard blijven.",
        ],
        grenzen=[
            "Er zit geen herkenningsmodel in de software; dat moet apart komen.",
            "Gezichtsherkenning raakt persoonsgegevens: zomaar herkennen mag niet zonder grond en toestemming.",
            "Online herkennen betekent dat het beeld de machine verlaat; lokaal rekenen vraagt een stevige grafische kaart.",
            "Uitkomsten zijn verwachtingen, geen zekerheden; een verkeerd label mag nooit als waarheid doorgaan.",
        ],
        nodig=["een herkenningsmodel", "een grafische kaart of vergelijkbare rekenkracht",
               "een afspraak over privacy", "opslag voor de labels"],
    )


def plan_scenedetectie() -> dict:
    """491 — Een plan voor scènedetectie, met de grenzen erbij.

    Scènedetectie knipt de opname in scènes op grond van beeldwisselingen, zodat je
    snel een scène kunt terugvinden. Dit is dichter bij uitvoerbaar dan transcriptie
    of beeldherkenning (het kan lokaal met ffmpeg), maar de software doet het nog
    niet: ``gebouwd`` staat op ``False``.
    """
    return _plan(
        "scènedetectie",
        plan=[
            "Elke clip laten doorlopen met een scènedrempel (bijvoorbeeld met ffmpeg).",
            "Van elke scène het begin- en eindtijdstip vastleggen.",
            "De scènes naast het materiaal bewaren, zodat montage ze kan gebruiken.",
            "De drempel per soort materiaal instelbaar maken.",
        ],
        grenzen=[
            "De software knipt nog geen scènes; dit plan is nog niet uitgevoerd.",
            "Hardere of zachtere wisselingen vragen een andere drempel; één waarde past niet overal.",
            "Overgangen met fades of beweging kunnen als scène gemist worden.",
        ],
        nodig=["ffmpeg", "opslag voor de scènelijst"],
    )


# --------------------------------------------------------------------------
# 496: eigen koppelvlak als contract
# --------------------------------------------------------------------------

#: De velden die het werk werkelijk vastlegt (uit het manifest en de geschiedenis),
#: met per veld het soort waarde en wat het betekent.
KOPPELVLAK_VELDEN: tuple[tuple[str, str, str], ...] = (
    ("kaart", "tekst", "de unieke kaart-ID, bijvoorbeeld CAM-A-001"),
    ("productie", "tekst", "de naam van de productie of draaidag"),
    ("bestand", "tekst", "de bestandsnaam binnen de kaart"),
    ("bytes", "getal", "de omvang van het bestand in bytes"),
    ("status", "tekst", "verified of een andere stand uit de ingest"),
    ("mislukt", "getal", "het aantal bestanden dat niet gekopieerd kon worden"),
    ("doorvoer_mbps", "getal", "de gemeten doorvoer, in megabytes per seconde"),
)


def _lees_opdrachten(pad: Path | None = None) -> list[dict]:
    """Lees de echte opdrachten van de opdrachtregel uit ``werdens_media_ingest.py``.

    De opdrachten worden uit de bron gehaald in plaats van overgetypt: een koppelvlak
    dat niet meeloopt met het programma is erger dan geen koppelvlak. Elke opdracht is
    een vlag met de uitleg die het programma zelf geeft.
    """
    pad = pad or (REPO / "werdens_media_ingest.py")
    if not pad.is_file():
        raise ContinuiteitError(f"De opdrachtregel is niet te lezen: {pad} bestaat niet.")
    boom = ast.parse(pad.read_text(encoding="utf-8"))
    opdrachten: list[dict] = []
    for knoop in ast.walk(boom):
        if not (isinstance(knoop, ast.Call) and isinstance(knoop.func, ast.Attribute)
                and knoop.func.attr == "add_argument" and knoop.args):
            continue
        eerste = knoop.args[0]
        if not isinstance(eerste, ast.Constant) or not isinstance(eerste.value, str):
            continue
        vlag = eerste.value
        if not vlag.startswith("--"):
            continue
        uitleg = ""
        for trefwoord in knoop.keywords:
            if trefwoord.arg == "help" and isinstance(trefwoord.value, ast.Constant):
                uitleg = trefwoord.value.value or ""
        opdrachten.append({"opdracht": vlag, "uitleg": uitleg})
    return opdrachten


def koppelvlak_contract() -> dict:
    """496 — Het eigen koppelvlak als contract: welke opdrachten en velden er zijn.

    De opdrachten komen uit de echte opdrachtregel (zie ``_lees_opdrachten``), de
    velden uit wat het werk werkelijk vastlegt (``KOPPELVLAK_VELDEN``). Dit is het
    contract waar een andere partij op mag bouwen: draait de opdrachtregel of de
    vastlegging uit, dan wijkt dit contract mee af.
    """
    opdrachten = _lees_opdrachten()
    velden = [{"veld": naam, "soort": soort, "betekenis": uitleg}
              for naam, soort, uitleg in KOPPELVLAK_VELDEN]
    regels = ["Eigen koppelvlak — contract", "", "OPDRACHTEN"]
    for opdracht in opdrachten:
        eerste = opdracht["uitleg"].split(";")[0].split(".")[0].strip()
        regels.append(f"  {opdracht['opdracht']:<26} {eerste}")
    regels += ["", "VELDEN"]
    regels += [f"  {veld['veld']:<16} {veld['soort']:<7} {veld['betekenis']}" for veld in velden]
    return {
        "opdrachten": opdrachten,
        "aantal_opdrachten": len(opdrachten),
        "velden": velden,
        "aantal_velden": len(velden),
        "tekst": "\n".join(regels),
    }


# --------------------------------------------------------------------------
# 498-499: op afstand kijken, met de beveiliging die daarbij hoort
# --------------------------------------------------------------------------

#: De beveiligingseisen die voor elke vorm van kijken op afstand gelden. Wat hier
#: niet in staat, hoort er niet te zijn: een dashboard dat zomaar openstaat is een
#: inbraak, geen gemak.
BEVEILIGING_EISEN: tuple[str, ...] = (
    "Nooit de apparatuur rechtstreeks aan het internet hangen; werk met een tunnel "
    "(VPN of SSH) of een omgekeerde proxy.",
    "Altijd versleuteld verkeer (https) met een geldig certificaat; nooit platte tekst.",
    "Inloggen met een eigen account per persoon, nooit met een gedeeld wachtwoord.",
    "Tweestapsverificatie aanzetten voor wie van buiten mag meekijken.",
    "Alleen-lezen waar het kan: meekijken hoeft niets te kunnen veranderen.",
    "Het logboek bijhouden: wie keek wanneer, en van welk adres.",
    "De poort dicht als er niemand kijkt; niet standaard laten openstaan.",
)


def status_op_afstand(*, onderdelen: list[str] | None = None, poll_seconden: int = 30,
                      kijkers: int = 1) -> dict:
    """499 — Wat is er nodig om de status op afstand te bekijken, en hoe houd je het klein?

    De functie rekent uit hoeveel gegevens er per dag langskomen als er elke
    ``poll_seconden`` seconden een statusbord wordt opgehaald, en zet daar de
    beveiligingseisen bij. De software heeft dit nog niet (``gebouwd`` is ``False``);
    dit is het plan en de grens, geen werkende voorziening.
    """
    onderdelen = onderdelen or ["voortgang van de ingest", "staat van de schijven", "de wachtrij"]
    if poll_seconden <= 0:
        raise ContinuiteitError("Het ophaalinterval moet groter dan nul seconden zijn.")
    # Aanname: een klein statusbord van ongeveer 4 kB per keer; een groter bord vraagt meer.
    bodem_bytes = 4 * 1024
    per_dag = bodem_bytes * (86400 // poll_seconden) * max(1, kijkers)
    return {
        "onderdelen": onderdelen,
        "poll_seconden": poll_seconden,
        "kijkers": kijkers,
        "per_dag_bytes": per_dag,
        "beveiliging": list(BEVEILIGING_EISEN),
        "gebouwd": False,
        "tekst": (f"Bij een verversing elke {poll_seconden} s en {max(1, kijkers)} kijker(s) gaat "
                  f"het om ongeveer {_ruimte(per_dag)} per dag. Let op: deze voorziening bestaat "
                  "nog niet; dit is het plan met de beveiligingseisen erbij."),
    }


def mobiel_toegang(*, kijkers: int = 1, mag_ingest_starten: bool = False) -> dict:
    """498 — Wat is er nodig om op afstand mee te kijken, en welke beveiliging hoort erbij?

    Een mobiele app zou het dashboard op een telefoon of tablet leesbaar maken en op
    afstand tonen wat er loopt. De software heeft dit nog niet (``gebouwd`` is
    ``False``). Meekijken is iets anders dan bedienen: tenzij je het uitdrukkelijk
    aanzet, mag een app van buiten niets starten of veranderen.
    """
    if kijkers < 1:
        raise ContinuiteitError("Er moet minstens één kijker zijn.")
    rechten = ["meekijken met de voortgang", "de staat van de schijven zien", "het logboek lezen"]
    if mag_ingest_starten:
        rechten.append("een ingest starten (alleen met extra rechten en tweestapsverificatie)")
    return {
        "kijkers": kijkers,
        "rechten": rechten,
        "mag_ingest_starten": mag_ingest_starten,
        "benodigd": [
            "het dashboard geschikt maken voor een klein scherm",
            "een beveiligde verbinding naar het dashboard (tunnel of proxy)",
            "een eigen account per persoon met de rol kijker",
            "een afspraak over wat wel en niet op afstand mag",
        ],
        "beveiliging": list(BEVEILIGING_EISEN),
        "gebouwd": False,
        "tekst": ("Een app om op afstand mee te kijken bestaat nog niet; dit is wat ervoor "
                  "nodig is, met de beveiliging die erbij hoort."),
    }


# --------------------------------------------------------------------------
# De tabel voor op de opdrachtregel
# --------------------------------------------------------------------------

def tabel() -> list[dict]:
    """De veertien opties op een rij, met nummer, groep, titel en functie."""
    return [{"nummer": nummer, "groep": "X" if nummer in GROEP_X else "Z",
             "titel": titel, "functie": functie}
            for nummer, titel, functie in OPTIES]


def beschrijf() -> str:
    """Een leesbare tabel met de veertien opties van groep X en Z."""
    regels = ["Bedrijfscontinuïteit en groei (500-boek 464-499)", "",
              f"{'nr':>3}  {'groep':<5} {'onderwerp':<28} functie", "-" * 72]
    for nummer, titel, functie in OPTIES:
        groep = "X" if nummer in GROEP_X else "Z"
        regels.append(f"{nummer:>3}  {groep:<5} {titel:<28} {functie}()")
    return "\n".join(regels)
