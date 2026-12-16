"""Media en preview, werkproces op de set, beheer: groepen F, G en H van het 50-boek.

Het 50-boek is een eigen lijst naast het 250-boek en het 500-boek. Groep F gaat
over *media en preview* (opties 38-43), groep G over het *werkproces op de set*
(44-47) en groep H over *beheer en onderhoud* (48-50). Deze module bouwt die
dertien opties uit als echte functies.

**Wat deze module eerlijk niet doet, en waarom.** De software leest geen
videobeeld uit. Ze kan dus niets zeggen over wat er op een beeld *staat*. Wat ze
wél echt doet:

* **Bestandskoppen en -groottes lezen**: de eerste bytes van een bestand inzien om
  een aanwijzing voor een geluidsspoor te vinden, en bestanden en hun namen
  doorlopen (40, 43).
* **Een contactsheet per kaart plannen** (39): alle clips van één kaart op één vel,
  met de tijdstippen en de plek per tegel — het knippen zelf vraagt een
  mediaprogramma dat er niet is.
* **Een proxyspecificatie en een hernoemingsschema opstellen en toetsen** (38, 43)
  en **hernoemopdrachten wegschrijven** die je later kunt uitvoeren.
* **Vastleggen en vergelijken** (41, 44-47): metadata naast de ingest leggen,
  afvinklijsten bijhouden, werkbonnen schrijven en klantsjablonen bewaren.
* **Beheer** (48-50): bijwerken plannen tegen een releasekanaal, instellingen als
  bestand exporteren, en een diagnosebundel als ZIP wegschrijven.

Waar al iets in een andere module zit, wordt dat hier **aangeroepen** in plaats
van nagebouwd, zodat er één waarheid blijft:

* de **proxyspecificatie** (38) komt uit `media_preview.proxy_specificatie`;
* de **draaidagplanning** (45) leunt op `planning.voor_datum`;
* de **terugkoppeling naar de set** (46) komt uit
  `werkproces_planning.terugkoppeling_naar_set`;
* het **bijwerken** (48) komt uit `beheer_support.updatekanaal` en
  `beheer_support.update_met_terugrol`;
* de **diagnosebundel** (50) komt uit `beheer_support.diagnosebundel`.

Alleen de standaardbibliotheek; er wordt nooit iets van internet gehaald. Alles
wordt uitsluitend geschreven in mappen of op paden die de aanroeper opgeeft.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path

from naslag import beheer_support
from inname import media_preview
from klant import planning
from werkspoor import werkproces_planning
#: De dertien opties van de groepen F, G en H, met per optie het nummer, de titel
#: en de naam van de functie of klasse die het echte werk doet.
OPTIES: tuple[tuple[int, str, str], ...] = (
    (38, "Proxykeuze", "proxykeuze"),
    (39, "Contactsheet per kaart", "contactsheet_per_kaart"),
    (40, "Geluidscontrole", "geluidscontrole"),
    (41, "Metadatacontrole", "metadatacontrole"),
    (42, "Reviewupload", "reviewupload"),
    (43, "Automatisch hernoemen", "automatisch_hernoemen"),
    (44, "Werkbon per kaart", "Werkbon"),
    (45, "Draaidagplanning", "draaidag_afvinklijst"),
    (46, "Terugkoppeling naar de set", "terugkoppeling_naar_set"),
    (47, "Sjablonen per klant", "Sjabloonboek"),
    (48, "Automatisch bijwerken", "automatisch_bijwerken"),
    (49, "Instellingen exporteren", "instellingen_exporteren"),
    (50, "Diagnosebundel", "diagnosebundel"),
)

#: Vaste proxykeuzes per productie; de aanroeper mag een eigen tabel meegeven.
PROXYKEUZE_STANDAARD: dict[str, dict] = {
    "Werdens Media": {"codec": "dnxhr", "max_breedte": 1920, "bitrate_mbps": None},
    "Omroep Noord": {"codec": "h264", "max_breedte": 1280, "bitrate_mbps": 10.0},
}

#: Signalen in de bestandskop die op een geluidsspoor wijzen. De software zoekt de
#: bytes van de audiotrack, niet het geluid zelf.
AUDIO_SIGNALEN = (b"mp4a", b"lpcm", b"twos", b"sowt", b"ac-3", b"ec-3", b"Opus",
                  b"alac", b"soun", b"WAVE")

#: Hoeveel van het bestand we voor de kop inzien.
KOP_LENGTE = 262144

#: De mediabestandsvormen die we bij het hernoemen meenemen.
MEDIA_EXTENSIES = media_preview.MEDIA_EXTENSIES + media_preview.AUDIO_EXTENSIES

#: velden die een hernoemingssjabloon mag gebruiken, met een korte uitleg.
SJABLOON_VELDEN = {
    "naam": "de oorspronkelijke naam zonder extensie",
    "extensie": "de extensie zonder punt",
    "kaart": "het kaartnummer",
    "productiedatum": "de productiedatum (jjjj-mm-dd)",
    "camera": "de cameranaam",
    "clipnummer": "het volgnummer van de clip op deze kaart",
    "volgnummer": "hetzelfde volgnummer, voor de leesbaarheid",
}


# --------------------------------------------------------------------------
# kleine helpers
# --------------------------------------------------------------------------

def _pad_van(bron) -> str:
    """Het pad van een clip die als pad of als woordenboek kan komen."""
    if isinstance(bron, dict):
        return str(bron.get("pad") or bron.get("naam") or "")
    return str(bron)


def _naam(bron) -> str:
    """De bestandsnaam van een clip die als pad of als woordenboek kan komen."""
    pad = _pad_van(bron)
    return Path(pad).name if pad else ""


def _lees_kop(pad: str | Path, lengte: int = KOP_LENGTE) -> bytes:
    """De eerste bytes van een bestand, of leeg als er niets te lezen valt."""
    try:
        with Path(pad).open("rb") as bestand:
            return bestand.read(lengte)
    except OSError:
        return b""


def _sha256(pad: str | Path) -> str:
    """De sha-256 van een bestand, blok voor blok gelezen."""
    zegel = hashlib.sha256()
    with Path(pad).open("rb") as stroom:
        while blok := stroom.read(1024 * 1024):
            zegel.update(blok)
    return zegel.hexdigest()


def tijdcode(seconden: float, fps: int = 25) -> str:
    """Een tijdstip als uu:mm:ss:ff op de opgegeven beeldsnelheid."""
    seconden = max(float(seconden), 0.0)
    totaal_ms = int(round(seconden * 1000))
    uren, rest = divmod(totaal_ms, 3_600_000)
    minuten, rest = divmod(rest, 60_000)
    seconde, milli = divmod(rest, 1000)
    frames = int(milli / 1000 * fps) if fps > 0 else 0
    return f"{uren:02d}:{minuten:02d}:{seconde:02d}:{frames:02d}"


def _clipnummer_uit_naam(naam: str) -> str:
    """Haal het clipnummer (zoals C001) uit een bestandsnaam, of geef niets terug."""
    treffer = re.search(r"[A-Za-z]{1,3}\d{2,4}", Path(naam).stem)
    return treffer.group(0) if treffer else ""


def _media_bestanden(bron: str | Path) -> list[Path]:
    """Alle mediabestanden direct in een map, gesorteerd."""
    map_ = Path(bron).expanduser()
    if not map_.is_dir():
        raise NotADirectoryError(f"Geen bestaande map: {map_}")
    laag = {ext.casefold() for ext in MEDIA_EXTENSIES}
    return sorted(pad for pad in map_.iterdir()
                  if pad.is_file() and pad.suffix.casefold() in laag)


# --------------------------------------------------------------------------
# 38: proxykeuze
# --------------------------------------------------------------------------

def proxykeuze(productie: str, *, keuzes: dict[str, dict] | None = None,
               codec: str = "dnxhr", max_breedte: int = 1920,
               bitrate_mbps: float | None = None) -> dict:
    """38 — Kies de proxy per productie en lever de echte specificatie.

    De opbouw van de specificatie staat in `media_preview.proxy_specificatie`
    (optie 138 van het 250-boek); hier komt alleen de keuze per productie bij.
    Kent de software de productie niet, dan geldt de standaardcodec en wordt dat
    gezegd in plaats van een keuze te verzinnen.
    """
    keuzes = PROXYKEUZE_STANDAARD if keuzes is None else keuzes
    naam = str(productie or "").strip()
    instelling = keuzes.get(naam)
    bekend = instelling is not None
    if instelling:
        codec = instelling.get("codec", codec)
        max_breedte = instelling.get("max_breedte", max_breedte)
        bitrate_mbps = instelling.get("bitrate_mbps", bitrate_mbps)
    spec = media_preview.proxy_specificatie(codec, max_breedte=max_breedte,
                                            bitrate_mbps=bitrate_mbps)
    return {
        "productie": naam,
        "bekend": bekend,
        "specificatie": spec,
        "tekst": (f"Vaste proxykeuze voor {naam}: {spec['codec']} op "
                  f"{spec['resolutie'][0]} px." if bekend else
                  f"Geen vaste keuze voor {naam}; de standaardcodec {spec['codec']} geldt."),
    }


# --------------------------------------------------------------------------
# 39: contactsheet per kaart
# --------------------------------------------------------------------------

def contactsheet_per_kaart(kaart: str, clips: list[dict | str], *, kolommen: int = 5,
                           aantal_per_clip: int = 1, fps: int = 25,
                           werkmap: str | Path | None = None) -> dict:
    """39 — Plan één vel met tegels van alle clips van deze kaart.

    De software leest geen beeld en kan dus geen frame uit een clip halen. Wat ze
    wél doet is het vel plannen: per clip de tijdstippen tussen 5% en 95% van de
    duur, en de plek (rij en kolom) van elke tegel op het vel. Is de duur van een
    clip niet bekend, dan komt er een tegel zonder tijdstip in plaats van een
    verzonnen tijdstip.
    """
    if kolommen < 1:
        raise ValueError("Het aantal kolommen moet groter dan nul zijn.")
    if aantal_per_clip < 1:
        raise ValueError("Er hoort minstens één tegel per clip te zijn.")
    tegels: list[dict] = []
    for clip in clips:
        naam = _naam(clip)
        if not naam:
            continue
        duur = clip.get("duur") if isinstance(clip, dict) else None
        if isinstance(duur, (int, float)) and duur > 0:
            if aantal_per_clip == 1:
                delen = [0.5]
            else:
                stap = (0.95 - 0.05) / (aantal_per_clip - 1)
                delen = [0.05 + stap * index for index in range(aantal_per_clip)]
            for deel in delen:
                seconde = duur * deel
                tegels.append({"clip": naam, "deel": round(deel, 3),
                               "tijdstip": tijdcode(seconde, fps),
                               "tijd_seconden": round(seconde, 3), "duur_onbekend": False})
        else:
            tegels.append({"clip": naam, "deel": None, "tijdstip": "",
                           "tijd_seconden": None, "duur_onbekend": True})
    totaal = len(tegels)
    rijen = (totaal + kolommen - 1) // kolommen if totaal else 0
    for index, tegel in enumerate(tegels):
        tegel["rij"] = index // kolommen
        tegel["kolom"] = index % kolommen
        tegel["uit"] = f"{kaart}_{index + 1:03d}.jpg"
    plan = {
        "kaart": kaart,
        "kolommen": kolommen,
        "rijen": rijen,
        "aantal_tegels": totaal,
        "fps": fps,
        "tegels": tegels,
        "uitgevoerd": False,
        "tekst": ("Het vel is gepland met de tijdstippen per tegel; het uitknippen "
                  "van de beeldjes vraagt een mediaprogramma dat er niet is."),
    }
    if werkmap is not None:
        werk = Path(werkmap).expanduser()
        if not werk.is_dir():
            raise NotADirectoryError(f"Geen bestaande werkmap: {werk}")
        uit_pad = werk / f"{kaart}_contactsheet.json"
        uit_pad.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
        plan["geschreven"] = str(uit_pad)
    return plan


# --------------------------------------------------------------------------
# 40: geluidscontrole
# --------------------------------------------------------------------------

def geluidscontrole(clips: list[dict | str]) -> dict:
    """40 — Waarschuw bij clips zonder geluidsspoor.

    Is van een clip bekend of er geluid in zit (``heeft_audio`` of ``audiosporen``),
    dan is dat de waarheid. Is dat niet zo, dan zoekt de software in de
    bestandskop naar een audiotrack. Wordt die gevonden, dan geldt het geluid als
    aanwezig; wordt er niets gevonden, dan is het *onbekend* — een ontbrekend
    signaal is geen bewijs dat het geluid er niet is. De software leest het beeld
    en het geluid zelf niet uit.
    """
    regels, zonder_audio, onbekend = [], [], []
    for clip in clips:
        naam = _naam(clip)
        if not naam:
            continue
        expliciet = clip.get("heeft_audio") if isinstance(clip, dict) else None
        sporen = clip.get("audiosporen") if isinstance(clip, dict) else None
        if isinstance(expliciet, bool):
            toestand = "aanwezig" if expliciet else "ontbreekt"
        elif isinstance(sporen, int):
            toestand = "aanwezig" if sporen > 0 else "ontbreekt"
        else:
            pad = _pad_van(clip)
            kop = _lees_kop(pad) if pad and Path(pad).is_file() else b""
            if kop and any(signaal in kop for signaal in AUDIO_SIGNALEN):
                toestand = "aanwezig (aanwijzing in de kop)"
            else:
                toestand = "onbekend"
        if toestand == "ontbreekt":
            zonder_audio.append(naam)
        elif toestand == "onbekend":
            onbekend.append(naam)
        regels.append({"clip": naam, "geluid": toestand})
    return {
        "aantal": len(regels),
        "regels": regels,
        "zonder_audio": zonder_audio,
        "onbekend": onbekend,
        "tekst": (f"{len(zonder_audio)} clip(s) zonder geluidsspoor"
                  + (f"; {len(onbekend)} niet vast te stellen." if onbekend else ".")),
    }


# --------------------------------------------------------------------------
# 41: metadatacontrole
# --------------------------------------------------------------------------

def metadatacontrole(clips: list[dict | str], ingest: list[dict] | None = None) -> dict:
    """41 — Leg tijdcode, cameranaam en clipnummer naast de ingest-regels.

    De software parseert de container niet: de tijdcode en de cameranaam komen uit
    de metadata die je meegeeft. Wat ze wél uit het bestand zelf haalt, is het
    clipnummer uit de bestandsnaam (bijvoorbeeld C001). Ontbreekt een veld, of wijkt
    het af van de ingest, dan wordt dat per clip gemeld.
    """
    ingest = list(ingest or [])
    op_nummer: dict[str, dict] = {}
    for regel in ingest:
        sleutel = str(regel.get("clipnummer") or regel.get("clip") or regel.get("naam") or "").strip()
        if sleutel:
            op_nummer[sleutel.casefold()] = regel
    regels, ontbrekend, afwijkingen, zonder_ingest = [], [], [], []
    for clip in clips:
        naam = _naam(clip)
        if not naam:
            continue
        nummer = str((clip.get("clipnummer") if isinstance(clip, dict) else "")
                     or _clipnummer_uit_naam(naam) or "").strip()
        tijdcode_ = str(clip.get("tijdcode") or "").strip() if isinstance(clip, dict) else ""
        camera = str((clip.get("cameranaam") or clip.get("camera") or "") if isinstance(clip, dict) else "").strip()
        tekort = [veld for veld, waarde in (("tijdcode", tijdcode_),
                                            ("cameranaam", camera),
                                            ("clipnummer", nummer)) if not waarde]
        if tekort:
            ontbrekend.append({"clip": naam, "velden": tekort})
        ingest_regel = op_nummer.get(nummer.casefold()) if nummer else None
        verschil: list[str] = []
        if ingest_regel is None:
            zonder_ingest.append(naam)
        else:
            if tijdcode_ and str(ingest_regel.get("tijdcode") or "").strip() \
                    and str(ingest_regel["tijdcode"]).strip() != tijdcode_:
                verschil.append("tijdcode")
            ingest_camera = str(ingest_regel.get("cameranaam")
                                or ingest_regel.get("camera") or "").strip()
            if camera and ingest_camera and ingest_camera != camera:
                verschil.append("cameranaam")
            if nummer and str(ingest_regel.get("clipnummer") or "").strip() \
                    and str(ingest_regel["clipnummer"]).strip() != nummer:
                verschil.append("clipnummer")
        if verschil:
            afwijkingen.append({"clip": naam, "velden": verschil, "ingest": ingest_regel})
        regels.append({"clip": naam, "clipnummer": nummer, "tijdcode": tijdcode_,
                       "cameranaam": camera, "afwijkingen": verschil,
                       "in_ingest": ingest_regel is not None})
    return {
        "aantal": len(regels),
        "regels": regels,
        "ontbrekend": ontbrekend,
        "afwijkingen": afwijkingen,
        "zonder_ingest": zonder_ingest,
        "tekst": (f"{len(ontbrekend)} clip(s) met ontbrekende metadata, "
                  f"{len(afwijkingen)} met een afwijking van de ingest, "
                  f"{len(zonder_ingest)} zonder ingest-regel. De tijdcode en de "
                  "cameranaam komen uit de meegegeven metadata, niet uit de container."),
    }


# --------------------------------------------------------------------------
# 42: reviewupload
# --------------------------------------------------------------------------

def reviewupload(clips: list[dict | str], doel: str | Path, *, dienst: str = "frame.io",
                 klant: str = "", extensie: str = ".mp4") -> dict:
    """42 — Zet alleen de proxies klaar voor beoordeling op afstand.

    De originelen blijven liggen; wat naar de reviewdienst gaat zijn de lichte
    proxies. De software stelt de wachtrij samen en schrijft die weg in de map die
    je opgeeft. Er wordt niets verstuurd — een upload zou het netwerk opgaan, en dat
    doet de software niet zonder dat je het vraagt.
    """
    doel_map = Path(doel).expanduser()
    if not doel_map.is_dir():
        raise NotADirectoryError(f"Geen bestaande doelmap: {doel_map}")
    taken = []
    for clip in clips:
        naam = _naam(clip)
        if not naam:
            continue
        proxy = Path(naam).stem + extensie
        taken.append({"originel": naam, "proxy": proxy,
                      "doel": f"{dienst.strip().lower()}/{klant.strip()}/{proxy}".lstrip("/")})
    wachtrij = {
        "dienst": dienst,
        "klant": klant,
        "aantal": len(taken),
        "taken": taken,
        "uitgevoerd": False,
        "tekst": ("De reviewwachtrij met alleen proxies is opgebouwd; het uploaden "
                  "naar de reviewdienst gebeurt niet vanuit deze software."),
    }
    uit_pad = doel_map / "reviewupload.json"
    uit_pad.write_text(json.dumps(wachtrij, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
    wachtrij["geschreven"] = str(uit_pad)
    return wachtrij


# --------------------------------------------------------------------------
# 43: automatisch hernoemen
# --------------------------------------------------------------------------

def hernoemschema(sjabloon: str, velden: dict, *, extensie: str = "") -> str:
    """43 — Bouw één nieuwe naam uit een sjabloon en toets hem.

    Het sjabloon gebruikt de velden uit `SJABLOON_VELDEN`. Ontbreekt een veld of
    staat er iets in dat niet mag, dan weigert de functie in plaats van een rare
    bestandsnaam te maken.
    """
    ontbrekend = [veld for veld in re.findall(r"\{(\w+)", sjabloon) if veld not in velden]
    if ontbrekend:
        raise ValueError(f"Onbekende sjabloonveld(en): {', '.join(sorted(set(ontbrekend)))}")
    try:
        kern = sjabloon.format(**velden)
    except (KeyError, IndexError) as fout:
        raise ValueError(f"Het sjabloon klopt niet: {fout}") from fout
    if re.search(r'[<>:"/\\|?*]', kern):
        raise ValueError(f"De naam uit het sjabloon bevat onbruikbare tekens: {kern}")
    if not kern.strip():
        raise ValueError("Het sjabloon levert een lege naam op.")
    return kern + extensie


def automatisch_hernoemen(bron: str | Path, doel: str | Path, *, sjabloon: str,
                          kaart: str = "", productiedatum: str = "",
                          camera: str = "", uitvoeren: bool = False) -> dict:
    """43 — Hernoem de bestanden van een kaart volgens de productieconventie.

    De nieuwe namen komen uit het sjabloon, met productiedatum, kaart-ID,
    cameranaam en het clipnummer erin. De software bouwt de naamgeving op, toetst
    of twee bestanden niet op dezelfde naam uitkomen, en schrijft de
    hernoemopdrachten weg als JSON en als shell-script in de map die je opgeeft.
    Met ``uitvoeren=True`` worden de bestanden in de bronmap echt omgedoopt; het
    uitgangspunt is een droogloop waarin niets verandert.
    """
    bron_map = Path(bron).expanduser()
    bestanden = _media_bestanden(bron_map)
    doel_map = Path(doel).expanduser()
    if not doel_map.is_dir():
        raise NotADirectoryError(f"Geen bestaande doelmap: {doel_map}")
    kaart = kaart or bron_map.name
    mapping, gezien = [], {}
    for volgnummer, pad in enumerate(bestanden, start=1):
        velden = {"naam": pad.stem, "extensie": pad.suffix.lstrip("."), "kaart": kaart,
                  "productiedatum": productiedatum, "camera": camera,
                  "clipnummer": volgnummer, "volgnummer": volgnummer}
        nieuwe_naam = hernoemschema(sjabloon, velden, extensie=pad.suffix)
        if nieuwe_naam.casefold() in gezien:
            raise ValueError(f"Twee bestanden komen op dezelfde naam uit: {nieuwe_naam} "
                             f"({gezien[nieuwe_naam.casefold()]} en {pad.name})")
        gezien[nieuwe_naam.casefold()] = pad.name
        mapping.append({"van": pad.name, "naar": nieuwe_naam})
    opdracht_pad = doel_map / "hernoemopdrachten.json"
    opdracht_pad.write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
    script_pad = doel_map / "hernoemen.sh"
    regels = ["#!/bin/sh", "# Hernoemopdrachten voor kaart " + str(kaart), ""]
    regels += [f"mv -- {_schil_quote(item['van'])} {_schil_quote(item['naar'])}"
               for item in mapping]
    script_pad.write_text("\n".join(regels) + "\n", encoding="utf-8")
    uitgevoerd = 0
    if uitvoeren:
        for item in mapping:
            (bron_map / item["van"]).rename(bron_map / item["naar"])
            uitgevoerd += 1
    return {
        "kaart": kaart,
        "aantal": len(mapping),
        "mapping": mapping,
        "uitgevoerd": uitgevoerd,
        "opdrachten": str(opdracht_pad),
        "script": str(script_pad),
        "tekst": (f"{len(mapping)} hernoemopdracht(en) voor kaart {kaart} opgesteld; "
                  + ("de bestanden zijn omgedoopt." if uitvoeren
                     else "de bestanden zijn nog niet aangeraakt (droogloop).")),
    }


def _schil_quote(tekst: str) -> str:
    """Een bestandsnaam veilig tussen enkele haken voor een shell-script."""
    return "'" + str(tekst).replace("'", "'\"'\"'") + "'"


# --------------------------------------------------------------------------
# 44: werkbon per kaart
# --------------------------------------------------------------------------

class Werkbon:
    """44 — Wie bracht de kaart, welke camera, welke scène: vastgelegd bij de ingest.

    Elke regel is één afgifte. Ontbreekt een verplicht veld, dan weigert de bon in
    plaats van een half record op te slaan. De bon kan als leesbaar document
    worden weggeschreven op een pad dat de aanroeper opgeeft.
    """

    def __init__(self) -> None:
        self._regels: list[dict] = []

    def noteer(self, *, kaart: str, camera: str, scène: str, wie: str,
               nu: datetime | None = None, opmerking: str = "") -> dict:
        for veld, waarde in (("kaartnummer", kaart), ("camera", camera),
                             ("scène", scène), ("wie", wie)):
            if not str(waarde or "").strip():
                raise ValueError(f"Het {veld} mag niet leeg zijn.")
        regel = {"datum": (nu or datetime.now()).isoformat(timespec="seconds"),
                 "kaart": str(kaart).strip(), "camera": str(camera).strip(),
                 "scène": str(scène).strip(), "wie": str(wie).strip(),
                 "opmerking": opmerking}
        self._regels.append(regel)
        return regel

    def regels(self) -> list[dict]:
        return list(self._regels)

    def per_kaart(self) -> dict[str, dict]:
        """Bundel per kaartnummer: wie hem bracht, welke camera's en scènes eraan hingen."""
        uit: dict[str, dict] = {}
        for regel in self._regels:
            doel = uit.setdefault(regel["kaart"], {"wie": [], "camera's": [], "scènes": []})
            for veld, waarde in (("wie", regel["wie"]), ("camera's", regel["camera"]),
                                 ("scènes", regel["scène"])):
                if waarde not in doel[veld]:
                    doel[veld].append(waarde)
        return uit

    def schrijf(self, pad: str | Path) -> Path:
        """Schrijf de bon als leesbaar tekstbestand weg."""
        bestemming = Path(pad)
        bestemming.parent.mkdir(parents=True, exist_ok=True)
        regels = ["Werkbon per kaart", ""]
        for regel in self._regels:
            regels.append(f"[{regel['datum']}] kaart {regel['kaart']} · "
                          f"camera {regel['camera']} · scène {regel['scène']} · "
                          f"bracht: {regel['wie']}")
            if regel["opmerking"]:
                regels.append(f"    opmerking: {regel['opmerking']}")
        if not self._regels:
            regels.append("(nog geen afgiften vastgelegd)")
        regels.append("")
        bestemming.write_text("\n".join(regels), encoding="utf-8")
        return bestemming


