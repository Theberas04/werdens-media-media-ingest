"""Geschiedenis van innames en de wekelijkse samenvatting.

Elke afgeronde ingest wordt als één regel aan een bestand toegevoegd
(`ingest-history.jsonl` in de gegevensmap van de app). Daaruit komt het
weekoverzicht: hoeveel kaarten, hoeveel bestanden, hoeveel terabytes en wat er
misging. De geschiedenis staat naast de accounts en niet in de repository.

Het weekoverzicht telt alleen wat echt is vastgelegd; een upload die nog loopt
telt niet als mislukt.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

HISTORY_NAME = "ingest-history.jsonl"


def geschiedenis_pad(map_pad: str | Path | None = None) -> Path:
    """Waar de geschiedenis staat: in de gegevensmap, tenzij een andere map is opgegeven."""
    if map_pad is not None:
        return Path(map_pad)
    from applicatie.accounts import app_data_dir

    return app_data_dir() / HISTORY_NAME


def bewaar_ingest(resultaat: dict, pad: str | Path | None = None) -> Path:
    """Voeg één ingest aan de geschiedenis toe (één regel JSON per ingest)."""
    doel = geschiedenis_pad(pad)
    doel.parent.mkdir(parents=True, exist_ok=True)
    manifest = resultaat.get("manifest") or {}
    regel = {
        "utc": str(manifest.get("created_utc") or datetime.now(timezone.utc).isoformat()),
        "kaart": str(manifest.get("card_id") or resultaat.get("card_id") or ""),
        "productie": str(manifest.get("shoot") or resultaat.get("shoot") or ""),
        "status": str(resultaat.get("status") or ""),
        "bestanden": int(resultaat.get("file_count") or 0),
        "bytes": int(resultaat.get("bytes") or 0),
        "mislukt": len(resultaat.get("failed_files") or []),
        "bestemmingen": len(resultaat.get("destinations") or []),
        "doorvoer_mbps": resultaat.get("throughput_mbps"),
    }
    with doel.open("a", encoding="utf-8") as bestand:
        bestand.write(json.dumps(regel, ensure_ascii=False) + "\n")
    return doel


def lees_geschiedenis(pad: str | Path | None = None, *, sinds: str = "") -> list[dict]:
    """Lees de geschiedenis; regels die niet te lezen zijn worden overgeslagen."""
    doel = geschiedenis_pad(pad)
    if not doel.is_file():
        return []
    uit: list[dict] = []
    for regel in doel.read_text(encoding="utf-8").splitlines():
        if not regel.strip():
            continue
        try:
            gegevens = json.loads(regel)
        except json.JSONDecodeError:
            continue
        if not isinstance(gegevens, dict):
            continue
        if sinds and str(gegevens.get("utc", ""))[:10] < sinds:
            continue
        uit.append(gegevens)
    return uit


def week_samenvatting(pad: str | Path | None = None, *, dagen: int = 7,
                      nu: datetime | None = None, uploads: list[dict] | None = None) -> dict:
    """Vat de laatste ``dagen`` samen: kaarten, bestanden, terabytes en wat misging.

    ``uploads`` zijn de registraties van de uploadwachtrij; alleen de mislukte
    daarvan tellen mee, en alleen als ze binnen de periode vallen.
    """
    moment = nu or datetime.now(timezone.utc)
    grens = moment - timedelta(days=max(1, int(dagen)))
    vanaf = grens.date().isoformat()
    regels = []
    for regel in lees_geschiedenis(pad):
        try:
            tijd = datetime.fromisoformat(str(regel.get("utc", "")))
        except ValueError:
            continue
        if tijd.tzinfo is None:
            tijd = tijd.replace(tzinfo=timezone.utc)
        if tijd >= grens:
            regels.append(regel)

    kaarten = sorted({regel.get("kaart", "") for regel in regels if regel.get("kaart")})
    bestanden = sum(int(regel.get("bestanden") or 0) for regel in regels)
    totaal_bytes = sum(int(regel.get("bytes") or 0) for regel in regels)
    mislukt = sum(1 for regel in regels if regel.get("status") != "verified")
    producties: dict[str, int] = {}
    for regel in regels:
        naam = str(regel.get("productie") or "onbekend")
        producties[naam] = producties.get(naam, 0) + 1

    mislukte_uploads = 0
    for upload in uploads or []:
        if str(upload.get("status", "")).lower() in ("mislukt", "failed"):
            moment_upload = upload.get("updated_utc") or upload.get("created_utc") or ""
            if not moment_upload or str(moment_upload)[:10] >= vanaf:
                mislukte_uploads += 1

    return {
        "periode": {"vanaf": vanaf, "tot": moment.date().isoformat(), "dagen": max(1, int(dagen))},
        "cards": len(kaarten),
        "card_ids": kaarten,
        "files": bestanden,
        "bytes": totaal_bytes,
        "gigabytes": round(totaal_bytes / 1024 ** 3, 2),
        "terabytes": round(totaal_bytes / 1024 ** 4, 3),
        "failed_ingests": mislukt,
        "failed_uploads": mislukte_uploads,
        "productions": dict(sorted(producties.items(), key=lambda paar: (-paar[1], paar[0]))[:5]),
        "ingests": len(regels),
    }
