"""Meldingen bij een mislukte controle of ingest.

Twee kanalen: een webhook (een simpele POST met de melding als tekst) en sms via
CheapConnect, de Nederlandse aanbieder die Tom gebruikt. Het adres en de velden
van CheapConnect komen uit hun eigen API: een POST naar
``https://account.cheapconnect.net/API/v1/sms/SendSMS`` met ``apikey``, ``from``,
``to`` en ``msg``.

Melden mag nooit de ingest laten mislukken: elke fout wordt netjes teruggegeven en
in het logboek gezet in plaats van doorgegooid. De sleutel en het wachtwoord staan
in de instellingen van de app (in de gegevensmap), nooit in de repository.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable

CHEAPCONNECT_URL = "https://account.cheapconnect.net/API/v1/sms/SendSMS"
WEBHOOK_TIJD = 15


def machine_naam() -> str:
    """Naam van deze machine, zodat een melding te plaatsen is."""
    try:
        import socket

        naam = socket.gethostname().strip()
    except OSError:
        naam = ""
    return naam or "onbekende machine"


def _open(url: str, data: bytes | None, headers: dict[str, str], timeout: int,
          opener: Callable) -> tuple[int, str]:
    verzoek = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with opener(verzoek, timeout=timeout) as antwoord:
            return antwoord.status, antwoord.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as fout:
        return fout.code, (fout.read().decode("utf-8", errors="replace") if fout.fp else "")
    except (urllib.error.URLError, OSError) as fout:
        return 0, f"geen verbinding: {fout}"


def _cc_uitkomst(status: int, lichaam: str) -> dict:
    """Lees het antwoord van CheapConnect; onbekende vormen worden eerlijk gemeld."""
    if status == 0:
        return {"verstuurd": False, "fout": lichaam or "geen verbinding"}
    if status >= 400:
        return {"verstuurd": False, "fout": f"HTTP {status}: {lichaam[:200]}"}
    try:
        gegevens = json.loads(lichaam)
    except json.JSONDecodeError:
        return {"verstuurd": True, "antwoord": lichaam[:200]}
    if isinstance(gegevens, dict) and "error" in gegevens:
        ruw = str(gegevens["error"])
        nummer, _, tekst = ruw.partition(":")
        if nummer.strip() in ("", "0"):
            return {"verstuurd": True, "antwoord": ruw[:200]}
        return {"verstuurd": False, "fout": tekst.strip() or ruw[:200]}
    return {"verstuurd": True, "antwoord": lichaam[:200]}


def stuur_sms(bericht: str, *, api_key: str, afzender: str, ontvanger: str,
              opener: Callable = urllib.request.urlopen, timeout: int = WEBHOOK_TIJD) -> dict:
    """Stuur één sms via CheapConnect. Geeft altijd een uitkomst terug, nooit een fout."""
    if not (api_key and afzender and ontvanger):
        return {"verstuurd": False, "fout": "Sms is niet ingesteld (sleutel, afzender of nummer ontbreekt)."}
    velden = urllib.parse.urlencode({"apikey": api_key, "from": afzender, "to": ontvanger,
                                     "msg": bericht[:480]}).encode("utf-8")
    status, lichaam = _open(CHEAPCONNECT_URL,
                            velden, {"Content-Type": "application/x-www-form-urlencoded"}, timeout, opener)
    uitkomst = _cc_uitkomst(status, lichaam)
    uitkomst["kanaal"] = "sms"
    return uitkomst


def stuur_webhook(url: str, bericht: str, *, opener: Callable = urllib.request.urlopen,
                  timeout: int = WEBHOOK_TIJD) -> dict:
    """Stuur de melding als tekst naar een webhook."""
    if not url:
        return {"verstuurd": False, "fout": "Geen webhook ingesteld.", "kanaal": "webhook"}
    status, lichaam = _open(url, bericht.encode("utf-8"),
                            {"Content-Type": "text/plain; charset=utf-8"}, timeout, opener)
    if status == 0:
        return {"verstuurd": False, "fout": lichaam, "kanaal": "webhook"}
    if status >= 400:
        return {"verstuurd": False, "fout": f"HTTP {status}: {lichaam[:200]}", "kanaal": "webhook"}
    return {"verstuurd": True, "antwoord": lichaam[:200], "kanaal": "webhook"}


class Melder:
    """Stuurt meldingen volgens de instellingen van deze machine."""

    def __init__(self, settings, *, opener: Callable = urllib.request.urlopen):
        self.settings = settings
        self.opener = opener

    @property
    def methode(self) -> str:
        return str(self.settings.get("notify_method") or "uit").strip().lower()

    def actief(self) -> bool:
        return self.methode in ("webhook", "sms")

    def stuur(self, onderwerp: str, bericht: str) -> dict:
        """Verstuur een melding; geeft terug wat er gebeurde zonder ooit te falen."""
        tekst = f"{onderwerp}\n{bericht}".strip()
        if not self.actief():
            return {"verstuurd": False, "fout": "Meldingen staan uit.", "kanaal": "uit"}
        if self.methode == "webhook":
            return stuur_webhook(str(self.settings.get("notify_webhook_url") or ""), tekst,
                                 opener=self.opener)
        return stuur_sms(tekst,
                         api_key=str(self.settings.get("notify_sms_apikey") or ""),
                         afzender=str(self.settings.get("notify_sms_sender") or ""),
                         ontvanger=str(self.settings.get("notify_sms_to") or ""),
                         opener=self.opener)

    def meld_mislukte_controle(self, *, kaart: str, productie: str, details: str) -> dict:
        return self.stuur(
            f"Mislukte controle: kaart {kaart}",
            f"Productie: {productie}\n{details}\nZet de kaart niet weg voordat dit is uitgezocht.")

    def meld_ingest_met_fouten(self, *, kaart: str, productie: str, bestanden: int,
                               fouten: int, details: str = "") -> dict:
        return self.stuur(
            f"Ingest met leesfouten: kaart {kaart}",
            f"Productie: {productie}\n{bestanden} bestand(en) overgezet, {fouten} mislukt.\n{details}")

    def meld_samenvatting(self, samenvatting: dict) -> dict:
        return self.stuur("Weekoverzicht media-inname", samenvatting_tekst(samenvatting))

    def meld_aanmelding(self, *, naam: str, rol: str, gelukt: bool, reden: str = "",
                        machine: str = "") -> dict:
        """Meld dat iemand zich aanmeldt — of dat het niet lukte.

        Een geslaagde aanmelding is alleen interessant als de beheerder dat zelf
        aanzet (``notify_on_signin``); een mislukte poging is dat wel, want dat
        kan op een verkeerd of geraden wachtwoord wijzen.
        """
        if gelukt and not self.settings.get("notify_on_signin"):
            return {"verstuurd": False, "fout": "Meldingen bij aanmelden staan uit.", "kanaal": "uit"}
        where = f"\nMachine: {machine}" if machine else ""
        if gelukt:
            return self.stuur(f"Aanmelding: {naam}",
                              f"Rol: {rol}\nAangemeld.{where}")
        return self.stuur(f"Mislukte aanmelding: {naam}",
                          f"Rol: {rol}\nReden: {reden or 'onbekend'}{where}\n"
                          "Controleer of dit klopt; bij herhaling het account tijdelijk uitzetten.")

    def meld_geweigerde_handeling(self, *, naam: str, rol: str, handeling: str,
                                  machine: str = "") -> dict:
        """Meld dat iemand iets wilde doen wat zijn rol niet mag."""
        if not self.settings.get("notify_on_denied"):
            return {"verstuurd": False, "fout": "Meldingen bij geweigerde handelingen staan uit.",
                    "kanaal": "uit"}
        where = f"\nMachine: {machine}" if machine else ""
        return self.stuur(f"Geweigerde handeling: {naam}",
                          f"Rol: {rol}\nWilde: {handeling}{where}")


def samenvatting_tekst(samenvatting: dict) -> str:
    """Korte, leesbare tekst van de wekelijkse samenvatting (voor sms of webhook)."""
    return (f"Kaarten: {samenvatting.get('cards', 0)}\n"
            f"Bestanden: {samenvatting.get('files', 0)}\n"
            f"Verwerkt: {samenvatting.get('terabytes', 0):.2f} TB\n"
            f"Mislukte controles: {samenvatting.get('failed_ingests', 0)}\n"
            f"Mislukte uploads: {samenvatting.get('failed_uploads', 0)}")