# --------------------------------------------------------------------------
# 45: draaidagplanning als afvinklijst
# --------------------------------------------------------------------------

def draaidag_afvinklijst(bron, datum: str | date | None = None) -> dict:
    """45 — De geplande kaarten als afvinklijst, zodat je ziet wat er nog moet komen.

    De planning wordt gelezen met `planning.voor_datum`; wat binnen is wordt
    afgevinkt. Zo blijft bij te houden wat al veilig staat en wat nog onderweg is.
    """
    dag = planning.voor_datum(bron, datum)
    verwacht: list[dict] = []
    for regel in dag:
        for kaart in (regel.get("kaarten") or []):
            verwacht.append({"kaart": kaart, "productie": regel.get("productie", ""),
                             "operator": regel.get("operator", ""),
                             "klant": regel.get("klant", ""), "binnen": False})
    echte_datum = (dag[0]["datum"] if dag else
                   (datum.isoformat() if isinstance(datum, date) else datum))
    return {"datum": echte_datum, "verwacht": verwacht, "aantal": len(verwacht),
            "binnen": [],
            "tekst": (f"{len(verwacht)} kaart(en) op de afvinklijst voor {echte_datum}."
                      if verwacht else "Geen verwachte kaarten voor deze draaidag.")}


def vink_af(plan: dict, kaart: str) -> dict:
    """45 — Vink een kaart af zodra hij veilig binnen is."""
    for item in plan["verwacht"]:
        if item["kaart"] == kaart:
            item["binnen"] = True
            if kaart not in plan["binnen"]:
                plan["binnen"].append(kaart)
            return {"gevonden": True, "kaart": kaart, "binnen": plan["binnen"],
                    "tekst": f"{len(plan['binnen'])} van {plan['aantal']} afgevinkt."}
    return {"gevonden": False, "kaart": kaart, "binnen": plan["binnen"],
            "tekst": f"Kaart {kaart} stond niet op de afvinklijst."}


