"""Werdens Media Media Ingest: voorzichtige, gecontroleerde media-inname.

Kernregels van deze module:
- De bronkaart wordt nooit aangepast, verplaatst of geformatteerd.
- Elke bestemming wordt teruggelezen en met SHA-256 vergeleken voordat er iets
  definitief wordt gemaakt.
- Een mislukte of afgebroken ingest laat zijn tussenstand staan, zodat dezelfde
  opdracht opnieuw gestart kan worden en verdergaat waar hij gebleven was.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from fnmatch import fnmatch
from pathlib import Path, PurePosixPath
from typing import Callable, Iterable

CHUNK = 4 * 1024 * 1024
MARGIN = 64 * 1024 * 1024
JOURNAL_NAME = ".werdens_incomplete.json"
MANIFEST_NAME = "WERDENS_MEDIA_SHA256.json"
JOURNAL_VERSION = 1
SLOW_CARD_MBPS = 20.0
MAX_STREAMS = 8
MIN_BUFFER = 64 * 1024
MAX_BUFFER = 64 * 1024 * 1024
FILE_ORDER = ("klein-eerst", "groot-eerst", "map")
SYSTEM_NAMES = {
    ".ds_store", "thumbs.db", "ehthumbs.db", "desktop.ini", ".spotlight-v100", ".trashes",
    ".fseventsd", ".apdisk", "system volume information", "$recycle.bin", "lost+found",
    ".localized", "icon\r",
}
SYSTEM_PREFIXES = ("found.", "._")
SYSTEM_SUFFIXES = (".tmp", ".part", ".crdownload", ".filepart", ".thm", ".partial")
SKIP_REASONS = {
    "systeem": "systeembestand van het besturingssysteem",
    "tijdelijk": "tijdelijk bestand of onvolledige download",
    "thumbnail": "camerathumbnail in plaats van beeldmateriaal",
    "eigen": "uitgesloten door een eigen filterregel",
}


class IngestCancelled(Exception):
    """De ingest is door de gebruiker gestopt; de tussenstand blijft staan."""


def clean_name(value: str) -> str:
    import re

    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip()).strip("._-")
    if not value:
        raise ValueError("Naam mag niet leeg zijn.")
    return value[:80]


def _inside(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def skip_reason(relative: PurePosixPath, patterns: Iterable[str] = ()) -> str | None:
    """Reden waarom dit bestand overgeslagen wordt, of None als het meegaat."""
    naam = relative.name
    laag = naam.casefold()
    for deel in relative.parts[:-1]:
        if deel.casefold() in SYSTEM_NAMES:
            return SKIP_REASONS["systeem"]
    if laag in SYSTEM_NAMES or laag.startswith(SYSTEM_PREFIXES):
        return SKIP_REASONS["systeem"]
    if laag == "desktop.ini" or laag == "thumbs.db":
        return SKIP_REASONS["systeem"]
    for stuk in SYSTEM_SUFFIXES:
        if laag.endswith(stuk):
            return SKIP_REASONS["thumbnail"] if stuk == ".thm" else SKIP_REASONS["tijdelijk"]
    for patroon in patterns:
        patroon = patroon.strip()
        if patroon and (fnmatch(naam, patroon) or fnmatch(relative.as_posix(), patroon)):
            return SKIP_REASONS["eigen"]
    return None


def selectie(source: Path, *, skip_system_files: bool = True,
             skip_patterns: Iterable[str] = ()) -> tuple[list[Path], list[dict]]:
    """Alle mee te nemen bestanden plus wat er overgeslagen is en waarom."""
    patronen = list(skip_patterns)
    files: list[Path] = []
    overgeslagen: list[dict] = []
    for path in source.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Symbolische link geweigerd: {path}")
        if not path.is_file():
            continue
        rel = PurePosixPath(path.relative_to(source).as_posix())
        reden = skip_reason(rel, patronen)
        if reden and not skip_system_files and reden != SKIP_REASONS["eigen"]:
            reden = None
        if reden:
            overgeslagen.append({"path": rel.as_posix(), "reason": reden})
            continue
        files.append(path)
    if not files:
        raise ValueError("Bronkaart bevat geen bruikbare bestanden.")
    files.sort(key=lambda p: p.as_posix().casefold())
    overgeslagen.sort(key=lambda item: item["path"])
    return files, overgeslagen


def ruimteprognose(destinations: Iterable[Path], needed_bytes: int,
                   reserve_bytes: int = MARGIN) -> list[dict]:
    """Per bestemming hoeveel ruimte er is, of het past en welk deel vol raakt."""
    uit: list[dict] = []
    for dest in destinations:
        dest = Path(dest)
        try:
            gebruik = shutil.disk_usage(dest)
        except OSError as exc:
            uit.append({"destination": str(dest), "free_bytes": None, "total_bytes": None,
                        "needed_bytes": needed_bytes, "reserve_bytes": reserve_bytes, "fits": False,
                        "used_percent": None, "error": str(exc)})
            continue
        vrij, totaal = gebruik.free, gebruik.total
        ruim_voor_media = max(0, vrij - reserve_bytes)
        gebruikt = round(needed_bytes / vrij * 100, 1) if vrij else None
        uit.append({"destination": str(dest), "free_bytes": vrij, "total_bytes": totaal,
                    "needed_bytes": needed_bytes,
                    "reserve_bytes": reserve_bytes, "fits": needed_bytes <= ruim_voor_media,
                    "used_percent": gebruikt, "error": ""})
    uit.sort(key=lambda item: (item["free_bytes"] if item["free_bytes"] is not None else -1))
    return uit


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _wacht_op_toestemming(pause_event, cancel_event) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise IngestCancelled("De ingest is gestopt; de tussenstand is bewaard.")
    if pause_event is not None and pause_event.is_set():
        while pause_event.is_set():
            if cancel_event is not None and cancel_event.is_set():
                raise IngestCancelled("De ingest is gestopt; de tussenstand is bewaard.")
            time.sleep(0.2)


def _vertraagd_lezen(src_file: Path, out_file: Path, *, max_bytes_per_second: float | None,
                     delay_seconds: float, vorige_einde: float,
                     buffer_bytes: int | None = None,
                     direct_schrijven: bool = False) -> tuple[str, float, float]:
    """Kopieer één bestand met hash, optionele vertraging en optioneel tempo-plafond.

    Geeft de sha256, het tijdstip waarop het bestand klaar was en de gemeten
    doorvoer in MB/s terug. De doorvoer wordt alleen gemeten als het bestand
    groot genoeg is om iets over de kaart te zeggen. Met ``buffer_bytes`` wordt de
    lees- en schrijfbuffer aangepast aan de kaartlezer en de schijf. Met
    ``direct_schrijven`` wordt de schrijfsysteemcache overgeslagen: elke
    schrijfactie wacht dan op de schijf zelf, wat langzamer is maar waarbij de
    tussenstand ook bij stroomuitval op de schijf staat.
    """
    chunk_grootte = buffer_bytes or CHUNK
    if delay_seconds > 0:
        wachttijd = delay_seconds - (time.monotonic() - vorige_einde)
        if wachttijd > 0:
            time.sleep(wachttijd)
    start = time.monotonic()
    digest = hashlib.sha256()
    geschreven = 0
    if direct_schrijven:
        vlaggen = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_SYNC", 0)
        uitvoer = os.fdopen(os.open(out_file, vlaggen, 0o644), "wb")
    else:
        uitvoer = out_file.open("xb")
    with src_file.open("rb") as inp, uitvoer as out:
        while chunk := inp.read(chunk_grootte):
            digest.update(chunk)
            out.write(chunk)
            geschreven += len(chunk)
            if max_bytes_per_second:
                verwacht = geschreven / max_bytes_per_second
                geweest = time.monotonic() - start
                if verwacht > geweest:
                    time.sleep(min(verwacht - geweest, 1.0))
        out.flush()
        os.fsync(out.fileno())
    einde = time.monotonic()
    seconde = max(einde - start, 1e-6)
    mbps = geschreven / 1024 / 1024 / seconde
    if geschreven < 1024 * 1024:
        mbps = -1.0
    return digest.hexdigest(), einde, mbps


def _lees_journal(stage: Path) -> dict | None:
    bestand = stage / JOURNAL_NAME
    if not bestand.is_file():
        return None
    try:
        data = json.loads(bestand.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or data.get("version") != JOURNAL_VERSION:
        return None
    if not isinstance(data.get("files"), dict):
        return None
    return data


def _schrijf_journal(stage: Path, *, card: str, shoot: str, source: Path, files: dict) -> None:
    inhoud = {
        "version": JOURNAL_VERSION,
        "card_id": card,
        "shoot": shoot,
        "source": str(source),
        "updated_utc": datetime.now(timezone.utc).isoformat(),
        "files": files,
    }
    tijdelijk = stage / (JOURNAL_NAME + ".tmp")
    tijdelijk.write_text(json.dumps(inhoud, ensure_ascii=False, indent=2), encoding="utf-8")
    tijdelijk.replace(stage / JOURNAL_NAME)


def _vind_tussenstand(final: Path, card: str) -> tuple[Path | None, dict | None]:
    """Zoek een eerdere, niet afgeronde poging voor deze kaart in de bestemming."""
    if not final.parent.is_dir():
        return None, None
    for kandidaat in sorted(final.parent.glob(f".{card}.incomplete-*")):
        if not kandidaat.is_dir():
            continue
        journal = _lees_journal(kandidaat)
        if journal and journal.get("card_id") == card:
            return kandidaat, journal
    return None, None


def sorteer_bestanden(files: Iterable[Path], order: str = "klein-eerst") -> list[Path]:
    """Zet de bestanden in de volgorde waarin ze gekopieerd worden.

    ``klein-eerst`` laat de kleine bestanden voorgaan, zodat een preview in de
    montage snel compleet is terwijl de grote bestanden nog lopen. ``groot-eerst``
    is het omgekeerde en ``map`` houdt de volgorde van de kaart aan. Bij gelijke
    grootte beslist het pad, zodat de uitkomst altijd hetzelfde is.
    """
    if order not in FILE_ORDER:
        raise ValueError(f"Onbekende bestandsvolgorde: {order!r}; kies uit {', '.join(FILE_ORDER)}.")
    lijst = list(files)
    if order == "map":
        return lijst
    omgekeerd = order == "groot-eerst"
    return sorted(lijst, key=lambda p: (p.stat().st_size, p.as_posix()), reverse=omgekeerd)


def _noem_doel(pad: Path) -> str:
    return str(pad)


def ingest_card(
    source: str | Path,
    destinations: Iterable[str | Path],
    card_id: str,
    shoot: str,
    *,
    skip_system_files: bool = True,
    skip_patterns: Iterable[str] = (),
    file_delay_seconds: float = 0.0,
    max_megabytes_per_second: float | None = None,
    streams: int = 1,
    buffer_bytes: int | None = None,
    order: str = "klein-eerst",
    health_check: bool = True,
    health_reader=None,
    temperature_interval: float = 30.0,
    temperature_limit: float = 60.0,
    resume: bool = True,
    progress: Callable[[dict], None] | None = None,
    pause_event=None,
    cancel_event=None,
    direct_write: bool = False,
    client: str = "",
    branch: str = "",
    medium: str = "",
) -> dict:
    """Kopieer alle bruikbare bestanden en controleer elke bestemming.

    De bron wordt alleen gelezen. Bestemmingen worden in een tussenmap
    opgebouwd, teruggelezen en pas daarna in één keer definitief gemaakt.
    Eerder werk wordt hergebruikt: een afgebroken ingest gaat verder waar hij
    gebleven was.

    ``streams`` kopieert meerdere bestanden tegelijk (het aantal gelijktijdige
    lezers), ``buffer_bytes`` past de lees- en schrijfbuffer aan en ``order``
    bepaalt de volgorde: klein-eerst, groot-eerst of de volgorde van de kaart.
    Met ``health_check`` worden de bestemmingsschijven vóór het kopiëren
    gecontroleerd en tijdens het kopiëren op temperatuur gevolgd; kan het systeem
    dat niet zeggen, dan meldt het resultaat dat eerlijk als onbekend.
    """
    src = Path(source).expanduser().resolve(strict=True)
    if not src.is_dir():
        raise ValueError("Bron moet een map van de gemounte kaart zijn.")
    # Wat voor kaart is dit? Een RED-kaart mag je niet hetzelfde behandelen als een
    # GoPro-kaart: daar zit metadata naast het beeld die mee moet. Lukt de herkenning
    # niet, dan gaat de ingest gewoon door met het veilige advies.
    try:
        from inname.cameraherkenning import herken, waarschuw_voor_filter

        camera = herken(src)
        camera["filterwaarschuwingen"] = waarschuw_voor_filter(camera, list(skip_patterns))
    except Exception as fout:  # pragma: no cover - herkenning mag een ingest nooit stoppen
        camera = {"zekerheid": "onbekend", "advies": [], "treffers": [],
                  "fout": f"{type(fout).__name__}: {fout}"}
    card = clean_name(card_id)
    shoot_name = clean_name(shoot)
    dests = [Path(p).expanduser().resolve(strict=True) for p in destinations]
    if len(dests) < 2:
        raise ValueError("Kies minimaal twee bestaande, onafhankelijke bestemmingsmappen.")
    if len({str(p) for p in dests}) != len(dests):
        raise ValueError("Bestemmingen moeten verschillend zijn.")
    for d in dests:
        if not d.is_dir():
            raise ValueError(f"Bestemming is geen bestaande map: {d}")
        if _inside(src, d) or _inside(d, src):
            raise ValueError("Bron en bestemming mogen elkaar niet bevatten.")
    for i, a in enumerate(dests):
        for b in dests[i + 1:]:
            if _inside(a, b) or _inside(b, a):
                raise ValueError("Bestemmingsmappen mogen elkaar niet bevatten.")

    files, overgeslagen = selectie(src, skip_system_files=skip_system_files,
                                   skip_patterns=skip_patterns)
    files = sorteer_bestanden(files, order)
    total_bytes = sum(p.stat().st_size for p in files)
    # Naslag: de branche van de klant en de drager waar de kaart uit komt. Allebei sturen ze het
    # advies, en de branche komt in het manifest zodat later te zien is welke eisen golden.
    from naslag.naslag import NaslagError, advies_voor_branche, advies_voor_drager
    from naslag.naslag import branche as _branche, drager as _drager

    branche_naam = ""
    if str(branch).strip():
        try:
            branche_naam = _branche(branch).naam
        except NaslagError as fout:
            raise ValueError(str(fout)) from fout
    medium_naam = ""
    if str(medium).strip():
        try:
            medium_naam = _drager(medium).naam
        except NaslagError as fout:
            raise ValueError(str(fout)) from fout
    rels = [p.relative_to(src) for p in files]
    job_paths = [d / shoot_name / card for d in dests]
    if any(p.exists() for p in job_paths):
        raise FileExistsError("Deze kaart/productie bestaat al in een bestemming; niets overschreven.")

    prognose = ruimteprognose(dests, total_bytes)
    krap = [item for item in prognose if not item["fits"]]
    if krap:
        eerste = krap[0]
        raise OSError(
            "Onvoldoende vrije ruimte op bestemming: "
            f"{eerste['destination']} (nodig {total_bytes} bytes, vrij {eerste['free_bytes']}, "
            f"reserve {eerste['reserve_bytes']})"
        )

    staged: list[tuple[Path, Path, dict]] = []
    hergebruikt: list[str] = []
    gelezen: dict[str, str] = {}
    leesfouten: list[dict] = []
    waarschuwingen: list[str] = []
    traag = False
    streams = max(1, min(int(streams), MAX_STREAMS))
    if buffer_bytes is not None:
        buffer_bytes = max(MIN_BUFFER, min(int(buffer_bytes), MAX_BUFFER))
    plafond = max_megabytes_per_second * 1024 * 1024 if max_megabytes_per_second else None
    if plafond and streams > 1:
        # Het plafond geldt voor het geheel; elke stroom krijgt zijn eigen deel.
        plafond = plafond / streams
    if streams > 1 and file_delay_seconds:
        waarschuwingen.append(
            "De rust tussen bestanden vervalt bij parallelle stromen; het tempo-plafond blijft werken.")
        file_delay_seconds = 0.0
    klaar_om = 0.0
    gekopieerd = 0
    t0 = time.monotonic()
    slot = threading.Lock()
    # Doorvoer per bestemming: bytes, gemeten tijd en aantal bestanden.
    bestemming_stats: list[dict] = [{"bytes": 0, "seconden": 0.0, "bestanden": 0}
                                    for _ in dests]
    # Voortgang: hoeveel bytes zijn per bestand al klaar.
    bytes_gedaan_per_bestand: dict[str, int] = {}

    lezer = health_reader
    if health_check and lezer is None:
        from opslag.drive_health import lees_schijfstand as lezer  # noqa: PLC0415

    schijf_rapport: dict | None = None
    if health_check and lezer is not None:
        from opslag.drive_health import schijfcontrole

        schijf_rapport = schijfcontrole(dests, lezer=lezer)
        waarschuwingen.extend(schijf_rapport["warnings"])

    bewaking = None
    if health_check and lezer is not None:
        from opslag.drive_health import Temperatuurbewaking

        bewaking = Temperatuurbewaking(dests, lezer=lezer, interval=temperature_interval,
                                       grens=temperature_limit)
        bewaking.__enter__()

    try:
        for d, final in zip(dests, job_paths):
            final.parent.mkdir(parents=True, exist_ok=True)
            stage, journal = (None, None)
            if resume:
                stage, journal = _vind_tussenstand(final, card)
                if stage is not None and journal and journal.get("source") not in (None, str(src)):
                    stage, journal = None, None
            if stage is None:
                stage = Path(tempfile.mkdtemp(prefix=f".{card}.incomplete-", dir=final.parent))
                journal = {"files": {}}
            staged.append((stage, final, journal["files"]))

        def verwerk_bestand(rel: PurePosixPath) -> dict:
            """Kopieer één bestand naar alle bestemmingen; geeft het resultaat terug.

            Deze functie draait in een werkdraad. Ze raakt alleen de gedeelde
            boekhouding aan onder ``slot``; het kopiëren zelf gebeurt zonder slot,
            anders zouden de stromen op elkaar wachten.
            """
            nonlocal traag, klaar_om
            sleutel = rel.as_posix()
            bron_bestand = src / rel
            grootte = bron_bestand.stat().st_size

            hergebruikbaar = True
            for stage, _final, boekhouding in staged:
                eerdere = boekhouding.get(sleutel) if isinstance(boekhouding, dict) else None
                doel = stage / rel
                if not (isinstance(eerdere, dict) and isinstance(eerdere.get("sha256"), str)
                        and eerdere.get("size") == grootte and doel.is_file()
                        and doel.stat().st_size == grootte):
                    hergebruikbaar = False
                    break
            if hergebruikbaar:
                return {"sleutel": sleutel, "digest": staged[0][2][sleutel]["sha256"],
                        "hergebruikt": True, "fout": None, "size": grootte}

            try:
                _wacht_op_toestemming(pause_event, cancel_event)
                hashes = []
                laatste_mbps = -1.0
                for index, (stage, _final, boekhouding) in enumerate(staged):
                    doel = stage / rel
                    doel.parent.mkdir(parents=True, exist_ok=True)
                    with slot:
                        vorige_einde = klaar_om
                    if doel.exists():
                        doel.unlink()
                    digest, einde, mbps = _vertraagd_lezen(
                        bron_bestand, doel, max_bytes_per_second=plafond,
                        delay_seconds=file_delay_seconds if index == 0 else 0.0,
                        vorige_einde=vorige_einde, buffer_bytes=buffer_bytes,
                        direct_schrijven=direct_write)
                    laatste_mbps = mbps
                    if mbps > 0:
                        with slot:
                            bestemming_stats[index]["bytes"] += grootte
                            bestemming_stats[index]["seconden"] += grootte / 1024 / 1024 / mbps
                            bestemming_stats[index]["bestanden"] += 1
                    with slot:
                        klaar_om = max(klaar_om, einde)
                    if 0 <= mbps < SLOW_CARD_MBPS:
                        traag = True
                        with slot:
                            if not any("Trage kaart" in w for w in waarschuwingen):
                                waarschuwingen.append(
                                    f"Trage kaart gemeten: {mbps:.1f} MB/s, onder de "
                                    f"{SLOW_CARD_MBPS:.0f} MB/s. Controleer de kaartlezer of de kabel.")
                    hashes.append(digest)
                    if isinstance(boekhouding, dict):
                        with slot:
                            boekhouding[sleutel] = {"sha256": digest, "size": doel.stat().st_size}
                            _schrijf_journal(stage, card=card, shoot=shoot_name, source=src,
                                             files=boekhouding)
                return {"sleutel": sleutel, "digest": hashes[0], "hergebruikt": False,
                        "mbps": laatste_mbps, "fout": None, "size": grootte}
            except IngestCancelled:
                raise
            except OSError as fout:
                for stage, _final, boekhouding in staged:
                    with slot:
                        rest = stage / rel
                        if rest.exists():
                            rest.unlink()
                        if isinstance(boekhouding, dict):
                            boekhouding.pop(sleutel, None)
                            _schrijf_journal(stage, card=card, shoot=shoot_name, source=src,
                                             files=boekhouding)
                return {"sleutel": sleutel, "digest": None, "hergebruikt": False,
                        "mbps": -1.0, "fout": str(fout)}

        with ThreadPoolExecutor(max_workers=streams) as pool:
            wachtend: dict = {}
            volgende = 0
            try:
                while volgende < len(rels) or wachtend:
                    while volgende < len(rels) and len(wachtend) < streams:
                        # Pauzeren of stoppen wordt vóór elk nieuw bestand gezien; zo
                        # begint er na een stop geen bestand meer.
                        _wacht_op_toestemming(pause_event, cancel_event)
                        wachtend[pool.submit(verwerk_bestand, rels[volgende])] = rels[volgende]
                        volgende += 1
                    if not wachtend:
                        break
                    gereed, _ = wait(list(wachtend), return_when=FIRST_COMPLETED)
                    for toekomst in gereed:
                        wachtend.pop(toekomst, None)
                        uitkomst = toekomst.result()
                        sleutel = uitkomst["sleutel"]
                        if uitkomst["fout"]:
                            leesfouten.append({"path": sleutel, "reason": uitkomst["fout"]})
                        elif uitkomst["hergebruikt"]:
                            gelezen[sleutel] = uitkomst["digest"]
                            hergebruikt.append(sleutel)
                            bytes_gedaan_per_bestand[sleutel] = uitkomst.get("size", 0)
                        else:
                            gelezen[sleutel] = uitkomst["digest"]
                            gekopieerd += 1
                            bytes_gedaan_per_bestand[sleutel] = uitkomst.get("size", 0)
                        if progress is not None:
                            gedaan = gekopieerd + len(leesfouten)
                            verstreken = max(time.monotonic() - t0, 1e-6)
                            bytes_gedaan = sum(bytes_gedaan_per_bestand.values())
                            progress({"files_done": gedaan, "files_total": len(rels),
                                      "current": sleutel,
                                      "percent": round(gedaan / len(rels) * 100, 1),
                                      "errors": len(leesfouten),
                                      "bytes_done": bytes_gedaan,
                                      "bytes_total": total_bytes,
                                      "seconds": round(verstreken, 1),
                                      "mbps": round(bytes_gedaan / 1024 / 1024 / verstreken, 1)})
            except IngestCancelled:
                for toekomst in wachtend:
                    toekomst.cancel()
                raise

        _wacht_op_toestemming(pause_event, cancel_event)
        for stage, _final, _boekhouding in staged:
            for sleutel, digest in gelezen.items():
                kandidaat = stage / Path(sleutel)
                if not kandidaat.is_file() or _hash_file(kandidaat) != digest:
                    raise OSError(f"Checksumcontrole mislukt: {sleutel}")

        klaar: list[str] = sorted(gelezen)
        manifest = {
            "organization": "Werdens Media",
            "product": "Werdens Media Media Ingest",
            "card_id": card,
            "shoot": shoot_name,
            "shoot_label": str(shoot).strip(),
            "client": str(client).strip(),
            "branch": branche_naam,
            "medium": medium_naam,
            "camera": {
                "naam": camera.get("naam", ""),
                "soort": camera.get("soort", ""),
                "zekerheid": camera.get("zekerheid", ""),
                "bijzonderheid": camera.get("bijzonderheid", ""),
                "advies": list(camera.get("advies") or []),
                "nooit_overslaan": list(camera.get("nooit_overslaan") or []),
                "bijzondere_bestanden": list(camera.get("bijzondere_bestanden") or []),
                "filterwaarschuwingen": list(camera.get("filterwaarschuwingen") or []),
                "bron": camera.get("bron", ""),
                "treffers": [{"naam": t.get("naam"), "punten": t.get("punten"),
                              "bewijs": t.get("bewijs")} for t in (camera.get("treffers") or [])[:4]],
            },
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "algorithm": "SHA-256",
            "files": [{"path": rel, "size": (src / Path(rel)).stat().st_size,
                       "sha256": gelezen[rel]} for rel in klaar],
            "verified_destinations": len(staged),
            "skipped_files": overgeslagen,
            "failed_files": leesfouten,
            "resumed_files": len(hergebruikt),
            "warning": "Bewaar de originele kaart tot een extra onafhankelijke kopie gecontroleerd is.",
        }
        encoded = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
        for stage, _final, _boekhouding in staged:
            with (stage / "WERDENS_MEDIA_SHA256.json").open("xb") as f:
                f.write(encoded)
                f.flush()
                os.fsync(f.fileno())
            (stage / JOURNAL_NAME).unlink(missing_ok=True)
        for stage, final, _boekhouding in staged:
            stage.rename(final)

        duur = max(time.monotonic() - t0, 1e-6)
        doorvoer = round(total_bytes / 1024 / 1024 / duur, 1)
        if medium_naam:
            # Wat er uit een kaart komt hangt ook van de lezer af. Blijft de meting ver onder de
            # nominale doorvoer van deze drager, dan is dat het vermelden waard; de gemeten
            # snelheid is en blijft de echte.
            nominaal = _drager(medium_naam).doorvoer_mb_s
            if nominaal and doorvoer < 0.35 * nominaal:
                waarschuwingen.append(
                    f"{medium_naam} haalt nominaal {_drager(medium_naam).nominaal}, maar er is "
                    f"met {doorvoer} MB/s gelezen. Controleer de kaartlezer of de poort "
                    "(trage lezer, USB-2, of een kaart die op zijn eind loopt).")
        if leesfouten:
            waarschuwingen.append(
                f"{len(leesfouten)} bestand(en) konden niet gelezen worden; de rest is wel "
                "overgezet en gecontroleerd.")
        if overgeslagen:
            waarschuwingen.append(f"{len(overgeslagen)} systeembestand(en) of thumbnails overgeslagen.")
        if hergebruikt:
            waarschuwingen.append(f"{len(hergebruikt)} bestand(en) hergebruikt uit een eerdere poging.")
        temperatuur = (bewaking.samenvatting() if bewaking is not None
                       else {"metingen": 0, "hoogste_temperatuur_c": None, "meldingen": []})
        for melding in temperatuur["meldingen"]:
            if melding not in waarschuwingen:
                waarschuwingen.append(melding)
        for melding in camera.get("filterwaarschuwingen") or []:
            if melding not in waarschuwingen:
                waarschuwingen.append(melding)
        return {
            "status": "partial" if leesfouten else "verified",
            "card_id": card,
            "shoot": shoot_name,
            "branch": branche_naam,
            "medium": medium_naam,
            "naslag": {
                **({"branche": advies_voor_branche(branche_naam)} if branche_naam else {}),
                **({"drager": advies_voor_drager(medium_naam, bytes_=total_bytes)}
                   if medium_naam else {}),
            },
            "camera": {"naam": camera.get("naam", ""), "soort": camera.get("soort", ""),
                       "zekerheid": camera.get("zekerheid", ""),
                       "bijzonderheid": camera.get("bijzonderheid", ""),
                       "advies": list(camera.get("advies") or []),
                       "filterwaarschuwingen": list(camera.get("filterwaarschuwingen") or []),
                       "bron": camera.get("bron", "")},
            "file_count": len(klaar),
            "bytes": total_bytes,
            "destinations": [_noem_doel(p) for p in job_paths],
            "manifest": manifest,
            "skipped_files": overgeslagen,
            "failed_files": leesfouten,
            "read_errors": leesfouten,
            "resumed_files": len(hergebruikt),
            "copied_files": gekopieerd,
            "throughput_mbps": doorvoer,
            "throughput_per_destination": [
                {"destination": _noem_doel(final),
                 "mbps": (round(stat["bytes"] / 1024 / 1024 / stat["seconden"], 1)
                          if stat["seconden"] > 0 else None),
                 "bytes": stat["bytes"],
                 "files": stat["bestanden"]}
                for (stage, final, _boekhouding), stat in zip(staged, bestemming_stats)],
            "direct_write": bool(direct_write),
            "slow_card": traag,
            "streams": streams,
            "buffer_bytes": buffer_bytes,
            "file_order": order,
            "drive_health": schijf_rapport,
            "temperature": temperatuur,
            "warnings": waarschuwingen,
            "space_prognosis": prognose,
        }
    except IngestCancelled:
        raise
    except Exception as fout:
        if hasattr(fout, "add_note"):
            fout.add_note(
                "De tussenstand blijft staan; start dezelfde opdracht opnieuw om verder te gaan "
                "waar hij gebleven was.")
        raise
    finally:
        if bewaking is not None:
            bewaking.stop()


def schijf_controle_opdracht(destinations: Iterable[str | Path], *, lezer=None) -> dict:
    """Controleer de schijven van de bestemmingen zonder iets te kopiëren.

    Bedoeld om vóór een draaidag te zien of beide bestemmingsschijven nog te
    vertrouwen zijn. Kan het systeem de cijfers niet geven, dan staat dat er als
    onbekend in plaats van dat er iets verzonnen wordt.
    """
    dests = [Path(p).expanduser() for p in destinations]
    if not dests:
        raise ValueError("Geef minimaal één bestemmingsmap op om te controleren.")
    if lezer is None:
        from opslag.drive_health import lees_schijfstand as lezer  # noqa: PLC0415
    from opslag.drive_health import schijfcontrole

    return schijfcontrole(dests, lezer=lezer)


def ruimte_prognose_opdracht(source: str | Path, destinations: Iterable[str | Path], *,
                             skip_system_files: bool = True,
                             skip_patterns: Iterable[str] = ()) -> dict:
    """Alleen vooruitkijken: past deze kaart nog, en welke schijf raakt het eerst vol."""
    src = Path(source).expanduser().resolve(strict=True)
    files, overgeslagen = selectie(src, skip_system_files=skip_system_files,
                                   skip_patterns=skip_patterns)
    nodig = sum(p.stat().st_size for p in files)
    dests = [Path(p).expanduser().resolve(strict=True) for p in destinations]
    prognose = ruimteprognose(dests, nodig)
    krap = [item for item in prognose if not item["fits"]]
    return {
        "status": "onvoldoende_ruimte" if krap else "past",
        "files": len(files),
        "needed_bytes": nodig,
        "skipped_files": overgeslagen,
        "space_prognosis": prognose,
        "first_to_fill": krap[0]["destination"] if krap else (prognose[0]["destination"] if prognose else ""),
        "warnings": [f"Onvoldoende ruimte op {item['destination']}" for item in krap],
    }


def discard_incomplete(destination: str | Path, card_id: str, shoot: str) -> dict:
    """Gooi de tussenstand van een gestopte ingest weg (bewust, één opdracht)."""
    dest = Path(destination).expanduser().resolve(strict=True)
    card = clean_name(card_id)
    shoot_name = clean_name(shoot)
    verwijderd: list[str] = []
    for kandidaat in sorted((dest / shoot_name).glob(f".{card}.incomplete-*")) if (dest / shoot_name).is_dir() else []:
        if kandidaat.is_dir():
            shutil.rmtree(kandidaat, ignore_errors=True)
            verwijderd.append(str(kandidaat))
    return {"removed": verwijderd, "count": len(verwijderd)}


def verificatie_planning(mappen: Iterable[str | Path], *, dagen: int = 30,
                         nu: datetime | None = None) -> dict:
    """Welke kopieën zijn zo oud dat ze opnieuw gecontroleerd moeten worden?

    Zoekt in elke opgegeven map (en één niveau dieper) naar
    ``WERDENS_MEDIA_SHA256.json``, rekent uit hoe oud het manifest is en zet het
    oudste bovenaan. Mappen of manifesten die niet te lezen zijn worden apart
    gemeld in plaats van stil overgeslagen.
    """
    moment = nu or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    te_controleren: list[dict] = []
    overgeslagen: list[str] = []
    gevonden = 0
    for map_ in mappen:
        wortel = Path(map_).expanduser()
        if not wortel.is_dir():
            overgeslagen.append(f"{wortel}: geen bestaande map")
            continue
        kandidaten = sorted(wortel.glob(f"*/{MANIFEST_NAME}"))
        eigen = wortel / MANIFEST_NAME
        if eigen.is_file():
            kandidaten.insert(0, eigen)
        if not kandidaten:
            overgeslagen.append(f"{wortel}: geen manifest gevonden")
            continue
        for manifest_file in kandidaten:
            try:
                manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
            except (OSError, ValueError) as fout:
                overgeslagen.append(f"{manifest_file}: niet te lezen ({fout})")
                continue
            gevonden += 1
            geschreven = manifest.get("created_utc") or ""
            try:
                tijdstip = datetime.fromisoformat(str(geschreven))
            except ValueError:
                tijdstip = datetime.fromtimestamp(manifest_file.stat().st_mtime, tz=timezone.utc)
            if tijdstip.tzinfo is None:
                tijdstip = tijdstip.replace(tzinfo=timezone.utc)
            leeftijd = (moment - tijdstip).days
            if leeftijd >= dagen:
                te_controleren.append({
                    "manifest": str(manifest_file),
                    "kopie": str(manifest_file.parent),
                    "kaart": str(manifest.get("card_id") or ""),
                    "productie": str(manifest.get("shoot") or ""),
                    "gemaakt": tijdstip.isoformat(timespec="seconds"),
                    "leeftijd_dagen": leeftijd,
                    "bestanden": len(manifest.get("files") or []),
                })
    te_controleren.sort(key=lambda regel: regel["leeftijd_dagen"], reverse=True)
    return {"dagen": dagen, "gevonden": gevonden, "aantal": len(te_controleren),
            "te_controleren": te_controleren, "overgeslagen": overgeslagen}


def verify_manifest(manifest_path: str | Path) -> dict:
    """Verify one destination against its sidecar without modifying any files."""
    supplied = Path(manifest_path).expanduser()
    if supplied.is_symlink():
        raise ValueError("Het manifest mag geen symbolische link zijn.")
    manifest_file = supplied.resolve(strict=True)
    if not manifest_file.is_file() or manifest_file.name != "WERDENS_MEDIA_SHA256.json":
        raise ValueError("Selecteer het bestand WERDENS_MEDIA_SHA256.json.")
    root = manifest_file.parent
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("algorithm") != "SHA-256":
        raise ValueError("Onbekend of ongeldig checksummanifest.")
    entries = manifest.get("files")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Manifest bevat geen bestandslijst.")

    expected: set[str] = set()
    missing: list[str] = []
    modified: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Ongeldige bestandsregel in manifest.")
        relative = entry.get("path")
        size = entry.get("size")
        digest = entry.get("sha256")
        if not isinstance(relative, str) or not relative or "\\" in relative:
            raise ValueError("Ongeldig relatief bestandspad in manifest.")
        rel = PurePosixPath(relative)
        if not rel.parts or rel.is_absolute() or any(part in ("", ".", "..") for part in rel.parts) or ":" in rel.parts[0]:
            raise ValueError("Manifestpad mag de bestemmingsmap niet verlaten.")
        normalized = rel.as_posix()
        if normalized in expected:
            raise ValueError(f"Dubbel bestandspad in manifest: {normalized}")
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            raise ValueError(f"Ongeldige bestandsgrootte in manifest: {normalized}")
        if not isinstance(digest, str) or not _is_sha256(digest):
            raise ValueError(f"Ongeldige SHA-256-waarde in manifest: {normalized}")
        expected.add(normalized)

        candidate = root.joinpath(*rel.parts)
        current = root
        for part in rel.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError(f"Symbolische link geweigerd: {normalized}")
        resolved = candidate.resolve(strict=False)
        if not _inside(resolved, root):
            raise ValueError("Manifestpad mag de bestemmingsmap niet verlaten.")
        if not candidate.is_file():
            missing.append(normalized)
        elif candidate.stat().st_size != size or _hash_file(candidate) != digest:
            modified.append(normalized)

    actual: set[str] = set()
    for candidate in root.rglob("*"):
        if candidate.is_symlink():
            raise ValueError(f"Symbolische link geweigerd: {candidate.relative_to(root).as_posix()}")
        if candidate.is_file() and candidate != manifest_file:
            actual.add(candidate.relative_to(root).as_posix())
    extra = sorted(actual - expected)
    missing.sort()
    modified.sort()
    mismatches = sorted(set(missing + modified))
    return {
        "status": "verified" if not mismatches and not extra else "mismatch",
        "checked_files": len(entries),
        "mismatches": mismatches,
        "missing_files": missing,
        "modified_files": modified,
        "extra_files": extra,
        "card_id": str(manifest.get("card_id") or ""),
        "shoot": str(manifest.get("shoot") or ""),
        "manifest_path": str(manifest_file),
    }


def _is_sha256(value: str) -> bool:
    if len(value) != 64:
        return False
    return all(teken in "0123456789abcdef" for teken in value)


def _koffer_opdracht(parser, args) -> None:
    """De flightcase-opdrachten: status wegschrijven, dienst starten, publiceren of lezen.

    Alles komt uit :mod:`applicatie.kofferstatus` en :mod:`applicatie.statusserver`, zodat de
    opdrachtregel en het dashboard exact dezelfde status gebruiken. De versie wordt uit het
    dashboard gehaald als dat kan; lukt dat niet (geen tkinter), dan blijft het veld leeg in plaats
    van met een verzonnen nummer gevuld.
    """
    from applicatie.accounts import app_data_dir
    from applicatie.kofferstatus import (
        STANDAARD_POORT, bouw_status, haal_status_op, lees_status, publiceer_status, schijven_van,
        schrijf_status, statusregel,
    )
    from applicatie.notifications import machine_naam
    from applicatie.statusserver import StatusServer

    try:
        from applicatie.dashboard_ui import APP_VERSION as versie
    except Exception:  # het dashboard is optioneel in deze omgeving
        versie = ""

    pad = Path(args.koffer_pad).expanduser() if args.koffer_pad \
        else app_data_dir() / "kofferstatus.json"
    machine = args.koffer_machine or machine_naam()
    schijven = schijven_van(args.koffer_schijf) if args.koffer_schijf else []

    if args.koffer == "status":
        status = bouw_status(machine=machine, versie=versie, schijven=schijven)
        uitkomst = schrijf_status(pad, status)
        print(json.dumps({**uitkomst, "regel": statusregel(lees_status(pad))}, ensure_ascii=False))
        return

    if args.koffer == "publiceer":
        if not args.koffer_doel:
            parser.exit(2, "FOUT: geef met --koffer-doel de map op waar de status naartoe gaat\n")
        status = bouw_status(machine=machine, versie=versie, schijven=schijven)
        schrijf_status(pad, status)
        print(json.dumps(publiceer_status(status, args.koffer_doel), ensure_ascii=False))
        return

    if args.koffer == "lees":
        bron = (args.koffer_bron or "").strip()
        if not bron:
            parser.exit(2, "FOUT: geef met --koffer-bron het adres of het bestand van de koffer op\n")
        gelezen = haal_status_op(bron) if bron.startswith(("http://", "https://")) \
            else lees_status(Path(bron).expanduser())
        print(statusregel(gelezen))
        print(json.dumps(gelezen, ensure_ascii=False, indent=2))
        return

    if args.koffer == "meld":
        from applicatie.koffermeldpunt import meld_status

        adres = (args.koffer_meld_adres or "").strip()
        sleutel = args.koffer_meld_sleutel or ""
        if not adres or not sleutel:
            # Zonder adres (of sleutel) op de opdrachtregel geldt wat er in de instellingen staat:
            # zo gebruikt `--koffer meld` hetzelfde doel als het kofferscherm, waar een beheerder de
            # website van het studio-dashboard instelt.
            from applicatie.app_settings import SettingsStore

            bewaard = SettingsStore.load()
            adres = adres or str(bewaard.get("koffer_meld_adres") or "").strip()
            sleutel = sleutel or str(bewaard.get("koffer_meld_sleutel") or "")
        if not adres:
            parser.exit(2, "FOUT: geef met --koffer-meld-adres het adres van het meldpunt op, of "
                           "stel de website van het studio-dashboard in bij de instellingen\n")
        status = bouw_status(machine=machine, versie=versie, schijven=schijven)
        schrijf_status(pad, status)
        uitkomst = meld_status(status, adres, sleutel=sleutel)
        print(json.dumps(uitkomst, ensure_ascii=False))
        if not uitkomst.get("gemeld"):
            parser.exit(1, f"FOUT: melden lukte niet: {uitkomst.get('reden')}\n")
        return

    if args.koffer == "meldpunt-lees":
        from applicatie.koffermeldpunt import lees_meldpunt

        bewaarmap = Path(args.koffer_meldpunt_pad).expanduser() if args.koffer_meldpunt_pad \
            else app_data_dir() / "meldpunt"
        regels = lees_meldpunt(bewaarmap)
        for regel in regels:
            print(statusregel(regel))
        if not regels:
            print(f"Geen enkele koffer heeft zich gemeld; de bewaarmap is {bewaarmap}")
        print(json.dumps(regels, ensure_ascii=False, indent=2))
        return

    if args.koffer == "meldpunt":
        from applicatie.koffermeldpunt import MELDPUNT_POORT, Meldpunt

        bewaarmap = Path(args.koffer_meldpunt_pad).expanduser() if args.koffer_meldpunt_pad \
            else app_data_dir() / "meldpunt"
        poort = int(args.koffer_meldpunt_poort or MELDPUNT_POORT)
        try:
            meldpunt = Meldpunt(bewaarmap, poort=poort, host="0.0.0.0",
                                sleutel=args.koffer_meld_sleutel or "").start()
        except OSError as fout:
            parser.exit(2, f"FOUT: het meldpunt kon niet starten op poort {poort}: {fout}\n")
        print(f"Meldpunt luistert op poort {meldpunt.poort}; koffers melden zich op {meldpunt.url}")
        print(f"De standen komen in {bewaarmap} en zijn te lezen op "
              f"http://{machine_naam()}:{meldpunt.poort}/ — stoppen met Ctrl+C.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            meldpunt.stop()
            print("\nMeldpunt gestopt.")
        return

    # De statusdienst: blijven draaien tot de gebruiker stopt.
    poort = int(args.koffer_poort or STANDAARD_POORT)
    try:
        dienst = StatusServer(pad, poort=poort, host="0.0.0.0").start()
    except OSError as fout:
        parser.exit(2, f"FOUT: de statusdienst kon niet starten op poort {poort}: {fout}\n")
    print(f"Statusdienst luistert op poort {dienst.poort}; het statusbestand staat op {dienst.url}")
    print(f"Een scherm op de set opent http://{machine_naam()}:{dienst.poort}/ — stoppen met Ctrl+C.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        dienst.stop()
        print("\nStatusdienst gestopt.")


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Werdens Media Media Ingest — gecontroleerde media-inname")
    parser.add_argument("--controleer", metavar="MANIFEST",
                        help="Controleer een bestaande kopie aan de hand van WERDENS_MEDIA_SHA256.json")
    parser.add_argument("--ruimte", action="store_true",
                        help="Alleen vooruitkijken of de kaart nog past, zonder te kopiëren")
    parser.add_argument("--bron", help="Gemounte kaartmap (alleen lezen)")
    parser.add_argument("--doel", nargs=2, metavar=("SSD1", "SSD2"), help="Twee bestaande, onafhankelijke doelmappen")
    parser.add_argument("--kaart", help="Unieke kaart-ID, bijvoorbeeld CAM-A-001")
    parser.add_argument("--productie", help="Naam van productie/draaidag")
    parser.add_argument("--opdrachtgever", default="", help="Naam van de klant; komt in het manifest, het klantportaal en de rapporten")
    parser.add_argument("--branche", default="",
                        help="Soort klant (omroep, bruiloft, zorg, ...): het advies en de eisen "
                             "van die branche komen in het manifest en het resultaat")
    parser.add_argument("--kaartsoort", default="", metavar="DRAGER",
                        help="Waar de kaart uit komt (CFexpress Type B, SD UHS-II, ...): de "
                             "verwachte leestijd en het bewaaradvies komen erbij")
    parser.add_argument("--naslag", metavar="SOORT", choices=("dragers", "rollen", "branches",
                                                             "alles"),
                        help="Toon de naslag: dragers, rollen (functietitels) of branches")
    parser.add_argument("--cloud", choices=("lijst", "controle", "s3-upload", "azure-upload"),
                        metavar="WAT",
                        help="Cloud- en opslagdiensten: 'lijst' toont de diensten, 'controle' "
                             "kijkt of een bestemming echt synchroon loopt, 's3-upload' zet een "
                             "bestand in een S3-compatibele opslag, 'azure-upload' doet hetzelfde "
                             "voor een Azure Blob-container (eigen ondertekening)")
    parser.add_argument("--cloud-map", help="De map om te controleren (bij --cloud controle)")
    parser.add_argument("--cloud-dienst", help="Naam van de dienst, bijvoorbeeld Dropbox")
    parser.add_argument("--cloud-eindpunt", help="Eindpunt van de S3-opslag (met https://)")
    parser.add_argument("--cloud-emmer", help="Naam van de bucket of emmer")
    parser.add_argument("--cloud-container",
                        help="Container in Azure Blob (bij --cloud azure-upload)")
    parser.add_argument("--cloud-sleutel-id", help="Sleutel-id van de S3-opslag")
    parser.add_argument("--cloud-doel", help="Naam van het object in de opslag")
    parser.add_argument("--cloud-voorvoegsel", default="", help="Map binnen de bucket")
    parser.add_argument("--cloud-regio", default="us-east-1", help="Regio van de S3-opslag")
    parser.add_argument("--cloud-test", action="store_true",
                        help="Schrijf een testbestand heen en lees het terug in plaats van te "
                             "uploaden")
    parser.add_argument("--platform", metavar="NAAM",
                        help="Toon wat de software van één besturingssysteem vraagt "
                             "(bijvoorbeeld 'Ubuntu LTS' of 'pve')")
    parser.add_argument("--platform-matrix", nargs="?", const="", metavar="SOORT",
                        help="Toon de compatibiliteitsmatrix (optioneel gefilterd op soort)")
    parser.add_argument("--platform-controle", action="store_true",
                        help="Toets de machine waarop je dit draait aan de matrix")
    parser.add_argument("--netwerk", choices=("lijst", "toets", "controle", "tijd"), metavar="WAT",
                        help="Netwerk en verbindingen: 'lijst' toont de twintig regels, 'toets' "
                             "leest de netwerkkaarten van deze machine, 'controle' meet met een "
                             "proefbestand wat er werkelijk naar een bestemming gaat en 'tijd' "
                             "rekent een overdracht uit")
    parser.add_argument("--netwerk-naam", metavar="NAAM",
                        help="De verbinding, bijvoorbeeld '10 GbE' of 'SMB' (los: toont de uitleg)")
    parser.add_argument("--netwerk-link", metavar="NAAM",
                        help="De verbinding onder een protocol (bijvoorbeeld '10 GbE')")
    parser.add_argument("--netwerk-pad", metavar="MAP",
                        help="De bestemming om te meten (bij --netwerk controle)")
    parser.add_argument("--netwerk-omvang", type=float, metavar="GB",
                        help="De omvang in gigabytes (bij --netwerk tijd)")
    parser.add_argument("--netwerk-soort", metavar="SOORT",
                        help="Filter op soort: bekabeld, draadloos, bus of protocol")
    parser.add_argument("--melding", choices=("kanalen", "gebeurtenissen", "uitleg", "test"),
                        metavar="WAT",
                        help="Meldingen en kanalen: 'kanalen' toont de veertien kanalen, "
                             "'gebeurtenissen' de zes momenten, 'uitleg' legt één kanaal uit en "
                             "'test' verstuurt een proefbericht via dat kanaal")
    parser.add_argument("--melding-kanaal", metavar="KANAAL",
                        help="Het kanaal (bij --melding uitleg en --melding test), bijvoorbeeld "
                             "'telegram' of 'rss'")
    parser.add_argument("--melding-tekst", metavar="TEKST",
                        help="De tekst van het proefbericht (bij --melding test)")
    parser.add_argument("--melding-gebeurtenis", metavar="NAAM",
                        help="Toon wanneer één gebeurtenis meldt (bijvoorbeeld 'volle_schijf')")
    parser.add_argument("--postproductie-lijst", action="store_true",
                        help="Toon de twintig programma's in de postproductie")
    parser.add_argument("--postproductie", metavar="PROGRAMMA",
                        help="Toon de mappen en de overdracht van één programma")
    parser.add_argument("--postproductie-post", metavar="PROGRAMMA",
                        help="Zet de overdracht naar dat programma klaar (met --bron en --post-doel)")
    parser.add_argument("--post-doel", metavar="MAP",
                        help="Waar de overdracht naar de postproductie moet komen")
    parser.add_argument("--script", metavar="BESTAND",
                        help="Draaiboek in Fountain-indeling; de scènekoppen gaan mee in de overdracht")
    parser.add_argument("--vertraging", type=float, default=0.0,
                        help="Seconden rust tussen twee bestanden (oudere of warme kaartlezers)")
    parser.add_argument("--plafond", type=float, default=None,
                        help="Maximale doorvoer in MB/s, bijvoorbeeld 20")
    parser.add_argument("--alles-meenemen", action="store_true",
                        help="Ook systeembestanden en thumbnails kopiëren")
    parser.add_argument("--filter", action="append", default=[],
                        help="Eigen uitsluitpatroon, bijvoorbeeld '*.LRV' (meerdere keren te gebruiken)")
    parser.add_argument("--geen-vervolg", action="store_true",
                        help="Niet verdergaan met een eerdere, afgebroken poging")
    parser.add_argument("--stromen", type=int, default=1,
                        help="Aantal bestanden tegelijk kopiëren (1 tot 8; standaard 1)")
    parser.add_argument("--direct-schrijven", action="store_true",
                        help="De schrijfsysteemcache overslaan: elke schrijfactie wacht op de schijf "
                             "(langzamer, maar de tussenstand staat ook bij stroomuitval op de schijf)")
    parser.add_argument("--buffer", type=int, default=0, metavar="BYTES",
                        help="Grootte van de lees- en schrijfbuffer in bytes (0 = automatisch)")
    parser.add_argument("--volgorde", choices=FILE_ORDER, default="klein-eerst",
                        help="Bestandsvolgorde: klein-eerst (preview snel compleet), "
                             "groot-eerst of map (volgorde van de kaart)")
    parser.add_argument("--schijfcontrole", action="store_true",
                        help="Alleen de gezondheid en temperatuur van de bestemmingsschijven tonen")
    parser.add_argument("--geen-schijfcontrole", action="store_true",
                        help="De schijfcontrole en temperatuurbewaking overslaan")
    parser.add_argument("--bewijs", metavar="MAP",
                        help="Schrijf na de ingest een afleverbewijs (PDF) en hashlijst (CSV) in deze map")
    parser.add_argument("--ontvanger", default="",
                        help="Naam die op het afleverbewijs bij de ondertekening komt")
    parser.add_argument("--samenvatting", nargs="?", type=int, const=7, metavar="DAGEN",
                        default=None,
                        help="Toon het weekoverzicht uit de geschiedenis (standaard zeven dagen)")
    parser.add_argument("--geschiedenis", metavar="BESTAND",
                        help="Ander bestand met de ingestgeschiedenis dan het standaardbestand")
    parser.add_argument("--planning", metavar="BESTAND",
                        help="Draaiplanning (CSV of ICS) inlezen; zonder --bron laat dit de draaidag zien")
    parser.add_argument("--datum", help="Datum (jjjj-mm-dd) waarop de planning wordt bekeken")
    parser.add_argument("--verificatieplanning", nargs="+", metavar="MAP",
                        help="Welke bestaande kopieën zijn aan hercontrole toe (ouder dan --dagen)")
    parser.add_argument("--dagen", type=int, default=30, metavar="N",
                        help="Leeftijd in dagen waarna een kopie opnieuw gecontroleerd moet worden (standaard 30)")
    parser.add_argument("--herkenning", metavar="BRON",
                        help="Herken de kaartstructuur (merk en formaat) van een gemounte kaart")
    parser.add_argument("--formaten", metavar="BRON",
                        help="Welke beeld- en geluidsformaten staan er werkelijk op de kaart?")
    parser.add_argument("--verificatie", choices=("lijst", "digest", "vergelijk", "nummering"),
                        metavar="WAT",
                        help="De controles van groep K: de lijst, een controlesom, een "
                             "mapvergelijking of de gaten in de nummering")
    parser.add_argument("--verificatie-bron", metavar="PAD",
                        help="Bronbestand of bronmap voor --verificatie")
    parser.add_argument("--verificatie-doel", metavar="PAD",
                        help="Doelbestand of doelmap voor --verificatie vergelijk")
    parser.add_argument("--verificatie-algoritme", default="sha256",
                        help="Controlesom voor --verificatie digest (sha256, sha512, crc32, ...)")
    parser.add_argument("--vijftig", choices=("lijst", "controlesom", "minimaal", "ontkoppel"),
                        metavar="WAT",
                        help="50-boek: de lijst, de controlesomkeuze bij een volume, te kleine "
                             "bestanden opsporen in een map, of een kaart veilig ontkoppelen")
    parser.add_argument("--vijftig-bytes", type=int, default=0, metavar="BYTES",
                        help="Volume voor --vijftig controlesom")
    parser.add_argument("--vijftig-algoritme", metavar="ALGORITME", default="sha256",
                        help="sha256, blake3 of xxh3 voor --vijftig controlesom")
    parser.add_argument("--vijftig-pad", metavar="MAP", help="Map of schijf voor --vijftig minimaal/ontkoppel")
    parser.add_argument("--doelen", choices=("lijst", "zoek", "share"), metavar="WAT",
                        help="50-boek (netwerk en cloud): de lijst met clouddoelen en hun bron, een "
                             "doel opzoeken, of een netwerkshare als bestemming inrichten")
    parser.add_argument("--doelen-zoek", metavar="NAAM", default="", help="Naam voor --doelen zoek")
    parser.add_argument("--doelen-pad", metavar="PAD", help="Share of pad voor --doelen share")
    parser.add_argument("--rechten", choices=("lijst", "gast"), metavar="WAT",
                        help="50-boek (accounts en rechten): de lijst, of een gastaccount voor een "
                             "klant aanmaken dat alleen mag lezen")
    parser.add_argument("--rechten-klant", metavar="KLANT", default="",
                        help="Klantnaam voor --rechten gast")
    parser.add_argument("--setwerk", choices=("lijst", "tijdcode", "instellingen"), metavar="WAT",
                        help="50-boek (media en set): de lijst, seconden omrekenen naar tijdcode, of "
                             "een geexporteerd instellingenbestand inlezen")
    parser.add_argument("--setwerk-seconden", type=float, default=0.0, metavar="SECONDEN",
                        help="Seconden voor --setwerk tijdcode")
    parser.add_argument("--setwerk-pad", metavar="BESTAND", help="Bestand voor --setwerk instellingen")
    parser.add_argument("--samenwerking", choices=("lijst", "geschiedenis"), metavar="WAT",
                        help="250-boek groep K (klant, samenwerking en goedkeuring): de lijst, of de "
                             "klantgeschiedenis uit een bestand met leveringen")
    parser.add_argument("--samenwerking-pad", metavar="BESTAND",
                        help="JSON met leveringen voor --samenwerking geschiedenis")
    parser.add_argument("--kiosk", choices=("lijst", "lamp"), metavar="WAT",
                        help="250-boek groep L (kiosk, behuizing en stroom): de lijst, of de kleur van "
                             "het statuslampje bij een reeks toestanden")
    parser.add_argument("--kiosk-status", metavar="TOESTANDEN", default="",
                        help="Komma-gescheiden toestanden voor --kiosk lamp")
    parser.add_argument("--beheer", choices=("lijst", "fout", "hulp"), metavar="WAT",
                        help="250-boek groep M (onderhoud, updates en support): de lijst, een "
                             "foutcode verklaren, of in de hulp zoeken")
    parser.add_argument("--beheer-code", metavar="CODE", default="",
                        help="Foutcode voor --beheer fout")
    parser.add_argument("--beheer-zoek", metavar="TERM", default="",
                        help="Zoekterm voor --beheer hulp")
    parser.add_argument("--koppeling", choices=("lijst", "tijdcode"), metavar="WAT",
                        help="250-boek groep N (koppelingen met andere software): de lijst, of een "
                             "aantal frames omrekenen naar tijdcode")
    parser.add_argument("--koppeling-frames", type=int, default=0, metavar="FRAMES",
                        help="Aantal frames voor --koppeling tijdcode")
    parser.add_argument("--bedrijf", choices=("lijst", "pakketten", "prijslijst"), metavar="WAT",
                        help="250-boek groep O (bedrijfsvoering en dienstverlening): de lijst, de "
                             "pakketten met hun voordeel, of de prijslijst per dienst")
    parser.add_argument("--sleutels", choices=("lijst", "licentie", "noodtoegang"), metavar="WAT",
                        help="250-boek groep F (accounts, sleutels en beveiliging): de lijst, een "
                             "machinegebonden licentie, of een noodtoegangssleutel voor een gebruiker")
    parser.add_argument("--sleutels-machine", metavar="MACHINE", default="",
                        help="Machinenummer voor --sleutels licentie")
    parser.add_argument("--sleutels-gebruiker", metavar="NAAM", default="",
                        help="Gebruikersnaam voor --sleutels noodtoegang")
    parser.add_argument("--naleving", choices=("lijst", "verzegel"), metavar="WAT",
                        help="250-boek groep G (controle, logboek en naleving): de lijst, of een "
                             "productie verzegelen met een digitale handtekening")
    parser.add_argument("--naleving-productie", metavar="NAAM", default="",
                        help="Productienaam voor --naleving verzegel")
    parser.add_argument("--opleverrapport", choices=("lijst", "samenvatting"), metavar="WAT",
                        help="250-boek groep H (rapportage en oplevering): de lijst, of een "
                             "samenvatting van een pagina voor een klant wegschrijven")
    parser.add_argument("--opleverrapport-pad", metavar="BESTAND",
                        help="Doelbestand voor --opleverrapport samenvatting")
    parser.add_argument("--opleverrapport-klant", metavar="KLANT", default="",
                        help="Klantnaam voor --opleverrapport samenvatting")
    parser.add_argument("--media", choices=("lijst", "inventaris"), metavar="WAT",
                        help="250-boek groep I (media verwerken en preview): de lijst, of een map "
                             "doorlopen en de clips op een rij zetten")
    parser.add_argument("--media-pad", metavar="MAP", help="Map voor --media inventaris")
    parser.add_argument("--werkproces", choices=("lijst", "planning"), metavar="WAT",
                        help="250-boek groep J (werkproces, planning en set): de lijst, of een "
                             "draaidagplanning opbouwen uit een draaiboek")
    parser.add_argument("--werkproces-bron", metavar="BESTAND", help="Draaiboek voor --werkproces planning")
    parser.add_argument("--werkproces-datum", metavar="DATUM", default="",
                        help="Datum voor --werkproces planning")
    parser.add_argument("--kaarten", choices=("lijst", "type"), metavar="WAT",
                        help="250-boek groep A (camera's en kaarten): de lijst, of het kaarttype en de "
                             "camerastructuur bepalen uit een echte kaartmap")
    parser.add_argument("--kaarten-pad", metavar="MAP", help="Kaartmap voor --kaarten type")
    parser.add_argument("--prestaties", choices=("lijst", "prioriteit"), metavar="WAT",
                        help="250-boek groep B (ingest-prestaties): de lijst, of de procesprioriteit "
                             "van de ingest tonen en zetten")
    parser.add_argument("--prestaties-niveau", metavar="NIVEAU", default="hoog",
                        help="laag, gewoon, hoog of hoogst voor --prestaties prioriteit")
    parser.add_argument("--opslag", choices=("lijst", "archieflaag"), metavar="WAT",
                        help="250-boek groep C (opslag, RAID en archief): de lijst, of de archieflaag "
                             "die bij een aantal dagen onbekeken past")
    parser.add_argument("--opslag-dagen", type=int, default=0, metavar="DAGEN",
                        help="Aantal dagen onbekeken voor --opslag archieflaag")
    parser.add_argument("--verbindingen", choices=("lijst", "doorvoer", "wol"), metavar="WAT",
                        help="250-boek groep D (netwerk en verbindingen): de lijst, de doorvoer van een "
                             "bestemming echt meten, of een Wake-on-LAN-pakket opbouwen")
    parser.add_argument("--verbindingen-pad", metavar="MAP", help="Bestemming voor --verbindingen doorvoer")
    parser.add_argument("--verbindingen-mac", metavar="MAC", default="",
                        help="Mac-adres voor --verbindingen wol")
    parser.add_argument("--cloudsync", choices=("lijst", "link"), metavar="WAT",
                        help="250-boek groep E (cloudplatformen en synchronisatie): de lijst, of een "
                             "deelbare link voor een oplevering opbouwen")
    parser.add_argument("--cloudsync-productie", metavar="NAAM", default="",
                        help="Productienaam voor --cloudsync link")
    parser.add_argument("--kwaliteit", choices=("lijst", "rook", "testset", "meting"), metavar="WAT",
                        help="Kwaliteit en testen (500-boek 401-420): de lijst, een rooktest op een map, "
                             "een testset klaarzetten of de lees- en schrijfsnelheid meten")
    parser.add_argument("--kwaliteit-pad", metavar="MAP",
                        help="Map voor --kwaliteit rook, testset of meting")
    parser.add_argument("--contracten", choices=("lijst", "responstijd"), metavar="WAT",
                        help="Afspraken, regels en contracten (500-boek 441-460): de lijst, of toetsen "
                             "of de reactie binnen de afgesproken tijd viel")
    parser.add_argument("--contracten-uren", type=float, default=4.0, metavar="UREN",
                        help="Afgesproken reactietijd in uren voor --contracten responstijd")
    parser.add_argument("--bewijsstukken", choices=("lijst", "inventaris", "schijflabel"), metavar="WAT",
                        help="Rapporten en bewijsstukken (500-boek 181-200): de lijst, een "
                             "inventarislijst van een map, of een schijflabel")
    parser.add_argument("--bewijsstukken-pad", metavar="MAP",
                        help="Map voor --bewijsstukken inventaris")
    parser.add_argument("--bewijsstukken-zoek", metavar="TEKST", default="",
                        help="Tekst voor --bewijsstukken schijflabel")
    parser.add_argument("--continuiteit", choices=("lijst", "backup", "overbrugtijd"), metavar="WAT",
                        help="Bedrijfscontinuiteit en toekomst (groep X en Z): de lijst, een back-up van "
                             "de instellingen, of de overbrugtijd van een noodstroomvoorziening")
    parser.add_argument("--continuiteit-pad", metavar="MAP",
                        help="Map voor --continuiteit backup")
    parser.add_argument("--continuiteit-watt", type=float, default=450.0, metavar="WATT",
                        help="Gemeten verbruik voor --continuiteit overbrugtijd")
    parser.add_argument("--continuiteit-accu", type=float, default=900.0, metavar="WATTUUR",
                        help="Accucapaciteit voor --continuiteit overbrugtijd")
    parser.add_argument("--archief", choices=("lijst", "ruimte", "bewaarplicht"), metavar="WAT",
                        help="Archivering en bewaring (500-boek 422-440): de lijst, de ruimte van het "
                             "archief, of de wettelijke bewaartermijn van een soort materiaal")
    parser.add_argument("--archief-gebruikt", type=int, default=0, metavar="BYTES",
                        help="Gebruikte ruimte voor --archief ruimte")
    parser.add_argument("--archief-capaciteit", type=int, default=0, metavar="BYTES",
                        help="Totale ruimte voor --archief ruimte")
    parser.add_argument("--archief-soort", metavar="SOORT", default="beeldmateriaal",
                        help="Soort materiaal voor --archief bewaarplicht")
    parser.add_argument("--archief-vanaf", metavar="DATUM", default="",
                        help="Datum waarop de bewaartermijn inging voor --archief bewaarplicht")
    parser.add_argument("--herstel", choices=("lijst", "tussenstand"), metavar="WAT",
                        help="Foutscenario's en herstel (500-boek 322-340): de lijst of de "
                             "tussenstand van een ingest met het herstelplan")
    parser.add_argument("--herstel-pad", metavar="BESTAND",
                        help="Voortgangsjournaal van de ingest voor --herstel tussenstand")
    parser.add_argument("--bediening", choices=("lijst", "thema", "fout"), metavar="WAT",
                        help="Gebruiksgemak en bediening (500-boek 341-360): de lijst, de thema's "
                             "met hun contrast, of een foutmelding in gewone taal")
    parser.add_argument("--bediening-tekst", metavar="TEKST",
                        help="De foutmelding voor --bediening fout")
    parser.add_argument("--commercie", choices=("lijst", "licenties", "korting"), metavar="WAT",
                        help="Commercieel en financieel (500-boek 364-380): de lijst, de drie "
                             "licentievormen naast elkaar, of de staffelkorting bij een bedrag")
    parser.add_argument("--commercie-bedrag", type=float, default=0.0, metavar="BEDRAG",
                        help="Bedrag voor --commercie korting")
    parser.add_argument("--opleiding", choices=("lijst", "spiekbriefje", "foutcode", "releasenotes"),
                        metavar="WAT",
                        help="Opleiding en documentatie (500-boek 381-400): de lijst, het "
                             "spiekbriefje uit de echte opties, een foutcode of de release notes")
    parser.add_argument("--opleiding-zoek", metavar="CODE", default="",
                        help="Foutcode voor --opleiding foutcode")
    parser.add_argument("--onderhoud", choices=("lijst", "schijf", "test", "keuring"),
                        metavar="WAT",
                        help="Onderhoud en levensduur (500-boek 301-320): de lijst, de stand "
                             "van een schijf, een echte schijftest, of de jaarlijkse keuring")
    parser.add_argument("--onderhoud-pad", metavar="PAD",
                        help="Schijfletter of map voor --onderhoud schijf/test")
    parser.add_argument("--hardware", action="store_true",
                        help="De hardware-uitbreidingen (500-boek 281-300) met aansluiting, "
                             "aandachtspunt en bron")
    parser.add_argument("--hardware-controle", action="store_true",
                        help="Kijk wat er op deze machine werkelijk hangt (beeldschermen, "
                             "invoer, schijven, accu, temperatuur, ventilatoren)")
    parser.add_argument("--venster", choices=("lijst", "nu", "feestdagen", "week", "maand"),
                        metavar="WAT",
                        help="Tijdvensters en planning: de vensters, de stand van nu, de "
                             "feestdagen van dit jaar, of de week/maand uit --planning")
    parser.add_argument("--kosten", action="store_true",
                        help="Reken een prijsindicatie uit voor een draaidag")
    parser.add_argument("--prijslijst", action="store_true", help="Toon de prijslijst en de pakketten")
    parser.add_argument("--tb", type=float, default=0.0, metavar="TERABYTES",
                        help="Hoeveelheid materiaal in TB voor de prijsindicatie")
    parser.add_argument("--uren", type=float, default=0.0, help="Uren op locatie voor de prijsindicatie")
    parser.add_argument("--pakket", choices=("klein", "groot"), help="Reken een vast pakket in plaats van losse posten")
    parser.add_argument("--korting", type=float, default=0.0, metavar="PROCENT",
                        help="Korting in procenten op de prijsindicatie")
    parser.add_argument("--voorrijkosten", action="store_true", help="Voorrijkosten meetellen")
    parser.add_argument("--tarieven", metavar="BESTAND", help="Eigen tarievenbestand in plaats van de standaardtarieven")
    parser.add_argument("--kosten-csv", metavar="BESTAND", help="Schrijf de prijsindicatie als CSV voor de boekhouding")
    parser.add_argument("--klantportaal", metavar="KOPIE",
                        help="Maak een zelfstandige pagina voor de klant van een gecontroleerde kopie")
    parser.add_argument("--klant", default="", help="Naam van de klant op het klantportaal en het afleverbewijs")
    parser.add_argument("--portaal-uit", metavar="BESTAND", help="Waar de klantpagina moet komen")
    parser.add_argument("--rapport", choices=("maand", "jaar", "klant", "productie", "kaart", "alles"),
                        help="Maak een rapport uit de manifesteren onder de opgegeven mappen")
    parser.add_argument("--rapport-map", action="append", default=[], metavar="MAP",
                        help="Map met gecontroleerde kopieën om te tellen (mag vaker)")
    parser.add_argument("--rapport-waarde", default="", metavar="WAARDE",
                        help="Beperk het rapport tot deze maand (jjjj-mm), dit jaar, deze klant, productie of kaart")
    parser.add_argument("--maand", help="Maand voor het maandrapport (jjjj-mm)")
    parser.add_argument("--jaar", help="Jaar voor het jaarrapport (jjjj)")
    parser.add_argument("--rapport-uit", metavar="BESTAND", help="Schrijf het rapport naar dit bestand")
    parser.add_argument("--klantoverzicht", action="store_true",
                        help="Per klant wat er is geleverd, wat het kost en wat er nog bij moet")
    parser.add_argument("--facturatie-csv", metavar="BESTAND",
                        help="Zet de facturatieregels klaar als CSV voor de administratie")
    parser.add_argument("--boekhouding", metavar="BESTAND",
                        help="Schrijf één regel per factuurpost, klaar om in te lezen in de boekhouding")
    parser.add_argument("--betaaltermijn", type=int, default=None, metavar="DAGEN",
                        help="Betaaltermijn in dagen voor het klantoverzicht (anders uit tarieven.json)")
    parser.add_argument("--uploadbewijs", metavar="WACHTRIJ",
                        help="Bevestig per afgeronde upload waar de cloudkopie staat en of die nog klopt")
    parser.add_argument("--verzendrapport", metavar="WACHTRIJ",
                        help="Wat is waarheen gegaan: elke upload met doel, omvang, status en controlesom")
    parser.add_argument("--job", default="", metavar="ID", help="Beperk het uploadbewijs tot één uploadtaak")
    parser.add_argument("--onedrive-map", metavar="MAP",
                        help="De OneDrive-map, om het doelpad van oudere taken opnieuw te berekenen")
    parser.add_argument("--padsjabloon", default="{productie}/{kaart}",
                        help="Padsjabloon voor de cloudmap (standaard {productie}/{kaart})")
    parser.add_argument("--taal", choices=("nl", "en", "beide"), default="nl",
                        help="Taal van rapporten en documenten: nl, en of beide naast elkaar")
    parser.add_argument("--koers", type=float, default=None, metavar="DOLLAR",
                        help="Dollarkoers voor het omrekenen van bedragen (anders uit tarieven.json)")

    parser.add_argument("--controlesom", metavar="BESTAND",
                        help="Reken de controlesom van een bestand uit (eigen BLAKE3 en XXH3, "
                             "zonder pakketten)")
    parser.add_argument("--controlesom-soort", choices=("blake3", "xxh3"), default="blake3",
                        help="Welke controlesom als hoofdwaarde geldt (standaard blake3)")
    parser.add_argument("--mxf-ul", metavar="BESTAND",
                        help="Lees de codec uit de kop van een .mxf-bestand, met OP1a of OP-Atom")
    parser.add_argument("--verzend", metavar="BESTAND",
                        help="Verzend een bestand naar de eigen FTP- of SFTP-server, Vimeo of YouTube")
    parser.add_argument("--verzend-dienst", choices=("ftp", "sftp", "vimeo", "youtube"),
                        default="ftp", help="Naar welke dienst het bestand gaat")
    parser.add_argument("--verzend-adres", default="", metavar="HOST",
                        help="Host of adres van de dienst (bij Vimeo en YouTube alleen het eindpunt)")
    parser.add_argument("--verzend-gebruiker", default="", metavar="NAAM",
                        help="Gebruikersnaam voor FTP of SFTP")
    parser.add_argument("--verzend-doel", default="", metavar="MAP",
                        help="Doelmap op de FTP- of SFTP-server")
    parser.add_argument("--proefmelding", metavar="TEKST",
                        help="Stuur één melding naar een meldingsdienst (ntfy of webhook)")
    parser.add_argument("--melding-adres", default="", metavar="ADRES",
                        help="Adres voor de proefmelding")
    parser.add_argument("--lamp", metavar="KLEUR",
                        help="Stuur een kleur naar het statuslampje op de kast")
    parser.add_argument("--lamp-adres", default="", metavar="ADRES", help="Adres van het lampje")
    parser.add_argument("--lamp-poort", type=int, default=8080, metavar="POORT",
                        help="Poort van het lampje (standaard 8080)")
    parser.add_argument("--label", metavar="BESTAND",
                        help="Schrijf een schijflabel als printeropdracht naar dit bestand")
    parser.add_argument("--label-soort", choices=("zpl", "escpos"), default="zpl",
                        help="Printertaal van het label (standaard zpl)")
    parser.add_argument("--label-manifest", metavar="MANIFEST",
                        help="Haal de labelgegevens uit dit manifest in plaats van losse velden")
    parser.add_argument("--update-controle", metavar="ADRES",
                        help="Haal een updatemaniest op en vergelijk het met deze versie")
    parser.add_argument("--herstart-beleid", action="store_true",
                        help="Toon het herstartbeleid: de oplopende wachttijden en het maximum")
    parser.add_argument("--koffer",
                        choices=("status", "dienst", "publiceer", "lees", "meld", "meldpunt",
                                 "meldpunt-lees"), metavar="WAT",
                        help="De flightcase: 'status' schrijft de status van deze machine weg, "
                             "'dienst' start de statusdienst zodat een scherm in hetzelfde netwerk "
                             "meekijkt, 'publiceer' zet de status op een netwerkshare of cloudmap, "
                             "'lees' haalt de status van een andere koffer op, 'meld' stuurt de "
                             "status naar het meldpunt in de studio (--koffer-meld-adres), en "
                             "'meldpunt' start dat meldpunt zelf; 'meldpunt-lees' toont wat er bij "
                             "het meldpunt binnenkwam")
    parser.add_argument("--koffer-pad", help="Waar de status van deze machine staat")
    parser.add_argument("--koffer-machine", help="Naam van deze koffer (standaard de machinenaam)")
    parser.add_argument("--koffer-poort", type=int, default=8080,
                        help="Poort van de statusdienst (standaard 8080)")
    parser.add_argument("--koffer-doel", help="Map voor de gepubliceerde status (share of cloudmap)")
    parser.add_argument("--koffer-bron", help="Adres of bestand van een andere koffer (bij --koffer lees)")
    parser.add_argument("--koffer-schijf", nargs="*", default=[], metavar="PAD",
                        help="Bestemmingen om de vrije ruimte van te meten in de status")
    parser.add_argument("--koffer-meld-adres",
                        help="Website van het studio-dashboard waar deze koffer zijn stand naartoe "
                             "stuurt (bij --koffer meld); leeg betekent: wat er in de instellingen staat")
    parser.add_argument("--koffer-meld-sleutel",
                        help="Gedeelde sleutel van het meldpunt (leeg laten als het meldpunt openstaat)")
    parser.add_argument("--koffer-meldpunt-pad",
                        help="Map waarin het meldpunt de standen van alle koffers bewaart")
    parser.add_argument("--koffer-meldpunt-poort", type=int,
                        help="Poort van het meldpunt (standaard 8090)")
    args = parser.parse_args()

    if args.koffer:
        _koffer_opdracht(parser, args)
        return

    if args.controlesom:
        from inname.controlesommen import blake3_hexdigest, xxh3_64_hexdigest

        pad = Path(args.controlesom)
        if not pad.is_file():
            parser.exit(2, f"FOUT: {pad} is geen bestand\n")
        ruw = pad.read_bytes()
        blake, xxh = blake3_hexdigest(ruw), xxh3_64_hexdigest(ruw)
        print(json.dumps({
            "bestand": str(pad),
            "bytes": len(ruw),
            "blake3": blake,
            "xxh3_64": xxh,
            "gekozen": args.controlesom_soort,
            "waarde": blake if args.controlesom_soort == "blake3" else xxh,
            "eigen_code": True,
            "uitleg": "De eigen BLAKE3 en XXH3 uit de standaardbibliotheek; met het pakket "
                      "blake3 of xxhash op de machine komt daar hetzelfde uit.",
        }, ensure_ascii=False, indent=2))
        return
    if args.mxf_ul:
        from formaten.formaten_sony import bepaal_operationeel_patroon, lees_mxf_codec, xavc_uit_structuur

        pad = Path(args.mxf_ul)
        if not pad.is_file():
            parser.exit(2, f"FOUT: {pad} is geen bestand\n")
        uitkomst = {"bestand": str(pad)}
        try:
            uitkomst["codec"] = lees_mxf_codec(pad)
            uitkomst["patroon"] = bepaal_operationeel_patroon(pad)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        uitkomst["xavc"] = xavc_uit_structuur(pad.parent)
        print(json.dumps(uitkomst, ensure_ascii=False, indent=2))
        return
    if args.verzend:
        pad = Path(args.verzend)
        if not pad.is_file():
            parser.exit(2, f"FOUT: {pad} is geen bestand\n")
        if not args.verzend_adres:
            parser.error("--verzend heeft --verzend-adres nodig")
        try:
            if args.verzend_dienst in ("ftp", "sftp"):
                # Het wachtwoord komt uit de omgeving, nooit van de opdrachtregel: daar staat
                # het in de geschiedenis en in de proceslijst. (NB: `os` is binnen deze functie
                # al een lokale naam, dus niet `os.environ` — dat geeft een UnboundLocalError.)
                from os import environ as _omgeving

                wachtwoord = _omgeving.get("WERDENS_MEDIA_FTP_WACHTWOORD", "")
                if not wachtwoord:
                    parser.exit(2, "FOUT: zet WERDENS_MEDIA_FTP_WACHTWOORD in de omgeving; "
                                   "een wachtwoord op de opdrachtregel is onveilig.\n")
                if args.verzend_dienst == "ftp":
                    from doorgifte.overdracht_diensten import verzend_naar_ftp

                    uitslag = verzend_naar_ftp(args.verzend_adres, args.verzend_gebruiker,
                                               wachtwoord, args.verzend_doel,
                                               {pad.name: pad})
                else:
                    from doorgifte.overdracht_diensten import verzend_naar_sftp

                    uitslag = verzend_naar_sftp(args.verzend_adres, args.verzend_gebruiker,
                                                wachtwoord, args.verzend_doel,
                                                {pad.name: pad})
            elif args.verzend_dienst == "vimeo":
                from doorgifte.overdracht_diensten import upload_naar_vimeo

                uitslag = upload_naar_vimeo(pad, eindpunt=args.verzend_adres, naam=pad.stem)
            else:
                from doorgifte.overdracht_diensten import upload_naar_youtube

                uitslag = upload_naar_youtube(pad, eindpunt=args.verzend_adres, titel=pad.stem)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        print(json.dumps(uitslag, ensure_ascii=False, indent=2))
        return
    if args.proefmelding:
        from doorgifte.signalering import stuur_pushmelding

        if not args.melding_adres:
            parser.error("--proefmelding heeft --melding-adres nodig")
        try:
            uitslag = stuur_pushmelding(args.melding_adres, args.proefmelding)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        print(json.dumps(uitslag, ensure_ascii=False, indent=2))
        return
    if args.lamp:
        from doorgifte.signalering import stuur_lamp

        if not args.lamp_adres:
            parser.error("--lamp heeft --lamp-adres nodig")
        try:
            uitslag = stuur_lamp(args.lamp, adres=args.lamp_adres, poort=args.lamp_poort)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        # De opdracht zelf is een reeks bytes; die is niet als json weer te geven maar wel
        # als leesbare tekst.
        leesbaar = {sleutel: (waarde.decode("utf-8", "replace") if isinstance(waarde, bytes)
                              else waarde)
                    for sleutel, waarde in uitslag.items()}
        print(json.dumps(leesbaar, ensure_ascii=False, indent=2))
        return
    if args.label:
        from doorgifte.apparatuur import stuur_label

        gegevens = {
            "kaart_id": args.kaart or "",
            "productie": args.productie or "",
            "datum": time.strftime("%Y-%m-%d"),
            "controlesom": "",
            "aantal_bestanden": 0,
        }
        if args.label_manifest:
            manifest_pad = Path(args.label_manifest)
            if not manifest_pad.is_file():
                parser.exit(2, f"FOUT: {manifest_pad} is geen bestand\n")
            manifest = json.loads(manifest_pad.read_text(encoding="utf-8"))
            gegevens.update({
                "kaart_id": manifest.get("card") or manifest.get("kaart") or gegevens["kaart_id"],
                "productie": manifest.get("shoot_label") or manifest.get("shoot")
                              or gegevens["productie"],
                "datum": (manifest.get("created") or gegevens["datum"])[:10],
                "controlesom": (manifest.get("checksum_manifest") or "")[:16],
                "aantal_bestanden": len(manifest.get("files") or []),
            })
        if not gegevens["kaart_id"] or not gegevens["productie"]:
            parser.error("--label heeft --kaart en --productie nodig, of --label-manifest")
        try:
            uitslag = stuur_label(gegevens, Path(args.label), taal=args.label_soort)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        print(json.dumps({"label": uitslag, "gegevens": gegevens}, ensure_ascii=False, indent=2))
        return
    if args.update_controle:
        from doorgifte.apparatuur import controleer_update
        from applicatie.dashboard_ui import APP_VERSION

        try:
            uitslag = controleer_update(args.update_controle, APP_VERSION)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        print(json.dumps(uitslag, ensure_ascii=False, indent=2))
        return
    if args.herstart_beleid:
        from doorgifte.apparatuur import nieuw_beleid, wachttijd

        beleid = nieuw_beleid()
        print(json.dumps({"beleid": beleid, "eerste_wachttijd": wachttijd(beleid),
                          "uitleg": "De wachttijd verdubbelt per poging tot het maximum; "
                                    "met `bewaar_beleid` en `laad_beleid` gaat een herstart "
                                    "verder waar hij gebleven was."}, ensure_ascii=False, indent=2))
        return
    if args.controleer:
        if any((args.bron, args.doel, args.kaart, args.productie)):
            parser.error("--controleer gaat niet samen met ingest-opties.")
        try:
            print(json.dumps(verify_manifest(args.controleer), ensure_ascii=False, indent=2))
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        return
    if args.klantoverzicht or args.facturatie_csv or args.boekhouding:
        from klant.rapportage import boekhouding_csv, facturatie_csv, klantoverzicht, verzamel
        from klant.tarieven import laad_tarieven

        if not args.rapport_map:
            parser.error("--klantoverzicht heeft minstens één --rapport-map nodig")
        try:
            opleveringen = verzamel(args.rapport_map)
            tarieven = laad_tarieven(args.tarieven)
            if args.betaaltermijn is not None:
                tarieven["betaaltermijn_dagen"] = max(0, args.betaaltermijn)
            uitkomsten: dict[str, str] = {}
            if args.facturatie_csv:
                uitkomsten["facturatie_csv"] = str(facturatie_csv(
                    args.facturatie_csv, opleveringen, tarieven=tarieven, taal=args.taal))
            if args.boekhouding:
                uitkomsten["boekhouding"] = str(boekhouding_csv(
                    args.boekhouding, opleveringen, tarieven=tarieven, taal=args.taal))
            tekst = klantoverzicht(opleveringen, tarieven=tarieven, taal=args.taal,
                                   koers=args.koers)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        if args.rapport_uit:
            from klant.rapportage import schrijf_rapport

            uitkomsten["klantoverzicht"] = str(schrijf_rapport(args.rapport_uit, tekst))
            print(json.dumps(uitkomsten, ensure_ascii=False, indent=2))
        else:
            print(tekst)
            if uitkomsten:
                print(json.dumps(uitkomsten, ensure_ascii=False, indent=2))
        return
    if args.uploadbewijs or args.verzendrapport:
        from klant.rapportage import schrijf_rapport, uploadbewijs, verzendrapport

        try:
            if args.uploadbewijs:
                inhoud = uploadbewijs(args.uploadbewijs, job_id=args.job,
                                      onedrive_map=args.onedrive_map, sjabloon=args.padsjabloon,
                                      klant=args.klant, taal=args.taal)
            else:
                inhoud = verzendrapport(args.verzendrapport, onedrive_map=args.onedrive_map,
                                        sjabloon=args.padsjabloon, taal=args.taal)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        if args.rapport_uit:
            print(str(schrijf_rapport(args.rapport_uit, inhoud)))
        else:
            print(inhoud)
        return
    if args.platform or args.platform_matrix is not None or args.platform_controle:
        from naslag import platformen
        if args.platform_controle:
            uitslag = platformen.controleer()
            print(json.dumps(uitslag, ensure_ascii=False, indent=2))
            return 0 if all(c["uitkomst"] != "let op" for c in uitslag["controles"]) else 1
        if args.platform:
            try:
                regels = platformen.uitleg(args.platform)
            except KeyError as fout:
                print(f"FOUT: {fout}")
                return 2
            print("\n".join(regels))
            return 0
        regels = platformen.tabel(args.platform_matrix or "")
        print("\n".join(regels))
        return 0

    if args.postproductie_lijst or args.postproductie or args.postproductie_post:
        from naslag import postproductie
        if args.postproductie_lijst:
            print("\n".join(postproductie.tabel()))
            return 0
        if args.postproductie:
            try:
                print("\n".join(postproductie.uitleg(args.postproductie)))
            except KeyError as fout:
                print(f"FOUT: {fout}")
                return 2
            return 0
        if not args.post_doel:
            print("FOUT: geef met --post-doel de map op waar de overdracht moet komen.")
            return 2
        if not args.bron:
            print("FOUT: geef met --bron de gecontroleerde kopie op (de map met het manifest).")
            return 2
        try:
            uitslag = postproductie.maak_klaar(args.postproductie_post, args.bron, args.post_doel,
                                               script=args.script or None)
        except (KeyError, ValueError) as fout:
            print(f"FOUT: {fout}")
            return 2
        print(json.dumps(uitslag, ensure_ascii=False, indent=2))
        return 1 if uitslag["waarschuwingen"] else 0

    if args.netwerk_naam and not args.netwerk:
        from doorgifte import netwerk
        try:
            print("\n".join(netwerk.uitleg(args.netwerk_naam)))
        except KeyError as fout:
            print(f"FOUT: {fout}")
            return 2
        for regel in netwerk.adviezen(args.netwerk_naam):
            print(f"  ! {regel}")
        return 0

    if args.netwerk:
        from doorgifte import netwerk
        if args.netwerk == "lijst":
            try:
                print("\n".join(netwerk.tabel(args.netwerk_soort or "")))
            except KeyError as fout:
                print(f"FOUT: {fout}")
                return 2
            return 0
        if args.netwerk == "toets":
            print("\n".join(netwerk.toets_tekst(netwerk.toets_netwerk())))
            return 0
        if args.netwerk == "tijd":
            if not (args.netwerk_naam and args.netwerk_omvang):
                print("FOUT: geef met --netwerk-naam en --netwerk-omvang (in GB) wat je wilt "
                      "uitrekenen.")
                return 2
            try:
                uitslag = netwerk.verwachte_tijd(args.netwerk_naam,
                                                 args.netwerk_omvang * 10 ** 9, args.netwerk_link)
            except (KeyError, ValueError) as fout:
                print(f"FOUT: {fout}")
                return 2
            print(json.dumps(uitslag, ensure_ascii=False, indent=2))
            return 0
        if not args.netwerk_pad:
            print("FOUT: geef met --netwerk-pad de bestemming op die gemeten moet worden.")
            return 2
        try:
            uitslag = netwerk.controleer_pad(args.netwerk_pad, args.netwerk_naam)
        except KeyError as fout:
            print(f"FOUT: {fout}")
            return 2
        print(json.dumps(uitslag, ensure_ascii=False, indent=2))
        return 1 if uitslag["oordeel"] == "let op" else 0

    if args.melding_gebeurtenis and not args.melding:
        from applicatie import notifications
        try:
            print("\n".join(notifications.gebeurtenis_uitleg(args.melding_gebeurtenis)))
        except KeyError as fout:
            print(f"FOUT: {fout}")
            return 2
        return 0

    if args.melding:
        from applicatie import notifications
        if args.melding == "kanalen":
            print("\n".join(notifications.kanaal_tabel()))
            return 0
        if args.melding == "gebeurtenissen":
            print("\n".join(notifications.gebeurtenis_tabel()))
            return 0
        if args.melding == "uitleg":
            if not args.melding_kanaal:
                print("FOUT: geef met --melding-kanaal het kanaal op.")
                return 2
            try:
                print("\n".join(notifications.kanaal_uitleg(args.melding_kanaal)))
            except KeyError as fout:
                print(f"FOUT: {fout}")
                return 2
            return 0
        from applicatie.app_settings import SettingsStore

        melder = notifications.Melder(SettingsStore.load().as_dict())
        if not args.melding_kanaal and not melder.actief():
            print("FOUT: geef met --melding-kanaal een kanaal op (er is geen kanaal ingesteld).")
            return 2
        kanaal_naam = args.melding_kanaal or melder.methode
        uitslag = melder.stuur_kanaal(
            kanaal_naam, "Proefbericht",
            args.melding_tekst or "Dit is een proefbericht van Werdens Media Media Ingest.")
        print(json.dumps(uitslag, ensure_ascii=False, indent=2))
        return 0 if uitslag.get("verstuurd") else 1

    if args.cloud:
        import os

        from doorgifte.cloud import CloudError, S3Bestemming, controleer_map, dienst, tabel

        if args.cloud == "lijst":
            print("\n".join(tabel()))
            return 0
        if args.cloud == "controle":
            if not args.cloud_map:
                print("FOUT: geef met --cloud-map de map op die gecontroleerd moet worden.")
                return 2
            try:
                uitslag = controleer_map(args.cloud_map, dienst_naam=args.cloud_dienst or "")
            except CloudError as fout:
                print(f"FOUT: {fout}")
                return 2
            print(json.dumps(uitslag, ensure_ascii=False, indent=2))
            return 1 if uitslag["waarschuwingen"] else 0
        # azure-upload: Azure ondertekent met een eigen tekenreeks (Shared Key). De sleutel komt
        # uit de omgeving, net als bij S3; het account mag ook daar staan.
        if args.cloud == "azure-upload":
            from doorgifte.cloud import CloudError, azure_uit_omgeving

            if not args.cloud_container:
                print("FOUT: geef met --cloud-container de container op.")
                return 2
            try:
                bestemming = azure_uit_omgeving(args.cloud_container,
                                                account=args.cloud_sleutel_id or "",
                                                voorvoegsel=args.cloud_voorvoegsel)
                if args.cloud_eindpunt:
                    bestemming.eindpunt = args.cloud_eindpunt.rstrip("/")
                if args.cloud_test:
                    uitslag = bestemming.test_verbinding()
                else:
                    if not args.bron:
                        print("FOUT: geef met --bron het bestand op dat verstuurd moet worden.")
                        return 2
                    uitslag = bestemming.zet_bestand(args.bron, args.cloud_doel or "")
            except CloudError as fout:
                print(f"FOUT: {fout}")
                return 2
            print(json.dumps(uitslag, ensure_ascii=False, indent=2))
            return 0
        # s3-upload: het geheim komt uit de omgeving, niet uit de opdrachtregel (die staat in de
        # geschiedenis en in de proceslijst).
        geheim = os.environ.get("WERDENS_MEDIA_CLOUD_SLEUTEL", "")
        if not geheim:
            print("FOUT: zet de sleutel in de omgevingsvariabele WERDENS_MEDIA_CLOUD_SLEUTEL; "
                  "een geheim op de opdrachtregel is voor iedereen mee te lezen.")
            return 2
        if not (args.cloud_eindpunt and args.cloud_emmer and args.cloud_sleutel_id):
            print("FOUT: --cloud-eindpunt, --cloud-emmer en --cloud-sleutel-id zijn verplicht.")
            return 2
        try:
            bestemming = S3Bestemming(args.cloud_eindpunt, args.cloud_emmer, args.cloud_sleutel_id,
                                      geheim, regio=args.cloud_regio,
                                      voorvoegsel=args.cloud_voorvoegsel)
            if args.cloud_test:
                uitslag = bestemming.test_verbinding()
            else:
                if not args.bron:
                    print("FOUT: geef met --bron het bestand op dat verstuurd moet worden.")
                    return 2
                uitslag = bestemming.zet_bestand(args.bron, args.cloud_doel or "")
        except CloudError as fout:
            print(f"FOUT: {fout}")
            return 2
        print(json.dumps(uitslag, ensure_ascii=False, indent=2))
        return 0
    if args.naslag:
        from naslag.naslag import SOORTEN, NaslagError, alles

        try:
            soorten = SOORTEN if args.naslag == "alles" else (args.naslag,)
            for soort in soorten:
                print(f"== {soort} ==")
                for regel in __import__("naslag").tabel(soort):
                    print(regel)
                print()
        except NaslagError as fout:
            print(f"FOUT: {fout}")
            return 2
        return 0
    if args.formaten:
        from formaten.formaten import formaat_tabel, formaten_op_kaart

        try:
            gevonden = formaten_op_kaart(args.formaten)
        except Exception as exc:
            print(json.dumps({"fout": str(exc)}, ensure_ascii=False))
            return 2
        print("\n".join(formaat_tabel(gevonden)))
        print()
        for treffer in gevonden:
            if not treffer["formaat"]:
                continue
            print(f"{treffer['formaat']}")
            if treffer.get("bijzonderheid"):
                print(f"  {treffer['bijzonderheid']}")
            for regel in treffer["advies"]:
                print(f"  - {regel}")
            print(f"  Bron: {treffer['bron']}")
        return 0
    if args.verificatie:
        from inname.verificatie import (beschrijf, bestandsaantal_vergelijking, digest_van,
                                 gaten_in_nummering, volledige_mapvergelijking)

        wat = args.verificatie
        bron = args.verificatie_bron
        if wat == "lijst":
            print(beschrijf())
            return 0
        if not bron:
            parser.error("--verificatie heeft --verificatie-bron nodig")
        if wat == "digest":
            try:
                print(digest_van(bron, args.verificatie_algoritme))
            except (ValueError, RuntimeError, OSError) as fout:
                parser.exit(2, f"FOUT: {fout}\n")
            return 0
        if wat == "nummering":
            from pathlib import Path as _Pad

            namen = sorted(p.name for p in _Pad(bron).rglob("*") if p.is_file())
            uit = gaten_in_nummering(namen)
            print(json.dumps(uit, ensure_ascii=False, indent=2))
            return 0 if uit["compleet"] else 1
        if not args.verificatie_doel:
            parser.error("--verificatie vergelijk heeft --verificatie-doel nodig")
        uit = volledige_mapvergelijking(bron, args.verificatie_doel,
                                        algoritme=args.verificatie_algoritme)
        uit["aantal"] = bestandsaantal_vergelijking(bron, args.verificatie_doel)
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0 if uit["gelijk"] else 1
    if args.onderhoud:
        from werkspoor.onderhoud import (beschrijf as onderhoud_beschrijf, jaarlijkse_keuring,
                               schijftest, schijfstand, temperatuur, urenteller,
                               vervangingsadvies)

        wat = args.onderhoud
        if wat == "lijst":
            print(onderhoud_beschrijf())
            return 0
        if wat == "keuring":
            uit = jaarlijkse_keuring()
            print(json.dumps(uit, ensure_ascii=False, indent=2))
            return 0 if uit["klaar"] else 1
        if not args.onderhoud_pad:
            parser.error(f"--onderhoud {wat} heeft --onderhoud-pad nodig")
        if wat == "test":
            try:
                print(json.dumps(schijftest(args.onderhoud_pad), ensure_ascii=False, indent=2))
            except (NotADirectoryError, OSError) as fout:
                parser.exit(2, f"FOUT: {fout}\n")
            return 0
        stand = schijfstand(args.onderhoud_pad)
        advies, reden = vervangingsadvies(stand)
        print(json.dumps({"stand": stand, "uren": urenteller(stand),
                          "temperatuur": temperatuur(stand),
                          "advies": advies, "reden": reden}, ensure_ascii=False, indent=2))
        return 0
    if args.vijftig:
        from werkspoor.vijftig_ingest import beschrijf as vijftig_beschrijf
        from werkspoor.vijftig_ingest import controlesom_keuze, minimale_bestandsgrootte, veilig_ontkoppelen

        if args.vijftig == "lijst":
            print(vijftig_beschrijf())
            return 0
        try:
            if args.vijftig == "controlesom":
                uit = controlesom_keuze(args.vijftig_bytes, algoritme=args.vijftig_algoritme)
            elif args.vijftig == "minimaal":
                if not args.vijftig_pad:
                    parser.error("--vijftig minimaal heeft --vijftig-pad nodig")
                uit = minimale_bestandsgrootte(args.vijftig_pad)
            else:
                if not args.vijftig_pad:
                    parser.error("--vijftig ontkoppel heeft --vijftig-pad nodig")
                uit = veilig_ontkoppelen(args.vijftig_pad)
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.doelen:
        from werkspoor.vijftig_netwerk import beschrijf as doelen_beschrijf
        from werkspoor.vijftig_netwerk import clouddoel, extra_clouddoelen, netwerkshare_bestemming

        if args.doelen == "lijst":
            uit = extra_clouddoelen()
            print(json.dumps({"aantal": len(uit),
                              "doelen": [{"naam": d.get("naam"), "transport": d.get("transport")}
                                         for d in uit]}, ensure_ascii=False, indent=2))
            return 0
        if args.doelen == "zoek":
            if not args.doelen_zoek:
                parser.error("--doelen zoek heeft --doelen-zoek nodig")
            uit = clouddoel(args.doelen_zoek)
        else:
            if not args.doelen_pad:
                parser.error("--doelen share heeft --doelen-pad nodig")
            uit = netwerkshare_bestemming(args.doelen_pad)
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.rechten:
        from werkspoor.vijftig_rechten import beschrijf as rechten_beschrijf
        from werkspoor.vijftig_rechten import maak_gastaccount

        if args.rechten == "lijst":
            print(rechten_beschrijf())
            return 0
        if not args.rechten_klant:
            parser.error("--rechten gast heeft --rechten-klant nodig")
        print(json.dumps(maak_gastaccount(args.rechten_klant), ensure_ascii=False, indent=2,
                             default=list))
        return 0
    if args.setwerk:
        from werkspoor.vijftig_media import beschrijf as setwerk_beschrijf
        from werkspoor.vijftig_media import instellingen_inlezen, tijdcode

        if args.setwerk == "lijst":
            print(setwerk_beschrijf())
            return 0
        if args.setwerk == "tijdcode":
            print(json.dumps({"seconden": args.setwerk_seconden,
                              "tijdcode": tijdcode(args.setwerk_seconden)},
                             ensure_ascii=False, indent=2))
            return 0
        if not args.setwerk_pad:
            parser.error("--setwerk instellingen heeft --setwerk-pad nodig")
        try:
            uit = instellingen_inlezen(args.setwerk_pad)
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.samenwerking:
        from klant.klant_samenwerking import beschrijf as klant_beschrijf
        from klant.klant_samenwerking import klantgeschiedenis

        if args.samenwerking == "lijst":
            print(klant_beschrijf())
            return 0
        if not args.samenwerking_pad:
            parser.error("--samenwerking geschiedenis heeft --samenwerking-pad nodig")
        try:
            leveringen = json.loads(Path(args.samenwerking_pad).read_text(encoding="utf-8"))
            uit = klantgeschiedenis(leveringen)
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.kiosk:
        from werkspoor.kiosk_behuizing import beschrijf as kiosk_beschrijf
        from werkspoor.kiosk_behuizing import statuslampje

        if args.kiosk == "lijst":
            print(kiosk_beschrijf())
            return 0
        if not args.kiosk_status:
            parser.error("--kiosk lamp heeft --kiosk-status nodig")
        toestanden = [s.strip() for s in args.kiosk_status.split(",") if s.strip()]
        try:
            uit = statuslampje(toestanden)
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.beheer:
        from naslag.beheer_support import beschrijf as beheer_beschrijf
        from naslag.beheer_support import hulp_zoeken, verklaar_fout

        if args.beheer == "lijst":
            print(beheer_beschrijf())
            return 0
        if args.beheer == "fout":
            if not args.beheer_code:
                parser.error("--beheer fout heeft --beheer-code nodig")
            uit = verklaar_fout(args.beheer_code)
        else:
            if not args.beheer_zoek:
                parser.error("--beheer hulp heeft --beheer-zoek nodig")
            uit = hulp_zoeken(args.beheer_zoek)
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.koppeling:
        from werkspoor.koppelingen_software import beschrijf as koppeling_beschrijf
        from werkspoor.koppelingen_software import frames_naar_tijdcode

        if args.koppeling == "lijst":
            print(koppeling_beschrijf())
            return 0
        print(json.dumps({"frames": args.koppeling_frames,
                          "tijdcode": frames_naar_tijdcode(args.koppeling_frames)},
                         ensure_ascii=False, indent=2))
        return 0
    if args.bedrijf:
        from klant.bedrijfsvoering import beschrijf as bedrijf_beschrijf
        from klant.bedrijfsvoering import pakketten, prijslijst_per_dienst

        if args.bedrijf == "lijst":
            print(bedrijf_beschrijf())
            return 0
        uit = pakketten() if args.bedrijf == "pakketten" else prijslijst_per_dienst()
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.sleutels:
        from applicatie.accounts_sleutels import beschrijf as sleutels_beschrijf
        from applicatie.accounts_sleutels import genereer_noodtoegang, licentie_voor_machine

        if args.sleutels == "lijst":
            print(sleutels_beschrijf())
            return 0
        if args.sleutels == "licentie":
            if not args.sleutels_machine:
                parser.error("--sleutels licentie heeft --sleutels-machine nodig")
            print(json.dumps({"licentie": licentie_voor_machine(args.sleutels_machine)},
                             ensure_ascii=False, indent=2))
            return 0
        if not args.sleutels_gebruiker:
            parser.error("--sleutels noodtoegang heeft --sleutels-gebruiker nodig")
        try:
            uit = genereer_noodtoegang(args.sleutels_gebruiker)
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.naleving:
        from naslag.controle_naleving import beschrijf as naleving_beschrijf
        from naslag.controle_naleving import verzegel_productie

        if args.naleving == "lijst":
            print(naleving_beschrijf())
            return 0
        if not args.naleving_productie:
            parser.error("--naleving verzegel heeft --naleving-productie nodig")
        try:
            uit = verzegel_productie({"naam": args.naleving_productie})
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.opleverrapport:
        from klant.opleverrapport import beschrijf as oplever_beschrijf
        from klant.opleverrapport import samenvatting_een_pagina

        if args.opleverrapport == "lijst":
            print(oplever_beschrijf())
            return 0
        if not args.opleverrapport_pad:
            parser.error("--opleverrapport samenvatting heeft --opleverrapport-pad nodig")
        try:
            uit = samenvatting_een_pagina({"klant": args.opleverrapport_klant},
                                          args.opleverrapport_pad)
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps({"geschreven": str(uit)}, ensure_ascii=False, indent=2))
        return 0
    if args.media:
        from inname.media_preview import beschrijf as media_beschrijf
        from inname.media_preview import inventarisatie

        if args.media == "lijst":
            print(media_beschrijf())
            return 0
        if not args.media_pad:
            parser.error("--media inventaris heeft --media-pad nodig")
        try:
            uit = inventarisatie(args.media_pad)
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.werkproces:
        from werkspoor.werkproces_planning import beschrijf as werkproces_beschrijf
        from werkspoor.werkproces_planning import draaidagplanning

        if args.werkproces == "lijst":
            print(werkproces_beschrijf())
            return 0
        if not args.werkproces_bron:
            parser.error("--werkproces planning heeft --werkproces-bron nodig")
        try:
            uit = draaidagplanning(args.werkproces_bron, args.werkproces_datum or None)
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.kaarten:
        from inname.cameras_kaarten import beschrijf as kaarten_beschrijf
        from inname.cameras_kaarten import kaarttype_uit_map

        if args.kaarten == "lijst":
            print(kaarten_beschrijf())
            return 0
        if not args.kaarten_pad:
            parser.error("--kaarten type heeft --kaarten-pad nodig")
        try:
            uit = kaarttype_uit_map(args.kaarten_pad)
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.prestaties:
        from inname.ingest_prestaties import beschrijf as prestaties_beschrijf
        from inname.ingest_prestaties import procesprioriteit

        if args.prestaties == "lijst":
            print(prestaties_beschrijf())
            return 0
        try:
            uit = procesprioriteit(args.prestaties_niveau, toepassen=False)
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.opslag:
        from opslag.opslag_archief import beschrijf as opslag_beschrijf
        from opslag.opslag_archief import kies_archieflaag

        if args.opslag == "lijst":
            print(opslag_beschrijf())
            return 0
        uit = kies_archieflaag(args.opslag_dagen)
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.verbindingen:
        from doorgifte.netwerk_verbindingen import beschrijf as verbindingen_beschrijf
        from doorgifte.netwerk_verbindingen import doorvoer_meten, wol_pakket

        if args.verbindingen == "lijst":
            print(verbindingen_beschrijf())
            return 0
        if args.verbindingen == "doorvoer":
            if not args.verbindingen_pad:
                parser.error("--verbindingen doorvoer heeft --verbindingen-pad nodig")
            try:
                uit = doorvoer_meten(args.verbindingen_pad)
            except Exception as fout:
                parser.exit(2, f"FOUT: {fout}\n")
        else:
            if not args.verbindingen_mac:
                parser.error("--verbindingen wol heeft --verbindingen-mac nodig")
            try:
                uit = wol_pakket(args.verbindingen_mac)
            except Exception as fout:
                parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.cloudsync:
        from doorgifte.cloud_synchronisatie import beschrijf as cloudsync_beschrijf
        from doorgifte.cloud_synchronisatie import deelbare_link

        if args.cloudsync == "lijst":
            print(cloudsync_beschrijf())
            return 0
        if not args.cloudsync_productie:
            parser.error("--cloudsync link heeft --cloudsync-productie nodig")
        print(json.dumps(deelbare_link(args.cloudsync_productie), ensure_ascii=False, indent=2))
        return 0
    if args.kwaliteit:
        from opslag.kwaliteit import beschrijf as kwaliteit_beschrijf
        from opslag.kwaliteit import maak_testset, rooktest, snelheidsmeting

        if args.kwaliteit == "lijst":
            print(kwaliteit_beschrijf())
            return 0
        if not args.kwaliteit_pad:
            parser.error("--kwaliteit rook, testset en meting hebben --kwaliteit-pad nodig")
        try:
            if args.kwaliteit == "rook":
                uit = rooktest(args.kwaliteit_pad)
            elif args.kwaliteit == "testset":
                uit = maak_testset(args.kwaliteit_pad)
            else:
                uit = snelheidsmeting(args.kwaliteit_pad)
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.contracten:
        from klant.contracten import beschrijf as contracten_beschrijf
        from klant.contracten import responstijden
        from datetime import datetime

        if args.contracten == "lijst":
            print(contracten_beschrijf())
            return 0
        uit = responstijden(args.contracten_uren, datetime.now())
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.bewijsstukken:
        from klant.bewijsstukken import beschrijf as bewijs_beschrijf
        from klant.bewijsstukken import inventarislijst, schijflabel

        if args.bewijsstukken == "lijst":
            print(bewijs_beschrijf())
            return 0
        if args.bewijsstukken == "inventaris":
            if not args.bewijsstukken_pad:
                parser.error("--bewijsstukken inventaris heeft --bewijsstukken-pad nodig")
            uit = inventarislijst(args.bewijsstukken_pad)
        else:
            if not args.bewijsstukken_zoek:
                parser.error("--bewijsstukken schijflabel heeft --bewijsstukken-zoek nodig")
            print(schijflabel(args.bewijsstukken_zoek))
            return 0
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.continuiteit:
        from opslag.continuiteit import beschrijf as continu_beschrijf
        from opslag.continuiteit import backup_instellingen, overbrugtijd

        if args.continuiteit == "lijst":
            print(continu_beschrijf())
            return 0
        if args.continuiteit == "backup":
            if not args.continuiteit_pad:
                parser.error("--continuiteit backup heeft --continuiteit-pad nodig")
            from applicatie.app_settings import laad_instellingen
            try:
                uit = backup_instellingen(laad_instellingen(), args.continuiteit_pad)
            except Exception as fout:
                parser.exit(2, f"FOUT: {fout}\n")
        else:
            uit = overbrugtijd(args.continuiteit_watt, args.continuiteit_accu)
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.archief:
        from opslag.archief import beschrijf as archief_beschrijf
        from opslag.archief import archiefruimte, juridische_bewaarplicht

        if args.archief == "lijst":
            print(archief_beschrijf())
            return 0
        if args.archief == "ruimte":
            if not args.archief_capaciteit:
                parser.error("--archief ruimte heeft --archief-capaciteit nodig")
            uit = archiefruimte(args.archief_gebruikt, args.archief_capaciteit)
        else:
            if not args.archief_vanaf:
                parser.error("--archief bewaarplicht heeft --archief-vanaf nodig")
            try:
                uit = juridische_bewaarplicht(args.archief_soort, vanaf=args.archief_vanaf)
            except Exception as fout:
                parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.herstel:
        from opslag.herstel import beschrijf as herstel_beschrijf
        from opslag.herstel import herstelplan_stroomuitval, lees_tussenstand

        if args.herstel == "lijst":
            print(herstel_beschrijf())
            return 0
        if not args.herstel_pad:
            parser.error("--herstel tussenstand heeft --herstel-pad nodig")
        try:
            uit = {"tussenstand": lees_tussenstand(args.herstel_pad),
                   "plan": herstelplan_stroomuitval(args.herstel_pad)}
        except Exception as fout:
            parser.exit(2, f"FOUT: {fout}\n")
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.bediening:
        from werkspoor.bediening import beschrijf as bediening_beschrijf
        from werkspoor.bediening import donkere_modus, gewone_taal, lichte_modus, thema_controleren

        if args.bediening == "lijst":
            print(bediening_beschrijf())
            return 0
        if args.bediening == "thema":
            uit = {"donker": thema_controleren(donkere_modus()),
                   "licht": thema_controleren(lichte_modus())}
        else:
            if not args.bediening_tekst:
                parser.error("--bediening fout heeft --bediening-tekst nodig")
            uit = gewone_taal(args.bediening_tekst)
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.commercie:
        from klant.commercie import beschrijf as commercie_beschrijf
        from klant.commercie import licentievergelijking, volume_korting

        if args.commercie == "lijst":
            print(commercie_beschrijf())
            return 0
        if args.commercie == "licenties":
            uit = licentievergelijking(49.0, 490.0, 1490.0, jaren=4, onderhoud_per_jaar=245.0)
        else:
            uit = volume_korting(args.commercie_bedrag)
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.opleiding:
        from naslag.opleiding import beschrijf as opleiding_beschrijf
        from naslag.opleiding import foutcode, releasenotes, spiekbriefje

        if args.opleiding == "lijst":
            print(opleiding_beschrijf())
            return 0
        if args.opleiding == "spiekbriefje":
            uit = spiekbriefje()
        elif args.opleiding == "foutcode":
            if not args.opleiding_zoek:
                parser.error("--opleiding foutcode heeft --opleiding-zoek nodig")
            uit = foutcode(args.opleiding_zoek)
        else:
            uit = releasenotes()
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.hardware or args.hardware_controle:
        from werkspoor.hardware import aanbeveling, beschrijf, controleer, tabel

        if args.hardware:
            print(beschrijf())
            return 0
        uitslag = controleer()
        print(json.dumps({"gevonden": uitslag, "advies": aanbeveling(uitslag)},
                         ensure_ascii=False, indent=2))
        return 0
    if args.venster:
        from datetime import datetime as _nu

        from klant.planning import lees_planning
        from applicatie.vensters import (STANDAARD_VENSTERS, beschrijf, feestdagen, is_zomertijd,
                              maandplanning, weekplanning)

        wat = args.venster
        if wat == "lijst":
            print(beschrijf())
            return 0
        if wat == "nu":
            nu = _nu.now()
            uit = {naam: {"open": venster.bevat(nu), "venster": venster.beschrijf()}
                   for naam, venster in STANDAARD_VENSTERS.items()}
            uit["zomertijd"] = is_zomertijd(nu)
            print(json.dumps(uit, ensure_ascii=False, indent=2))
            return 0
        if wat == "feestdagen":
            print(json.dumps(feestdagen(_nu.now().year), ensure_ascii=False, indent=2))
            return 0
        if not args.planning:
            parser.error(f"--venster {wat} heeft --planning BESTAND nodig")
        try:
            plan = lees_planning(args.planning)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        if wat == "week":
            uit = weekplanning(plan, vanaf=args.datum)
        else:
            anker = _nu.fromisoformat(args.datum) if args.datum else _nu.now()
            uit = maandplanning(plan, jaar=anker.year, maand=anker.month)
        print(json.dumps(uit, ensure_ascii=False, indent=2))
        return 0
    if args.herkenning:
        from inname.cameraherkenning import herken

        try:
            print(json.dumps(herken(args.herkenning), ensure_ascii=False, indent=2))
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        return
    if args.rapport:
        from klant.rapportage import maak_rapport, schrijf_rapport, totalen, verzamel

        if not args.rapport_map:
            parser.error("--rapport heeft minstens één --rapport-map nodig")
        try:
            opleveringen = verzamel(args.rapport_map)
            waarde = args.rapport_waarde or {"maand": args.maand, "jaar": args.jaar,
                                             "klant": args.klant, "productie": args.productie,
                                             "kaart": args.kaart}.get(args.rapport, "") or ""
            inhoud = maak_rapport(opleveringen, args.rapport, waarde=waarde, taal=args.taal,
                                  bron=", ".join(str(m) for m in args.rapport_map))
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        if args.rapport_uit:
            pad = schrijf_rapport(args.rapport_uit, inhoud)
            print(json.dumps({"rapport": str(pad), "soort": args.rapport, "waarde": waarde,
                              "totalen": totalen(opleveringen)}, ensure_ascii=False, indent=2))
        else:
            print(inhoud)
        return
    if args.klantportaal:
        from klant.klantportaal import schrijf_portaal

        try:
            controle = verify_manifest(Path(args.klantportaal).expanduser() / MANIFEST_NAME)
        except Exception:
            controle = None
        bestemming = args.portaal_uit or str(Path(args.klantportaal).expanduser() / "klantportaal.html")
        try:
            pad = schrijf_portaal(args.klantportaal, bestemming, klant=args.klant,
                                  productie=args.productie or "", controle=controle)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        print(json.dumps({"klantportaal": str(pad), "controle": (controle or {}).get("status")},
                         ensure_ascii=False, indent=2))
        return
    if args.prijslijst:
        from klant.tarieven import laad_tarieven, prijslijst_regels

        for regel in prijslijst_regels(laad_tarieven(args.tarieven), koers=args.koers, taal=args.taal):
            print(regel)
        return
    if args.kosten:
        from klant.tarieven import bereken_kosten, kosten_csv, laad_tarieven

        try:
            uitslag = bereken_kosten(terabytes=args.tb, uren=args.uren, voorrijkosten=args.voorrijkosten,
                                     pakket=args.pakket, tarieven=laad_tarieven(args.tarieven),
                                     korting_percentage=args.korting, koers=args.koers)
            if args.kosten_csv:
                kosten_csv(uitslag, args.kosten_csv)
                uitslag["csv"] = str(args.kosten_csv)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        print(json.dumps(uitslag, ensure_ascii=False, indent=2))
        return
    if args.verificatieplanning:
        if args.bron or args.doel:
            parser.error("--verificatieplanning gaat niet samen met een ingest.")
        try:
            print(json.dumps(verificatie_planning(args.verificatieplanning, dagen=args.dagen),
                             ensure_ascii=False, indent=2))
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        return
    if not args.bron and not args.schijfcontrole and args.samenvatting is None and not args.planning:
        parser.error("--bron is vereist.")
    planning = None
    if args.planning:
        from klant.planning import lees_planning, samenvatting

        try:
            planning = lees_planning(args.planning)
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        if not args.bron:
            print(json.dumps({**planning, "dag": samenvatting(planning, args.datum)},
                             ensure_ascii=False, indent=2))
            return
    if args.samenvatting is not None:
        if args.bron or args.doel:
            parser.error("--samenvatting gaat niet samen met een ingest.")
        from applicatie.history import week_samenvatting

        try:
            print(json.dumps(week_samenvatting(args.geschiedenis, dagen=args.samenvatting),
                             ensure_ascii=False, indent=2))
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        return
    if args.schijfcontrole:
        if not args.doel:
            parser.error("--schijfcontrole heeft --doel nodig (de bestemmingsmappen).")
        try:
            print(json.dumps(schijf_controle_opdracht(args.doel), ensure_ascii=False, indent=2))
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        return
    if args.ruimte:
        try:
            print(json.dumps(ruimte_prognose_opdracht(
                args.bron, args.doel or [], skip_system_files=not args.alles_meenemen,
                skip_patterns=args.filter), ensure_ascii=False, indent=2))
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        return
    missing = [name for name, value in (("--bron", args.bron), ("--doel", args.doel)) if not value]
    if planning and not (args.kaart and args.productie):
        from klant.planning import voorstel_voor_ingest

        voorstel = voorstel_voor_ingest(planning, datum=args.datum, productie=args.productie or "",
                                        kaart=args.kaart or "")
        if voorstel["gevonden"]:
            args.kaart = args.kaart or voorstel["kaart"]
            args.productie = args.productie or voorstel["productie"]
            print(f"# {voorstel['melding']}")
    missing += [name for name, value in (("--kaart", args.kaart), ("--productie", args.productie))
                if not value]
    if missing:
        parser.error("de volgende argumenten zijn vereist: " + ", ".join(missing))
    try:
        resultaat = ingest_card(
            args.bron, args.doel, args.kaart, args.productie,
            skip_system_files=not args.alles_meenemen, skip_patterns=args.filter,
            file_delay_seconds=args.vertraging, max_megabytes_per_second=args.plafond,
            streams=args.stromen, buffer_bytes=args.buffer or None, order=args.volgorde,
            health_check=not args.geen_schijfcontrole, direct_write=args.direct_schrijven,
            resume=not args.geen_vervolg, client=args.opdrachtgever,
            branch=args.branche, medium=args.kaartsoort)
        if args.bewijs:
            from klant.delivery_report import bewijs_bij_ingest

            resultaat["delivery_report"] = bewijs_bij_ingest(resultaat, args.bewijs,
                                                             ontvanger=args.ontvanger)
        from applicatie.history import bewaar_ingest

        resultaat["history"] = str(bewaar_ingest(resultaat, args.geschiedenis))
        print(json.dumps(resultaat, ensure_ascii=False, indent=2))
    except Exception as exc:
        parser.exit(2, f"FOUT: {exc}\n")


if __name__ == "__main__":
    # De teruggegeven code is de uitkomst: 0 in orde, 1 let op, 2 fout.
    sys.exit(main())