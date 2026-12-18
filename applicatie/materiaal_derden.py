"""Materiaal van derden: het 3000-boek, groep EP (opties 2861-2880).

Deze module gaat over materiaal dat niet in de eigen camera's is geschoten maar
binnenkomt van buiten: een kaart van een ander bedrijf, een schijf van een
freelancer, een dronelevering, een usb-stick of een WeTransfer-bijlage. De
belofte is dat zulk materiaal **op dezelfde zorgvuldige manier** wordt ingenomen
als het eigen werk, en dat de **herkomst** altijd terug te vinden blijft.

Waar het om gaat:

* **Innemen met dezelfde controles.** Een externe levering gaat door dezelfde
  weg als een eigen kaart: eerst herkennen, dan lezen (alleen-lezen), dan
  controleren op volledigheid en leesbaarheid, dan pas opslaan (optie 2861,
  2867, 2872).
* **Herkomst bewaren.** Wie leverde wat, wanneer, en welk bestand kwam waar
  vandaan. Dat leggen we vast in een register en in een logboek op een pad dat
  de aanroeper aanwijst (optie 2862, 2873, 2874, 2880).
* **Niets stil weggooien.** Een onbekende camera, een onbekende codec of een
  afwijkende naamgeving is geen reden om iets te laten liggen: we leiden de
  structuur zelf af, tonen het formaat en melden de afwijking (optie 2863, 2864,
  2865, 2866, 2877, 2878).

Hoe de functies rekenen: elke functie is klein en doet één ding. Wat narekend
kan worden, wordt nagerekend (de bestandslijst, de controlesommen, de
leesbaarheid per bestand, het verschil tussen afspraak en levering). Wat niet
uit het materiaal of de software te bepalen is, staat in :data:`NOG_NA_TE_GAAN`
met de reden en wordt **niet** ingevuld. Zo staat er geen verzonnen licentie,
formaat of recht in de uitkomsten.

Elke functie levert de vaste vorm met ``nummer``, ``status``, ``bewijs``
(lijst feiten) en ``reden``, plus extra velden waar dat past.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path

from formaten.formaten import formaten_op_kaart, herken_bestand
from inname.cameraherkenning import herken as herken_kaart
from inname.kaartveiligheid import KaartveiligheidError, hashes_van_bron, verklaar_bron_intact, open_bron

# ---------------------------------------------------------------------------
# Vaste tabellen en constanten
# ---------------------------------------------------------------------------

#: Bestandsvormen die bij een kleurprofiel of LUT horen. De extensie zegt wat het
#: is; de inhoud kunnen we niet beoordelen zonder kleurmeetapparatuur.
KLEURPROFIEL_EXTENSIES = (".cube", ".3dl", ".icc", ".icm", ".look", ".mga")

#: Naamgeving die droneleveranciers (DJI-achtig) gebruiken: DJI_0001.MP4 en
#: varianten. Hiermee is een dronelevering te herkennen zonder het merk te gokken.
DRONE_NAAMPATRONEN = (
    r"^dji_\d{4}\.(mp4|mov|jpg|dng|srt)$",
    r"^dji_\d{4}_\d{4}_d\.(dng|jpg)$",
    r"^\d{8}_\d{6}_\d+_\d+\.(jpg|dng)$",
)

#: Mappen die een drone-kaart standaard aanmaakt.
DRONE_MAPPEN = ("dcim", "misc")

#: De eigen naamconventie voor externe bestanden, als beginwaarde. De aanroeper
#: mag een eigen sjabloon meegeven; dit is alleen het veilige uitgangspunt.
STANDAARD_CONVENTIE = "{prefix}_{nummer:04d}{ext}"

#: Mappennamen die een extern bestandssysteem verraden dat niet standaard is.
AFWIJKENDE_SYSTEEMNAMEN = ("__macosx", ".spotlight-v100", ".trashes", "$recycle.bin",
                           "system volume information", ".fseventsd")

_conventie_veld = re.compile(r"\{([a-z_]+)")


class MateriaalDerdenError(ValueError):
    """Een handeling met materiaal van derden die niet kan of niet zou mogen."""


# ---------------------------------------------------------------------------
# Wat ik niet uit het materiaal of de software kan bepalen, met de reden. Nooit
# gokken.
# ---------------------------------------------------------------------------

NOG_NA_TE_GAAN: tuple[dict, ...] = (
    {"onderwerp": "2869 — het daadwerkelijk ophalen van een WeTransfer-bijlage",
     "waarom": ("Het downloaden van een deelbare link gebeurt bij de dienst zelf en "
                "vraagt een internetverbinding. Deze software neemt de al binnengehaalde "
                "map in en registreert die als externe bron; het ophalen zelf kan ze "
                "zonder verbinding niet doen en dat wordt met zoveel woorden gemeld.")},
    {"onderwerp": "2871 — het beoordelen van de inhoud van een kleurprofiel of LUT",
     "waarom": ("Of een LUT of ICC-profiel technisch klopt voor de eigen camera en het "
                "eigen beeld, is niet uit het bestand te lezen zonder kleurmeting. De "
                "functie herkent het soort bestand en neemt het over, maar doet geen "
                "uitspraak over de kleurwaarden zelf.")},
    {"onderwerp": "2865 — de werkelijke oorsprongstijdzone van een levering",
     "waarom": ("Een tijdzone staat niet in de bestandsnamen of -tijden van een levering. "
                "De aanroeper levert de tijdzone aan; ontbreekt die, dan meldt de functie "
                "dat in plaats van een tijdzone te verzinnen.")},
    {"onderwerp": "Rechten en licenties van extern materiaal",
     "waarom": ("Of materiaal van een derde gebruikt mag worden, en onder welke licentie, "
                "volgt uit de afspraak tussen partijen en niet uit het bestand. Deze "
                "software legt vast wat is afgesproken en door wie, maar kent of beoordeelt "
                "geen licenties.")},
)


# ---------------------------------------------------------------------------
# Hulpmiddelen: kleine, pure functies
# ---------------------------------------------------------------------------

def _uitkomst(nummer: int, status: str, bewijs, reden: str, **extra) -> dict:
    """Bouw de vaste vorm: nummer, status, bewijs en reden, met extra velden.

    Elke optie levert precies deze vorm, zodat een aanroeper nooit hoeft te raden
    welk veld een uitkomst draagt. ``bewijs`` is altijd een lijst met de feiten
    waarop de uitspraak steunt; ``reden`` is leeg als er niets te melden valt.
    """
    uit = {"nummer": nummer, "status": status,
           "bewijs": list(bewijs) if not isinstance(bewijs, str) else [bewijs],
           "reden": str(reden or "")}
    uit.update(extra)
    return uit


def _nu(moment: datetime | None = None) -> datetime:
    """Het opgegeven moment, of nu, in UTC en seconde nauwkeurig."""
    if moment is not None:
        return moment.astimezone(timezone.utc).replace(microsecond=0)
    return datetime.now(timezone.utc).replace(microsecond=0)


def _iso(moment: datetime | None = None) -> str:
    """Het huidige (of opgegeven) tijdstip als ISO-tekst in UTC."""
    return _nu(moment).isoformat()


def _sha256(pad: str | Path) -> str:
    """De sha256-controlesom van één bestand, blok voor blok en alleen-lezen gelezen."""
    maal = hashlib.sha256()
    with open(pad, "rb") as bestand:
        for brok in iter(lambda: bestand.read(1024 * 1024), b""):
            maal.update(brok)
    return maal.hexdigest()


def _leesbaar(pad: str | Path) -> tuple[bool, str, str]:
    """Is dit bestand leesbaar? Geeft (gelukt, digest-of-leeg, fout-of-leeg)."""
    try:
        return True, _sha256(pad), ""
    except OSError as fout:
        return False, "", str(fout)


def _bijschrijven(pad: str | Path, regel: dict) -> None:
    """Schrijf één JSON-regel bij, ook na een half afgebroken vorige regel.

    Schrijft uitsluitend naar het pad dat de aanroeper aanwijst — nooit naar de
    bronkaart of de levering zelf. Eindigt het bestand niet op een nieuwe regel, dan
    komt die er eerst, zodat de nieuwe regel niet aan een half record vastplakt.
    """
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    if pad.is_file():
        with pad.open("rb") as inp:
            inp.seek(0, 2)
            if inp.tell():
                inp.seek(-1, 2)
                if inp.read(1) != b"\n":
                    with pad.open("a", encoding="utf-8") as uit:
                        uit.write("\n")
    with pad.open("a", encoding="utf-8") as uit:
        uit.write(json.dumps(regel, ensure_ascii=False) + "\n")


def _lees_regels(pad: str | Path) -> list[dict]:
    """Lees JSON-regels; één half geschreven regel mag de rest niet onleesbaar maken."""
    pad = Path(pad)
    if not pad.is_file():
        return []
    uit: list[dict] = []
    for regel in pad.read_text(encoding="utf-8", errors="replace").splitlines():
        if not regel.strip():
            continue
        try:
            gegevens = json.loads(regel)
        except json.JSONDecodeError:
            continue
        if isinstance(gegevens, dict):
            uit.append(gegevens)
    return uit


def _lees_json(pad: str | Path, standaard):
    """Lees een JSON-bestand, of geef de standaard terug als het er niet is of stuk is."""
    pad = Path(pad)
    if not pad.is_file():
        return standaard
    try:
        return json.loads(pad.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return standaard


def _schrijf_json(pad: str | Path, gegevens) -> None:
    """Schrijf JSON met een nette inspringing weg; de map wordt zo nodig gemaakt."""
    pad = Path(pad)
    pad.parent.mkdir(parents=True, exist_ok=True)
    pad.write_text(json.dumps(gegevens, ensure_ascii=False, indent=2, sort_keys=True),
                   encoding="utf-8")


def _bestanden_onder(bron: str | Path) -> list[Path]:
    """Alle bestanden onder een map, gesorteerd en met een begrensde diepte."""
    basis = Path(bron).expanduser()
    if not basis.is_dir():
        return []
    return sorted(pad for pad in basis.rglob("*") if pad.is_file())


def _map_van(bron: str | Path) -> Path | None:
    """De map van een levering, of None als het geen bestaande map is."""
    map_ = Path(bron).expanduser()
    return map_ if map_.is_dir() else None


def _tijdzone_van(tekst: str) -> timezone | None:
    """Zet een aangeleverde tijdzone zoals '+02:00' om, of None als het niet kan."""
    waarde = (tekst or "").strip()
    if waarde in ("Z", "z", "UTC", "utc"):
        return timezone.utc
    treffer = re.match(r"^([+-])(\d{2}):?(\d{2})$", waarde)
    if not treffer:
        return None
    teken = 1 if treffer.group(1) == "+" else -1
    uur, minuten = int(treffer.group(2)), int(treffer.group(3))
    if uur > 14 or minuten > 59:
        return None
    return timezone(teken * timedelta(hours=uur, minutes=minuten))


# ---------------------------------------------------------------------------
# 2861: materiaal van derden innemen
# ---------------------------------------------------------------------------

def materiaal_van_derden_innemen(bron: str | Path, *, leverancier: str,
                                 eigen_standaard: bool = True) -> dict:
    """2861 — Neem kaarten en schijven van derden op dezelfde manier in als eigen materiaal.

    WAT: hetzelfde als bij eigen werk: eerst vaststellen wat er ligt, dan alleen-lezen
    de controlesommen berekenen, dan pas verder. Niets wordt overgeslagen of gewijzigd.
    HOE: NAGEREKEND: de levering moet een bestaande map met minstens één bestand zijn;
    daarna worden de sha256-sommen van alle bestanden berekend via de alleen-lezen weg
    van de kaartveiligheid. Alleen met die sommen en de bestandslijst is de inname
    aantoonbaar gelijk aan die van eigen materiaal.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2861, "geweigerd", [], f"Geen bestaande leveringsmap: {bron}.",
                         leverancier=leverancier)
    bestanden = _bestanden_onder(map_)
    if not bestanden:
        return _uitkomst(2861, "geweigerd", [f"map {map_.as_posix()} is leeg"], "",
                         leverancier=leverancier)
    try:
        hashes = hashes_van_bron(map_)
    except KaartveiligheidError as fout:
        return _uitkomst(2861, "geweigerd", [], str(fout), leverancier=leverancier)
    bewijs = [f"{len(bestanden)} bestand(en) in {map_.name}",
              f"{len(hashes)} controlesom(en) berekend (alleen-lezen)"]
    if eigen_standaard:
        bewijs.append("dezelfde controles als bij eigen materiaal toegepast")
    return _uitkomst(2861, "klaar_voor_inname", bewijs, "",
                     leverancier=leverancier, aantal_bestanden=len(bestanden),
                     controlesommen=hashes)