# --------------------------------------------------------------------------
# 46: terugkoppeling naar de set
# --------------------------------------------------------------------------

def terugkoppeling_naar_set(kaarten: list[dict], *, productie: str = "") -> dict:
    """46 — "Kaart 4 van 6 binnen", zodat de set weet dat het materiaal veilig staat.

    Het tellen staat in `werkproces_planning.terugkoppeling_naar_set`; hier wordt
    die aangeroepen zodat er één waarheid is over wat "binnen" betekent.
    """
    uit = werkproces_planning.terugkoppeling_naar_set(kaarten, productie=productie)
    uit["bericht"] = uit["tekst"]
    return uit


# --------------------------------------------------------------------------
# 47: sjablonen per klant
# --------------------------------------------------------------------------

class Sjabloonboek:
    """47 — Vooraf ingestelde paden, namen en uploaddoelen per klant.

    Een terugkerende klant heeft vaste instellingen: welk voorvoegsel, welke
    bestemming, waar de upload heen gaat en volgens welk naamgevingssjabloon. Dit
    boek houdt ze bij en kan zichzelf als bestand bewaren en weer inlezen. Kent het
    een klant niet, dan valt het terug op de standaard en zegt dat.
    """

    def __init__(self, sjablonen: dict[str, dict] | None = None) -> None:
        self._sjablonen: dict[str, dict] = dict(sjablonen or {})

    def zet(self, klant: str, sjabloon: dict) -> dict:
        naam = str(klant or "").strip()
        if not naam:
            raise ValueError("Een klantnaam mag niet leeg zijn.")
        self._sjablonen[naam] = dict(sjabloon)
        return {"klant": naam, "sjabloon": dict(self._sjablonen[naam])}

    def voor(self, klant: str) -> dict:
        """De vaste instellingen voor deze klant, of de standaard met een melding."""
        naam = str(klant or "").strip()
        if naam in self._sjablonen:
            return {"klant": naam, "bekend": True, "sjabloon": dict(self._sjablonen[naam]),
                    "tekst": f"Vast sjabloon voor {naam}."}
        standaard = dict(werkproces_planning.STANDAARD_SJABLOON)
        standaard.setdefault("naamsjabloon", "{kaart}_{clipnummer:03d}")
        return {"klant": naam, "bekend": False, "sjabloon": standaard,
                "tekst": f"Nog geen sjabloon voor {naam}; de standaardinstellingen gelden."}

    def alle(self) -> dict[str, dict]:
        return {naam: dict(sjabloon) for naam, sjabloon in self._sjablonen.items()}

    def bewaar(self, pad: str | Path) -> Path:
        bestemming = Path(pad)
        bestemming.parent.mkdir(parents=True, exist_ok=True)
        bestemming.write_text(json.dumps(self._sjablonen, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")
        return bestemming

    @classmethod
    def laad(cls, pad: str | Path) -> "Sjabloonboek":
        inhoud = json.loads(Path(pad).read_text(encoding="utf-8"))
        if not isinstance(inhoud, dict):
            raise ValueError("Het sjabloonbestand hoort een object met klanten te zijn.")
        return cls(inhoud)


# --------------------------------------------------------------------------
# 48: automatisch bijwerken
# --------------------------------------------------------------------------

def automatisch_bijwerken(huidige_versie: str, releasekanaal: dict[str, list[str]],
                          *, kanaal: str = "stabiel",
                          pakket_pad: str | Path | None = None,
                          verwachte_sha256: str | None = None) -> dict:
    """48 — Haal de nieuwste versie op van een releasekanaal, met een weg terug.

    Het kanaal en de terugrol zitten in `beheer_support` (opties 204 en 205); hier
    worden ze alleen aangeroepen. Er wordt niets van internet gehaald: de software
    werkt met het kanaal dat je meegeeft en met een pakket dat je al hebt. Is er een
    controlesom opgegeven, dan moet die van het pakket kloppen voordat er iets
    gebeurt.
    """
    keuze = beheer_support.updatekanaal(releasekanaal, kanaal)
    if keuze["gekozen"] is None:
        return {"kanaal": kanaal, "gekozen": None, "plan": None, "uitvoeren": False,
                "tekst": keuze["tekst"]}
    plan = beheer_support.update_met_terugrol(
        keuze["gekozen"], huidige_versie=huidige_versie,
        pakket_pad=pakket_pad, verwachte_sha256=verwachte_sha256)
    return {
        "kanaal": kanaal,
        "gekozen": keuze["gekozen"],
        "testversie": keuze.get("testversie", False),
        "plan": plan,
        "uitvoeren": plan["uitvoeren"],
        "tekst": (f"Kanaal {kanaal}: {keuze['tekst']} " + plan["tekst"]),
    }


# --------------------------------------------------------------------------
# 49: instellingen exporteren
# --------------------------------------------------------------------------

def instellingen_exporteren(instellingen: dict, pad: str | Path, *,
                            gebruikers: list[dict] | None = None,
                            rechten: dict | None = None) -> dict:
    """49 — Bewaar instellingen, gebruikers en rechten in één bestand.

    Het pakket gaat als JSON naar het pad dat je opgeeft, met een controlesom erbij
    zodat je later kunt zien of er onderweg iets is veranderd. Er wordt niet
    versleuteld: het bestand is leesbaar, dus bewaar het op een veilige plek.
    """
    bestemming = Path(pad)
    bestemming.parent.mkdir(parents=True, exist_ok=True)
    pakket = {
        "versie": 1,
        "geëxporteerd": datetime.now().astimezone().isoformat(timespec="seconds"),
        "instellingen": dict(instellingen or {}),
        "gebruikers": list(gebruikers or []),
        "rechten": dict(rechten or {}),
    }
    tekst = json.dumps(pakket, ensure_ascii=False, indent=2) + "\n"
    bestemming.write_text(tekst, encoding="utf-8")
    return {"pad": str(bestemming), "bytes": len(tekst.encode("utf-8")),
            "sha256": _sha256(bestemming), "aantal_gebruikers": len(pakket["gebruikers"]),
            "tekst": (f"Instellingen, {len(pakket['gebruikers'])} gebruiker(s) en de rechten "
                      f"bewaard in {bestemming}. Het bestand is niet versleuteld; bewaar "
                      "het op een veilige plek.")}


def instellingen_inlezen(pad: str | Path, *, verwachte_sha256: str | None = None) -> dict:
    """49 — Zet een eerder bewaard pakket terug op een andere machine.

    Klopt de controlesom niet met wat er is opgegeven, dan weigert de functie in
    plaats van een mogelijk beschadigd pakket te gebruiken.
    """
    bestand = Path(pad)
    if not bestand.is_file():
        raise FileNotFoundError(f"Geen instellingenbestand: {bestand}")
    digest = _sha256(bestand)
    if verwachte_sha256 and digest.lower() != verwachte_sha256.lower():
        return {"geladen": False, "sha256": digest,
                "tekst": "De controlesom van het instellingenbestand klopt niet; niets teruggezet."}
    pakket = json.loads(bestand.read_text(encoding="utf-8"))
    return {"geladen": True, "sha256": digest,
            "instellingen": pakket.get("instellingen", {}),
            "gebruikers": pakket.get("gebruikers", []),
            "rechten": pakket.get("rechten", {}),
            "tekst": f"Instellingen van {bestand.name} ingelezen (controlesom {digest[:12]}…)."}


# --------------------------------------------------------------------------
# 50: diagnosebundel
# --------------------------------------------------------------------------

def diagnosebundel(logbestanden: list[str | Path], *, doel_pad: str | Path,
                   versie: str = "", schijfstatus: dict | None = None,
                   extra_status: dict | None = None) -> dict:
    """50 — Logboeken, schijfstatus en versie-info in één ZIP voor support.

    Het inpakken staat in `beheer_support.diagnosebundel` (optie 208); hier wordt
    die aangeroepen met de versie-info en de schijfstatus erbij, zodat de support
    in één bestand ziet wat er speelt.
    """
    status = {
        "versie": versie,
        "schijfstatus": dict(schijfstatus or {}),
        "extra": dict(extra_status or {}),
        "gemaakt": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    uit = beheer_support.diagnosebundel(logbestanden, status, doel_pad=doel_pad)
    uit["versie"] = versie
    return uit


# --------------------------------------------------------------------------
# de tabel en de beschrijving
# --------------------------------------------------------------------------

def tabel() -> list[dict]:
    """De dertien opties op een rij, met per stuk het nummer, de titel en de functie."""
    return [{"nummer": nummer, "titel": titel, "functie": functie}
            for nummer, titel, functie in OPTIES]


def beschrijf() -> str:
    """Een leesbare tabel van de groepen F, G en H voor op de opdrachtregel."""
    regels = ["Media en preview, werkproces, beheer (50-boek groepen F, G en H)", "",
              f"{'groep':<7}{'nr':>4}  {'titel':<30}{'functie':<28}"]
    regels.append("-" * 70)
    groepen = {38: "F", 39: "F", 40: "F", 41: "F", 42: "F", 43: "F",
               44: "G", 45: "G", 46: "G", 47: "G",
               48: "H", 49: "H", 50: "H"}
    for nummer, titel, functie in OPTIES:
        regels.append(f"{groepen.get(nummer, '?'):<7}{nummer:>4}  {titel:<30}{functie:<28}")
    regels += ["",
               "De software leest geen videobeeld: contactsheets en previews blijven",
               "het plan met de echte tijdstippen — niet het kijkwerk zelf.",
               f"Velden voor een hernoemingssjabloon: {', '.join(SJABLOON_VELDEN)}"]
    return "\n".join(regels)


if __name__ == "__main__":  # pragma: no cover
    print(beschrijf())
