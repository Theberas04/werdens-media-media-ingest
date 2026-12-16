"""Signalering naar buiten: melden en een lamp aansturen (500-boek 168, 170, 286).

Drie kanalen die de ingest de kast uit laten kijken, zonder dat er een bureaublad
of een venster aan te pas hoeft te komen:

* **168 Pushmelding** — een HTTP-verzoek naar een instelbaar adres. Twee vormen:
  de **ntfy**-vorm (POST met de tekst als inhoud en de titel in een kop) en de
  **algemene webhook**-vorm (POST met een klein JSON-bericht). Adres en onderwerp
  zijn altijd parameters; er staat geen adres in deze module.
* **170 Statuslampje op de kast** — een netwerkrelais dat de kleur als opdracht
  over TCP krijgt. Het opdrachtformaat staat hieronder beschreven, want elk merk
  relais heeft zijn eigen taal. De transportlaag is instelbaar zodat een test hem
  kan nabootsen. ``toestand_naar_kleur`` vertaalt de ingesttoestand naar een kleur,
  waarbij de zwaarste toestand wint als er meer dan een is.
* **286 Statuslamp** — dezelfde lamp, maar dan een die zijn kleur **niet** onthoudt:
  hij moet de kleur met een hartslag opnieuw krijgen, anders valt hij terug op uit.
  ``moet_opnieuw`` rekent op een meegegeven tijdstip of het weer tijd is, en
  ``bereikbaar`` zegt eerlijk of de lamp antwoordt.

Wat deze module **niet** kan nabootsen: er hangt in deze omgeving geen echte lamp
en er is geen netwerkrelais. De functies sturen daarom echte bytes naar het adres
dat je opgeeft; of er aan de andere kant ook werkelijk een lamp staat, is per
kanaal eerlijk aangegeven — zie ``beschrijf``.

Alles hier gebruikt alleen de standaardbibliotheek.
"""
from __future__ import annotations

import json
import socket
import time
import urllib.error
import urllib.request
from typing import Callable

#: Standaard wachttijd voor een netwerkverzoek, in seconden.
TIJDSLIMIET = 15
#: Standaardpoort van een netwerkrelais. Alleen een gemak; geef je eigen poort mee.
RELAIS_POORT = 8080
#: Hoe lang een lamp die zijn kleur niet onthoudt, zijn kleur vasthoudt.
HARTSLAG_SECONDEN = 30

# --------------------------------------------------------------------------
# De vier ingesttoestanden en de kleur die erbij hoort.
# --------------------------------------------------------------------------

#: De ingesttoestand naar de kleur van de lamp.
KLEUREN: dict[str, str] = {
    "klaar": "groen",
    "bezig": "blauw",
    "wachten": "geel",
    "storing": "rood",
}

#: Hoe zwaar een toestand weegt als er meer dan een tegelijk geldt.
#: Een storing gaat altijd voor, dan het wachten, dan het werk, dan klaar — de
#: volgorde van een verkeerslicht, zodat de lamp liegt noch verbergt.
ZWAARTE: dict[str, int] = {
    "klaar": 1,
    "bezig": 2,
    "wachten": 3,
    "storing": 4,
}

#: De kleur waarop de lamp terugvalt als hij zijn kleur niet onthoudt.
UIT = "uit"


def toestand_naar_kleur(*toestanden: str) -> str:
    """Vertaal een of meer ingesttoestanden naar één kleur.

    Geeft de zwaarste toestand de kleur. Eén toestand is genoeg; geef je er meer,
    dan wint de zwaarste (zie ``ZWAARTE``). Zonder toestand is de lamp uit.
    """
    if not toestanden:
        return UIT
    onbekend = [t for t in toestanden if t not in KLEUREN]
    if onbekend:
        raise ValueError(
            f"Onbekende toestand(en): {', '.join(onbekend)}. "
            f"Kies uit: {', '.join(sorted(KLEUREN))}."
        )
    zwaarste = max(toestanden, key=lambda t: ZWAARTE[t])
    return KLEUREN[zwaarste]


# --------------------------------------------------------------------------
# 168: Pushmelding — een HTTP-verzoek dat echt de deur uitgaat.
# --------------------------------------------------------------------------

