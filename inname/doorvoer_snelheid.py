"""Snelle overdracht en doorvoer: groep AQ van het 500-boek (opties 821-840).

Deze groep gaat niet over een cameramerk maar over het **overdragen** zelf: hoe krijg
je een kaart zo snel en zo zeker mogelijk van de set naar de schijf, naar de
montage en naar de klant. Elk van de twintig opties is een echte functie die ofwel
rekent aan getallen die de aanroeper aanlevert (doorvoer, bestandsgroottes) ofwel
werkelijk bestanden leest, kopieert, hernoemt en controleert.

Wat je aan het *echte* materiaal kunt zien en hoe je het narekent:

* **Doorvoer per bestemming.** De enige eerlijke manier om een overdrachttijd te
  geven is de doorvoer die je *werkelijk* meet of die de aanroeper opgeeft (MB/s);
  die staat nergens in het mediabestand. Elke functie hier rekent met zo'n getal en
  zegt met zoveel woorden dat er geen tijd te geven is als het ontbreekt.
* **De bestandsgrootte.** Die lees je met ``Path.stat().st_size`` uit het echte
  bestand; daaruit volgt de resterende tijd en de ruimte die nodig is.
* **Controlesommen.** Optie 822 (kopiëren met controle) en 829 (vooraf scannen)
  halen hun controle uit ``inname/controlesommen.py``; er wordt geen tweede
  controlesom gebouwd.
* **De ruimte.** Beschikbare ruimte op een bestemming lees je met
  ``shutil.disk_usage``; dat is een echte meting, geen schatting.

Aansluiten in plaats van dubbel bouwen: de doorvoerlogica (bytes → seconden en
seconden → leesbare duur), de reserve-ruimte en het hervatten van een half
afgeronde overdracht bestaan al in ``inname/ingest_prestaties.py``. Deze module
hergebruikt daaruit ``_seconden``, ``_duur``, ``RESERVE_BYTES`` en ``overnemen``
(optie 30 van dat boek) in plaats van ze opnieuw te schrijven; de controlesommen
komen uit ``inname/controlesommen.py`` (``Blake3``/``Xxh3``, opties 203 en 204).

Over onzekere feiten geldt dezelfde regel als in de ecosysteem-modules: wat niet na
te rekenen is, staat in ``NOG_NA_TE_GAAN`` met de reden en nooit in een tabel als
verzonnen getal. Ontbreekt de informatie, dan zegt de functie dat met zoveel woorden.

De nummers tussen haakjes zijn de opties uit het 500-boek.
"""
from __future__ import annotations

import shutil
import threading
import time
from pathlib import Path

from . import controlesommen
from .ingest_prestaties import RESERVE_BYTES, _duur, _seconden

# ---------------------------------------------------------------------------
# Constanten
# ---------------------------------------------------------------------------

#: De standaardschaal waarop een lichte versie (proxy) wordt gemaakt. Dit is een
#: keuze voor het rekenwerk, geen specificatie: hoe lichter, hoe sneller de montage
#: maar hoe minder het beeld op het grote scherm waard is.
STANDAARD_PROXY_SCHAAL = 0.25

#: Zakt de gemeten doorvoer onder deze fractie van de verwachte waarde, dan meldt
#: ``snelheid_bewaken`` een terugval. De helft is een bewuste, eenvoudige grens.
DREMPEL_TERUGVAL = 0.5

#: De volgorde waarin soorten bestanden bij drukke momenten voorgaan (optie 835).
#: Een lager getal gaat eerder. Dit is een werkafspraak, geen eigenschap van het
#: materiaal; de aanroeper mag hem overschrijven.
SOORT_PRIORITEIT: dict[str, int] = {
    "spoed": 0, "beeld": 1, "audio": 2, "proxy": 3, "archief": 4, "overig": 5,
}

#: Het standaard-naampatroon voor doorvoer (optie 836). De velden tussen accolades
#: komen uit de meegegeven bestandsgegevens; ``{extensie}`` is de oude extensie.
NAAM_PATROON = "{datum}_{camera}_{nummer}{extensie}"

#: De mappen waarin ``voorbereiden_voor_montage`` (optie 839) het materiaal zet,
#: afhankelijk van de soort. Dit is een vaste, gangbare montage-indeling.
MONTAGE_MAPPEN: dict[str, str] = {
    "beeld": "01_BEELD", "audio": "02_AUDIO", "proxy": "03_PROXY",
    "stills": "04_STILLS", "overig": "05_OVERIG",
}


class DoorvoerFout(ValueError):
    """Een overdrachtshandeling die niet kan — met een leesbare uitleg, geen crash."""


#: Feiten die ik niet met zekerheid kon narekenen. Ze staan hier met de reden en
#: niet in een tabel; een verzonnen waarde zou de overdracht verkeerd plannen.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {
        "onderwerp": "De werkelijke doorvoer van een kaart, schijf of netwerk",
        "waarom": ("Doorvoer hangt af van het medium, de bekabeling en de drukte op dat "
                   "moment en staat in geen enkel mediabestand. Elke functie rekent "
                   "daarom met de doorvoer die de aanroeper opgeeft of die ter plaatse "
                   "gemeten wordt, en meldt dat een tijd zonder dat getal niet vast te "
                   "stellen is."),
    },
    {
        "onderwerp": "Hoeveel gelijktijdige schrijvers een schijf nog aankan",
        "waarom": ("Vanaf een zeker aantal parallelle schrijvers zakt de doorvoer per "
                   "schrijver in plaats van te stapelen. Waar dat omslagpunt ligt, "
                   "verschilt per schijf en is niet voorspelbaar; de parallelplannen "
                   "melden daarom alleen de som bij de opgegeven doorvoer en niet een "
                   "omslagpunt."),
    },
    {
        "onderwerp": "De wintoeslag bij meerdere gebundelde verbindingen",
        "waarom": ("Het bundelen van verbindingen verhoogt de doorvoer, maar de echte "
                   "winst hangt af van de tegenpartij en het netwerk. De functie rekent "
                   "met de opgegeven waarden en een door de aanroeper op te geven "
                   "toeslag; zonder die opgave wordt geen winst aangenomen."),
    },
    {
        "onderwerp": "Een speelbare lichte versie (proxy) maken zonder encoder",
        "waarom": ("Een echte proxy vraagt een videolengte die pure Python niet heeft. "
                   "'snelle_proxy' legt daarom de opdracht en de maten vast (wat waar "
                   "naartoe en hoe zwaar) en schrijft een opdrachtbestand; het echte "
                   "omzetten doet een encoder en wordt hier niet nagebootst."),
    },
    {
        "onderwerp": "Of een controlesom-vergelijking over een netwerk betrouwbaar is",
        "waarom": ("Een delta-overdracht vergelijkt de bron met een kopie op afstand. "
                   "Of die kopie compleet is, is alleen met een controlesom te zeggen; "
                   "de keuze van het protocol (rsync-achtig of niet) staat hier niet "
                   "vast en wordt dus niet aangenomen."),
    },
)


# ---------------------------------------------------------------------------
# Hulpfuncties
# ---------------------------------------------------------------------------

def _paden(bron) -> list[Path]:
    """Alle bestanden onder een ingang, of de losse bestandspaden uit een lijst.

    De ingang mag een kaartmap zijn (dan lopen we hem door), één bestandspad, of een
    lijst met bestandspaden. Zo kan elke functie zowel een echte kaart als een losse
    selectie bestanden aan.
    """
    if bron is None:
        return []
    if isinstance(bron, (str, Path)):
        pad = Path(bron).expanduser()
        if pad.is_dir():
            return sorted(p for p in pad.rglob("*") if p.is_file())
        return [pad] if pad.is_file() else []
    return sorted(p for p in (Path(x).expanduser() for x in bron) if p.is_file())


def _niet_vast_te_stellen(functie: str, reden: str, bewijs: list[str] | None = None) -> dict:
    """De eerlijke uitkomst als de gegevens ontbreken."""
    return {"status": "niet vast te stellen", "reden": reden,
            "bewijs": bewijs or [], "functie": functie}