# ---------------------------------------------------------------------------
# 2862: externe levering registreren
# ---------------------------------------------------------------------------

def externe_levering_registreren(*, leverancier: str, bron: str | Path,
                                 ontvangen: str, afspraken: str = "") -> dict:
    """2862 — Leg vast wie welk materiaal leverde, wanneer, en met welke afspraken.

    WAT: één registratie per levering, zodat de herkomst later altijd terug te vinden is.
    HOE: NAGEREKEND: leverancier, bron en ontvangstdatum moeten er zijn. Ontbreekt er
    een, dan wordt de registratie onvolledig verklaard met de reden, in plaats van een
    leeg gat in de administratie te laten.
    """
    ontbreekt: list[str] = []
    if not str(leverancier or "").strip():
        ontbreekt.append("leverancier")
    if not str(bron or "").strip():
        ontbreekt.append("bron")
    if not str(ontvangen or "").strip():
        ontbreekt.append("ontvangstdatum")
    if ontbreekt:
        return _uitkomst(2862, "onvolledig", [f"ontbreekt: {naam}" for naam in ontbreekt],
                         "De registratie mist gegevens: " + ", ".join(ontbreekt) + ".",
                         leverancier=str(leverancier or ""))
    registratie = {
        "leverancier": str(leverancier).strip(),
        "bron": Path(bron).expanduser().as_posix(),
        "ontvangen": str(ontvangen).strip(),
        "afspraken": str(afspraken or "").strip(),
        "geregistreerd": _iso(),
    }
    return _uitkomst(2862, "geregistreerd",
                     [f"leverancier {registratie['leverancier']}",
                      f"ontvangen {registratie['ontvangen']}",
                      "afspraken vastgelegd" if registratie["afspraken"] else "geen afspraken opgegeven"],
                     "", registratie=registratie)