def _http_post(url: str, inhoud: bytes, koppen: dict[str, str], *,
               opener: Callable = urllib.request.urlopen,
               timeout: int = TIJDSLIMIET) -> tuple[int, str]:
    """Doe één POST en geef (status, antwoordtekst) terug; 0 betekent: geen verbinding."""
    verzoek = urllib.request.Request(url, data=inhoud, headers=koppen, method="POST")
    try:
        with opener(verzoek, timeout=timeout) as antwoord:
            return antwoord.status, antwoord.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as fout:
        return fout.code, (fout.read().decode("utf-8", errors="replace") if fout.fp else "")
    except (urllib.error.URLError, OSError) as fout:
        return 0, f"geen verbinding: {fout}"


def stuur_ntfy(adres: str, bericht: str, *, titel: str = "Werdens Media",
               opener: Callable = urllib.request.urlopen,
               timeout: int = TIJDSLIMIET) -> dict:
    """168 — Stuur een melding in de ntfy-vorm: POST naar het adres, tekst als inhoud.

    De titel gaat mee in de ``Title``-kop, precies zoals ntfy dat verwacht. Het adres
    is een parameter en staat nergens vast; ontbreekt het, dan wordt dat gezegd.
    """
    if not adres:
        return {"verstuurd": False, "kanaal": "pushmelding", "vorm": "ntfy",
                "fout": "Geen adres opgegeven voor de pushmelding."}
    status, lichaam = _http_post(
        adres, bericht.encode("utf-8"),
        {"Content-Type": "text/plain; charset=utf-8", "Title": titel},
        opener=opener, timeout=timeout)
    if status == 0:
        return {"verstuurd": False, "kanaal": "pushmelding", "vorm": "ntfy", "fout": lichaam}
    if status >= 400:
        return {"verstuurd": False, "kanaal": "pushmelding", "vorm": "ntfy",
                "fout": f"HTTP {status}: {lichaam[:200]}"}
    return {"verstuurd": True, "kanaal": "pushmelding", "vorm": "ntfy",
            "antwoord": lichaam[:200]}


def stuur_webhook_json(adres: str, bericht: str, *, titel: str = "Werdens Media",
                       opener: Callable = urllib.request.urlopen,
                       timeout: int = TIJDSLIMIET) -> dict:
    """168 — Stuur dezelfde melding als een klein JSON-bericht naar een webhook.

    Nuttig voor eigen software die geen ntfy spreekt: het verzoek is een POST met
    ``{"titel": ..., "bericht": ...}`` als inhoud.
    """
    if not adres:
        return {"verstuurd": False, "kanaal": "pushmelding", "vorm": "json",
                "fout": "Geen adres opgegeven voor de pushmelding."}
    pakket = json.dumps({"titel": titel, "bericht": bericht}, ensure_ascii=False)
    status, lichaam = _http_post(
        adres, pakket.encode("utf-8"),
        {"Content-Type": "application/json; charset=utf-8"},
        opener=opener, timeout=timeout)
    if status == 0:
        return {"verstuurd": False, "kanaal": "pushmelding", "vorm": "json", "fout": lichaam}
    if status >= 400:
        return {"verstuurd": False, "kanaal": "pushmelding", "vorm": "json",
                "fout": f"HTTP {status}: {lichaam[:200]}"}
    return {"verstuurd": True, "kanaal": "pushmelding", "vorm": "json",
            "antwoord": lichaam[:200]}


def stuur_pushmelding(adres: str, bericht: str, *, titel: str = "Werdens Media",
                      vorm: str = "ntfy", opener: Callable = urllib.request.urlopen,
                      timeout: int = TIJDSLIMIET) -> dict:
    """168 — Het echte werk: stuur de pushmelding in de gevraagde vorm.

    ``vorm`` is ``"ntfy"`` (tekst als inhoud, titel in een kop) of ``"json"``
    (een klein JSON-bericht). Elke fout wordt netjes teruggegeven; de ingest mag
    nooit omvallen op een melding.
    """
    soort = str(vorm).strip().lower()
    if soort == "json":
        return stuur_webhook_json(adres, bericht, titel=titel, opener=opener, timeout=timeout)
    if soort == "ntfy":
        return stuur_ntfy(adres, bericht, titel=titel, opener=opener, timeout=timeout)
    return {"verstuurd": False, "kanaal": "pushmelding", "vorm": soort,
            "fout": f"Onbekende vorm '{vorm}'. Kies uit: ntfy, json."}


