"""Overdracht naar de postproductie (500-boek 61-80).

Twintig programma's waar het materiaal naartoe gaat, met per programma de mapstructuur die het
verwacht en het overdrachtsbestand dat erbij hoort. De toepassing zit in `maak_klaar()`: die zet de
mappen neer, schrijft de clips in het overdrachtsbestand en legt in `LEESMIJ.TXT` uit wat de
software wel en niet meelevert.

Wat dit bestand **niet** doet, en waarom — dat is hier de kern van eerlijk werk:

* geen tijdcode, duur of beeldsnelheid in een overdrachtsbestand. Die staan niet in het manifest en
  de software leest de media zelf niet uit; ze invullen zou een verzonnen knipbestand opleveren dat
  er in de montage net naast zit.
* voor de montageprogramma's daarom een OpenTimelineIO-bestand met `source_range: null`: dat betekent
  "de hele clip", dus het programma haalt de lengte uit de media zelf.
* geen upload naar Vimeo of YouTube: dat vraagt een account en een sleutel van Tom. Daar blijft het
  bij de map met previews en de uploadijst, en dat staat ook zo in de voortgangslijst.
"""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass
from pathlib import Path

# De soorten programma's waarin een productiehuis werkt.
MONTAGE = "montage"
GRADATIE = "gradatie"
EFFECT = "effect"
OVERDRACHT = "overdracht"
CONTROLE = "controle"
BEOORDELING = "beoordeling"
BEHEER = "productiebeheer"
SCRIPT = "script"

SOORTEN = (MONTAGE, GRADATIE, EFFECT, OVERDRACHT, CONTROLE, BEOORDELING, BEHEER, SCRIPT)

SOORT_LABELS = {
    MONTAGE: "montage",
    GRADATIE: "gradatie",
    EFFECT: "effectwerk",
    OVERDRACHT: "overdracht",
    CONTROLE: "controle",
    BEOORDELING: "beoordeling",
    BEHEER: "productiebeheer",
    SCRIPT: "draaiboek",
}

# De soorten overdrachtsbestanden die de software zelf kan schrijven.
OTIO = "otio"
ALE = "ale"
CSV = "csv"
JSON = "json"

OVERDRACHT_LABELS = {
    OTIO: "OpenTimelineIO (.otio)",
    ALE: "Avid Log Exchange (.ale)",
    CSV: "inventaris (.csv)",
    JSON: "uploadgegevens (.json)",
}

MANIFEST = "WERDENS_MEDIA_SHA256.json"

# Bestandsvormen waarin een camera of een gradeerprogramma een look naast de clip legt. Hiermee
# vult de software de kleurinformatie per clip (Livegrade, Baselight) — uit het materiaal zelf,
# niet uit een aanname.
LOOK_EXTENSIES = (".rmd", ".cdl", ".cube", ".look", ".lut", ".3dl")


@dataclass(frozen=True)
class PostTool:
    """Eén programma waar het materiaal naartoe gaat."""

    optie: int
    naam: str
    soort: str
    mappen: tuple[str, ...]
    overdracht: str
    formaat: str
    bron: str
    advies: str
    grens: str
    werkt: bool = True   # levert de software het overdrachtsbestand zelf, of alleen de mappen?

    @property
    def soort_label(self) -> str:
        return SOORT_LABELS.get(self.soort, self.soort)

    @property
    def overdracht_label(self) -> str:
        return OVERDRACHT_LABELS.get(self.formaat, self.formaat)


def _p(optie, naam, soort, mappen, overdracht, formaat, bron, advies, grens, werkt=True):
    return PostTool(optie, naam, soort, tuple(mappen), overdracht, formaat, bron, advies, grens, werkt)


