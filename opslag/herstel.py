"""Foutscenario's en herstel: groep Q van het 500-boek (opties 322-340).

Deze module gaat over de vraag die tijdens een ingest opkomt: *er gaat iets mis —
wat staat er nog, en waar kan het verder?* De elf opties zijn geen tabel met enkel
tekst, maar functies die de tussenstand van een ingest lezen en daaruit berekenen
wat klaar is, wat onbetrouwbaar is en waar het werk hervat wordt.

Bewust eerlijk: wat de software niet kan vaststellen, wordt als `onbekend` of
`niet te controleren` gemeld. Is de kaart losgeraakt (323) of is van een account
de eindtijd van de blokkade niet bekend (330), dan zegt de functie dat met zoveel
woorden in plaats van een uitkomst te verzinnen.

De tussenstand is een voortgangsjournaal: één regel JSON per bestand dat
gekopieerd wordt, met onder meer `bestand`, `doel`, `bron_bytes`, `gekopieerd` en
`status` (`klaar` of `bezig`). `lees_tussenstand` leest dat bestand en slaat een
half geschreven laatste regel (bijvoorbeeld door stroomuitval) over zonder de rest
onleesbaar te maken.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

#: Boven deze verstreken tijd (seconden) zonder succes heet een netwerkstoring
#: hardnekkig: wachten helpt dan niet meer.
STORING_HARDNEKKIG_SECONDEN = 300.0
#: De eerste wachttijd voordat een upload opnieuw wordt geprobeerd.
WACHT_BASIS_SECONDEN = 30.0
#: Hoeveel keer langer er bij elke volgende mislukking wordt gewacht.
WACHT_FACTOR = 2.0

#: De elf opties van groep Q, met per optie het nummer, de titel en de naam van de
#: functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (322, "Stroomuitval", "herstelplan_stroomuitval"),
    (323, "Kaart plots weg", "kaart_weg_herstel"),
    (324, "Schijf vol", "past_de_ingest"),
    (325, "Leesfout op de kaart", "leesfout_herstel"),
    (327, "Netwerkstoring", "netwerkstoring_plan"),
    (328, "Cloud uitval", "clouduitval_opvang"),
    (330, "Account geblokkeerd", "account_geblokkeerd"),
    (331, "Beschadigde administratie", "beschadigde_administratie"),
    (333, "Gedeeltelijke upload", "gedeeltelijke_upload"),
    (339, "Antivirusblokkade", "antivirusblokkade"),
    (340, "Schijf losgeraakt", "schijf_losgeraakt_herstel"),
)


# --------------------------------------------------------------------------
# Hulpmiddelen: de tussenstand lezen, tijd rekenen, en een regel beoordelen
# --------------------------------------------------------------------------

def _ruimte(waarde: int) -> str:
    """Zet bytes om naar een leesbare maat, zonder 40 MB als '0,0 GB' te tonen."""
    grootte = float(waarde)
    for eenheid in ("B", "kB", "MB", "GB", "TB"):
        if abs(grootte) < 1024.0 or eenheid == "TB":
            return f"{grootte:.1f} {eenheid}"
        grootte /= 1024.0
    return f"{grootte:.1f} TB"


def lees_tussenstand(pad: str | Path) -> dict:
    """Lees het voortgangsjournaal van een ingest.

    Elke regel hoort één JSON-object te zijn. Een half geschreven laatste regel
    (stroomuitval midden in een schrijfactie) wordt apart gemeld en overgeslagen:
    één onleesbare regel mag de rest niet onleesbaar maken.
    """
    pad = Path(pad)
    if not pad.is_file():
        return {"regels": [], "onleesbaar": 0, "half": False,
                "tekst": f"Geen tussenstand gevonden op {pad}."}
    ruwe = pad.read_text(encoding="utf-8", errors="replace").splitlines()
    regels: list[dict] = []
    onleesbaar = 0
    half = False
    for nummer, regel in enumerate(ruwe):
        if not regel.strip():
            continue
        try:
            gegevens = json.loads(regel)
        except json.JSONDecodeError:
            onleesbaar += 1
            half = half or nummer == len(ruwe) - 1
            continue
        if isinstance(gegevens, dict):
            regels.append(gegevens)
        else:
            onleesbaar += 1
    return {
        "regels": regels,
        "onleesbaar": onleesbaar,
        "half": half,
        "tekst": (f"{len(regels)} regel(s) gelezen"
                  + (f", waarvan {onleesbaar} onleesbaar" if onleesbaar else "")
                  + ("; de laatste regel was half geschreven." if half else ".")),
    }


def _regels_van(tussenstand) -> list[dict]:
    """Aanvaard een pad of al gelezen regels, zodat elke functie beide kan."""
    if isinstance(tussenstand, (str, Path)):
        return lees_tussenstand(tussenstand)["regels"]
    return list(tussenstand)


def _klaar(regel: dict) -> bool:
    """Is deze regel een volledig gekopieerd bestand?

    Alleen als de stand `klaar` is én de gekopieerde bytes de bronomvang halen,
    telt een bestand als af. Weet de regel geen bronomvang, dan geldt alleen de
    stand `klaar` (meer is niet vast te stellen).
    """
    if str(regel.get("status", "")) != "klaar":
        return False
    bron = regel.get("bron_bytes")
    gekopieerd = regel.get("gekopieerd")
    if isinstance(bron, (int, float)) and isinstance(gekopieerd, (int, float)):
        return gekopieerd >= bron
    return True


def _tijd_verschil(moment, nu: datetime) -> float | None:
    """Het aantal seconden van `nu` tot `moment` (positief als `moment` later is).

    Geeft `None` als het moment ontbreekt of niet te lezen is; de functies melden
    dat dan als onbekend.
    """
    if not moment:
        return None
    try:
        tijd = datetime.fromisoformat(str(moment))
    except ValueError:
        return None
    if tijd.tzinfo is None and nu.tzinfo is not None:
        tijd = tijd.replace(tzinfo=nu.tzinfo)
    if nu.tzinfo is None and tijd.tzinfo is not None:
        nu = nu.replace(tzinfo=tijd.tzinfo)
    return (tijd - nu).total_seconds()


# --------------------------------------------------------------------------
# 322-323, 340: een herstelplan op grond van de tussenstand
# --------------------------------------------------------------------------

def herstelplan_stroomuitval(tussenstand, *,
                             verwacht: list[str] | None = None) -> dict:
    """322 — Stroomuitval: lees de tussenstand en zeg waar er hervat wordt.

    De laatste regel met stand `bezig` is het bestand dat op het moment van de
    uitval geschreven werd. Daarvan staat alleen een deel op schijf en is de
    controlesom niet af; het wordt daarom **niet** vertrouwd en moet opnieuw.
    `verwacht` is de bestandslijst zoals die bij het begin is opgenomen. Is die er
    niet, dan is niet te controleren of de kaart nog meer bevatte.
    """
    regels = _regels_van(tussenstand)
    klaar = [str(r.get("bestand")) for r in regels if _klaar(r)]
    onbetrouwbaar = [str(r.get("bestand")) for r in regels
                     if str(r.get("status")) == "bezig" and not _klaar(r)]
    gezien = {str(r.get("bestand")) for r in regels}
    mogelijk_nog = [str(naam) for naam in (verwacht or []) if str(naam) not in gezien]
    hervat = next((str(r.get("bestand")) for r in regels if not _klaar(r)), None)

    if verwacht is None:
        niet_te_controleren = ["De bestandslijst van de kaart is niet opgenomen; "
                               "of er nog meer op de kaart staat is onbekend."]
    else:
        niet_te_controleren = []

    return {
        "nummer": 322,
        "klaar": klaar,
        "onbetrouwbaar": onbetrouwbaar,
        "mogelijk_nog_te_doen": mogelijk_nog,
        "hervat_bij": hervat,
        "niet_te_controleren": niet_te_controleren,
        "tekst": (("Niets te herstellen: alles is klaar." if not onbetrouwbaar and not hervat
                   else (f"Wis {onbetrouwbaar[0]} en kopieer opnieuw"
                         if onbetrouwbaar and hervat == onbetrouwbaar[0]
                         else f"Hervat bij {hervat}")
                        + (f"; daarna nog {len(mogelijk_nog)} bestand(en) volgens de lijst."
                           if mogelijk_nog else "."))),
    }


def kaart_weg_herstel(verwacht: list[dict], aanwezig_op_doel: list[dict]) -> dict:
    """323 — De kaart raakte los tijdens de ingest.

    Vergelijk de bestandslijst die bij de start van de kaart is opgenomen (met per
    bestand `naam` en `bytes`) met wat er nu op de bestemming staat. Wat compleet is
    blijft staan; wat half of afwezig is moet opnieuw zodra de kaart terug is. Omdat
    de kaart nu weg is, kan de software de bron niet meer controleren en zegt dat:
    de gekopieerde bestanden zijn niet tegen de kaart nagerekend.
    """
    verwacht_map = {str(b["naam"]): int(b.get("bytes", 0)) for b in verwacht}
    aanwezig_map = {str(b["naam"]): int(b.get("bytes", 0)) for b in aanwezig_op_doel}
    compleet, half, ontbreekt = [], [], []
    for naam, omvang in verwacht_map.items():
        if naam not in aanwezig_map:
            ontbreekt.append(naam)
        elif aanwezig_map[naam] == omvang:
            compleet.append(naam)
        else:
            half.append(naam)
    extra = sorted(set(aanwezig_map) - set(verwacht_map))
    te_doen = ontbreekt + half
    return {
        "nummer": 323,
        "compleet": compleet,
        "half": half,
        "ontbreekt": ontbreekt,
        "extra_op_doel": extra,
        "hervat_bij": te_doen[0] if te_doen else None,
        "controleerbaar": False,
        "niet_te_controleren": ("De kaart is losgeraakt; zolang die weg is kunnen de "
                                "gekopieerde bestanden niet tegen de bron worden "
                                "nagerekend."),
        "tekst": (f"{len(compleet)} bestand(en) compleet, {len(half)} half, "
                  f"{len(ontbreekt)} nog niet begonnen; hervat bij "
                  f"{te_doen[0] if te_doen else 'niets'}, zodra de kaart terug is."),
    }


def schijf_losgeraakt_herstel(tussenstand, *,
                              aanwezige_schijven: list[str] | None = None) -> dict:
    """340 — Schijf losgeraakt: welke bestemming is achter, en wat moet daar bij?

    De tussenstand houdt per bestemming (`doel`) bij wat klaar is. Vergelijk dat met
    de schijven die nu zijn aangesloten (`aanwezige_schijven`, namen of paden). De
    bestemming waarvan de schijf ontbreekt loopt achter; zodra die terug is, moeten
    daar de nog openstaande bestanden heen. Ontbreekt de schijvenlijst, dan is niet
    te controleren welke bestemming nog verbonden is.
    """
    regels = _regels_van(tussenstand)
    per_doel: dict[str, dict[str, list]] = {}
    for regel in regels:
        doel = str(regel.get("doel") or "?")
        vak = per_doel.setdefault(doel, {"klaar": [], "open": []})
        (vak["klaar"] if _klaar(regel) else vak["open"]).append(str(regel.get("bestand")))

    aanwezig = [str(s) for s in (aanwezige_schijven or [])]

    def verbonden(doel: str) -> bool | None:
        if aanwezige_schijven is None:
            return None
        return doel in aanwezig or Path(doel).name in aanwezig

    uitslag: dict[str, dict] = {}
    los: list[str] = []
    for doel, vak in sorted(per_doel.items()):
        aangesloten = verbonden(doel)
        if aangesloten is False:
            los.append(doel)
        uitslag[doel] = {
            "klaar": vak["klaar"],
            "open": vak["open"],
            "aantal_open": len(vak["open"]),
            "aangesloten": aangesloten,
        }
    if aanwezige_schijven is None:
        niet_te_controleren = ["De lijst van aangesloten schijven is niet opgenomen; "
                              "welke bestemming nog verbonden is, is onbekend."]
    else:
        niet_te_controleren = []
    return {
        "nummer": 340,
        "per_bestemming": uitslag,
        "losgeraakt": los,
        "niet_te_controleren": niet_te_controleren,
        "tekst": ("Geen losgeraakte schijf gevonden." if not los else
                  "Losgeraakt: " + ", ".join(los) + ". Sluit de schijf aan en kopieer "
                  "de openstaande bestanden bij."),
    }


# --------------------------------------------------------------------------
# 324-325: ruimte en leesfouten
# --------------------------------------------------------------------------

def past_de_ingest(vrije_ruimte_bytes: int, te_kopieren_bytes: int, *,
                   marge_bytes: int = 0) -> dict:
    """324 — Schijf vol: past deze ingest nog op de bestemming?

    `marge_bytes` is de speling die je zelf aanhoudt (bijvoorbeeld voor het manifest
    en de proefkopie). Is de vrije ruimte kleiner dan wat er nog bij moet plus de
    marge, dan past het niet en is het tekort precies te zien.
    """
    nodig = int(te_kopieren_bytes) + int(marge_bytes)
    tekort = nodig - int(vrije_ruimte_bytes)
    past = tekort <= 0
    return {
        "nummer": 324,
        "vrij_bytes": int(vrije_ruimte_bytes),
        "nodig_bytes": nodig,
        "tekort_bytes": max(0, tekort),
        "past": past,
        "advies": ("Er is ruimte genoeg voor deze ingest." if past else
                   f"Te weinig ruimte: {_ruimte(max(0, tekort))} tekort. "
                   "Maak ruimte vrij of kies een andere bestemming voordat je begint."),
    }


def leesfout_herstel(pad: str | Path, *, blokgrootte: int | None = None) -> dict:
    """325 — Leesfout op de kaart: lees blok voor blok en houd bij wat niet lukt.

    De kaart wordt niet geweigerd zodra één blok hapert. Elk onleesbaar blok wordt
    apart vastgelegd met zijn positie; wat wel leesbaar was wordt geteld. De
    onleesbare bytes zijn verloren tot een andere lezer of een herkansing ze wel
    krijgt, en dat wordt zo gemeld.
    """
    pad = Path(pad)
    if not pad.is_file():
        raise FileNotFoundError(f"{pad} is geen bestand")
    grootte = blokgrootte or 4 * 1024 * 1024
    totaal = pad.stat().st_size
    fouten: list[dict] = []
    gelezen = 0
    positie = 0
    with pad.open("rb") as stroom:
        index = 0
        while True:
            try:
                blok = stroom.read(grootte)
            except OSError as fout:
                fouten.append({"blok": index, "offset": positie, "fout": str(fout)})
                try:
                    stroom.seek(positie + grootte)
                except OSError:
                    break
                positie += grootte
                index += 1
                continue
            if not blok:
                break
            gelezen += len(blok)
            positie += len(blok)
            index += 1
    verloren = max(0, totaal - gelezen)
    return {
        "nummer": 325,
        "bestand": pad.name,
        "totaal_bytes": totaal,
        "gelezen_bytes": gelezen,
        "verloren_bytes": verloren,
        "fout_blokken": fouten,
        "schoon": not fouten,
        "advies": ("De kaart is schoon gelezen." if not fouten else
                   f"{len(fouten)} blok(ken) niet leesbaar; {verloren} bytes verloren. "
                   "Probeer een andere lezer of lees de kaart opnieuw voordat je hem wist; "
                   "wat verloren is, kan de software niet terughalen."),
    }


# --------------------------------------------------------------------------
# 327-330: verbinding, cloud en account
# --------------------------------------------------------------------------

def netwerkstoring_plan(pogingen: list[dict], *, nu: datetime | None = None,
                        basis_seconden: float = WACHT_BASIS_SECONDEN,
                        factor: float = WACHT_FACTOR) -> dict:
    """327 — Netwerkstoring: hoe lang duurt het al, en wanneer opnieuw proberen?

    `pogingen` is een lijst van `{"moment": iso, "gelukt": bool}` in tijdsvolgorde.
    De functie telt hoe lang de laatste reeks mislukkingen al duurt, rekent de
    volgende wachttijd uit (verdubbelend) en zegt of de storing hardnekkig is: dan
    is doorwachten zinloos en is lokaal opvangen verstandiger.
    """
    nu = nu or datetime.now(timezone.utc)
    reeks = 0
    eerste_mislukking = None
    for poging in reversed(pogingen):
        if poging.get("gelukt"):
            break
        reeks += 1
        eerste_mislukking = poging.get("moment")
    if not pogingen:
        return {"nummer": 327, "reeks": 0, "wacht_seconden": None,
                "duur_seconden": None, "hardnekkig": None,
                "tekst": "Geen pogingen om te beoordelen."}
    if reeks == 0:
        return {"nummer": 327, "reeks": 0, "wacht_seconden": 0.0, "duur_seconden": 0.0,
                "hardnekkig": False,
                "tekst": "De laatste poging lukte; er is geen storing om te herstellen."}
    wacht = round(basis_seconden * factor ** (reeks - 1), 1)
    verschil = _tijd_verschil(eerste_mislukking, nu)
    duur = None if verschil is None else max(0.0, -verschil)
    hardnekkig = duur is not None and duur >= STORING_HARDNEKKIG_SECONDEN
    return {
        "nummer": 327, "reeks": reeks, "wacht_seconden": wacht,
        "duur_seconden": duur, "hardnekkig": hardnekkig,
        "tekst": (f"{reeks} mislukte poging(en)"
                  + (f", al {duur:.0f} s" if duur is not None else "; begintijd onbekend")
                  + (" — hardnekkig, houd de uploads lokaal." if hardnekkig
                     else f" — probeer opnieuw over {wacht:.0f} s.")),
    }


def clouduitval_opvang(wachtrij: list[dict], lokale_vrije_ruimte_bytes: int) -> dict:
    """328 — Cloud uitval: kan het werk lokaal blijven wachten tot de cloud terug is?

    `wachtrij` is een lijst uploads die op de cloud wachten, met `naam` en `bytes`.
    De functie telt hoeveel er samen nog moeten en of de lokale ruimte dat kan
    opvangen. Wat er niet meer bij past, wordt gemeld zodat er niets stil verloren
    gaat.
    """
    regels = [r for r in wachtrij if isinstance(r, dict)]
    totaal = sum(int(r.get("bytes", 0)) for r in regels)
    tekort = totaal - int(lokale_vrije_ruimte_bytes)
    past = tekort <= 0
    return {
        "nummer": 328,
        "aantal": len(regels),
        "wacht_bytes": totaal,
        "vrij_bytes": int(lokale_vrije_ruimte_bytes),
        "tekort_bytes": max(0, tekort),
        "past_lokaal": past,
        "advies": (f"{len(regels)} upload(s) kunnen lokaal wachten op de cloud."
                   if past else
                   f"De lokale ruimte schiet {_ruimte(max(0, tekort))} tekort; "
                   "maak ruimte vrij of los de cloudstoring eerst op."),
    }


def account_geblokkeerd(account: dict, *, nu: datetime | None = None) -> dict:
    """330 — Account geblokkeerd: hoe lang nog, en kan het werk door?

    Kijkt naar `geblokkeerd`, `geblokkeerd_tot` (iso) en `offline_doorgaan` in het
    account. Is de blokkade tijdelijk en is de eindtijd bekend, dan is de resterende
    tijd uit te rekenen. Is er geen eindtijd, dan is de duur onbekend en zegt de
    functie dat, in plaats van te gokken.
    """
    nu = nu or datetime.now(timezone.utc)
    naam = str(account.get("naam") or "het account")
    if not account.get("geblokkeerd"):
        return {"nummer": 330, "naam": naam, "geblokkeerd": False, "resterend_seconden": 0.0,
                "duur_onbekend": False, "kan_offline_doorgaan": True,
                "tekst": f"{naam} is niet geblokkeerd."}
    rest = _tijd_verschil(account.get("geblokkeerd_tot"), nu) if account.get("geblokkeerd_tot") else None
    offline = bool(account.get("offline_doorgaan"))
    reden = str(account.get("reden") or "geen reden opgegeven")
    if rest is None:
        return {"nummer": 330, "naam": naam, "geblokkeerd": True, "resterend_seconden": None,
                "duur_onbekend": True, "kan_offline_doorgaan": offline, "reden": reden,
                "tekst": (f"{naam} is geblokkeerd ({reden}); hoe lang nog is onbekend. "
                          + ("Het werk gaat lokaal door." if offline else
                             "Er kan niets worden geüpload tot de blokkade is opgeheven."))}
    if rest <= 0:
        return {"nummer": 330, "naam": naam, "geblokkeerd": True, "resterend_seconden": 0.0,
                "duur_onbekend": False, "kan_offline_doorgaan": offline, "reden": reden,
                "tekst": (f"De opgegeven eindtijd van de blokkade op {naam} is verstreken; "
                          "of het account weer open is, is niet te controleren.")}
    return {"nummer": 330, "naam": naam, "geblokkeerd": True, "resterend_seconden": rest,
            "duur_onbekend": False, "kan_offline_doorgaan": offline, "reden": reden,
            "tekst": (f"{naam} is nog {rest / 60:.0f} minuten geblokkeerd ({reden}). "
                      + ("Het werk gaat lokaal door." if offline
                         else "Wacht tot de blokkade voorbij is."))}


# --------------------------------------------------------------------------
# 331, 333: administratie en gedeeltelijke upload
# --------------------------------------------------------------------------

def beschadigde_administratie(pad: str | Path) -> dict:
    """331 — Beschadigde administratie: welke regels zijn nog te redden?

    Leest het administratiebestand regel voor regel. Elke regel hoort één JSON-object
    te zijn; regels die dat niet zijn worden apart gezet met hun regelnummer en de
    reden, zodat je ze met de hand kunt bekijken. De software herstelt niets stil:
    wat niet leesbaar is, wordt als beschadigd gemeld.
    """
    pad = Path(pad)
    if not pad.is_file():
        return {"nummer": 331, "bestand": str(pad), "totaal_regels": 0,
                "gered": [], "aantal_gered": 0, "beschadigd": [], "aantal_beschadigd": 0,
                "alles_gered": False,
                "tekst": f"Geen administratie gevonden op {pad}."}
    ruwe = pad.read_text(encoding="utf-8", errors="replace").splitlines()
    gered: list[dict] = []
    beschadigd: list[dict] = []
    for nummer, regel in enumerate(ruwe, start=1):
        if not regel.strip():
            continue
        try:
            gegevens = json.loads(regel)
        except json.JSONDecodeError as fout:
            beschadigd.append({"regelnummer": nummer, "inhoud": regel[:120], "reden": str(fout)})
            continue
        if not isinstance(gegevens, dict):
            beschadigd.append({"regelnummer": nummer, "inhoud": regel[:120],
                               "reden": "geen object (geen { ... })"})
            continue
        gered.append(gegevens)
    totaal = len(gered) + len(beschadigd)
    return {
        "nummer": 331, "bestand": pad.name, "totaal_regels": totaal,
        "gered": gered, "aantal_gered": len(gered),
        "beschadigd": beschadigd, "aantal_beschadigd": len(beschadigd),
        "alles_gered": not beschadigd,
        "tekst": (f"{len(gered)} van {totaal} regel(s) te redden"
                  + ("" if not beschadigd else
                     "; beschadigd: regel "
                     + ", ".join(str(b["regelnummer"]) for b in beschadigd)) + "."),
    }


def gedeeltelijke_upload(delen: list[dict], *, totaal_delen: int | None = None) -> dict:
    """333 — Gedeeltelijke upload: welke delen zijn al binnen en wat moet nog?

    `delen` is de deellijst die de dienst teruggeeft, met per deel `deel`,
    `verwacht_bytes` en `ontvangen_bytes`. Een deel is klaar als de ontvangen bytes
    de verwachte halen; een deel met een begin maar zonder einde is deels; een deel
    dat helemaal niet gemeld is (binnen `totaal_delen`) ontbreekt. Van ontbrekende
    delen is de omvang onbekend en dat wordt gemeld.
    """
    regels = [d for d in delen if isinstance(d, dict)]
    klaar: list = []
    deels: list = []
    leeg: list = []
    nog_bytes = 0
    gezien: set = set()
    for deel in regels:
        nummer = deel.get("deel")
        verwacht = deel.get("verwacht_bytes")
        if verwacht is None:
            continue
        gezien.add(nummer)
        ontvangen = int(deel.get("ontvangen_bytes") or 0)
        omvang = int(verwacht)
        if ontvangen >= omvang:
            klaar.append(nummer)
        else:
            nog_bytes += max(0, omvang - ontvangen)
            (deels if ontvangen > 0 else leeg).append(nummer)
    ontbreekt: list = []
    if totaal_delen is not None:
        ontbreekt = [n for n in range(1, int(totaal_delen) + 1) if n not in gezien]
    moeten_opnieuw = sorted(deels + leeg + ontbreekt)
    return {
        "nummer": 333,
        "klaar": klaar,
        "deels": deels,
        "leeg": leeg,
        "ontbreekt": ontbreekt,
        "nog_bytes": nog_bytes,
        "nog_bytes_onbekend": bool(ontbreekt),
        "moeten_opnieuw": moeten_opnieuw,
        "tekst": (f"{len(klaar)} deel(delen) klaar; {len(moeten_opnieuw)} nog te doen "
                  f"({nog_bytes} bytes bekend"
                  + (", plus onbekende omvang voor ontbrekende delen" if ontbreekt else "")
                  + ")."),
    }


# --------------------------------------------------------------------------
# 339: antivirus
# --------------------------------------------------------------------------

def antivirusblokkade(pad: str | Path, *, metingen: list[dict] | None = None,
                      proberen: bool = True) -> dict:
    """339 — Antivirusblokkade: staat het bestand vast of komt de kopie niet verder?

    Twee dingen worden nagegaan. Ten eerste de groei: uit `metingen` (regels met
    `moment` en `bytes`) blijkt of er nog vooruitgang is; staat de teller tussen de
    laatste twee metingen stil, dan is dat verdacht. Ten tweede een echte proef: kan
    het bestand nog worden geopend om bij te schrijven? Lukt dat niet, dan houdt iets
    anders het vast. Kan de software het niet vaststellen, dan blijft het antwoord
    `None` in plaats van een gok.
    """
    metingen = [m for m in (metingen or []) if isinstance(m, dict)]
    groei = None
    if len(metingen) >= 2:
        groei = int(metingen[-1].get("bytes", 0)) - int(metingen[-2].get("bytes", 0))
    stilstand = (groei == 0) if groei is not None else None

    vergrendeld = None
    pad = Path(pad)
    if proberen and pad.is_file():
        try:
            with pad.open("r+b"):
                pass
            vergrendeld = False
        except OSError:
            vergrendeld = True

    signalen = [s for s in (stilstand, vergrendeld) if s is not None]
    geblokkeerd = any(signalen) if signalen else None
    if geblokkeerd is None:
        tekst = "Niet vast te stellen of het bestand wordt tegengehouden."
    elif geblokkeerd:
        reden = []
        if stilstand:
            reden.append("de kopie staat stil")
        if vergrendeld:
            reden.append("het bestand kan niet worden bijgeschreven")
        tekst = "Verdacht: " + " en ".join(reden) + ". Controleer de virusscanner en hervat daarna."
    else:
        tekst = "Geen aanwijzing dat het bestand wordt tegengehouden."
    return {
        "nummer": 339,
        "groei_bytes": groei,
        "stilstand": stilstand,
        "vergrendeld": vergrendeld,
        "geblokkeerd": geblokkeerd,
        "tekst": tekst,
    }


# --------------------------------------------------------------------------
# De tabel voor op de opdrachtregel
# --------------------------------------------------------------------------

def tabel() -> list[dict]:
    """De elf opties op een rij, met per stuk het nummer, de titel en de functie."""
    return [{"nummer": nummer, "titel": titel, "functie": functie}
            for nummer, titel, functie in OPTIES]


def beschrijf() -> str:
    """Een leesbare tabel met de elf opties van groep Q."""
    regels = ["Foutscenario's en herstel (500-boek 322-340)", "",
              f"{'nr':>3}  {'scenario':<26} {'functie':<28}"]
    regels.append("-" * 60)
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {titel:<26} {functie:<28}")
    return "\n".join(regels)