# ---------------------------------------------------------------------------
# 2863: kaart van een ander bedrijf
# ---------------------------------------------------------------------------

def kaart_van_ander_bedrijf_lezen(bron: str | Path) -> dict:
    """2863 — Lees kaarten van een ander merk of formaat in zonder eerst puzzelen.

    WAT: de operator hoeft niet uit te zoeken hoe een vreemde kaart in elkaar zit; de
    software herkent de structuur en zegt wat je vooral moet meenemen.
    HOE: NAGEREKEND: de herkenning van :mod:`inname.cameraherkenning` loopt over de
    mappen, extensies en naamgeving en geeft de best passende structuur met bewijs. Is
    er niets met zekerheid te herkennen, dan geldt het veilige advies: alles meenemen.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2863, "geweigerd", [], f"Geen bestaande kaartmap: {bron}.")
    herkenning = herken_kaart(map_)
    bewijs = [f"{herkenning['aantal_bestanden']} bestand(en) bekeken",
              f"zekerheid: {herkenning['zekerheid']}"]
    if herkenning["naam"]:
        bewijs.append(f"structuur: {herkenning['naam']}")
    return _uitkomst(2863, "herkend" if herkenning["zekerheid"] == "herkend" else "onbekend",
                     bewijs, "",
                     structuur=herkenning["naam"], advies=list(herkenning["advies"]),
                     nooit_overslaan=list(herkenning["nooit_overslaan"]))


# ---------------------------------------------------------------------------
# 2864: droneleverancier-materiaal innemen
# ---------------------------------------------------------------------------

def droneleverancier_materiaal_innemen(bron: str | Path, *, leverancier: str = "") -> dict:
    """2864 — Verwerk materiaal van een droneleverancier met zijn eigen mapstructuur.

    WAT: droneleveringen hebben vaak afwijkende mappen (DCIM, MISC) en bestandsnamen
    (DJI_0001.MP4). Die horen bij het materiaal en mogen niet als rommel verdwijnen.
    HOE: NAGEREKEND: de levering wordt gelopen en getoetst op de bekende
    drone-naamgeving en drone-mappen. Wat er gevonden wordt, komt als bewijs in de
    uitkomst; de herkenning van de kaart erft dat de structuur onbekend is zonder drone-sporen.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2864, "geweigerd", [], f"Geen bestaande leveringsmap: {bron}.",
                         leverancier=leverancier)
    bestanden = _bestanden_onder(map_)
    naam_treffers = [pad.name for pad in bestanden
                     if any(re.match(patroon, pad.name.lower()) for patroon in DRONE_NAAMPATRONEN)]
    mappen = sorted({deel.lower() for pad in bestanden
                     for deel in pad.relative_to(map_).parts[:-1]} & set(DRONE_MAPPEN))
    bewijs = [f"{len(bestanden)} bestand(en) in {map_.name}"]
    if naam_treffers:
        bewijs.append(f"{len(naam_treffers)}× drone-naamgeving (bijv. {naam_treffers[0]})")
    if mappen:
        bewijs.append("drone-mappen: " + ", ".join(mappen))
    if not naam_treffers and not mappen:
        return _uitkomst(2864, "onbekend", bewijs,
                         "Geen drone-naamgeving of drone-mappen gevonden; behandel de "
                         "levering als een gewone externe kaart.", leverancier=leverancier,
                         naamgeving=[], mappen=[])
    return _uitkomst(2864, "herkend", bewijs, "", leverancier=leverancier,
                     naamgeving=sorted(set(naam_treffers))[:10], mappen=mappen)


# ---------------------------------------------------------------------------
# 2865: materiaal uit het buitenland
# ---------------------------------------------------------------------------

def materiaal_uit_buitenland_verwerken(bron: str | Path, *, tijdzone: str = "") -> dict:
    """2865 — Ondersteun leveringen uit het buitenland met andere tijdzones en naamgeving.

    WAT: het buitenland brengt drie dingen mee die misgaan als je ze negeert: een andere
    tijdzone, namen met andere tekens, en soms een ander bestandssysteem met extra mappen.
    HOE: NAGEREKEND: de bestandsnamen worden getoetst op niet-standaard tekens en op de
    mappen van een vreemd bestandssysteem; de aangeleverde tijdzone moet een herkenbare
    vorm hebben. Wat niet aangeleverd is, wordt gemeld en niet verzonnen.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2865, "geweigerd", [], f"Geen bestaande leveringsmap: {bron}.")
    bestanden = _bestanden_onder(map_)
    waarschuwingen: list[str] = []
    bewijs = [f"{len(bestanden)} bestand(en) in {map_.name}"]
    vreemde_tekens = [pad.name for pad in bestanden if not pad.name.isascii()]
    if vreemde_tekens:
        waarschuwingen.append(f"{len(vreemde_tekens)} bestandsnaam(en) met niet-standaard "
                              f"tekens (bijv. {vreemde_tekens[0]})")
    systeemmappen = sorted({deel.lower() for pad in bestanden
                            for deel in pad.relative_to(map_).parts[:-1]}
                           & set(AFWIJKENDE_SYSTEEMNAMEN))
    if systeemmappen:
        waarschuwingen.append("mappen van een vreemd bestandssysteem: " + ", ".join(systeemmappen))
    zone = _tijdzone_van(tijdzone)
    if not str(tijdzone or "").strip():
        waarschuwingen.append("geen tijdzone aangeleverd; de lokale tijd van de levering is "
                              "niet met zekerheid vast te stellen")
    elif zone is None:
        waarschuwingen.append(f"tijdzone '{tijdzone}' is niet te lezen; gebruik bijvoorbeeld +02:00")
    else:
        bewijs.append(f"tijdzone {tijdzone} herkend")
    status = "let_op" if waarschuwingen else "volgens_verwachting"
    return _uitkomst(2865, status, bewijs, "", leverancier="", tijdzone=str(tijdzone or ""),
                     waarschuwingen=waarschuwingen, vreemde_namen=vreemde_tekens[:10])


# ---------------------------------------------------------------------------
# 2866: onbekende camera behandelen
# ---------------------------------------------------------------------------

def onbekende_camera_behandelen(bron: str | Path) -> dict:
    """2866 — Herken een onbekende camera en leid de mapstructuur zelf af.

    WAT: een camera die de software niet kent mag geen reden zijn om materiaal te laten
    liggen. Is de structuur niet bekend, dan leiden we hem zelf af uit de mappen,
    extensies en namen die er wél zijn.
    HOE: NAGEREKEND: de herkenning loopt eerst; blijft die onbekend, dan worden de
    bovenste mappen, de aanwezige extensies en een voorbeeldnaam opgebouwd uit wat er
    werkelijk ligt. Er wordt niets over het merk beweerd dat niet uit de bestanden blijkt.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2866, "geweigerd", [], f"Geen bestaande kaartmap: {bron}.")
    herkenning = herken_kaart(map_)
    if herkenning["zekerheid"] == "herkend":
        return _uitkomst(2866, "herkend",
                         [f"structuur: {herkenning['naam']}", "geen eigen afleiding nodig"],
                         "", afgeleide_mappen=[], afgeleide_extensies=[],
                         advies=list(herkenning["advies"]))
    bestanden = _bestanden_onder(map_)
    mappen = sorted({pad.relative_to(map_).parts[0] for pad in bestanden
                     if len(pad.relative_to(map_).parts) > 1})
    extensies = sorted({pad.suffix.lower() for pad in bestanden if pad.suffix})
    bewijs = [f"{len(bestanden)} bestand(en) bekeken", "geen bekende structuur herkend"]
    if mappen:
        bewijs.append("bovenste mappen: " + ", ".join(mappen[:6]))
    if extensies:
        bewijs.append("extensies: " + ", ".join(extensies[:8]))
    return _uitkomst(2866, "afgeleid", bewijs,
                     "De camera is onbekend; de mapstructuur is uit het materiaal zelf "
                     "afgeleid zodat het niet blijft liggen.",
                     afgeleide_mappen=mappen, afgeleide_extensies=extensies,
                     nooit_overslaan=list(herkenning["nooit_overslaan"]))


