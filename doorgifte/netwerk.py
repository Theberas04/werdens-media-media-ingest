"""Netwerk en verbindingen (500-boek 141-160).

Twintig regels: negen doorvoersoorten (bekabeld, draadloos en bus) en elf protocollen waarmee je
bij een andere machine of een opslagsysteem komt. Per regel staat wat de nominale doorvoer is, wat
je er in de praktijk van overhoudt, of het versleuteld is en waar het mis kan gaan.

De tweede helft van dit bestand is de echte toepassing, en dat is meer dan een tabel:

* ``toets_netwerk()`` leest de netwerkkaarten van de machine waarop je dit draait en noemt per kaart
  de verbindingssnelheid en de toestand (Linux uit ``/sys/class/net``, Windows met
  ``Get-NetAdapter``); wat niet te lezen viel heet hier 'niet te controleren' en niet 'in orde';
* ``verwachte_tijd()`` rekent uit hoe lang een volume over een verbinding doet — met de
  *praktijk*doorvoer en niet met de folderwaarde, en met de productiefactor van het protocol;
* ``controleer_pad()`` schrijft een proefbestand naar de bestemming en meet wat er werkelijk
  langskomt. Dat is precies waar het misgaat: een gedeelde map die op 1 GbE hangt terwijl iedereen
  denkt dat er 10 GbE ligt.

De drempel is dezelfde als bij de kaartlezer (naslag.py): onder 35% van de nominale doorvoer heet
het 'let op' en niet 'in orde'. Zo is 'traag' een getal en geen gevoel.

Wat deze module **niet** doet: een verbinding opzetten. Een share, een VPN of een bucket aanmaken
blijft mensenwerk; hier staat alleen wat die verbinding kan en of hij doet wat hij belooft.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

# Soorten regels. Een doorvoersoort heeft een eigen snelheid; een protocol heeft die niet en
# leent de doorvoer van de verbinding eronder (vandaar de productiefactor).
BEKABELD = "bekabeld"
DRAADLOOS = "draadloos"
BUS = "bus"
PROTOCOL = "protocol"

SOORTEN = (BEKABELD, DRAADLOOS, BUS, PROTOCOL)

SOORT_LABELS = {
    BEKABELD: "bekabeld netwerk",
    DRAADLOOS: "draadloos netwerk",
    BUS: "bus of kabel naar buiten",
    PROTOCOL: "protocol (over een verbinding heen)",
}

# Onder dit deel van de nominale doorvoer is er iets mis met de lezer of de verbinding. Dezelfde
# drempel als in naslag.py, zodat 'traag' overal dezelfde betekenis heeft.
TRAAG_DREMPEL = 0.35

# Standaardgrootte van het proefbestand bij een echte meting. Groot genoeg om uit de cache te
# raken, klein genoeg om niet te blijven hangen als de verbinding er niet is.
PROEF_MB = 64


@dataclass(frozen=True)
class Verbinding:
    optie: int
    naam: str
    soort: str
    nominaal_mbps: float | None
    praktijk_mbps: float | None
    productiefactor: float | None
    versleuteld: bool | None
    advies: str
    grens: str
    bron: str

    @property
    def is_protocol(self) -> bool:
        return self.soort == PROTOCOL

    @property
    def versleuteling_tekst(self) -> str:
        if self.versleuteld is True:
            return "versleuteld"
        if self.versleuteld is False:
            return "NIET versleuteld"
        return "versleuteling hangt van de instelling af"


IEEE = "IEEE 802.3 (Ethernet), werkgroep 802.3"
IEEE_BZ = "IEEE 802.3bz (2,5G/5GBASE-T)"
IEEE_AE = "IEEE 802.3ae (10 Gigabit Ethernet)"
IEEE_BY = "IEEE 802.3by (25 Gigabit Ethernet)"
WIFI6 = "Wi-Fi Alliance, Wi-Fi CERTIFIED 6"
WIFI7 = "Wi-Fi Alliance, Wi-Fi CERTIFIED 7"
USB_DOC = "USB Implementers Forum, documentenbibliotheek"
USB4 = "USB Implementers Forum, USB4"
SATA = "SATA-IO, Serial ATA"
SMB = "Microsoft Learn, SMB-bestandsserver"
NFS = "RFC 8881 (NFSv4)"
AFP = "Apple, AFP wordt niet meer ondersteund"
FTP = "RFC 959 (FTP)"
FTPS = "RFC 4217 (FTP met TLS)"
SFTP = "SSH File Transfer Protocol (draft-ietf-secsh-filexfer-02)"
WEBDAV = "RFC 4918 (WebDAV)"
S3 = "Amazon S3 API-referentie (S3-compatibel)"
ISCSI = "RFC 7143 (iSCSI)"
VPN = "RFC 4301 (IPsec)"
TCP = "RFC 5681 (TCP-congestiebeheersing)"


VERBINDINGEN: tuple[Verbinding, ...] = (
    Verbinding(
        141, "1 GbE", BEKABELD, 1000, 940, None, None,
        "Standaard netwerk; ruim genoeg voor losse kaarten en een enkele machine.",
        "Gedeeld met het hele kantoor: drie gelijktijdige kopieën delen dezelfde 940 Mbit/s.",
        IEEE,
    ),
    Verbinding(
        142, "2,5 GbE", BEKABELD, 2500, 2350, None, None,
        "Sneller over bestaande koperkabels (Cat5e); de goedkoopste verdubbeling.",
        "Vraagt een schakelaar en kaarten die 2,5G aankunnen; anders valt de poort terug op 1 GbE.",
        IEEE_BZ,
    ),
    Verbinding(
        143, "10 GbE", BEKABELD, 10000, 9400, None, None,
        "Snelle netwerkopslag zonder wachten; de gebruikelijke keuze op een set.",
        "Vraagt Cat6a of glas; over een lange Cat5e-kabel onderhandelt de poort terug.",
        IEEE_AE,
    ),
    Verbinding(
        144, "25 GbE", BEKABELD, 25000, 23500, None, None,
        "Voor grote volumes en meerdere machines tegelijk.",
        "De opslag achter de schakelaar is bijna altijd de rem, niet het netwerk.",
        IEEE_BY,
    ),
    Verbinding(
        145, "Wifi 6", DRAADLOOS, 9600, 600, None, True,
        "Draadloos voor lichte dagen; geen kabel nodig op de set.",
        "De 9600 Mbit/s is de som van alle stromen; één machine haalt in de praktijk enkele "
        "honderden Mbit/s en de lucht is gedeeld.",
        WIFI6,
    ),
    Verbinding(
        146, "Wifi 7", DRAADLOOS, 46000, 1500, None, True,
        "Nieuwste draadloze standaard; sneller en met minder wachttijd dan Wifi 6.",
        "Alleen te gebruiken met een Wifi 7-router én een Wifi 7-kaart; anders geldt de oudere norm.",
        WIFI7,
    ),
    Verbinding(
        147, "USB 3.2", BUS, 10000, 9000, None, None,
        "Snel genoeg voor losse kaarten en losse schijven.",
        "De praktijk hangt aan de schijf: een langzame SSD haalt de 9000 Mbit/s niet.",
        USB_DOC,
    ),
    Verbinding(
        148, "USB4 en Thunderbolt 4", BUS, 40000, 36000, None, None,
        "Hoogste doorvoer voor externe schijven en snelle kaartlezers.",
        "Vraagt een kabel en een poort die het protocol ondersteunen; een gewone USB-C-kabel "
        "valt terug op USB 3.2-snelheden.",
        USB4,
    ),
    Verbinding(
        149, "eSATA", BUS, 6000, 5500, None, None,
        "Oudere externe schijven met een vaste kabel.",
        "Bijna verdwenen; hedendaagse machines hebben de poort niet meer.",
        SATA,
    ),
    Verbinding(
        150, "SMB", PROTOCOL, None, None, 0.90, True,
        "Standaard bestandsdeling naar Windows en macOS, en de gebruikelijke keuze op een set.",
        "Onderhandelt zelf de versie; SMB1 hoort uit te staan, dat is de onveilige versie.",
        SMB,
    ),
    Verbinding(
        151, "NFS", PROTOCOL, None, None, 0.90, None,
        "Deling voor Linux en opslagsystemen; snel en zonder omwegen.",
        "Zonder Kerberos is NFS niet versleuteld en vertrouwt het op het netwerk zelf.",
        NFS,
    ),
    Verbinding(
        152, "AFP", PROTOCOL, None, None, 0.85, False,
        "Alleen nog voor oudere Apple-omgevingen die niet naar SMB kunnen.",
        "Apple heeft AFP laten vallen; nieuwe macOS-versies ondersteunen het niet meer. "
        "Migreer naar SMB.",
        AFP,
    ),
    Verbinding(
        153, "FTP", PROTOCOL, None, None, 0.95, False,
        "Eenvoudig en snel, maar alleen binnen een vertrouwd netwerk.",
        "Wachtwoord en bestand gaan onversleuteld over de lijn. Gebruik FTPS of SFTP.",
        FTP,
    ),
    Verbinding(
        154, "FTPS", PROTOCOL, None, None, 0.90, True,
        "FTP met versleuteling; bruikbaar naar buiten toe.",
        "Er zijn twee varianten (expliciet en impliciet); vraag de andere partij welke.",
        FTPS,
    ),
    Verbinding(
        155, "SFTP", PROTOCOL, None, None, 0.65, True,
        "Overdracht via SSH; de gebruikelijke keuze naar een externe partij.",
        "De versleuteling kost doorvoer: reken op ongeveer twee derde van de kabel.",
        SFTP,
    ),
    Verbinding(
        156, "WebDAV", PROTOCOL, None, None, 0.50, True,
        "Deling via het web; handig als er alleen een webadres is.",
        "Veel kleine verzoeken maken het traag bij grote aantallen bestanden.",
        WEBDAV,
    ),
    Verbinding(
        157, "S3-API", PROTOCOL, None, None, 0.80, True,
        "Opslag als dienst met een eigen sleutel (zie cloud.py voor de uploader).",
        "De sleutel hoort uit de omgeving te komen (WERDENS_MEDIA_CLOUD_SLEUTEL), nooit uit de "
        "opdrachtregel.",
        S3,
    ),
    Verbinding(
        158, "iSCSI", PROTOCOL, None, None, 0.90, None,
        "Opslag als blokapparaat op afstand; de schijf lijkt lokaal.",
        "Versleuteling (IPsec) staat niet standaard aan en het bestandssysteem is niet gedeeld: "
        "één machine tegelijk.",
        ISCSI,
    ),
    Verbinding(
        159, "VPN", PROTOCOL, None, None, 0.60, True,
        "Veilige verbinding naar een andere locatie.",
        "De versleuteling én de omweg kosten doorvoer; reken op ongeveer de helft tot twee derde.",
        VPN,
    ),
    Verbinding(
        160, "Directe kabel tussen twee machines", PROTOCOL, None, None, 0.95, None,
        "Twee machines aan elkaar zonder schakelaar ertussen; de snelste weg bij een grote "
        "overname op locatie.",
        "Vraagt een kruiskabel of een poort met automatische omschakeling, en een vast adres aan "
        "beide kanten.",
        IEEE,
    ),
)

# De gezinsdelen per protocol: wat je met de verbinding eronder moet vermenigvuldigen. Staat hier
# apart zodat de waarde één keer genoemd wordt en niet in een tabelregel verstopt zit.
ALIASSEN = {
    "1gbe": "1 GbE", "1000base-t": "1 GbE", "gigabit": "1 GbE",
    "2,5gbe": "2,5 GbE", "2.5gbe": "2,5 GbE", "2.5g": "2,5 GbE",
    "10gbe": "10 GbE", "10g": "10 GbE", "10gb": "10 GbE",
    "25gbe": "25 GbE", "25g": "25 GbE",
    "wifi6": "Wifi 6", "wifi 6": "Wifi 6", "802.11ax": "Wifi 6",
    "wifi7": "Wifi 7", "wifi 7": "Wifi 7", "802.11be": "Wifi 7",
    "usb3": "USB 3.2", "usb 3.2": "USB 3.2", "usb3.2": "USB 3.2",
    "usb4": "USB4 en Thunderbolt 4", "thunderbolt": "USB4 en Thunderbolt 4",
    "thunderbolt4": "USB4 en Thunderbolt 4", "tb4": "USB4 en Thunderbolt 4",
    "esata": "eSATA",
    "smb": "SMB", "smb2": "SMB", "smb3": "SMB", "cifs": "SMB",
    "nfs": "NFS", "nfs4": "NFS",
    "afp": "AFP",
    "ftp": "FTP", "ftps": "FTPS", "sftp": "SFTP", "webdav": "WebDAV",
    "s3": "S3-API", "iscsi": "iSCSI", "vpn": "VPN", "ipsec": "VPN",
    "direct": "Directe kabel tussen twee machines", "kruiskabel": "Directe kabel tussen twee machines",
}

NAAM_INDEX = {v.naam.casefold(): v for v in VERBINDINGEN}
NUMMER_INDEX = {v.optie: v for v in VERBINDINGEN}


def _raak_aan(naam: str, kandidaten: list[str]) -> str:
    """Geef de dichtstbijzijnde naam terug, met een grens op hoe ver je mag zoeken."""
    import difflib

    treffer = difflib.get_close_matches(naam.casefold(), kandidaten, n=1, cutoff=0.6)
    return treffer[0] if treffer else ""


def verbinding(naam: str | int) -> Verbinding:
    """Zoek een regel op naam (ook een alias) of op optienummer."""
    if isinstance(naam, int) or (isinstance(naam, str) and naam.strip().isdigit()):
        nummer = int(naam)
        if nummer in NUMMER_INDEX:
            return NUMMER_INDEX[nummer]
        raise KeyError(f"Geen verbinding met nummer {nummer} (141-160).")
    sleutel = str(naam).strip()
    if sleutel.casefold() in NAAM_INDEX:
        return NAAM_INDEX[sleutel.casefold()]
    alias = ALIASSEN.get(sleutel.casefold())
    if alias:
        return NAAM_INDEX[alias.casefold()]
    voorstel = _raak_aan(sleutel, list(NAAM_INDEX) + list(ALIASSEN))
    raad = ""
    if voorstel:
        echte_naam = ALIASSEN.get(voorstel) or NAAM_INDEX[voorstel].naam
        raad = f" Bedoelde je: {echte_naam}?"
    raise KeyError(f"Onbekende verbinding: {naam}.{raad}")


def _mbps_tekst(mbps: float | None) -> str:
    if not mbps:
        return "n.v.t."
    if mbps >= 1000:
        return f"{mbps / 1000:g} Gbit/s".replace(".", ",")
    return f"{mbps:g} Mbit/s".replace(".", ",")


def tabel(soort: str = "") -> list[str]:
    """De twintig regels als uitgelijnde tekst; met een soort erbij alleen die regels."""
    filter_soort = ""
    if soort:
        filter_soort = soort.strip().casefold()
        geldig = {s.casefold() for s in SOORTEN} | {lbl.casefold() for lbl in SOORT_LABELS.values()}
        if filter_soort not in geldig:
            raise KeyError(f"Onbekende soort: {soort}. Kies uit: {', '.join(SOORTEN)}.")
    regels = [f"{'#':>4}  {'naam':<32} {'soort':<12} {'nominaal':>11} {'praktijk':>11}  versleuteling"]
    regels.append("-" * 96)
    for v in VERBINDINGEN:
        if filter_soort and v.soort.casefold() != filter_soort and \
                SOORT_LABELS[v.soort].casefold() != filter_soort:
            continue
        regels.append(
            f"{v.optie:>4}  {v.naam:<32.32} {v.soort:<12} {_mbps_tekst(v.nominaal_mbps):>11} "
            f"{_mbps_tekst(v.praktijk_mbps):>11}  {v.versleuteling_tekst}")
    if len(regels) == 2:
        regels.append("(geen regels in deze soort)")
    return regels


def uitleg(naam: str | int) -> list[str]:
    """Alles wat er van één verbinding te weten is, met de bron erbij."""
    v = verbinding(naam)
    regels = [
        f"{v.naam} (optie {v.optie}, {SOORT_LABELS[v.soort]})",
        f"  Nominaal:        {_mbps_tekst(v.nominaal_mbps)}",
        f"  In de praktijk:  {_mbps_tekst(v.praktijk_mbps)}",
        f"  Versleuteling:   {v.versleuteling_tekst}",
        f"  Advies:          {v.advies}",
        f"  Let op:          {v.grens}",
        f"  Bron:            {v.bron}",
    ]
    if v.productiefactor:
        regels.insert(4, f"  Productiefactor: {v.productiefactor:.2f} van de verbinding eronder "
                         f"({v.productiefactor * 100:.0f}%)")
    return regels


def verwachte_tijd(naam: str | int, omvang_bytes: float, link: str | int | None = None,
                   *, marge: float = 0.85) -> dict:
    """Hoe lang een volume doet over een verbinding.

    Voor een doorvoersoort (10 GbE, USB4) is de doorvoer de praktijkwaarde van die regel. Voor een
    protocol (SMB, SFTP, VPN) is er een verbinding onder nodig: geef die met ``link`` mee. De
    uitkomst is een schatting — ``marge`` drukt uit dat je nooit de volle doorvoer haalt
    (bestandssysteem, antivirus, veel kleine bestanden).
    """
    v = verbinding(naam)
    if v.is_protocol:
        if link is None:
            raise ValueError(f"{v.naam} is een protocol; geef met 'link' de verbinding eronder mee "
                             f"(bijvoorbeeld link='10 GbE').")
        onder = verbinding(link)
        if onder.is_protocol:
            raise ValueError(f"{onder.naam} is zelf ook een protocol; er moet een echte "
                             f"verbinding onder zitten.")
        basis = float(onder.praktijk_mbps or 0)
        doorvoer = basis * float(v.productiefactor or 1.0) * marge
        gebruikte_link = onder.naam
    else:
        basis = float(v.praktijk_mbps or 0)
        doorvoer = basis * marge
        gebruikte_link = ""
    if doorvoer <= 0:
        raise ValueError(f"Van {v.naam} is geen doorvoer bekend om mee te rekenen.")
    seconden = (float(omvang_bytes) * 8) / (doorvoer * 1_000_000)
    return {
        "verbinding": v.naam,
        "link": gebruikte_link,
        "omvang_bytes": float(omvang_bytes),
        "doorvoer_mbps": round(doorvoer, 1),
        "seconden": round(seconden, 1),
        "tekst": duur_tekst(seconden),
        "marge": marge,
        "let_op": ("Schatting: nooit de volle doorvoer door bestandssysteem, antivirus en veel "
                   "kleine bestanden."),
    }


def duur_tekst(seconden: float) -> str:
    """Een duur in gewone woorden: 45 seconden, 12 minuten, 3 uur 5 minuten."""
    seconden = max(0.0, float(seconden))
    if seconden < 90:
        return f"{seconden:.0f} seconden"
    minuten = seconden / 60
    if minuten < 90:
        return f"{minuten:.0f} minuten"
    uren = int(minuten // 60)
    rest = int(round(minuten - uren * 60))
    if rest == 60:
        uren, rest = uren + 1, 0
    return f"{uren} uur {rest} minuten" if rest else f"{uren} uur"


def adviezen(naam: str | int) -> list[str]:
    """Waarschuwingen die er echt toe doen, in gewone taal."""
    v = verbinding(naam)
    uit = []
    if v.versleuteld is False:
        uit.append(f"{v.naam} is niet versleuteld: wachtwoord en inhoud gaan leesbaar over de "
                   f"lijn. Gebruik FTPS of SFTP, of zet er een VPN onder.")
    if v.soort == DRAADLOOS:
        uit.append("Draadloos is gedeeld en onvoorspelbaar; zet een grote overname aan een kabel.")
    if v.soort == PROTOCOL:
        uit.append("Een protocol erft de snelheid van de verbinding eronder; reken met "
                   "verwachte_tijd(..., link=...) en niet met de kabel alleen.")
    return uit


# --------------------------------------------------------------------------------------------
# De echte toepassing: meten op deze machine
# --------------------------------------------------------------------------------------------

def _kaarten_linux() -> list[dict]:
    kaarten = []
    basis = Path("/sys/class/net")
    if not basis.is_dir():
        return kaarten
    for map_ in sorted(basis.iterdir()):
        if map_.name == "lo" or not map_.is_dir():
            continue
        kaart = {"naam": map_.name, "toestand": "", "snelheid_mbps": None, "mtu": None}
        try:
            kaart["toestand"] = (map_ / "operstate").read_text(encoding="utf-8").strip()
        except OSError:
            pass
        try:
            kaart["mtu"] = int((map_ / "mtu").read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            pass
        try:
            ruw = (map_ / "speed").read_text(encoding="utf-8").strip()
            snelheid = float(ruw)
            # Een onbekende of niet-verbonden poort meldt -1; dat is geen snelheid.
            kaart["snelheid_mbps"] = snelheid if snelheid > 0 else None
        except (OSError, ValueError):
            pass
        kaarten.append(kaart)
    return kaarten


def _kaarten_windows() -> list[dict]:
    """Lees de netwerkkaarten met Get-NetAdapter. Lukt dat niet, dan een lege lijst."""
    if os.name != "nt":
        return []
    opdracht = [
        "powershell", "-NoProfile", "-NonInteractive", "-Command",
        "Get-NetAdapter | Select-Object Name,Status,LinkSpeed | ConvertTo-Json -Compress",
    ]
    try:
        uitvoer = subprocess.run(opdracht, capture_output=True, text=True, timeout=20,
                                 check=False)
    except (OSError, subprocess.SubprocessError):
        return []
    if uitvoer.returncode != 0 or not uitvoer.stdout.strip():
        return []
    import json

    try:
        gegevens = json.loads(uitvoer.stdout)
    except json.JSONDecodeError:
        return []
    if isinstance(gegevens, dict):
        gegevens = [gegevens]
    kaarten = []
    for rij in gegevens if isinstance(gegevens, list) else []:
        snelheid = str(rij.get("LinkSpeed") or "")
        kaarten.append({
            "naam": str(rij.get("Name") or ""),
            "toestand": str(rij.get("Status") or "").lower(),
            "snelheid_mbps": _snelheid_uit_tekst(snelheid),
            "mtu": None,
        })
    return kaarten


def _snelheid_uit_tekst(tekst: str) -> float | None:
    """'10 Gbps' of '2.5 Gbps' naar Mbit/s."""
    tekst = tekst.strip().lower().replace(",", ".")
    if not tekst:
        return None
    deel, _, eenheid = tekst.partition(" ")
    try:
        waarde = float(deel)
    except ValueError:
        return None
    if "gb" in eenheid:
        return waarde * 1000
    if "mb" in eenheid:
        return waarde
    if "kb" in eenheid:
        return waarde / 1000
    return None


def lees_kaarten() -> list[dict]:
    """De netwerkkaarten van deze machine, of een lege lijst als dat niet kan."""
    if sys.platform.startswith("linux"):
        return _kaarten_linux()
    if os.name == "nt":
        return _kaarten_windows()
    return []


def toets_netwerk() -> dict:
    """Kijk wat deze machine werkelijk aan netwerk heeft.

    Geeft per kaart de verbindingssnelheid en de toestand, plus de naam van de machine en het
    adres waarmee hij bij de buitenwereld komt. Wat niet te lezen viel is 'niet te controleren'
    en niet stil 'in orde'.
    """
    controles: list[dict] = []
    kaarten = lees_kaarten()
    if kaarten:
        for kaart in kaarten:
            if kaart["snelheid_mbps"]:
                controles.append({
                    "naam": f"Netwerkkaart {kaart['naam']}",
                    "uitkomst": "in orde",
                    "detail": f"{_mbps_tekst(kaart['snelheid_mbps'])}, toestand "
                              f"{kaart['toestand'] or 'onbekend'}",
                })
            else:
                controles.append({
                    "naam": f"Netwerkkaart {kaart['naam']}",
                    "uitkomst": "niet te controleren",
                    "detail": f"geen verbindingssnelheid te lezen (toestand "
                              f"{kaart['toestand'] or 'onbekend'})",
                })
    else:
        controles.append({
            "naam": "Netwerkkaarten",
            "uitkomst": "niet te controleren",
            "detail": ("geen netwerkkaarten te lezen op dit systeem; op een niet-ondersteund "
                       "platform wordt er niets gemeten in plaats van iets geraden"),
        })

    hostnaam = ""
    try:
        hostnaam = socket.gethostname()
    except OSError:
        hostnaam = ""
    adres = ""
    try:
        adres = socket.gethostbyname(hostnaam) if hostnaam else ""
    except OSError:
        adres = ""
    controles.append({
        "naam": "Naam en adres van deze machine",
        "uitkomst": "in orde" if (hostnaam and adres) else "niet te controleren",
        "detail": f"{hostnaam or '?'} → {adres or 'geen adres gevonden'}",
    })

    return {
        "kaarten": kaarten,
        "hostnaam": hostnaam,
        "adres": adres,
        "controles": controles,
        "let_op": ("Deze controle kijkt naar de machine waarop hij draait; een verbinding naar "
                   "een andere locatie moet je met --netwerk controle --netwerk-pad meten."),
    }


def toets_tekst(uitslag: dict) -> list[str]:
    regels = ["Netwerk op deze machine:"]
    for c in uitslag["controles"]:
        regels.append(f"  [{c['uitkomst']:>18}] {c['naam']}: {c['detail']}")
    regels.append(f"  {uitslag['let_op']}")
    return regels


def controleer_pad(pad, naam: str | int | None = None, *, proef_mb: int = PROEF_MB,
                   schrijver=None) -> dict:
    """Meet de doorvoer naar een bestemming met een echt proefbestand.

    Schrijft ``proef_mb`` megabyte naar ``pad``, meet hoe lang dat duurt, haalt het bestand weer
    weg en vergelijkt de meting met wat je van de verbinding mocht verwachten. Is er geen
    verbinding opgegeven, dan blijft het bij de meting zonder oordeel — liegen over een oordeel is
    erger dan geen oordeel.
    """
    uitslag: dict = {
        "pad": str(pad),
        "bestaat": False,
        "meetbaar": False,
        "proef_mb": int(proef_mb),
        "gemeten_mbps": None,
        "seconden": None,
        "verwacht_mbps": None,
        "oordeel": "niet gemeten",
        "waarschuwingen": [],
    }
    doel = Path(pad)
    try:
        uitslag["bestaat"] = doel.is_dir()
    except OSError as fout:
        uitslag["waarschuwingen"].append(f"Pad is niet te bekijken: {fout}")
        return uitslag
    if not uitslag["bestaat"]:
        uitslag["waarschuwingen"].append(
            f"{doel} is geen bestaande map. Controleer of de share of schijf gekoppeld is.")
        return uitslag

    blok = b"\0" * (1024 * 1024)
    schrijver = schrijver or _schrijf_proef
    begin = time.perf_counter()
    try:
        schrijver(doel, blok, int(proef_mb))
    except OSError as fout:
        uitslag["waarschuwingen"].append(f"Niet te schrijven naar {doel}: {fout}")
        return uitslag
    seconden = max(0.001, time.perf_counter() - begin)
    uitslag["meetbaar"] = True
    uitslag["seconden"] = round(seconden, 2)
    uitslag["gemeten_mbps"] = round((int(proef_mb) * 8) / seconden, 1)

    if naam is not None:
        v = verbinding(naam)
        verwacht = v.praktijk_mbps
        if verwacht is None:
            # Een protocol zonder opgegeven link: vergelijk met de eigen productiefactor niet
            # mogelijk, dus alleen de meting melden.
            uitslag["waarschuwingen"].append(
                f"Voor {v.naam} is de doorvoer niet los te meten; geef de verbinding eronder mee "
                f"om te kunnen vergelijken.")
        else:
            uitslag["verwacht_mbps"] = float(verwacht)
            deel = uitslag["gemeten_mbps"] / float(verwacht)
            uitslag["deel_van_verwacht"] = round(deel, 2)
            if deel < TRAAG_DREMPEL:
                uitslag["oordeel"] = "let op"
                uitslag["waarschuwingen"].append(
                    f"Gemeten {_mbps_tekst(uitslag['gemeten_mbps'])} tegen "
                    f"{_mbps_tekst(verwacht)} verwacht voor {v.naam} ({deel * 100:.0f}%). Dit is "
                    f"minder dan een derde: kijk of de poort terugviel, of er iets anders over "
                    f"dezelfde lijn loopt, of een antivirusprogramma de schrijfactie vertraagt.")
            else:
                uitslag["oordeel"] = "in orde"
    else:
        uitslag["oordeel"] = "gemeten"
    return uitslag


def _schrijf_proef(doel: Path, blok: bytes, aantal_mb: int) -> None:
    """Schrijf het proefbestand in de opgegeven map en ruim het meteen weer op."""
    naam = f".werdens_proef_{os.getpid()}.tmp"
    bestand = doel / naam
    try:
        with open(bestand, "wb") as uit:
            for _ in range(aantal_mb):
                uit.write(blok)
            uit.flush()
            os.fsync(uit.fileno())
        # Teruglezen dwingt de echte overdracht af in plaats van een cache-hit.
        with open(bestand, "rb") as in_:
            while in_.read(1024 * 1024):
                pass
    finally:
        try:
            bestand.unlink()
        except OSError:
            pass