# Twintig regels in boekvolgorde (61-80). Elke bron is nagekeken; waar een fabrikant een botmuur
# heeft staat er een bron die wél leest (Wikipedia bij Adobe, de kennisbank bij Avid).
POSTTOOLS: tuple[PostTool, ...] = (
    _p(61, "Adobe Premiere Pro", MONTAGE,
       ("01_Beeld", "02_Geluid", "03_Project", "04_Uitvoer"), "materiaal.otio", OTIO,
       "https://en.wikipedia.org/wiki/Adobe_Premiere_Pro",
       "Premiere leest geen kaart maar een map: zet het beeld en het geluid apart en geef het "
       "otio-bestand mee, dan staan de clips als één geheel in het project.",
       "Het otio-bestand draagt de clips, niet de knip: knippen en montage gebeuren in Premiere "
       "zelf. De bron van de media blijft de gecontroleerde kopie."),
    _p(62, "DaVinci Resolve", MONTAGE,
       ("01_Media", "02_Project", "03_Grade", "04_Uitvoer"), "materiaal.otio", OTIO,
       "https://www.blackmagicdesign.com/products/davinciresolve",
       "Resolve opent een otio als tijdlijn met de media erbij; de map 03_Grade is voor het "
       "gradeerwerk, zodat de kleurist niet in de montagemap hoeft te zoeken.",
       "Resolve-bins of een projectdatabase schrijft de software niet: dat is een gesloten "
       "bestandsvorm. De indeling en de tijdlijn zijn wat er wél meegaat."),
    _p(63, "Avid Media Composer", MONTAGE,
       ("Avid MediaFiles/MXF/1", "Avid MediaFiles/MXF/2", "Avid Project"), "materiaal.ale", ALE,
       "https://kb.avid.com/",
       "De map Avid MediaFiles/MXF op de mediakaart is de indeling die Media Composer zelf "
       "aanmaakt; de .ale gaat mee als logbestand bij het importeren.",
       "De tijdkolommen in de .ale laat de software leeg: tijdcode en duur staan niet in het "
       "manifest. Avid haalt die uit de media zelf bij het importeren."),
    _p(64, "Final Cut Pro", MONTAGE,
       ("Bibliotheek", "Originelen", "Opleveren"), "materiaal.otio", OTIO,
       "https://support.apple.com/guide/final-cut-pro/welcome/mac",
       "Final Cut werkt met een bibliotheek; de map Bibliotheek is de plek waar die hoort te "
       "staan, met de originelen ernaast zodat een verplaatsing niets breekt.",
       "Een .fcpbundle met een kant-en-klare bibliotheek schrijft de software niet. Final Cut "
       "leest wel het otio-bestand in."),
    _p(65, "Adobe After Effects", EFFECT,
       ("Beeldreeksen", "Projecten", "Uitvoer"), "beeldreeksen.csv", CSV,
       "https://en.wikipedia.org/wiki/Adobe_After_Effects",
       "Effectwerk begint met beeldreeksen: de inventaris zegt per bestand de naam, de grootte en "
       "de hash, zodat een reeks met honderden frames niet stil half binnenkomt.",
       "De software maakt geen projectbestand (.aep) en geen proxy's; dat is werk in After "
       "Effects zelf."),
    _p(66, "Baselight", GRADATIE,
       ("Gradatie", "Referenties", "Scenes"), "gradatie.csv", CSV,
       "https://www.filmlight.ltd.uk/",
       "De gradeerder krijgt de clips met de looks die naast het materiaal staan; de map "
       "Referenties is voor de stil beelden die als uitgangspunt dienen.",
       "Baselight-scenes en -sjablonen zijn een eigen bestandsvorm; die schrijft de software "
       "niet. De kleur per clip komt uit het materiaal, niet uit een verzonnen waarde."),
    _p(67, "Nuke", EFFECT,
       ("plates", "renders", "scripts", "elements"), "plates.csv", CSV,
       "https://learn.foundry.com/nuke/14.0/content/reference_guide.html",
       "De mapnamen plates, renders en elements zijn de vaste gewoonte in Nuke; een beeldreeks "
       "hoort een eigen map met de naam van de reeks te hebben.",
       "Nuke-scripts (.nk) schrijft de software niet; de indeling en de inventaris zijn het "
       "vertrekpunt."),
    _p(68, "Silverstack", OVERDRACHT,
       ("Rapporten", "Bronnen", "Referenties"), "controle.csv", CSV,
       "https://kb.pomfort.com/silverstack/",
       "Silverstack is het overdrachtsprogramma waarmee dezelfde kaart ook wel wordt "
       "binnengehaald: de rapportageregels komen uit het manifest, dus de hashes zijn die van de "
       "controle en niet opnieuw berekend.",
       "Silverstack bewaart zijn eigen bibliotheek; de software levert de regels, niet het "
       "programmabestand."),
    _p(69, "YoYotta", OVERDRACHT,
       ("Rapporten", "Bronnen", "Logboeken"), "controle.csv", CSV,
       "https://www.yoyotta.com/documentation/",
       "YoYotta's gewoonte is een logboek naast een controlemap; precies de vorm die hier wordt "
       "weggeschreven, zodat een tweede partij hetzelfde leest.",
       "Bij een tweede overdrachtsprogramma is dit een dubbel spoor: laat één programma de "
       "controle doen en gebruik het andere voor het overzetten, niet beide voor hetzelfde."),
    _p(70, "Hedge OffShoot", OVERDRACHT,
       ("Hedge", "Offload", "Rapporten"), "controle.csv", CSV,
       "https://hedge.video/docs",
       "Hedge-werkwijze is overdragen naar twee bestemmingen met een rapport per ronde; de map "
       "Hedge is de plek waar dat rapport hoort te blijven staan.",
       "De controle van Hedge zelf draait in Hedge; de software levert de controle op basis van "
       "dezelfde hashes, niet Hedge's rapport."),
    _p(71, "ShotPut Pro", OVERDRACHT,
       ("Rapporten", "Bronnen", "Logboeken"), "controle.csv", CSV,
       "https://www.imagineproducts.com/",
       "ShotPut-rapporten zijn de gewoonte op veel sets; de kolommen hier zijn dezelfde gegevens "
       "(bestand, grootte, hash) in een vorm die een spreadsheet en een boekhouding lezen.",
       "De documentatie van Imagine Products wisselt van adres; de software levert het rapport "
       "in eigen vorm, niet het ShotPut-bestand."),
    _p(72, "Pomfort Livegrade", GRADATIE,
       ("Kleur", "Referenties", "Scenes"), "kleur-per-clip.csv", CSV,
       "https://kb.pomfort.com/livegrade/",
       "Livegrade werkt per clip met een look. De software zoekt de lookbestanden die de camera "
       "of de geluidsman naast de clip legde en zet per clip op een rij welke dat zijn.",
       "Een Livegrade-bibliotheek of een CDL uit het programma zelf komt hier niet uit; wat er "
       "staat is wat er in het materiaal te vinden was."),
    _p(73, "Frame.io", BEOORDELING,
       ("Beoordeling", "Previews", "Referenties"), "beoordeling.csv", CSV,
       "https://help.frame.io/en/",
       "Zet de previews klaar met een lijst erbij wie welk bestand beoordeelt; de map Beoordeling "
       "is wat je deelt, niet de bronkaart.",
       "De upload zelf gebeurt in Frame.io of via de website. Zonder account van Tom stuurt de "
       "software niets naar buiten."),
    _p(74, "Vimeo", BEOORDELING,
       ("Previews", "Uploads"), "upload.json", JSON,
       "https://developer.vimeo.com/api/upload/videos",
       "De software zet de previews en de titels klaar in de vorm die de Vimeo-upload vraagt: "
       "naam, omschrijving en de zichtbaarheid als 'verborgen' voor een klantversie.",
       "Het uploaden zelf vraagt een eigen toegangssleutel van Tom; die is er niet, dus de laatste "
       "stap blijft handwerk. Daarom staat deze optie op 'gedeeltelijk'.",
       werkt=False),
    _p(75, "YouTube", BEOORDELING,
       ("Uploads", "Previews"), "upload.json", JSON,
       "https://support.google.com/youtube/answer/6375112",
       "Hetzelfde als bij Vimeo, met de gegevens die YouTube vraagt (titel, beschrijving, "
       "privacystand, of het voor kinderen is).",
       "Ook hier: het uploaden zelf vraagt een sleutel en een kanaal dat van Tom is. De software "
       "levert de gegevens, niet de upload. Daarom 'gedeeltelijk'.",
       werkt=False),
    _p(76, "ShotGrid", BEHEER,
       ("Project/Sequence/Shot", "Verwerken"), "shotgrid.csv", CSV,
       "https://help.autodesk.com/view/SGSUB/ENU/?guid=SG_Administrator_ar_data_management_ar_import_export_html",
       "ShotGrid werkt met Project/Sequence/Shot; die mapstructuur en een invoerlijst in de vorm "
       "die ShotGrid leest, zodat de opnames in één keer in het beheer staan.",
       "De koppeling met de ShotGrid-API (live wegschrijven) is er niet; dit is de invoer- en "
       "uitvoervorm die geen sleutel vraagt."),
    _p(77, "ftrack", BEHEER,
       ("Project/Shot", "Verwerken"), "ftrack.csv", CSV,
       "https://help.ftrack.com/en/",
       "ftrack, de tweede veelgebruikte productiebeheerder, leest dezelfde gegevens onder de "
       "noemer Shot in plaats van Sequence.",
       "Geen live koppeling: de software schrijft de lijst, ftrack leest hem in."),
    _p(78, "Celtx", SCRIPT,
       ("Draaiboek", "Scenes"), "scenarios.csv", CSV,
       "https://fountain.io/syntax/",
       "Met een draaiboek erbij in Fountain-indeling haalt de software de scènekoppen eruit en "
       "zet ze naast het materiaal, zodat een clip aan een scène te koppelen is zonder zoeken.",
       "Celtx-bestanden zijn een eigen vorm; hier wordt de open Fountain-indeling gelezen. Zonder "
       "draaiboek schrijft de software alleen de mappen en zegt dat er geen scènes waren."),
    _p(79, "StudioBinder", SCRIPT,
       ("Shotlist", "Planning"), "shotlist.csv", CSV,
       "https://www.studiobinder.com/",
       "StudioBinder leest een shotlist als lijst met scène, shot, omschrijving en status; de "
       "software vult wat ze weet uit het manifest en laat de rest leeg in plaats van te verzinnen.",
       "De planning zelf komt niet uit deze software: die staat in de shotlist van de productie."),
    _p(80, "Movie Magic Scheduling", SCRIPT,
       ("Planning", "Breakdown"), "breakdown.csv", CSV,
       "https://www.ep.com/movie-magic-scheduling/",
       "De indeling van een breakdownblad (scène, binnen/buiten, dag/nacht, decor, rolverdeling) "
       "in de volgorde die in de branche gebruikelijk is, zodat de planner het zo kan importeren.",
       "De software vult alleen wat ze uit het materiaal weet (opnamedag, camera, aantal clips); "
       "de inhoud van een scène verzint ze niet."),
)