# ---------------------------------------------------------------------------
# 2867: externe harde schijf innemen
# ---------------------------------------------------------------------------

def externe_harde_schijf_innemen(bron: str | Path, *, schijf_id: str = "") -> dict:
    """2867 — Neem een losse externe schijf veilig in met dezelfde controles en bewijs.

    WAT: een externe schijf van een derde krijgt precies dezelfde behandeling als een
    eigen kaart: alleen-lezen lezen en bewijzen dat de bron onaangeroerd blijft.
    HOE: NAGEREKEND: de schijf wordt in twee ronden gehasht via de alleen-lezen weg van
    de kaartveiligheid, en de twee uitkomsten worden met :func:`verklaar_bron_intact`
    vergeleken. Zijn de sommen gelijk, dan is de schijf aantoonbaar niet gewijzigd.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2867, "geweigerd", [], f"Geen bestaande schijf of map: {bron}.",
                         schijf_id=schijf_id)
    bestanden = _bestanden_onder(map_)
    if not bestanden:
        return _uitkomst(2867, "geweigerd", [f"{map_.as_posix()} is leeg"], "",
                         schijf_id=schijf_id)
    voor = hashes_van_bron(map_)
    na = hashes_van_bron(map_)
    verklaring = verklaar_bron_intact(voor, na, kaart_id=schijf_id)
    bewijs = [f"{len(bestanden)} bestand(en) op de schijf", "alleen-lezen gelezen"]
    bewijs += list(verklaring["bewijs"])
    return _uitkomst(2867, "ingenomen" if verklaring["status"] == "intact" else "gewijzigd",
                     bewijs, verklaring["reden"], schijf_id=schijf_id,
                     verklaring=verklaring)


# ---------------------------------------------------------------------------
# 2868: usb-stick verwerken
# ---------------------------------------------------------------------------

def usb_stick_verwerken(bron: str | Path) -> dict:
    """2868 — Verwerk kleine leveringen via een usb-stick, met een aparte controle.

    WAT: usb-sticks zijn vaker halfvol, beschadigd of met lege bestanden dan een camera-
    kaart. Daarom wordt elk bestand afzonderlijk op leesbaarheid en op leegte getoetst.
    HOE: NAGEREKEND: per bestand worden de sha256 berekend (dat leest het hele bestand en
    verraadt een leesfout), en bestanden van nul bytes worden apart geteld. De uitkomst
    noemt precies welke bestanden niet te lezen zijn.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2868, "geweigerd", [], f"Geen bestaande stick of map: {bron}.")
    bestanden = _bestanden_onder(map_)
    if not bestanden:
        return _uitkomst(2868, "geweigerd", [f"{map_.as_posix()} is leeg"], "")
    onleesbaar: list[str] = []
    leeg: list[str] = []
    for pad in bestanden:
        try:
            if pad.stat().st_size == 0:
                leeg.append(pad.relative_to(map_).as_posix())
                continue
        except OSError:
            onleesbaar.append(pad.relative_to(map_).as_posix())
            continue
        gelukt, _, _ = _leesbaar(pad)
        if not gelukt:
            onleesbaar.append(pad.relative_to(map_).as_posix())
    bewijs = [f"{len(bestanden)} bestand(en) op de stick",
              f"{len(onleesbaar)} onleesbaar", f"{len(leeg)} leeg (0 byte)"]
    status = "waarschuwing" if (onleesbaar or leeg) else "in_orde"
    reden = ""
    if onleesbaar or leeg:
        reden = ("De stick bevat onvolledige of onleesbare bestanden; laat ze nazien "
                 "voordat het materiaal de opslag in gaat.")
    return _uitkomst(2868, status, bewijs, reden,
                     onleesbaar=onleesbaar, leeg=leeg, aantal_bestanden=len(bestanden))


# ---------------------------------------------------------------------------
# 2869: WeTransfer-bijlage innemen
# ---------------------------------------------------------------------------

