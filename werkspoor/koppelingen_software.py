"""Koppelingen met andere software: groep N van het 250-boek (opties 220-235).

Deze module bouwt de bruggen naar programma's die Tom al gebruikt: het
montageprogramma, het media-asset-management, de ondertitelings- en
planningssoftware, het dashboard, een teamkanaal, de agenda, back-up- en
wachtwoordgereedschap en de uitleesprogramma's van de camera's.

Elke optie doet hier één ding dat je meteen kunt nakijken. Waar het om uitwisseling
gaat, wordt een *echt* bestand geschreven in de vorm die het andere programma
leest:

* **Montage en beheer** (220, 222, 224): een mapstructuur plus een geldig
  FCP7-XML-bestand (Premiere en DaVinci lezen dat), de bins per kaart en dag, en
  een leeg project met de vaste mappen en een projectbestand.
* **Uitwisselformaten** (223, 226): een tijdcode-overzicht met echte tijdcode-
  omrekening van en naar frames, en een SRT-ondertitelingsbestand.
* **Kleur en camera's** (225, 235): een geldige 3D-.cube-LUT voor de vaste
  kleurpijplijn en een genormaliseerd camerarapport uit een uitleesprogramma.
* **Diensten** (229, 230, 231, 232): een RFC822-e-mailbestand, een JSON- én
  HTML-statuskaart voor het dashboard, een webhook-payload voor Slack, Discord of
  Teams, en een .ics-agendabestand.
* **Gereedschap en beveiliging** (221, 227, 233, 234): een MAM-invoerpakket,
  ingelezen draaidagen uit de planning, een back-uptaak met de opdrachtregel
  erbij, en een invoerbestand voor een wachtwoordkluis.

Optie 228 (Boekhouding) staat in het kaartbestand op *af* en wordt hier daarom
niet opnieuw gebouwd.

Alles werkt met de standaardbibliotheek en schrijft uitsluitend in mappen die de
aanroeper zelf aanwijst. Er gaat niets het netwerk op.
"""
from __future__ import annotations

import csv
import io
import json
import re
import xml.etree.ElementTree as Et
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

from naslag import postproductie
#: De opties van deze groep: nummer, titel en de functie die het werk doet.
OPTIES = (
    (220, "Montagesoftware", "montagemap_klaarzetten"),
    (221, "Asset management", "asset_import"),
    (222, "Montagebins", "montagebins"),
    (223, "Tijdcode-overzicht", "tijdcode_overzicht"),
    (224, "Leeg project aanmaken", "leeg_project"),
    (225, "Vaste kleurworkflow", "kleurworkflow"),
    (226, "Ondertiteling", "ondertiteling"),
    (227, "Planningstool", "planning_inlezen"),
    (229, "Weekrapport per e-mail", "weekrapport_email"),
    (230, "Statuskaart op een dashboard", "dashboard_status"),
    (231, "Melding in een teamkanaal", "teamkanaal_melding"),
    (232, "Agenda", "agenda_ics"),
    (233, "Backupsoftware", "backup_taak"),
    (234, "Wachtwoordkluis", "wachtwoordkluis"),
    (235, "Cameratools", "cameratools_rapport"),
)

#: De mappen die een montageproject standaard heeft.
PROJECTMAPPEN = ("01_Media", "02_Project", "03_Grade", "04_Uitvoer", "05_Overdracht")

#: De kolommen die een media-asset-management-systeem verwacht bij invoer.
MAM_KOLOMMEN = ("id", "naam", "pad", "grootte", "sha256", "formaat")


# ==========================================================================
# Gedeelde hulpjes
# ==========================================================================

def _tekst(pad: str | Path, inhoud: str) -> Path:
    """Schrijf tekst weg en maak de bovenliggende map aan als dat nodig is."""
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    pad.write_text(inhoud, encoding="utf-8")
    return pad


def tijdcode_naar_frames(tijdcode: str, fps: float = 25.0) -> int:
    """Zet 'uu:mm:ss:ff' om in een aantal frames bij deze beeldsnelheid.

    Een puntkomma in plaats van de laatste dubbele punt mag ook (drop-frame-
    notatie). De functie weigert onzin in plaats van er iets van te maken.
    """
    basis = int(round(fps))
    if basis <= 0:
        raise ValueError("De beeldsnelheid moet groter dan nul zijn")
    delen = str(tijdcode).strip().replace(";", ":").split(":")
    if len(delen) != 4:
        raise ValueError("Een tijdcode hoort de vorm uu:mm:ss:ff te hebben")
    try:
        uren, minuten, seconden, frames = (int(d) for d in delen)
    except ValueError as fout:
        raise ValueError(f"Geen geldige tijdcode: {tijdcode}") from fout
    if not 0 <= frames < basis:
        raise ValueError(f"De frameteller hoort tussen 0 en {basis - 1} te liggen")
    return (uren * 3600 + minuten * 60 + seconden) * basis + frames