def _controlesom(pad: Path, algoritme: str = "blake3") -> str:
    """De controlesom van een bestand, stukje voor stukje, via ``controlesommen.py``.

    We gebruiken de eigen, pure-Python implementatie uit ``controlesommen.py`` en
    bieden het bestand in stukken aan, zodat ook een groot mediabestand zonder veel
    geheugen te controleren is. Het algoritme moet ``blake3`` of ``xxh3`` zijn.
    """
    if algoritme == "xxh3":
        hasher = controlesommen.Xxh3()
    elif algoritme == "blake3":
        hasher = controlesommen.Blake3()
    else:
        raise DoorvoerFout(f"Onbekende controlesom '{algoritme}'; kies 'blake3' of 'xxh3'.")
    try:
        with pad.open("rb") as bestand:
            while stuk := bestand.read(1024 * 1024):
                hasher.update(stuk)
    except OSError as fout:  # pragma: no cover - alleen bij rechten- of leesfouten
        raise DoorvoerFout(f"{pad} is niet te lezen: {fout}") from fout
    return hasher.hexdigest()


def _normaliseer_doelen(doelen) -> list[dict]:
    """Maak van elke aanroepvorm van een bestemming één vorm met naam en doorvoer."""
    uit: list[dict] = []
    for doel in doelen or ():
        if isinstance(doel, dict):
            uit.append({"naam": str(doel.get("naam") or doel.get("pad") or "?"),
                        "mbps": doel.get("mbps")})
        elif isinstance(doel, (str, Path)):
            # Een kale naam of pad: er is dan geen doorvoer opgegeven.
            uit.append({"naam": str(doel), "mbps": None})
        else:
            naam, mbps = doel
            uit.append({"naam": str(naam), "mbps": mbps})
    return uit


# ---------------------------------------------------------------------------
# 821: Snelle kaartuitlezing
# ---------------------------------------------------------------------------

def snelle_kaartuitlezing(totaal_bytes: int, lezers) -> dict:
    """821 — Lees meerdere kaartlezers gelijktijdig uit voor een korte totaaltijd.

    Wat je aan het echte werk ziet: elke kaartlezer haalt zijn eigen doorvoer, en
    meerdere lezers tegelijk verkorten de totaaltijd. De doorvoer per lezer staat
    nergens in het mediabestand (zie ``NOG_NA_TE_GAAN``); daarom rekent de functie
    met wat de aanroeper per lezer opgeeft. Bij gelijktijdig lezen is de totaaltijd
    de hoeveelheid bytes gedeeld door de som van alle doorvoeren; de functie vergelijkt
    dat met de beste enkele lezer en meldt de tijdwinst. Ontbreekt een doorvoer, dan
    is er geen tijd vast te stellen.
    """
    if totaal_bytes < 0:
        raise DoorvoerFout("Het aantal bytes kan niet negatief zijn.")
    doelen = _normaliseer_doelen(lezers)
    if not doelen:
        return _niet_vast_te_stellen(
            "snelle_kaartuitlezing", "Geen kaartlezers opgegeven om uit te lezen.", [])
    som = 0.0
    bruikbaar = True
    per_lezer = []
    for lezer in doelen:
        seconden = _seconden(totaal_bytes, lezer["mbps"])
        if seconden is None:
            bruikbaar = False
        else:
            som += lezer["mbps"]
        per_lezer.append({"naam": lezer["naam"], "mbps": lezer["mbps"],
                          "seconden": None if seconden is None else round(seconden, 1)})
    if not bruikbaar:
        return _niet_vast_te_stellen(
            "snelle_kaartuitlezing",
            "Van minstens één lezer ontbreekt de doorvoer; de totaaltijd is niet vast "
            "te stellen. Doorvoer is een ter plaatse gemeten getal, niet uit het "
            "bestand te lezen.",
            [f"{len(doelen)} lezer(s) opgegeven"])
    parallel = _seconden(totaal_bytes, som)
    beste_enkel = min(l["seconden"] for l in per_lezer if l["seconden"] is not None)
    winst = round(beste_enkel - parallel, 1)
    return {
        "status": "gevonden",
        "totaal_bytes": totaal_bytes,
        "lezers": per_lezer,
        "gezamenlijke_mbps": round(som, 1),
        "parallel_seconden": round(parallel, 1),
        "beste_enkele_lezer_seconden": round(beste_enkel, 1),
        "winst_seconden": winst,
        "tekst": (f"{len(doelen)} lezers samen: {_duur(parallel)} tegen {_duur(beste_enkel)} "
                  f"met de snelste lezer alleen ({winst:+.1f} s)."),
        "reden": "Totaaltijd uit de som van de opgegeven lezerdoorvoeren.",
        "bewijs": [f"{l['naam']}: {l['mbps']} MB/s -> {l['seconden']} s" for l in per_lezer],
        "functie": "snelle_kaartuitlezing",
    }


# ---------------------------------------------------------------------------
# 822: Kopieren met controle
# ---------------------------------------------------------------------------

def kopieer_met_controle(bron, doel, *, algoritme: str = "blake3") -> dict:
    """822 — Kopieer bestanden en controleer meteen dat de kopie leesbaar en gelijk is.

    Wat je aan het echte werk ziet: van elk bronbestand wordt tijdens het lezen een
    controlesom berekend (via ``inname/controlesommen.py``), daarna wordt het
    gekopieerde bestand opnieuw ingelezen en van dezelfde controlesom voorzien. Zijn
    beide gelijk, dan is de kopie byte voor byte gelijk bevonden. Verschilt de
    controlesom of is het doelbestand korter, dan meldt de functie dat met zoveel
    woorden — een leesfout wil je bij de overdracht weten, niet pas in de montage.
    Zijn er geen bestanden om te kopiëren, dan is er niets vast te stellen.
    """
    bronpaden = _paden(bron)
    doelpunt = Path(doel).expanduser()
    if not bronpaden:
        return _niet_vast_te_stellen(
            "kopieer_met_controle", "Geen bestand onder de ingang om te kopiëren.", [])
    bronmap = Path(bron).expanduser()
    koppels, bewijs = [], []
    for pad in bronpaden:
        try:
            rel = pad.relative_to(bronmap)
        except ValueError:
            rel = Path(pad.name)
        bestemming = doelpunt / rel
        bestemming.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pad, bestemming)
        bron_som = _controlesom(pad, algoritme)
        doel_som = _controlesom(bestemming, algoritme)
        gelijk = bron_som == doel_som
        koppels.append({"bestand": rel.as_posix(), "bytes": pad.stat().st_size,
                        "controlesom": bron_som, "gelijk": gelijk})
        bewijs.append(f"{rel.as_posix()}: {algoritme}={bron_som[:12]}… "
                      + ("gelijk" if gelijk else f"AFWIJKEND (doel {doel_som[:12]}…)"))
    afwijkend = [k["bestand"] for k in koppels if not k["gelijk"]]
    return {
        "status": "gecontroleerd" if not afwijkend else "afwijkend",
        "doel": str(doelpunt),
        "algoritme": algoritme,
        "koppels": koppels,
        "afwijkend": afwijkend,
        "aantal": len(koppels),
        "reden": (f"{len(koppels)} bestand(en) gekopieerd en met {algoritme} gelijk "
                  "bevonden." if not afwijkend else
                  f"{len(afwijkend)} kopie(ën) wijken af; lees het bronbestand opnieuw."),
        "bewijs": bewijs,
        "functie": "kopieer_met_controle",
    }


# ---------------------------------------------------------------------------
# 823: Voorrang aan spoed
# ---------------------------------------------------------------------------