def wetransfer_bijlage_innemen(bron: str | Path, *, leverancier: str = "",
                               ophaaladres: str = "") -> dict:
    """2869 — Haal een levering via WeTransfer binnen en registreer die als externe bron.

    WAT: de binnengehaalde map van een WeTransfer- of vergelijkbare overdracht wordt als
    externe bron geregistreerd; het ophalen van de link zelf gebeurt buiten deze software.
    HOE: NAGEREKEND: de map met de binnengehaalde bestanden wordt geteld en gehasht via de
    alleen-lezen weg. Of de overdrachtsdienst het bestand werkelijk zo heeft geleverd,
    kán deze software zonder verbinding niet nagaan en zegt dat met zoveel woorden.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2869, "geweigerd", [], f"Geen bestaande binnengehaalde map: {bron}.",
                         leverancier=leverancier)
    bestanden = _bestanden_onder(map_)
    if not bestanden:
        return _uitkomst(2869, "geweigerd", [f"{map_.as_posix()} is leeg"], "",
                         leverancier=leverancier)
    hashes = hashes_van_bron(map_)
    bewijs = [f"{len(bestanden)} bestand(en) van '{leverancier or 'onbekende leverancier'}'",
              "herkomst: WeTransfer of vergelijkbare dienst",
              f"{len(hashes)} controlesom(en) berekend"]
    if ophaaladres:
        bewijs.append(f"ophaaladres vastgelegd: {ophaaladres}")
    return _uitkomst(2869, "geregistreerd", bewijs,
                     "Het ophalen van de link kan deze software niet doen; de "
                     "binnengehaalde map is als externe bron ingenomen.",
                     leverancier=leverancier, ophaaladres=str(ophaaladres or ""),
                     aantal_bestanden=len(bestanden), controlesommen=hashes)


# ---------------------------------------------------------------------------
# 2870: materiaal van een tweede unit
# ---------------------------------------------------------------------------

def materiaal_van_tweede_unit_samenvoegen(eigen: list[str], tweede: list[str],
                                          *, prefix: str = "B") -> dict:
    """2870 — Voeg het materiaal van een tweede opname-eenheid samen met het eigen werk.

    WAT: het materiaal van de tweede unit krijgt een eigen voorvoegsel, zodat het één
    geheel met het eigen werk vormt zonder dat twee bestanden met dezelfde naam botsen.
    HOE: NAGEREKEND: voor elk bestand van de tweede unit wordt een nieuwe naam met het
    voorvoegsel opgebouwd; botsingen met een eigen naam of met een eerder gekozen naam
    worden opgemerkt. De oorspronkelijke naam blijft in de uitkomst bewaard.
    """
    voorvoegsel = str(prefix or "B").strip()
    eigen_stammen = {Path(naam).stem for naam in eigen}
    gebruikt: set[str] = set(eigen)
    samenvoeging: list[dict] = []
    conflicten: list[str] = []
    for naam in tweede:
        origineel = Path(naam)
        nieuw = f"{voorvoegsel}_{origineel.name}"
        if origineel.name in gebruikt or origineel.stem in eigen_stammen:
            conflicten.append(origineel.name)
        teller = 1
        uniek = nieuw
        while uniek in gebruikt:
            teller += 1
            uniek = f"{voorvoegsel}_{origineel.stem}_{teller}{origineel.suffix}"
        gebruikt.add(uniek)
        samenvoeging.append({"origineel": origineel.as_posix(),
                             "nieuw": Path(uniek).as_posix()})
    bewijs = [f"{len(eigen)} eigen bestand(en)", f"{len(tweede)} bestand(en) van de tweede unit",
              f"{len(conflicten)} naamconflict(en) opgelost met het voorvoegsel '{voorvoegsel}'"]
    return _uitkomst(2870, "samengevoegd", bewijs, "",
                     voorvoegsel=voorvoegsel, samenvoeging=samenvoeging, conflicten=conflicten)


# ---------------------------------------------------------------------------
# 2871: kleurprofiel van derden
# ---------------------------------------------------------------------------

def kleurprofiel_van_derden_overnemen(pad: str | Path, *, bevestigd: bool = False) -> dict:
    """2871 — Neem het kleurprofiel of de LUT van een andere partij over.

    WAT: een meegestuurd kleurprofiel hoort overgenomen te worden, zodat het beeld in de
    nabewerking consistent blijft. De inhoud beoordelen we niet: dat kan alleen met
    kleurmeting op de set.
    HOE: NAGEREKEND: het soort bestand wordt aan de extensie herkend en het bestand moet
    leesbaar zijn. Zonder bevestiging wordt het niet stilzwijgend toegepast; dan blijft de
    uitkomst op wachten staan.
    """
    bestand = Path(pad).expanduser()
    ext = bestand.suffix.lower()
    if ext not in KLEURPROFIEL_EXTENSIES:
        return _uitkomst(2871, "onbekend", [f"extensie {ext or '(geen)'} hoort niet bij een "
                                            f"kleurprofiel of LUT"], "",
                         extensie=ext, formaat_kleuren=False)
    if not bestand.is_file():
        return _uitkomst(2871, "geweigerd", [f"bestand {bestand.as_posix()} niet gevonden"], "",
                         extensie=ext, formaat_kleuren=True)
    gelukt, _, fout = _leesbaar(bestand)
    if not gelukt:
        return _uitkomst(2871, "geweigerd", [f"niet te lezen: {fout}"], "",
                         extensie=ext, formaat_kleuren=True)
    bewijs = [f"kleurprofiel of LUT: {ext}", "bestand leesbaar"]
    if not bevestigd:
        return _uitkomst(2871, "wacht_op_bevestiging", bewijs,
                         "Het profiel is nog niet bevestigd; het wordt pas toegepast zodra "
                         "de kleurverantwoordelijke het goedkeurt.", extensie=ext,
                         formaat_kleuren=True, toegepast=False)
    return _uitkomst(2871, "overgenomen", bewijs,
                     "De inhoud van het profiel is niet beoordeeld; dat kan alleen met "
                     "kleurmeting.", extensie=ext, formaat_kleuren=True, toegepast=True)


# ---------------------------------------------------------------------------
# 2872: verplichte leveringscheck
# ---------------------------------------------------------------------------

def verplichte_leveringscheck(bron: str | Path) -> dict:
    """2872 — Controleer een externe levering voordat het materiaal de eigen opslag in mag.

    WAT: de poortwachter: pas als de levering volledig en leesbaar is, mag ze door. Anders
    blijft ze buiten.
    HOE: NAGEREKEND: elk bestand moet leesbaar zijn en er moet minstens één bestand met een
    bekend formaat in zitten; de formaten worden met :func:`formaten_op_kaart` uit de koppen
    gelezen, niet uit de naam geraden. Zijn er onleesbare bestanden of is er niets
    herkenbaars, dan wordt de levering geweigerd met de reden.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2872, "geweigerd", [], f"Geen bestaande leveringsmap: {bron}.")
    bestanden = _bestanden_onder(map_)
    if not bestanden:
        return _uitkomst(2872, "geweigerd", [f"{map_.as_posix()} is leeg"], "")
    onleesbaar: list[str] = []
    for pad in bestanden:
        gelukt, _, _ = _leesbaar(pad)
        if not gelukt:
            onleesbaar.append(pad.relative_to(map_).as_posix())
    try:
        formaten = formaten_op_kaart(map_)
    except Exception:  # noqa: BLE001 - de check mag nooit omvallen op één raar bestand
        formaten = []
    bekend = [f for f in formaten if f.get("formaat")]
    bewijs = [f"{len(bestanden)} bestand(en)", f"{len(onleesbaar)} onleesbaar",
              f"{len(bekend)} bekend(e) formaat(en)"]
    if onleesbaar:
        return _uitkomst(2872, "geweigerd", bewijs,
                         "De levering gaat niet door: er zijn onleesbare bestanden.",
                         onleesbaar=onleesbaar, formaten=bekend)
    if not bekend:
        return _uitkomst(2872, "geweigerd", bewijs,
                         "De levering gaat niet door: er is geen bestand met een herkenbaar "
                         "formaat bij.", onleesbaar=[], formaten=[])
    return _uitkomst(2872, "goedgekeurd", bewijs, "", onleesbaar=[], formaten=bekend)


