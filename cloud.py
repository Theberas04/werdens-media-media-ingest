"""Cloud- en opslagdiensten als bestemming (500-boek 41–60).

De innamesoftware schrijft naar een map en laat het synchroniseren aan de desktop-app van de
dienst over: dat is de manier waarop OneDrive al werkt en het werkt net zo goed voor Dropbox,
Google Drive, Box, iCloud, Nextcloud en de rest. Deze module weet per dienst:

* **hoe de map heet** en of het een synchronisatiemap is, een netwerkshare of iets met een eigen
  koppelvlak;
* **waar je op moet letten** bij die dienst;
* **of de map echt synchroon loopt** — een map die er als een synchronisatiemap uitziet maar het
  niet is, is de gevaarlijkste bestemming die er is, want dan staat je enige kopie stil.

Voor de diensten die geen map hebben maar een eigen koppelvlak (Amazon S3 en alles wat zich
daaraan houdt: Backblaze B2, Wasabi, MinIO, Google Cloud Storage) zit er een eigen uploader in
die met de sleutel van de klant praat. Die ondertekent verzoeken zelf (AWS Signature versie 4)
en heeft daardoor geen extra pakketten nodig.

Azure Blob zit er ook in, met de eigen ondertekening van Microsoft (Shared Key) in plaats van
AWS Signature versie 4; de sleutel komt uit `WERDENS_MEDIA_AZURE_SLEUTEL`.

Eén dienst blijft er met opzet buiten: **FTP of SFTP** (een eigen protocol met een eigen
bibliotheek). Daarvan zegt de software eerlijk wat er nodig is in plaats van te doen alsof het
werkt.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

# Soorten verbindingen.
SYNC = "sync"
SHARE = "netwerkshare"
S3 = "s3"
API = "api"

TRANSPORT_LABELS = {
    SYNC: "synchronisatiemap",
    SHARE: "netwerkshare",
    S3: "S3-compatibel",
    API: "eigen koppelvlak",
}

# Namen van bestanden die een synchronisatieprogramma zelf achterlaat. Ze zijn een zwak bewijs
# (elk programma doet het anders), maar het is het enige wat van buitenaf te zien is; de module
# zegt er dan ook bij dat het een aanwijzing is en geen bewijs.
SYNC_SPOREN = (".dropbox", ".dropbox.attr", "desktop.ini", ".849c9593", ".sync", ".nextcloudsync",
               ".megasync", ".pcloud", ".c2", ".owncloudsync", ".stfolder", ".sync.ffs_db",
               ".onedrive", "gc_sync", ".gd_sync")


class CloudError(ValueError):
    """Onbekende dienst of een bestemming die niet klopt — met uitleg."""


@dataclass(frozen=True)
class Dienst:
    """Eén cloud- of opslagdienst."""

    naam: str
    optie: int
    transport: str
    mapnaam: str = ""
    omschrijving: str = ""
    advies: tuple[str, ...] = field(default_factory=tuple)
    bron: str = ""

    @property
    def koppelvlak(self) -> str:
        """Hoe de software er komt: ``map``, ``s3`` of ``nog niet``."""
        if self.transport in (SYNC, SHARE):
            return "map"
        if self.transport == S3:
            return "s3"
        return "nog niet"

    @property
    def label(self) -> str:
        return f"{self.naam} ({TRANSPORT_LABELS[self.transport]})"


def _regels(blok: str) -> list[list[str]]:
    uit = []
    for regel in blok.strip().splitlines():
        regel = regel.strip()
        if regel and not regel.startswith("#"):
            uit.append([deel.strip() for deel in regel.split("|")])
    return uit


def _delen(tekst: str) -> tuple[str, ...]:
    return tuple(deel.strip() for deel in tekst.split(";") if deel.strip())


# Naam|optie|transport|mapnaam|omschrijving|advies (met ; gescheiden)|bron
_DIENSTEN = """
# --- eigen mappen die het programma zelf synchroniseert ---
Microsoft OneDrive|41|sync|OneDrive|Werkt met de map die de OneDrive-app synchroniseert; dit is de bestemming die de software al gebruikt.|De map OneDrive staat in de eigen map van de gebruiker; let op de kantoormodus met "Bestanden op aanvraag", want dan staan bestanden nog niet op de schijf.|https://support.microsoft.com/
SharePoint|42|sync|SharePoint|Een documentbibliotheek van een organisatie, via de SharePoint-app als map te koppelen.|Synchroniseer alleen de bibliotheek die je nodig hebt: een hele site synchroniseren op een innamemachine loopt vol.|https://support.microsoft.com/
Microsoft Teams|43|sync|Microsoft Teams|De bestanden van een Teamskanaal, via de Teams- of SharePoint-app als map gekoppeld.|Wat in een kanaal staat, staat in SharePoint: hetzelfde bestand, twee ingangen. Beide synchroniseren verdubbelt het werk.|https://support.microsoft.com/
Google Drive|44|sync|Google Drive|De map van de Drive-desktopapp, inclusief gedeelde mappen.|Gedeelde mappen van iemand anders blijven synchroniseren zolang die persoon de map deelt; zet "streamen" uit voor materiaal dat je op de machine wilt hebben.|https://support.google.com/drive/
Dropbox|45|sync|Dropbox|De Dropbox-map, met de eeuwige versiegeschiedenis als voordeel.|Dropbox is streng op namen met vreemde tekens; de software haalt die er aan de voorkant al uit.|https://help.dropbox.com/
Box|46|sync|Box|Zakelijke opslag bij Box, met rechten per map.|Box is vaak streng beveiligd (watermerk, geen download); controleer of de machine mág schrijven.|https://support.box.com/
iCloud Drive|52|sync|iCloud Drive|De iCloud-map op een Apple-computer.|Op Windows is iCloud Drive traag met grote bestanden; gebruik het voor de kleine oplevering, niet voor een volle kaart.|https://support.apple.com/icloud
Synology C2|53|sync|C2|Opslag bij Synology, te koppelen met Synology Drive op een NAS in het netwerk.|Draait het beste naast een Synology-NAS; de client synchroniseert dan via de NAS en niet rechtstreeks.|https://c2.synology.com/
pCloud|54|sync|pCloud Drive|Europese aanbieder met een eigen schijfletter (pCloud Drive).|pCloud Drive is geen gewone map maar een schijf; schrijven erheen gaat via de client, dus test het één keer met een groot bestand.|https://www.pcloud.com/
MEGA|55|sync|MEGA|Versleutelde opslag; de client ontsleutelt onderweg.|Versleuteling kost rekenkracht: reken op minder doorvoer dan de specificatie van de schijf.|https://mega.io/
Nextcloud|56|sync|Nextcloud|Een eigen cloud op een eigen server, met de Nextcloud-client.|De eigen server is meestal het lek: gebruik een gedeeld account, niet een persoonlijk account.|https://nextcloud.com/
ownCloud|57|sync|ownCloud|De zakelijke variant van een eigen cloud.|Zelfde afweging als Nextcloud: de server en het account zijn de zwakke plek.|https://owncloud.com/
# --- een share in het netwerk ---
NAS via SMB|58|netwerkshare||Een netwerkshare van een NAS of server als bestemming, aangesproken met een pad als \\\\nas\\materiaal.|Schrijven naar een share is zo snel als het netwerk: doe dit naast de eigen schijf, nooit in plaats van de tweede kopie.|https://learn.microsoft.com/windows-server/storage/
# --- eigen koppelvlak: S3 en alles wat daarop lijkt ---
Amazon S3|49|s3||Buckets van Amazon met levenscyclusregels en opslagklassen.|De software ondertekent elk verzoek zelf; gebruik een sleutel met rechten op één bucket, niet de hoofdsleutel.|https://aws.amazon.com/s3/
Backblaze B2|47|s3||Goedkope opslag met een S3-koppelvlak sinds B2 de S3-API aanbiedt.|Voor archief: zet de levensregel in de bucket en gooi niets weg via de software.|https://www.backblaze.com/
Wasabi|48|s3||Opslag zonder kosten voor uitgaand verkeer, met een S3-koppelvlak.|Wasabi heeft een minimale bewaartermijn; materiaal dat je meteen weggooit kost er alsnog geld.|https://wasabi.com/
MinIO|60|s3||Eigen S3-compatibele opslag op locatie, bijvoorbeeld in het eigen rack.|MinIO op locatie is een tweede kopie in hetzelfde gebouw: houd er een kopie buiten het pand bij.|https://min.io/
Google Cloud Storage|51|s3||Buckets van Google met een S3-compatibel koppelvlak.|Voor het S3-koppelvlak van Google is een eigen toegangssleutel nodig (interoperabiliteit); die staat niet standaard aan.|https://cloud.google.com/storage
# --- eigen koppelvlak, maar niet S3 ---
Azure Blob|50|api||Opslag in het Microsoft-ecosysteem met een eigen ondertekening (geen S3).|De software ondertekent elk verzoek zelf volgens Shared Key; de sleutel staat in de omgeving (WERDENS_MEDIA_AZURE_SLEUTEL), niet op de opdrachtregel. Gebruik een sleutel met rechten op één container.|https://learn.microsoft.com/azure/storage/blobs/
Eigen FTP- of SFTP-server|59|api||Een server van de klant, aangesproken met FTP of SFTP.|FTP is onversleuteld: gebruik SFTP. De software heeft hier nog geen eigen verbinding voor; laat de klant een synchronisatiemap of een S3-bucket gebruiken.|https://filezilla-project.org/
"""

DIENSTEN: tuple[Dienst, ...] = tuple(
    Dienst(naam=rij[0], optie=int(rij[1]), transport=rij[2], mapnaam=rij[3], omschrijving=rij[4],
           advies=_delen(rij[5]), bron=rij[6])
    for rij in _regels(_DIENSTEN)
)


def dienst(naam: str) -> Dienst:
    """Zoek een dienst op naam, met een voorstel als de naam net niet klopt."""
    kaal = (naam or "").strip().casefold()
    if not kaal:
        raise CloudError("Geen dienst opgegeven.")
    for regel in DIENSTEN:
        if regel.naam.casefold() == kaal:
            return regel
    voorstellen = [r.naam for r in DIENSTEN if kaal in r.naam.casefold() or r.naam.casefold() in kaal]
    if not voorstellen:
        eerste = kaal[:4]
        voorstellen = [r.naam for r in DIENSTEN if r.naam.casefold().startswith(eerste)]
    tip = f" Bedoelde je: {', '.join(voorstellen[:4])}?" if voorstellen else ""
    raise CloudError(f"Onbekende dienst '{naam}'.{tip} Kies uit: "
                     f"{', '.join(r.naam for r in DIENSTEN[:3])}, …")


def herken_map(pad: str | Path) -> Dienst | None:
    """Welke dienst hoort bij deze map? Kijkt naar de mapnaam, tot vier mappen diep.

    Levert niets op als er niets te herkennen valt: liever geen antwoord dan een verkeerd
    antwoord over de plek waar het materiaal staat.
    """
    p = Path(str(pad)).expanduser()
    for deel in [p, *list(p.parents)[:4]]:
        naam = deel.name.casefold()
        for regel in DIENSTEN:
            if regel.mapnaam and regel.mapnaam.casefold() == naam:
                return regel
    return None


def sync_sporen(pad: str | Path, *, diep: int = 40) -> list[str]:
    """Gevonden sporen van een synchronisatieprogramma, als aanwijzing (geen bewijs)."""
    p = Path(str(pad)).expanduser()
    if not p.is_dir():
        return []
    gevonden = []
    for index, item in enumerate(p.iterdir()):
        if index >= diep:
            break
        if item.name.casefold() in SYNC_SPOREN:
            gevonden.append(item.name)
    return gevonden


def controleer_map(pad: str | Path, *, dienst_naam: str = "") -> dict:
    """Kan er echt naar deze bestemming geschreven worden?

    Controleert of de map bestaat, schrijfbaar is en of er iets op synchronisatie lijkt. Zegt
    nooit "in orde" zonder bewijs: is er geen enkel synchronisatiespoor, dan staat er dat de
    bestemming op een gewone map lijkt en dat de synchronisatie zelf getest moet worden.
    """
    p = Path(str(pad)).expanduser()
    uitslag: dict = {"pad": str(p), "bestaat": p.is_dir(), "schrijfbaar": False,
                     "sporen": [], "dienst": "", "advies": [], "waarschuwingen": []}
    if dienst_naam:
        soort = dienst(dienst_naam)
        uitslag["dienst"] = soort.naam
        uitslag["transport"] = TRANSPORT_LABELS[soort.transport]
        uitslag["koppelvlak"] = soort.koppelvlak
        uitslag["advies"] = list(soort.advies) + [f"Bron: {soort.bron}"]
    if not uitslag["bestaat"]:
        uitslag["waarschuwingen"].append(
            f"De map {p} bestaat niet (of is niet bereikbaar). Controleer of de dienst loopt en "
            "of het juiste stationsletter of pad is gebruikt.")
        return uitslag
    sporen = sync_sporen(p)
    uitslag["sporen"] = sporen
    if not dienst_naam:
        herkend = herken_map(p)
        uitslag["dienst"] = herkend.naam if herkend else ""
    # Schrijven testen met een echt bestandje; een map kan leesbaar zijn en toch dicht zitten.
    proef = p / ".werdens-schrijftest"
    try:
        proef.write_text("test", encoding="utf-8")
        proef.unlink()
        uitslag["schrijfbaar"] = True
    except OSError as fout:
        uitslag["waarschuwingen"].append(f"Er kan niet naar deze map geschreven worden: {fout}")
    sporen = sync_sporen(p, diep=200)
    uitslag["sporen"] = sporen
    if not sporen:
        uitslag["waarschuwingen"].append(
            "Deze map ziet eruit als een gewone map: er is geen spoor van een "
            "synchronisatieprogramma gevonden. Test de synchronisatie met één bestand voordat je "
            "erop vertrouwt — een map die niet meer loopt is geen kopie.")
    if uitslag["dienst"] and not uitslag["sporen"]:
        uitslag["waarschuwingen"].append(
            f"De map heet als {uitslag['dienst']}, maar er is geen synchronisatiespoor te zien; "
            "controleer of de client van die dienst echt aan staat.")
    return uitslag


def tabel() -> list[str]:
    """Alle diensten met hun verbinding en waar je op moet letten."""
    regels = [f"{'DIENST':<24}{'VERBINDING':<20}{'MAP':<20}EERSTE PUNT"]
    for regel in DIENSTEN:
        eerste = regel.advies[0] if regel.advies else regel.omschrijving
        regels.append(f"{regel.naam[:23]:<24}{TRANSPORT_LABELS[regel.transport]:<20}"
                      f"{(regel.mapnaam or '—')[:19]:<20}{eerste[:64]}")
    return regels


# --------------------------------------------------------------------------------------
# S3-compatibel: zelf ondertekenen met AWS Signature versie 4 (geen extra pakketten nodig)
# --------------------------------------------------------------------------------------

def _ondertekeningssleutel(geheim: str, datum: str, regio: str, dienst: str) -> bytes:
    sleutel = f"AWS4{geheim}".encode()
    for deel in (datum, regio, dienst, "aws4_request"):
        sleutel = hmac.new(sleutel, deel.encode(), hashlib.sha256).digest()
    return sleutel


class S3Bestemming:
    """Een S3-compatibele bucket: Backblaze B2, Wasabi, Amazon S3, MinIO, Google Storage.

    Ondertekent elk verzoek zelf volgens AWS Signature versie 4, met alleen de standaard-
    bibliotheek. Werkt met padstijl (``eindpunt/emmer/sleutel``), wat de meeste
    S3-compatibele diensten accepteren en wat met één bucket in een eigen netwerk het
    eenvoudigst is.
    """

    def __init__(self, eindpunt: str, emmer: str, sleutel_id: str, geheim: str, *,
                 regio: str = "us-east-1", voorvoegsel: str = "", timeout: float = 60.0):
        if not eindpunt.startswith(("http://", "https://")):
            raise CloudError("Het eindpunt van een S3-bestemming begint met http:// of https://")
        if not emmer or not sleutel_id or not geheim:
            raise CloudError("Een S3-bestemming vraagt een emmer, een sleutel-id en een geheim.")
        self.eindpunt = eindpunt.rstrip("/")
        self.emmer = emmer.strip("/")
        self.sleutel_id = sleutel_id
        self.geheim = geheim
        self.regio = regio
        self.voorvoegsel = voorvoegsel.strip("/")
        self.timeout = timeout

    # ---- ondertekening ----
    def _headers(self, methode: str, pad: str, data: bytes, *, inhoudstype: str = "") -> dict:
        nu = datetime.now(timezone.utc)
        amz_datum = nu.strftime("%Y%m%dT%H%M%SZ")
        kort = nu.strftime("%Y%m%d")
        host = urllib.parse.urlsplit(self.eindpunt).netloc
        payload_hash = hashlib.sha256(data).hexdigest()
        canonical_uri = "/" + "/".join(urllib.parse.quote(deel, safe="")
                                       for deel in pad.split("/") if deel != "")
        hoofden = {"host": host, "x-amz-content-sha256": payload_hash, "x-amz-date": amz_datum}
        if inhoudstype:
            hoofden["content-type"] = inhoudstype
        gesorteerd = ";".join(sorted(hoofden))
        canonical_headers = "".join(f"{sleutel}:{hoofden[sleutel]}\n" for sleutel in sorted(hoofden))
        canonical_request = "\n".join([methode, canonical_uri, "", canonical_headers,
                                       gesorteerd, payload_hash])
        scope = f"{kort}/{self.regio}/s3/aws4_request"
        te_ondertekenen = "\n".join([
            "AWS4-HMAC-SHA256", amz_datum, scope,
            hashlib.sha256(canonical_request.encode()).hexdigest()])
        sleutel = _ondertekeningssleutel(self.geheim, kort, self.regio, "s3")
        handtekening = hmac.new(sleutel, te_ondertekenen.encode(), hashlib.sha256).hexdigest()
        uit = dict(hoofden)
        uit["Authorization"] = (f"AWS4-HMAC-SHA256 Credential={self.sleutel_id}/{scope}, "
                                f"SignedHeaders={gesorteerd}, Signature={handtekening}")
        return uit

    def _pad(self, sleutel: str) -> str:
        """Het pad in de bucket, percent-gecodeerd. Spaties en trefwoorden mogen erin zitten."""
        delen = [deel for deel in (self.emmer, self.voorvoegsel, sleutel) if deel]
        pad = "/" + "/".join(urllib.parse.quote(deel, safe="")
                             for stuk in delen for deel in stuk.split("/") if deel)
        return pad if pad != "/" else "/"

    def _url(self, sleutel: str) -> str:
        return self.eindpunt + self._pad(sleutel)

    def zet(self, sleutel: str, inhoud: bytes, *, inhoudstype: str = "application/octet-stream") -> dict:
        """Zet één object in de bucket."""
        pad = self._pad(sleutel)
        request = urllib.request.Request(
            self.eindpunt + pad, data=inhoud, method="PUT",
            headers=self._headers("PUT", pad, inhoud, inhoudstype=inhoudstype))
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as antwoord:
                return {"status": antwoord.status, "sleutel": sleutel,
                        "url": self.eindpunt + pad,
                        "etag": antwoord.headers.get("ETag", "").strip('"')}
        except urllib.error.HTTPError as fout:
            detail = fout.read()[:400].decode("utf-8", "replace")
            raise CloudError(f"De opslag weigerde het bestand ({fout.code}): {detail}") from fout
        except urllib.error.URLError as fout:
            raise CloudError(f"Geen verbinding met {self.eindpunt}: {fout.reason}") from fout

    def zet_bestand(self, pad: str | Path, sleutel: str = "") -> dict:
        """Een bestand van de schijf naar de bucket."""
        bron = Path(pad)
        if not bron.is_file():
            raise CloudError(f"Geen bestand om te versturen: {bron}")
        doel = sleutel or bron.name
        return self.zet(doel, bron.read_bytes())

    def haal_op(self, sleutel: str) -> bytes:
        """Een object ophalen (om terug te lezen wat er staat)."""
        pad = self._pad(sleutel)
        request = urllib.request.Request(self.eindpunt + pad,
                                        headers=self._headers("GET", pad, b""))
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as antwoord:
                return antwoord.read()
        except urllib.error.HTTPError as fout:
            raise CloudError(f"Ophalen mislukt ({fout.code}): {sleutel}") from fout
        except urllib.error.URLError as fout:
            raise CloudError(f"Geen verbinding met {self.eindpunt}: {fout.reason}") from fout

    def test_verbinding(self) -> dict:
        """Eén klein object heen en terug: bewijst schrijven en lezen, niet alleen bereikbaarheid."""
        naam = ".werdens-test"
        inhoud = f"Werdens Media test {datetime.now(timezone.utc).isoformat()}".encode()
        gezet = self.zet(naam, inhoud, inhoudstype="text/plain")
        terug = self.haal_op(naam)
        return {"geschreven": gezet["status"] == 200, "etag": gezet.get("etag", ""),
                "teruggelezen": terug == inhoud, "sleutel": naam}


def als_json(lijst) -> str:
    return json.dumps(lijst, ensure_ascii=False, indent=2)


class AzureBestemming:
    """Een Azure Blob-container, met de eigen ondertekening van Microsoft (Shared Key).

    Azure rekent met een eigen tekenreeks: twaalf vaste regels, daaronder de `x-ms-`-hoofden op
    naam gesorteerd, en daaronder de canonieke bron ``/account/container/blob``. De sleutel is
    base64 en gaat er dus eerst door `base64.b64decode`; de handtekening is base64 van de
    HMAC-SHA256 daarvan.

    Let op het verschil met S3 bij het pad: in de *URL* staat het pad percent-gecodeerd, in de
    *tekenreeks* staat het ontsleuteld. Twee keer hetzelfde pad dus, met een eigen functie per doel;
    één functie voor beide is precies de fout die je pas bij een echte upload ziet.
    """

    api_versie = "2021-08-06"

    def __init__(self, account: str, container: str, sleutel: str, *,
                 eindpunt: str = "", voorvoegsel: str = "", timeout: float = 60.0):
        if not account or not container or not sleutel:
            raise CloudError("Een Azure-bestemming vraagt een account, een container en een sleutel.")
        self.account = account.strip()
        self.container = container.strip("/")
        self.sleutel = sleutel.strip()
        self.eindpunt = (eindpunt or f"https://{self.account}.blob.core.windows.net").rstrip("/")
        self.voorvoegsel = voorvoegsel.strip("/")
        self.timeout = timeout

    # ---- paden: één ontsleuteld voor de tekenreeks, één gecodeerd voor de URL ----
    def _stukken(self, sleutel: str) -> list[str]:
        return [deel for deel in (self.container, self.voorvoegsel, sleutel) if deel]

    def _canoniek(self, sleutel: str) -> str:
        """Het pad zoals Azure het in de tekenreeks wil: ontsleuteld, met de container vooraan."""
        return "/" + "/".join(stuk for deel in self._stukken(sleutel)
                              for stuk in deel.split("/") if stuk)

    def _pad(self, sleutel: str) -> str:
        """Hetzelfde pad, maar percent-gecodeerd voor in de URL."""
        return "/" + "/".join(urllib.parse.quote(stuk, safe="")
                              for deel in self._stukken(sleutel)
                              for stuk in deel.split("/") if stuk)

    # ---- ondertekening ----
    def _te_ondertekenen(self, methode: str, sleutel: str, lengte: int, inhoudstype: str,
                         ms_hoofden: dict) -> str:
        """De twaalf vaste regels plus de canonieke hoofden en bron, precies zoals Microsoft het
        voorschrijft. De lege regels horen er te staan; ze overslaan geeft een 403."""
        regels = [
            methode,                      # VERB
            "",                           # Content-Encoding
            "",                           # Content-Language
            str(lengte) if lengte else "",  # Content-Length
            "",                           # Content-MD5
            inhoudstype,                  # Content-Type
            "",                           # Date
            "",                           # If-Modified-Since
            "",                           # If-Match
            "",                           # If-None-Match
            "",                           # If-Unmodified-Since
            "",                           # Range
        ]
        canonieke_hoofden = "".join(f"{naam}:{waarde}\n" for naam, waarde in sorted(ms_hoofden.items()))
        return "\n".join(regels) + "\n" + canonieke_hoofden + f"/{self.account}{self._canoniek(sleutel)}"

    def _headers(self, methode: str, sleutel: str, data: bytes, *,
                 inhoudstype: str = "", blok: bool = False,
                 nu: "datetime | None" = None) -> dict:
        """De hoofden met de handtekening erbij.

        ``nu`` is er om de handtekening na te kunnen rekenen met een vast tijdstip;
        de datum hoort namelijk in de handtekening, dus zonder vast moment is er geen
        tweede partij die hem kan controleren.
        """
        ms_hoofden = {
            "x-ms-date": (nu or datetime.now(timezone.utc)).strftime("%a, %d %b %Y %H:%M:%S GMT"),
            "x-ms-version": self.api_versie,
        }
        if blok:
            ms_hoofden["x-ms-blob-type"] = "BlockBlob"
        lengte = len(data)
        if lengte:
            ms_hoofden["content-length"] = str(lengte)
        tekenreeks = self._te_ondertekenen(methode, sleutel, lengte, inhoudstype, ms_hoofden)
        try:
            ruwe_sleutel = base64.b64decode(self.sleutel, validate=True)
        except Exception as fout:  # noqa: BLE001 — elke vorm van een onbruikbare sleutel
            raise CloudError("De Azure-sleutel is geen geldige base64-sleutel uit het portaal.") from fout
        handtekening = base64.b64encode(
            hmac.new(ruwe_sleutel, tekenreeks.encode("utf-8"), hashlib.sha256).digest()).decode()
        uit = dict(ms_hoofden)
        if inhoudstype:
            uit["Content-Type"] = inhoudstype
        uit["Authorization"] = f"SharedKey {self.account}:{handtekening}"
        return uit

    # ---- praten met de container ----
    def _url(self, sleutel: str) -> str:
        return self.eindpunt + self._pad(sleutel)

    def zet(self, sleutel: str, inhoud: bytes, *,
            inhoudstype: str = "application/octet-stream") -> dict:
        """Eén blok de container in. Klein genoeg voor één blok; grote bestanden gaan in blokken."""
        request = urllib.request.Request(
            self._url(sleutel), data=inhoud, method="PUT",
            headers=self._headers("PUT", sleutel, inhoud, inhoudstype=inhoudstype, blok=True))
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as antwoord:
                return {"status": antwoord.status, "sleutel": sleutel, "url": self._url(sleutel),
                        "etag": antwoord.headers.get("ETag", "").strip('"')}
        except urllib.error.HTTPError as fout:
            detail = fout.read()[:400].decode("utf-8", "replace")
            raise CloudError(f"Azure weigerde het bestand ({fout.code}): {detail}") from fout
        except urllib.error.URLError as fout:
            raise CloudError(f"Geen verbinding met {self.eindpunt}: {fout.reason}") from fout

    def zet_bestand(self, pad: str | Path, sleutel: str = "") -> dict:
        """Een bestand van de schijf naar de container."""
        bron = Path(pad)
        if not bron.is_file():
            raise CloudError(f"Geen bestand om te versturen: {bron}")
        return self.zet(sleutel or bron.name, bron.read_bytes())

    def haal_op(self, sleutel: str) -> bytes:
        """Een blob teruglezen, om te bewijzen dat er echt staat wat je stuurde."""
        request = urllib.request.Request(
            self._url(sleutel), headers=self._headers("GET", sleutel, b""))
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as antwoord:
                return antwoord.read()
        except urllib.error.HTTPError as fout:
            raise CloudError(f"Ophalen uit Azure mislukt ({fout.code}): {sleutel}") from fout
        except urllib.error.URLError as fout:
            raise CloudError(f"Geen verbinding met {self.eindpunt}: {fout.reason}") from fout

    def test_verbinding(self) -> dict:
        """Eén klein blok heen en terug: bewijst schrijven én lezen, niet alleen bereikbaarheid."""
        naam = ".werdens-test"
        inhoud = f"Werdens Media test {datetime.now(timezone.utc).isoformat()}".encode()
        gezet = self.zet(naam, inhoud, inhoudstype="text/plain")
        terug = self.haal_op(naam)
        return {"geschreven": gezet["status"] in (200, 201), "etag": gezet.get("etag", ""),
                "teruggelezen": terug == inhoud, "sleutel": naam}


def azure_uit_omgeving(container: str, *, account: str = "", voorvoegsel: str = "") -> "AzureBestemming":
    """De Azure-bestemming opbouwen uit de omgeving, nooit uit de opdrachtregel.

    Een sleutel op de opdrachtregel staat in de geschiedenis van de shell en in de proceslijst.
    """
    import os

    echte_account = account or os.environ.get("WERDENS_MEDIA_AZURE_ACCOUNT", "")
    sleutel = os.environ.get("WERDENS_MEDIA_AZURE_SLEUTEL", "")
    if not echte_account or not sleutel:
        raise CloudError("Zet WERDENS_MEDIA_AZURE_ACCOUNT en WERDENS_MEDIA_AZURE_SLEUTEL in de "
                         "omgeving; een sleutel hoort niet op de opdrachtregel.")
    return AzureBestemming(echte_account, container, sleutel,
                           eindpunt=os.environ.get("WERDENS_MEDIA_AZURE_EINDPUNT", ""),
                           voorvoegsel=voorvoegsel)