def voorrang_aan_spoed(bestanden, *, spoed_eerst: bool = True) -> dict:
    """823 — Lees het spoedmateriaal met voorrang uit als het haast heeft.

    Wat je kunt narekenen: elk bestand draagt een teken of het spoed is (een
    ``spoed``-vlag of ``prioriteit``-waarde). De functie zet de spoedbestanden
    vooraan en houdt binnen elke groep de kaartvolgorde aan, zodat de leeskop zo min
    mogelijk springt. Is er geen enkel spoedbestand, dan meldt de functie dat er niets
    met voorrang is en blijft de volgorde onveranderd.
    """
    rijen: list[dict] = []
    for stuk in bestanden or ():
        if isinstance(stuk, dict):
            naam = str(stuk.get("naam") or stuk.get("bestand") or "?")
            spoed = bool(stuk.get("spoed") or (stuk.get("prioriteit") == "spoed"))
        else:
            naam, spoed = str(stuk[0]), bool(stuk[1]) if len(stuk) > 1 else False
        rijen.append({"naam": naam, "spoed": spoed})
    if not rijen:
        return _niet_vast_te_stellen(
            "voorrang_aan_spoed", "Geen bestanden opgegeven om te ordenen.", [])
    spoed = [r["naam"] for r in rijen if r["spoed"]]
    rest = [r["naam"] for r in rijen if not r["spoed"]]
    volgorde = (spoed + rest) if spoed_eerst else (rest + spoed)
    return {
        "status": "geordend" if spoed else "geen spoed",
        "volgorde": volgorde,
        "spoed": spoed,
        "overig": rest,
        "tekst": (f"{len(spoed)} spoedbestand(en) gaan voor; daarna {len(rest)} overige."
                  if spoed else "Geen spoedmateriaal; de volgorde blijft onveranderd."),
        "reden": ("" if spoed else
                  "Geen bestand met een spoedteken gevonden."),
        "bewijs": [f"{r['naam']}: {'spoed' if r['spoed'] else 'gewoon'}" for r in rijen],
        "functie": "voorrang_aan_spoed",
    }


# ---------------------------------------------------------------------------
# 824: Achtergrond kopieren
# ---------------------------------------------------------------------------

def achtergrond_kopieren(bron, doel, *, volgende_taak=None) -> dict:
    """824 — Kopieer op de achtergrond terwijl de volgende taak al start.

    Wat je aan het echte werk ziet: het kopiëren van een bestand gebeurt in een eigen
    draad, terwijl de hoofdtaak al begint. Deze functie start die draad werkelijk
    (``threading.Thread``), laat — als de aanroeper een ``volgende_taak`` meegeeft —
    die taak meteen uitvoeren, wacht daarna op de draad en vergelijkt de grootte van
    bron en doel. Zo is bewezen dat de kopie klaar is *nadat* de volgende taak al is
    begonnen. Is het bronbestand er niet, dan is er niets over te dragen.
    """
    bronpad = Path(bron).expanduser()
    doelpunt = Path(doel).expanduser()
    if not bronpad.is_file():
        return _niet_vast_te_stellen(
            "achtergrond_kopieren",
            f"{bronpad} is geen bestaand bestand om op de achtergrond te kopiëren.", [])
    uitkomst = {"ok": False, "fout": "", "gestart": time.monotonic()}

    def _werk() -> None:
        try:
            doelpunt.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(bronpad, doelpunt)
            uitkomst["ok"] = True
        except OSError as fout:  # pragma: no cover - alleen bij rechten-/schijffouten
            uitkomst["fout"] = str(fout)

    draad = threading.Thread(target=_werk, daemon=True)
    draad.start()
    taak_klaar = volgende_taak() if callable(volgende_taak) else None
    draad.join()
    gelijk = doelpunt.is_file() and doelpunt.stat().st_size == bronpad.stat().st_size
    return {
        "status": "voltooid" if (uitkomst["ok"] and gelijk) else "mislukt",
        "bron": str(bronpad), "doel": str(doelpunt),
        "bytes": bronpad.stat().st_size,
        "volgende_taak_gedraaid": callable(volgende_taak),
        "volgende_taak_klaar": bool(taak_klaar) if volgende_taak else None,
        "reden": ("De kopie liep in een eigen draad en is na de volgende taak gecontroleerd."
                  if uitkomst["ok"] else f"Kopiëren mislukte: {uitkomst['fout'] or 'onbekend'}."),
        "bewijs": [f"draad gestart", f"doelgrootte {doelpunt.stat().st_size if doelpunt.is_file() else 0} "
                   f"tegen bron {bronpad.stat().st_size}"],
        "functie": "achtergrond_kopieren",
    }


# ---------------------------------------------------------------------------
# 825: Herstart na onderbreking
# ---------------------------------------------------------------------------

def herstart_na_onderbreking(bron, tussenmap, *, doorvoer_mbps: float) -> dict:
    """825 — Hervat een onderbroken overdracht zonder verlies.

    Wat je aan het echte werk ziet: op de tussenkopie staan al bestanden met dezelfde
    naam als op de kaart. Deze functie hergebruikt ``ingest_prestaties.overnemen``
    (optie 30 van het 250-boek) om te bepalen wat al goed en wat nog rest, en
    controleert de al aanwezige bestanden *nog eens met een controlesom* uit
    ``controlesommen.py``: een bestand dat alleen op grootte klopt maar wiens som
    afwijkt, is beschadigd en telt als 'nog te doen', niet als klaar. Zo wordt er
    niets stilzwijgend overgeslagen dat niet écht gelijk is. Is de bron geen kaartmap,
    dan is er niets te hervatten.
    """
    bronpad = Path(bron).expanduser()
    if not bronpad.is_dir():
        return _niet_vast_te_stellen(
            "herstart_na_onderbreking", f"{bronpad} is geen kaartmap om te hervatten.", [])
    basis = _overnemen_nagerekend(bronpad, tussenmap, doorvoer_mbps)
    tussen = Path(tussenmap).expanduser()
    beschadigd: list[str] = []
    for klaar in basis["klaar"]:
        bronbestand = bronpad / klaar
        tussenbestand = tussen / klaar
        if bronbestand.is_file() and tussenbestand.is_file():
            if _controlesom(bronbestand) != _controlesom(tussenbestand):
                beschadigd.append(klaar)
    if beschadigd:
        # Een bestand dat op grootte klopt maar wiens som afwijkt, is niet klaar.
        basis["ontbreekt"] = sorted(set(basis["ontbreekt"]) | set(beschadigd))
        basis["klaar"] = sorted(set(basis["klaar"]) - set(beschadigd))
        basis["rest_bytes"] = sum(
            (bronpad / rel).stat().st_size for rel in basis["ontbreekt"]
            if (bronpad / rel).is_file())
        seconden = _seconden(basis["rest_bytes"], doorvoer_mbps)
        basis["seconden"] = None if seconden is None else round(seconden, 1)
        basis["hervatpunt"] = basis["ontbreekt"][0] if basis["ontbreekt"] else None
        basis["af"] = not basis["ontbreekt"]
    return {
        "status": "te hervatten" if not basis["af"] else "niets te doen",
        "klaar": basis["klaar"],
        "rest": basis["ontbreekt"],
        "beschadigd": beschadigd,
        "rest_bytes": basis["rest_bytes"],
        "seconden": basis["seconden"],
        "hervatpunt": basis["hervatpunt"],
        "tekst": (f"{len(basis['ontbreekt'])} van de {basis['totaal_bestanden']} bestanden "
                  f"resteren ({_duur(basis['seconden'])}); hervatten bij "
                  f"{basis['hervatpunt']}." if not basis["af"] else
                  "Alles staat al gelijk op de tussenkopie; er valt niets te hervatten."),
        "reden": ("Op grootte én controlesom nagerekend; beschadigde kopieën tellen als "
                  "nog te doen." if beschadigd else
                  "Op grootte nagerekend; geen beschadigde kopieën gevonden."),
        "bewijs": ([f"klaar: {n}" for n in basis["klaar"]]
                   + [f"beschadigd (som wijkt af): {n}" for n in beschadigd]
                   + [f"rest: {n}" for n in basis["ontbreekt"]]),
        "functie": "herstart_na_onderbreking",
    }


def _overnemen_nagerekend(bronpad: Path, tussenmap, doorvoer_mbps: float) -> dict:
    """Het resultaat van ``ingest_prestaties.overnemen`` in een vaste, korte vorm."""
    from . import ingest_prestaties
    return ingest_prestaties.overnemen(bronpad, tussenmap, doorvoer_mbps=doorvoer_mbps)


# ---------------------------------------------------------------------------
# 826: Snelle proxy maken
# ---------------------------------------------------------------------------