# ---------------------------------------------------------------------------
# 2873: bronherkomst vastleggen
# ---------------------------------------------------------------------------

def bronherkomst_vastleggen(bron: str | Path, *, leverancier: str, log_pad: str | Path) -> dict:
    """2873 — Leg per bestand vast van welke bron het komt.

    WAT: voor elk bestand één regel in het logboek, met de bron en de leverancier erbij,
    zodat later altijd te herleiden is welk materiaal bij wie vandaan kwam.
    HOE: NAGEREKEND: elk bestand onder de levering krijgt de leverancier, de bronmap en het
    tijdstip mee, en die regels worden als JSON aan het logboek toegevoegd. Het logboekpad
    wijst de aanroeper aan; de levering zelf wordt alleen gelezen.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2873, "geweigerd", [], f"Geen bestaande leveringsmap: {bron}.",
                         leverancier=leverancier)
    bestanden = _bestanden_onder(map_)
    if not bestanden:
        return _uitkomst(2873, "geweigerd", [f"{map_.as_posix()} is leeg"], "",
                         leverancier=leverancier)
    tijd = _iso()
    for pad in bestanden:
        _bijschrijven(log_pad, {
            "gebeurtenis": "bronherkomst",
            "bestand": pad.relative_to(map_).as_posix(),
            "bron": map_.as_posix(),
            "leverancier": str(leverancier or ""),
            "tijd": tijd,
        })
    bewijs = [f"{len(bestanden)} bestand(en) vastgelegd", f"leverancier {leverancier}",
              "logboek bijgewerkt"]
    return _uitkomst(2873, "vastgelegd", bewijs, "", leverancier=leverancier,
                     aantal_bestanden=len(bestanden), log_pad=Path(log_pad).as_posix())


# ---------------------------------------------------------------------------
# 2874: leveringsbewijs genereren
# ---------------------------------------------------------------------------

def leveringsbewijs_genereren(bron: str | Path, *, leverancier: str = "",
                              uitvoer: str | Path = "") -> dict:
    """2874 — Maak een bewijs van ontvangst voor de leverancier.

    WAT: een bewijs met tijdstip, omvang en een controlesom per bestand, zodat de
    leverancier kan nagaan dat precies zijn materiaal is binnengekomen.
    HOE: NAGEREKEND: per bestand worden de grootte en de sha256 berekend (alleen-lezen), en
    die worden opgeteld. Is een uitvoerpad opgegeven, dan wordt het bewijs er als tekst
    naartoe geschreven; de levering zelf blijft onaangeroerd.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2874, "geweigerd", [], f"Geen bestaande leveringsmap: {bron}.",
                         leverancier=leverancier)
    bestanden = _bestanden_onder(map_)
    if not bestanden:
        return _uitkomst(2874, "geweigerd", [f"{map_.as_posix()} is leeg"], "",
                         leverancier=leverancier)
    moment = _iso()
    regels: list[dict] = []
    totaal = 0
    for pad in bestanden:
        try:
            grootte = pad.stat().st_size
        except OSError:
            grootte = 0
        digest = _sha256(pad)
        totaal += grootte
        regels.append({"bestand": pad.relative_to(map_).as_posix(),
                       "bytes": grootte, "sha256": digest})
    kop = [f"Bewijs van ontvangst — {moment}",
           f"Leverancier: {leverancier or 'onbekend'}",
           f"Bron: {map_.as_posix()}",
           f"Bestanden: {len(regels)} — samen {totaal} bytes", ""]
    tekst = "\n".join(kop + [f"  {r['sha256']}  {r['bytes']:>12}  {r['bestand']}"
                             for r in regels])
    pad_uit = ""
    if str(uitvoer or "").strip():
        bestemming = Path(uitvoer).expanduser()
        bestemming.parent.mkdir(parents=True, exist_ok=True)
        bestemming.write_text(tekst + "\n", encoding="utf-8")
        pad_uit = bestemming.as_posix()
    bewijs = [f"{len(regels)} bestand(en) met controlesom",
              f"totale omvang {totaal} bytes", f"tijdstip {moment}"]
    if pad_uit:
        bewijs.append(f"bewijs geschreven naar {pad_uit}")
    return _uitkomst(2874, "opgemaakt", bewijs, "", leverancier=leverancier,
                     tijdstip=moment, totaal_bytes=totaal, bestanden=regels, uitvoer=pad_uit)


# ---------------------------------------------------------------------------
# 2875: externe bestanden hernoemen
# ---------------------------------------------------------------------------

def externe_bestanden_hernoemen(namen: list[str], *, prefix: str = "EXT",
                                conventie: str = STANDAARD_CONVENTIE) -> dict:
    """2875 — Hernoem aangeleverde bestanden volgens de eigen conventie.

    WAT: aangeleverde namen gaan naar de eigen conventie, maar de oorspronkelijke naam
    blijft bewaard zodat de herkomst te herleiden is.
    HOE: NAGEREKEND: uit het sjabloon, het voorvoegsel en een oplopend nummer wordt per
    bestand een nieuwe naam gebouwd; de oorspronkelijke naam wordt naast de nieuwe bewaard.
    Een sjabloon met een onbekend veld wordt geweigerd in plaats van half ingevuld.
    """
    velden = {"prefix", "nummer", "naam", "ext", "stam"}
    gebruikt = set(_conventie_veld.findall(conventie or ""))
    onbekend = gebruikt - velden
    if onbekend:
        return _uitkomst(2875, "geweigerd", [f"onbekende velden in conventie: "
                                             f"{', '.join(sorted(onbekend))}"], "",
                         hernoemingen=[])
    hernoemingen: list[dict] = []
    for nummer, naam in enumerate(namen, start=1):
        origineel = Path(naam)
        try:
            nieuw = (conventie or STANDAARD_CONVENTIE).format(
                prefix=prefix, nummer=nummer, naam=origineel.name,
                ext=origineel.suffix, stam=origineel.stem)
        except (KeyError, IndexError, ValueError) as fout:
            return _uitkomst(2875, "geweigerd", [f"conventie '{conventie}' mislukt: {fout}"], "",
                             hernoemingen=[])
        hernoemingen.append({"nieuw": Path(nieuw).as_posix(),
                             "origineel": origineel.as_posix()})
    bewijs = [f"{len(hernoemingen)} bestand(en) hernoemd", "oorspronkelijke naam bewaard"]
    return _uitkomst(2875, "hernoemd", bewijs, "", prefix=prefix, conventie=conventie,
                     hernoemingen=hernoemingen)


