"""Preview en proxy's: groep EF van het zesde optieboek (opties 2661-2680).

Deze groep gaat over de vraag die direct na de ingest opkomt: *hoe kun je het
materiaal vlot bekijken en bewerken zonder telkens met de zware originelen te
sjouwen?* De proxy is het lichte werkdubbel van een clip; de preview is het beeld
dat je op de set of op afstand te zien krijgt. Elke optie hier is een echte
functie die narekent wat er met het materiaal aan de hand is en wat de volgende
stap is, in plaats van een tabel met losse tekst.

Wat de module per optie doet:

* **Resolutie en formaat** (2661, 2662, 2663, 2665, 2671): de proxyresolutie per
  gebruik bepalen, een halve-resolutie-voorvertoning, een extra lichte scrubproxy,
  de zwaardere en lichtere varianten naast elkaar, en een direct te monteren
  lichte versie.
* **Rechtstreeks kijken** (2664, 2669, 2673, 2674, 2677, 2680): of het origineel
  zonder omzetten speelt, prettig bekijken op een tablet, tijdcode en clipnaam in
  beeld, het resultaat op de set, vloeiend afspelen bij een traag netwerk, en
  kijken op afstand via een beveiligde verbinding.
* **Delen** (2666, 2667, 2679): de lichte bestanden naar een cloudlocatie, een
  beveiligde reviewlink, en een vaste referentiepreview om te delen.
* **Zichtbaarheid en kleur** (2668, 2676): een zichtbaar merkteken op het
  reviewmateriaal en het bewaren van de kleurgetrouwheid.
* **Beheer** (2667, 2672, 2678): de ruimte van de proxy's bijhouden en oude
  exemplaren opruimen, en de zware proxy's na de montage volgens beleid
  verwijderen.
* **Tijdens de inname** (2675): de proxy al tijdens het innemen maken, zodat er
  daarna niets meer te wachten is.

Hergebruik: deze module bouwt niet opnieuw wat `inname.media_preview` (groep I van
het 250-boek, 138-154) al doet. De proxycodecs (`PROXY_CODECS`), het schalen op
verhouding (`schaal_resolutie`), de proxy- en reviewtaak (`proxy_specificatie`,
`proxytaak`, `reviewversies`), het watermerk (`watermerk_specificatie`), de
tijdcode in beeld (`tijdcode_overlay`), de kleurmetagegevens (`kleurmetagegevens`)
en de inventarisatie (`inventarisatie`) komen daar vandaan en worden hier
aangeroepen, zodat er één waarheid is over wat een proxy, een watermerk en een
kleurmetagegeven betekenen.

Bewust eerlijk: de software leest geen videobeeld uit en schrijft geen proxy weg
met een codec die ze niet meelevert. Wat ze niet kan vaststellen (of de kleur
visueel klopt, of een tabel echt vloeiend speelt) meldt ze met een reden in
`NOG_NA_TE_GAAN`, in plaats van een waarde te gokken. Elke functie levert een dict
met in elk geval `nummer`, `status`, `bewijs` en `reden`, plus de eigen velden.

Alles rekent met de standaardbibliotheek; er komt geen pakket bij. Waar iets
weggeschreven of opgeruimd wordt, gebeurt dat alleen in de map die de aanroeper
aanwijst.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from inname import media_preview
from inname.media_preview import MediaFout


class PreviewFout(ValueError):
    """Een preview- of proxyhandeling die niet kan of niet zou moeten — met uitleg."""


#: Wat de software niet zelf kan vaststellen. Elke functie die zo'n feit tegenkomt
#: meldt het met de reden erbij, in plaats van een waarde te verzinnen.
NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderdeel": "Het echt wegschrijven van een proxy met een codec",
     "reden": "Het coderen van een proxy vraagt een omzettingsprogramma dat deze "
              "software niet meelevert. Wat hier wordt opgebouwd is de specificatie "
              "en de taaklijst met de echte codec, resolutie en bitrate; het "
              "daadwerkelijke transcoderen valt buiten de software."},
    {"onderdeel": "Het beeld- en kleuroordeel van een preview",
     "reden": "De software leest geen videobeeld uit; ze kan niet zien of de kleur "
              "van een proxy visueel klopt met het origineel, of een scène scherp "
              "is, of een tabel echt vloeiend speelt. De kleurgetrouwheid wordt "
              "alleen aan de aanwezige kleurmetagegevens afgemeten, niet aan het "
              "beeld zelf."},
    {"onderdeel": "Het daadwerkelijk hosten en beveiligen van een reviewlink",
     "reden": "De link en het toegangsbewijs worden hier echt samengesteld, maar "
              "het plaatsen van de preview op een server, het versleutelen van de "
              "verbinding en het intrekken van de toegang vraagt een dienst buiten "
              "deze software."},
    {"onderdeel": "Het afspelen op afstand en het bufferen op een echte speler",
     "reden": "De rekenkundige bufferduur wordt uit de bitrate en de netwerkdoorvoer "
              "berekend, maar of een speler daarmee echt zonder hapering afspeelt, "
              "hangt van de speler en het netwerk af en is niet vooraf vast te "
              "stellen."},
)


#: Het gebruik waarvoor een proxy wordt gemaakt, met de codec en de breedte die de
#: software daarbij aanhoudt. De bitrate komt uit de codec in `media_preview`.
GEBRUIKEN: dict[str, dict] = {
    "montage": {"codec": "dnxhr", "max_breedte": 1920,
                "uitleg": "direct te monteren, beetje verlies"},
    "beoordeling": {"codec": "h264", "max_breedte": 1280,
                    "uitleg": "licht bestand dat overal speelt"},
    "scrub": {"codec": "h265", "max_breedte": 960,
              "uitleg": "extra licht, om vlot door lange opnamen te spoelen"},
    "licht": {"codec": "h264", "max_breedte": 960,
              "uitleg": "allerlichtst, voor een klein scherm"},
}

#: De codecs die een gewone speler zonder omzetten aankan. Een clip met zo'n codec
#: hoeft niet eerst door een proxy heen.
DIRECTE_CODECS = ("h264", "h265")

#: Bestandsformaten die op een camerakaart horen te staan — overgenomen van
#: `media_preview` zodat er één lijst is.
MEDIA_EXTENSIES = media_preview.MEDIA_EXTENSIES


# --------------------------------------------------------------------------
# Kleine, pure helpers
# --------------------------------------------------------------------------

def _uitkomst(nummer: int, status: str, bewijs, reden: str, **extra) -> dict:
    """Bouw het vaste antwoord: nummer, status, bewijs en reden, met extra velden.

    Elke optie levert precies deze vorm, zodat een aanroeper nooit hoeft te raden
    welk veld een uitkomst draagt. ``bewijs`` is altijd een lijst met de feiten
    waarop de uitspraak steunt; ``reden`` is leeg als er niets te melden valt.
    """
    uit = {"nummer": nummer, "status": status,
           "bewijs": list(bewijs) if not isinstance(bewijs, str) else [bewijs],
           "reden": str(reden or "")}
    uit.update(extra)
    return uit


def _naam(bron) -> str:
    """De bestandsnaam van een clip die als pad of als woordenboek kan komen."""
    if isinstance(bron, dict):
        pad = str(bron.get("pad") or bron.get("naam") or "")
    else:
        pad = str(bron)
    return Path(pad).name if pad else ""


def _codec_sleutel(codec) -> str:
    """De sleutel van een codec in `media_preview.PROXY_CODECS`, of leeg bij onbekend.

    Gebruikt de aliaslijst van `media_preview`, zodat 'avc' en 'H.264' hetzelfde
    betekenen. Onbekend levert een lege sleutel op in plaats van een fout: de
    aanroeper beslist zelf wat hij met een onbekende codec doet.
    """
    if codec is None:
        return ""
    try:
        return media_preview._vind_codec(codec)
    except MediaFout:
        return ""


def _media_bestanden(bron: str | Path) -> list[Path]:
    """Alle mediabestanden onder een map, gesorteerd; leeg als de map niet bestaat."""
    map_ = Path(bron).expanduser()
    if not map_.is_dir():
        return []
    laag = {ext.casefold() for ext in MEDIA_EXTENSIES}
    return sorted(pad for pad in map_.rglob("*")
                  if pad.is_file() and pad.suffix.casefold() in laag)


def _som_bytes(paden) -> int:
    """De gezamenlijke grootte van de bestaande bestanden in de lijst."""
    totaal = 0
    for pad in paden:
        try:
            totaal += Path(pad).stat().st_size
        except OSError:
            continue
    return totaal


# --------------------------------------------------------------------------
# 2661-2663, 2665, 2671: resolutie en formaat
# --------------------------------------------------------------------------

def proxyresolutie_kiezen(gebruik: str, *, breedte: int | None = None,
                          hoogte: int | None = None, klant: str = "") -> dict:
    """2661 — De proxyresolutie en -kwaliteit per productie instellen.

    WAT: per productie is in te stellen op welke resolutie en kwaliteit de proxy's
    worden gemaakt. De software kent per gebruik (montage, beoordeling, scrub) een
    vaste codec en breedte.

    HOE: het gekozen gebruik wordt tegen :data:`GEBRUIKEN` gehouden, waarna de
    echte specificatie met codec, resolutie en bitrate via
    :func:`media_preview.proxy_specificatie` wordt opgebouwd. Is de bronresolutie
    meegegeven, dan wordt de proxyresolutie met behoud van verhouding berekend.
    """
    sleutel = str(gebruik).strip().casefold()
    if sleutel not in GEBRUIKEN:
        raise PreviewFout("Onbekend gebruik: " + str(gebruik) + ". Kies uit: "
                          + ", ".join(sorted(GEBRUIKEN)) + ".")
    keuze = GEBRUIKEN[sleutel]
    spec = media_preview.proxy_specificatie(keuze["codec"], max_breedte=keuze["max_breedte"],
                                            breedte=breedte, hoogte=hoogte)
    return _uitkomst(2661, "bepaald",
                     [f"gebruik: {sleutel}", f"codec: {spec['codec']}",
                      f"resolutie: {spec['resolutie'][0]}x{spec['resolutie'][1]}",
                      f"bitrate: {spec['bitrate_mbps']} Mbit/s"],
                     "", gebruik=sleutel, klant=klant, specificatie=spec,
                     uitleg=keuze["uitleg"], tekst=spec["tekst"])


def halve_resolutie_preview(breedte: int, hoogte: int, *, fps: int = 25) -> dict:
    """2662 — Een lichte voorvertoning op halve resolutie.

    WAT: een lichte voorvertoning op halve resolutie maakt snel door de opnames
    bladeren mogelijk.

    HOE: de breedte en hoogte worden door twee gedeeld en met behoud van verhouding
    en op even getallen teruggeschaald via :func:`media_preview.schaal_resolutie`.
    De uitkomst is de werkelijke halve resolutie, niet een gegokte.
    """
    if breedte <= 0 or hoogte <= 0:
        raise PreviewFout("Breedte en hoogte moeten groter dan nul zijn.")
    max_breedte = max(breedte // 2, 2)
    half = media_preview.schaal_resolutie(breedte, hoogte, max_breedte)
    return _uitkomst(2662, "bepaald",
                     [f"bron: {breedte}x{hoogte}", f"halve resolutie: {half[0]}x{half[1]}",
                      f"beeldsnelheid: {fps}"],
                     "", bron_resolutie=[breedte, hoogte], resolutie=list(half),
                     helft=True,
                     tekst=(f"Voorvertoning op halve resolutie: {half[0]}x{half[1]} "
                            f"tegen {breedte}x{hoogte}."))


def snelle_scrubproxy(*, breedte: int | None = None, hoogte: int | None = None) -> dict:
    """2663 — Een extra lichte proxy zodat vlot spoelen soepel blijft.

    WAT: een extra lichte proxy zodat vlot spoelen en zoeken in een lange draaidag
    soepel blijft.

    HOE: de scrubproxy wordt met de lichtste codec van :data:`GEBRUIKEN` ('scrub',
    H.265 op 960 breed) opgebouwd via
    :func:`media_preview.proxy_specificatie`. De lage bitrate van die codec is wat
    het spoelen soepel houdt.
    """
    keuze = GEBRUIKEN["scrub"]
    spec = media_preview.proxy_specificatie(keuze["codec"], max_breedte=keuze["max_breedte"],
                                            breedte=breedte, hoogte=hoogte)
    return _uitkomst(2663, "bepaald",
                     [f"codec: {spec['codec']}", f"resolutie: {spec['resolutie'][0]}x{spec['resolutie'][1]}",
                      f"bitrate: {spec['bitrate_mbps']} Mbit/s"],
                     "", specificatie=spec,
                     tekst=("Scrubproxy: " + spec["tekst"] + " Bedoeld om vlot door lange "
                            "opnamen te spoelen."))


def meerdere_proxyformaten(gebruiken: tuple[str, ...] = ("montage", "beoordeling", "scrub")) -> dict:
    """2665 — Naast de standaardproxy ook zwaardere en lichtere varianten.

    WAT: naast één standaardproxy zijn ook zwaardere en lichtere varianten
    beschikbaar per gebruik.

    HOE: voor elk opgegeven gebruik wordt de echte specificatie uit :data:`GEBRUIKEN`
    opgebouwd via :func:`media_preview.proxy_specificatie`, met de codec, resolutie
    en bitrate erbij. Onbekende gebruiken worden overgeslagen en apart gemeld.
    """
    varianten, onbekend = [], []
    for gebruik in gebruiken:
        sleutel = str(gebruik).strip().casefold()
        if sleutel not in GEBRUIKEN:
            onbekend.append(str(gebruik))
            continue
        keuze = GEBRUIKEN[sleutel]
        spec = media_preview.proxy_specificatie(keuze["codec"], max_breedte=keuze["max_breedte"])
        varianten.append({"gebruik": sleutel, "uitleg": keuze["uitleg"],
                          "codec": spec["codec"], "resolutie": spec["resolutie"],
                          "bitrate_mbps": spec["bitrate_mbps"]})
    reden = ("Onbekende gebruiken overgeslagen: " + ", ".join(onbekend) + ".") if onbekend else ""
    return _uitkomst(2665, "bepaald" if varianten else "leeg",
                     [f"{v['gebruik']}: {v['codec']} op {v['bitrate_mbps']} Mbit/s"
                      for v in varianten],
                     reden, varianten=varianten, aantal=len(varianten), onbekend=onbekend)


def lichte_montageversie(*, breedte: int | None = None, hoogte: int | None = None,
                         max_breedte: int = 1920) -> dict:
    """2671 — Een direct te monteren lichte versie van het materiaal.

    WAT: een direct te monteren lichte versie van het materiaal voor een eerste
    ruwe cut.

    HOE: de montageproxy wordt met de montagecodec (DNxHR, beetje verlies) op de
    opgegeven maximale breedte opgebouwd via
    :func:`media_preview.proxy_specificatie`. De uitkomst is de echte specificatie
    waarmee een montagesysteem aan de slag kan.
    """
    spec = media_preview.proxy_specificatie("dnxhr", max_breedte=max_breedte,
                                            breedte=breedte, hoogte=hoogte)
    return _uitkomst(2671, "bepaald",
                     [f"codec: {spec['codec']}", f"container: {spec['container']}",
                      f"resolutie: {spec['resolutie'][0]}x{spec['resolutie'][1]}"],
                     "", specificatie=spec,
                     tekst=("Lichte montageversie: " + spec["tekst"] + " Geschikt voor de "
                            "eerste ruwe cut."))


# --------------------------------------------------------------------------
# 2664, 2669, 2673, 2674, 2677, 2680: rechtstreeks kijken
# --------------------------------------------------------------------------

def preview_zonder_omzetten(clips: list[dict], *, directe_codecs: tuple[str, ...] = DIRECTE_CODECS) -> dict:
    """2664 — Waar het kan het origineel direct afspelen, zonder een proxy.

    WAT: waar het kan wordt het origineel direct afgespeeld, zonder eerst een proxy
    te hoeven maken.

    HOE: per clip wordt de codec uit de metadata tegen de lijst met direct
    afspeelbare codecs gehouden (via de aliaslijst van `media_preview`). Is de codec
    bekend en direct afspeelbaar, dan kan het origineel spelen; is de codec bekend
    maar niet direct, dan is een proxy nodig; is de codec niet bekend, dan meldt de
    functie dat in plaats van te gokken.
    """
    directe = {_codec_sleutel(c) for c in directe_codecs}
    regels, direct, via_proxy, onbekend = [], [], [], []
    for clip in clips:
        naam = _naam(clip)
        if not naam:
            continue
        codec = clip.get("codec") if isinstance(clip, dict) else None
        sleutel = _codec_sleutel(codec)
        if not sleutel:
            toestand = "onbekend"
            onbekend.append(naam)
        elif sleutel in directe:
            toestand = "direct"
            direct.append(naam)
        else:
            toestand = "proxy nodig"
            via_proxy.append(naam)
        regels.append({"clip": naam, "codec": codec, "toestand": toestand})
    reden = ("Van " + ", ".join(onbekend) + " is de codec niet bekend; daar is niet te "
             "zeggen of het origineel direct speelt.") if onbekend else ""
    return _uitkomst(2664, "bepaald",
                     [f"{r['clip']}: {r['toestand']}" for r in regels],
                     reden, regels=regels, direct=direct, via_proxy=via_proxy,
                     onbekend=onbekend,
                     tekst=(f"{len(direct)} clip(s) spelen direct, {len(via_proxy)} vragen "
                            f"een proxy, {len(onbekend)} onbekend."))


def preview_op_tablet(breedte: int, hoogte: int, *, max_breedte: int = 1280,
                      bitrate_mbps: float = 6.0) -> dict:
    """2669 — De voorvertoning prettig bekijken op een tablet of telefoon.

    WAT: de voorvertoning is prettig te bekijken op een tablet of telefoon, ook op
    de set.

    HOE: een tablet speelt H.264 in een MP4 het soepelst. De software bouwt met
    :func:`media_preview.proxy_specificatie` een H.264-specificatie op die de
    breedte tot `max_breedte` terugschaalt en de bitrate laag houdt, zodat het
    bestand op een klein scherm vlot speelt.
    """
    spec = media_preview.proxy_specificatie("h264", breedte=breedte, hoogte=hoogte,
                                            max_breedte=max_breedte,
                                            bitrate_mbps=bitrate_mbps)
    return _uitkomst(2669, "bepaald",
                     [f"codec: {spec['codec']}", f"resolutie: {spec['resolutie'][0]}x{spec['resolutie'][1]}",
                      f"bitrate: {spec['bitrate_mbps']} Mbit/s"],
                     "", specificatie=spec,
                     tekst=("Tabletvoorvertoning in " + spec["codec"] + " op "
                            f"{spec['resolutie'][0]}x{spec['resolutie'][1]}."))


def tijdcode_in_preview(clips: list[dict], *, positie: str = "linksonder", fps: int = 25) -> dict:
    """2673 — Tijdcode en clipnaam zichtbaar in de voorvertoning.

    WAT: in de voorvertoning zijn tijdcode en clipnaam zichtbaar voor snelle
    verwijzing.

    HOE: dit is hetzelfde plan als de tijdcode-overlay uit
    :func:`media_preview.tijdcode_overlay`; die wordt hier aangeroepen zodat er één
    waarheid is over hoe de overlay eruitziet. De software leest geen beeld uit en
    brandt de tekst niet in het beeld — dat vraagt een tekenprogramma.
    """
    plan = media_preview.tijdcode_overlay(clips, positie=positie, fps=fps)
    return _uitkomst(2673, "gepland",
                     [f"positie: {positie}", f"fps: {fps}", f"overlays: {plan['aantal']}"],
                     plan["zonder_tijdcode"] and
                     ("Zonder tijdcode in de metadata: " + ", ".join(plan["zonder_tijdcode"]) + ".")
                     or "",
                     overlays=plan["overlays"], zonder_tijdcode=plan["zonder_tijdcode"],
                     uitgevoerd=False, tekst=plan["tekst"])


def voorvertoning_op_de_set(clips: list[dict], *, speler: str = "") -> dict:
    """2674 — Het resultaat van de ingest al op de set bekijken.

    WAT: het resultaat van de ingest is al op de set te bekijken zonder naar de
    montagekamer te gaan.

    HOE: de software neemt de clips met de echte namen en groottes, en zet ze klaar
    in de volgorde waarin ze op de kaart staan. Ze meldt eerlijk dat het afspelen
    zelf een speler op de set vraagt; wat hier staat is de klaargezette lijst en de
    presentatie-instellingen.
    """
    regels = []
    for clip in clips:
        naam = _naam(clip)
        if not naam:
            continue
        grootte = clip.get("grootte") if isinstance(clip, dict) else None
        regels.append({"clip": naam, "grootte": grootte})
    return _uitkomst(2674, "gepland",
                     [f"clips: {len(regels)}"] + ([f"speler: {speler}"] if speler else []),
                     "Het afspelen zelf vraagt een speler op de set; deze software "
                     "zet de lijst klaar en levert de gegevens.",
                     clips=regels, aantal=len(regels), speler=speler, uitgevoerd=False,
                     tekst=(f"{len(regels)} clip(s) klaargezet om op de set te bekijken."))


def soepele_previewbuffering(bitrate_mbps: float, *, netwerk_mbps: float,
                             blok_mb: float = 2.0) -> dict:
    """2677 — Vloeiend afspelen ook bij een langzaam netwerk.

    WAT: de voorvertoning speelt vloeiend af ook bij langzaam netwerk of een externe
    schijf.

    HOE: de bufferduur volgt uit de echte rekenkundige verhouding tussen de
    blokgrootte en de doorvoer: ``seconden = blok_mb * 8 / netwerk_mbps``. Zo weet je
    hoeveel seconden beeld vooruit te bufferen valt voordat het hapert. Of een spel
    er daarmee écht vloeiend mee speelt, hangt van de speler af en is niet vooraf
    vast te stellen.
    """
    if bitrate_mbps <= 0:
        raise PreviewFout("De bitrate moet groter dan nul zijn.")
    if netwerk_mbps <= 0:
        raise PreviewFout("De netwerkdoorvoer moet groter dan nul zijn.")
    if blok_mb <= 0:
        raise PreviewFout("De blokgrootte moet groter dan nul zijn.")
    buffer_seconden = blok_mb * 8.0 / netwerk_mbps
    houdt_bij = netwerk_mbps >= bitrate_mbps
    advies = ("De doorvoer is genoeg voor deze bitrate; bufferen van "
              f"{buffer_seconden:.2f}s per blok volstaat."
              if houdt_bij else
              "De netwerkdoorvoer is lager dan de bitrate; kies een lichtere proxy of "
              "buffer meer vooruit.")
    return _uitkomst(2677, "berekend",
                     [f"bitrate: {bitrate_mbps} Mbit/s",
                      f"netwerkdoorvoer: {netwerk_mbps} Mbit/s",
                      f"bufferduur per blok: {buffer_seconden:.2f}s"],
                     "" if houdt_bij else
                     "De netwerkdoorvoer is lager dan de bitrate; vloeiend afspelen is "
                     "niet gegarandeerd.",
                     buffer_seconden=round(buffer_seconden, 3), houdt_bij=houdt_bij,
                     advies=advies)


def preview_op_afstand(*, basis_url: str, geldig_uren: int = 72) -> dict:
    """2680 — De voorvertoning op een andere locatie bekijken.

    WAT: de voorvertoning kan op een andere locatie worden bekeken via een
    beveiligde verbinding.

    HOE: de software stelt het toegangsbewijs en de eisen voor de verbinding samen:
    een ondertekende link (via :func:`reviewlink_genereren`) met een vervaltijd, en
    de eis dat de verbinding versleuteld is. Het hosten en versleutelen zelf vraagt
    een dienst buiten deze software; dat meldt de functie.
    """
    if not str(basis_url).strip():
        raise PreviewFout("Zonder basisadres is er geen link te maken.")
    link = reviewlink_genereren("preview", basis_url=basis_url, geldig_uren=geldig_uren)
    eisen = ["versleutelde verbinding (HTTPS)", "toegangsbewijs met vervaltijd"]
    return _uitkomst(2680, "gepland",
                     [f"link: {link['link']}", f"vervalt: {link['vervalt']}"] + eisen,
                     "Het hosten en versleutelen van de verbinding vraagt een dienst "
                     "buiten deze software; hier wordt de link en de eis samengesteld.",
                     link=link["link"], vervalt=link["vervalt"], eisen=eisen,
                     tekst=("Voorvertoning op afstand via " + link["link"] + "; de "
                            "verbinding hoort versleuteld te zijn."))


# --------------------------------------------------------------------------
# 2666-2668, 2679: delen
# --------------------------------------------------------------------------

def proxy_naar_cloud(paden: list[str | Path], *, cloud_doel: str,
                     lokaal_bewaren: bool = True) -> dict:
    """2666 — De lichte bestanden naar een cloudlocatie, originelen blijven lokaal.

    WAT: de lichte bestanden gaan naar een cloudlocatie terwijl de originelen lokaal
    blijven.

    HOE: per proxy wordt het bestaande pad en zijn grootte opgezocht en naast het
    doel gezet. De software uploadt niet — dat vraagt een dienst buiten haar — maar
    levert de echte taaklijst met groottes, zodat de upload precies te volgen is.
    """
    if not str(cloud_doel).strip():
        raise PreviewFout("Zonder cloudlocatie is er geen doel om naartoe te gaan.")
    taken = []
    for pad in paden:
        p = Path(pad)
        try:
            grootte = p.stat().st_size
            bestaat = True
        except OSError:
            grootte, bestaat = None, False
        taken.append({"bron": p.as_posix(), "naam": p.name,
                      "doel": str(cloud_doel).rstrip("/") + "/" + p.name,
                      "grootte": grootte, "bestaat": bestaat})
    totaal = _som_bytes(paden)
    return _uitkomst(2666, "gepland",
                     [f"{len(taken)} bestand(en)", f"totaal: {totaal} bytes",
                      f"originelen lokaal bewaard: {lokaal_bewaren}"],
                     "Het uploaden zelf vraagt een clouddienst; deze software stelt de "
                     "taaklijst met de echte groottes samen.",
                     taken=taken, aantal=len(taken), totaal_bytes=totaal,
                     lokaal_bewaren=lokaal_bewaren, uitgevoerd=False,
                     tekst=(f"{len(taken)} proxy('s) naar {cloud_doel}; de originelen blijven "
                            "lokaal."))


def reviewlink_genereren(onderwerp: str, *, basis_url: str, geldig_uren: int = 72) -> dict:
    """2667 — Een beveiligde link naar de preview maken en delen.

    WAT: een beveiligde link naar de preview is met één handeling te maken en te
    delen.

    HOE: de software maakt een onraadbaar toegangsbewijs met `secrets.token_urlsafe`
    en zet dat achter het basisadres, met een vervaltijd vanaf nu. De link en het
    bewijs zijn echt samengesteld; het hosten en intrekken van de toegang vraagt een
    dienst buiten deze software.
    """
    if not str(basis_url).strip():
        raise PreviewFout("Zonder basisadres is er geen link te maken.")
    if geldig_uren <= 0:
        raise PreviewFout("De geldigheidsduur moet groter dan nul zijn.")
    token = secrets.token_urlsafe(16)
    link = str(basis_url).rstrip("/") + "/review/" + token
    nu = datetime.now(timezone.utc)
    vervalt = nu + timedelta(hours=geldig_uren)
    return _uitkomst(2667, "gemaakt",
                     [f"link: {link}", f"vervalt: {vervalt.isoformat()}"],
                     "Het hosten en intrekken van de toegang vraagt een dienst buiten deze "
                     "software; de link en het bewijs zijn hier wel echt gemaakt.",
                     link=link, token=token, vervalt=vervalt.isoformat(),
                     onderwerp=str(onderwerp),
                     tekst=("Reviewlink gemaakt voor '" + str(onderwerp) + "', geldig tot "
                            + vervalt.isoformat() + "."))


def referentiepreview_delen(bron: str | Path, *, klant: str = "") -> dict:
    """2679 — Een vaste referentieversie van de preview delen.

    WAT: een vaste referentieversie van de preview is te delen met de klant of de
    eindregie.

    HOE: de map met de referentiepreview wordt doorlopen via
    :func:`media_preview.inventarisatie` met de sha-256 erbij. Zo ontstaat een vaste
    vingerafdruk per bestand: iedereen die de preview ontvangt kan narekenen dat
    het om precies hetzelfde materiaal gaat.
    """
    map_ = Path(bron).expanduser()
    if not map_.is_dir():
        raise PreviewFout("Geen bestaande map: " + map_.as_posix())
    lijst = media_preview.inventarisatie(map_, met_hash=True)
    manifest = {"klant": klant, "map": map_.as_posix(),
                "bestanden": [{"naam": c["naam"], "sha256": c.get("sha256"),
                               "grootte": c["grootte"]} for c in lijst["clips"]]}
    return _uitkomst(2679, "vastgelegd",
                     [f"bestanden: {lijst['aantal']}", f"totaal: {lijst['totaal_bytes']} bytes"],
                     "" if lijst["aantal"] else
                     "Geen mediabestanden gevonden; er valt geen referentie vast te leggen.",
                     klant=klant, manifest=manifest, aantal=lijst["aantal"],
                     tekst=(f"Referentiepreview met {lijst['aantal']} bestand(en) en hun "
                            "sha-256 vastgelegd om te delen."))


def watermerk_op_preview(tekst: str, *, positie: str = "rechtsonder",
                         dekking: float = 0.5) -> dict:
    """2668 — Een zichtbaar merkteken op het reviewmateriaal.

    WAT: het reviewmateriaal krijgt een zichtbaar merkteken om doorsturen tegen te
    gaan.

    HOE: de specificatie komt van
    :func:`media_preview.watermerk_specificatie`: de tekst, de plek en hoe sterk het
    merkteken doorkomt. Het aanbrengen op het beeld zelf vraagt een tekenprogramma
    dat de software niet meelevert; de specificatie is wel echt.
    """
    spec = media_preview.watermerk_specificatie(tekst, positie=positie, dekking=dekking)
    return _uitkomst(2668, "bepaald",
                     [f"tekst: {spec['tekst']}", f"positie: {spec['positie']}",
                      f"dekking: {spec['dekking']}"],
                     "Het aanbrengen op het beeld vraagt een tekenprogramma dat de software "
                     "niet meelevert; de specificatie is hier wel echt samengesteld.",
                     specificatie=spec, uitgevoerd=False, tekst=spec["tekst_uitleg"])


# --------------------------------------------------------------------------
# 2670, 2672, 2675, 2676, 2678: groeperen en beheren
# --------------------------------------------------------------------------

def proxies_per_scene(clips: list[dict]) -> dict:
    """2670 — Proxies per scène groeperen zodat je per opnameonderdeel terugkijkt.

    WAT: proxies worden per scène gegroepeerd zodat je per opnameonderdeel kunt
    terugkijken.

    HOE: de software groepeert de clips op de scène die in de metadata staat. Per
    scène komt er één groep met de clips erin; clips zonder scène worden apart
    gemeld in plaats van stil weg te vallen.
    """
    per_scene: dict[str, list[str]] = {}
    zonder_scene = []
    for clip in clips:
        naam = _naam(clip)
        scene = ""
        if isinstance(clip, dict):
            scene = str(clip.get("scène") or clip.get("scene") or "").strip()
        if not naam:
            continue
        if scene:
            per_scene.setdefault(scene, []).append(naam)
        else:
            zonder_scene.append(naam)
    groepen = [{"scène": scene, "clips": clips_van_scene, "aantal": len(clips_van_scene)}
               for scene, clips_van_scene in sorted(per_scene.items())]
    return _uitkomst(2670, "gegroepeerd",
                     [f"{g['scène']}: {g['aantal']} clip(s)" for g in groepen],
                     ("Zonder scène in de metadata: " + ", ".join(zonder_scene) + ".")
                     if zonder_scene else "",
                     groepen=groepen, aantal_groepen=len(groepen), zonder_scene=zonder_scene)


def proxycache_beheren(cache_map: str | Path, *, max_leeftijd_dagen: float = 30.0,
                       opruimen: bool = False) -> dict:
    """2672 — Bijhouden hoeveel ruimte de proxy's innemen en oude exemplaren opruimen.

    WAT: de software houdt bij hoeveel ruimte de proxy's innemen en ruimt oude
    exemplaren op.

    HOE: de cachemap wordt doorlopen; per proxy wordt de grootte en de leeftijd
    (uit de laatste wijziging) gemeten. Wat ouder is dan `max_leeftijd_dagen` komt
    op de opruimlijst. Met `opruimen=True` worden die bestanden ook echt verwijderd,
    en wordt de vrijgekomen ruimte gemeld.
    """
    cache = Path(cache_map).expanduser()
    if not cache.is_dir():
        raise PreviewFout("Geen bestaande cachemap: " + cache.as_posix())
    nu = time.time()
    drempel = max(float(max_leeftijd_dagen), 0.0) * 86400.0
    posten, oud, totaal, vrijgemaakt = [], [], 0, 0
    for pad in sorted(cache.rglob("*")):
        if not pad.is_file():
            continue
        try:
            stat = pad.stat()
        except OSError:
            continue
        totaal += stat.st_size
        leeftijd = (nu - stat.st_mtime) / 86400.0
        is_oud = (nu - stat.st_mtime) > drempel
        posten.append({"naam": pad.name, "pad": pad.as_posix(), "grootte": stat.st_size,
                       "leeftijd_dagen": round(leeftijd, 1), "oud": is_oud})
        if is_oud:
            oud.append(pad)
            if opruimen:
                try:
                    omvang = pad.stat().st_size
                    pad.unlink()
                    vrijgemaakt += omvang
                except OSError:
                    pass
    reden = "" if opruimen else ("Opruimen staat uit; " + str(len(oud)) + " bestand(en) "
                                 "komen in aanmerking." if oud else "")
    return _uitkomst(2672, "beheerd",
                     [f"bestanden: {len(posten)}", f"totaal: {totaal} bytes",
                      f"te oud: {len(oud)}", f"opgeruimd: {opruimen}"],
                     "Opruimen staat uit; de oude exemplaren zijn wel aangewezen."
                     if (oud and not opruimen) else "",
                     posten=posten, totaal_bytes=totaal, aantal_oud=len(oud),
                     vrijgemaakt_bytes=vrijgemaakt, opgeruimd=opruimen,
                     tekst=(f"{len(posten)} proxy('s) in de cache, {totaal} bytes; "
                            f"{len(oud)} ouder dan {max_leeftijd_dagen:g} dagen."))


def directe_proxy_bij_inname(bron_map: str | Path, *, encoder_beschikbaar: bool = False,
                             gebruik: str = "beoordeling") -> dict:
    """2675 — De proxy al tijdens het innemen maken.

    WAT: de proxy wordt al tijdens het innemen gemaakt, zodat er daarna niets meer te
    wachten is.

    HOE: de software telt de werkelijke mediabestanden onder de bronmap via
    :func:`media_preview.inventarisatie` en zet de proxytaak klaar met de
    specificatie van het gekozen gebruik. Zonder een aangesloten omzettingsprogramma
    (`encoder_beschikbaar=False`) kan het coderen niet meteen gebeuren; dat meldt de
    functie eerlijk in plaats van te doen alsof de proxy al klaar is.
    """
    if gebruik not in GEBRUIKEN:
        raise PreviewFout("Onbekend gebruik: " + str(gebruik) + ".")
    map_ = Path(bron_map).expanduser()
    if not map_.is_dir():
        raise PreviewFout("Geen bestaande bronmap: " + map_.as_posix())
    lijst = media_preview.inventarisatie(map_)
    keuze = GEBRUIKEN[gebruik]
    spec = media_preview.proxy_specificatie(keuze["codec"], max_breedte=keuze["max_breedte"])
    status = "gepland"
    reden = ""
    if not encoder_beschikbaar:
        reden = ("Er is geen omzettingsprogramma aangesloten; het coderen tijdens de "
                 "inname kan nu niet gebeuren. De taak staat klaar.")
    return _uitkomst(2675, status,
                     [f"clips: {lijst['aantal']}", f"gebruik: {gebruik}",
                      f"codec: {spec['codec']}", f"encoder aanwezig: {encoder_beschikbaar}"],
                     reden, aantal=lijst["aantal"], gebruik=gebruik, specificatie=spec,
                     encoder_beschikbaar=encoder_beschikbaar, uitgevoerd=False,
                     tekst=(f"Directe proxy bij inname: {lijst['aantal']} clip(s) tijdens het "
                            "innemen te coderen naar " + spec["codec"] + "."))


def proxykleur_behouden(clips: list) -> dict:
    """2676 — De lichte versie houdt de kleurgetrouwheid van het origineel.

    WAT: de lichte versie houdt de kleurgetrouwheid van het origineel zo goed als
    nodig is.

    HOE: de software leest de bestandskop en zoekt de kleurbox, via
    :func:`media_preview.kleurmetagegevens`. Ontbreekt die box, dan is er geen
    aanwijzing dat de kleurgegevens kloppen en hoort de proxy de kleur niet te
    'verbeteren'. Of de kleur visueel klopt, is met het blote oog te beoordelen en
    leest de software niet uit — dat meldt ze.
    """
    plan = media_preview.kleurmetagegevens(clips)
    reden = ""
    if plan["zonder_kleurmetagegevens"]:
        reden = ("Geen kleurbox in de kop voor: "
                 + ", ".join(plan["zonder_kleurmetagegevens"])
                 + ". De proxy hoort de kleur dan niet te wijzigen.")
    return _uitkomst(2676, "gecontroleerd",
                     [f"{r['clip']}: {r['toestand']}" for r in plan["regels"]],
                     reden, regels=plan["regels"],
                     zonder_kleurmetagegevens=plan["zonder_kleurmetagegevens"],
                     tekst=(plan["tekst"] + " Of de kleur visueel klopt, leest de software "
                            "niet uit."))


def proxy_opruimen_na_montage(proxies: list[dict], *, montage_afgerond: bool,
                              bewaar_soort: tuple[str, ...] = ("review",)) -> dict:
    """2678 — Na de montage de zware proxy's volgens beleid verwijderen.

    WAT: na afronding van de montage kunnen de zware proxy's volgens beleid worden
    verwijderd.

    HOE: de software loopt de lijst met proxy's langs. Per proxy wordt op de soort
    beslist of hij weg mag: een montageproxy mag na afronding weg, een reviewversie
    wordt bewaard. Zolang de montage niet is afgerond, blijft alles staan. De
    besluiten en de vrijgekomen ruimte worden gemeld; verwijderen gebeurt alleen op
    een bestaand pad en alleen als de montage is afgerond.
    """
    besluiten, vrijgemaakt = [], 0
    for proxy in proxies:
        naam = _naam(proxy)
        if not naam:
            continue
        soort = str(proxy.get("soort") or "").strip().casefold() if isinstance(proxy, dict) else ""
        grootte = proxy.get("grootte") if isinstance(proxy, dict) else None
        pad = proxy.get("pad") if isinstance(proxy, dict) else None
        bewaren = (not montage_afgerond) or (soort in bewaar_soort)
        actie = "bewaren" if bewaren else "verwijderen"
        if not bewaren and pad:
            try:
                omvang = Path(pad).stat().st_size
                Path(pad).unlink()
                vrijgemaakt += omvang
            except OSError:
                actie = "verwijderen mislukt"
        besluiten.append({"clip": naam, "soort": soort, "actie": actie})
    return _uitkomst(2678, "beheerd",
                     [f"{b['clip']}: {b['actie']}" for b in besluiten],
                     "" if montage_afgerond else
                     "De montage is nog niet afgerond; alle proxy's blijven staan.",
                     besluiten=besluiten, vrijgemaakt_bytes=vrijgemaakt,
                     montage_afgerond=montage_afgerond,
                     tekst=(f"Na de montage: {sum(1 for b in besluiten if b['actie'] == 'verwijderen')} "
                            f"proxy('s) op te ruimen, {vrijgemaakt} bytes vrijgemaakt."))


# --------------------------------------------------------------------------
# Overzicht
# --------------------------------------------------------------------------

#: De twintig opties van groep EF: (nummer, titel, functie die het echte werk doet).
OPTIES = (
    (2661, "Proxyresolutie kiezen", "proxyresolutie_kiezen"),
    (2662, "Halve resolutie preview", "halve_resolutie_preview"),
    (2663, "Snelle scrubproxy", "snelle_scrubproxy"),
    (2664, "Preview zonder omzetten", "preview_zonder_omzetten"),
    (2665, "Meerdere proxyformaten", "meerdere_proxyformaten"),
    (2666, "Proxy naar de cloud zetten", "proxy_naar_cloud"),
    (2667, "Reviewlink genereren", "reviewlink_genereren"),
    (2668, "Watermerk op de preview", "watermerk_op_preview"),
    (2669, "Preview op een tablet", "preview_op_tablet"),
    (2670, "Proxies per scène", "proxies_per_scene"),
    (2671, "Lichte montageversie", "lichte_montageversie"),
    (2672, "Proxycache beheren", "proxycache_beheren"),
    (2673, "Tijdcode in de preview", "tijdcode_in_preview"),
    (2674, "Voorvertoning op de set", "voorvertoning_op_de_set"),
    (2675, "Directe proxy bij inname", "directe_proxy_bij_inname"),
    (2676, "Proxykleur behouden", "proxykleur_behouden"),
    (2677, "Soepele previewbuffering", "soepele_previewbuffering"),
    (2678, "Proxy opruimen na montage", "proxy_opruimen_na_montage"),
    (2679, "Referentiepreview delen", "referentiepreview_delen"),
    (2680, "Preview op afstand bekijken", "preview_op_afstand"),
)


def beschrijf() -> str:
    """Een leesbare tabel van groep EF voor op de opdrachtregel."""
    regels = ["Preview en proxy's (zesde boek 2661-2680)", "",
              f"{'NR':<6}{'FUNCTIE':<32}TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:<6}{functie:<32}{titel}")
    regels += ["", "De software leest geen videobeeld en codeert geen proxy weg:",
               "wat je 'ziet' blijft de specificatie, de taaklijst en de kop van het",
               "bestand — niet de inhoud van het beeld."]
    return "\n".join(regels)
