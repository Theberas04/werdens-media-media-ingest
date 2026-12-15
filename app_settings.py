"""Instellingen van Werdens Media Media Ingest.

De instellingen staan naast accounts.json in de gegevensmap van de app, niet in
de programmamap en niet in de repository.
"""
from __future__ import annotations

import json
from pathlib import Path

from accounts import app_data_dir

SETTINGS_NAME = "settings.json"

DEFAULTS: dict = {
    "onedrive_root": "",
    "remote_folder": "Werdens Media Ingest",
    "auto_upload": True,
    "require_ingest_confirmation": True,
    "upload_only_when_online": True,
    "max_attempts": 3,
    "check_interval_seconds": 60,
    "skip_system_files": True,
    "file_delay_seconds": 0,
    "max_megabytes_per_second": 0,
    "resume_incomplete": True,
}

LIMITS = {
    "max_attempts": (1, 10),
    "check_interval_seconds": (15, 3600),
    "remote_folder": (1, 64),
    "onedrive_root": (0, 260),
    "file_delay_seconds": (0, 60),
    "max_megabytes_per_second": (0, 20000),
}


class SettingsStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.data: dict = dict(DEFAULTS)

    @classmethod
    def load(cls, path: str | Path | None = None) -> "SettingsStore":
        store = cls(path or (app_data_dir() / SETTINGS_NAME))
        if store.path.is_file():
            opgeslagen = json.loads(store.path.read_text(encoding="utf-8"))
            if isinstance(opgeslagen, dict):
                for sleutel in DEFAULTS:
                    if sleutel in opgeslagen:
                        try:
                            store.data[sleutel] = store.validate(sleutel, opgeslagen[sleutel])
                        except ValueError:
                            store.data[sleutel] = DEFAULTS[sleutel]
        return store

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.path)

    def get(self, key: str):
        return self.data[key]

    def validate(self, key: str, value):
        if key not in DEFAULTS:
            raise KeyError(f"Onbekende instelling: {key}")
        standaard = DEFAULTS[key]
        if isinstance(standaard, bool):
            if not isinstance(value, bool):
                raise ValueError(f"{key} moet waar of onwaar zijn.")
            return value
        if isinstance(standaard, int):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{key} moet een getal zijn.")
            laag, hoog = LIMITS[key]
            if not laag <= value <= hoog:
                raise ValueError(f"{key} moet tussen {laag} en {hoog} liggen.")
            return value
        if not isinstance(value, str):
            raise ValueError(f"{key} moet tekst zijn.")
        tekst = value.strip()
        laag, hoog = LIMITS[key]
        if not laag <= len(tekst) <= hoog:
            raise ValueError(f"{key} moet tussen {laag} en {hoog} tekens zijn.")
        if tekst and key == "remote_folder":
            delen = tekst.split("/")
            if any(deel in ("", ".", "..") for deel in delen):
                raise ValueError("De mapnaam in de cloud mag geen lege of terugspringende delen bevatten.")
            if any(teken in tekst for teken in "\\:*?\"<>|"):
                raise ValueError("De mapnaam in de cloud mag geen tekens als \\ : * ? bevatten.")
        if tekst and key == "onedrive_root" and not Path(tekst).expanduser().is_dir():
            raise ValueError(f"De map bestaat niet: {tekst}")
        return tekst

    def set(self, key: str, value) -> None:
        self.data[key] = self.validate(key, value)

    def update(self, **waarden) -> None:
        for sleutel, waarde in waarden.items():
            self.set(sleutel, waarde)
        self.save()

    def as_dict(self) -> dict:
        return dict(self.data)

    def resolved_onedrive_root(self, detector=None) -> Path | None:
        """De ingestelde map, anders de automatisch gevonden OneDrive-map."""
        if detector is None:
            from onedrive import detect_onedrive_root

            detector = detect_onedrive_root
        ingesteld = self.data.get("onedrive_root") or ""
        if ingesteld:
            pad = Path(ingesteld).expanduser()
            return pad if pad.is_dir() else None
        return detector()
