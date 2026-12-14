"""Run an end-to-end synthetic ingest through a built executable."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: smoke_packaged.py <path-to-executable>", file=sys.stderr)
        return 2
    target = Path(sys.argv[1]).resolve(strict=True)
    launcher = [sys.executable, str(target)] if target.suffix.lower() == ".py" else [str(target)]
    with tempfile.TemporaryDirectory(prefix="wm-ingest-smoke-") as temp:
        root = Path(temp)
        source, dest_a, dest_b = root / "card", root / "ssd-a", root / "ssd-b"
        source.mkdir(); dest_a.mkdir(); dest_b.mkdir()
        (source / "PRIVATE" / "CLIPS").mkdir(parents=True)
        payload = bytes(range(256)) * 41
        (source / "PRIVATE" / "CLIPS" / "clip.mov").write_bytes(payload)
        (source / "sidecar.xml").write_text("<metadata>smoke</metadata>", encoding="utf-8")
        command = launcher + ["--bron", str(source), "--doel", str(dest_a), str(dest_b),
                   "--kaart", "SMOKE-001", "--productie", "CI Smoke Test"]
        result = subprocess.run(command, capture_output=True, text=True, timeout=120)
        if result.returncode:
            print(result.stdout); print(result.stderr, file=sys.stderr)
            return result.returncode or 1
        report = json.loads(result.stdout)
        assert report["status"] == "verified", report
        assert report["manifest"]["organization"] == "Werdens Media", report
        assert report["manifest"]["product"] == "Werdens Media Media Ingest", report
        for destination in (dest_a, dest_b):
            job = destination / "CI_Smoke_Test" / "SMOKE-001"
            assert (job / "PRIVATE" / "CLIPS" / "clip.mov").read_bytes() == payload
            assert (job / "sidecar.xml").read_text(encoding="utf-8") == "<metadata>smoke</metadata>"
            manifest = json.loads((job / "WERDENS_MEDIA_SHA256.json").read_text(encoding="utf-8"))
            assert manifest["verified_destinations"] == 2
        assert (source / "PRIVATE" / "CLIPS" / "clip.mov").read_bytes() == payload
        print("PACKAGED_EXE_SMOKE=PASS files=2 destinations=2 source_preserved=true brand=Werdens_Media")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