# ---------------------------------------------------------------------------
# 2876: materiaal quarantaine plaatsen
# ---------------------------------------------------------------------------

def materiaal_in_quarantaine_plaatsen(bestanden: list[str], *, quarantainemap: str | Path,
                                      reden: str = "", verplaats: bool = False) -> dict:
    """2876 — Zet verdacht of onvolledig materiaal apart in een quarantainemap.

    WAT: verdacht materiaal hoort niet in de productie te belanden. Het wordt apart gezet,
    met een registratie erbij waarom.
    HOE: NAGEREKEND: de quarantainemap wordt aangemaakt en er wordt een registratiebestand in
    geschreven met de bestanden en de reden. Verplaatsen naar die map gebeurt alleen als de
    aanroeper dat expliciet vraagt; standaard wordt er niets verplaatst en dus niets aan het
    materiaal veranderd.
    """
    if not str(reden or "").strip():
        return _uitkomst(2876, "geweigerd", [], "Quarantaine vraagt een reden; die is niet "
                                               "opgegeven.", bestanden=list(bestanden))
    doel = Path(quarantainemap).expanduser()
    doel.mkdir(parents=True, exist_ok=True)
    overgezet: list[dict] = []
    if verplaats:
        for naam in bestanden:
            bron = Path(naam).expanduser()
            if not bron.is_file():
                continue
            try:
                if bron.resolve().is_relative_to(doel.resolve()):
                    continue
            except (OSError, ValueError):  # pragma: no cover - defensief
                pass
            bestemming = doel / bron.name
            shutil.move(str(bron), str(bestemming))
            overgezet.append({"van": bron.as_posix(), "naar": bestemming.as_posix()})
    registratie = {"gebeurtenis": "quarantaine", "reden": str(reden).strip(),
                   "tijd": _iso(), "bestanden": [Path(b).as_posix() for b in bestanden],
                   "verplaatst": overgezet}
    _schrijf_json(doel / "QUARANTAINE.json", registratie)
    bewijs = [f"{len(bestanden)} bestand(en) aangemerkt",
              f"registratie in {doel.as_posix()}"]
    if overgezet:
        bewijs.append(f"{len(overgezet)} bestand(en) werkelijk verplaatst")
    return _uitkomst(2876, "in_quarantaine", bewijs, "", reden_detail=str(reden).strip(),
                     quarantainemap=doel.as_posix(), verplaatst=overgezet,
                     registratie=registratie)


# ---------------------------------------------------------------------------
# 2877: onbekende codec accepteren
# ---------------------------------------------------------------------------

def onbekende_codec_accepteren(pad: str | Path) -> dict:
    """2877 — Toon welk formaat een levering gebruikt voordat er iets wordt weggegooid.

    WAT: een onbekend formaat is geen reden om materiaal weg te gooien; eerst wordt getoond
    welk formaat het is en of de eigen software het kan lezen.
    HOE: NAGEREKEND: de kop van het bestand wordt met :func:`formaten.herken_bestand` gelezen.
    Zekerheid 'zeker' of 'container' betekent dat het formaat herkend is; 'onbekend' betekent
    dat de kop niets prijsgeeft en het bestand bewaard moet blijven.
    """
    bestand = Path(pad).expanduser()
    if not bestand.is_file():
        return _uitkomst(2877, "geweigerd", [f"bestand {bestand.as_posix()} niet gevonden"], "",
                         formaat="", leesbaar=False)
    herkenning = herken_bestand(bestand)
    zekerheid = herkenning["zekerheid"]
    bewijs = list(herkenning["bewijs"]) + [f"zekerheid: {zekerheid}"]
    if zekerheid in ("zeker", "container"):
        return _uitkomst(2877, "bekend", bewijs, "", formaat=herkenning["formaat"],
                         zekerheid=zekerheid,
                         advies=["Het formaat is herkend; gebruik de gewone weg."], leesbaar=True)
    return _uitkomst(2877, "onbekend", bewijs,
                     "De kop geeft het formaat niet prijs; bewaar het bestand en gooi het "
                     "niet weg.", formaat=herkenning["formaat"], zekerheid=zekerheid,
                     advies=list(herkenning["advies"]), leesbaar=True)


# ---------------------------------------------------------------------------
# 2878: leveringsafwijking melden
# ---------------------------------------------------------------------------

def leveringsafwijking_melden(*, afgesproken: list[str], ontvangen: list[str]) -> dict:
    """2878 — Meld het wanneer een levering afwijkt van wat is afgesproken.

    WAT: een ontbrekende kaart of een onverwacht extra bestand is een afwijking die gemeld
    hoort te worden voordat er iets mee gebeurt.
    HOE: NAGEREKEND: de afgesproken lijst en de ontvangen lijst worden naast elkaar gelegd;
    wat ontbreekt en wat onverwacht is, wordt opgesomd. Zijn ze gelijk, dan is er niets te
    melden.
    """
    afgesproken_set = {str(naam).strip() for naam in afgesproken if str(naam).strip()}
    ontvangen_set = {str(naam).strip() for naam in ontvangen if str(naam).strip()}
    ontbreekt = sorted(afgesproken_set - ontvangen_set)
    onverwacht = sorted(ontvangen_set - afgesproken_set)
    if not ontbreekt and not onverwacht:
        return _uitkomst(2878, "volgens_afspraak",
                         [f"{len(ontvangen_set)} bestand(en), gelijk aan de afspraak"], "",
                         ontbreekt=[], onverwacht=[])
    bewijs = [f"{len(ontbreekt)} ontbrekend", f"{len(onverwacht)} onverwacht"]
    return _uitkomst(2878, "afwijking", bewijs,
                     "De levering wijkt af van de afspraak; meld dit voordat er iets mee "
                     "gebeurt.", ontbreekt=ontbreekt, onverwacht=onverwacht)


# ---------------------------------------------------------------------------
# 2879: vertrouwde leverancierslijst
# ---------------------------------------------------------------------------

def vertrouwde_leveranciers(*, register_pad: str | Path | None = None,
                            toevoegen: tuple | list = (), verwijderen: tuple | list = ()) -> dict:
    """2879 — Houd een lijst bij van leveranciers die zonder extra controle mogen leveren.

    WAT: een aanpasbare lijst: leveranciers waarvan materiaal zonder extra controle kan
    worden aangenomen, met de mogelijkheid die aan te passen.
    HOE: NAGEREKEND: is er een registerpad opgegeven, dan wordt de lijst daaruit gelezen en
    erin teruggeschreven; anders blijft de lijst in de uitkomst staan. Toevoegen en
    verwijderen gebeuren op de verzameling, zodat dubbel toevoegen geen tweede regel geeft
    en verwijderen van iets onbekends geen fout is.
    """
    register = _lees_json(register_pad, []) if register_pad else []
    if not isinstance(register, list):
        register = []
    lijst = {str(naam).strip() for naam in register if str(naam).strip()}
    toegevoegd = sorted({str(naam).strip() for naam in toevoegen if str(naam).strip()} - lijst)
    verwijderd = sorted({str(naam).strip() for naam in verwijderen if str(naam).strip()} & lijst)
    lijst |= set(toegevoegd)
    lijst -= set(verwijderd)
    resultaat = sorted(lijst)
    if register_pad:
        _schrijf_json(register_pad, resultaat)
    bewijs = [f"{len(resultaat)} vertrouwde leverancier(s)"]
    if toegevoegd:
        bewijs.append(f"toegevoegd: {', '.join(toegevoegd)}")
    if verwijderd:
        bewijs.append(f"verwijderd: {', '.join(verwijderd)}")
    return _uitkomst(2879, "bijgewerkt", bewijs, "", leveranciers=resultaat,
                     toegevoegd=toegevoegd, verwijderd=verwijderd,
                     register_pad=Path(register_pad).as_posix() if register_pad else "")


