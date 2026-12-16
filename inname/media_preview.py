"""Media verwerken en preview: groep I van het 250-boek (opties 138-154).

Deze module gaat over de vraag die na de ingest komt: *wat zit er precies in dit
materiaal, en hoe maken we er iets van dat je in één oogopslag kunt bekijken?*
Het materiaal is gecontroleerd en veilig; nu moet het leesbaar en beoordeelbaar
worden — een proxy om mee te monteren, een contactsheet om doorheen te bladeren,
een reviewversie om weg te sturen.

**Wat deze module eerlijk niet doet, en waarom.** De software leest geen
videobeeld uit. Ze kan dus niets zeggen over wat er op een beeld *staat*: wie er
in beeld is, of een scène representatief is, of het beeld scherp is. Wie dat wel
beweert, verzint het. Wat wél kan, en wat hier echt gebeurt:

* **Bestanden en mappen doorlopen**: een kaart of map uitlezen tot een lijst met
  clips, grootte en extensie (152).
* **Bestandskoppen lezen**: uit de eerste bytes van een bestand de kleur- en
  HDR-signalen halen die de container zelf wegschrijft (143, 144). De viercc's en
  de magic bytes staan in de kop; het beeld erachter niet.
* **Groottes en controlesommen berekenen**: sha-256 over een bestand, en het
  volume per extensie (152).
* **Contactsheets plannen** (141) en **thumbnails per scène plannen** (153): een
  lijst met tijdstippen en uitvoerpaden — het kijkwerk zelf vraagt een programma
  dat de software niet meelevert.
* **Een proxytaak opbouwen en wegschrijven** (138, 150): de specificatie met
  codec, resolutie en bitrate, plus de taaklijst per clip.
* **Een previewlijst samenstellen**: welke clips er in de previews horen, met de
  kandidaten voor een posterframe (142) en de koppeling met losse audio (148).

Waar iets niet kan zonder extra programmatuur — het branden van tijdcode in het
beeld (139), het normaliseren van geluid (140), het echt transcoderen (154) of het
maken van een tekstversie van het geluid (149) — zegt de functie dat met een reden
in plaats van te doen alsof. Ze levert wel het plan met de echte gegevens erin.

Alles rekent met de standaardbibliotheek; er komt geen pakket bij. Waar iets
weggeschreven wordt, gebeurt dat alleen in de map die de aanroeper aanwijst.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

# import formaatdetectie; we bouwen het rad niet opnieuw uit.
from formaten import formaten
class MediaFout(ValueError):
    """Een fout in de mediaverwerking: een onbekende codec, een ontbrekende map."""


# --------------------------------------------------------------------------
# Constanten: wat de software kent
# --------------------------------------------------------------------------

#: De mediabestandsvormen die op een camerakaart horen voor te komen.
MEDIA_EXTENSIES = (".mov", ".mp4", ".m4v", ".mxf", ".mts", ".m2ts",
                   ".r3d", ".braw", ".ari", ".arx", ".dpx", ".exr")
#: Geluidsbestandsvormen, voor het koppelen van losse audio.
AUDIO_EXTENSIES = (".wav", ".bwf", ".aif", ".aiff", ".aifc")

#: De proxycodecs die de software kent: per codec de vaste eigenschappen.
#: ``bitrate_mbps`` is de aanbevolen doorvoer bij volledige resolutie.
PROXY_CODECS: dict[str, dict] = {
    "dnxhr": {"codec": "Avid DNxHR LB", "extensie": ".mov", "container": "QuickTime",
              "bitrate_mbps": 36, "soort": "montage"},
    "dnxhr_hq": {"codec": "Avid DNxHR HQ", "extensie": ".mov", "container": "QuickTime",
                 "bitrate_mbps": 110, "soort": "montage"},
    "prores_proxy": {"codec": "Apple ProRes 422 Proxy", "extensie": ".mov",
                     "container": "QuickTime", "bitrate_mbps": 45, "soort": "montage"},
    "h264": {"codec": "H.264 / AVC", "extensie": ".mp4", "container": "MP4",
             "bitrate_mbps": 12, "soort": "beoordeling"},
    "h265": {"codec": "H.265 / HEVC", "extensie": ".mp4", "container": "MP4",
             "bitrate_mbps": 8, "soort": "beoordeling"},
}

#: Hoe iemand een codec noemt in de praktijk.
CODEC_ALIASSEN: dict[str, str] = {
    "dnxhr lb": "dnxhr", "dnxhr_lb": "dnxhr", "avid dnxhr": "dnxhr",
    "dnxhr hq": "dnxhr_hq", "dnxhr_hq": "dnxhr_hq",
    "prores": "prores_proxy", "prores proxy": "prores_proxy", "prores_proxy": "prores_proxy",
    "avc": "h264", "h.264": "h264", "hevc": "h265", "h.265": "h265",
}

#: De tijdstippen waarop de software een contactsheetmonster neerzet: van 5% tot
#: 95% van de clip, zodat het begin- en eindbeeld (vaak zwart) niet meetellen.
MONSTER_VANAF = 0.05
MONSTER_TOT = 0.95

#: Signalen in de bestandskop die op HDR wijzen. De software zoekt de bytes van de
#: transferfunctie en de kleurruimte, niet het beeld.
HDR_SIGNALEN = ("smpte2084", "arib-std-b67", "hlg", "bt2020", "hdr10", "hdr1",
                "dolbyvision", "dovi")
#: Signalen die op kleurmetagegevens wijzen: de kleurbox in de container.
KLEUR_SIGNALEN = ("colr", "nclx", "nclc", "icc_profile")
#: Zoveel van het bestand lezen we voor de kop; de kleur- en HDR-boxen staan bij
#: camerabestanden vrijwel altijd vooraan.
KOP_LENGTE = 262144

POSITIES = ("linksboven", "rechtsboven", "linksonder", "rechtsonder", "midden")

#: De zeventien opties van groep I: (nummer, titel, functie die het echte werk doet).
OPTIES = (
    (138, "Proxies op specificatie", "proxy_specificatie"),
    (139, "Tijdcode in het beeld", "tijdcode_overlay"),
    (140, "Audio-normalisatie", "audio_normalisatie"),
    (141, "Contactsheet per clip", "contactsheet_plan"),
    (142, "Posterframe kiezen", "posterframe_kandidaten"),
    (143, "Kleurmetagegevens", "kleurmetagegevens"),
    (144, "HDR-detectie", "hdr_scheiding"),
    (145, "Framerate-controle", "framerate_controle"),
    (146, "Resolutiemix", "resolutie_mix"),
    (147, "Lengtecontrole", "lengte_controle"),
    (148, "Geluid koppelen", "geluid_koppelen"),
    (149, "Transcriptie", "transcriptie_taken"),
    (150, "Reviewversies", "reviewversies"),
    (151, "Watermerk op previews", "watermerk_specificatie"),
    (152, "Inventarisatie", "inventarisatie"),
    (153, "Slimme thumbnails", "slimme_thumbnails"),
    (154, "Formaat omzetten", "formaat_omzetten"),
)


# --------------------------------------------------------------------------
# Kleine helpers
# --------------------------------------------------------------------------

def _lees_kop(pad: str | Path, lengte: int = KOP_LENGTE) -> bytes:
    """De eerste bytes van een bestand, of leeg als er niets te lezen valt."""
    try:
        with Path(pad).open("rb") as bestand:
            return bestand.read(lengte)
    except OSError:
        return b""


def _pad_van(bron) -> str:
    """Het pad van een clip die als pad of als woordenboek kan komen."""
    if isinstance(bron, dict):
        return str(bron.get("pad") or bron.get("naam") or "")
    return str(bron)


def _naam(bron) -> str:
    """De bestandsnaam van een clip die als pad of als woordenboek kan komen."""
    pad = _pad_van(bron)
    return Path(pad).name if pad else ""


def _tijdcode(seconden: float, fps: int = 25) -> str:
    """Een tijdstip als uu:mm:ss:ff op de opgegeven beeldsnelheid."""
    seconden = max(float(seconden), 0.0)
    totaal_ms = int(round(seconden * 1000))
    uren, rest = divmod(totaal_ms, 3_600_000)
    minuten, rest = divmod(rest, 60_000)
    seconde, milli = divmod(rest, 1000)
    frames = int(milli / 1000 * fps) if fps > 0 else 0
    return f"{uren:02d}:{minuten:02d}:{seconde:02d}:{frames:02d}"


def _media_bestanden(bron: str | Path, extensies: tuple[str, ...] = MEDIA_EXTENSIES) -> list[Path]:
    """Alle bestanden onder een map met een van de opgegeven extensies, gesorteerd."""
    map_ = Path(bron).expanduser()
    if not map_.is_dir():
        raise MediaFout(f"Geen bestaande map: {map_}")
    laag = {ext.casefold() for ext in extensies}
    return sorted(pad for pad in map_.rglob("*")
                  if pad.is_file() and pad.suffix.casefold() in laag)


def schaal_resolutie(breedte: int, hoogte: int, max_breedte: int) -> tuple[int, int]:
    """Schaal een resolutie terug tot de breedte past, met behoud van verhouding.

    De uitkomst valt altijd op even getallen: een codec werkt met hele blokken van
    twee pixels, en een oneven getal geeft strepen in het beeld.
    """
    if breedte <= 0 or hoogte <= 0:
        raise MediaFout("Breedte en hoogte moeten groter dan nul zijn.")
    if max_breedte <= 0:
        raise MediaFout("De maximale breedte moet groter dan nul zijn.")
    if breedte <= max_breedte:
        nieuw_breedte, nieuw_hoogte = breedte, hoogte
    else:
        factor = max_breedte / breedte
        nieuw_breedte = int(round(breedte * factor))
        nieuw_hoogte = int(round(hoogte * factor))
    nieuw_breedte -= nieuw_breedte % 2
    nieuw_hoogte -= nieuw_hoogte % 2
    return max(nieuw_breedte, 2), max(nieuw_hoogte, 2)


def _vind_codec(codec: str) -> str:
    """De sleutel van een codec in ``PROXY_CODECS``, ook bij een alias."""
    sleutel = str(codec).strip().casefold()
    if sleutel in PROXY_CODECS:
        return sleutel
    if sleutel in CODEC_ALIASSEN:
        return CODEC_ALIASSEN[sleutel]
    raise MediaFout(f"Onbekende codec: {codec}. Bekend: " + ", ".join(sorted(PROXY_CODECS)))


# --------------------------------------------------------------------------
# 138, 150: proxy's en reviewversies
# --------------------------------------------------------------------------

def proxy_specificatie(codec: str = "dnxhr", *, max_breedte: int = 1920,
                       breedte: int | None = None, hoogte: int | None = None,
                       bitrate_mbps: float | None = None) -> dict:
    """138 — De vaste proxy-instellingen: codec, resolutie en bitrate per klant.

    Geef je de bronresolutie mee (``breedte`` en ``hoogte``), dan rekent de software
    de proxyresolutie uit met behoud van verhouding; anders geldt alleen de maximale
    breedte. De bitrate komt uit de codec als je hem niet zelf opgeeft.
    """
    sleutel = _vind_codec(codec)
    eigenschappen = PROXY_CODECS[sleutel]
    if breedte is not None and hoogte is not None:
        res_breedte, res_hoogte = schaal_resolutie(breedte, hoogte, max_breedte)
        bron = f"{breedte}x{hoogte}"
    else:
        res_breedte, res_hoogte = max_breedte, 0
        bron = "onbekend"
    doorvoer = float(bitrate_mbps) if bitrate_mbps is not None else float(eigenschappen["bitrate_mbps"])
    if doorvoer <= 0:
        raise MediaFout("De bitrate moet groter dan nul zijn.")
    return {
        "codec": eigenschappen["codec"],
        "sleutel": sleutel,
        "extensie": eigenschappen["extensie"],
        "container": eigenschappen["container"],
        "soort": eigenschappen["soort"],
        "resolutie": [res_breedte, res_hoogte],
        "max_breedte": max_breedte,
        "bitrate_mbps": round(doorvoer, 1),
        "bron_resolutie": bron,
        "tekst": (f"Proxy in {eigenschappen['codec']} ({eigenschappen['container']}), "
                  f"{res_breedte}x{res_hoogte} op {doorvoer:.0f} Mbit/s."),
    }


def proxytaak(bron: str | Path, doel: str | Path, *, specificatie: dict | None = None,
              klant: str = "") -> dict:
    """138 — Bouw de proxytaak uit de kaart op en schrijf hem weg.

    De taak is één regel per clip met het bronpad en waar de proxy hoort te komen.
    Er wordt **niets gecodeerd**: dat vraagt een omzettingsprogramma dat de software
    niet meelevert. Wat hier staat is de taaklijst, geschreven in de map die je
    aanwijst.
    """
    spec = specificatie or proxy_specificatie()
    bron_map = Path(bron).expanduser()
    doel_map = Path(doel).expanduser()
    if not bron_map.is_dir():
        raise MediaFout(f"Geen bestaande bronmap: {bron_map}")
    if not doel_map.is_dir():
        raise MediaFout(f"Geen bestaande doelmap: {doel_map}")
    extensie = spec.get("extensie", ".mov")
    taken = []
    for pad in _media_bestanden(bron_map):
        uit_naam = pad.stem + extensie
        taken.append({"bron": str(pad), "relatief": str(pad.relative_to(bron_map)).replace("\\", "/"),
                      "doel": str(doel_map / uit_naam), "codec": spec["codec"]})
    taak = {"klant": klant, "specificatie": spec, "aantal": len(taken), "taken": taken,
            "uitgevoerd": False,
            "tekst": ("De proxytaak is opgebouwd maar niet uitgevoerd; het coderen gebeurt met "
                      "een omzettingsprogramma buiten deze software.")}
    uit_pad = doel_map / "proxytaak.json"
    uit_pad.write_text(json.dumps(taak, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    taak["geschreven"] = str(uit_pad)
    return taak


def reviewversies(clips: list[dict], doel: str | Path, *, max_breedte: int = 1280,
                  bitrate_mbps: float | None = 6.0, klant: str = "") -> dict:
    """150 — Lichte bestanden voor beoordeling op afstand, met de taaklijst erbij.

    Een reviewversie is een kleinere proxy in een codec die ook op een laptop of een
    telefoon speelt. De software stelt de specificatie samen en schrijft de taaklijst;
    het encoderen zelf vraagt een omzettingsprogramma dat er niet is.
    """
    spec = proxy_specificatie("h264", max_breedte=max_breedte, bitrate_mbps=bitrate_mbps)
    doel_map = Path(doel).expanduser()
    if not doel_map.is_dir():
        raise MediaFout(f"Geen bestaande doelmap: {doel_map}")
    taken = []
    for clip in clips:
        naam = _naam(clip)
        if not naam:
            continue
        sleutel = Path(naam).stem
        taken.append({"clip": naam, "uit": str(doel_map / (sleutel + "_review.mp4")),
                      "codec": spec["codec"], "max_breedte": max_breedte})
    verslag = {"klant": klant, "specificatie": spec, "aantal": len(taken), "taken": taken,
               "uitgevoerd": False,
               "tekst": ("De reviewversies zijn gepland met tijdcode-vrij beeld; het encoderen "
                         "vraagt een omzettingsprogramma dat buiten deze software valt.")}
    uit_pad = doel_map / "reviewversie.json"
    uit_pad.write_text(json.dumps(verslag, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    verslag["geschreven"] = str(uit_pad)
    return verslag


# --------------------------------------------------------------------------
# 139, 151: merkteken en tijdcode in het beeld
# --------------------------------------------------------------------------

def tijdcode_overlay(clips: list[dict], *, positie: str = "linksonder", fps: int = 25) -> dict:
    """139 — Zet tijdcode en clipnaam vast als plan voor in het beeld van de preview.

    De software leest geen beeld uit en brandt ook geen tekst in een beeld: dat vraagt
    een tekenprogramma dat de media doorloopt. Wat hier wél uitkomt is het plan met de
    echte gegevens per clip — de clipnaam en de begintijdcode uit de metadata. Zonder
    tijdcode in de clip zegt de functie dat, in plaats van er een te verzinnen.
    """
    if positie not in POSITIES:
        raise MediaFout(f"Onbekende positie: {positie}. Kies uit: " + ", ".join(POSITIES))
    regels, zonder_tijdcode = [], []
    for clip in clips:
        naam = _naam(clip)
        if not naam:
            continue
        begin = str(clip.get("tijdcode", "")).strip() if isinstance(clip, dict) else ""
        if not begin:
            zonder_tijdcode.append(naam)
        regels.append({"clip": naam, "tekst": f"{naam}  {begin or '(geen tijdcode)'}",
                       "positie": positie})
    return {
        "positie": positie,
        "fps": fps,
        "aantal": len(regels),
        "overlays": regels,
        "zonder_tijdcode": zonder_tijdcode,
        "uitgevoerd": False,
        "tekst": ("De overlay is beschreven maar niet in het beeld gebrand; dat vraagt een "
                  "tekenprogramma dat de software niet meelevert."),
    }


def watermerk_specificatie(tekst: str, *, positie: str = "rechtsonder", dekking: float = 0.5) -> dict:
    """151 — Een zichtbaar merkteken op reviewmateriaal, als vaste specificatie.

    De specificatie is echt: de tekst, de plek en hoe sterk het merkteken doorkomt.
    Het aanbrengen op het beeld zelf gebeurt niet — dat vraagt een tekenprogramma.
    """
    if positie not in POSITIES:
        raise MediaFout(f"Onbekende positie: {positie}. Kies uit: " + ", ".join(POSITIES))
    if not 0.0 <= dekking <= 1.0:
        raise MediaFout("De dekking hoort tussen 0 en 1 te liggen.")
    if not str(tekst).strip():
        raise MediaFout("Een watermerk zonder tekst heeft geen zin.")
    return {
        "tekst": str(tekst).strip(),
        "positie": positie,
        "dekking": round(float(dekking), 2),
        "uitgevoerd": False,
        "tekst_uitleg": (f"Watermerk '{tekst}' {positie} op {dekking * 100:.0f}%; aanbrengen op "
                         f"het beeld vraagt een tekenprogramma dat er niet is."),
    }


# --------------------------------------------------------------------------
# 140, 149: geluid
# --------------------------------------------------------------------------

def audio_normalisatie(clips: list[dict], *, doel_lufs: float = -23.0) -> dict:
    """140 — Geluid op één vast niveau voor de previews, als plan met de echte cijfers.

    Is van een clip het gemeten niveau bekend (``lufs`` in de metadata), dan rekent de
    software de aanpassing uit. Het meten en het aanpassen van het geluid zelf gebeurt
    hier niet: dat vraagt een audiowerktuig dat de media doorloopt.
    """
    regels = []
    for clip in clips:
        naam = _naam(clip)
        if not naam:
            continue
        gemeten = clip.get("lufs") if isinstance(clip, dict) else None
        if isinstance(gemeten, (int, float)):
            winst = round(float(doel_lufs) - float(gemeten), 1)
            regels.append({"clip": naam, "gemeten_lufs": float(gemeten), "winst_db": winst})
        else:
            regels.append({"clip": naam, "gemeten_lufs": None, "winst_db": None})
    onbekend = [r["clip"] for r in regels if r["winst_db"] is None]
    return {
        "doel_lufs": float(doel_lufs),
        "aantal": len(regels),
        "regels": regels,
        "onbekend": onbekend,
        "uitgevoerd": False,
        "tekst": ("De aanpassing per clip is uitgerekend waar het gemeten niveau bekend was; "
                  "het meten en aanpassen zelf vraagt audiowerktuig dat er niet is."),
    }


def geluid_koppelen(clips: list[dict], audiobestanden: list[str | Path]) -> dict:
    """148 — Koppel losse audio aan de juiste clip, op basis van de bestandsnaam.

    Een externe recorder levert bestanden waarvan de naam overeenkomt met die van de
    clip (soms met een eigen voor- of achtervoegsel). De software vergelijkt de
    gestandaardiseerde naam en koppelt wat bij elkaar hoort; wat overblijft, wordt
    apart gemeld in plaats van stil te verdwijnen.
    """
    def kern(naam: str) -> str:
        # Alles behalve letters en cijfers eruit, en in kleine letters: dan vallen
        # verschillen in streepjes, spaties en hoofdletters weg.
        return "".join(teken for teken in naam.casefold() if teken.isalnum())

    clip_kaart = {}
    for clip in clips:
        naam = _naam(clip)
        if naam:
            clip_kaart[kern(Path(naam).stem)] = naam
    koppelingen, rest = [], []
    for audio in audiobestanden:
        audio_naam = Path(audio).name
        sleutel = kern(Path(audio_naam).stem)
        # Zoek de langste clipsleutel die in de audiosleutel voorkomt: camera's zetten
        # vaak een eigen nummer voor de naam.
        treffer = max((s for s in clip_kaart if s and (s in sleutel or sleutel in s)),
                      key=len, default="")
        if treffer:
            koppelingen.append({"clip": clip_kaart[treffer], "audio": audio_naam})
        else:
            rest.append(audio_naam)
    return {
        "aantal_koppelingen": len(koppelingen),
        "koppelingen": koppelingen,
        "niet_gekoppeld": rest,
        "tekst": (f"{len(koppelingen)} audiobestand(en) gekoppeld"
                  + (f"; {len(rest)} zonder clip." if rest else ".")),
    }


def transcriptie_taken(clips: list[dict], doel: str | Path) -> dict:
    """149 — De taaklijst voor een tekstversie van het geluid.

    De software kan geen spraak omzetten in tekst: dat vraagt een spraakherkennermodel
    dat er niet is en dat ook nooit stilzwijgend zou mogen meedraaien. Wat hier staat is
    de taaklijst — welke clip, waar de tekst hoort te komen — met de eerlijke melding
    dat het transcribreren zelf buiten deze software valt.
    """
    doel_map = Path(doel).expanduser()
    if not doel_map.is_dir():
        raise MediaFout(f"Geen bestaande doelmap: {doel_map}")
    taken = []
    for clip in clips:
        naam = _naam(clip)
        if not naam:
            continue
        taken.append({"clip": naam, "uit": str(doel_map / (Path(naam).stem + ".txt"))})
    return {
        "aantal": len(taken),
        "taken": taken,
        "uitgevoerd": False,
        "tekst": ("Dit is de taaklijst; het omzetten van spraak naar tekst vraagt een "
                  "spraakherkennermodel dat deze software niet heeft."),
    }


# --------------------------------------------------------------------------
# 141-147, 153: kijken naar wat je hebt
# --------------------------------------------------------------------------

def contactsheet_plan(clip: dict | str, *, duur_seconden: float, aantal: int = 12,
                      kolommen: int = 4, fps: int = 25, werkmap: str | Path | None = None) -> dict:
    """141 — Plan meerdere frames uit één clip naast elkaar op één vel.

    De software leest geen beeld en kan dus geen frame uit een clip halen: dat vraagt
    een mediaprogramma. Wat ze wél doet is het vel plannen — even zoveel tijdstippen
    tussen 5% en 95% van de clip, met per tijdstip waar het beeldje hoort te komen en
    hoe het vel verdeeld wordt. Is de duur niet bekend, dan weigert de functie in
    plaats van tijdstippen te verzinnen.
    """
    naam = _naam(clip)
    if not naam:
        raise MediaFout("Geen clip opgegeven voor de contactsheet.")
    if duur_seconden is None or duur_seconden <= 0:
        raise MediaFout("Zonder bekende duur zijn er geen tijdstippen te plannen.")
    if aantal < 1:
        raise MediaFout("Een contactsheet heeft minstens één beeld nodig.")
    if kolommen < 1:
        raise MediaFout("Het aantal kolommen moet groter dan nul zijn.")
    sleutel = Path(naam).stem
    stap = (MONSTER_TOT - MONSTER_VANAF) / (aantal - 1) if aantal > 1 else 0.5
    beeldjes = []
    for index in range(aantal):
        deel = MONSTER_VANAF + stap * index
        tijd = duur_seconden * deel
        beeldjes.append({
            "volgnummer": index + 1,
            "deel": round(deel, 3),
            "tijdstip": _tijdcode(tijd, fps),
            "tijd_seconden": round(tijd, 3),
            "uit": f"{sleutel}_{index + 1:03d}.jpg",
        })
    rijen = (aantal + kolommen - 1) // kolommen
    plan = {
        "clip": naam,
        "duur_seconden": round(float(duur_seconden), 3),
        "aantal": aantal,
        "kolommen": kolommen,
        "rijen": rijen,
        "fps": fps,
        "beeldjes": beeldjes,
        "uitgevoerd": False,
        "tekst": ("De tijdstippen en het vel zijn gepland; het uitknippen van de beeldjes "
                  "vraagt een mediaprogramma dat er niet is."),
    }
    if werkmap is not None:
        werk = Path(werkmap).expanduser()
        if not werk.is_dir():
            raise MediaFout(f"Geen bestaande werkmap: {werk}")
        uit_pad = werk / f"{sleutel}_contactsheet.json"
        uit_pad.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        plan["geschreven"] = str(uit_pad)
    return plan


def posterframe_kandidaten(clip: dict | str, *, duur_seconden: float, fps: int = 25) -> dict:
    """142 — Kandidaat-beelden voor het posterframe van een clip.

    Welk beeld een clip goed samenvat, kun je alleen zien; de software leest geen beeld
    en kan dat dus niet beoordelen. Wat ze wél kan: een paar kandidaten aanwijzen op
    vaste plekken in de clip (10%, 50% en 90%), met het middelste als voorstel. De keuze
    blijft aan wie het beeld ziet.
    """
    naam = _naam(clip)
    if not naam:
        raise MediaFout("Geen clip opgegeven voor het posterframe.")
    if duur_seconden is None or duur_seconden <= 0:
        raise MediaFout("Zonder bekende duur zijn er geen kandidaten te kiezen.")
    kandidaten = []
    for deel in (0.10, 0.50, 0.90):
        kandidaten.append({"deel": round(deel, 2), "tijdstip": _tijdcode(duur_seconden * deel, fps),
                           "tijd_seconden": round(duur_seconden * deel, 3)})
    return {
        "clip": naam,
        "kandidaten": kandidaten,
        "voorstel": kandidaten[1],
        "gekozen": None,
        "tekst": ("Drie kandidaten op vaste plekken; welk beeld de clip het beste samenvat is "
                  "niet zonder het beeld te zien te beoordelen. Het voorstel is het middelste."),
    }


def kleurmetagegevens(clips: list[dict | str]) -> dict:
    """143 — Waarschuw bij clips zonder kleurmetagegevens.

    De software leest de kop van elk bestand en zoekt naar de kleurbox die de container
    zelf wegschrijft. Ontbreekt die, dan is er geen aanwijzing dat de kleurgegevens
    kloppen — dat meldt de functie. Ze kan de kleurwaarde zelf niet beoordelen: die staat
    in het beeld, en dat leest de software niet.
    """
    regels, zonder = [], []
    for clip in clips:
        naam = _naam(clip)
        pad = _pad_van(clip)
        if not naam:
            continue
        kop = _lees_kop(pad) if pad else b""
        laag = kop.lower()
        gevonden = [signaal for signaal in KLEUR_SIGNALEN if signaal.encode() in laag]
        toestand = "aanwezig" if gevonden else ("onbekend" if not kop else "ontbreekt")
        if toestand != "aanwezig":
            zonder.append(naam)
        regels.append({"clip": naam, "toestand": toestand, "gevonden": gevonden})
    return {
        "aantal": len(regels),
        "regels": regels,
        "zonder_kleurmetagegevens": zonder,
        "tekst": ("Geen kleurbox in de bestandskop gevonden voor: " + ", ".join(zonder)
                  if zonder else "Elke gelezen clip heeft een kleurbox in de kop."),
    }


def hdr_scheiding(clips: list[dict | str]) -> dict:
    """144 — HDR- en SDR-materiaal scheiden op de signalen in de bestandskop.

    HDR-materiaal draagt een transferfunctie in de container (PQ of HLG) of een
    HDR-signaal. De software leest die bytes en scheidt het materiaal in twee lijsten.
    Zonder signaal is het SDR — met de kanttekening dat een kop zonder signaal niet
    hetzelfde is als bewezen SDR.
    """
    hdr, sdr, onbekend = [], [], []
    for clip in clips:
        naam = _naam(clip)
        pad = _pad_van(clip)
        if not naam:
            continue
        kop = _lees_kop(pad) if pad else b""
        laag = kop.lower()
        if not kop:
            onbekend.append(naam)
        elif any(signaal.encode() in laag for signaal in HDR_SIGNALEN):
            hdr.append(naam)
        else:
            sdr.append(naam)
    return {
        "hdr": hdr,
        "sdr": sdr,
        "onbekend": onbekend,
        "tekst": (f"{len(hdr)} clip(s) met HDR-signaal, {len(sdr)} zonder, "
                  f"{len(onbekend)} niet te lezen. Zonder signaal geldt het als SDR, maar "
                  "een ontbrekend signaal is geen bewijs."),
    }


def framerate_controle(clips: list[dict]) -> dict:
    """145 — Afwijkende framerates binnen één productie melden.

    De beeldsnelheid komt uit de metadata (het manifest), niet uit het beeld. De software
    neemt de meest voorkomende snelheid als norm en meldt de clips die daarvan afwijken —
    precies de clips die in de montage voor een hapering zorgen.
    """
    per_clip = []
    for clip in clips:
        naam = _naam(clip)
        fps = clip.get("fps") if isinstance(clip, dict) else None
        if naam:
            per_clip.append({"clip": naam, "fps": fps})
    bekend = [r for r in per_clip if isinstance(r["fps"], (int, float))]
    if not bekend:
        return {"norm": None, "afwijkend": [], "per_clip": per_clip,
                "tekst": "Geen beeldsnelheid in de metadata; er valt niets te vergelijken."}
    tellingen: dict[float, int] = {}
    for r in bekend:
        tellingen[float(r["fps"])] = tellingen.get(float(r["fps"]), 0) + 1
    norm = max(tellingen, key=tellingen.get)
    afwijkend = [{"clip": r["clip"], "fps": r["fps"]} for r in bekend if float(r["fps"]) != norm]
    return {
        "norm": norm,
        "verdeling": {f"{fps:g}": aantal for fps, aantal in sorted(tellingen.items())},
        "afwijkend": afwijkend,
        "per_clip": per_clip,
        "tekst": (f"Meest voorkomende beeldsnelheid {norm:g} per seconde"
                  + (f"; afwijkend: " + ", ".join(a["clip"] for a in afwijkend)
                     if afwijkend else "; alle clips lopen gelijk.")),
    }


def resolutie_mix(clips: list[dict]) -> dict:
    """146 — Verschillende resoluties binnen één kaart signaleren.

    De resolutie komt uit de metadata. De software groepeert de clips per resolutie,
    zodat een kaart met gemengde resoluties (een drone ernaast, bijvoorbeeld) meteen
    opvalt in plaats van pas in de montage.
    """
    groepen: dict[str, list[str]] = {}
    for clip in clips:
        naam = _naam(clip)
        b, h = clip.get("breedte"), clip.get("hoogte")
        if naam and isinstance(b, (int, float)) and isinstance(h, (int, float)):
            groepen.setdefault(f"{int(b)}x{int(h)}", []).append(naam)
    if not groepen:
        return {"groepen": {}, "gemengd": False,
                "tekst": "Geen resolutie in de metadata; er valt geen mix vast te stellen."}
    return {
        "groepen": groepen,
        "gemengd": len(groepen) > 1,
        "tekst": (("Gemengde resoluties op deze kaart: " + ", ".join(sorted(groepen)))
                  if len(groepen) > 1 else f"Alle clips staan op {next(iter(groepen))}."),
    }


def lengte_controle(clips: list[dict], *, min_seconden: float = 1.0,
                    max_seconden: float = 3600.0) -> dict:
    """147 — Extreem korte of lange clips markeren.

    De duur komt uit de metadata. Een clip onder de ondergrens is vaak een afgebroken
    opname; een clip boven de bovengrens wijst op een instelling die niet klopte.
    """
    if min_seconden < 0 or max_seconden <= min_seconden:
        raise MediaFout("De grenzen kloppen niet: min moet kleiner zijn dan max.")
    te_kort, te_lang, geen_duur = [], [], []
    for clip in clips:
        naam = _naam(clip)
        duur = clip.get("duur") if isinstance(clip, dict) else None
        if not naam:
            continue
        if not isinstance(duur, (int, float)):
            geen_duur.append(naam)
        elif duur < min_seconden:
            te_kort.append({"clip": naam, "duur": duur})
        elif duur > max_seconden:
            te_lang.append({"clip": naam, "duur": duur})
    return {
        "te_kort": te_kort,
        "te_lang": te_lang,
        "geen_duur": geen_duur,
        "grenzen": {"min": min_seconden, "max": max_seconden},
        "tekst": (f"{len(te_kort)} clip(s) onder {min_seconden:g}s en {len(te_lang)} boven "
                  f"{max_seconden:g}s"
                  + (f"; {len(geen_duur)} zonder duur in de metadata." if geen_duur else ".")),
    }


def slimme_thumbnails(clips: list[dict], *, duur_per_thumbnail: float = 0.0) -> dict:
    """153 — Thumbnails per scène in plaats van per clip.

    De software leest geen beeld en kan een scène dus niet zelf herkennen. Wat ze wél
    doet: de clips groeperen op de scène die in de metadata staat, en per scène één
    representant aanwijzen. Zo krijg je één tegel per scène in plaats van twintig
    tegels per scène.
    """
    per_scene: dict[str, list[str]] = {}
    zonder_scene = []
    for clip in clips:
        naam = _naam(clip)
        scene = str(clip.get("scène") or clip.get("scene") or "").strip() if isinstance(clip, dict) else ""
        if not naam:
            continue
        if scene:
            per_scene.setdefault(scene, []).append(naam)
        else:
            zonder_scene.append(naam)
    tegels = [{"scène": scene, "representant": clips_van_scene[0], "aantal_clips": len(clips_van_scene)}
              for scene, clips_van_scene in sorted(per_scene.items())]
    return {
        "scènes": tegels,
        "zonder_scene": zonder_scene,
        "aantal_tegels": len(tegels),
        "tekst": (f"{len(tegels)} scène(s) met elk één tegel"
                  + (f"; {len(zonder_scene)} clip(s) zonder scène." if zonder_scene else ".")),
    }


# --------------------------------------------------------------------------
# 152, 154: de kaart op zich en omzetten
# --------------------------------------------------------------------------

def inventarisatie(bron: str | Path, *, met_hash: bool = False,
                   extensies: tuple[str, ...] = MEDIA_EXTENSIES) -> dict:
    """152 — Een lijst met alle clips, duur en grootte.

    De software loopt de map door, telt per bestand de grootte en kan desgewenst de
    sha-256 berekenen. De duur staat niet in de bestandsgrootte en wordt niet gelezen:
    die komt uit de metadata en staat los van deze lijst. Wat hier staat is het echte
    beeld van wat er op de kaart ligt.
    """
    bestanden = _media_bestanden(bron, extensies)
    per_extensie: dict[str, dict] = {}
    clips, totaal = [], 0
    for pad in bestanden:
        grootte = pad.stat().st_size
        totaal += grootte
        ext = pad.suffix.casefold() or "(zonder)"
        vak = per_extensie.setdefault(ext, {"aantal": 0, "bytes": 0})
        vak["aantal"] += 1
        vak["bytes"] += grootte
        regel = {"naam": pad.name, "relatief": str(pad.relative_to(Path(bron).expanduser())).replace("\\", "/"),
                 "grootte": grootte, "extensie": ext}
        if met_hash:
            regel["sha256"] = _sha256(pad)
        clips.append(regel)
    return {
        "map": str(Path(bron).expanduser()),
        "aantal": len(clips),
        "totaal_bytes": totaal,
        "per_extensie": per_extensie,
        "clips": clips,
        "met_hash": met_hash,
        "tekst": (f"{len(clips)} bestand(en), {totaal} bytes. Let op: de duur van een clip "
                  "staat niet in deze lijst; die komt uit de metadata."),
    }


def _sha256(pad: Path) -> str:
    """De sha-256 van een bestand, blok voor blok gelezen."""
    digest = hashlib.sha256()
    with pad.open("rb") as bestand:
        while stuk := bestand.read(1024 * 1024):
            digest.update(stuk)
    return digest.hexdigest()


def formaat_omzetten(pad: str | Path, doel_formaat: str, *, doel_naam: str | None = None) -> dict:
    """154 — Materiaal naar een ander formaat zetten, als plan met de bron erbij.

    Het bronformaat komt niet uit de extensie maar uit de bestandskop, via
    ``formaten.herken_bestand``: een .mov kan van alles zijn. De software bouwt de
    omzettingsstap op met de echte bron en het gevraagde doel. Uitvoeren doet ze niet;
    dat vraagt een omzettingsprogramma dat de media doorloopt.
    """
    bron = Path(pad).expanduser()
    if not bron.is_file():
        raise MediaFout(f"Geen bestaand bestand: {bron}")
    herkend = formaten.herken_bestand(bron)
    if herkend.get("zekerheid") == "onbekend":
        raise MediaFout(f"Het bronformaat van {bron.name} is niet vast te stellen; omzetten "
                        "zonder bekende bron geeft een verkeerd resultaat.")
    bestemming = doel_naam or (bron.stem + "." + doel_formaat.lower().lstrip("."))
    return {
        "bron": str(bron),
        "bron_formaat": herkend.get("formaat", ""),
        "zekerheid": herkend.get("zekerheid", ""),
        "bewijs": herkend.get("bewijs", []),
        "doel_formaat": doel_formaat,
        "doel_bestand": bestemming,
        "uitgevoerd": False,
        "tekst": (f"Van {herkend.get('formaat', 'onbekend')} naar {doel_formaat}; uitvoeren "
                  "vraagt een omzettingsprogramma dat de media doorloopt. De software levert "
                  "het plan met het gecontroleerde bronformaat."),
    }


def beschrijf() -> str:
    """Een leesbare tabel van groep I voor op de opdrachtregel."""
    regels = ["Media verwerken en preview (250-boek 138-154)", "",
              f"{'NR':<5}{'FUNCTIE':<28}TITEL"]
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:<5}{functie:<28}{titel}")
    regels += ["", "De software leest geen videobeeld: wat je 'ziet' blijft het plan,",
               "de kop van het bestand en de lijst — niet de inhoud van het beeld."]
    return "\n".join(regels)
