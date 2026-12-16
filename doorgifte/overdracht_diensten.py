"""Overdracht naar eigen diensten: 500-boek opties 59, 74 en 75.

Dit bestand doet wat `cloud.py` en `postproductie.py` bewust lieten liggen: het
daadwerkelijk *praten* met drie diensten die een eigen koppelvlak hebben.

* **59 — Eigen FTP- of SFTP-server.** FTP via `ftplib` uit de standaardbibliotheek:
  verbinden, mappen aanmaken, bestanden uploaden en de verbinding netjes sluiten.
  SFTP gaat via het `sftp`-programma van OpenSSH, aangeroepen met een instelbare
  `runner` (standaard `subprocess.run`); is dat programma er niet, dan zegt de
  software dat met zoveel woorden in plaats van te doen alsof het gelukt is.
* **74 — Vimeo.** Een bestand uploaden met een toegangssleutel: een aanmaakverzoek
  naar `https://api.vimeo.com/me/videos` met de bestandsgrootte, het upload-adres
  en het formulier uit het antwoord halen, en de bytes daarheen sturen.
* **75 — YouTube.** Een hervatbare ("resumable") upload: een aanmaakverzoek naar
  `https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable` met de
  metagegevens, het adres uit de `Location`-kop halen, en de bytes daarheen sturen.

Eerlijk over de grenzen — wat hier wel en niet is nagegaan:

* De FTP-weg is tegen een **echte** verbinding bewezen: de test schrijft een
  minimale FTP-server met `socket` op 127.0.0.1 en laat `ftplib` daar echt mee
  praten (aanmelden, map aanmaken, uploaden, teruglezen, afsluiten).
* De SFTP-weg is alleen met een **nagebootste `runner`** nagerekend: er is geen
  echte SFTP-server gebruikt. Het wachtwoord gaat **nooit** mee op de
  opdrachtregel (dat zou in de proceslijst en de geschiedenis belanden); OpenSSH
  meldt zich aan met sleutels of de ssh-agent. Lukt dat niet, dan meldt de
  functie dat eerlijk.
* Vimeo en YouTube zijn tegen **nagebouwde HTTP-servers** op 127.0.0.1 getoetst,
  niet tegen echte accounts van Tom. De opbouw van de verzoeken (koppen, lengte,
  inhoud, het verwerken van het antwoord en de foutcode met de tekst van de
  dienst) is daarmee wel echt uitgevoerd; de echte dienst is niet aangeraakt.

Sleutels horen **nooit** op de opdrachtregel: de functies nemen een sleutel als
parameter of halen hem uit een omgevingsvariabele (`VIMEO_ACCESS_TOKEN`,
`YOUTUBE_ACCESS_TOKEN`).
"""

from __future__ import annotations

import ftplib
import io
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

#: De vaste adressen van de twee videodiensten. De tests wijzen ze naar een
#: nagebouwde server op 127.0.0.1.
VIMEO_API = "https://api.vimeo.com"
YOUTUBE_UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos"

#: Waar de toegangssleutels vandaan komen als de aanroeper er geen meegeeft.
VIMEO_SLEUTEL_VARIABELE = "VIMEO_ACCESS_TOKEN"
YOUTUBE_SLEUTEL_VARIABELE = "YOUTUBE_ACCESS_TOKEN"

#: Opties uit het 500-boek die dit bestand implementeert, met per optie het
#: nummer, de titel en de naam van de functie die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (59, "Eigen FTP- of SFTP-server", "verzend_naar_ftp"),
    (74, "Vimeo", "upload_naar_vimeo"),
    (75, "YouTube", "upload_naar_youtube"),
)


class DienstFout(ValueError):
    """Een overdracht die niet kan of niet lukt — met uitleg in het Nederlands."""


# --------------------------------------------------------------------------
# hulpmiddelen die de drie wegen delen
# --------------------------------------------------------------------------