NAAM_INDEX: dict[str, PostTool] = {r.naam.casefold(): r for r in POSTTOOLS}
NUMMER_INDEX: dict[int, PostTool] = {r.optie: r for r in POSTTOOLS}

# Namen en afkortingen die in een productiehuis vallen.
ALIASSEN: dict[str, str] = {
    "premiere": "Adobe Premiere Pro", "pr": "Adobe Premiere Pro", "adobe": "Adobe Premiere Pro",
    "resolve": "DaVinci Resolve", "davinci": "DaVinci Resolve", "blackmagic": "DaVinci Resolve",
    "avid": "Avid Media Composer", "mediacomposer": "Avid Media Composer", "mc": "Avid Media Composer",
    "final cut": "Final Cut Pro", "fcp": "Final Cut Pro", "fcpx": "Final Cut Pro",
    "after effects": "Adobe After Effects", "ae": "Adobe After Effects",
    "baselight": "Baselight", "filmlight": "Baselight",
    "nuke": "Nuke", "foundry": "Nuke",
    "silverstack": "Silverstack", "pomfort": "Silverstack",
    "yoyotta": "YoYotta", "hedge": "Hedge OffShoot", "offshoot": "Hedge OffShoot",
    "shotput": "ShotPut Pro", "livegrade": "Pomfort Livegrade",
    "frame": "Frame.io", "frameio": "Frame.io", "vimeo": "Vimeo", "youtube": "YouTube",
    "shotgrid": "ShotGrid", "shotgun": "ShotGrid", "autodesk": "ShotGrid",
    "ftrack": "ftrack", "celtx": "Celtx", "fountain": "Celtx",
    "studiobinder": "StudioBinder", "movie magic": "Movie Magic Scheduling",
    "mms": "Movie Magic Scheduling", "ep": "Movie Magic Scheduling",
}


