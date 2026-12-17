"""Het meldpunt: één plek op het netwerk van de studio waar elke koffer zijn status naartoe stuurt.

Een koffer in een flightcase staat niet stil: hij verhuist met de productie mee en hangt daar aan een
ander netwerk. Andersom kan de koffer de studio wél bereiken (een VPN, een doorgestuurde poort, of
een share die naar de cloud synchroniseert). Daarom draait er in de studio een klein meldpunt:

* elke koffer stuurt zijn statusbericht naar ``/meld`` (:func:`meld_status`);
* het meldpunt zet er **zijn eigen tijdstip van ontvangst** bij en bewaart het per koffer in een map
  (:func:`ontvang_status`);
* het dashboard in de studio leest die map (:func:`lees_meldpunt`) en toont alle koffers met de
  leeftijd erbij.

Dat eigen tijdstip is geen detail: het uur van een koffer op een vreemd netwerk kan verkeerd staan en
de klok van de studio is de klok waarnaar Tom kijkt. Een bericht zonder leesbaar tijdstip is
verouderd, nooit "net binnen".

Er valt niets te bedienen en er is geen wachtwoord nodig voor het lezen, maar het melden kan met een
gedeelde sleutel dichtgezet worden (``koffer_meld_sleutel``); het meldpunt weigert dan elk bericht
zonder de juiste sleutel, met de reden erbij.
"""
from __future__ import annotations

import html
import json
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib import error as urlerror
from urllib import request as urlrequest

from applicatie.kofferstatus import (
    VEROUDERD_NA_SECONDEN,
    duur_tekst,
    nu_iso,
    schrijf_status,
    statushaam,
)

#: De poort waarop het meldpunt standaard staat (de statusdienst van de koffer staat op 8080).
MELDPUNT_POORT = 8090

#: Het adres waarop een koffer zijn bericht aflevert.
MELDPAD = "/meld"

#: Groter dan dit nemen we niet aan; een statusbericht is klein.
MAX_BERICHT = 256 * 1024

__all__ = ["MELDPAD", "MELDPUNT_POORT", "Meldpunt", "MeldpuntHTTPServer", "MeldpuntHandler",
           "lees_meldpunt", "meld_status", "meld_url", "ontvang_status"]