# --------------------------------------------------------------------------
# 170 + 286: het netwerkrelais achter de lamp.
# --------------------------------------------------------------------------

# Het opdrachtformaat van dit programma, met opzet klein en leesbaar:
#
#     {"wm_lamp": 1, "kleur": "groen"}\n
#
# één regel JSON, afgesloten met een nieuwe regel, in UTF-8 over TCP. Het veld
# ``wm_lamp`` is het teken dat dit een lampopdracht is en geen losse regel; de
# ``kleur`` is een woord uit KLEUREN of ``uit``. Wie een relais bouwt dat dit
# spreekt, hoeft alleen deze ene regel te ontleden.
LAMP_TEKEN = "wm_lamp"
LAMP_VERSIE = 1


def formaat_opdracht(kleur: str) -> bytes:
    """Zet een kleur om in de bytes die over de socket gaan (zie het formaat hierboven)."""
    regel = {LAMP_TEKEN: LAMP_VERSIE, "kleur": kleur}
    return json.dumps(regel, ensure_ascii=False).encode("utf-8") + b"\n"


def lees_opdracht(ruw: bytes) -> dict:
    """Ontleed een ontvangen lampopdracht; onbekende rommel wordt eerlijk gemeld.

    Dit is de tegenhanger van ``formaat_opdracht`` en bedoeld om te controleren wat
    er werkelijk aankwam (in een test of in een eigen relais).
    """
    tekst = ruw.decode("utf-8", errors="replace").strip()
    try:
        gegevens = json.loads(tekst)
    except json.JSONDecodeError:
        return {"geldig": False, "ruw": tekst, "fout": "Geen geldige JSON-regel."}
    if not isinstance(gegevens, dict) or gegevens.get(LAMP_TEKEN) != LAMP_VERSIE:
        return {"geldig": False, "ruw": tekst, "fout": f"Geen lampopdracht (mist '{LAMP_TEKEN}')."}
    return {"geldig": True, "kleur": gegevens.get("kleur"), "ruw": tekst}


def tcp_transport(adres: str, poort: int, opdracht: bytes, *,
                  timeout: float = TIJDSLIMIET) -> dict:
    """De standaardtransportlaag: stuur de opdracht als echte bytes over TCP.

    Een eigen transportlaag heeft dezelfde vorm — ``(adres, poort, opdracht,
    timeout=...) -> dict`` — en mag een ``OSError`` opgooien als het niet lukt.
    Zo kan een test een relais nabootsen zonder echt te verbinden.
    """
    with socket.create_connection((adres, int(poort)), timeout=timeout) as verbinding:
        verbinding.sendall(opdracht)
    return {"verzonden": True, "transport": "tcp", "bytes": len(opdracht)}


def stuur_lamp(kleur: str, *, adres: str, poort: int = RELAIS_POORT,
               transport: Callable | None = None, timeout: float = TIJDSLIMIET) -> dict:
    """170 — Het echte werk: stuur de kleur als opdracht naar het netwerkrelais.

    Adres en poort zijn parameters; de transportlaag is instelbaar zodat een test
    hem kan nabootsen. Lukt het niet, dan wordt dat met zoveel woorden gemeld en
    blijft het bij een mislukte zending in plaats van een kleur die niet aankwam.
    """
    opdracht = formaat_opdracht(kleur)
    zender = transport or tcp_transport
    try:
        uitkomst = zender(adres, int(poort), opdracht, timeout=timeout)
    except OSError as fout:
        return {"verzonden": False, "kanaal": "lamp", "kleur": kleur, "opdracht": opdracht,
                "fout": f"Geen verbinding met de lamp op {adres}:{poort}: {fout}"}
    if not isinstance(uitkomst, dict) or not uitkomst.get("verzonden"):
        return {"verzonden": False, "kanaal": "lamp", "kleur": kleur, "opdracht": opdracht,
                "fout": f"De lamp gaf geen bevestiging: {uitkomst!r}"}
    return {"verzonden": True, "kanaal": "lamp", "kleur": kleur, "opdracht": opdracht,
            **uitkomst}