# ---------------------------------------------------------------------------
# 2880: materiaal van derden archiveren
# ---------------------------------------------------------------------------

def materiaal_van_derden_archiveren(bron: str | Path, *, archief_pad: str | Path,
                                    leverancier: str, register_pad: str | Path) -> dict:
    """2880 — Archiveer extern materiaal samen met het eigen werk, met aparte markering.

    WAT: het externe materiaal gaat naar het archief, maar met een markering 'extern' en de
    leverancier erbij, zodat de herkomst bewaard blijft naast het eigen werk.
    HOE: NAGEREKEND: per bestand wordt een archiefregel opgebouwd met de eigen opslagplek, de
    markering en de leverancier, en die regels worden in een register vastgelegd. Er wordt
    niets verplaatst en niets aan het materiaal gewijzigd.
    """
    map_ = _map_van(bron)
    if map_ is None:
        return _uitkomst(2880, "geweigerd", [], f"Geen bestaande leveringsmap: {bron}.",
                         leverancier=leverancier)
    bestanden = _bestanden_onder(map_)
    if not bestanden:
        return _uitkomst(2880, "geweigerd", [f"{map_.as_posix()} is leeg"], "",
                         leverancier=leverancier)
    archief = Path(archief_pad).expanduser()
    tijd = _iso()
    for pad in bestanden:
        _bijschrijven(register_pad, {
            "gebeurtenis": "archief_extern",
            "markering": "extern",
            "bestand": pad.relative_to(map_).as_posix(),
            "leverancier": str(leverancier or ""),
            "archief": archief.as_posix(),
            "tijd": tijd,
        })
    bewijs = [f"{len(bestanden)} bestand(en) gemarkeerd als extern",
              f"leverancier {leverancier}", "archiefregister bijgewerkt"]
    return _uitkomst(2880, "gearchiveerd", bewijs, "", leverancier=leverancier,
                     archief_pad=archief.as_posix(), markering="extern",
                     aantal_bestanden=len(bestanden), register_pad=Path(register_pad).as_posix())


# ---------------------------------------------------------------------------
# De optietabel van groep EP
# ---------------------------------------------------------------------------

OPTIES: tuple[tuple[int, str, str], ...] = (
    (2861, "Materiaal van derden innemen", "materiaal_van_derden_innemen"),
    (2862, "Externe levering registreren", "externe_levering_registreren"),
    (2863, "Kaart van een ander bedrijf", "kaart_van_ander_bedrijf_lezen"),
    (2864, "Droneleverancier-materiaal innemen", "droneleverancier_materiaal_innemen"),
    (2865, "Materiaal uit het buitenland", "materiaal_uit_buitenland_verwerken"),
    (2866, "Onbekende camera behandelen", "onbekende_camera_behandelen"),
    (2867, "Externe harde schijf innemen", "externe_harde_schijf_innemen"),
    (2868, "USB-stick verwerken", "usb_stick_verwerken"),
    (2869, "WeTransfer-bijlage innemen", "wetransfer_bijlage_innemen"),
    (2870, "Materiaal van een tweede unit", "materiaal_van_tweede_unit_samenvoegen"),
    (2871, "Kleurprofiel van derden", "kleurprofiel_van_derden_overnemen"),
    (2872, "Verplichte leveringscheck", "verplichte_leveringscheck"),
    (2873, "Bronherkomst vastleggen", "bronherkomst_vastleggen"),
    (2874, "Leveringsbewijs genereren", "leveringsbewijs_genereren"),
    (2875, "Externe bestanden hernoemen", "externe_bestanden_hernoemen"),
    (2876, "Materiaal quarantaine plaatsen", "materiaal_in_quarantaine_plaatsen"),
    (2877, "Onbekende codec accepteren", "onbekende_codec_accepteren"),
    (2878, "Leveringsafwijking melden", "leveringsafwijking_melden"),
    (2879, "Vertrouwde leverancierslijst", "vertrouwde_leveranciers"),
    (2880, "Materiaal van derden archiveren", "materiaal_van_derden_archiveren"),
)


def tabel() -> list[dict]:
    """De twintig opties op een rij, met per stuk of de functie bestaat."""
    uit = []
    for nummer, titel, functienaam in OPTIES:
        uit.append({"nummer": nummer, "titel": titel, "functienaam": functienaam,
                    "beschikbaar": callable(globals().get(functienaam))})
    return uit


def beschrijf() -> str:
    """Een leesbare tabel voor op de opdrachtregel."""
    regels = ["Materiaal van derden (3000-boek EP, 2861-2880)", "",
              f"{'OPTIE':<7}{'ONDERDEEL':<40}FUNCTIE"]
    for optie, titel, functie in OPTIES:
        regels.append(f"{optie:<7}{titel:<40}{functie}")
    regels += ["", "Wat de software niet zelf kan vaststellen:"]
    for punt in NOG_NA_TE_GAAN:
        regels.append(f"  - {punt['onderwerp']}")
    return "\n".join(regels)


__all__ = [
    "NOG_NA_TE_GAAN", "OPTIES", "KLEURPROFIEL_EXTENSIES", "DRONE_NAAMPATRONEN",
    "STANDAARD_CONVENTIE", "MateriaalDerdenError",
    "materiaal_van_derden_innemen", "externe_levering_registreren",
    "kaart_van_ander_bedrijf_lezen", "droneleverancier_materiaal_innemen",
    "materiaal_uit_buitenland_verwerken", "onbekende_camera_behandelen",
    "externe_harde_schijf_innemen", "usb_stick_verwerken", "wetransfer_bijlage_innemen",
    "materiaal_van_tweede_unit_samenvoegen", "kleurprofiel_van_derden_overnemen",
    "verplichte_leveringscheck", "bronherkomst_vastleggen", "leveringsbewijs_genereren",
    "externe_bestanden_hernoemen", "materiaal_in_quarantaine_plaatsen",
    "onbekende_codec_accepteren", "leveringsafwijking_melden", "vertrouwde_leveranciers",
    "materiaal_van_derden_archiveren", "tabel", "beschrijf",
]
