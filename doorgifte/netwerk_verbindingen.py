"""Netwerk en verbindingen: groep D van het 250-boek (opties 54-69).

Deze module gaat over de weg van de kaart naar een machine die niet naast je
staat: een server, een NAS, een andere vestiging. Wat er onderweg misgaat is
bijna nooit het kopiëren zelf, maar de verbinding ervoor.

Wat al in `netwerk.py` staat, wordt hier niet overgedaan maar aangeroepen: de
doorvoer van de verbindingen (SMB, NFS, SFTP, VPN) en de echte meting naar een
map komen daar vandaan. Wat er nieuw bij komt en hier echt gebeurt:

* **Vooraf kijken** (54, 56, 65): of de bestemming bereikbaar en beschrijfbaar
  is, hoe snel er werkelijk geschreven wordt (een proefbestand dat meteen weer
  verdwijnt), en of de netwerkschijf niet bijna vol zit.
* **Rekenen aan herstel en routes** (57, 58): waar een afgebroken kopie verder
  gaat en met welke oplopende wachttijd hij het opnieuw probeert, en welke
  tweede route of server wordt gepakt als de eerste wegvalt.
* **Verdelen en voorrang** (59, 66, 67, 68): hoeveel de ingest mag gebruiken
  naast ander verkeer, wanneer hij voorrang nodig heeft, hoe je hetzelfde
  materiaal tegelijk naar meerdere doelen stuurt, en een aparte laag voor grote
  maar langzame netwerkopslag.
* **Vastleggen** (61, 69): een netwerklogboek met tijd en resultaat, en een
  beoordeling van de verbindingskwaliteit uit packetverlies en vertraging.
* **Klein maar echt** (62, 63, 64): wifi afraden of blokkeren bij grote
  volumes, de tweede locatie als doel uitrekenen, en een Wake-on-LAN-pakket dat
  werkelijk gebouwd wordt (het versturen is mensenwerk).

Waar gemeten kan worden, wordt gemeten (optie 56 schrijft een proefbestand in de
map die je aanwijst en ruimt het op); al het andere wordt doorgerekend uit wat de
verbinding kan. Er wordt niets naar buiten gestuurd.
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import datetime
from pathlib import Path

from doorgifte import netwerk
#: Onder dit deel van de nominale doorvoer heet iets 'traag' — dezelfde grens als
#: in `netwerk.py`, zodat 'traag' overal hetzelfde betekent.
TRAAG_DREMPEL = netwerk.TRAAG_DREMPEL

#: Een draadloze verbinding blokkeren we boven deze omvang; daaronder alleen waarschuwen.
WIFI_GRENS_BYTES = 10 * 1024 ** 3  # 10 GB

#: Vanaf dit deel van de vrije ruimte opgebruikt is, waarschuwt de netwerkschijf-status.
VOL_DREMPEL = 0.90

#: Waar de ondersteunde netwerkprotocollen op draaien, met de vorm van het adres.
PROTOCOL_GEGEVENS: dict[str, dict] = {
    "SMB": {"poort": 445, "url": "smb://server/share",
            "opmerking": "Standaarddeling voor Windows en macOS; zet SMB1 uit."},
    "NFS": {"poort": 2049, "url": "nfs://server:/export",
            "opmerking": "Voor Linux en opslagsystemen; snel, zonder Kerberos niet versleuteld."},
    "SFTP": {"poort": 22, "url": "sftp://gebruiker@server/pad",
             "opmerking": "Over SSH; de gebruikelijke keuze naar buiten toe."},
}

#: Namen waarmee je de protocollen ook mag aanduiden, naar de netwerk-naam.
PROTOCOL_ALIASSEN = {
    "smb": "SMB", "cifs": "SMB", "smb2": "SMB", "smb3": "SMB",
    "nfs": "NFS", "nfs4": "NFS",
    "sftp": "SFTP", "ssh": "SFTP",
}


class NetwerkError(ValueError):
    """Een handeling die niet kan, of een waarde die niet klopt, met de reden erbij."""


# --------------------------------------------------------------------------
# 54: netwerkcontrole vooraf
# --------------------------------------------------------------------------

def netwerkcontrole(pad: str | Path) -> dict:
    """54 — Is de doelserver bereikbaar en beschrijfbaar, en is er ruimte?

    De functie kijkt of de map bestaat, schrijft er een klein proefbestand neer
    (en haalt het meteen weer weg) om te bewijzen dat er geschreven mag worden,
    en leest de vrije ruimte van het bestandssysteem. Wat niet te controleren
    viel, heet ``onbekend`` en niet 'in orde'.
    """
    pad = Path(pad)
    uitslag = {
        "pad": str(pad),
        "bereikbaar": False,
        "beschrijfbaar": False,
        "vrij_bytes": None,
        "controles": [],
    }
    try:
        uitslag["bereikbaar"] = pad.is_dir()
    except OSError as fout:
        uitslag["controles"].append({"naam": "bereikbaarheid", "uitkomst": "onbekend",
                                     "detail": str(fout)})
        uitslag["tekst"] = f"{pad} is niet te bekijken: {fout}"
        return uitslag
    if not uitslag["bereikbaar"]:
        uitslag["controles"].append({"naam": "bereikbaarheid", "uitkomst": "fout",
                                     "detail": "geen bestaande map"})
        uitslag["tekst"] = (f"{pad} is geen bestaande map. Controleer of de share of "
                            "schijf gekoppeld is.")
        return uitslag
    uitslag["controles"].append({"naam": "bereikbaarheid", "uitkomst": "in orde",
                                 "detail": "de map bestaat"})

    proef = pad / ".werdens-netwerkcontrole"
    try:
        proef.write_bytes(b"werdens")
        uitslag["beschrijfbaar"] = True
        uitslag["controles"].append({"naam": "beschrijfbaarheid", "uitkomst": "in orde",
                                     "detail": "een proefbestand kon worden weggeschreven"})
    except OSError as fout:
        uitslag["controles"].append({"naam": "beschrijfbaarheid", "uitkomst": "fout",
                                     "detail": f"schrijven mislukte: {fout}"})
    finally:
        try:
            proef.unlink()
        except OSError:
            pass

    try:
        uitslag["vrij_bytes"] = shutil.disk_usage(pad).free
        uitslag["controles"].append(
            {"naam": "vrije ruimte", "uitkomst": "in orde",
             "detail": f"{_ruimte(uitslag['vrij_bytes'])} vrij"})
    except OSError as fout:
        uitslag["controles"].append({"naam": "vrije ruimte", "uitkomst": "onbekend",
                                     "detail": str(fout)})

    klaar = uitslag["bereikbaar"] and uitslag["beschrijfbaar"]
    uitslag["tekst"] = (
        f"{pad} is bereikbaar en beschrijfbaar." if klaar else
        f"{pad} is bereikbaar maar NIET beschrijfbaar; schrijf hier niet naartoe.")
    return uitslag


# --------------------------------------------------------------------------
# 55: SMB, NFS en SFTP als bestemming
# --------------------------------------------------------------------------

def protocol_bestemming(protocol: str, *, link: str = "10 GbE") -> dict:
    """55 — Beschrijf een netwerkbestemming over SMB, NFS of SFTP.

    De doorvoer van een protocol is die van de verbinding eronder maal de
    productiefactor (uit `netwerk.py`): SFTP versleutelt en houdt ongeveer twee
    derde over. Een onbekend protocol wordt geweigerd met de lijst erbij, in
    plaats van gegokt.
    """
    naam = PROTOCOL_ALIASSEN.get(str(protocol).strip().casefold())
    if naam is None or naam not in PROTOCOL_GEGEVENS:
        raise NetwerkError(
            f"Onbekend protocol '{protocol}'. Kies uit: "
            + ", ".join(sorted(PROTOCOL_GEGEVENS)) + ".")
    verbinding = netwerk.verbinding(naam)
    onderlaag = netwerk.verbinding(link)
    if onderlaag.is_protocol:
        raise NetwerkError(f"{onderlaag.naam} is zelf een protocol; geef een echte verbinding op.")
    basis = float(onderlaag.praktijk_mbps or 0)
    effectief = round(basis * float(verbinding.productiefactor or 1.0), 1)
    gegevens = PROTOCOL_GEGEVENS[naam]
    return {
        "protocol": naam,
        "poort": gegevens["poort"],
        "url": gegevens["url"],
        "versleuteld": verbinding.versleuteld,
        "versleuteling": verbinding.versleuteling_tekst,
        "link": onderlaag.naam,
        "productiefactor": verbinding.productiefactor,
        "effectief_mbps": effectief,
        "opmerking": gegevens["opmerking"],
        "tekst": (f"{naam} over {onderlaag.naam} (poort {gegevens['poort']}, "
                  f"{gegevens['url']}) levert ongeveer {effectief:.0f} Mbit/s; "
                  f"{verbinding.versleuteling_tekst}."),
    }


# --------------------------------------------------------------------------
# 56: netwerkdoorvoer meten
# --------------------------------------------------------------------------

def doorvoer_meten(pad: str | Path, *, proef_mb: int = 64,
                   verwacht: str | None = "10 GbE") -> dict:
    """56 — Een echte snelheidstest naar de server, met een proefbestand.

    Er wordt ``proef_mb`` megabyte naar ``pad`` geschreven, teruggelezen en het
    bestand meteen weer opgeruimd (het echte werk zit in `netwerk.controleer_pad`).
    Met ``verwacht`` erbij wordt de meting naast de belofte van die verbinding
    gelegd; zonder ``verwacht`` blijft het bij het getal en volgt er geen oordeel.
    """
    meting = netwerk.controleer_pad(pad, naam=verwacht, proef_mb=proef_mb)
    mbit = meting.get("gemeten_mbps")
    uitslag = {
        "pad": meting["pad"],
        "meetbaar": meting["meetbaar"],
        "seconden": meting.get("seconden"),
        "mbit_per_s": mbit,
        "mb_per_s": round(mbit / 8, 1) if mbit else None,
        "verwacht_mbps": meting.get("verwacht_mbps"),
        "deel_van_verwacht": meting.get("deel_van_verwacht"),
        "oordeel": meting["oordeel"],
        "waarschuwingen": list(meting.get("waarschuwingen", [])),
    }
    if mbit:
        uitslag["tekst"] = (f"{pad}: {mbit:.0f} Mbit/s ({mbit / 8:.0f} MB/s) gemeten over "
                            f"{meting.get('seconden')} s — {meting['oordeel']}.")
    else:
        uitslag["tekst"] = f"{pad}: niet meetbaar; " + "; ".join(uitslag["waarschuwingen"])
    return uitslag


# --------------------------------------------------------------------------
# 57: verbindingsherstel met oplopende wachttijd
# --------------------------------------------------------------------------

def herstelplan(bestanden: list[dict], *, max_pogingen: int = 5,
                basis_wachttijd: float = 2.0) -> dict:
    """57 — Waar gaat een afgebroken netwerkkopie verder, en met welke wachttijd?

    ``bestanden`` zijn regels met ``naam``, ``bytes`` en ``gekopieerd``. Het
    hervatpunt is het eerste bestand dat nog niet compleet is; de rest die nog
    moet volgt uit de som. Elke volgende poging wacht twee keer zo lang als de
    vorige (2, 4, 8, ... seconden), zodat een haperende verbinding niet wordt
    overvraagd.
    """
    wachttijden = [round(basis_wachttijd * (2 ** poging), 1) for poging in range(max_pogingen)]
    open_bestanden = []
    rest_bytes = 0
    hervatpunt = None
    for regel in bestanden:
        naam = str(regel.get("naam", "?"))
        totaal = int(regel.get("bytes", 0))
        gekopieerd = int(regel.get("gekopieerd", 0))
        if gekopieerd < totaal:
            rest = totaal - gekopieerd
            rest_bytes += rest
            open_bestanden.append(naam)
            if hervatpunt is None:
                hervatpunt = naam
    klaar = not open_bestanden
    return {
        "aantal_bestanden": len(bestanden),
        "open_bestanden": open_bestanden,
        "rest_bytes": rest_bytes,
        "hervatpunt": hervatpunt,
        "wachttijden": wachttijden,
        "totaal_wachttijd": round(sum(wachttijden), 1),
        "klaar": klaar,
        "tekst": ("Alles is al gekopieerd; er valt niets te hervatten." if klaar else
                  f"Hervatten bij '{hervatpunt}'; nog {len(open_bestanden)} bestand(en), "
                  f"{_ruimte(rest_bytes)}. Nieuwe pogingen met wachttijden "
                  + ", ".join(str(w) for w in wachttijden) + " s."),
    }


# --------------------------------------------------------------------------
# 58: meerdere netwerkpaden
# --------------------------------------------------------------------------

def kies_route(paden: list[dict]) -> dict:
    """58 — Welke route of server wordt gepakt als de eerste wegvalt?

    ``paden`` staan in volgorde van voorkeur, elk met ``naam`` en ``bereikbaar``
    (en eventueel ``mbps``). De eerste bereikbare is de keuze; de rest blijft als
    achtervang. Komt er geen enkele door, dan zegt de functie dat met zoveel
    woorden in plaats van er één aan te wijzen.
    """
    if not paden:
        raise NetwerkError("Geef minstens één netwerkpad op om uit te kiezen.")
    overgeslagen = [str(p.get("naam", "?")) for p in paden if not p.get("bereikbaar")]
    gekozen = next((p for p in paden if p.get("bereikbaar")), None)
    return {
        "gekozen": gekozen.get("naam") if gekozen else None,
        "gekozen_mbps": (gekozen or {}).get("mbps"),
        "overgeslagen": overgeslagen,
        "achtervang": [str(p.get("naam", "?")) for p in paden if p.get("bereikbaar") and p is not gekozen],
        "tekst": ("Geen enkel netwerkpad is bereikbaar; de kopie kan niet lopen." if gekozen is None
                  else f"Route gekozen: {gekozen.get('naam')}"
                       + (f"; overgeslagen (niet bereikbaar): {', '.join(overgeslagen)}."
                          if overgeslagen else "; alles was bereikbaar.")),
    }


# --------------------------------------------------------------------------
# 59: bandbreedteverdeling
# --------------------------------------------------------------------------

def bandbreedteverdeling(totaal_mbps: float, ingest_mbps: float, *,
                         andere_mbps: float = 0.0) -> dict:
    """59 — Hoeveel mag de ingest gebruiken naast ander verkeer op de lijn?

    De rest van het verkeer houdt zijn deel; wat overblijft is het plafond voor de
    ingest. Vraagt de ingest meer dan er over is, dan meldt de functie een tekort
    in plaats van te doen alsof het past.
    """
    if totaal_mbps <= 0:
        raise NetwerkError("De totale bandbreedte moet groter dan nul zijn.")
    if ingest_mbps < 0 or andere_mbps < 0:
        raise NetwerkError("De aandelen mogen niet negatief zijn.")
    beschikbaar = max(0.0, totaal_mbps - andere_mbps)
    toegestaan = min(ingest_mbps, beschikbaar)
    tekort = max(0.0, ingest_mbps - beschikbaar)
    return {
        "totaal_mbps": totaal_mbps,
        "andere_mbps": andere_mbps,
        "ingest_gevraagd_mbps": ingest_mbps,
        "ingest_toegestaan_mbps": round(toegestaan, 1),
        "tekort_mbps": round(tekort, 1),
        "benutting": round(toegestaan / totaal_mbps, 2),
        "tekst": (f"Van {totaal_mbps:.0f} Mbit/s gaat {andere_mbps:.0f} naar ander verkeer; "
                  f"de ingest mag {toegestaan:.0f} Mbit/s gebruiken."
                  + (f" Er is een tekort van {tekort:.0f} Mbit/s: verlaag de ingest of "
                     "verplaats hem naar een rustiger moment." if tekort else "")),
    }


# --------------------------------------------------------------------------
# 60: VPN-koppeling
# --------------------------------------------------------------------------

def vpn_koppeling(locatie: str, omvang_bytes: float, *, link: str = "1 GbE",
                  vertraging_ms: float = 25.0) -> dict:
    """60 — Veilig naar een externe locatie schrijven via een vaste tunnel.

    De doorvoer van een VPN is die van de verbinding eronder maal de
    productiefactor (ongeveer twee derde, uit `netwerk.py`); de vertraging van de
    omweg komt er bovenop. De functie rekent de verwachte tijd uit en waarschuwt
    als het volume zo groot is dat de tunnel een knelpunt wordt.
    """
    verwacht = netwerk.verwachte_tijd("VPN", omvang_bytes, link)
    waarschuwing = (
        "Dit volume is groot voor een tunnel; overweeg het materiaal eerst op een "
        "schijf te zetten en die te versturen."
        if verwacht["seconden"] > 4 * 3600 else "")
    return {
        "locatie": locatie,
        "link": link,
        "doorvoer_mbps": verwacht["doorvoer_mbps"],
        "seconden": verwacht["seconden"],
        "vertraging_ms": vertraging_ms,
        "waarschuwing": waarschuwing,
        "tekst": (f"Naar {locatie} via een VPN over {link}: ongeveer "
                  f"{verwacht['doorvoer_mbps']:.0f} Mbit/s en {verwacht['tekst']} "
                  f"(vertraging circa {vertraging_ms:.0f} ms)."
                  + (" " + waarschuwing if waarschuwing else "")),
    }


# --------------------------------------------------------------------------
# 61: netwerklogboek
# --------------------------------------------------------------------------

class Netwerklog:
    """61 — Een log dat elke netwerkactie met tijd en resultaat vastlegt.

    Elke regel is één handeling (verbinden, meten, kopiëren, hervatten) met het
    doel, of het lukte en wanneer. Het bestand wordt als JSON-regels bijgeschreven,
    dus een half geschreven regel kan de rest niet onleesbaar maken.
    """

    def __init__(self, pad: str | Path):
        self.pad = Path(pad)

    def noteer(self, *, wat: str, doel: str, gelukt: bool, nu: datetime | None = None,
               opmerking: str = "") -> dict:
        moment = (nu or datetime.now()).isoformat(timespec="seconds")
        regel = {"datum": moment, "wat": wat, "doel": doel,
                 "resultaat": "gelukt" if gelukt else "mislukt", "opmerking": opmerking}
        self.pad.parent.mkdir(parents=True, exist_ok=True)
        if self.pad.is_file():
            with self.pad.open("rb") as inp:
                inp.seek(0, 2)
                if inp.tell():
                    inp.seek(-1, 2)
                    if inp.read(1) != b"\n":
                        with self.pad.open("a", encoding="utf-8") as uit:
                            uit.write("\n")
        with self.pad.open("a", encoding="utf-8") as uit:
            uit.write(json.dumps(regel, ensure_ascii=False) + "\n")
        return regel

    def regels(self) -> list[dict]:
        if not self.pad.is_file():
            return []
        uit = []
        for regel in self.pad.read_text(encoding="utf-8").splitlines():
            if not regel.strip():
                continue
            try:
                uit.append(json.loads(regel))
            except json.JSONDecodeError:
                continue  # een half geschreven regel mag de rest niet onleesbaar maken
        return uit


def netwerksamenvatting(log: Netwerklog) -> dict:
    """61 — Hoeveel netwerkacties lukten er en hoeveel mislukten?"""
    regels = log.regels()
    gelukt = sum(1 for r in regels if r.get("resultaat") == "gelukt")
    return {
        "aantal": len(regels),
        "gelukt": gelukt,
        "mislukt": len(regels) - gelukt,
        "tekst": (f"{len(regels)} netwerkactie(s): {gelukt} gelukt, "
                  f"{len(regels) - gelukt} mislukt."),
    }


# --------------------------------------------------------------------------
# 62: wifi afraden
# --------------------------------------------------------------------------

def wifi_afraden(soort: str, *, omvang_bytes: float | None = None,
                 mbps: float | None = None) -> dict:
    """62 — Waarschuw of blokkeer een ingest over een draadloze verbinding.

    Draadloos is gedeeld en onvoorspelbaar. Grote volumes (boven 10 GB) horen
    dwingend aan een kabel; kleinere vragen om een waarschuwing; bekabeld is in
    orde. De ``soort`` komt overeen met de soorten uit `netwerk.py`
    (``bekabeld``, ``draadloos``, ``bus``).
    """
    if soort not in netwerk.SOORTEN:
        raise NetwerkError(f"Onbekende soort '{soort}'. Kies uit: {', '.join(netwerk.SOORTEN)}.")
    if soort != netwerk.DRAADLOOS:
        return {"soort": soort, "draadloos": False, "oordeel": "in orde",
                "tekst": f"{soort}: geen draadloze verbinding, de ingest kan lopen."}
    groot = omvang_bytes is not None and omvang_bytes > WIFI_GRENS_BYTES
    oordeel = "blokkeren" if groot else "waarschuwen"
    return {
        "soort": soort,
        "draadloos": True,
        "oordeel": oordeel,
        "omvang_bytes": omvang_bytes,
        "mbps": mbps,
        "tekst": (f"Draadloos is gedeeld en onvoorspelbaar"
                  + (f"; voor {_ruimte(omvang_bytes)} is dat te veel" if groot else "")
                  + f" — {oordeel}. Zet een grote overname aan een kabel."),
    }


# --------------------------------------------------------------------------
# 63: tweede locatie als doel
# --------------------------------------------------------------------------

def tweede_locatie(omvang_bytes: float, *, lokaal_mbps: float, extern_mbps: float) -> dict:
    """63 — Naar een andere vestiging kopiëren: hoe lang doet dat over beide wegen?

    Rekent de tijd uit over de lokale lijn en over de verbinding naar de andere
    vestiging, en wijst de snelste aan. Wat een seconde per weg kost, is ook wat
    het gelijktijdig kopiëren naar beide duurt (de traagste bepaalt).
    """
    if lokaal_mbps <= 0 or extern_mbps <= 0:
        raise NetwerkError("Beide doorvoeren moeten groter dan nul zijn.")
    seconden_lokaal = omvang_bytes * 8 / (lokaal_mbps * 1_000_000)
    seconden_extern = omvang_bytes * 8 / (extern_mbps * 1_000_000)
    snelst = "lokaal" if seconden_lokaal <= seconden_extern else "externe locatie"
    return {
        "omvang_bytes": omvang_bytes,
        "lokaal_mbps": lokaal_mbps,
        "extern_mbps": extern_mbps,
        "seconden_lokaal": round(seconden_lokaal, 1),
        "seconden_extern": round(seconden_extern, 1),
        "tijd_lokaal": netwerk.duur_tekst(seconden_lokaal),
        "tijd_extern": netwerk.duur_tekst(seconden_extern),
        "snelst": snelst,
        "tekst": (f"Naar de tweede locatie duurt {netwerk.duur_tekst(seconden_extern)} "
                  f"tegen {netwerk.duur_tekst(seconden_lokaal)} lokaal; het snelst is "
                  f"{snelst}."),
    }


# --------------------------------------------------------------------------
# 64: Wake-on-LAN
# --------------------------------------------------------------------------

def _mac_bytes(mac: str) -> bytes:
    """Zet een MAC-adres om naar zes bytes, met welke schrijfwijze dan ook."""
    schoon = re.sub(r"[^0-9a-fA-F]", "", str(mac))
    if len(schoon) != 12:
        raise NetwerkError(f"'{mac}' is geen geldig MAC-adres (zes paren van twee tekens).")
    return bytes.fromhex(schoon)


def wol_pakket(mac: str, *, herhalingen: int = 16) -> dict:
    """64 — Bouw een Wake-on-LAN-pakket om een doelmachine op afstand aan te zetten.

    Het pakket is zes keer 0xFF gevolgd door het MAC-adres zestien keer herhaald
    (102 byte). De functie bouwt het pakket werkelijk op; het versturen (naar
    poort 9 of 7 van het subnet) is aan de aanroeper.
    """
    adres = _mac_bytes(mac)
    pakket = b"\xff" * 6 + adres * herhalingen
    netjes = ":".join(f"{b:02x}" for b in adres)
    return {
        "mac": netjes,
        "bytes": len(pakket),
        "poort": 9,
        "pakket_hex": pakket.hex(),
        "tekst": (f"Wake-on-LAN-pakket voor {netjes}: {len(pakket)} byte, te sturen als "
                  "broadcast naar UDP-poort 9."),
    }


# --------------------------------------------------------------------------
# 65: netwerkschijf-status
# --------------------------------------------------------------------------

def netwerkschijf_status(vrij_bytes: float, totaal_bytes: float, *,
                         drempel: float = VOL_DREMPEL) -> dict:
    """65 — Waarschuwen wanneer een netwerkbestemming bijna vol is.

    De functie rekent uit welk deel er gebruikt is en waarschuwt boven ``drempel``
    (standaard negentig procent). Zo is opgebruikte ruimte een getal en geen
    verrassing midden in een ingest.
    """
    if totaal_bytes <= 0:
        raise NetwerkError("De totale omvang van de schijf moet groter dan nul zijn.")
    vrij_bytes = max(0.0, float(vrij_bytes))
    gebruikt = 1.0 - (vrij_bytes / totaal_bytes)
    bijna_vol = gebruikt >= drempel
    return {
        "vrij_bytes": vrij_bytes,
        "totaal_bytes": float(totaal_bytes),
        "gebruikt_deel": round(gebruikt, 3),
        "drempel": drempel,
        "bijna_vol": bijna_vol,
        "tekst": (f"{_ruimte(vrij_bytes)} vrij van {_ruimte(totaal_bytes)} "
                  f"({gebruikt * 100:.0f}% gebruikt) — "
                  + ("bijna vol, ruim op tijd een andere bestemming kiezen."
                     if bijna_vol else "voldoende ruimte.")),
    }


# --------------------------------------------------------------------------
# 66: prioriteit op de server
# --------------------------------------------------------------------------

def serverprioriteit(link_mbps: float, ingest_mbps: float, *, andere_mbps: float = 0.0) -> dict:
    """66 — Krijgt de ingest voorrang op het netwerk, of past het zonder?

    Zolang ander verkeer plus de ingest binnen de lijn passen is er geen
    voorrang nodig. Komt het erboven, dan adviseert de functie de hoogste
    prioriteitsklasse (QoS, DSCP EF) voor de ingest en rekent uit hoeveel er
    gereserveerd moet worden.
    """
    if link_mbps <= 0:
        raise NetwerkError("De doorvoer van de lijn moet groter dan nul zijn.")
    nodig = ingest_mbps + andere_mbps
    voorrang = nodig > link_mbps
    return {
        "link_mbps": link_mbps,
        "ingest_mbps": ingest_mbps,
        "andere_mbps": andere_mbps,
        "nodige_mbps": nodig,
        "prioriteit_nodig": voorrang,
        "klasse": "hoog (DSCP EF)" if voorrang else "normaal",
        "reserve_mbps": round(ingest_mbps, 1) if voorrang else 0.0,
        "tekst": (f"Ander verkeer ({andere_mbps:.0f}) plus ingest ({ingest_mbps:.0f}) is "
                  f"{nodig:.0f} Mbit/s op een lijn van {link_mbps:.0f}: "
                  + ("voorrang instellen voor de ingest." if voorrang
                     else "geen voorrang nodig.")),
    }


# --------------------------------------------------------------------------
# 67: naar meerdere bestemmingen tegelijk
# --------------------------------------------------------------------------

def meerdere_bestemmingen(omvang_bytes: float, doelen: list[dict]) -> dict:
    """67 — Hetzelfde materiaal gelijktijdig naar meerdere doelen sturen.

    ``doelen`` zijn regels met ``naam`` en ``mbps``. Bij gelijktijdig kopiëren
    ontvangt elk doel het volledige materiaal, dus het geheel is klaar wanneer het
    traagste doel klaar is. De functie rekent per doel de tijd uit en neemt de
    traagste als de totaaltijd.
    """
    if not doelen:
        raise NetwerkError("Geef minstens één doel op.")
    per_doel = []
    for doel in doelen:
        naam = str(doel.get("naam", "?"))
        mbps = float(doel.get("mbps", 0))
        if mbps <= 0:
            raise NetwerkError(f"Doel '{naam}' heeft geen bruikbare doorvoer.")
        seconden = omvang_bytes * 8 / (mbps * 1_000_000)
        per_doel.append({"naam": naam, "mbps": mbps, "seconden": round(seconden, 1),
                         "tijd": netwerk.duur_tekst(seconden)})
    traagste = max(per_doel, key=lambda d: d["seconden"])
    return {
        "omvang_bytes": omvang_bytes,
        "aantal": len(per_doel),
        "per_doel": per_doel,
        "traagste_doel": traagste["naam"],
        "totaal_seconden": traagste["seconden"],
        "tekst": (f"Naar {len(per_doel)} bestemmingen tegelijk; klaar na "
                  f"{traagste['tijd']} (het traagste doel is {traagste['naam']})."),
    }


# --------------------------------------------------------------------------
# 68: trage netwerklaag
# --------------------------------------------------------------------------

#: Boven deze doorvoer (Mbit/s) heet een netwerkbestemming 'snel', daaronder 'traag'.
SNEL_DREMPEL_MBPS = 1000.0


def trage_netwerklaag(bronnen: list[dict], *, snel_drempel: float = SNEL_DREMPEL_MBPS) -> dict:
    """68 — Een aparte laag voor grote maar langzame netwerkopslag.

    ``bronnen`` zijn regels met ``naam``, ``mbps`` en ``bytes``. Wat onder de
    ``snel_drempel`` blijft, hoort in de trage laag: daar gaat het materiaal als
    bulk naartoe, buiten de snelle weg om. Per laag wordt de totale omvang en de
    benodigde tijd berekend.
    """
    snel, traag = [], []
    for bron in bronnen:
        naam = str(bron.get("naam", "?"))
        mbps = float(bron.get("mbps", 0))
        bytes_ = float(bron.get("bytes", 0))
        boeking = {"naam": naam, "mbps": mbps, "bytes": bytes_}
        if mbps <= 0:
            raise NetwerkError(f"Bron '{naam}' heeft geen bruikbare doorvoer.")
        (traag if mbps < snel_drempel else snel).append(boeking)

    def _laag(boeken: list[dict]) -> dict:
        seconden = sum(b["bytes"] * 8 / (b["mbps"] * 1_000_000) for b in boeken)
        return {"aantal": len(boeken), "bytes": sum(b["bytes"] for b in boeken),
                "seconden": round(seconden, 1), "bronnen": [b["naam"] for b in boeken]}

    lagen = {"snel": _laag(snel), "traag": _laag(traag)}
    return {
        "snel_drempel_mbps": snel_drempel,
        "lagen": lagen,
        "tekst": (f"Snelle laag: {lagen['snel']['aantal']} bron(nen) in "
                  f"{netwerk.duur_tekst(lagen['snel']['seconden'])}; trage laag: "
                  f"{lagen['traag']['aantal']} bron(nen) in "
                  f"{netwerk.duur_tekst(lagen['traag']['seconden'])}."),
    }


# --------------------------------------------------------------------------
# 69: verbindingskwaliteit loggen
# --------------------------------------------------------------------------

def verbindingskwaliteit(metingen: list[dict]) -> dict:
    """69 — Packetverlies en vertraging tijdens de ingest bijhouden en beoordelen.

    ``metingen`` zijn regels met ``vertraging_ms`` en optioneel ``verloren`` (waar
    als dat pakket wegviel). De functie rekent het verliespercentage, de
    gemiddelde en hoogste vertraging en de jitter (het gemiddelde verschil tussen
    opeenvolgende metingen) uit, en geeft een oordeel.
    """
    if not metingen:
        return {"aantal": 0, "tekst": "Geen metingen om te beoordelen."}
    vertragingen, verloren = [], 0
    for meting in metingen:
        if meting.get("verloren"):
            verloren += 1
            continue
        waarde = meting.get("vertraging_ms")
        if isinstance(waarde, (int, float)):
            vertragingen.append(float(waarde))
    totaal = len(metingen)
    verlies_pct = round(100.0 * verloren / totaal, 1)
    gemiddelde = round(sum(vertragingen) / len(vertragingen), 1) if vertragingen else None
    hoogste = max(vertragingen) if vertragingen else None
    jitter = None
    if len(vertragingen) >= 2:
        verschillen = [abs(vertragingen[i] - vertragingen[i - 1])
                       for i in range(1, len(vertragingen))]
        jitter = round(sum(verschillen) / len(verschillen), 1)
    problemen = []
    if verlies_pct >= 5.0:
        problemen.append("packetverlies boven de vijf procent")
    if gemiddelde is not None and gemiddelde >= 50.0:
        problemen.append("hoge vertraging")
    if jitter is not None and jitter >= 20.0:
        problemen.append("hoge jitter")
    return {
        "aantal": totaal,
        "verloren": verloren,
        "verlies_pct": verlies_pct,
        "gemiddelde_ms": gemiddelde,
        "hoogste_ms": hoogste,
        "jitter_ms": jitter,
        "problemen": problemen,
        "oordeel": "let op" if problemen else "in orde",
        "tekst": (f"{totaal} meting(en): {verlies_pct}% verlies, gemiddeld "
                  f"{gemiddelde if gemiddelde is not None else '?'} ms"
                  + (f", jitter {jitter} ms" if jitter is not None else "")
                  + (" — " + ", ".join(problemen) if problemen else " — in orde.")),
    }


# --------------------------------------------------------------------------
# Hulpmiddel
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
# De opties en de tabel
# --------------------------------------------------------------------------

#: De zestien opties van groep D, in nummervolgorde: nummer, titel en de functie
#: die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (54, "Netwerkcontrole vooraf", "netwerkcontrole"),
    (55, "SMB, NFS en SFTP", "protocol_bestemming"),
    (56, "Netwerkdoorvoer meten", "doorvoer_meten"),
    (57, "Verbindingsherstel", "herstelplan"),
    (58, "Meerdere netwerkpaden", "kies_route"),
    (59, "Bandbreedteverdeling", "bandbreedteverdeling"),
    (60, "VPN-koppeling", "vpn_koppeling"),
    (61, "Netwerklogboek", "netwerksamenvatting"),
    (62, "Wifi afraden", "wifi_afraden"),
    (63, "Tweede locatie als doel", "tweede_locatie"),
    (64, "Wake-on-LAN", "wol_pakket"),
    (65, "Netwerkschijf-status", "netwerkschijf_status"),
    (66, "Prioriteit op de server", "serverprioriteit"),
    (67, "Naar meerdere bestemmingen tegelijk", "meerdere_bestemmingen"),
    (68, "Trage netwerklaag", "trage_netwerklaag"),
    (69, "Verbindingskwaliteit loggen", "verbindingskwaliteit"),
)


def tabel() -> list[dict]:
    """De zestien opties op een rij, met nummer, titel en functie."""
    return [{"nummer": nummer, "titel": titel, "functie": functie}
            for nummer, titel, functie in OPTIES]


def beschrijf() -> str:
    """Een leesbare tabel met de zestien opties van groep D."""
    regels = ["Netwerk en verbindingen (250-boek 54-69)", "",
              f"{'nr':>3}  {'onderwerp':<38} functie", "-" * 72]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>3}  {titel:<38} {functie}()")
    return "\n".join(regels)