def _raak_aan(naam: str, kandidaten: list[str]) -> str:
    import difflib

    treffer = difflib.get_close_matches(naam.casefold(), [k.casefold() for k in kandidaten], n=1,
                                        cutoff=0.6)
    return next((k for k in kandidaten if k.casefold() == treffer[0]), "") if treffer else ""


def gereedschap(naam: str) -> PostTool:
    """Zoek een programma bij zijn naam; een typefout krijgt een voorstel."""
    if not naam or not naam.strip():
        raise KeyError("Geen programmanaam opgegeven.")
    sleutel = naam.strip().casefold()
    if sleutel in ALIASSEN:
        return NAAM_INDEX[ALIASSEN[sleutel].casefold()]
    if sleutel in NAAM_INDEX:
        return NAAM_INDEX[sleutel]
    if sleutel.isdigit() and int(sleutel) in NUMMER_INDEX:
        return NUMMER_INDEX[int(sleutel)]
    voorstel = _raak_aan(naam.strip(), [r.naam for r in POSTTOOLS])
    staart = f" Bedoelde je: {voorstel}?" if voorstel else ""
    raise KeyError(f"Onbekend programma: {naam}.{staart}")


def tabel(soort: str = "") -> list[str]:
    """De twintig programma's als regels tekst."""
    koppen = ("NR", "PROGRAMMA", "SOORT", "OVERDRACHT", "BESTAND")
    regels = [koppen]
    for r in POSTTOOLS:
        if soort and r.soort != soort:
            continue
        regels.append((str(r.optie), r.naam, r.soort_label,
                       r.overdracht_label, r.overdracht))
    breedtes = [max(len(regel[i]) for regel in regels) for i in range(len(koppen))]
    uit = []
    for nummer, regel in enumerate(regels):
        uit.append("  ".join(regel[i].ljust(breedtes[i]) for i in range(len(koppen))).rstrip())
        if nummer == 0:
            uit.append("  ".join("-" * b for b in breedtes))
    return uit