def _parse_tijd(tekst) -> datetime | None:
    """Lees een tijdstip uit een bericht; niets aannemen als het er niet leesbaar staat."""
    if not isinstance(tekst, str) or not tekst:
        return None
    try:
        moment = datetime.fromisoformat(tekst.replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def _ontvangst_leeftijd(status: dict, *, nu: datetime | None = None) -> tuple[float | None, str]:
    """Hoe lang geleden het meldpunt dit bericht aannam, en waar die leeftijd op rust.

    Het eigen tijdstip van ontvangst gaat voor: dat is de klok van de machine waar Tom naar kijkt.
    Staat dat er niet in (een bestand dat iemand er met de hand neerlegde), dan valt de leeftijd
    terug op het tijdstip ín het bericht, en dat zeggen we er ook bij.
    """
    nu = nu or datetime.now(timezone.utc)
    eigen = _parse_tijd(status.get("ontvangen"))
    if eigen is not None:
        return round((nu - eigen).total_seconds(), 1), "ontvangst"
    eigen_bericht = _parse_tijd(status.get("tijd"))
    if eigen_bericht is not None:
        return round((nu - eigen_bericht).total_seconds(), 1), "tijdstip in het bericht"
    return None, "geen"


def ontvang_status(bewaarmap: str | Path, bericht: dict) -> dict:
    """Neem één statusbericht aan en leg het vast onder de naam van de koffer.

    Een bericht zonder machinenaam wordt geweigerd: dan is niet te zeggen van wie de stand is en zou
    het de vorige stand van een andere koffer overschrijven.
    """
    if not isinstance(bericht, dict):
        raise ValueError("een statusbericht hoort een json-object te zijn")
    machine = str(bericht.get("machine") or "").strip()
    if not machine:
        raise ValueError("een statusbericht zonder machinenaam wordt niet aangenomen")
    bewaarmap = Path(bewaarmap)
    bewaarmap.mkdir(parents=True, exist_ok=True)
    document = dict(bericht)
    ontvangen = nu_iso()
    document["ontvangen"] = ontvangen
    uitkomst = schrijf_status(bewaarmap / statushaam(machine), document)
    return {"aangenomen": True, "machine": machine, "ontvangen": ontvangen, "pad": uitkomst["pad"],
            "bytes": uitkomst["bytes"]}


def lees_meldpunt(bewaarmap: str | Path, *, nu: datetime | None = None) -> list[dict]:
    """Lees alle standen die het meldpunt heeft bewaard, met de leeftijd erbij.

    Elke koffer levert één regel op; een onleesbaar bestand levert een regel met de reden in plaats
    van een stilzwijgende lege lijst. De tijdelijke schrijfbestanden van het meldpunt worden
    overgeslagen (die hebben een ``.deel`` in hun naam).
    """
    bewaarmap = Path(bewaarmap)
    if not bewaarmap.is_dir():
        return []
    regels: list[dict] = []
    for bestand in sorted(bewaarmap.iterdir()):
        if not bestand.is_file() or not bestand.name.endswith(".json"):
            continue
        try:
            document = json.loads(bestand.read_text(encoding="utf-8"))
        except (OSError, ValueError) as fout:
            regels.append({"naam": bestand.stem, "gevonden": False, "status": None,
                           "leeftijd_seconden": None, "verouderd": True, "pad": str(bestand),
                           "ontvangen": "", "bron": "meldpunt",
                           "reden": f"statusbestand onleesbaar: {fout}"})
            continue
        if not isinstance(document, dict):
            regels.append({"naam": bestand.stem, "gevonden": False, "status": None,
                           "leeftijd_seconden": None, "verouderd": True, "pad": str(bestand),
                           "ontvangen": "", "bron": "meldpunt",
                           "reden": "statusbestand bevat geen bericht"})
            continue
        leeftijd, grondslag = _ontvangst_leeftijd(document, nu=nu)
        verouderd = leeftijd is None or leeftijd > VEROUDERD_NA_SECONDEN
        if leeftijd is None:
            reden = "van dit bericht is geen tijdstip bekend"
        elif verouderd:
            reden = f"het laatste bericht is {duur_tekst(leeftijd)} oud"
        else:
            reden = ""
        regels.append({"naam": str(document.get("machine") or bestand.stem), "gevonden": True,
                       "status": document, "leeftijd_seconden": leeftijd, "verouderd": verouderd,
                       "pad": str(bestand), "ontvangen": str(document.get("ontvangen") or ""),
                       "bron": "meldpunt", "leeftijd_grondslag": grondslag, "reden": reden})
    return regels


def meld_url(adres: str) -> str:
    """Bouw het meldadres uit een kaal adres, een adres met poort of een volledige url.

    ``192.168.1.10`` wordt ``http://192.168.1.10:8090/meld``, ``studio:8090`` wordt
    ``http://studio:8090/meld``, en een adres waar al een pad in staat blijft zoals het is (dan is
    dat het adres van het meldpunt zelf en plakken we er geen tweede ``/meld`` achter).
    """
    adres = str(adres or "").strip().rstrip("/")
    if not adres:
        raise ValueError("Geen adres opgegeven voor het meldpunt.")
    schema, scheiding, rest = adres.partition("://")
    if not scheiding:
        schema, rest = "http", adres
    gastheer, _, pad = rest.partition("/")
    if pad:
        return f"{schema}://{gastheer}/{pad}"
    if ":" not in gastheer:
        gastheer = f"{gastheer}:{MELDPUNT_POORT}"
    return f"{schema}://{gastheer}{MELDPAD}"


def meld_status(status: dict, adres: str, *, sleutel: str = "", timeout: float = 5.0,
                opener=None) -> dict:
    """Stuur één statusbericht naar het meldpunt.

    Deze functie gooit nooit een uitzondering: een koffer die het meldpunt even niet bereikt moet
    gewoon blijven innemen. De uitkomst zegt wat er gebeurde, met de reden als het misging.
    """
    opener = opener or urlrequest.urlopen
    try:
        url = meld_url(adres)
    except ValueError as fout:
        return {"gemeld": False, "url": "", "reden": str(fout)}
    lichaam = json.dumps(status, ensure_ascii=False).encode("utf-8")
    verzoek = urlrequest.Request(url, data=lichaam, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    if sleutel:
        verzoek.add_header("X-Koffer-Sleutel", sleutel)
    try:
        with opener(verzoek, timeout=timeout) as antwoord:
            ruw = antwoord.read().decode("utf-8", "replace")
            code = getattr(antwoord, "status", 200)
    except urlerror.HTTPError as fout:
        # Een weigering van het meldpunt draagt de reden in het lichaam; geef die door in plaats van
        # het algemene "HTTP Error 403", want daar is niet mee te werken.
        try:
            ruw = fout.read().decode("utf-8", "replace")
        except OSError:
            ruw = ""
        try:
            reden = json.loads(ruw).get("reden") or ruw[:200]
        except ValueError:
            reden = ruw[:200]
        return {"gemeld": False, "url": url, "code": fout.code,
                "reden": f"het meldpunt weigerde het bericht (code {fout.code}): {reden}"}
    except (urlerror.URLError, OSError, ValueError) as fout:
        return {"gemeld": False, "url": url, "reden": f"het meldpunt is niet bereikt: {fout}"}
    if code >= 400:
        return {"gemeld": False, "url": url, "code": code,
                "reden": f"het meldpunt weigerde het bericht (code {code}): {ruw[:200]}"}
    return {"gemeld": True, "url": url, "code": code, "antwoord": ruw[:200]}


class MeldpuntHTTPServer(ThreadingHTTPServer):
    """Een server die weet in welke map de binnengekomen standen horen."""

    #: De map waarin elke koffer zijn eigen statusbestand krijgt.
    bewaarmap: Path
    #: Een gedeelde sleutel; leeg betekent: iedereen in het netwerk mag melden.
    sleutel: str

    def __init__(self, adres, handler, *, bewaarmap: Path, sleutel: str = ""):
        self.bewaarmap = Path(bewaarmap)
        self.sleutel = str(sleutel or "")
        super().__init__(adres, handler)


class MeldpuntHandler(BaseHTTPRequestHandler):
    """Ontvangt de standen van de koffers en laat ze lezen; meer doet het meldpunt niet."""

    server_version = "WerdensMediaMeldpunt/1.0"

    def do_GET(self):  # noqa: N802 (naam van de standaardbibliotheek)
        pad = self.path.split("?", 1)[0].rstrip("/") or "/"
        if pad in ("/koffers", "/status.json"):
            self._koffers_json()
        elif pad == "/":
            self._pagina()
        else:
            self._niet_gevonden()

    def do_POST(self):  # noqa: N802 (naam van de standaardbibliotheek)
        pad = self.path.split("?", 1)[0].rstrip("/")
        if pad != MELDPAD:
            self._niet_gevonden()
            return
        if not self._sleutel_klopt():
            self._json(403, {"aangenomen": False,
                             "reden": "de sleutel van het meldpunt klopt niet"})
            return
        try:
            lengte = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            lengte = 0
        if lengte <= 0 or lengte > MAX_BERICHT:
            self._json(400, {"aangenomen": False,
                             "reden": f"een statusbericht hoort tussen 1 en {MAX_BERICHT} tekens te zijn"})
            return
        try:
            bericht = json.loads(self.rfile.read(lengte).decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as fout:
            self._json(400, {"aangenomen": False, "reden": f"onleesbaar bericht: {fout}"})
            return
        try:
            uitkomst = ontvang_status(self._bewaarmap(), bericht)
        except (ValueError, OSError) as fout:
            self._json(400, {"aangenomen": False, "reden": str(fout)})
            return
        self._json(200, uitkomst)

    def _sleutel_klopt(self) -> bool:
        verwacht = getattr(self.server, "sleutel", "")
        if not verwacht:
            return True
        meegegeven = self.headers.get("X-Koffer-Sleutel") or ""
        if not meegegeven:
            machtiging = self.headers.get("Authorization") or ""
            if machtiging.lower().startswith("bearer "):
                meegegeven = machtiging[7:].strip()
        return meegegeven == verwacht

    def _bewaarmap(self) -> Path:
        """De bewaarmap van dit meldpunt; via getattr omdat ``self.server`` breed getypeerd is."""
        return Path(getattr(self.server, "bewaarmap", ""))

    def _koffers_json(self):
        regels = lees_meldpunt(self._bewaarmap())
        self._json(200, {"meldpunt": {"versie": 1, "koffers": len(regels)}, "regels": regels})

    def _pagina(self):
        regels = lees_meldpunt(self._bewaarmap())
        self._stuur(200, "text/html; charset=utf-8", _pagina(regels).encode("utf-8"))

    def _niet_gevonden(self):
        self._json(404, {"gevonden": False, "reden": "onbekend adres"})

    def _json(self, code: int, inhoud: dict):
        self._stuur(code, "application/json; charset=utf-8",
                    json.dumps(inhoud, ensure_ascii=False).encode("utf-8"))

    def _stuur(self, code: int, soort: str, lichaam: bytes):
        self.send_response(code)
        self.send_header("Content-Type", soort)
        self.send_header("Content-Length", str(len(lichaam)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(lichaam)

    def log_message(self, format, *args):  # noqa: A002 (naam van de standaardbibliotheek)
        """Stilte in de console: een statusmelding is geen gebeurtenis om te loggen."""
        return


def _pagina(regels: list[dict]) -> str:
    """Een rustige pagina met alle koffers, die zichzelf elke tien seconden ververst."""
    stukken = []
    for regel in regels:
        status = regel.get("status") or {}
        naam = html.escape(str(regel.get("naam") or "koffer"))
        if not regel.get("gevonden"):
            stukken.append(f"<div class=\"kaart\"><h2>{naam}</h2>"
                           f"<p class=\"let\">Geen bericht: {html.escape(str(regel.get('reden') or 'onbekend'))}</p></div>")
            continue
        kleur = "let" if regel.get("verouderd") else "goed"
        activiteit = html.escape(str(status.get("activiteit") or "rust"))
        regel_tekst = f"{activiteit}"
        if status.get("kaart"):
            regel_tekst += f" · kaart {html.escape(str(status['kaart']))}"
        if status.get("productie"):
            regel_tekst += f" · {html.escape(str(status['productie']))}"
        voortgang = status.get("voortgang") or {}
        if voortgang.get("percent") is not None:
            regel_tekst += f" · {voortgang['percent']}%"
        leeftijd = regel.get("leeftijd_seconden")
        oud = "onbekend" if leeftijd is None else f"{duur_tekst(leeftijd)} geleden"
        stukken.append(
            f"<div class=\"kaart\"><h2>{naam} <span class=\"{kleur}\">{html.escape(oud)}</span></h2>"
            f"<p>{regel_tekst}</p></div>")
    if not stukken:
        stukken.append("<div class=\"kaart\"><p>Nog geen enkele koffer heeft zich gemeld.</p></div>")
    return _PAGINA.replace("<!--KAARTEN-->", "\n".join(stukken))


_PAGINA = """<!doctype html><html lang="nl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="10">
<title>Meldpunt koffers</title>
<style>
 body{margin:0;background:#f4f7fb;color:#12212f;font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
 .pagina{max-width:760px;margin:0 auto;padding:28px 20px 60px}
 .kop{display:flex;align-items:center;gap:12px;border-bottom:3px solid #2ea3f2;padding-bottom:12px}
 .kop h1{font-size:22px;margin:0}
 .kaart{background:#fff;border:1px solid #e3eaf4;border-radius:10px;padding:18px 20px;margin-top:18px}
 .kaart h2{font-size:17px;margin:0 0 6px;display:flex;justify-content:space-between;gap:12px}
 .kaart p{margin:0;color:#41536b}
 .goed{color:#20a982;font-weight:600}
 .let{color:#c2410c;font-weight:600}
 .voet{margin-top:26px;color:#7387a1;font-size:13px}
</style></head><body><div class="pagina">
<div class="kop"><h1>Meldpunt koffers</h1></div>
<!--KAARTEN-->
<p class="voet">Deze pagina ververst zichzelf elke tien seconden. De tijd tussen haakjes is de tijd
sinds het meldpunt het bericht aannam; een koffer die niets doet meldt zich ook.</p>
</div></body></html>
"""


class Meldpunt:
    """Het meldpunt aan- en uitzetten; bruikbaar in een draad naast het dashboard."""

    def __init__(self, bewaarmap: str | Path, *, poort: int = MELDPUNT_POORT, host: str = "0.0.0.0",
                 sleutel: str = "", server_class=MeldpuntHTTPServer) -> None:
        self.bewaarmap = Path(bewaarmap)
        self.gevraagde_poort = int(poort)
        self.host = host
        self.sleutel = str(sleutel or "")
        self._server_class = server_class
        self._server: MeldpuntHTTPServer | None = None
        self._draad: threading.Thread | None = None

    def start(self) -> "Meldpunt":
        if self._server is not None:
            return self
        self.bewaarmap.mkdir(parents=True, exist_ok=True)
        self._server = self._server_class((self.host, self.gevraagde_poort), MeldpuntHandler,
                                          bewaarmap=self.bewaarmap, sleutel=self.sleutel)
        self._draad = threading.Thread(target=self._server.serve_forever, name="meldpunt", daemon=True)
        self._draad.start()
        return self

    @property
    def poort(self) -> int:
        """De werkelijke poort; met poort 0 kiest het systeem er zelf een (handig bij proeven)."""
        return self._server.server_address[1] if self._server is not None else self.gevraagde_poort

    @property
    def url(self) -> str:
        gastheer = self.host if self.host not in ("0.0.0.0", "::") else "127.0.0.1"
        return f"http://{gastheer}:{self.poort}{MELDPAD}"

    def stop(self) -> None:
        if self._server is None:
            return
        self._server.shutdown()
        self._server.server_close()
        if self._draad is not None:
            self._draad.join(timeout=5)
            self._draad = None
        self._server = None

    def __enter__(self) -> "Meldpunt":
        return self.start()

    def __exit__(self, *uitzondering) -> None:
        self.stop()