def toegangssleutel_uit_omgeving(omgevingsnaam: str, *, sleutel: str | None = None) -> str:
    """Geef de sleutel mee, of haal hem uit de omgeving; nooit van de opdrachtregel.

    Een sleutel op de opdrachtregel staat in de proceslijst en in de geschiedenis
    van de shell, dus die weg wordt hier niet geboden: geef de sleutel als
    parameter mee of zet hem in de omgevingsvariabele `omgevingsnaam`.
    """
    waarde = sleutel or os.environ.get(omgevingsnaam, "")
    if not waarde:
        raise DienstFout(
            f"Geen toegangssleutel: geef er een mee of zet {omgevingsnaam} in de omgeving. "
            "Op de opdrachtregel horen geen sleutels te staan.")
    return waarde


def _stuur(verzoek: urllib.request.Request, *, timeout: float):
    """Doe één HTTP-verzoek en geef status, koppen en inhoud terug.

    Een foutcode van de dienst wordt niet stil doorgegeven maar omgezet in een
    `DienstFout` met **de code en de tekst van de dienst** erin: zonder die tekst
    is niet te zien of de sleutel niet klopt of het bestand te groot is.
    """
    try:
        with urllib.request.urlopen(verzoek, timeout=timeout) as antwoord:
            return antwoord.status, dict(antwoord.headers), antwoord.read()
    except urllib.error.HTTPError as fout:
        tekst = ""
        try:
            tekst = fout.read().decode("utf-8", "replace")
        except OSError:
            tekst = ""
        raise DienstFout(
            f"De dienst weigert het verzoek ({fout.code} {fout.reason}): {tekst.strip()}"
        ) from fout
    except urllib.error.URLError as fout:
        raise DienstFout(f"Geen verbinding met de dienst: {fout.reason}") from fout


def _multipart(velden: dict, naam_veld: str, bestandsnaam: str, inhoud: bytes,
               *, grens: str | None = None) -> tuple[bytes, str]:
    """Bouw een multipart-bericht met de formuliervelden en het bestand erin."""
    grens = grens or ("----werdens" + uuid.uuid4().hex)
    stukken: list[bytes] = []
    for sleutel, waarde in velden.items():
        stukken.append(f"--{grens}\r\n".encode("utf-8"))
        stukken.append(f'Content-Disposition: form-data; name="{sleutel}"\r\n\r\n'.encode("utf-8"))
        stukken.append(str(waarde).encode("utf-8") + b"\r\n")
    stukken.append(f"--{grens}\r\n".encode("utf-8"))
    stukken.append(
        f'Content-Disposition: form-data; name="{naam_veld}"; filename="{bestandsnaam}"\r\n'
        .encode("utf-8"))
    stukken.append(b"Content-Type: application/octet-stream\r\n\r\n")
    stukken.append(inhoud + b"\r\n")
    stukken.append(f"--{grens}--\r\n".encode("utf-8"))
    return b"".join(stukken), f"multipart/form-data; boundary={grens}"


def _formulier_velden(form) -> dict:
    """Zet het uploadformulier van Vimeo om naar gewone velden.

    Vimeo levert het formulier meestal als een object maar soms als een
    URL-gecodeerde tekst; beide vormen komen hier langs.
    """
    if isinstance(form, dict):
        return {str(k): str(v) for k, v in form.items()}
    if isinstance(form, str) and form:
        velden: dict[str, str] = {}
        for stuk in form.split("&"):
            if "=" in stuk:
                sleutel, _, waarde = stuk.partition("=")
                velden[urllib.parse.unquote_plus(sleutel)] = urllib.parse.unquote_plus(waarde)
        return velden
    return {}


# --------------------------------------------------------------------------
# 59 — Eigen FTP- of SFTP-server
# --------------------------------------------------------------------------