def snelle_proxy(bron, *, schaal: float = STANDAARD_PROXY_SCHAAL,
                 doorvoer_mbps: float | None = None,
                 opdracht_pad=None) -> dict:
    """826 — Zet de lichte versie (proxy) klaar die tijdens het kopiëren wordt gemaakt.

    Wat je aan het echte werk ziet: een lichte versie is een afgeleide van het
    origineel, met een kleinere maat zodat de montage vlot kan werken. De maat is de
    oorspronkelijke grootte maal de schaal; de extra tijd volgt uit de doorvoer. Een
    echte, speelbare proxy vraagt een videolengte die pure Python niet heeft (zie
    ``NOG_NA_TE_GAAN``); deze functie legt daarom de **opdracht** vast — welk origineel,
    welke doelmaat, welke schaal en dat er een encoder nodig is — en schrijft die naar
    een opdrachtbestand, zodat de encoder die later uitvoert. Er wordt geen
    nep-videobestand gemaakt.
    """
    paden = [p for p in _paden(bron) if p.is_file()]
    if not paden:
        return _niet_vast_te_stellen(
            "snelle_proxy", "Geen bestand onder de ingang om een lichte versie van te maken.", [])
    if not 0 < schaal < 1:
        raise DoorvoerFout(f"De schaal moet tussen 0 en 1 liggen, niet {schaal}.")
    doelen, bewijs = [], []
    for pad in paden:
        grootte = pad.stat().st_size
        doel_bytes = int(grootte * schaal)
        seconden = _seconden(doel_bytes, doorvoer_mbps)
        doelen.append({"origineel": pad.name, "bytes": grootte, "proxy_bytes": doel_bytes,
                       "schaal": schaal,
                       "seconden": None if seconden is None else round(seconden, 1)})
        bewijs.append(f"{pad.name}: {grootte} -> {doel_bytes} byte (schaal {schaal})")
    resultaat = {
        "status": "opdracht",
        "schaal": schaal,
        "doelen": doelen,
        "aantal": len(doelen),
        "encoder_nodig": True,
        "opdracht_pad": "",
        "reden": ("De proxy wordt niet zelf gemaakt: een speelbare lichte versie vraagt "
                  "een videolengte die pure Python niet heeft. De opdracht met maten is "
                  "vastgelegd; het omzetten doet een encoder."),
        "bewijs": bewijs,
        "functie": "snelle_proxy",
    }
    if opdracht_pad:
        import json
        pad = Path(opdracht_pad)
        pad.parent.mkdir(parents=True, exist_ok=True)
        pad.write_text(json.dumps(resultaat, ensure_ascii=False, indent=2), encoding="utf-8")
        resultaat["opdracht_pad"] = str(pad)
    return resultaat


# ---------------------------------------------------------------------------
# 827: Snelheid bewaken
# ---------------------------------------------------------------------------

def snelheid_bewaken(metingen, *, drempel: float = DREMPEL_TERUGVAL) -> dict:
    """827 — Bewaak de overdrachtssnelheid en meld een terugval.

    Wat je aan het echte werk ziet: tijdens een overdracht zijn er metingen van de
    doorvoer op meerdere momenten. De functie neemt de hoogste gemeten doorvoer als
    verwachting en meldt een terugval zodra een latere meting onder ``drempel`` maal
    die verwachting zakt — een schijf die warm wordt, een netwerk dat verzadigt of een
    trage kaart. Zijn er te weinig metingen, dan is er niets te bewaken.
    """
    waarden: list[dict] = []
    for m in metingen or ():
        if isinstance(m, dict):
            mbps = m.get("mbps")
            moment = m.get("tijd", m.get("moment"))
        else:
            moment, mbps = m[0], m[1]
        try:
            waarden.append({"moment": moment, "mbps": float(mbps)})
        except (TypeError, ValueError):
            continue
    if len(waarden) < 2:
        return _niet_vast_te_stellen(
            "snelheid_bewaken",
            "Minder dan twee doorvoermetingen; er valt geen terugval te bewaken. "
            "Doorvoer is een ter plaatse gemeten getal.",
            [f"{len(waarden)} meting(en)"])
    verwacht = max(w["mbps"] for w in waarden)
    grens = verwacht * drempel
    terugval = [w for w in waarden if w["mbps"] < grens]
    return {
        "status": "terugval" if terugval else "stabiel",
        "verwacht_mbps": round(verwacht, 1),
        "grens_mbps": round(grens, 1),
        "metingen": waarden,
        "terugval": terugval,
        "tekst": (f"Terugval gemeten: {len(terugval)} meting(en) onder "
                  f"{grens:.1f} MB/s (verwacht {verwacht:.1f})." if terugval else
                  f"Snelheid stabiel; laagste meting bleef boven {grens:.1f} MB/s."),
        "reden": ("" if terugval else
                  "Geen meting onder de terugvalgrens."),
        "bewijs": [f"{w['moment']}: {w['mbps']} MB/s" for w in waarden],
        "functie": "snelheid_bewaken",
    }


# ---------------------------------------------------------------------------
# 828: Meerdere doelen
# ---------------------------------------------------------------------------

def meerdere_doelen(totaal_bytes: int, doelen) -> dict:
    """828 — Schrijf gelijktijdig naar meerdere schijven of locaties.

    Wat je aan het echte werk ziet: dezelfde hoeveelheid bytes moet naar meerdere
    bestemmingen. Doe je dat na elkaar, dan telt de som van de schrijftijden; doe je
    het gelijktijdig vanaf één bron die maar één keer gelezen wordt, dan wordt de
    totaaltijd bepaald door de *langzaamste* bestemming (de andere wachten daarop).
    De functie rekent beide uit en meldt de tijdwinst van gelijktijdig schrijven.
    Ontbreekt een doorvoer, dan is er geen tijd vast te stellen.
    """
    if totaal_bytes < 0:
        raise DoorvoerFout("Het aantal bytes kan niet negatief zijn.")
    bestemmingen = _normaliseer_doelen(doelen)
    if not bestemmingen:
        return _niet_vast_te_stellen(
            "meerdere_doelen", "Geen bestemmingen opgegeven om naar te schrijven.", [])
    per_doel, som, bruikbaar = [], 0.0, True
    for doel in bestemmingen:
        seconden = _seconden(totaal_bytes, doel["mbps"])
        if seconden is None:
            bruikbaar = False
        else:
            som += seconden
        per_doel.append({"naam": doel["naam"], "mbps": doel["mbps"],
                         "seconden": None if seconden is None else round(seconden, 1)})
    if not bruikbaar:
        return _niet_vast_te_stellen(
            "meerdere_doelen",
            "Van minstens één bestemming ontbreekt de doorvoer; de schrijftijd is niet "
            "vast te stellen.",
            [f"{len(bestemmingen)} bestemming(en)"])
    gelijktijdig = max(d["seconden"] for d in per_doel)
    return {
        "status": "gevonden",
        "totaal_bytes": totaal_bytes,
        "doelen": per_doel,
        "na_elkaar_seconden": round(som, 1),
        "gelijktijdig_seconden": round(gelijktijdig, 1),
        "winst_seconden": round(som - gelijktijdig, 1),
        "tekst": (f"Gelijktijdig naar {len(bestemmingen)} doelen: {_duur(gelijktijdig)} "
                  f"tegen {_duur(som)} na elkaar (langzaamste bestemming bepaalt)."),
        "reden": "De gelijktijdige tijd is de langzaamste bestemming; de rest wacht daarop.",
        "bewijs": [f"{d['naam']}: {d['mbps']} MB/s -> {d['seconden']} s" for d in per_doel],
        "functie": "meerdere_doelen",
    }


# ---------------------------------------------------------------------------
# 829: Vooraf scannen
# ---------------------------------------------------------------------------

