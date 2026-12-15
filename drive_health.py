"""Schijfgezondheid voor de innamesoftware.

Doel: vóórdat er gekopieerd wordt weten of de twee bestemmingsschijven nog te
vertrouwen zijn, en tijdens het kopiëren merken dat een schijf te warm wordt.
Alles wat dit niet kan vaststellen wordt eerlijk als "onbekend" gemeld; de ingest
wordt nooit stilgehouden zonder dat er iets te zien is.

De cijfers komen op Windows uit de opslaggegevens van het systeem zelf
(`Get-PhysicalDisk` en `Get-StorageReliabilityCounter` via PowerShell): gezondheid,
temperatuur, slijtage, draaiuren en lees- en schrijffouten. Op een systeem zonder
die gegevens of zonder PowerShell blijft het antwoord "onbekend".
"""
from __future__ import annotations

import json
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

TEMPERATUUR_GRENS = 60.0
TEMPERATUUR_INTERVAL = 30.0
WEAR_GRENS = 80
DRAAIUREN_GRENS = 5 * 365 * 24

PS_SCHIJVEN = (
    "Get-PhysicalDisk | ForEach-Object { $p = $_; $r = $p | Get-StorageReliabilityCounter; "
    "[pscustomobject]@{ device = $p.DeviceId; model = $p.FriendlyName; "
    "health = [string]$p.HealthStatus; media = [string]$p.MediaType; size = $p.Size; "
    "temp = $r.Temperature; wear = $r.Wear; hours = $r.PowerOnHours; "
    "read_err = $r.ReadErrorsTotal; write_err = $r.WriteErrorsTotal } } | ConvertTo-Json -Compress"
)
PS_SCHIJF_VAN_LETTER = (
    "param([string]$letter); try { (Get-Partition -DriveLetter $letter | "
    "Select-Object -First 1 -ExpandProperty DiskNumber) } catch { '' }"
)