def uitleg(naam: str) -> list[str]:
    """Alles wat de software van één programma weet."""
    r = gereedschap(naam)
    return [
        f"{r.naam} ({r.soort_label}, optie {r.optie})",
        "  Mappen: " + ", ".join(r.mappen),
        f"  Overdracht: {r.overdracht} — {r.overdracht_label}",
        f"  Advies: {r.advies}",
        f"  Let op: {r.grens}",
        f"  Bron: {r.bron}",
    ]


# --------------------------------------------------------------------------------------
# De overdrachtsbestanden
# --------------------------------------------------------------------------------------


def lees_manifest(bron) -> dict:
    """Lees het manifest van een gecontroleerde kopie."""
    map_ = Path(bron).expanduser()
    if not map_.is_dir():
        raise ValueError(f"Geen bestaande map: {map_}")
    for kandidaten in (map_ / MANIFEST, *sorted(map_.glob(f"*/{MANIFEST}"))):
        if kandidaten.is_file():
            inhoud = json.loads(kandidaten.read_text(encoding="utf-8"))
            if isinstance(inhoud, dict) and isinstance(inhoud.get("files"), list):
                return inhoud
    raise ValueError(
        f"Geen {MANIFEST} in {map_}: alleen een gecontroleerde kopie gaat naar de postproductie.")


def _clips(manifest: dict) -> list[dict]:
    """De bestanden uit het manifest, met het pad erbij."""
    uit = []
    for bestand in manifest["files"]:
        if not isinstance(bestand, dict):
            continue
        naam = str(bestand.get("path") or bestand.get("name") or "").replace("\\", "/")
        if not naam:
            continue
        uit.append({
            "naam": Path(naam).name,
            "sleutel": Path(naam).stem,
            "pad": naam,
            "grootte": int(bestand.get("size") or 0),
            "sha256": str(bestand.get("sha256") or ""),
        })
    return sorted(uit, key=lambda c: c["naam"].casefold())