def _zorg_map(ftp: ftplib.FTP, map_: str) -> list[str]:
    """Loop de mappen in, maak ze aan waar ze nog niet bestaan. Geeft terug wat nieuw is."""
    gemaakt: list[str] = []
    for deel in [stuk for stuk in map_.split("/") if stuk]:
        try:
            ftp.cwd(deel)
        except ftplib.error_perm:
            ftp.mkd(deel)
            ftp.cwd(deel)
            gemaakt.append(deel)
    return gemaakt


def verzend_naar_ftp(host: str, gebruiker: str, wachtwoord: str, map_: str,
                     bestanden: dict, *, poort: int = 21, timeout: float = 30,
                     opruimen: bool = False) -> dict:
    """59 — Zet bestanden op een FTP-server en maak de mappen aan die nodig zijn.

    `bestanden` is een woordenboek van lokaal pad naar de naam op de server. De
    verbinding wordt aan het eind altijd netjes afgesloten (QUIT); met
    `opruimen=True` worden de zojuist geplaatste bestanden ook weer verwijderd.

    Host, gebruiker, wachtwoord en map komen **allemaal** van de aanroeper: er
    staat niets in de code. FTP is onversleuteld — gebruik het alleen als de
    server dat echt eist, en anders SFTP (`verzend_naar_sftp`).
    """
    if not host:
        raise DienstFout("Geen host opgegeven voor de FTP-server")
    if not gebruiker:
        raise DienstFout("Geen gebruikersnaam opgegeven voor de FTP-server")

    ftp = ftplib.FTP()
    try:
        ftp.connect(host, poort, timeout=timeout)
    except ftplib.all_errors as fout:
        raise DienstFout(f"Geen verbinding met de FTP-server {host}:{poort} — {fout}") from fout

    try:
        try:
            ftp.login(gebruiker, wachtwoord)
        except ftplib.error_perm as fout:
            raise DienstFout(
                f"De FTP-server weigert de aanmelding van {gebruiker}: {fout}") from fout
        ftp.set_pasv(True)

        gemaakt = _zorg_map(ftp, map_)

        geplaatst: list[str] = []
        for lokaal, doelnaam in bestanden.items():
            lokaal = Path(lokaal)
            if not lokaal.is_file():
                raise DienstFout(f"{lokaal} is geen bestand om te versturen")
            with lokaal.open("rb") as fh:
                ftp.storbinary(f"STOR {doelnaam}", fh)
            geplaatst.append(str(doelnaam))

        opgeruimd: list[str] = []
        if opruimen:
            for doelnaam in geplaatst:
                ftp.delete(doelnaam)
                opgeruimd.append(str(doelnaam))

        return {
            "dienst": "ftp",
            "host": host,
            "poort": poort,
            "map": map_ or "/",
            "geplaatst": geplaatst,
            "gemaakte_mappen": gemaakt,
            "opgeruimd": opgeruimd,
            "tekst": (f"{len(geplaatst)} bestand(en) geplaatst op {host}:{poort}/{map_} "
                      f"({len(gemaakt)} map(pen) aangemaakt)."),
        }
    finally:
        # Netjes opruimen: altijd afsluiten, ook als er halverwege iets misging.
        try:
            ftp.quit()
        except ftplib.all_errors:
            try:
                ftp.close()
            except OSError:
                pass


