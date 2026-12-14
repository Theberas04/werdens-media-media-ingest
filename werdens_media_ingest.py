"""Werdens Media Media Ingest: conservative, verified local media ingest."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Iterable

CHUNK = 4 * 1024 * 1024


def clean_name(value: str) -> str:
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


def _files(source: Path) -> list[Path]:
    files = []
    for path in source.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Symbolische link geweigerd: {path}")
        if path.is_file():
            files.append(path)
    if not files:
        raise ValueError("Bronkaart bevat geen bestanden.")
    return sorted(files, key=lambda p: p.as_posix().casefold())


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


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
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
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
    }


def ingest_card(source: str | Path, destinations: Iterable[str | Path], card_id: str, shoot: str) -> dict:
    """Copy all regular files, hash source and readback each destination.

    Source is never modified. Destination jobs are staged and atomically renamed
    only after verification; existing jobs are never overwritten.
    """
    src = Path(source).expanduser().resolve(strict=True)
    if not src.is_dir():
        raise ValueError("Bron moet een map van de gemounte kaart zijn.")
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

    files = _files(src)
    total_bytes = sum(p.stat().st_size for p in files)
    rels = [p.relative_to(src) for p in files]
    job_paths = [d / shoot_name / card for d in dests]
    if any(p.exists() for p in job_paths):
        raise FileExistsError("Deze kaart/productie bestaat al in een bestemming; niets overschreven.")
    for d in dests:
        d.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(d).free < total_bytes + 64 * 1024 * 1024:
            raise OSError(f"Onvoldoende vrije ruimte op bestemming: {d}")

    staged: list[tuple[Path, Path]] = []
    try:
        source_hashes: dict[str, str] = {}
        for d, final in zip(dests, job_paths):
            final.parent.mkdir(parents=True, exist_ok=True)
            stage = Path(tempfile.mkdtemp(prefix=f".{card}.incomplete-", dir=final.parent))
            staged.append((stage, final))
            for rel in rels:
                src_file, out_file = src / rel, stage / rel
                out_file.parent.mkdir(parents=True, exist_ok=True)
                digest = hashlib.sha256()
                with src_file.open("rb") as inp, out_file.open("xb") as out:
                    while chunk := inp.read(CHUNK):
                        digest.update(chunk)
                        out.write(chunk)
                    out.flush()
                    os.fsync(out.fileno())
                source_hashes[rel.as_posix()] = digest.hexdigest()

        for stage, _ in staged:
            for rel in rels:
                if _hash_file(stage / rel) != source_hashes[rel.as_posix()]:
                    raise OSError(f"Checksumcontrole mislukt: {rel}")
        manifest = {
            "organization": "Werdens Media",
            "product": "Werdens Media Media Ingest",
            "card_id": card,
            "shoot": shoot_name,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "algorithm": "SHA-256",
            "files": [{"path": rel.as_posix(), "size": (src / rel).stat().st_size,
                       "sha256": source_hashes[rel.as_posix()]} for rel in rels],
            "verified_destinations": len(staged),
            "warning": "Bewaar de originele kaart tot een extra onafhankelijke kopie gecontroleerd is.",
        }
        encoded = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
        for stage, _ in staged:
            with (stage / "WERDENS_MEDIA_SHA256.json").open("xb") as f:
                f.write(encoded); f.flush(); os.fsync(f.fileno())
        for stage, final in staged:
            stage.rename(final)
        return {"status": "verified", "card_id": card, "shoot": shoot_name,
                "file_count": len(files), "bytes": total_bytes,
                "destinations": [str(p) for p in job_paths], "manifest": manifest}
    except Exception:
        for stage, _ in staged:
            if stage.exists():
                shutil.rmtree(stage, ignore_errors=True)
        raise


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Werdens Media Media Ingest — gecontroleerde media-inname")
    parser.add_argument("--controleer", metavar="MANIFEST",
                        help="Controleer een bestaande kopie aan de hand van WERDENS_MEDIA_SHA256.json")
    parser.add_argument("--bron", help="Gemounte kaartmap (alleen lezen)")
    parser.add_argument("--doel", nargs=2, metavar=("SSD1", "SSD2"), help="Twee bestaande, onafhankelijke doelmappen")
    parser.add_argument("--kaart", help="Unieke kaart-ID, bijvoorbeeld CAM-A-001")
    parser.add_argument("--productie", help="Naam van productie/draaidag")
    args = parser.parse_args()
    if args.controleer:
        if any((args.bron, args.doel, args.kaart, args.productie)):
            parser.error("--controleer gaat niet samen met ingest-opties.")
        try:
            print(json.dumps(verify_manifest(args.controleer), ensure_ascii=False, indent=2))
        except Exception as exc:
            parser.exit(2, f"FOUT: {exc}\n")
        return
    missing = [name for name, value in (("--bron", args.bron), ("--doel", args.doel),
                                        ("--kaart", args.kaart), ("--productie", args.productie)) if not value]
    if missing:
        parser.error("de volgende argumenten zijn vereist: " + ", ".join(missing))
    try:
        print(json.dumps(ingest_card(args.bron, args.doel, args.kaart, args.productie), ensure_ascii=False, indent=2))
    except Exception as exc:
        parser.exit(2, f"FOUT: {exc}\n")


if __name__ == "__main__":
    main()