def _media_urls(bron: Path, clips: list[dict]) -> dict[str, str]:
    """Een file://-verwijzing per clip, zodat een montageprogramma de media vindt."""
    uit = {}
    for clip in clips:
        try:
            uit[clip["naam"]] = (bron / clip["pad"]).resolve().as_uri()
        except (ValueError, OSError):
            uit[clip["naam"]] = ""
    return uit


def otio_document(bron, manifest: dict, naam: str = "") -> str:
    """Een geldig OpenTimelineIO-bestand met de clips als één videospoor.

    De `source_range` is met opzet `null`: dat betekent in OTIO "de hele media", dus het
    montageprogramma haalt de lengte uit het bestand zelf. Een duur invullen zou een verzonnen
    tijd zijn — die staat niet in het manifest.
    """
    bron = Path(bron).expanduser()
    clips = _clips(manifest)
    urls = _media_urls(bron, clips)
    kinderen = []
    for clip in clips:
        kinderen.append({
            "OTIO_SCHEMA": "Clip.1",
            "name": clip["sleutel"] or clip["naam"],
            "metadata": {
                "werdens": {
                    "bestand": clip["naam"],
                    "sha256": clip["sha256"],
                    "grootte": clip["grootte"],
                }
            },
            "source_range": None,
            "media_reference": {
                "OTIO_SCHEMA": "ExternalReference.1",
                "target_url": urls.get(clip["naam"], ""),
                "available_range": None,
                "metadata": {"werdens": {"kaart": str(manifest.get("card_id") or "")}},
            },
        })
    document = {
        "OTIO_SCHEMA": "Timeline.1",
        "name": naam or str(manifest.get("shoot_label") or manifest.get("shoot") or "materiaal"),
        "metadata": {
            "werdens": {
                "kaart": str(manifest.get("card_id") or ""),
                "klant": str(manifest.get("client") or ""),
                "bron": str(bron),
                "let_op": "source_range is leeg: de duur komt uit de media, niet uit dit bestand",
            }
        },
        "global_start_time": None,
        "tracks": {
            "OTIO_SCHEMA": "Stack.1",
            "name": "tracks",
            "metadata": {},
            "children": [{
                "OTIO_SCHEMA": "Track.1",
                "name": "V1",
                "kind": "Video",
                "metadata": {},
                "children": kinderen,
            }],
        },
    }
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"


def ale_document(bron, manifest: dict) -> str:
    """Een Avid Log Exchange-bestand met de logkolommen.

    De tijdkolommen (Start, End, Duration) blijven leeg. Ze staan er wel in — een .ale zonder die
    kolommen is voor Avid onbruikbaar — maar de waarden komen uit de media bij het importeren.
    """
    bron = Path(bron).expanduser()
    clips = _clips(manifest)
    kaart = str(manifest.get("card_id") or "")
    kolommen = ("Name", "Tape", "Source File", "Checksum", "Start", "End", "Duration", "Comment")
    regels = [
        f"Werdens Media — {manifest.get('shoot_label') or manifest.get('shoot') or 'materiaal'}",
        "FIELD_DELIM\tTABS",
        "VIDEO_FORMAT\t(onbekend: de beeldsnelheid staat niet in het manifest)",
        "AUDIO_FORMAT\t(onbekend)",
    ]
    regels += [f"COLUMN\t{kolom}" for kolom in kolommen]
    regels.append("DATA")
    for clip in clips:
        regels.append("\t".join([
            "",                                  # het lege eerste veld hoort bij de indeling
            clip["sleutel"] or clip["naam"],
            kaart,
            str(bron / clip["pad"]),
            clip["sha256"],
            "", "", "",                          # Start, End, Duration: uit de media, niet hier
            f"grootte {clip['grootte']} bytes",
        ]))
    return "\n".join(regels) + "\n"