def ftp_proef(host: str, gebruiker: str, wachtwoord: str, map_: str, *,
              poort: int = 21, timeout: float = 30) -> dict:
    """59 — Plaats een proefbestand en lees het terug om de verbinding echt te bewijzen.

    Het proefbestand wordt na de controle weer verwijderd; er blijft niets achter.
    """
    inhoud = os.urandom(2048)
    naam = f".werdens-proef-{uuid.uuid4().hex}"
    ftp = ftplib.FTP()
    try:
        ftp.connect(host, poort, timeout=timeout)
    except ftplib.all_errors as fout:
        raise DienstFout(f"Geen verbinding met de FTP-server {host}:{poort} — {fout}") from fout
    try:
        try:
            ftp.login(gebruiker, wachtwoord)
        except ftplib.error_perm as fout:
            raise DienstFout(
                f"De FTP-server weigert de aanmelding van {gebruiker}: {fout}") from fout
        ftp.set_pasv(True)
        _zorg_map(ftp, map_)
        ftp.storbinary(f"STOR {naam}", io.BytesIO(inhoud))
        ontvangen = bytearray()
        ftp.retrbinary(f"RETR {naam}", ontvangen.extend)
        ftp.delete(naam)
        gelijk = bytes(ontvangen) == inhoud
        return {"geschreven": True, "teruggelezen": gelijk, "bytes": len(inhoud),
                "opgeruimd": True,
                "tekst": ("Proefbestand geplaatst en gelijk teruggelezen."
                          if gelijk else "Proefbestand kwam niet gelijk terug.")}
    finally:
        try:
            ftp.quit()
        except ftplib.all_errors:
            try:
                ftp.close()
            except OSError:
                pass


def verzend_naar_sftp(host: str, gebruiker: str, wachtwoord: str, map_: str,
                      bestanden: dict, *, poort: int = 22, programma: str = "sftp",
                      runner=None, vind=shutil.which, timeout: float = 60) -> dict:
    """59 — Zet bestanden op een SFTP-server met het `sftp`-programma van OpenSSH.

    Er wordt niets nagebootst: is het `sftp`-programma er niet (`vind(programma)`
    levert niets), dan meldt de functie dat eerlijk in plaats van te doen alsof
    het gelukt is.

    Het **wachtwoord gaat nooit mee op de opdrachtregel** — dat zou in de
    proceslijst en in de geschiedenis van de shell belanden. OpenSSH meldt zich
    aan met een sleutel of met de ssh-agent; het `wachtwoord`-argument wordt
    daarom hier niet gebruikt en de functie zegt dat er ook bij. Wil je met een
    wachtwoord aanmelden, dan is een hulpprogramma als `sshpass` nodig, dat deze
    software (standaardbibliotheek) niet meelevert.
    """
    if not host:
        raise DienstFout("Geen host opgegeven voor de SFTP-server")
    if not gebruiker:
        raise DienstFout("Geen gebruikersnaam opgegeven voor de SFTP-server")
    runner = runner or subprocess.run

    pad = vind(programma)
    if not pad:
        return {
            "dienst": "sftp",
            "beschikbaar": False,
            "verzonden": False,
            "tekst": (f"Het '{programma}'-programma van OpenSSH is niet gevonden; "
                      "SFTP kan hiermee niet worden gedaan. Dit is eerlijk gemeld en niet "
                      "nagebootst."),
        }

    opdrachten = ["-mkdir " + (f'"{map_}"' if map_ else '"."')]
    for lokaal, doelnaam in bestanden.items():
        lokaal = Path(lokaal)
        if not lokaal.is_file():
            raise DienstFout(f"{lokaal} is geen bestand om te versturen")
        ver = f"{map_}/{doelnaam}" if map_ else str(doelnaam)
        opdrachten.append(f'put "{lokaal}" "{ver}"')
    opdrachten.append("bye")
    batch = "\n".join(opdrachten) + "\n"

    opdracht = [pad, "-b", "-", "-P", str(poort), f"{gebruiker}@{host}"]
    proces = runner(opdracht, input=batch.encode("utf-8"),
                    capture_output=True, timeout=timeout)
    uitleg = getattr(proces, "stderr", b"") or b""
    if proces.returncode != 0:
        raise DienstFout(
            f"sftp eindigde met code {proces.returncode}: "
            f"{uitleg.decode('utf-8', 'replace').strip()}")

    return {
        "dienst": "sftp",
        "beschikbaar": True,
        "verzonden": True,
        "host": host,
        "poort": poort,
        "map": map_ or "/",
        "geplaatst": [str(naam) for naam in bestanden.values()],
        "opdracht": opdracht,
        "batch": batch,
        "aanmelding": "sleutel of ssh-agent (het wachtwoord gaat niet mee op de opdrachtregel)",
        "tekst": (f"{len(bestanden)} bestand(en) klaargezet voor {gebruiker}@"
                  f"{host}:{poort}/{map_} via sftp."),
    }