def vooraf_scannen(bron, *, algoritme: str = "blake3") -> dict:
    """829 — Scan de kaart op fouten voordat het kopiëren begint.

    Wat je aan het echte werk ziet: een beschadigde kaart levert leesfouten op die je
    pas merkt als je halverwege bent. Daarom leest deze functie elk bestand volledig
    door, berekent de controlesom (via ``inname/controlesommen.py``) en let op twee
    dingen: of het bestand leesbaar is, en of het niet leeg is. Lege of onleesbare
    bestanden komen in een aparte lijst. Zo weet je *voor* de overdracht wat de kaart
    aan fouten draagt. Zijn er geen bestanden, dan is er niets te scannen.
    """
    paden = _paden(bron)
    if not paden:
        return _niet_vast_te_stellen(
            "vooraf_scannen", "Geen bestand onder de ingang om te scannen.", [])
    bestanden, verdacht, bewijs = [], [], []
    for pad in paden:
        try:
            grootte = pad.stat().st_size
            som = _controlesom(pad, algoritme)
            leesbaar, fout = True, ""
        except DoorvoerFout as fout_:
            grootte, som, leesbaar, fout = pad.stat().st_size if pad.exists() else -1, "", False, str(fout_)
        leeg = grootte == 0
        if not leesbaar or leeg:
            verdacht.append({"bestand": pad.name, "leesbaar": leesbaar, "leeg": leeg,
                            "fout": fout})
        bestanden.append({"bestand": pad.name, "bytes": grootte,
                          "controlesom": som, "leesbaar": leesbaar})
        bewijs.append(f"{pad.name}: {grootte} byte, "
                      + ("leesbaar" if leesbaar else "ONLEESBAAR") + (" (leeg)" if leeg else ""))
    return {
        "status": "schoon" if not verdacht else "fouten",
        "algoritme": algoritme,
        "bestanden": bestanden,
        "verdacht": verdacht,
        "aantal": len(bestanden),
        "tekst": (f"{len(bestanden)} bestand(en) zonder fouten gescand." if not verdacht else
                  f"{len(verdacht)} van de {len(bestanden)} bestand(en) is leeg of onleesbaar."),
        "reden": ("" if not verdacht else
                  "Lege of onleesbare bestanden gevonden; controleer de kaart vóór het kopiëren."),
        "bewijs": bewijs,
        "functie": "vooraf_scannen",
    }


# ---------------------------------------------------------------------------
# 830: Ruimte reserveren
# ---------------------------------------------------------------------------

def ruimte_reserveren(doelen, *, nodig_bytes: int,
                      reserve_bytes: int = RESERVE_BYTES) -> dict:
    """830 — Reserveer vooraf de ruimte zó dat de schijf niet volraakt.

    Wat je aan het echte werk ziet: elke bestemming heeft een vrije ruimte, en die
    lees je met ``shutil.disk_usage`` werkelijk uit het bestandssysteem. De functie
    kijkt of de benodigde bytes plus een reserve er nog op passen. Past het niet, dan
    meldt ze dat per bestemming — een volgelopen schijf halverwege de ingest kost de
    hele overdracht. Is het pad er niet, dan is de vrije ruimte niet vast te stellen.
    """
    if nodig_bytes < 0:
        raise DoorvoerFout("Het aantal benodigde bytes kan niet negatief zijn.")
    bestemmingen = _normaliseer_doelen(doelen)
    if not bestemmingen:
        return _niet_vast_te_stellen(
            "ruimte_reserveren", "Geen bestemmingen opgegeven om ruimte voor te reserveren.", [])
    per_doel, bewijs = [], []
    onbekend = False
    for doel in bestemmingen:
        pad = Path(doel["naam"]).expanduser()
        rij = {"naam": doel["naam"], "vrij_bytes": None, "past": None}
        if pad.is_dir():
            try:
                vrij = shutil.disk_usage(pad).free
                rij["vrij_bytes"] = vrij
                rij["past"] = nodig_bytes + reserve_bytes <= vrij
            except OSError as fout:
                rij["fout"] = str(fout)
                onbekend = True
        else:
            rij["fout"] = "pad bestaat niet"
            onbekend = True
        per_doel.append(rij)
        bewijs.append(f"{doel['naam']}: " + (
            f"{rij['vrij_bytes']} byte vrij, past={rij['past']}" if rij["vrij_bytes"] is not None
            else f"ruimte niet vast te stellen ({rij.get('fout')})"))
    if all(r["past"] is None for r in per_doel):
        return _niet_vast_te_stellen(
            "ruimte_reserveren",
            "Geen enkele bestemming is een bestaande map; de vrije ruimte is niet vast "
            "te stellen.",
            bewijs)
    past_alle = all(r["past"] for r in per_doel if r["past"] is not None)
    return {
        "status": "gereserveerd" if past_alle else "krappe ruimte",
        "nodig_bytes": nodig_bytes,
        "reserve_bytes": reserve_bytes,
        "doelen": per_doel,
        "onbekend": onbekend,
        "tekst": ("De benodigde ruimte plus reserve past op elke bestemming."
                  if past_alle else "Niet elke bestemming heeft ruimte voor de ingest plus reserve."),
        "reden": ("" if past_alle else
                  "Op minstens één bestemming past de ingest plus reserve niet; maak "
                  "ruimte vrij of kies een andere bestemming."),
        "bewijs": bewijs,
        "functie": "ruimte_reserveren",
    }


# ---------------------------------------------------------------------------
# 831: Wachtrij
# ---------------------------------------------------------------------------

def wachtrij(taken, *, gelijktijdig: int = 1) -> dict:
    """831 — Zet de overdrachtstaken in een wachtrij die automatisch wordt afgewerkt.

    Wat je kunt narekenen: elke taak heeft een hoeveelheid bytes en een doorvoer. Met
    één werkplek worden de taken na elkaar gedaan; met meer werkplekken (``gelijktijdig``)
    beginnen de eerstvolgende taken zodra er een plek vrijkomt. De functie kent de
    taken toe aan een werkplek, berekent per werkplek de bezetting en meldt de
    totaaltijd (de bezetste werkplek die het laatst klaar is) en de volgorde. Zijn er
    geen taken, dan is er niets te plannen.
    """
    lijst: list[dict] = []
    for taak in taken or ():
        if isinstance(taak, dict):
            naam = str(taak.get("naam") or "?")
            bytes_ = taak.get("bytes", 0)
            mbps = taak.get("mbps")
        else:
            naam, bytes_, mbps = str(taak[0]), taak[1], (taak[2] if len(taak) > 2 else None)
        seconden = _seconden(bytes_, mbps)
        lijst.append({"naam": naam, "bytes": bytes_, "mbps": mbps, "seconden": seconden})
    if not lijst:
        return _niet_vast_te_stellen("wachtrij", "Geen taken aangeleverd voor de wachtrij.", [])
    if any(t["seconden"] is None for t in lijst):
        return _niet_vast_te_stellen(
            "wachtrij",
            "Van minstens één taak ontbreekt de doorvoer; de wachttijd is niet vast te stellen.",
            [f"{len(lijst)} taak/taken"])
    aantal = max(1, int(gelijktijdig))
    bezetting = [0.0] * aantal
    toewijzing = [[] for _ in range(aantal)]
    for taak in lijst:
        plek = bezetting.index(min(bezetting))
        bezetting[plek] += taak["seconden"]
        toewijzing[plek].append(taak["naam"])
    totaal = max(bezetting)
    return {
        "status": "gepland",
        "gelijktijdig": aantal,
        "taken": lijst,
        "toewijzing": toewijzing,
        "totaal_seconden": round(totaal, 1),
        "tekst": (f"{len(lijst)} taak/taken over {aantal} werkplek(ken) verdeeld; klaar in "
                  f"{_duur(totaal)}."),
        "reden": "Taken toegewezen aan de werkplek die het eerst vrij is.",
        "bewijs": [f"werkplek {i + 1}: {', '.join(taken_lijst) or '-'} "
                   f"({_duur(bezetting[i])})" for i, taken_lijst in enumerate(toewijzing)],
        "functie": "wachtrij",
    }


# ---------------------------------------------------------------------------
# 832: Netwerkversnelling
# ---------------------------------------------------------------------------