def frames_naar_tijdcode(frames: int, fps: float = 25.0) -> str:
    """Zet een aantal frames om in 'uu:mm:ss:ff' bij deze beeldsnelheid."""
    basis = int(round(fps))
    if basis <= 0:
        raise ValueError("De beeldsnelheid moet groter dan nul zijn")
    if frames < 0:
        raise ValueError("Een negatief aantal frames kan niet")
    rest = frames % basis
    totaal_seconden = frames // basis
    seconden = totaal_seconden % 60
    minuten = (totaal_seconden // 60) % 60
    uren = totaal_seconden // 3600
    return f"{uren:02d}:{minuten:02d}:{seconden:02d}:{rest:02d}"


def _naar_seconden(waarde) -> float:
    """Zet een getal of een kloktekst om in seconden (voor SRT en agenda)."""
    if isinstance(waarde, (int, float)):
        seconden = float(waarde)
    else:
        tekst = str(waarde).strip().replace(",", ".")
        delen = tekst.split(":")
        if len(delen) == 3:
            seconden = int(delen[0]) * 3600 + int(delen[1]) * 60 + float(delen[2])
        elif len(delen) == 2:
            seconden = int(delen[0]) * 60 + float(delen[1])
        else:
            seconden = float(tekst)
    if seconden < 0:
        raise ValueError("Een tijd mag niet negatief zijn")
    return seconden


def srt_tijd(seconden: float) -> str:
    """De SRT-notatie voor een moment: 'uu:mm:ss,mmm'."""
    milliseconden = int(round(_naar_seconden(seconden) * 1000))
    uren, milliseconden = divmod(milliseconden, 3_600_000)
    minuten, milliseconden = divmod(milliseconden, 60_000)
    seconden, milliseconden = divmod(milliseconden, 1000)
    return f"{uren:02d}:{minuten:02d}:{seconden:02d},{milliseconden:03d}"


def _camera_clips(bron: str | Path) -> list[dict]:
    """De clips uit het manifest van een gecontroleerde kopie, via postproductie.

    Zo wordt het inlezen van een manifest niet twee keer geschreven: `postproductie`
    leest het en deze module gebruikt dezelfde clips.
    """
    bron = Path(bron).expanduser()
    manifest = postproductie.lees_manifest(bron)
    return postproductie._clips(manifest)


def _kaart_id(bron: str | Path, manifest: dict | None = None) -> str:
    """De kaart-ID uit het manifest, of anders de mapnaam als terugval."""
    bron = Path(bron).expanduser()
    if manifest is None:
        try:
            manifest = postproductie.lees_manifest(bron)
        except ValueError:
            manifest = {}
    return str(manifest.get("card_id") or manifest.get("kaart") or bron.name)


def _media_pad(bron: Path, clip: dict) -> Path:
    return bron / clip["pad"]


# ==========================================================================
# 220: montagesoftware — een map plus een geldig FCP7-XML-bestand
# ==========================================================================

def _fcpxml(bron: Path, clips: list[dict], naam: str, fps: float) -> str:
    """Bouw een FCP7-XML (<xmeml>) die Premiere en DaVinci zonder uitleg lezen.

    Er wordt bewust géén tijdcode of duur ingevuld: die staan niet in het manifest
    en het montageprogramma haalt de lengte uit de media zelf. Wat er wél in staat
    is het pad naar elke clip en de controlesom, zodat de montage naar de
    gecontroleerde kopie wijst en niet naar de kaart.
    """
    basis = int(round(fps))
    xmeml = Et.Element("xmeml", {"version": "4"})
    sequence = Et.SubElement(xmeml, "sequence")
    Et.SubElement(sequence, "name").text = naam or "materiaal"
    rate = Et.SubElement(sequence, "rate")
    Et.SubElement(rate, "timebase").text = str(basis)
    Et.SubElement(rate, "ntsc").text = "FALSE"
    media = Et.SubElement(sequence, "media")
    video = Et.SubElement(media, "video")
    track = Et.SubElement(video, "track")
    for nummer, clip in enumerate(clips, start=1):
        item = Et.SubElement(track, "clipitem", {"id": f"clip-{nummer}"})
        Et.SubElement(item, "name").text = clip["sleutel"] or clip["naam"]
        itemrate = Et.SubElement(item, "rate")
        Et.SubElement(itemrate, "timebase").text = str(basis)
        bestand = Et.SubElement(item, "file", {"id": f"file-{nummer}"})
        Et.SubElement(bestand, "name").text = clip["naam"]
        try:
            url = _media_pad(bron, clip).resolve().as_uri()
        except (OSError, ValueError):
            url = ""
        Et.SubElement(bestand, "pathurl").text = url
        gewicht = Et.SubElement(bestand, "lognote")
        Et.SubElement(gewicht, "comment").text = f"sha256={clip['sha256']}"
    Et.indent(xmeml)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + Et.tostring(xmeml, encoding="unicode") + "\n"


def montagemap_klaarzetten(bron: str | Path, doel: str | Path, *,
                           projectnaam: str = "", fps: float = 25.0) -> dict:
    """220 — Zet een map klaar die Premiere of DaVinci direct begrijpt.

    Er wordt een vaste mappenstructuur aangelegd en in 04_Overdracht een
    `project.xml` geschreven in FCP7-notatie met alle clips. De clips verwijzen
    naar de gecontroleerde kopie, niet naar de kaart.
    """
    bron = Path(bron).expanduser()
    doel = Path(doel).expanduser()
    clips = _camera_clips(bron)
    naam = projectnaam or bron.name
    mappen = []
    for onderdeel in PROJECTMAPPEN:
        map_ = doel / onderdeel
        map_.mkdir(parents=True, exist_ok=True)
        mappen.append(onderdeel)
    xml_pad = _tekst(doel / "04_Overdracht" / "project.xml", _fcpxml(bron, clips, naam, fps))
    return {
        "programma": "montage",
        "project": naam,
        "doel": str(doel),
        "mappen": mappen,
        "overdracht": str(xml_pad),
        "formaat": "FCP7 XML (.xml)",
        "aantal_clips": len(clips),
        "waarschuwingen": ([] if clips else ["Het manifest noemt geen bestanden."]),
    }


# ==========================================================================
# 221: asset management — een invoerpakket met vaste kolommen
# ==========================================================================

def asset_import(bron: str | Path, doel: str | Path, *, systeem: str = "algemeen") -> dict:
    """221 — Koppel aan een media-asset-management-systeem met een invoerpakket.

    Het pakket bestaat uit een `mam.json` en een `assets.csv` met de vaste
    kolommen die een MAM verwacht. Ontbreekt een controlesom, dan wordt de regel
    toch geschreven maar apart gemeld: liever een waarschuwing dan een stil gat.
    """
    bron = Path(bron).expanduser()
    doel = Path(doel).expanduser()
    clips = _camera_clips(bron)
    kaart = _kaart_id(bron)
    records, ontbrekend = [], []
    for nummer, clip in enumerate(clips, start=1):
        pad = clip["pad"]
        ontbreekt = [k for k in ("sha256",) if not clip.get(k)]
        if ontbreekt:
            ontbrekend.append(clip["naam"])
        records.append({
            "id": f"{kaart}-{clip['sleutel'] or nummer:0>4}",
            "naam": clip["naam"],
            "pad": pad,
            "grootte": clip["grootte"],
            "sha256": clip["sha256"],
            "formaat": Path(pad).suffix.lstrip(".").casefold(),
        })
    pakket = {"systeem": systeem, "kaart": kaart, "aantal": len(records), "assets": records}
    json_pad = _tekst(doel / "mam.json",
                      json.dumps(pakket, ensure_ascii=False, indent=2) + "\n")
    buffer = io.StringIO()
    schrijver = csv.DictWriter(buffer, fieldnames=list(MAM_KOLOMMEN), lineterminator="\n")
    schrijver.writeheader()
    for record in records:
        schrijver.writerow(record)
    csv_pad = _tekst(doel / "assets.csv", buffer.getvalue())
    waarschuwingen = ([f"Zonder controlesom: {', '.join(ontbrekend)}."] if ontbrekend else [])
    return {
        "systeem": systeem,
        "doel": str(doel),
        "json": str(json_pad),
        "csv": str(csv_pad),
        "aantal": len(records),
        "kolommen": list(MAM_KOLOMMEN),
        "waarschuwingen": waarschuwingen,
    }


# ==========================================================================
# 222: montagebins — bins per kaart en per dag
# ==========================================================================

def montagebins(bron: str | Path, doel: str | Path, *, per: str = "kaart",
                opname: str = "") -> dict:
    """222 — Maak automatisch bins op basis van de kaart en de opnamedag.

    Elke bin wordt een echte map onder `doel`, met een `bins.json` dat per bin de
    clips noemt. `per` is 'kaart' (één bin per kaart) of 'dag' (één bin per
    opnamedag). De dag komt uit `opname` (jjjj-mm-dd); zonder die datum valt alles
    in de bin 'onbekend'.
    """
    if per not in ("kaart", "dag"):
        raise ValueError("Kies 'per' als 'kaart' of 'dag'")
    bron = Path(bron).expanduser()
    doel = Path(doel).expanduser()
    clips = _camera_clips(bron)
    kaart = _kaart_id(bron)
    bins: dict[str, list[dict]] = {}
    for clip in clips:
        naam = kaart if per == "kaart" else (opname or "onbekend")
        bins.setdefault(naam, []).append({"naam": clip["naam"], "sleutel": clip["sleutel"]})
    for binnaam in bins:
        (doel / binnaam).mkdir(parents=True, exist_ok=True)
    inhoud = {"per": per, "kaart": kaart, "opname": opname, "bins": {
        naam: {"aantal": len(items), "clips": items} for naam, items in bins.items()}}
    json_pad = _tekst(doel / "bins.json", json.dumps(inhoud, ensure_ascii=False, indent=2) + "\n")
    return {
        "per": per,
        "doel": str(doel),
        "bins": {naam: len(items) for naam, items in bins.items()},
        "aantal_bins": len(bins),
        "bestand": str(json_pad),
    }


# ==========================================================================
# 223: tijdcode-overzicht — uitvoer voor het synchroniseren met losse audio
# ==========================================================================

def tijdcode_overzicht(clips: list[dict], doel: str | Path, *, fps: float = 25.0) -> dict:
    """223 — Een overzicht met de tijdcode per clip voor het syncen met losse audio.

    Elke clip is een regel met `naam` en `start_tijdcode` (uu:mm:ss:ff). De tijdcode
    wordt echt omgerekend naar frames en weer terug; klopt dat niet, dan wordt de
    regel apart gemeld in plaats van stil doorgegeven. Het resultaat gaat als CSV
    naar `doel`, in kolommen die een geluidsmens en een spreadsheet lezen.
    """
    rijen, fouten = [], []
    for clip in clips:
        naam = str(clip.get("naam") or clip.get("sleutel") or "?")
        begin = str(clip.get("start_tijdcode") or "")
        try:
            frames = tijdcode_naar_frames(begin, fps)
            terug = frames_naar_tijdcode(frames, fps)
            if terug != begin.replace(";", ":"):
                fouten.append(f"{naam}: {begin} → {terug} klopt niet terug")
            rijen.append({"naam": naam, "start_tijdcode": begin,
                          "start_frames": frames, "fps": fps, "eind": ""})
        except ValueError as fout:
            fouten.append(f"{naam}: {fout}")
            rijen.append({"naam": naam, "start_tijdcode": begin,
                          "start_frames": "", "fps": fps, "eind": ""})
    buffer = io.StringIO()
    schrijver = csv.DictWriter(buffer, fieldnames=["naam", "start_tijdcode", "start_frames",
                                                   "fps", "eind"], lineterminator="\n")
    schrijver.writeheader()
    schrijver.writerows(rijen)
    pad = _tekst(doel / "tijdcode.csv", buffer.getvalue())
    return {
        "fps": fps,
        "doel": str(pad),
        "aantal": len(rijen),
        "regels": rijen,
        "fouten": fouten,
    }


# ==========================================================================
# 224: leeg project aanmaken
# ==========================================================================

def leeg_project(doel: str | Path, *, naam: str = "nieuw-project", fps: float = 25.0,
                 breedte: int = 3840, hoogte: int = 2160,
                 kleurruimte: str = "Rec.709") -> dict:
    """224 — Maak een leeg project met de juiste mappenstructuur.

    Naast de vaste mappen wordt een `project.json` geschreven met de instellingen,
    zodat het montageprogramma en de software dezelfde afspraken hebben. Er wordt
    geen media aangemaakt; het project is leeg zoals het hoort.
    """
    doel = Path(doel).expanduser()
    mappen = []
    for onderdeel in PROJECTMAPPEN:
        (doel / onderdeel).mkdir(parents=True, exist_ok=True)
        mappen.append(onderdeel)
    instellingen = {
        "naam": naam, "fps": fps, "breedte": breedte, "hoogte": hoogte,
        "kleurruimte": kleurruimte, "mappen": list(PROJECTMAPPEN),
    }
    pad = _tekst(doel / "project.json",
                 json.dumps(instellingen, ensure_ascii=False, indent=2) + "\n")
    return {"project": naam, "doel": str(doel), "mappen": mappen,
            "projectbestand": str(pad), "instellingen": instellingen}


# ==========================================================================
# 225: vaste kleurworkflow — een echte 3D-.cube-LUT
# ==========================================================================

def schrijf_cube(pad: str | Path, *, grootte: int = 17, transform=None) -> dict:
    """Schrijf een geldig 3D-.cube-LUT-bestand.

    De kubus heeft `grootte` punten per as (17 is gebruikelijk). Zonder `transform`
    is het de identiteit; de volgorde is rood dat het snelst wisselt, zoals de
    .cube-standaard voorschrijft. Elk kanaal staat als 'r g b' tussen 0 en 1.
    """
    if grootte < 2:
        raise ValueError("Een .cube-LUT vraagt minstens twee punten per as")
    regels = ["# Werdens Media kleurpijplijn", f"LUT_3D_SIZE {grootte}",
              "DOMAIN_MIN 0.0 0.0 0.0", "DOMAIN_MAX 1.0 1.0 1.0"]
    stappen = grootte - 1
    for b in range(grootte):
        for g in range(grootte):
            for r in range(grootte):
                waarden = (r / stappen, g / stappen, b / stappen)
                if transform is not None:
                    waarden = transform(*waarden)
                regels.append(" ".join(f"{k:.6f}" for k in waarden))
    inhoud = "\n".join(regels) + "\n"
    pad = _tekst(pad, inhoud)
    return {"pad": str(pad), "grootte": grootte, "punten": grootte ** 3}


def kleurworkflow(doel: str | Path, *, naam: str = "werdens-rec709",
                  grootte: int = 17, invoer="Rec.709", uitvoer="Rec.709") -> dict:
    """225 — Verwijs naar een vaste kleurpijplijn met een echte LUT.

    Er wordt een .cube-LUT geschreven als basis van de pijplijn, met daarnaast een
    `kleurpijplijn.json` dat elke clip naar dezelfde LUT laat verwijzen. Zo doet
    niet elke monteur iets anders: de pijplijn is één afspraak op één plek.
    """
    doel = Path(doel).expanduser()
    lut_pad = doel / f"{naam}.cube"
    lut = schrijf_cube(lut_pad, grootte=grootte)
    pijplijn = {
        "naam": naam, "invoer": invoer, "uitvoer": uitvoer,
        "lut": f"{naam}.cube", "toepassing": "per clip, voor het kijken en export",
        "volgorde": ["1. clip lezen", "2. kleurruimte naar invoer", "3. LUT toepassen",
                     "4. naar uitvoer"],
    }
    json_pad = _tekst(doel / "kleurpijplijn.json",
                      json.dumps(pijplijn, ensure_ascii=False, indent=2) + "\n")
    return {"naam": naam, "doel": str(doel), "lut": lut["pad"], "punten": lut["punten"],
            "pijplijn": str(json_pad)}


# ==========================================================================
# 226: ondertiteling — een echt SRT-bestand
# ==========================================================================

def ondertiteling(cues: list[dict], doel: str | Path, *, fps: float = 25.0) -> dict:
    """226 — Schrijf een SRT-bestand voor ondertitelingssoftware.

    Elke cue is een regel met `begin`, `eind` (seconden of 'uu:mm:ss:ff') en `tekst`.
    De tijden worden naar de SRT-notatie omgezet; aflopende of overlappende cues
    worden gemeld zodat het ondertitelingsprogramma niet stilletjes iets rechtzet.
    """
    blokken, problemen = [], []
    vorige_eind = 0.0
    for nummer, cue in enumerate(cues, start=1):
        try:
            begin = _tijd_in_seconden(cue, "begin", fps)
            eind = _tijd_in_seconden(cue, "eind", fps)
        except (KeyError, ValueError) as fout:
            problemen.append(f"cue {nummer}: {fout}")
            continue
        if eind <= begin:
            problemen.append(f"cue {nummer}: het einde ligt niet na het begin")
        if begin + 1e-6 < vorige_eind:
            problemen.append(f"cue {nummer}: overlapt met de vorige cue")
        vorige_eind = max(vorige_eind, eind)
        tekst = str(cue.get("tekst", "")).strip()
        blokken.append(f"{nummer}\n{srt_tijd(begin)} --> {srt_tijd(eind)}\n{tekst}\n")
    inhoud = "\n".join(blokken) + ("\n" if blokken else "")
    pad = _tekst(doel / "ondertiteling.srt", inhoud)
    return {"doel": str(pad), "aantal": len(blokken), "problemen": problemen}


def _tijd_in_seconden(cue: dict, sleutel: str, fps: float) -> float:
    """Een `begin`/`eind` als seconden: een getal, een kloktekst of een tijdcode."""
    waarde = cue[sleutel]
    if isinstance(waarde, str) and waarde.count(":") == 3:
        return tijdcode_naar_frames(waarde, fps) / fps
    return _naar_seconden(waarde)


# ==========================================================================
# 227: planningstool — draaidagen importeren
# ==========================================================================

def planning_inlezen(pad: str | Path, *, schrijf_naar: str | Path | None = None) -> dict:
    """227 — Lees draaidagen in uit de planning van een andere tool.

    Een `.json`-bestand met een lijst, of een `.csv` met koppen. Elke dag is een
    regel met `datum` en `productie` (en verder alles wat er staat). Onbruikbare
    regels worden apart gemeld; het resultaat kan desgewenst naar `schrijf_naar`.
    """
    pad = Path(pad).expanduser()
    if not pad.is_file():
        raise FileNotFoundError(f"Geen planningsbestand: {pad}")
    ruw: list[dict] = []
    if pad.suffix.casefold() == ".json":
        gegevens = json.loads(pad.read_text(encoding="utf-8"))
        ruw = gegevens if isinstance(gegevens, list) else gegevens.get("dagen", [])
    else:
        with pad.open(encoding="utf-8", newline="") as stream:
            ruw = list(csv.DictReader(stream))
    dagen, onbruikbaar = [], []
    for regel in ruw:
        datum = str(regel.get("datum", "")).strip()
        productie = str(regel.get("productie", "")).strip()
        if not datum or not productie:
            onbruikbaar.append(regel)
            continue
        dagen.append({"datum": datum, "productie": productie,
                      "kaarten": int(regel.get("kaarten") or 0),
                      "locatie": str(regel.get("locatie", "")).strip()})
    dagen.sort(key=lambda d: d["datum"])
    if schrijf_naar:
        _tekst(schrijf_naar, json.dumps({"dagen": dagen}, ensure_ascii=False, indent=2) + "\n")
    return {"bron": str(pad), "dagen": dagen, "aantal": len(dagen),
            "eerste": dagen[0]["datum"] if dagen else None,
            "laatste": dagen[-1]["datum"] if dagen else None,
            "onbruikbaar": len(onbruikbaar)}


# ==========================================================================
# 229: weekrapport per e-mail — een RFC822-bestand
# ==========================================================================

def weekrapport_email(gegevens: dict, pad: str | Path, *, van: str, aan: str,
                      onderwerp: str | None = None) -> dict:
    """229 — Stel het weekrapport samen als een echt e-mailbestand (.eml).

    Er wordt niets verstuurd — daar is een mailserver of sleutel voor nodig — maar
    het bericht is volledig opgebouwd volgens RFC822, met koppen en een leesbare
    tekst. Zo kan het bestand in elk mailprogramma worden geopend en verstuurd.
    """
    week = str(gegevens.get("week", ""))
    onderwerp = onderwerp or f"Weekrapport innames {week}".strip()
    regels = [
        f"Weekrapport innames — {week}".strip(),
        "",
        f"Kaarten ingenomen : {gegevens.get('kaarten', 0)}",
        f"Verwerkt         : {gegevens.get('bytes', 0) / 1000 ** 4:.2f} TB",
        f"Afgerond         : {gegevens.get('afgerond', 0)}",
        f"Mislukt          : {gegevens.get('mislukt', 0)}",
        "",
        "Met vriendelijke groet,",
        "Werdens Media",
    ]
    bericht = EmailMessage()
    bericht["From"] = van
    bericht["To"] = aan
    bericht["Subject"] = onderwerp
    bericht["Date"] = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    bericht.set_content("\n".join(regels) + "\n")
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    pad.write_bytes(bericht.as_bytes())
    return {"doel": str(pad), "van": van, "aan": aan, "onderwerp": onderwerp,
            "bytes": pad.stat().st_size}


# ==========================================================================
# 230: statuskaart op een dashboard
# ==========================================================================

def dashboard_status(gegevens: dict, doel: str | Path) -> dict:
    """230 — Zet de innamestatus op een bestaand intern dashboard.

    Er wordt een `status.json` geschreven dat een dashboard kan inlezen, plus een
    `statuskaart.html` met een kaartje dat je zo in een pagina kunt opnemen. De
    status wordt als 'bezig', 'klaar' of 'storing' doorgegeven.
    """
    doel = Path(doel).expanduser()
    status = str(gegevens.get("status", "bezig"))
    kaart = {
        "status": status,
        "productie": str(gegevens.get("productie", "")),
        "kaart": str(gegevens.get("kaart", "")),
        "voortgang": float(gegevens.get("voortgang", 0.0)),
        "bijgewerkt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    json_pad = _tekst(doel / "status.json", json.dumps(kaart, ensure_ascii=False, indent=2) + "\n")
    from xml.sax.saxutils import escape
    html = (
        '<article class="werdens-status">\n'
        f'  <h2>{escape(kaart["productie"] or "inname")}</h2>\n'
        f'  <p>Kaart {escape(kaart["kaart"])} — <strong>{status}</strong></p>\n'
        f'  <progress value="{kaart["voortgang"]:.0f}" max="100"></progress>\n'
        f'  <p class="bijgewerkt">bijgewerkt: {kaart["bijgewerkt"]}</p>\n'
        "</article>\n"
    )
    html_pad = _tekst(doel / "statuskaart.html", html)
    return {"doel": str(doel), "json": str(json_pad), "html": str(html_pad), "status": status}


# ==========================================================================
# 231: melding in een teamkanaal — een webhook-payload
# ==========================================================================

#: De sleutel die elk kanaal in zijn payload verwacht.
KANAAL_SLEUTEL = {"slack": "text", "discord": "content", "teams": "text"}


def teamkanaal_melding(tekst: str, pad: str | Path, *, kanaal: str = "slack",
                       productie: str = "") -> dict:
    """231 — Stel een bericht voor een teamkanaal samen als webhook-payload.

    Slack, Discord en Teams verwachten elk een eigen vorm. De payload wordt als
    JSON weggeschreven en is klaar om naar de webhook-URL te sturen; dat versturen
    zelf doet deze functie niet (daar hoort een URL en een account bij).
    """
    kanaal = kanaal.casefold()
    if kanaal not in KANAAL_SLEUTEL:
        raise ValueError("Kies een kanaal: slack, discord of teams")
    regel = f"{productie}: {tekst}".strip(": ").strip()
    if kanaal == "teams":
        payload = {
            "@type": "MessageCard", "@context": "http://schema.org/extensions",
            "summary": productie or "inname", "title": "Werdens Media — inname",
            "text": regel,
        }
    else:
        payload = {KANAAL_SLEUTEL[kanaal]: regel}
    pad = _tekst(pad, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return {"kanaal": kanaal, "doel": str(pad), "payload": payload, "tekst": regel}


# ==========================================================================
# 232: agenda — een echt .ics-bestand
# ==========================================================================

def _ics_moment(moment: datetime) -> str:
    """Een moment in ICS-notatie (UTC, eindigend op Z)."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def agenda_ics(innames: list[dict], pad: str | Path, *, naam: str = "Werdens") -> dict:
    """232 — Zet geplande innames in een agenda als .ics-bestand.

    Elke inname is een regel met `titel`, `begin` en `eind` (datetime) en
    eventueel `locatie`. Het bestand volgt iCalendar, dus elke agenda-app leest het.
    Regels worden op de iCalendar-manier gevouwen en tekst wordt geëscaped.
    """
    kop = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:-//{naam}//innames//NL",
           "CALSCALE:GREGORIAN"]
    voet = ["END:VCALENDAR"]
    regels = list(kop)
    for nummer, inname in enumerate(innames, start=1):
        begin = inname["begin"]
        eind = inname.get("eind") or begin
        if isinstance(begin, str):
            begin = datetime.fromisoformat(begin)
        if isinstance(eind, str):
            eind = datetime.fromisoformat(eind)
        gebeurtenis = [
            "BEGIN:VEVENT",
            f"UID:inname-{nummer}-{_ics_moment(begin)}@werdens",
            f"DTSTAMP:{_ics_moment(datetime.now(timezone.utc))}",
            f"DTSTART:{_ics_moment(begin)}",
            f"DTEND:{_ics_moment(eind)}",
            f"SUMMARY:{_ics_escape(str(inname.get('titel', 'inname')))}",
        ]
        if inname.get("locatie"):
            gebeurtenis.append(f"LOCATION:{_ics_escape(str(inname['locatie']))}")
        gebeurtenis.append("END:VEVENT")
        regels.extend(_vouw(regel) for regel in gebeurtenis)
    regels.extend(voet)
    pad = _tekst(pad, "\r\n".join(regels) + "\r\n")
    return {"doel": str(pad), "aantal": len(innames)}


def _ics_escape(tekst: str) -> str:
    """Ontsnap komma's, puntkomma's en regeleindes zoals iCalendar voorschrijft."""
    return (tekst.replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def _vouw(regel: str, breedte: int = 75) -> str:
    """Vouw een lange regel op de iCalendar-manier (een spatie aan het begin)."""
    if len(regel.encode("utf-8")) <= breedte:
        return regel
    stukken, huidig = [], ""
    for teken in regel:
        if len((huidig + teken).encode("utf-8")) > breedte:
            stukken.append(huidig)
            huidig = " " + teken
        else:
            huidig += teken
    stukken.append(huidig)
    return "\r\n".join(stukken)


# ==========================================================================
# 233: backupsoftware — een taak plus de opdrachtregel
# ==========================================================================

#: De gereedschappen waarmee de taak kan samenwerken.
BACKUP_GEREEDSCHAP = ("restic", "borg", "rclone", "rsync")


def backup_taak(profiel: dict, doel: str | Path) -> dict:
    """233 — Werk samen met bestaande back-upprogramma's.

    Van een profiel (`gereedschap`, `bron`, `bestemming`, eventueel `label` en
    `plan`) wordt een taakbestand (JSON) gemaakt én de bijbehorende opdrachtregel.
    Zo kan de software de opdracht klaarzetten die het al draaiende back-upprogramma
    zelf uitvoert. Er wordt niets gestart.
    """
    gereedschap = str(profiel.get("gereedschap", "")).casefold()
    if gereedschap not in BACKUP_GEREEDSCHAP:
        raise ValueError("Kies een gereedschap: " + ", ".join(BACKUP_GEREEDSCHAP))
    bron = str(profiel.get("bron", ""))
    bestemming = str(profiel.get("bestemming", ""))
    if not bron or not bestemming:
        raise ValueError("Een back-uptaak vraagt een bron en een bestemming")
    taak = {
        "gereedschap": gereedschap, "bron": bron, "bestemming": bestemming,
        "label": str(profiel.get("label", "inname")), "plan": str(profiel.get("plan", "")),
        "opdracht": _backup_opdracht(gereedschap, bron, bestemming),
    }
    pad = _tekst(doel / "backuptaak.json", json.dumps(taak, ensure_ascii=False, indent=2) + "\n")
    return {"gereedschap": gereedschap, "doel": str(pad), "opdracht": taak["opdracht"]}


def _backup_opdracht(gereedschap: str, bron: str, bestemming: str) -> str:
    """De opdrachtregel die het back-upprogramma zelf uitvoert."""
    if gereedschap == "restic":
        return f"restic -r {bestemming} backup {bron}"
    if gereedschap == "borg":
        return f"borg create {bestemming}::{bron}"
    if gereedschap == "rclone":
        return f"rclone sync {bron} {bestemming}"
    return f"rsync -a --delete {bron} {bestemming}"


# ==========================================================================
# 234: wachtwoordkluis — een invoerbestand voor een bestaande kluis
# ==========================================================================

#: De kolommen die Bitwarden (en daarmee veel kluizen) bij invoer verwachten.
KLUIS_KOLOMMEN = ("folder", "favorite", "type", "name", "notes", "login_uri",
                  "login_username", "login_password")


def wachtwoordkluis(geheimen: list[dict], pad: str | Path, *, map_naam: str = ""
                    ) -> dict:
    """234 — Beheer sleutels veilig in een bestaande wachtwoordkluis.

    De geheimen worden als CSV geschreven in de vorm die Bitwarden-kluizen bij
    invoer lezen: `name`, `login_username`, `login_password` en `login_uri`. Zo
    hoef je de sleutels maar één keer over te tikken en staan ze daarna op één
    beveiligde plek. Het bestand is platte tekst: berg het netjes op.
    """
    buffer = io.StringIO()
    schrijver = csv.DictWriter(buffer, fieldnames=list(KLUIS_KOLOMMEN), lineterminator="\n")
    schrijver.writeheader()
    for geheim in geheimen:
        schrijver.writerow({
            "folder": map_naam or str(geheim.get("map", "")),
            "favorite": "1" if geheim.get("favoriet") else "0",
            "type": "login",
            "name": str(geheim.get("naam", "")),
            "notes": str(geheim.get("notitie", "")),
            "login_uri": str(geheim.get("url", "")),
            "login_username": str(geheim.get("gebruikersnaam", "")),
            "login_password": str(geheim.get("wachtwoord", "")),
        })
    pad = _tekst(pad, buffer.getvalue())
    return {"doel": str(pad), "aantal": len(geheimen), "kolommen": list(KLUIS_KOLOMMEN)}


# ==========================================================================
# 235: cameratools — een genormaliseerd camerarapport
# ==========================================================================

def cameratools_rapport(pad: str | Path, doel: str | Path) -> dict:
    """235 — Werk samen met de uitleesprogramma's van de camera's.

    Een camerarapport (CSV) van zo'n programma wordt ingelezen en genormaliseerd:
    de kolommen `clip`, `camera`, `tijdcode` en `duur` worden er in vaste namen
    uitgehaald, wat er ontbreekt wordt gemeld. Het resultaat gaat als CSV naar
    `doel`, zodat elk programma hetzelfde leest.
    """
    pad = Path(pad).expanduser()
    if not pad.is_file():
        raise FileNotFoundError(f"Geen camerarapport: {pad}")
    with pad.open(encoding="utf-8", newline="") as stream:
        lezer = csv.DictReader(stream)
        kolommen = [k.casefold() for k in (lezer.fieldnames or [])]
        regels = list(lezer)

    def veld(regel: dict, *namen: str) -> str:
        for sleutel in regel:
            if sleutel.casefold() in namen:
                return str(regel[sleutel]).strip()
        return ""

    uit, ontbrekend = [], []
    for regel in regels:
        clip = veld(regel, "clip", "name", "naam", "bestand")
        camera = veld(regel, "camera", "body", "toestel")
        tijdcode = veld(regel, "tijdcode", "tc", "timecode")
        duur = veld(regel, "duur", "duration", "lengte")
        if not clip:
            ontbrekend.append("een regel zonder clipnaam")
        uit.append({"clip": clip, "camera": camera, "tijdcode": tijdcode, "duur": duur})
    buffer = io.StringIO()
    schrijver = csv.DictWriter(buffer, fieldnames=["clip", "camera", "tijdcode", "duur"],
                               lineterminator="\n")
    schrijver.writeheader()
    schrijver.writerows(uit)
    doel_pad = _tekst(doel / "camerarapport.csv", buffer.getvalue())
    return {"bron": str(pad), "doel": str(doel_pad), "aantal": len(uit),
            "kolommen": kolommen, "ontbrekend": ontbrekend}


# ==========================================================================
# Overzicht
# ==========================================================================

def beschrijf() -> str:
    """Een leesbare tabel van deze groep voor op de opdrachtregel."""
    regels = ["Koppelingen met andere software (250-boek 220-235)", ""]
    regels.append(f"{'NR':<5}{'OPTIE':<34}FUNCTIE")
    regels.append("-" * 70)
    for nummer, titel, functie in OPTIES:
        regels.append(f"{nummer:<5}{titel:<34}{functie}")
    regels += ["", "Optie 228 (Boekhouding) staat op 'af' en wordt hier niet herhaald.",
               "Er wordt niets het netwerk op gestuurd; alleen bestanden geschreven."]
    return "\n".join(regels)
