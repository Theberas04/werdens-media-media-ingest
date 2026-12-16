"""OneDrive-upload met wachtrij voor Werdens Media Media Ingest.

De upload gaat naar de OneDrive-map die de OneDrive-desktopapp op deze pc
gesynchroniseerd houdt. Daardoor is er geen account, sleutel of app-registratie
in deze software nodig: OneDrive zelf doet de verbinding met de cloud zodra er
internet is. Staat er geen internet, dan blijft de taak in de wachtrij staan en
wordt er niets opnieuw geprobeerd tot de verbinding terug is.

De kopie op de SSD wordt nooit verwijderd; er wordt alleen gekopieerd.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import socket
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from werdens_media_ingest import verify_manifest

MANIFEST_NAME = "WERDENS_MEDIA_SHA256.json"
ONEDRIVE_ENV_VARS = ("OneDriveCommercial", "OneDriveConsumer", "OneDrive")
CONNECTION_HOSTS = (("graph.microsoft.com", 443), ("www.microsoft.com", 443))

STATUS_WACHTEND = "wachtend"
STATUS_VOLTOOID = "voltooid"
STATUS_MISLUKT = "mislukt"


class UploadError(Exception):
    """Upload kon niet worden uitgevoerd; de taak blijft in de wachtrij."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def detect_onedrive_root(env: dict | None = None, home: str | Path | None = None) -> Path | None:
    """Zoek de map die de OneDrive-desktopapp synchroniseert."""
    env = os.environ if env is None else env
    for name in ONEDRIVE_ENV_VARS:
        value = env.get(name)
        if value and Path(value).expanduser().is_dir():
            return Path(value).expanduser()
    base = Path(home).expanduser() if home else Path.home()
    for name in ("OneDrive - Werdens Media", "OneDrive"):
        candidate = base / name
        if candidate.is_dir():
            return candidate
    return None


def is_online(hosts: tuple[tuple[str, int], ...] = CONNECTION_HOSTS, timeout: float = 2.5) -> bool:
    """Eén bereikbare Microsoft-server is genoeg om te weten dat er internet is."""
    for host, port in hosts:
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            continue
    return False


def folder_report(source_dir: str | Path) -> dict:
    files = [path for path in Path(source_dir).rglob("*") if path.is_file()]
    media = [path for path in files if path.name != MANIFEST_NAME]
    return {
        "files": len(files),
        "bytes": sum(path.stat().st_size for path in files),
        "media_files": len(media),
        "media_bytes": sum(path.stat().st_size for path in media),
    }


def upload_copy(source_dir: str | Path, target_dir: str | Path,
                *, manifest_name: str = MANIFEST_NAME) -> dict:
    """Kopieer een gecontroleerde ingest-map naar OneDrive en controleer de kopie.

    De bron wordt alleen gelezen. Er wordt niets overschreven en de kopie wordt
    pas op zijn eindnaam gezet als de SHA-256-controle op de kopie slaagt.
    """
    source = Path(source_dir).expanduser().resolve(strict=True)
    manifest = source / manifest_name
    if not manifest.is_file():
        raise UploadError(f"Geen {manifest_name} gevonden in {source}; controleer eerst de ingest.")
    controle = verify_manifest(manifest)
    if controle["status"] != "verified":
        raise UploadError("De bronmap is niet meer gelijk aan het manifest; upload geweigerd.")

    target = Path(target_dir).expanduser()
    if target.exists():
        raise UploadError(f"Bestemming bestaat al op OneDrive: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)

    stage = Path(tempfile.mkdtemp(prefix=f".{target.name}.incomplete-", dir=target.parent))
    try:
        for path in sorted((p for p in source.rglob("*") if p.is_file()), key=lambda p: p.as_posix().casefold()):
            destination = stage / path.relative_to(source)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, destination)
        staged_controle = verify_manifest(stage / manifest_name)
        if staged_controle["status"] != "verified":
            raise UploadError("De kopie op OneDrive kwam niet overeen met het manifest; kopie opgeruimd.")
        stage.rename(target)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    report = folder_report(target)
    return {"status": "geüpload", "target": str(target), **report}