def netwerkversnelling(totaal_bytes: int, verbindingen, *, toeslag: float = 0.0) -> dict:
    """832 — Bundel meerdere verbindingen tijdens de overdracht voor meer snelheid.

    Wat je aan het echte werk ziet: doe je hetzelfde bestand over twee verbindingen,
    dan telt hun doorvoer op. De functie telt de doorvoeren van de opgegeven
    verbindingen bij elkaar op en rekent de tijd uit met en zonder bundeling. De
    werkelijke wintoeslag hangt van het netwerk af (zie ``NOG_NA_TE_GAAN``); de
    aanroeper kan een ``toeslag`` opgeven die daarvan afgetrokken wordt. Zonder
    opgave wordt geen winst aangenomen. Ontbreekt een doorvoer, dan geen tijd.
    """
    if totaal_bytes < 0:
        raise DoorvoerFout("Het aantal bytes kan niet negatief zijn.")
    doelen = _normaliseer_doelen(verbindingen)
    if not doelen:
        return _niet_vast_te_stellen(
            "netwerkversnelling", "Geen verbindingen opgegeven om te bundelen.", [])
    som, beste, bruikbaar = 0.0, 0.0, True
    bewijs = []
    for v in doelen:
        seconden = _seconden(totaal_bytes, v["mbps"])
        if seconden is None or v["mbps"] <= 0:
            bruikbaar = False
        else:
            som += v["mbps"]
            beste = max(beste, v["mbps"])
        bewijs.append(f"{v['naam']}: {v['mbps']} MB/s")
    if not bruikbaar:
        return _niet_vast_te_stellen(
            "netwerkversnelling",
            "Van minstens één verbinding ontbreekt de doorvoer; de gebundelde tijd is "
            "niet vast te stellen.",
            bewijs)
    gebundeld = _seconden(totaal_bytes, som * (1 - toeslag))
    enkel = _seconden(totaal_bytes, beste)
    return {
        "status": "gevonden",
        "totaal_bytes": totaal_bytes,
        "verbindingen": doelen,
        "gebundelde_mbps": round(som * (1 - toeslag), 1),
        "toeslag": toeslag,
        "gebundeld_seconden": round(gebundeld, 1),
        "enkele_verbinding_seconden": round(enkel, 1),
        "winst_seconden": round(enkel - gebundeld, 1),
        "tekst": (f"{len(doelen)} verbindingen gebundeld: {_duur(gebundeld)} tegen "
                  f"{_duur(enkel)} met één verbinding."),
        "reden": ("Gebundelde doorvoer is de som; de toeslag is van de aanroeper."
                  if toeslag else
                  "Gebundelde doorvoer is de som van de verbindingen, zonder aangenomen winst."),
        "bewijs": bewijs,
        "functie": "netwerkversnelling",
    }


# ---------------------------------------------------------------------------
# 833: Snelheid op afstand
# ---------------------------------------------------------------------------

def snelheid_op_afstand(bron, spiegel, *, doorvoer_mbps: float) -> dict:
    """833 — Verstuur op afstand alleen wat wijzigde, niet alles opnieuw.

    Wat je aan het echte werk ziet: de spiegel (kopie op afstand) heeft al veel
    bestanden. Door de kaart met de spiegel te vergelijken op naam én grootte, blijft
    alleen het gewijzigde werk over: bestanden die ontbreken of waarvan de grootte
    verschilt. Alleen die bytes gaan over de lijn, wat de afstandsoverdracht flink
    versnelt. De functie rekent de te versturen bytes en de tijd uit. Of de al
    aanwezige kopie echt gelijk is, is alleen met een controlesom te zeggen (zie
    ``NOG_NA_TE_GAAN``); de functie meldt dat eerlijk.
    """
    bronpad = Path(bron).expanduser()
    spiegelpad = Path(spiegel).expanduser()
    if not bronpad.is_dir():
        return _niet_vast_te_stellen(
            "snelheid_op_afstand", f"{bronpad} is geen kaartmap om te vergelijken.", [])
    bronbestanden = {p.relative_to(bronpad).as_posix(): p.stat().st_size
                     for p in bronpad.rglob("*") if p.is_file()}
    aanwezig = {p.relative_to(spiegelpad).as_posix(): p.stat().st_size
                for p in spiegelpad.rglob("*") if p.is_file()} if spiegelpad.is_dir() else {}
    gewijzigd = sorted(rel for rel, grootte in bronbestanden.items()
                       if aanwezig.get(rel) != grootte)
    te_versturen = sum(bronbestanden[rel] for rel in gewijzigd)
    seconden = _seconden(te_versturen, doorvoer_mbps)
    return {
        "status": "gevonden" if gewijzigd else "niet vast te stellen",
        "bron": str(bronpad), "spiegel": str(spiegelpad),
        "totaal_bestanden": len(bronbestanden),
        "gewijzigd": gewijzigd,
        "te_versturen_bytes": te_versturen,
        "seconden": None if seconden is None else round(seconden, 1),
        "tekst": (f"{len(gewijzigd)} van de {len(bronbestanden)} bestanden moeten over "
                  f"de lijn ({te_versturen} byte, {_duur(seconden)})." if gewijzigd else
                  "De spiegel loopt gelijk met de kaart; er hoeft niets verstuurd."),
        "reden": ("" if gewijzigd else
                  "Geen enkel bestand wijkt af in naam en grootte; alleen een "
                  "controlesom kan bevestigen dat de inhoud gelijk is."),
        "bewijs": [f"gewijzigd: {rel}" for rel in gewijzigd] + [
            f"{len(bronbestanden) - len(gewijzigd)} bestand(en) al aanwezig"],
        "functie": "snelheid_op_afstand",
    }


# ---------------------------------------------------------------------------
# 834: Tussenopslag
# ---------------------------------------------------------------------------

def tussenopslag(totaal_bytes: int, *, tussen_mbps: float, eind_mbps: float) -> dict:
    """834 — Verkort de tijd tot de montage met een snelle tussenopslag.

    Wat je aan het echte werk ziet: de kaart wordt eerst naar een snelle tussenopslag
    (bijvoorbeeld een SSD) geschreven en van daaruit naar het trage einddoel (band,
    NAS). De monteur kan beginnen zodra de tussenopslag vol is, niet pas als het trage
    einddoel klaar is. De functie rekent beide tijden uit — tot de tussenopslag vol is
    (de montage kan beginnen) en tot het einddoel ook klaar is — op grond van de
    opgegeven doorvoeren. Ontbreekt een doorvoer, dan is de tijd niet vast te stellen.
    """
    if totaal_bytes < 0:
        raise DoorvoerFout("Het aantal bytes kan niet negatief zijn.")
    naar_tussen = _seconden(totaal_bytes, tussen_mbps)
    naar_eind = _seconden(totaal_bytes, eind_mbps)
    if naar_tussen is None or naar_eind is None:
        return _niet_vast_te_stellen(
            "tussenopslag",
            "Van de tussenopslag of het einddoel ontbreekt de doorvoer; de tijd tot de "
            "montage is niet vast te stellen.", [])
    return {
        "status": "gepland",
        "totaal_bytes": totaal_bytes,
        "tussen_mbps": tussen_mbps, "eind_mbps": eind_mbps,
        "montage_na_seconden": round(naar_tussen, 1),
        "einddoel_na_seconden": round(naar_tussen + naar_eind, 1),
        "tekst": (f"Montage kan beginnen na {_duur(naar_tussen)} (tussenopslag vol); het "
                  f"einddoel is klaar na {_duur(naar_tussen + naar_eind)}."),
        "reden": ("De monteur werkt vanaf de tussenopslag; het einddoel loopt op de "
                  "achtergrond door."),
        "bewijs": [f"naar tussenopslag: {naar_tussen:.1f} s",
                   f"tussenopslag naar einddoel: {naar_eind:.1f} s"],
        "functie": "tussenopslag",
    }


# ---------------------------------------------------------------------------
# 835: Doorvoer met prioriteit
# ---------------------------------------------------------------------------

def doorvoer_met_prioriteit(bestanden, *, prioriteit_per_soort=None) -> dict:
    """835 — Geef bepaalde soorten bestanden voorrang bij drukke momenten.

    Wat je aan het echte werk ziet: elk bestand draagt een soort (beeld, audio, proxy,
    archief, of spoed). Op een druk moment wil je de spoed- en beeldbestanden eerder
    over hebben dan het archief. De functie sorteert de bestanden op de prioriteit van
    hun soort en houdt binnen een soort de aangeleverde volgorde aan. De prioriteit
    per soort is een werkafspraak (zie ``SOORT_PRIORITEIT``) en mag door de aanroeper
    worden overschreven. Zijn er geen bestanden, dan is er niets te ordenen.
    """
    volgorde_tabel = {**SOORT_PRIORITEIT, **(prioriteit_per_soort or {})}
    rijen: list[tuple[int, int, dict]] = []
    for i, stuk in enumerate(bestanden or ()):
        if isinstance(stuk, dict):
            naam = str(stuk.get("naam") or stuk.get("bestand") or "?")
            soort = str(stuk.get("soort") or "overig").lower()
        else:
            naam, soort = str(stuk[0]), str(stuk[1] if len(stuk) > 1 else "overig").lower()
        rang = volgorde_tabel.get(soort, volgorde_tabel["overig"])
        rijen.append((rang, i, {"naam": naam, "soort": soort}))
    if not rijen:
        return _niet_vast_te_stellen(
            "doorvoer_met_prioriteit", "Geen bestanden opgegeven om te ordenen.", [])
    rijen.sort(key=lambda r: (r[0], r[1]))
    geordend = [r[2] for r in rijen]
    return {
        "status": "geordend",
        "volgorde": [r["naam"] for r in geordend],
        "soorten": {r["naam"]: r["soort"] for r in geordend},
        "prioriteit": volgorde_tabel,
        "tekst": ("Bestanden geordend op prioriteit van hun soort; "
                  + ", ".join(f"{r['naam']}({r['soort']})" for r in geordend[:5])),
        "reden": "De prioriteit per soort is een werkafspraak, geen eigenschap van het materiaal.",
        "bewijs": [f"{r['soort']} -> rang {volgorde_tabel.get(r['soort'], volgorde_tabel['overig'])}: "
                   f"{r['naam']}" for r in geordend],
        "functie": "doorvoer_met_prioriteit",
    }