# --------------------------------------------------------------------------
# 286: een lamp die zijn kleur niet onthoudt — de hartslag en de bereikbaarheid.
# --------------------------------------------------------------------------

def moet_opnieuw(laatst_gezet: float, nu: float, *, hartslag_seconden: float) -> bool:
    """286 — Is het tijd om de kleur opnieuw te sturen?

    Rekent op de twee meegegeven tijdstippen (in seconden, bijvoorbeeld uit
    ``time.monotonic()``). Is de hartslag verstreken sinds ``laatst_gezet``, dan
    moet de kleur opnieuw, anders valt de lamp terug op uit.
    """
    return (nu - laatst_gezet) >= hartslag_seconden


def kleur_op_tijdstip(laatst_gezet: float, nu: float, *, kleur: str,
                      hartslag_seconden: float) -> str:
    """286 — Welke kleur de lamp op dit moment nog toont.

    Binnen de hartslag toont hij ``kleur``; is de hartslag verstreken zonder dat
    hij opnieuw gestuurd is, dan is hij teruggevallen op uit.
    """
    return UIT if moet_opnieuw(laatst_gezet, nu, hartslag_seconden=hartslag_seconden) else kleur


def bereikbaar(adres: str, poort: int = RELAIS_POORT, *,
               timeout: float = TIJDSLIMIET) -> dict:
    """286 — Antwoordt de lamp? Een echte verbindingspoging, met een eerlijk antwoord.

    Lukt het verbinden, dan zegt de uitkomst ook met zoveel woorden dat dit alleen
    bewijst dat er *iets* op die poort luistert — niet dat er een lamp staat en niet
    dat die de opdracht uitvoert.
    """
    try:
        with socket.create_connection((adres, int(poort)), timeout=timeout):
            return {"bereikbaar": True, "adres": adres, "poort": int(poort),
                    "tekst": (f"Er luistert iets op {adres}:{poort}. Dit bewijst niet dat er "
                              "een lamp staat of dat die de opdracht uitvoert.")}
    except OSError as fout:
        return {"bereikbaar": False, "adres": adres, "poort": int(poort),
                "tekst": f"De lamp op {adres}:{poort} antwoordt niet: {fout}"}


class Statuslamp:
    """286 — Een lamp die zijn kleur niet onthoudt, met een hartslag eronder.

    De lamp houdt de kleur alleen vast zolang er binnen ``hartslag_seconden``
    opnieuw gestuurd wordt. Deze klasse onthoudt wanneer er voor het laatst
    gestuurd is, kan zeggen of het weer tijd is (``moet_opnieuw``), de kleur
    opnieuw sturen (``tik``) en eerlijk melden of de lamp antwoordt.
    """

    def __init__(self, adres: str, *, poort: int = RELAIS_POORT,
                 hartslag_seconden: float = HARTSLAG_SECONDEN,
                 transport: Callable | None = None,
                 klok: Callable[[], float] | None = None,
                 timeout: float = TIJDSLIMIET):
        self.adres = adres
        self.poort = int(poort)
        self.hartslag_seconden = float(hartslag_seconden)
        self.transport = transport
        self.timeout = timeout
        self.klok = klok or time.monotonic
        self.kleur = UIT
        self.laatst_gezet: float | None = None

    def zet(self, kleur: str, *, nu: float | None = None) -> dict:
        """Stuur de kleur nu en onthoud het tijdstip voor de hartslag."""
        uitkomst = stuur_lamp(kleur, adres=self.adres, poort=self.poort,
                              transport=self.transport, timeout=self.timeout)
        if uitkomst["verzonden"]:
            self.kleur = kleur
            self.laatst_gezet = self.klok() if nu is None else nu
        return uitkomst

    def moet_opnieuw(self, *, nu: float | None = None) -> bool:
        """Of de kleur opnieuw gestuurd moet worden (anders valt de lamp op uit)."""
        if self.laatst_gezet is None:
            return True
        moment = self.klok() if nu is None else nu
        return moet_opnieuw(self.laatst_gezet, moment, hartslag_seconden=self.hartslag_seconden)

    def toont(self, *, nu: float | None = None) -> str:
        """Welke kleur de lamp op dit moment nog toont (uit als de hartslag miste)."""
        if self.laatst_gezet is None:
            return UIT
        moment = self.klok() if nu is None else nu
        return kleur_op_tijdstip(self.laatst_gezet, moment, kleur=self.kleur,
                                 hartslag_seconden=self.hartslag_seconden)

    def tik(self, *, nu: float | None = None) -> dict:
        """De hartslag: stuur de kleur opnieuw als het tijd is; anders niets.

        Geeft terug wat er gebeurde. Is de kleur allang niet meer gestuurd, dan
        wordt de lamp eerst eerlijk op uit gezet voordat er opnieuw gekleurd wordt.
        """
        moment = self.klok() if nu is None else nu
        if not self.moet_opnieuw(nu=moment):
            return {"verzonden": False, "gedaan": "niets", "toont": self.toont(nu=moment),
                    "fout": "De hartslag is nog niet verstreken."}
        if self.laatst_gezet is not None and self.toont(nu=moment) == UIT:
            stuur_lamp(UIT, adres=self.adres, poort=self.poort, transport=self.transport,
                       timeout=self.timeout)
        uitkomst = self.zet(self.kleur, nu=moment)
        uitkomst["gedaan"] = "opnieuw" if uitkomst["verzonden"] else "mislukt"
        return uitkomst

    def bereikbaar(self) -> dict:
        """Of de lamp antwoordt (een echte verbindingspoging)."""
        return bereikbaar(self.adres, self.poort, timeout=self.timeout)