class UploadQueue:
    """Wachtrij die taken bewaart tot OneDrive bereikbaar is."""

    def __init__(self, path: str | Path, *, onedrive_root: str | Path | None = None,
                 remote_folder: str = "Werdens Media Ingest", max_attempts: int = 3,
                 remote_template: str = "{productie}/{kaart}"):
        self.path = Path(path)
        self.onedrive_root = Path(onedrive_root).expanduser() if onedrive_root else None
        self.remote_folder = remote_folder.strip("/\\") or "Werdens Media Ingest"
        self.remote_template = (remote_template or "{productie}/{kaart}").strip().strip("/") \
            or "{productie}/{kaart}"
        self.max_attempts = max(1, int(max_attempts))
        self.data: dict = {"version": 1, "jobs": []}

    @classmethod
    def load(cls, path: str | Path, **kwargs) -> "UploadQueue":
        queue = cls(path, **kwargs)
        if queue.path.is_file():
            queue.data = json.loads(queue.path.read_text(encoding="utf-8"))
            queue.data.setdefault("jobs", [])
        return queue

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.data, ensure_ascii=False, indent=2)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(payload, encoding="utf-8")
        temporary.replace(self.path)

    def jobs(self) -> list[dict]:
        return list(self.data["jobs"])

    def find(self, job_id: str) -> dict:
        for job in self.data["jobs"]:
            if job["id"] == job_id:
                return job
        raise KeyError(f"Onbekende uploadtaak: {job_id}")

    def pending(self, sortering: str = "leeftijd") -> list[dict]:
        """Taken die nog moeten, gesorteerd.

        ``leeftijd`` zet de oudste eerst (eerlijk: wie het langst wacht gaat
        voor), ``nieuwste`` de jongste eerst en ``kaart`` op kaartnummer. Een
        onbekende sortering valt terug op de leeftijd in plaats van stil iets
        anders te doen.
        """
        taken = [job for job in self.data["jobs"] if job["status"] != STATUS_VOLTOOID]
        if sortering == "nieuwste":
            return sorted(taken, key=lambda job: str(job.get("added_utc", "")), reverse=True)
        if sortering == "kaart":
            return sorted(taken, key=lambda job: (str(job.get("card_id", "")).casefold(),
                                                  str(job.get("added_utc", ""))))
        return sorted(taken, key=lambda job: str(job.get("added_utc", "")))

    def add(self, source_dir: str | Path, *, card_id: str, shoot: str,
            klant: str = "", datum: str = "") -> dict:
        """Zet een gecontroleerde ingest-map in de wachtrij."""
        source = Path(source_dir).expanduser()
        manifest = source / MANIFEST_NAME
        if not manifest.is_file():
            raise UploadError(f"Geen {MANIFEST_NAME} in {source}; alleen gecontroleerde kopieën kunnen in de wachtrij.")
        if verify_manifest(manifest)["status"] != "verified":
            raise UploadError("De kopie is niet gelijk aan het manifest; eerst opnieuw controleren.")
        if any(job["source"] == str(source) and job["status"] != STATUS_MISLUKT for job in self.data["jobs"]):
            raise UploadError("Deze map staat al in de wachtrij.")
        job = {
            "id": secrets.token_hex(6),
            "source": str(source),
            "card_id": card_id,
            "shoot": shoot,
            "klant": klant.strip(),
            "datum": datum.strip(),
            "status": STATUS_WACHTEND,
            "attempts": 0,
            "last_error": "",
            "added_utc": utc_now(),
            "completed_utc": None,
            "files": None,
            "bytes": None,
        }
        self.data["jobs"].append(job)
        self.save()
        return dict(job)

    def reset(self, job_id: str) -> dict:
        job = self.find(job_id)
        job["status"] = STATUS_WACHTEND
        job["attempts"] = 0
        job["last_error"] = ""
        self.save()
        return dict(job)

    def remote_target(self, job: dict) -> Path:
        """Het doelpad in OneDrive, opgebouwd uit het padsjabloon.

        Standaard ``{productie}/{kaart}``. Met ``{klant}``, ``{datum}``, ``{jaar}``
        en ``{maand}`` kan de map per klant, productie en datum ingedeeld worden.
        Ontbreekt een waarde, dan komt er een nette plaatsvervanger in plaats van
        een lege mapnaam.
        """
        if self.onedrive_root is None:
            raise UploadError("Geen OneDrive-map gevonden. Stel de OneDrive-map eerst in bij Instellingen.")
        toegevoegd = str(job.get("added_utc") or "")
        datum = str(job.get("datum") or "").strip() or toegevoegd[:10]
        waarden = {
            "kaart": job.get("card_id", ""),
            "productie": job.get("shoot", ""),
            "klant": str(job.get("klant") or "").strip() or "Zonder klant",
            "datum": datum or "Onbekende datum",
            "jaar": datum[:4] if len(datum) >= 4 else "Onbekend jaar",
            "maand": datum[5:7] if len(datum) >= 7 else "Onbekende maand",
        }
        try:
            # Eerst elk stuk apart schoonmaken, anders kan een schuine streep in
            # bijvoorbeeld een kaartnummer een extra mapniveau maken.
            veilig = {naam: re.sub(r"[^A-Za-z0-9._ -]+", "_", str(waarde)).strip("._- ") or "_"
                      for naam, waarde in waarden.items()}
            opbouw = self.remote_template.format(**veilig)
        except (KeyError, IndexError) as fout:
            raise UploadError(f"Onbekende plaatshouder in het padsjabloon: {fout}") from None
        delen = [deel.strip() for deel in opbouw.split("/") if deel.strip()]
        if not delen:
            raise UploadError("Het padsjabloon levert geen map op.")
        return self.onedrive_root.joinpath(self.remote_folder, *delen)

    def run_pending(self, *, online: bool | None = None, uploader=upload_copy,
                    checker=is_online) -> dict:
        """Probeer alle wachtende taken. Offline kost geen poging."""
        report = {
            "online": online if online is not None else bool(checker()),
            "configured": self.onedrive_root is not None,
            "uploaded": 0,
            "failed": 0,
            "waiting": len(self.pending()),
            "errors": [],
        }
        if not report["configured"]:
            return report
        if not report["online"]:
            return report
        for job in self.pending():
            if job["status"] == STATUS_MISLUKT or job["attempts"] >= self.max_attempts:
                continue
            try:
                result = uploader(Path(job["source"]), self.remote_target(job))
            except Exception as exc:
                job["attempts"] += 1
                job["last_error"] = f"{type(exc).__name__}: {exc}"
                if job["attempts"] >= self.max_attempts:
                    job["status"] = STATUS_MISLUKT
                report["failed"] += 1
                report["errors"].append(f"{job['card_id']}: {job['last_error']}")
            else:
                job["status"] = STATUS_VOLTOOID
                job["completed_utc"] = utc_now()
                job["last_error"] = ""
                job["target"] = str(self.remote_target(job))
                job["files"] = result["files"]
                job["bytes"] = result["bytes"]
                job["media_files"] = result.get("media_files")
                job["media_bytes"] = result.get("media_bytes")
                report["uploaded"] += 1
            self.save()
        report["waiting"] = len(self.pending())
        return report