def _ps(commando: str, *, runner: Callable = subprocess.run) -> str | None:
    """Draai PowerShell en geef de uitvoer terug, of None als dat niet kan."""
    try:
        uitkomst = runner(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", commando],
            capture_output=True, text=True, timeout=20,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if uitkomst.returncode != 0:
        return None
    return uitkomst.stdout.strip()


def _als_getal(waarde):
    if isinstance(waarde, bool) or waarde is None:
        return None
    if isinstance(waarde, (int, float)):
        return waarde
    try:
        return float(str(waarde).strip())
    except ValueError:
        return None


_CACHE: dict[tuple, tuple[float, object]] = {}
_CACHE_LOCK = threading.Lock()
CACHE_SECONDEN = 60.0


def _uit_cache(sleutel):
    with _CACHE_LOCK:
        treffer = _CACHE.get(sleutel)
    if treffer is None:
        return None
    tijd, waarde = treffer
    if time.monotonic() - tijd > CACHE_SECONDEN:
        return None
    return waarde


def _in_cache(sleutel, waarde):
    with _CACHE_LOCK:
        _CACHE[sleutel] = (time.monotonic(), waarde)


def schijfnummer_van_pad(pad: str | Path, *, runner: Callable = subprocess.run) -> str | None:
    """Zoek het schijfnummer dat bij een pad hoort (Windows: C:\\map → schijf 0)."""
    aanduiding = Path(pad).drive.rstrip(":")
    if not aanduiding:
        return None
    uitvoer = _ps(f"{PS_SCHIJF_VAN_LETTER} -letter '{aanduiding}'", runner=runner)
    if not uitvoer:
        return None
    nummer = uitvoer.strip().strip('"')
    return nummer or None


def lees_schijfstand(pad: str | Path | None = None, *, runner: Callable = subprocess.run,
                     cache: bool = True) -> dict:
    """Lees de gezondheid van de schijf waar ``pad`` op staat.

    Geeft altijd een woordenboek terug. ``bekend`` zegt of het systeem de cijfers
    echt kon leveren; zo niet, dan staat de reden in ``note``. De uitslag wordt
    kort bewaard, zodat de controle vóór de ingest en de bewaking tijdens de
    ingest niet steeds opnieuw het systeem bevragen.
    """
    stand: dict = {"pad": str(pad) if pad is not None else "", "bekend": False, "note": ""}
    onthouden = _uit_cache(("stand", str(pad))) if cache else None
    if isinstance(onthouden, dict):
        return dict(onthouden)
    ruwe = _ps(PS_SCHIJVEN, runner=runner)
    if ruwe is None:
        stand["note"] = ("Geen opslaggegevens beschikbaar op dit systeem; de schijfcontrole is "
                         "overgeslagen.")
        return stand
    try:
        gegevens = json.loads(ruwe)
    except json.JSONDecodeError:
        stand["note"] = "De opslaggegevens waren niet leesbaar; de schijfcontrole is overgeslagen."
        return stand
    schijven = gegevens if isinstance(gegevens, list) else [gegevens]
    schijven = [s for s in schijven if isinstance(s, dict)]
    if not schijven:
        stand["note"] = "Geen fysieke schijven gevonden."
        return stand

    gekozen = None
    if pad is not None:
        nummer = schijfnummer_van_pad(pad, runner=runner)
        if nummer:
            for schijf in schijven:
                if str(schijf.get("device")) == str(nummer):
                    gekozen = schijf
                    break
    if gekozen is None and len(schijven) == 1:
        gekozen = schijven[0]

    temperatuur = _als_getal(schijven[0].get("temp")) if gekozen is None else _als_getal(gekozen.get("temp"))
    stand.update({
        "bekend": True,
        "temperatuur_c": temperatuur,
        "gekoppeld": gekozen is not None,
        "schijven": [{
            "apparaat": str(schijf.get("device", "")),
            "model": str(schijf.get("model", "")),
            "gezondheid": str(schijf.get("health", "Onbekend")),
            "soort": str(schijf.get("media", "")),
            "omvang_bytes": _als_getal(schijf.get("size")),
            "temperatuur_c": _als_getal(schijf.get("temp")),
            "slijtage_procent": _als_getal(schijf.get("wear")),
            "draaiuren": _als_getal(schijf.get("hours")),
            "leesfouten": _als_getal(schijf.get("read_err")),
            "schrijffouten": _als_getal(schijf.get("write_err")),
        } for schijf in schijven],
    })
    if gekozen is not None:
        stand.update({
            "model": str(gekozen.get("model", "")),
            "gezondheid": str(gekozen.get("health", "Onbekend")),
            "slijtage_procent": _als_getal(gekozen.get("wear")),
            "draaiuren": _als_getal(gekozen.get("hours")),
            "leesfouten": _als_getal(gekozen.get("read_err")),
        })
    else:
        stand["note"] = ("De schijf van dit pad kon niet aan een fysieke schijf worden gekoppeld; "
                         "de cijfers hierboven gaan over alle schijven in deze computer.")
    if cache:
        _in_cache(("stand", str(pad)), dict(stand))
    return stand


def vervangingsadvies(stand: dict) -> tuple[str, str]:
    """Geef een vervangingsadvies op basis van leeftijd, slijtage en temperatuur.

    Antwoord: ``nu`` (niet meer gebruiken), ``binnenkort`` (vervangen plannen) of
    ``geen`` (nog geen aanleiding), met de reden erbij.
    """
    if not stand.get("bekend"):
        return "onbekend", stand.get("note") or "Geen gegevens beschikbaar."
    redenen: list[str] = []
    gezondheid = (stand.get("gezondheid") or "").lower()
    if gezondheid and gezondheid not in ("healthy", "onbekend", ""):
        redenen.append(f"het systeem meldt de schijf als '{stand.get('gezondheid')}'")
    slijtage = stand.get("slijtage_procent")
    if isinstance(slijtage, (int, float)) and slijtage >= WEAR_GRENS:
        redenen.append(f"slijtage op {slijtage:.0f} procent")
    uren = stand.get("draaiuren")
    if isinstance(uren, (int, float)) and uren >= DRAAIUREN_GRENS:
        jaren = uren / 24 / 365
        redenen.append(f"{jaren:.1f} jaar draaiuren")
    temperatuur = stand.get("temperatuur_c")
    if isinstance(temperatuur, (int, float)) and temperatuur >= TEMPERATUUR_GRENS:
        redenen.append(f"temperatuur {temperatuur:.0f} °C")
    if not redenen:
        return "geen", "geen aanleiding gevonden in gezondheid, slijtage, draaiuren en temperatuur."
    advies = "nu" if (slijtage is not None and slijtage >= 95) or len(redenen) >= 2 else "binnenkort"
    return advies, "; ".join(redenen)


def schijfcontrole(paden: list[str | Path], *, lezer: Callable = lees_schijfstand) -> dict:
    """Controleer de schijven van de opgegeven paden, met advies per schijf."""
    rapporten = []
    for pad in paden:
        stand = lezer(pad)
        advies, reden = vervangingsadvies(stand)
        rapporten.append({"pad": str(pad), "advies": advies, "reden": reden, **stand})
    waarschuwingen = _waarschuwingen(rapporten)
    return {"schijven": rapporten, "warnings": waarschuwingen,
            "checked_utc": datetime.now(timezone.utc).isoformat()}


def _waarschuwingen(rapporten: list[dict]) -> list[str]:
    meldingen: list[str] = []
    for rapport in rapporten:
        temperatuur = rapport.get("temperatuur_c")
        if isinstance(temperatuur, (int, float)) and temperatuur >= TEMPERATUUR_GRENS:
            meldingen.append(f"Schijf bij {rapport['pad']} is warm: {temperatuur:.0f} °C "
                             f"(grens {TEMPERATUUR_GRENS:.0f} °C).")
        if rapport["advies"] == "nu":
            meldingen.append(f"Schijf bij {rapport['pad']} kun je beter niet meer gebruiken: "
                             f"{rapport['reden']}.")
        elif rapport["advies"] == "binnenkort":
            meldingen.append(f"Plan vervanging van de schijf bij {rapport['pad']}: {rapport['reden']}.")
        elif not rapport.get("bekend"):
            meldingen.append(f"Schijfgegevens van {rapport['pad']} zijn niet te lezen; "
                             f"{rapport.get('note') or 'onbekend'}")
    return meldingen


class Temperatuurbewaking:
    """Volgt tijdens de ingest de temperatuur van de bestemmingsschijven.

    De metingen lopen in een eigen draad, zodat een warme schijf gemeld wordt
    terwijl er gekopieerd wordt. Kan het systeem de temperatuur niet geven, dan
    blijft het stil in plaats van te doen alsof.
    """

    def __init__(self, paden: list[str | Path], *, lezer: Callable = lees_schijfstand,
                 interval: float = TEMPERATUUR_INTERVAL, grens: float = TEMPERATUUR_GRENS):
        self.paden = [str(pad) for pad in paden]
        self.lezer = lezer
        self.interval = max(1.0, float(interval))
        self.grens = float(grens)
        self._stop = threading.Event()
        self._draad: threading.Thread | None = None
        self.metingen: list[dict] = []
        self.meldingen: list[str] = []

    def _ronde(self) -> None:
        for pad in self.paden:
            stand = self.lezer(pad)
            temperatuur = stand.get("temperatuur_c")
            if not isinstance(temperatuur, (int, float)):
                continue
            meting = {"pad": pad, "tijd_utc": datetime.now(timezone.utc).isoformat(),
                      "temperatuur_c": float(temperatuur)}
            self.metingen.append(meting)
            if meting["temperatuur_c"] >= self.grens:
                melding = (f"Schijf bij {pad} werd {meting['temperatuur_c']:.0f} °C tijdens de "
                           f"ingest (grens {self.grens:.0f} °C); zorg voor koeling of verdeel het werk.")
                if melding not in self.meldingen:
                    self.meldingen.append(melding)

    def _lus(self) -> None:
        while not self._stop.is_set():
            self._ronde()
            self._stop.wait(self.interval)

    def __enter__(self) -> "Temperatuurbewaking":
        self._ronde()
        self._draad = threading.Thread(target=self._lus, name="temperatuurbewaking", daemon=True)
        self._draad.start()
        return self

    def __exit__(self, *_uitzondering) -> None:
        self.stop()

    def stop(self) -> None:
        self._stop.set()
        if self._draad is not None:
            self._draad.join(timeout=max(2.0, self.interval + 1.0))
            self._draad = None

    def samenvatting(self) -> dict:
        temperaturen = [meting["temperatuur_c"] for meting in self.metingen]
        return {"metingen": len(self.metingen),
                "hoogste_temperatuur_c": max(temperaturen) if temperaturen else None,
                "meldingen": list(self.meldingen)}


def wacht_op_koele_schijf(paden: list[str | Path], *, lezer: Callable = lees_schijfstand,
                          grens: float = TEMPERATUUR_GRENS, seconden: float = 2.0) -> None:
    """Wacht kort tot een te warme schijf onder de grens zakt (hooguit één ronde)."""
    for pad in paden:
        stand = lezer(pad)
        temperatuur = stand.get("temperatuur_c")
        if isinstance(temperatuur, (int, float)) and temperatuur >= grens:
            time.sleep(max(0.0, seconden))