# --------------------------------------------------------------------------
# De optietabel en de beschrijving.
# --------------------------------------------------------------------------

#: (nummer, titel, functienaam van het echte werk).
OPTIES: tuple[tuple[int, str, str], ...] = (
    (168, "Pushmelding", "stuur_pushmelding"),
    (170, "Statuslampje op de kast", "stuur_lamp"),
    (286, "Statuslamp", "Statuslamp"),
)


def optie(nummer: int) -> tuple[int, str, str]:
    """Zoek een optie op nummer."""
    for rij in OPTIES:
        if rij[0] == nummer:
            return rij
    raise KeyError(f"Geen optie met nummer {nummer}. Kies uit: "
                   f"{', '.join(str(r[0]) for r in OPTIES)}.")


def tabel() -> list[str]:
    """De opties als leesbare regels."""
    regels = [f"{'#':>4}  {'titel':<26} functie"]
    regels.append("-" * 60)
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:>4}  {titel:<26} {functie}")
    return regels


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel, met wat wel en niet na te gaan is."""
    regels = ["Signalering naar buiten (500-boek 168, 170, 286)", ""]
    regels += tabel()
    regels += [
        "",
        "Kleuren van de lamp:",
        "  klaar   -> groen",
        "  bezig   -> blauw",
        "  wachten -> geel",
        "  storing -> rood   (gaat altijd voor)",
        f"  geen toestand / hartslag gemist -> {UIT}",
        "",
        "Opdrachtformaat van de lamp:",
        f'  {{"{LAMP_TEKEN}": {LAMP_VERSIE}, "kleur": "groen"}}  (één regel JSON over TCP)',
        "",
        "Wat hier wel en niet is na te gaan:",
        "  168 Pushmelding      een echt HTTP-verzoek gaat de deur uit en de aankomst is",
        "                      tegen een nagebouwde server te controleren; of het adres",
        "                      van een echte meldingsdienst is, bepaalt de aanroeper.",
        "  170 Statuslampje     de opdracht gaat als echte bytes over een socket en is tegen",
        "                      een nagebouwde relais-server te controleren; er staat hier",
        "                      geen echte lamp, dus dat de lamp ook kleurt is niet na te gaan.",
        "  286 Statuslamp       de hartslag en de bereikbaarheid zijn na te gaan; of een lamp",
        "                      zijn kleur echt vergeet, kan alleen met die lamp zelf blijken.",
    ]
    return "\n".join(regels)


#: De twee tijdstippen waarop dit bestand voor het laatst is nagekeken (niet gebruikt
#: in de logica, alleen om in een rapport te kunnen noemen waar het vandaan komt).
BRON = "eigen protocol (dit bestand), ntfy-vorm en algemene JSON-webhook"