# ---------------------------------------------------------------------------
# 836: Automatische naamgeving
# ---------------------------------------------------------------------------

def automatische_naamgeving(bestanden, *, patroon: str = NAAM_PATROON,
                            toepassen: bool = False) -> dict:
    """836 — Geef de bestanden bij doorvoer direct de juiste naam.

    Wat je aan het echte werk ziet: de namen van de kaart zijn niet de namen die de
    montage wil. Deze functie bouwt uit de meegegeven gegevens (datum, camera,
    nummer) de nieuwe naam volgens het ``patroon`` en vindt de oude extensie erbij.
    Met ``toepassen`` waar wordt het bestand werkelijk hernoemd op de schijf
    (``Path.replace``), zodat het meteen de juiste naam draagt; anders wordt alleen de
    voorgestelde naam getoond. Ontbreekt een veld, dan wordt die regel overgeslagen en
    gemeld — er wordt geen naam met een gat erin gemaakt.
    """
    koppels, overgeslagen, bewijs = [], [], []
    for stuk in bestanden or ():
        pad = Path(stuk.get("pad") or stuk.get("bestand") or "")
        gegevens = dict(stuk)
        gegevens.setdefault("extensie", pad.suffix)
        ontbreekt = [veld for veld in ("datum", "camera", "nummer")
                     if not str(gegevens.get(veld, "")).strip()]
        if ontbreekt or not pad.name:
            overgeslagen.append({"pad": str(pad), "ontbreekt": ontbreekt})
            continue
        nieuwe_naam = patroon.format(**{k: str(v) for k, v in gegevens.items()})
        nieuw_pad = pad.with_name(nieuwe_naam)
        if toepassen and pad.is_file():
            pad.replace(nieuw_pad)
        koppels.append({"oud": pad.name, "nieuw": nieuwe_naam, "toegepast": toepassen})
        bewijs.append(f"{pad.name} -> {nieuwe_naam}" + ("" if toepassen else " (voorstel)"))
    if not koppels and not overgeslagen:
        return _niet_vast_te_stellen(
            "automatische_naamgeving", "Geen bestanden opgegeven om te hernoemen.", [])
    return {
        "status": "hernoemd" if toepassen and koppels else ("voorgesteld" if koppels else "niets te doen"),
        "patroon": patroon,
        "koppels": koppels,
        "overgeslagen": overgeslagen,
        "tekst": (f"{len(koppels)} naam/namen " + ("werkelijk gewijzigd." if toepassen else
                  "voorgesteld (nog niet toegepast).")
                  + (f" {len(overgeslagen)} regel(s) overgeslagen door ontbrekende velden."
                     if overgeslagen else "")),
        "reden": ("" if not overgeslagen else
                  "Regels zonder datum, camera of nummer zijn overgeslagen; er wordt geen "
                  "naam met een gat gemaakt."),
        "bewijs": bewijs,
        "functie": "automatische_naamgeving",
    }


# ---------------------------------------------------------------------------
# 837: Voortgang op afstand
# ---------------------------------------------------------------------------

def voortgang_op_afstand(bron, tussenmap) -> dict:
    """837 — Volg de voortgang van de overdracht op afstand.

    Wat je aan het echte werk ziet: de tussenkopie groeit terwijl de overdracht loopt.
    Door de bestanden op de kaart met die op de tussenkopie te vergelijken op naam en
    grootte (zoals bij hervatten), weet je hoeveel bytes al over zijn en hoeveel nog
    rest. De functie geeft dat als een percentage en een tekst die op afstand is te
    lezen. Is de bron geen kaartmap, dan is er geen voortgang vast te stellen.
    """
    bronpad = Path(bron).expanduser()
    if not bronpad.is_dir():
        return _niet_vast_te_stellen(
            "voortgang_op_afstand", f"{bronpad} is geen kaartmap om de voortgang van te volgen.", [])
    totaal = {p.relative_to(bronpad).as_posix(): p.stat().st_size
              for p in bronpad.rglob("*") if p.is_file()}
    tussenpad = Path(tussenmap).expanduser()
    aanwezig = {p.relative_to(tussenpad).as_posix(): p.stat().st_size
                for p in tussenpad.rglob("*") if p.is_file()} if tussenpad.is_dir() else {}
    totaal_bytes = sum(totaal.values())
    klaar = [rel for rel, grootte in totaal.items() if aanwezig.get(rel) == grootte]
    klaar_bytes = sum(totaal[rel] for rel in klaar)
    percentage = round(100.0 * klaar_bytes / totaal_bytes, 1) if totaal_bytes else 0.0
    return {
        "status": "klaar" if len(klaar) == len(totaal) and totaal else "onderweg",
        "totaal_bestanden": len(totaal),
        "klaar_bestanden": len(klaar),
        "totaal_bytes": totaal_bytes,
        "klaar_bytes": klaar_bytes,
        "percentage": percentage,
        "tekst": (f"{len(klaar)}/{len(totaal)} bestanden over, {percentage}% "
                  f"({klaar_bytes}/{totaal_bytes} byte)."),
        "reden": "",
        "bewijs": [f"klaar: {rel}" for rel in sorted(klaar)],
        "functie": "voortgang_op_afstand",
    }


# ---------------------------------------------------------------------------
# 838: Herstel van netwerkval
# ---------------------------------------------------------------------------

def herstel_van_netwerkval(bron, doel, *, pogingen: int = 3,
                           kopieer=None, vertraging: float = 0.0) -> dict:
    """838 — Herstel de overdracht automatisch na een netwerkval.

    Wat je aan het echte werk ziet: een netwerkverbinding valt midden in de overdracht
    weg. In plaats van handmatig opnieuw te beginnen, probeert deze functie de
    overdracht een aantal malen opnieuw. De ``kopieer``-functie is verwisselbaar (het
    standaard ``shutil.copyfile``): zo kan de aanroeper een netwerkfunctie inpluggen
    die zelf de verbinding herstelt. De functie telt het aantal pogingen en meldt of
    het gelukt is. Lukt het na alle pogingen niet, dan meldt ze dat met het laatste
    foutbericht — nooit stil.
    """
    bronpad = Path(bron).expanduser()
    doelpunt = Path(doel).expanduser()
    if not bronpad.is_file():
        return _niet_vast_te_stellen(
            "herstel_van_netwerkval", f"{bronpad} is geen bestand om over te dragen.", [])
    if pogingen < 1:
        raise DoorvoerFout("Aantal pogingen moet minstens 1 zijn.")
    werk = kopieer or shutil.copyfile
    laatste_fout = ""
    gebruikt = 0
    for poging in range(1, pogingen + 1):
        gebruikt = poging
        try:
            doelpunt.parent.mkdir(parents=True, exist_ok=True)
            werk(bronpad, doelpunt)
            gelijk = doelpunt.is_file() and doelpunt.stat().st_size == bronpad.stat().st_size
            if gelijk:
                return {
                    "status": "hersteld" if poging > 1 else "overgedragen",
                    "pogingen_gebruikt": poging, "bron": str(bronpad), "doel": str(doelpunt),
                    "tekst": f"Overgedragen in {poging} poging(en).",
                    "reden": ("" if poging == 1 else
                              "De eerste poging(en) faalden; de overdracht is automatisch hervat."),
                    "bewijs": [f"poging {poging}: geslaagd, grootte gelijk"],
                    "functie": "herstel_van_netwerkval",
                }
            laatste_fout = "grootte wijkt af"
        except OSError as fout:
            laatste_fout = str(fout)
            if vertraging:
                time.sleep(vertraging)
    return {
        "status": "mislukt",
        "pogingen_gebruikt": gebruikt, "bron": str(bronpad), "doel": str(doelpunt),
        "tekst": f"Na {gebruikt} poging(en) niet gelukt.",
        "reden": f"De overdracht is na {gebruikt} poging(en) niet geslaagd: {laatste_fout}.",
        "bewijs": [f"{gebruikt} poging(en), laatste fout: {laatste_fout}"],
        "functie": "herstel_van_netwerkval",
    }


