"""Kleine statusdienst op de koffer zelf: elke pc kan het statusbestand opvragen.

De koffer schrijft zijn status weg (zie :mod:`applicatie.kofferstatus`). Deze dienst zet daar een
adres op: ``/status.json`` geeft precies het bestand terug en ``/`` een rustige pagina die zichzelf
elke twintig seconden ververst, zodat een scherm op de set of een telefoon in hetzelfde netwerk kan
meekijken.

Er zit geen wachtwoord op en er valt niets te bedienen: het is alleen lezen. Zet de dienst daarom op
het interne netwerk en niet open naar buiten — de inhoud gaat over lopende producties.
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from applicatie.kofferstatus import STANDAARD_POORT

#: De poort waarop de dienst standaard staat.
__all__ = ["StatusHandler", "StatusHTTPServer", "StatusServer", "STANDAARD_POORT"]


class StatusHTTPServer(ThreadingHTTPServer):
    """Een server die weet welk statusbestand hij moet teruggeven."""

    #: Het volledige pad naar het statusbestand van deze koffer.
    statuspad: Path

    def __init__(self, adres, handler, *, statuspad: Path):
        self.statuspad = Path(statuspad)
        super().__init__(adres, handler)


class StatusHandler(BaseHTTPRequestHandler):
    """Leest het statusbestand en stuurt het terug; meer kan deze dienst niet."""

    server_version = "WerdensMediaStatus/1.0"

    def do_GET(self):  # noqa: N802 (naam van de standaardbibliotheek)
        pad = self.path.split("?", 1)[0].rstrip("/") or "/"
        if pad == "/status.json":
            self._status_json()
        elif pad == "/":
            self._pagina()
        else:
            self._niet_gevonden()

    def _status_json(self):
        bestand = Path(getattr(self.server, "statuspad", ""))
        if not bestand.is_file():
            lichaam = json.dumps({"gevonden": False, "reden": "geen statusbestand gevonden"},
                                 ensure_ascii=False).encode("utf-8")
            self._stuur(404, "application/json; charset=utf-8", lichaam)
            return
        try:
            lichaam = bestand.read_bytes()
        except OSError as fout:
            lichaam = json.dumps({"gevonden": False, "reden": f"statusbestand onleesbaar: {fout}"},
                                 ensure_ascii=False).encode("utf-8")
            self._stuur(500, "application/json; charset=utf-8", lichaam)
            return
        self._stuur(200, "application/json; charset=utf-8", lichaam)

    def _pagina(self):
        self._stuur(200, "text/html; charset=utf-8", _PAGINA.encode("utf-8"))

    def _niet_gevonden(self):
        lichaam = json.dumps({"gevonden": False, "reden": "onbekend adres"},
                             ensure_ascii=False).encode("utf-8")
        self._stuur(404, "application/json; charset=utf-8", lichaam)

    def _stuur(self, code: int, soort: str, lichaam: bytes):
        self.send_response(code)
        self.send_header("Content-Type", soort)
        self.send_header("Content-Length", str(len(lichaam)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(lichaam)

    def log_message(self, format, *args):  # noqa: A002 (naam van de standaardbibliotheek)
        """Stilte in de console van de koffer: een statusvraag is geen gebeurtenis om te loggen."""
        return


class StatusServer:
    """De statusdienst aan- en uitzetten; bruikbaar in een draad naast de inname."""

    def __init__(self, statuspad: str | Path, *, poort: int = STANDAARD_POORT, host: str = "0.0.0.0",
                 server_class=StatusHTTPServer) -> None:
        self.statuspad = Path(statuspad)
        self.gevraagde_poort = int(poort)
        self.host = host
        self._server_class = server_class
        self._server: StatusHTTPServer | None = None
        self._draad: threading.Thread | None = None

    def start(self) -> "StatusServer":
        if self._server is not None:
            return self
        self._server = self._server_class((self.host, self.gevraagde_poort), StatusHandler,
                                          statuspad=self.statuspad)
        self._draad = threading.Thread(target=self._server.serve_forever, name="statusserver",
                                       daemon=True)
        self._draad.start()
        return self

    @property
    def poort(self) -> int:
        """De werkelijke poort; met poort 0 kiest het systeem er zelf een (handig bij proeven)."""
        return self._server.server_address[1] if self._server is not None else self.gevraagde_poort

    @property
    def url(self) -> str:
        gastheer = self.host if self.host not in ("0.0.0.0", "::") else "127.0.0.1"
        return f"http://{gastheer}:{self.poort}/status.json"

    def stop(self) -> None:
        if self._server is None:
            return
        self._server.shutdown()
        self._server.server_close()
        if self._draad is not None:
            self._draad.join(timeout=5)
            self._draad = None
        self._server = None

    def __enter__(self) -> "StatusServer":
        return self.start()

    def __exit__(self, *uitzondering) -> None:
        self.stop()


_PAGINA = """<!doctype html><html lang="nl"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="20">
<title>Werdens Media · status van deze koffer</title>
<style>
 body{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f4f7fb;color:#0f172a}
 .pagina{max-width:760px;margin:0 auto;padding:28px 20px 60px}
 .kop{display:flex;align-items:center;gap:12px;border-bottom:3px solid #2ea3f2;padding-bottom:12px}
 .kop b{letter-spacing:.06em}
 .kop small{display:block;color:#64748b;letter-spacing:.14em;font-size:11px}
 .kaart{background:#fff;border:1px solid #e3eaf4;border-radius:10px;padding:18px 20px;margin-top:18px}
 h1{font-size:24px;margin:22px 0 6px}
 dl{display:grid;grid-template-columns:190px 1fr;gap:6px 14px;margin:0}
 dt{color:#64748b}
 dd{margin:0;font-weight:600}
 .rust{color:#16794b}.let-op{color:#8a5a00}.fout{color:#b42318}
 ul{margin:8px 0 0 18px;padding:0}
</style></head><body><div class="pagina">
<div class="kop"><div><b>WERDENS MEDIA</b><small>MEDIA INGEST · KOFFERSTATUS</small></div></div>
<h1 id="titel">Status ophalen…</h1>
<p id="leeftijd" class="rust"></p>
<div class="kaart"><dl id="velden"></dl></div>
<div class="kaart"><b>Schijven</b><ul id="schijven"></ul></div>
<div class="kaart"><b>Waarschuwingen</b><ul id="waarschuwingen"></ul></div>
<script>
function duur(s){if(s===null||s===undefined)return 'tijdstip onbekend';if(s<90)return Math.round(s)+' seconden';if(s<5400)return Math.round(s/60)+' minuten';return Math.round(s/3600)+' uur';}
async function ververs(){
  try{
    const r=await fetch('status.json',{cache:'no-store'});
    const s=await r.json();
    document.getElementById('titel').textContent=(s.machine||'Koffer')+' — '+((s.activiteit)||'rust');
    const tijd=s.tijd?new Date(s.tijd):null;
    const leeftijd=tijd?Math.max(0,(Date.now()-tijd.getTime())/1000):null;
    const el=document.getElementById('leeftijd');
    el.textContent=leeftijd===null?'Tijdstip onbekend':(leeftijd>300?'Laatste bericht '+duur(leeftijd)+' oud':'Bijgewerkt '+duur(leeftijd)+' geleden');
    el.className=leeftijd===null||leeftijd>300?'fout':'rust';
    const velden={'Versie van de software':s.versie,'Kaart':s.kaart,'Productie':s.productie,
      'Voortgang':s.voortgang&&s.voortgang.percent!==undefined?s.voortgang.percent+' procent':'',
      'Snelheid':s.voortgang&&s.voortgang.mbps?s.voortgang.mbps+' MB/s':'',
      'Temperatuur':s.temperatuur?s.temperatuur+' °C':'','Bezig sinds':s.bezig_seconden?duur(s.bezig_seconden):''};
    document.getElementById('velden').innerHTML=Object.entries(velden).filter(([,v])=>v).map(([k,v])=>'<dt>'+k+'</dt><dd>'+v+'</dd>').join('');
    document.getElementById('schijven').innerHTML=(s.schijven||[]).map(d=>'<li>'+d.naam+': '+(d.meetbaar?d.vrij_procent+' procent vrij ('+d.oordeel+')':d.reden)+'</li>').join('')||'<li>geen schijfgegevens</li>';
    document.getElementById('waarschuwingen').innerHTML=(s.waarschuwingen||[]).map(w=>'<li>'+w+'</li>').join('')||'<li>geen</li>';
  }catch(fout){
    document.getElementById('titel').textContent='Geen antwoord van de koffer';
    document.getElementById('leeftijd').textContent=String(fout);
    document.getElementById('leeftijd').className='fout';
  }
}
ververs();setInterval(ververs,20000);
</script></div></body></html>
"""