# --------------------------------------------------------------------------
# 74 — Vimeo
# --------------------------------------------------------------------------

def upload_naar_vimeo(bestand, *, sleutel: str | None = None, eindpunt: str = VIMEO_API,
                      naam: str = "", omschrijving: str = "", timeout: float = 120) -> dict:
    """74 — Upload een bestand naar Vimeo met een toegangssleutel.

    De weg: een POST naar `https://api.vimeo.com/me/videos` met de bestandsgrootte
    (het "post"-schema), het upload-adres en het formulier uit het antwoord halen,
    en de bytes in een multipart-verzoek naar dat adres sturen. Zonder sleutel
    stopt de functie met uitleg; op de opdrachtregel hoort geen sleutel te staan.

    Nagegaan tegen een nagebouwde HTTP-server, **niet** tegen een echt account.
    """
    slot = toegangssleutel_uit_omgeving(VIMEO_SLEUTEL_VARIABELE, sleutel=sleutel)
    bestand = Path(bestand)
    if not bestand.is_file():
        raise DienstFout(f"{bestand} is geen bestand om te uploaden")
    grootte = bestand.stat().st_size

    koppen = {
        "Authorization": f"bearer {slot}",
        "Content-Type": "application/json",
        "Accept": "application/vnd.vimeo.*+json;version=3.4",
    }
    metagegevens: dict = {"upload": {"approach": "post", "size": grootte}}
    if naam:
        metagegevens["name"] = naam
    if omschrijving:
        metagegevens["description"] = omschrijving

    aanmaak = urllib.request.Request(
        eindpunt.rstrip("/") + "/me/videos",
        data=json.dumps(metagegevens).encode("utf-8"), headers=koppen, method="POST")
    _, _, lichaam = _stuur(aanmaak, timeout=timeout)
    try:
        antwoord = json.loads(lichaam.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as fout:
        raise DienstFout(f"Vimeo gaf geen leesbaar antwoord terug: {fout}") from fout

    upload = antwoord.get("upload") or {}
    adres = upload.get("upload_link")
    if not adres:
        raise DienstFout(
            "Vimeo gaf geen upload-adres (upload.upload_link) terug; de upload is niet klaargezet")
    velden = _formulier_velden(upload.get("form"))

    inhoud = bestand.read_bytes()
    body, inhoudstype = _multipart(velden, "file_data", bestand.name, inhoud)
    upload_verzoek = urllib.request.Request(
        adres, data=body, method="POST", headers={"Content-Type": inhoudstype})
    status, _, _ = _stuur(upload_verzoek, timeout=timeout)

    return {
        "dienst": "vimeo",
        "status": status,
        "bestand": bestand.name,
        "grootte": grootte,
        "uri": antwoord.get("uri"),
        "upload_adres": adres,
        "formuliervelden": sorted(velden),
        "tekst": f"{bestand.name} ({grootte} bytes) naar Vimeo gestuurd.",
    }


# --------------------------------------------------------------------------
# 75 — YouTube
# --------------------------------------------------------------------------

def upload_naar_youtube(bestand, *, sleutel: str | None = None,
                        eindpunt: str = YOUTUBE_UPLOAD, titel: str = "",
                        omschrijving: str = "", privacy: str = "unlisted",
                        timeout: float = 1800) -> dict:
    """75 — Upload een bestand naar YouTube met een hervatbare ("resumable") upload.

    De weg: een POST naar `…/upload/youtube/v3/videos?uploadType=resumable` met de
    metagegevens, het adres uit de `Location`-kop halen, en de bytes met een PUT
    daarheen sturen. Zonder sleutel stopt de functie met uitleg; op de
    opdrachtregel hoort geen sleutel te staan.

    Nagegaan tegen een nagebouwde HTTP-server, **niet** tegen een echt account.
    """
    slot = toegangssleutel_uit_omgeving(YOUTUBE_SLEUTEL_VARIABELE, sleutel=sleutel)
    bestand = Path(bestand)
    if not bestand.is_file():
        raise DienstFout(f"{bestand} is geen bestand om te uploaden")
    grootte = bestand.stat().st_size

    snippet: dict = {"title": titel or bestand.stem}
    if omschrijving:
        snippet["description"] = omschrijving
    metagegevens: dict = {"snippet": snippet}
    if privacy:
        metagegevens["status"] = {"privacyStatus": privacy}

    koppen = {
        "Authorization": f"Bearer {slot}",
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Length": str(grootte),
        "X-Upload-Content-Type": "application/octet-stream",
    }
    aanmaak = urllib.request.Request(
        eindpunt.rstrip("/") + "?uploadType=resumable&part=snippet,status",
        data=json.dumps(metagegevens).encode("utf-8"), headers=koppen, method="POST")
    _, antwoordkoppen, _ = _stuur(aanmaak, timeout=timeout)

    adres = antwoordkoppen.get("Location") or antwoordkoppen.get("location")
    if not adres:
        raise DienstFout(
            "YouTube gaf geen upload-adres (Location-kop) terug; de upload is niet klaargezet")

    inhoud = bestand.read_bytes()
    upload = urllib.request.Request(
        adres, data=inhoud, method="PUT",
        headers={"Content-Type": "application/octet-stream", "Content-Length": str(grootte)})
    status, _, lichaam = _stuur(upload, timeout=timeout)
    try:
        uitslag = json.loads(lichaam.decode("utf-8")) if lichaam else {}
    except (ValueError, UnicodeDecodeError):
        uitslag = {}

    return {
        "dienst": "youtube",
        "status": status,
        "bestand": bestand.name,
        "grootte": grootte,
        "video_id": uitslag.get("id"),
        "upload_adres": adres,
        "tekst": f"{bestand.name} ({grootte} bytes) naar YouTube gestuurd.",
    }


# --------------------------------------------------------------------------
# de tabel en de beschrijving
# --------------------------------------------------------------------------

def tabel() -> list[dict]:
    """De drie opties op een rij, met nummer, titel en de functie die het doet."""
    return [{"nummer": nummer, "titel": titel, "functie": functie}
            for nummer, titel, functie in OPTIES]


def beschrijf() -> str:
    """Een leesbare tabel van de drie opties voor op de opdrachtregel."""
    regels = [
        "Overdracht naar eigen diensten (500-boek 59, 74, 75)", "",
        f"{'nr':>4}  {'titel':<30}{'functie':<24}",
        "-" * 60,
    ]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>4}  {titel:<30}{functie:<24}")
    regels += [
        "",
        "59  FTP via de standaardbibliotheek; SFTP via het sftp-programma van OpenSSH",
        "    (verzend_naar_sftp) — het wachtwoord gaat nooit mee op de opdrachtregel.",
        "74  Vimeo: sleutel als parameter of uit VIMEO_ACCESS_TOKEN.",
        "75  YouTube: sleutel als parameter of uit YOUTUBE_ACCESS_TOKEN.",
        "",
        "Eerlijk: de FTP-weg is tegen een echte verbinding bewezen, de SFTP-weg met een",
        "nagebootste runner, en Vimeo en YouTube tegen nagebouwde servers — niet tegen",
        "echte accounts.",
    ]
    return "\n".join(regels)


if __name__ == "__main__":  # pragma: no cover
    print(beschrijf())