# ---------------------------------------------------------------------------
# 839: Voorbereiden voor montage
# ---------------------------------------------------------------------------

def voorbereiden_voor_montage(bestanden, *, doelmap, verplaatsen: bool = False) -> dict:
    """839 — Zet de bestanden direct in de juiste mapstructuur voor de montage.

    Wat je aan het echte werk ziet: een monteur verwacht beeld, audio en proxy's in
    aparte mappen. Deze functie zet elk bestand — op grond van zijn soort (of, als die
    ontbreekt, zijn extensie) — in de bijbehorende map onder ``doelmap`` (zie
    ``MONTAGE_MAPPEN``). Met ``verplaatsen`` waar wordt het bestand werkelijk verzet,
    anders gekopieerd. Zo staat het materiaal meteen klaar. Zijn er geen bestanden,
    dan is er niets voor te bereiden.
    """
    rijen: list[dict] = []
    for stuk in bestanden or ():
        if isinstance(stuk, dict):
            pad = Path(stuk.get("pad") or stuk.get("bestand") or "")
            soort = str(stuk.get("soort") or "").lower()
        else:
            pad, soort = Path(stuk), ""
        if not pad.name:
            continue
        if not soort:
            soort = "proxy" if pad.suffix.lower() in (".prx", ".mov") else "beeld"
        map_ = MONTAGE_MAPPEN.get(soort, MONTAGE_MAPPEN["overig"])
        rijen.append({"bestand": pad.name, "soort": soort, "map": map_, "bron": str(pad)})
    if not rijen:
        return _niet_vast_te_stellen(
            "voorbereiden_voor_montage", "Geen bestanden opgegeven om voor te bereiden.", [])
    doel = Path(doelmap).expanduser()
    geplaatst, bewijs = [], []
    for rij in rijen:
        bestemming = doel / rij["map"] / rij["bestand"]
        bestemming.parent.mkdir(parents=True, exist_ok=True)
        bronpad = Path(rij["bron"])
        if bronpad.is_file():
            if verplaatsen:
                shutil.move(str(bronpad), str(bestemming))
            else:
                shutil.copyfile(bronpad, bestemming)
        geplaatst.append({**rij, "doel": str(bestemming)})
        bewijs.append(f"{rij['bestand']} -> {rij['map']}/")
    return {
        "status": "geplaatst",
        "doelmap": str(doel),
        "verplaatst": verplaatsen,
        "bestanden": geplaatst,
        "aantal": len(geplaatst),
        "tekst": (f"{len(geplaatst)} bestand(en) in de montage-indeling gezet onder {doel}."),
        "reden": "De indeling volgt MONTAGE_MAPPEN (beeld/audio/proxy apart).",
        "bewijs": bewijs,
        "functie": "voorbereiden_voor_montage",
    }


# ---------------------------------------------------------------------------
# 840: Rapport van doorvoer
# ---------------------------------------------------------------------------

def rapport_van_doorvoer(records) -> dict:
    """840 — Een kort rapport van wat is overgedragen en waar het staat.

    Wat je aan het echte werk ziet: na afloop zijn er overdrachtsregels — welk bestand
    is naar welke bestemming gegaan, hoeveel bytes, en hoe lang het duurde. De functie
    telt die per bestemming op tot een kort rapport met de totale hoeveelheid, de
    tijdsduur en de gemiddelde doorvoer. Zijn er geen regels, dan is er geen rapport
    te maken.
    """
    per_doel: dict[str, dict] = {}
    for regel in records or ():
        bestemming = str(regel.get("doel") or regel.get("bestemming") or "?")
        bytes_ = int(regel.get("bytes") or 0)
        seconden = regel.get("seconden")
        rij = per_doel.setdefault(bestemming, {"doel": bestemming, "bestanden": 0,
                                               "bytes": 0, "seconden": 0.0})
        rij["bestanden"] += 1
        rij["bytes"] += bytes_
        if isinstance(seconden, (int, float)):
            rij["seconden"] += float(seconden)
    if not per_doel:
        return _niet_vast_te_stellen(
            "rapport_van_doorvoer", "Geen overdrachtsregels aangeleverd voor een rapport.", [])
    for rij in per_doel.values():
        rij["mbps"] = round(rij["bytes"] / 1024 / 1024 / rij["seconden"], 1) if rij["seconden"] else None
        rij["seconden"] = round(rij["seconden"], 1)
    totaal_bytes = sum(r["bytes"] for r in per_doel.values())
    totaal_bestanden = sum(r["bestanden"] for r in per_doel.values())
    return {
        "status": "rapport",
        "doelen": list(per_doel.values()),
        "totaal_bytes": totaal_bytes,
        "totaal_bestanden": totaal_bestanden,
        "tekst": (f"{totaal_bestanden} bestand(en), {totaal_bytes} byte over "
                  f"{len(per_doel)} bestemming(en)."),
        "reden": "",
        "bewijs": [f"{r['doel']}: {r['bestanden']} bestand(en), {r['bytes']} byte, "
                   f"{r['seconden']} s" for r in per_doel.values()],
        "functie": "rapport_van_doorvoer",
    }


# ---------------------------------------------------------------------------
# De optietabel en weergave
# ---------------------------------------------------------------------------

#: De twintig opties van groep AQ met per rij de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (821, "Snelle kaartuitlezing", "snelle_kaartuitlezing"),
    (822, "Kopieren met controle", "kopieer_met_controle"),
    (823, "Voorrang aan spoed", "voorrang_aan_spoed"),
    (824, "Achtergrond kopieren", "achtergrond_kopieren"),
    (825, "Herstart na onderbreking", "herstart_na_onderbreking"),
    (826, "Snelle proxy maken", "snelle_proxy"),
    (827, "Snelheid bewaken", "snelheid_bewaken"),
    (828, "Meerdere doelen", "meerdere_doelen"),
    (829, "Vooraf scannen", "vooraf_scannen"),
    (830, "Ruimte reserveren", "ruimte_reserveren"),
    (831, "Wachtrij", "wachtrij"),
    (832, "Netwerkversnelling", "netwerkversnelling"),
    (833, "Snelheid op afstand", "snelheid_op_afstand"),
    (834, "Tussenopslag", "tussenopslag"),
    (835, "Doorvoer met prioriteit", "doorvoer_met_prioriteit"),
    (836, "Automatische naamgeving", "automatische_naamgeving"),
    (837, "Voortgang op afstand", "voortgang_op_afstand"),
    (838, "Herstel van netwerkval", "herstel_van_netwerkval"),
    (839, "Voorbereiden voor montage", "voorbereiden_voor_montage"),
    (840, "Rapport van doorvoer", "rapport_van_doorvoer"),
)


def beschrijf() -> str:
    """Een leesbare tabel met de opties van groep AQ."""
    regels = ["Snelle overdracht en doorvoer (500-boek 821-840)", "",
              f"{'NR':>3}  {'FUNCTIE':<28} TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {functie:<28} {titel}")
    regels += ["", "Hergebruikt uit andere modules:",
               "  inname/ingest_prestaties.py: _seconden, _duur, RESERVE_BYTES, overnemen",
               "  inname/controlesommen.py: Blake3, Xxh3 (controlesommen 203/204)",
               "", "Nog na te gaan (staat niet in een tabel; nooit gokken):"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)


__all__ = ["OPTIES", "beschrijf", "NOG_NA_TE_GAAN", "DoorvoerFout",
           *[functie for _, _, functie in OPTIES]]