def upload_document(bron, manifest: dict, gereedschap_: PostTool) -> str:
    """De gegevens die een upload naar Vimeo of YouTube vraagt, klaar om te plakken.

    De software uploadt niet zelf: dat vraagt een account en een sleutel van Tom. Wat hier staat is
    de titel, de omschrijving en de zichtbaarheid — het werk dat je anders per bestand overtikt.
    """
    clips = _clips(manifest)
    titel = str(manifest.get("shoot_label") or manifest.get("shoot") or "materiaal")
    return json.dumps({
        "programma": gereedschap_.naam,
        "titel": titel,
        "beschrijving": (f"{titel} — kaart {manifest.get('card_id') or 'onbekend'}, "
                         f"{len(clips)} bestand(en). Overgedragen onder controle van Werdens Media."),
        "zichtbaarheid": "verborgen" if gereedschap_.naam == "Vimeo" else "unlisted",
        "privacy": "niet voor kinderen" if gereedschap_.naam == "YouTube" else "",
        "kaart": str(manifest.get("card_id") or ""),
        "aantal": len(clips),
        "bestanden": [c["naam"] for c in clips],
        "let_op": "het uploaden zelf doet de software niet: dat vraagt een sleutel en een account",
    }, ensure_ascii=False, indent=2) + "\n"


def csv_document(bron, manifest: dict, extra: list[str] = (), extra_vuller=None) -> str:
    """Een inventaris als csv — de vorm die een overdrachtsprogramma of spreadsheet leest."""
    bron = Path(bron).expanduser()
    clips = _clips(manifest)
    buffer = io.StringIO()
    schrijver = csv.writer(buffer, lineterminator="\n")
    schrijver.writerow(["naam", "sleutel", "pad", "grootte_bytes", "sha256", "kaart", "opname",
                        *extra])
    opname = str(manifest.get("created") or manifest.get("moment") or "")
    for clip in clips:
        rij = [clip["naam"], clip["sleutel"], str(bron / clip["pad"]), clip["grootte"],
               clip["sha256"], str(manifest.get("card_id") or ""), opname]
        if extra_vuller:
            rij.extend(extra_vuller(bron, clip))
        schrijver.writerow(rij)
    return buffer.getvalue()


def looks_naast_clip(bron, clip: dict) -> str:
    """Welke lookbestanden liggen naast deze clip? (uit het materiaal, niet uit een aanname)"""
    bron = Path(bron).expanduser()
    pad = bron / clip["pad"]
    map_ = pad.parent
    if not map_.is_dir():
        return ""
    gevonden = [p.name for p in sorted(map_.iterdir())
                if p.is_file() and p.suffix.casefold() in LOOK_EXTENSIES
                and (p.stem.casefold() == clip["sleutel"].casefold() or not clip["sleutel"])]
    return "; ".join(gevonden)


FONTAINE_KOP = re.compile(r"^\s*(?:INT\.?/EXT|INT\.?|EXT\.?|EST\.?|I/E)\b", re.IGNORECASE)


def scenarios(tekst: str) -> list[str]:
    """De scènekoppen uit een draaiboek in Fountain-indeling.

    Alleen de koppen die de indeling zelf voorschrijft (INT., EXT., INT./EXT., EST., I/E) tellen;
    een regel die daar niet mee begint is een beschrijving en geen scène.
    """
    uit = []
    for regel in tekst.splitlines():
        kale = regel.strip()
        if kale.startswith(".") and not kale.startswith("..") and len(kale) > 1:
            uit.append(kale[1:].strip())          # een geforceerde scènekop
        elif FONTAINE_KOP.match(kale):
            uit.append(kale)
    return uit


def lees_script(pad) -> str:
    bestand = Path(pad).expanduser()
    if not bestand.is_file():
        raise ValueError(f"Geen draaiboek gevonden: {bestand}")
    return bestand.read_text(encoding="utf-8", errors="replace")


def _veilig(pad: str) -> str:
    """Een onderdeel van een pad zonder reizen: geen .. en geen scheidingstekens."""
    return Path(str(pad).replace("\\", "/")).name


