"""Meldingen en kanalen (500-boek 161-180).

Twintig manieren om iets te melden, in twee soorten:

* **veertien kanalen** (161-174) — sms via CheapConnect, e-mail via SMTP, Slack, Microsoft Teams,
  Telegram, Signal, WhatsApp, een bureaubladmelding, een geluidssignaal, een statuslampje, een
  webhook, een RSS-feed, een Windows-melding en een regel in het logboek;
* **zes gebeurtenissen** (175-180) — wanneer er gemeld wordt: de dagelijkse en de wekelijkse
  samenvatting, bij een fout, bij gereed, bij een volle schijf en bij inactiviteit.

De kanalen die het hier zonder sleutel of account doen (webhook, RSS, logboekregel, geluid,
bureaubladmelding) worden echt verstuurd; de kanalen die een sleutel van jou vragen (sms, SMTP,
Telegram, Slack, Teams, WhatsApp, Signal) en het statuslampje dat apparatuur vraagt, zeggen met
zoveel woorden wat er mist in plaats van te doen alsof er iets verstuurd is.

Het adres en de velden van CheapConnect komen uit hun eigen API: een POST naar
``https://account.cheapconnect.net/API/v1/sms/SendSMS`` met ``apikey``, ``from``, ``to`` en ``msg``.

Melden mag nooit de ingest laten mislukken: elke fout wordt netjes teruggegeven en in het logboek
gezet in plaats van doorgegooid. De sleutels staan in de instellingen van de app (in de
gegevensmap), nooit in de repository.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable
from xml.etree import ElementTree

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


def stuur_smtp(onderwerp: str, bericht: str, *, server: str, poort: int = 587, gebruiker: str = "",
               wachtwoord: str = "", afzender: str = "", ontvanger: str = "",
               beveiligd: bool = True, timeout: int = WEBHOOK_TIJD) -> dict:
    """Stuur een e-mail via SMTP (smtplib uit de standaardbibliotheek)."""
    if not (server and afzender and ontvanger):
        return {"verstuurd": False, "kanaal": "smtp",
                "fout": "E-mail is niet ingesteld (server, afzender of ontvanger ontbreekt)."}
    import smtplib
    from email.message import EmailMessage

    post = EmailMessage()
    post["From"] = afzender
    post["To"] = ontvanger
    post["Subject"] = onderwerp
    post.set_content(bericht)
    try:
        if int(poort) == 465:
            with smtplib.SMTP_SSL(server, int(poort), timeout=timeout) as verbinding:
                if gebruiker:
                    verbinding.login(gebruiker, wachtwoord)
                verbinding.send_message(post)
        else:
            with smtplib.SMTP(server, int(poort), timeout=timeout) as verbinding:
                verbinding.ehlo()
                if beveiligd and verbinding.has_extn("starttls"):
                    verbinding.starttls()
                    verbinding.ehlo()
                if gebruiker:
                    verbinding.login(gebruiker, wachtwoord)
                verbinding.send_message(post)
    except (OSError, ValueError, smtplib.SMTPException) as fout:
        return {"verstuurd": False, "kanaal": "smtp", "fout": f"SMTP-fout: {fout}"}
    return {"verstuurd": True, "kanaal": "smtp"}


def stuur_telegram(bericht: str, *, token: str, chat_id: str,
                   opener: Callable = urllib.request.urlopen,
                   timeout: int = WEBHOOK_TIJD) -> dict:
    """Stuur een bericht via een Telegram-bot (eigen HTTP-verzoek, geen pakket nodig)."""
    if not (token and chat_id):
        return {"verstuurd": False, "kanaal": "telegram",
                "fout": "Telegram is niet ingesteld (token of chat-id ontbreekt)."}
    adres = f"https://api.telegram.org/bot{token}/sendMessage"
    velden = urllib.parse.urlencode({"chat_id": chat_id, "text": bericht[:4000],
                                     "disable_web_page_preview": "true"}).encode("utf-8")
    status, lichaam = _open(adres, velden,
                            {"Content-Type": "application/x-www-form-urlencoded"}, timeout, opener)
    if status == 0:
        return {"verstuurd": False, "kanaal": "telegram", "fout": lichaam}
    if status >= 400:
        return {"verstuurd": False, "kanaal": "telegram", "fout": f"HTTP {status}: {lichaam[:200]}"}
    return {"verstuurd": True, "kanaal": "telegram", "antwoord": lichaam[:200]}


def stuur_push(onderwerp: str, bericht: str) -> dict:
    """Een bureaubladmelding op het systeem waarop dit draait."""
    try:
        if os.name == "nt":
            # Een ballonmelding via PowerShell; geen extra pakket nodig.
            script = (
                "Add-Type -AssemblyName System.Windows.Forms;"
                "$n=New-Object System.Windows.Forms.NotifyIcon;"
                "$n.Icon=[System.Drawing.SystemIcons]::Information;"
                "$n.BalloonTipTitle=$env:WM_TITEL;$n.BalloonTipText=$env:WM_TEKST;"
                "$n.Visible=$true;$n.ShowBalloonTip(8000);Start-Sleep -Seconds 8;$n.Dispose()"
            )
            omgeving = dict(os.environ, WM_TITEL=onderwerp[:64], WM_TEKST=bericht[:255])
            uitvoer = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                                      script],
                                     capture_output=True, text=True, timeout=30, env=omgeving,
                                     check=False)
        elif sys.platform == "darwin":
            uitvoer = subprocess.run(
                ["osascript", "-e",
                 f"display notification {json.dumps(bericht[:200])} "
                 f"with title {json.dumps(onderwerp[:80])}"],
                capture_output=True, text=True, timeout=15, check=False)
        else:
            uitvoer = subprocess.run(["notify-send", onderwerp[:80], bericht[:400]],
                                     capture_output=True, text=True, timeout=15, check=False)
    except (OSError, subprocess.SubprocessError) as fout:
        return {"verstuurd": False, "kanaal": "push",
                "fout": f"Geen bureaubladmelding mogelijk op dit systeem: {fout}"}
    if uitvoer.returncode != 0:
        return {"verstuurd": False, "kanaal": "push",
                "fout": "Melder gaf een fout terug: "
                        f"{(uitvoer.stderr or '').strip()[:200] or 'onbekend'}"}
    return {"verstuurd": True, "kanaal": "push"}


def stuur_geluid() -> dict:
    """Een piep zodra een ingest klaar is. Lukt dat niet, dan blijft het bij een belteken."""
    try:
        if os.name == "nt":
            import winsound

            winsound.MessageBeep()
            return {"verstuurd": True, "kanaal": "geluid"}
        if sys.platform == "darwin":
            subprocess.run(["osascript", "-e", "beep"], capture_output=True, timeout=10, check=False)
            return {"verstuurd": True, "kanaal": "geluid"}
        sys.stdout.write("\a")
        sys.stdout.flush()
        return {"verstuurd": True, "kanaal": "geluid", "antwoord": "belteken naar de uitvoer"}
    except (OSError, ImportError) as fout:
        return {"verstuurd": False, "kanaal": "geluid",
                "fout": f"Geen geluidssignaal mogelijk op dit systeem: {fout}"}


def stuur_rss(pad, onderwerp: str, bericht: str, *, titel: str = "Werdens Media innames",
              max_items: int = 50) -> dict:
    """Zet de melding in een RSS-feed die een eigen systeem kan uitlezen.

    Een eigen, zelfstandig bestand: geen server, geen abonnement. De laatste ``max_items``
    berichten blijven bewaard.
    """
    from pathlib import Path

    bestand = Path(pad)
    try:
        bestand.parent.mkdir(parents=True, exist_ok=True)
        if bestand.exists() and bestand.stat().st_size:
            wortel = ElementTree.fromstring(bestand.read_text(encoding="utf-8"))
            kanaal = wortel.find("channel")
        else:
            wortel = ElementTree.Element("rss", {"version": "2.0"})
            kanaal = ElementTree.SubElement(wortel, "channel")
        if kanaal is None:
            kanaal = ElementTree.SubElement(wortel, "channel")
        if kanaal.find("title") is None:
            # de titel hoort vóór de items, niet erachter
            titel_element = ElementTree.Element("title")
            titel_element.text = titel
            kanaal.insert(0, titel_element)
        item = ElementTree.Element("item")
        ElementTree.SubElement(item, "title").text = onderwerp[:200]
        ElementTree.SubElement(item, "description").text = bericht[:2000]
        ElementTree.SubElement(item, "pubDate").text = datetime.now(timezone.utc).strftime(
            "%a, %d %b %Y %H:%M:%S %z")
        # De titel hoort bovenaan te blijven staan; de nieuwste items komen daar meteen onder.
        kanaal.insert(1 if kanaal.find("title") is not None else 0, item)
        for oud in kanaal.findall("item")[int(max_items):]:
            kanaal.remove(oud)
        bestand.write_text(ElementTree.tostring(wortel, encoding="unicode"), encoding="utf-8")
    except (OSError, ElementTree.ParseError) as fout:
        return {"verstuurd": False, "kanaal": "rss", "fout": f"Feed niet bij te werken: {fout}"}
    return {"verstuurd": True, "kanaal": "rss", "antwoord": str(bestand)}


def stuur_logboek(onderwerp: str, bericht: str, *, schrijver: Callable | None = None) -> dict:
    """Alleen vastleggen, zonder bericht naar buiten.

    ``schrijver`` is de functie die het verzegelde logboek bijwerkt (``accounts``); is die er
    niet, dan is er niets om in te schrijven en zegt de uitkomst dat.
    """
    if schrijver is None:
        return {"verstuurd": False, "kanaal": "logboek",
                "fout": "Geen logboek ingesteld om in te schrijven."}
    try:
        schrijver(f"{onderwerp} — {bericht}")
    except (OSError, KeyError, ValueError) as fout:
        return {"verstuurd": False, "kanaal": "logboek",
                "fout": f"Logboek niet bij te werken: {fout}"}
    return {"verstuurd": True, "kanaal": "logboek"}


def stuur_lampje(soort: str, *, poort: str = "") -> dict:
    """Zet een statuslampje op de kast (groen bij klaar, rood bij storing).

    Dit vraagt apparatuur die hier niet staat: een seriële poort of een netwerkrelais met een eigen
    protocol. De software doet geen poging en zegt wat er nodig is, in plaats van een lampje te
    suggereren dat er niet is.
    """
    return {"verstuurd": False, "kanaal": "lampje",
            "fout": ("Een statuslampje vraagt een seriële poort of een netwerkrelais met een eigen "
                     "protocol en een kast waar dat in zit; dat is op deze machine niet aanwezig. "
                     f"Gewenst signaal: {soort}." + (f" (poort {poort})" if poort else ""))}


class Melder:
    """Stuurt meldingen volgens de instellingen van deze machine."""

    def __init__(self, settings, *, opener: Callable = urllib.request.urlopen):
        self.settings = settings
        self.opener = opener

    @property
    def methode(self) -> str:
        return str(self.settings.get("notify_method") or "uit").strip().lower()

    def actief(self) -> bool:
        return self.methode in KANAAL_SLEUTELS or self.methode == "aan"

    def heeft_kanaal(self) -> bool:
        """Of er iets te melden valt: een algemeen kanaal of een keuze per gebeurtenis."""
        return self.actief() or bool(kanaalkeuze(self.settings))

    def stuur_kanaal(self, kanaal_naam, onderwerp: str, bericht: str, *,
                     schrijver=None) -> dict:
        """Verstuur één bericht via een met naam gekozen kanaal. Faalt nooit.

        Elk kanaal dat hier niet zonder sleutel of account kan, geeft met zoveel woorden terug wat
        er mist; er wordt niets 'verstuurd' dat niet weg is.
        """
        k = kanaal(kanaal_naam)
        s = _instellingen(self.settings)
        tekst = f"{onderwerp}\n{bericht}".strip()
        naam = k.naam
        if naam == "Sms via CheapConnect":
            return stuur_sms(tekst, api_key=_waarde(s, "notify_sms_apikey"),
                             afzender=_waarde(s, "notify_sms_sender"),
                             ontvanger=_waarde(s, "notify_sms_to"), opener=self.opener)
        if naam == "E-mail via SMTP":
            return stuur_smtp(onderwerp, bericht, server=_waarde(s, "notify_smtp_server"),
                              poort=int(_waarde(s, "notify_smtp_port") or 587),
                              gebruiker=_waarde(s, "notify_smtp_user"),
                              wachtwoord=_waarde(s, "notify_smtp_password"),
                              afzender=_waarde(s, "notify_smtp_from"),
                              ontvanger=_waarde(s, "notify_smtp_to"))
        if naam in ("Slack", "Microsoft Teams", "Webhook"):
            sleutel = {"Slack": "notify_slack_webhook_url",
                       "Microsoft Teams": "notify_teams_webhook_url"}.get(naam, "")
            url = (_waarde(s, sleutel) if sleutel else "") or _waarde(s, "notify_webhook_url")
            return stuur_webhook(url, tekst, opener=self.opener)
        if naam == "Telegram":
            return stuur_telegram(tekst, token=_waarde(s, "notify_telegram_token"),
                                  chat_id=_waarde(s, "notify_telegram_chat"), opener=self.opener)
        if naam == "Signal":
            return {"verstuurd": False, "kanaal": "signal",
                    "fout": ("Signal heeft geen officiële koppeling voor software; er is een "
                             "eigen signal-cli of brug nodig. Er is niets verstuurd.")}
        if naam == "WhatsApp Business":
            return {"verstuurd": False, "kanaal": "whatsapp",
                    "fout": ("WhatsApp vraagt een Cloud API-token en een vooraf goedgekeurd "
                             "berichtsjabloon. Er is niets verstuurd.")}
        if naam in ("Pushmelding", "Windows-melding"):
            return stuur_push(onderwerp, bericht)
        if naam == "Geluidssignaal":
            return stuur_geluid()
        if naam == "Statuslampje op de kast":
            return stuur_lampje(onderwerp, poort=_waarde(s, "notify_lampje_poort"))
        if naam == "RSS-feed":
            pad = _waarde(s, "notify_rss_pad")
            if not pad:
                return {"verstuurd": False, "kanaal": "rss",
                        "fout": "Geen pad voor de RSS-feed ingesteld (notify_rss_pad)."}
            return stuur_rss(pad, onderwerp, bericht)
        if naam == "Logboekregel":
            return stuur_logboek(onderwerp, bericht, schrijver=schrijver)
        return {"verstuurd": False, "kanaal": naam,
                "fout": f"Voor {naam} is geen verzender ingericht."}

    def kanaal_voor(self, gebeurtenis_naam: str) -> str:
        """Welk kanaal hoort bij deze gebeurtenis op deze machine?

        Volgorde: de keuze per gebeurtenis (``notify_kanalen``), dan het algemene kanaal
        (``notify_method``) en anders de standaard die bij de gebeurtenis hoort.
        """
        g = gebeurtenis(gebeurtenis_naam)
        gekozen = kanaalkeuze(self.settings)
        if gekozen.get(g.sleutel):
            return str(gekozen[g.sleutel])
        if gekozen.get("standaard"):
            return str(gekozen["standaard"])
        if self.methode not in ("", "uit", "aan") and self.methode in KANAAL_SLEUTELS:
            return self.methode
        return g.standaard

    def meld(self, gebeurtenis_naam: str, *, onderwerp: str = "", bericht: str = "",
             schrijver=None) -> dict:
        """Meld één gebeurtenis via het kanaal dat ervoor gekozen is."""
        g = gebeurtenis(gebeurtenis_naam)
        if not self.actief() and not kanaalkeuze(self.settings):
            return {"verstuurd": False, "kanaal": "uit", "gebeurtenis": g.sleutel,
                    "fout": "Meldingen staan uit."}
        naam = self.kanaal_voor(g.sleutel)
        uitkomst = self.stuur_kanaal(naam, onderwerp or g.naam, bericht, schrijver=schrijver)
        uitkomst["gebeurtenis"] = g.sleutel
        return uitkomst

    def stuur(self, onderwerp: str, bericht: str) -> dict:
        """Verstuur een melding via het ingestelde kanaal; geeft terug wat er gebeurde."""
        if not self.actief():
            return {"verstuurd": False, "fout": "Meldingen staan uit.", "kanaal": "uit"}
        if self.methode in KANAAL_SLEUTELS:
            return self.stuur_kanaal(self.methode, onderwerp, bericht)
        tekst = f"{onderwerp}\n{bericht}".strip()
        return stuur_webhook(str(self.settings.get("notify_webhook_url") or ""), tekst,
                             opener=self.opener)

    def meld_mislukte_controle(self, *, kaart: str, productie: str, details: str) -> dict:
        return self.meld(
            "fout", onderwerp=f"Mislukte controle: kaart {kaart}",
            bericht=f"Productie: {productie}\n{details}\n"
                    "Zet de kaart niet weg voordat dit is uitgezocht.")

    def meld_ingest_met_fouten(self, *, kaart: str, productie: str, bestanden: int,
                               fouten: int, details: str = "") -> dict:
        return self.meld(
            "fout", onderwerp=f"Ingest met leesfouten: kaart {kaart}",
            bericht=f"Productie: {productie}\n{bestanden} bestand(en) overgezet, "
                    f"{fouten} mislukt.\n{details}")

    def meld_samenvatting(self, samenvatting: dict, *, dagelijks: bool = False) -> dict:
        """Het week- of dagoverzicht als melding (gebeurtenis 176 of 175)."""
        soort = "dagelijks" if dagelijks else "wekelijks"
        titel = "Dagoverzicht" if dagelijks else "Weekoverzicht"
        return self.meld(soort, onderwerp=f"{titel} media-inname",
                         bericht=samenvatting_tekst(samenvatting))

    def meld_gereed(self, *, kaart: str, productie: str, bestanden: int, omvang_bytes: int = 0,
                    waar: str = "") -> dict:
        """Gebeurtenis 178: een ingest is zonder fouten klaar."""
        omvang = f"{omvang_bytes / 10 ** 9:.1f} GB" if omvang_bytes else "onbekende omvang"
        regel = f"Productie: {productie}\n{bestanden} bestand(en), {omvang}"
        if waar:
            regel += f"\nStaat in: {waar}"
        return self.meld("gereed", onderwerp=f"Ingest klaar: kaart {kaart}", bericht=regel)

    def meld_volle_schijf(self, *, pad: str, vrij_bytes: int, totaal_bytes: int,
                          drempel: int = 10) -> dict:
        """Gebeurtenis 179: de vrije ruimte komt onder de drempel (in procenten)."""
        deel = (vrij_bytes / totaal_bytes * 100) if totaal_bytes else 0.0
        if deel >= drempel:
            return {"verstuurd": False, "kanaal": "uit", "gebeurtenis": "volle_schijf",
                    "fout": f"Nog {deel:.0f}% vrij, boven de drempel van {drempel}%."}
        return self.meld(
            "volle_schijf", onderwerp="Waarschuwing: de schijf loopt vol",
            bericht=f"{pad}\nNog {vrij_bytes / 10 ** 9:.1f} GB vrij van "
                    f"{totaal_bytes / 10 ** 9:.1f} GB ({deel:.0f}%).\n"
                    "Ruim op of kies een andere bestemming voordat de volgende ingest mislukt.")

    def meld_inactiviteit(self, *, kaart: str, seconden: float, laatste_bestand: str = "") -> dict:
        """Gebeurtenis 180: er gebeurt al een tijd niets tijdens een ingest."""
        regel = (f"Kaart {kaart} staat al {seconden / 60:.0f} minuten stil.\n"
                 "Dit is een vermoeden, geen bewijs: een groot bestand lezen kan lang duren.")
        if laatste_bestand:
            regel += f"\nLaatst gezien: {laatste_bestand}"
        return self.meld("inactiviteit", onderwerp=f"Ingest lijkt stil te staan: kaart {kaart}",
                         bericht=regel)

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


# --------------------------------------------------------------------------------------------
# De kanalen (161-174) en de gebeurtenissen (175-180)
# --------------------------------------------------------------------------------------------

DIRECT = "direct te gebruiken"
SLEUTEL = "vraagt een sleutel of account"
LOKAAL = "lokaal op de machine"
HARDWARE = "vraagt apparatuur"

KANAALSOORTEN = (DIRECT, SLEUTEL, LOKAAL, HARDWARE)


def _instellingen(settings):
    """De instellingen als iets met ``.get``.

    Dat mag een dict zijn of het ``SettingsStore``-object van de app; beide hebben ``.get``. Een
    onbekende vorm levert een lege verzameling op zodat een melding nooit omvalt op de instellingen.
    """
    if isinstance(settings, dict):
        return settings
    if hasattr(settings, "get"):
        return settings
    return {}


def _waarde(settings, sleutel: str, standaard: str = "") -> str:
    """Eén instelling als tekst; een ontbrekende sleutel wordt een lege tekst."""
    try:
        waarde = _instellingen(settings).get(sleutel)
    except (KeyError, TypeError):
        waarde = None
    return str(waarde or standaard)


def kanaalkeuze(settings) -> dict:
    """De kanaalkeuze per gebeurtenis, als object of als JSON-tekst in de instellingen."""
    try:
        ruw = _instellingen(settings).get("notify_kanalen")
    except (KeyError, TypeError):
        ruw = None
    if isinstance(ruw, dict):
        return dict(ruw)
    if isinstance(ruw, str) and ruw.strip():
        try:
            keuze = json.loads(ruw)
        except json.JSONDecodeError:
            return {}
        if isinstance(keuze, dict):
            return keuze
    return {}


@dataclass(frozen=True)
class Kanaal:
    optie: int
    naam: str
    soort: str
    versleuteld: bool
    nodig: str
    advies: str
    grens: str
    bron: str


KANALEN: tuple[Kanaal, ...] = (
    Kanaal(161, "Sms via CheapConnect", SLEUTEL, False,
           "een API-sleutel, een afzender van hooguit 11 letters en het nummer van de ontvanger",
           "Kort bericht op de telefoon, ook zonder internet. Werkt het best voor 'klaar' en "
           "'storing', niet voor een heel rapport.",
           "Sms is niet versleuteld op de route; zet er geen klantnamen of bestandsnamen in die "
           "vertrouwelijk zijn. Reken op ongeveer zeven cent per bericht.",
           "CheapConnect API v1 (SendSMS)"),
    Kanaal(162, "E-mail via SMTP", SLEUTEL, True,
           "server, poort, gebruikersnaam en wachtwoord (of een app-wachtwoord)",
           "Rapporten en meldingen per mail; het kanaal voor een dag- of weeksamenvatting.",
           "Gebruik poort 587 met STARTTLS of 465 met TLS; poort 25 wordt door bijna elke "
           "aanbieder geblokkeerd.",
           "RFC 6409 (berichtoverdracht), SMTP"),
    Kanaal(163, "Slack", SLEUTEL, True,
           "een inkomende webhook-URL van het kanaal",
           "Een bericht in een gedeeld kanaal; een webhook werkt zonder bot-token.",
           "Een webhook-URL is een geheim: wie hem heeft kan in het kanaal schrijven. Zet hem in "
           "de instellingen, niet in de opdrachtregel.",
           "Slack inkomende webhooks"),
    Kanaal(164, "Microsoft Teams", SLEUTEL, True,
           "een inkomende webhook-URL van het kanaal (Power Automate of de oude connector)",
           "Melding in een teamkanaal, voor ploegen die in Teams werken.",
           "Microsoft heeft de oude Office 365-connector laten vallen; een webhook via Power "
           "Automate blijft werken.",
           "Microsoft Teams inkomende webhook"),
    Kanaal(165, "Telegram", SLEUTEL, True,
           "een bot-token (van @BotFather) en de chat-id van het gesprek",
           "Melding via een bot; geen account van een derde partij nodig en werkt op elke telefoon.",
           "De bot moet eerst een bericht van jou hebben gehad, anders mag hij niet antwoorden.",
           "Telegram Bot API, sendMessage"),
    Kanaal(166, "Signal", SLEUTEL, True,
           "een eigen signal-cli of een REST-koppeling met een geregistreerd nummer",
           "Versleutelde korte melding, als je toch al Signal gebruikt.",
           "Er is geen officiële koppeling voor software; het werkt alleen via signal-cli of een "
           "eigen brug. Daarom blijft dit kanaal 'gedeeltelijk'.",
           "Signal, koppelingen van derden (geen officiële API)"),
    Kanaal(167, "WhatsApp Business", SLEUTEL, True,
           "een WhatsApp Cloud API-token, een zakelijk nummer en vooraf goedgekeurde berichten",
           "Melding naar de productie of naar de klant als die al op WhatsApp zit.",
           "Buiten een vast venster van 24 uur mag je alleen vooraf goedgekeurde sjablonen sturen. "
           "Daarom blijft dit kanaal 'gedeeltelijk'.",
           "WhatsApp Cloud API, berichtsjablonen"),
    Kanaal(168, "Pushmelding", LOKAAL, False,
           "niets; het systeem waarop de software draait moet meldingen ondersteunen",
           "Melding op het bureaublad: de goedkoopste manier om te zien dat een ingest klaar is.",
           "Op Linux vraagt dit notify-send, op Windows PowerShell en op macOS osascript; zonder "
           "grafische omgeving valt er niets te tonen.",
           "notify-send (freedesktop), Windows PowerShell, osascript"),
    Kanaal(169, "Geluidssignaal", LOKAAL, False,
           "een luidspreker of een belteken in de uitvoer",
           "Een piep zodra een ingest klaar is; handig als je niet naar het scherm kijkt.",
           "Op Windows via winsound, anders via osascript of een belteken; het volume en de "
           "stille modus bepalen of je het echt hoort.",
           "Python winsound, POSIX BEL"),
    Kanaal(170, "Statuslampje op de kast", HARDWARE, False,
           "een seriële poort of een netwerkrelais met een eigen protocol, en een kast",
           "Groen bij klaar, rood bij storing: in één oogopslag te zien vanaf een afstand.",
           "Er is geen standaard voor zulke relais; elk merk heeft een eigen protocol. Zonder die "
           "apparatuur blijft dit kanaal 'gedeeltelijk'.",
           "geen standaard (eigen protocol per relais)"),
    Kanaal(171, "Webhook", DIRECT, True,
           "alleen een URL (van eigen software of een koppelingsdienst)",
           "Een eigen systeem laten reageren: de melding gaat als tekst naar een URL die jij kiest.",
           "Wat er aan de andere kant gebeurt is niet te controleren; de melding wordt één keer "
           "verstuurd en niet opnieuw geprobeerd.",
           "HTTP POST met tekstinhoud"),
    Kanaal(172, "RSS-feed", DIRECT, False,
           "alleen een pad naar het feedbestand",
           "Status opvragen in een eigen systeem: het bestand is zelfstandig, zonder server.",
           "De feed groeit niet oneindig: de laatste vijftig berichten blijven bewaard.",
           "RSS 2.0 (RSS Advisory Board, specificatie 2.0.11)"),
    Kanaal(173, "Windows-melding", LOKAAL, False,
           "Windows 10 of 11 met PowerShell",
           "Bekende melding in het systeemvak; geen extra programma nodig.",
           "Alleen op Windows te gebruiken; op Linux en macOS is dit kanaal niet beschikbaar en "
           "zegt de software dat.",
           "Windows PowerShell, System.Windows.Forms"),
    Kanaal(174, "Logboekregel", DIRECT, True,
           "het verzegelde logboek van deze app",
           "Alles vastleggen zonder bericht naar buiten; de stilste en meest betrouwbare manier.",
           "Een logregel ziet niemand tot hij hem opzoekt; zonder samenvatting weet je niet dat er "
           "iets misging.",
           "het verzegelde logboek van deze app (zie accounts.py)"),
)

KANAAL_INDEX = {k.naam.casefold(): k for k in KANALEN}
KANAAL_NUMMER_INDEX = {k.optie: k for k in KANALEN}

# De korte namen waarop de software een kanaal aanspreekt (instellingen, opdrachtregel).
KANAAL_SLEUTELS = {
    "sms": "Sms via CheapConnect", "smtp": "E-mail via SMTP", "email": "E-mail via SMTP",
    "e-mail": "E-mail via SMTP", "slack": "Slack", "teams": "Microsoft Teams",
    "telegram": "Telegram", "signal": "Signal", "whatsapp": "WhatsApp Business",
    "push": "Pushmelding", "pushmelding": "Pushmelding", "geluid": "Geluidssignaal",
    "lampje": "Statuslampje op de kast", "webhook": "Webhook", "rss": "RSS-feed",
    "windows": "Windows-melding", "logboek": "Logboekregel",
}


def kanaal(naam: str | int) -> Kanaal:
    """Zoek een kanaal op naam, korte naam of optienummer."""
    if isinstance(naam, int) or (isinstance(naam, str) and naam.strip().isdigit()):
        nummer = int(naam)
        if nummer in KANAAL_NUMMER_INDEX:
            return KANAAL_NUMMER_INDEX[nummer]
        raise KeyError(f"Geen kanaal met nummer {nummer} (161-174).")
    sleutel = str(naam).strip().casefold()
    if sleutel in KANAAL_SLEUTELS:
        return KANAAL_INDEX[KANAAL_SLEUTELS[sleutel].casefold()]
    if sleutel in KANAAL_INDEX:
        return KANAAL_INDEX[sleutel]
    raise KeyError(f"Onbekend kanaal: {naam}. Kies uit: {', '.join(sorted(KANAAL_SLEUTELS))}.")


def kanaal_tabel() -> list[str]:
    regels = [f"{'#':>4}  {'kanaal':<26} {'soort':<26} nodig"]
    regels.append("-" * 100)
    for k in KANALEN:
        regels.append(f"{k.optie:>4}  {k.naam:<26.26} {k.soort:<26} {k.nodig[:44]}")
    return regels


def kanaal_uitleg(naam: str | int) -> list[str]:
    k = kanaal(naam)
    return [
        f"{k.naam} (optie {k.optie}, {k.soort})",
        f"  Versleuteling: {('versleuteld' if k.versleuteld else 'NIET versleuteld')}",
        f"  Nodig:         {k.nodig}",
        f"  Advies:        {k.advies}",
        f"  Let op:        {k.grens}",
        f"  Bron:          {k.bron}",
    ]


@dataclass(frozen=True)
class Gebeurtenis:
    optie: int
    naam: str
    sleutel: str
    standaard: str
    wanneer: str
    advies: str
    grens: str


GEBEURTENISSEN: tuple[Gebeurtenis, ...] = (
    Gebeurtenis(175, "Dagelijkse samenvatting", "dagelijks", "logboek",
                "één keer per dag, aan het eind van de dag",
                "Één bericht met de totalen van die dag; voorkomt dat je de hele dag naar het "
                "scherm kijkt.",
                "De eerste melding van de dag bepaalt het tijdstip; er wordt niet gewacht op een "
                "vast uur als de software dan niet draait."),
    Gebeurtenis(176, "Wekelijkse samenvatting", "wekelijks", "smtp",
                "één keer per week, aan het eind van de week",
                "Overzicht per week voor het team; hetzelfde als het weekoverzicht in history.py, "
                "maar dan verstuurd.",
                "Alleen zinnig als er ook echt iets te melden is; een lege week levert een leeg "
                "bericht op."),
    Gebeurtenis(177, "Melding bij een fout", "fout", "sms",
                "zodra een controle of ingest mislukt",
                "Alleen bericht als het misgaat: het kanaal dat je het snelst ziet is hier het "
                "beste.",
                "Een mislukte upload van een groot bestand duurt lang voordat hij opgeeft; de "
                "melding komt dus niet meteen."),
    Gebeurtenis(178, "Melding bij gereed", "gereed", "webhook",
                "zodra een ingest klaar is",
                "Alleen bericht als het gelukt is; samen met het geluidssignaal is dit de "
                "geruststelling dat het materiaal veilig staat.",
                "Bij een lange dag levert dit veel berichten op; zet er dan een samenvatting "
                "tegenover in plaats van een melding per kaart."),
    Gebeurtenis(179, "Melding bij een volle schijf", "volle_schijf", "sms",
                "zodra de vrije ruimte onder de drempel komt",
                "Waarschuwing voordat het misgaat; dit is de melding die een mislukte ingest "
                "voorkomt.",
                "De drempel is een percentage van de schijf, geen vast aantal gigabytes; een "
                "kleine systeemschijf loopt eerder vol dan een grote werkschijf."),
    Gebeurtenis(180, "Melding bij inactiviteit", "inactiviteit", "webhook",
                "als er lang niets gebeurt tijdens een ingest",
                "Bericht als er iets blijft hangen, zodat je niet op een ingest wacht die allang "
                "gestopt is.",
                "Dit is een vermoeden, geen bewijs: een groot bestand lezen kan lang duren zonder "
                "dat er iets mis is."),
)

GEBEURTENIS_INDEX = {g.sleutel: g for g in GEBEURTENISSEN}
GEBEURTENIS_NUMMER_INDEX = {g.optie: g for g in GEBEURTENISSEN}
GEBEURTENIS_ALIASSEN = {
    "dag": "dagelijks", "dagelijks": "dagelijks", "week": "wekelijks", "wekelijks": "wekelijks",
    "fout": "fout", "error": "fout", "gereed": "gereed", "klaar": "gereed", "vol": "volle_schijf",
    "volle_schijf": "volle_schijf", "schijf": "volle_schijf", "inactief": "inactiviteit",
    "inactiviteit": "inactiviteit", "hangt": "inactiviteit",
}


def gebeurtenis(naam: str | int) -> Gebeurtenis:
    if isinstance(naam, int) or (isinstance(naam, str) and naam.strip().isdigit()):
        nummer = int(naam)
        if nummer in GEBEURTENIS_NUMMER_INDEX:
            return GEBEURTENIS_NUMMER_INDEX[nummer]
        raise KeyError(f"Geen gebeurtenis met nummer {nummer} (175-180).")
    sleutel = str(naam).strip().casefold().replace("-", "_")
    sleutel = GEBEURTENIS_ALIASSEN.get(sleutel, sleutel)
    if sleutel in GEBEURTENIS_INDEX:
        return GEBEURTENIS_INDEX[sleutel]
    raise KeyError(f"Onbekende gebeurtenis: {naam}. Kies uit: "
                   f"{', '.join(g.sleutel for g in GEBEURTENISSEN)}.")


def gebeurtenis_tabel() -> list[str]:
    regels = [f"{'#':>4}  {'gebeurtenis':<26} {'sleutel':<14} {'standaardkanaal':<20} wanneer"]
    regels.append("-" * 110)
    for g in GEBEURTENISSEN:
        regels.append(f"{g.optie:>4}  {g.naam:<26.26} {g.sleutel:<14} {g.standaard:<20} "
                      f"{g.wanneer[:38]}")
    return regels


def gebeurtenis_uitleg(naam: str | int) -> list[str]:
    g = gebeurtenis(naam)
    return [
        f"{g.naam} (optie {g.optie}, sleutel '{g.sleutel}')",
        f"  Wanneer:           {g.wanneer}",
        f"  Standaardkanaal:   {g.standaard}",
        f"  Advies:            {g.advies}",
        f"  Let op:            {g.grens}",
    ]


class Inactiviteitswacht:
    """Meldt het als een ingest te lang stil blijft staan (gebeurtenis 180).

    De ingest meldt per afgerond bestand zijn voortgang. Blijft die melding uit, dan kan dat een
    groot bestand zijn of een vastgelopen lezer. Deze wacht loopt in een eigen draad, kijkt naar de
    laatste melding en stuurt **één** bericht per stilstand — niet elke ronde opnieuw, en geen
    bericht als het bij één groot bestand blijft.

    De klok is instelbaar zodat een test niet hoeft te wachten.
    """

    def __init__(self, melder: "Melder", *, kaart: str = "", drempel_seconden: float = 600,
                 interval: float = 30, melden=None, klok: Callable[[], float] = time.monotonic):
        self.melder = melder
        self.kaart = kaart
        self.drempel = float(drempel_seconden)
        self.interval = float(interval)
        self.melden = melden
        self.klok = klok
        self._laatste = klok()
        self._gemeld = False
        self._stop = threading.Event()
        self._draad: threading.Thread | None = None

    def tik(self, stand: dict | None = None) -> None:
        """De ingest leeft nog: de stilte begint opnieuw."""
        self._laatste = self.klok()
        self._gemeld = False
        if isinstance(stand, dict) and stand.get("card_id"):
            self.kaart = str(stand["card_id"])

    def stilte(self) -> float:
        return max(0.0, self.klok() - self._laatste)

    def controleer(self) -> dict | None:
        """Eén ronde: meld het als het te lang stil is; anders niets."""
        if self.drempel <= 0 or self._gemeld or self.stilte() < self.drempel:
            return None
        self._gemeld = True
        uitkomst = self.melder.meld_inactiviteit(kaart=self.kaart, seconden=self.stilte())
        if self.melden is not None:
            try:
                self.melden(uitkomst)
            except Exception:  # noqa: BLE001 - een terugmelding mag de wacht niet laten vallen
                pass
        return uitkomst

    def start(self) -> None:
        if self._draad is not None or self.drempel <= 0:
            return
        self._draad = threading.Thread(target=self._lus, name="inactiviteitswacht", daemon=True)
        self._draad.start()

    def stop(self) -> None:
        self._stop.set()
        draad, self._draad = self._draad, None
        if draad is not None:
            draad.join(timeout=2)

    def _lus(self) -> None:
        while not self._stop.wait(self.interval):
            self.controleer()