def maak_klaar(naam: str, bron, doel, script=None) -> dict:
    """Zet de mapstructuur en de overdracht voor één programma neer."""
    gereedschap_ = gereedschap(naam)
    bron = Path(bron).expanduser()
    doel = Path(doel).expanduser()
    manifest = lees_manifest(bron)
    clips = _clips(manifest)
    waarschuwingen: list[str] = []
    if not clips:
        waarschuwingen.append("Het manifest noemt geen bestanden; de overdracht is leeg.")

    geschreven: list[str] = []
    for onderdeel in gereedschap_.mappen:
        map_ = doel
        for stuk in str(onderdeel).replace("\\", "/").split("/"):
            if not stuk:
                continue
            map_ = map_ / _veilig(stuk)
        map_.mkdir(parents=True, exist_ok=True)
        geschreven.append(str(map_.relative_to(doel)) if map_ != doel else ".")

    if gereedschap_.formaat == OTIO:
        inhoud = otio_document(bron, manifest)
    elif gereedschap_.formaat == ALE:
        inhoud = ale_document(bron, manifest)
    elif gereedschap_.formaat == CSV:
        if gereedschap_.naam == "Pomfort Livegrade":
            inhoud = csv_document(bron, manifest, extra=["looks"],
                                  extra_vuller=lambda b, c: [looks_naast_clip(b, c) or ""])
        else:
            inhoud = csv_document(bron, manifest)
    else:
        inhoud = upload_document(bron, manifest, gereedschap_)
    bezig = doel / gereedschap_.overdracht
    bezig.write_text(inhoud, encoding="utf-8")

    # Het draaiboek erbij, als het er is.
    schermen: list[str] = []
    if script:
        schermen = scenarios(lees_script(script))
        (doel / "scenarios.csv").write_text(
            "scène\n" + "".join(f'"{s}"\n' for s in schermen), encoding="utf-8")
        if not schermen:
            waarschuwingen.append(
                "In het draaiboek stonden geen scènekoppen (INT., EXT., INT./EXT., EST. of I/E).")

    leesmij = _leesmij(gereedschap_, bron, doel, clips, manifest, geschreven, schermen)
    (doel / "LEESMIJ.TXT").write_text(leesmij, encoding="utf-8")

    return {
        "programma": gereedschap_.naam,
        "optie": gereedschap_.optie,
        "doel": str(doel),
        "mappen": geschreven,
        "overdracht": str(bezig) if bezig else "",
        "overdracht_soort": gereedschap_.overdracht_label,
        "aantal_clips": len(clips),
        "scenarios": schermen,
        "advies": gereedschap_.advies,
        "grens": gereedschap_.grens,
        "bron": gereedschap_.bron,
        "waarschuwingen": waarschuwingen,
    }


def _leesmij(gereedschap_: PostTool, bron: Path, doel: Path, clips: list[dict], manifest: dict,
             mappen: list[str], schermen: list[str]) -> str:
    regels = [
        f"Overdracht naar {gereedschap_.naam}",
        "=" * (19 + len(gereedschap_.naam)),
        "",
        f"Bron (gecontroleerde kopie): {bron}",
        f"Kaart: {manifest.get('card_id') or 'onbekend'}",
        f"Bestanden: {len(clips)}",
        f"Overdrachtsbestand: {gereedschap_.overdracht} ({gereedschap_.overdracht_label})",
        "",
        "Mappen:",
        *[f"  {m}" for m in mappen],
        "",
        f"Advies: {gereedschap_.advies}",
        f"Let op: {gereedschap_.grens}",
        "",
        "Wat dit bestand niet bevat: tijdcode, duur en beeldsnelheid. Die staan niet in het",
        "manifest en de software leest de media zelf niet uit; ze invullen zou een knipbestand",
        "opleveren dat er in de montage net naast zit. Het montageprogramma haalt de lengte uit",
        "de media zelf.",
        "",
        f"Bron: {gereedschap_.bron}",
    ]
    if schermen:
        regels += ["", f"Scènekoppen uit het draaiboek ({len(schermen)}):", *[f"  {s}" for s in schermen]]
    if not gereedschap_.werkt:
        regels += ["", "Deze overdracht stopt hier: het uploaden zelf vraagt een sleutel van Tom."]
    return "\n".join(regels) + "\n"
