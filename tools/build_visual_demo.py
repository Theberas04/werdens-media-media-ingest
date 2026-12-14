#!/usr/bin/env python3
"""Build reproducible, synthetic CLI-preview pages from the real ingest CLI.

The preview is explicitly a console transcript, not a GUI. It runs the actual
CLI against disposable synthetic files and sanitizes only temporary host paths.
"""
from __future__ import annotations

import base64
import html
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "screenshots" / "source"
SCRATCH = Path(tempfile.gettempdir())


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ROOT / "werdens_media_ingest.py"), *args],
        cwd=ROOT, text=True, capture_output=True, check=False,
    )


def shell_card(content: str, title: str, subtitle: str, command: str) -> str:
    logo = base64.b64encode((ROOT / "werdens-media-logo.png").read_bytes()).decode("ascii")
    return f'''<!doctype html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=1280,initial-scale=1">
<title>{html.escape(title)} — Werdens Media Media Ingest</title>
<style>
*{{box-sizing:border-box}}html,body{{margin:0;width:1280px;height:720px;overflow:hidden}}
body{{background:#0b1119;color:#edf3f7;font-family:Inter,Segoe UI,Arial,sans-serif;padding:30px 54px}}
header{{display:flex;align-items:center;gap:14px;height:36px;color:#aab8c5;font-size:15px;letter-spacing:.11em;text-transform:uppercase}}
header img{{width:35px;height:35px;object-fit:contain}}header b{{color:#f5f8fa;font-weight:650}}
main{{margin-top:20px}}.eyebrow{{font-size:13px;color:#56d6ad;letter-spacing:.15em;font-weight:700;text-transform:uppercase}}
h1{{font-size:32px;line-height:1.15;margin:8px 0 6px;letter-spacing:-.03em}}
.sub{{font-size:14px;color:#afbfcb;margin:0 0 18px}}
.terminal{{height:445px;border:1px solid #293847;border-radius:13px;background:#111a24;overflow:hidden;box-shadow:0 18px 50px #0005}}
.bar{{height:43px;display:flex;align-items:center;padding:0 16px;gap:8px;background:#182330;border-bottom:1px solid #293847;color:#9eb0bd;font-size:12px}}
.dot{{width:9px;height:9px;border-radius:50%;background:#738798}}.bar span:last-child{{margin-left:8px}}
 .prompt{{padding:11px 18px 9px;font:13px/1.35 'DejaVu Sans Mono',Consolas,monospace;color:#85e0bc;border-bottom:1px solid #253441;white-space:pre-wrap}}
pre{{margin:0;padding:12px 18px;color:#d4e0e8;font:12px/1.32 'DejaVu Sans Mono',Consolas,monospace;white-space:pre-wrap;overflow:hidden}}
footer{{display:flex;justify-content:space-between;margin-top:12px;color:#8293a0;font-size:12px}}footer strong{{color:#d3dfe7}}
</style></head><body>
<header><img src="data:image/png;base64,{logo}" alt=""><b>Werdens Media</b><span>/</span><span>Media Ingest</span></header>
<main><div class="eyebrow">Console demo · synthetische testbestanden</div><h1>{html.escape(title)}</h1><p class="sub">{html.escape(subtitle)}</p>
<section class="terminal"><div class="bar"><i class="dot"></i><i class="dot"></i><i class="dot"></i><span>Werdens Media Media Ingest · console</span></div>
<div class="prompt">PS C:\\MediaIngest&gt; {html.escape(command)}</div><pre>{html.escape(content)}</pre></section>
<footer><span><strong>CLI-pilot v0.1</strong> · geen grafische/touchscreeninterface</span><span>DEMO · geen echte productie- of klantmedia</span></footer></main></body></html>'''


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    help_result = run_cli("--help")
    if help_result.returncode != 0:
        raise SystemExit(f"--help faalde: {help_result.stderr}")

    with tempfile.TemporaryDirectory(prefix="werdens-iris-demo-", dir=SCRATCH) as tmp:
        base = Path(tmp)
        source = base / "kaart"
        ssd_a, ssd_b = base / "ssd-a", base / "ssd-b"
        source.mkdir()
        ssd_a.mkdir(); ssd_b.mkdir()
        # Clearly synthetic, tiny placeholders; no camera/customer data.
        synthetic = {
            "A001_C001_0601AB.mov": b"SYNTHETIC-DEMO-MOV\n" * 512,
            "A001_C002_0601AB.mov": b"SYNTHETIC-DEMO-MOV-2\n" * 384,
            "A001_0001.wav": b"SYNTHETIC-DEMO-AUDIO\n" * 96,
        }
        for name, payload in synthetic.items():
            (source / name).write_bytes(payload)
        result = run_cli(
            "--bron", str(source), "--doel", str(ssd_a), str(ssd_b),
            "--kaart", "CAM-A-001", "--productie", "Pilot draaidag 1",
        )
        if result.returncode != 0:
            raise SystemExit(f"Demo-ingest faalde: {result.stderr}")
        output = json.loads(result.stdout)
        if output.get("status") != "verified" or len(output.get("destinations", [])) != 2:
            raise SystemExit("Demo-ingest gaf geen verified-resultaat met twee bestemmingen")
        actual_destinations = list(output["destinations"])
        # Short generic labels replace only machine-specific scratch paths.
        output["destinations"] = [
            "SSD-A/Pilot_draaidag_1/CAM-A-001",
            "SSD-B/Pilot_draaidag_1/CAM-A-001",
        ]
        result_text = json.dumps({
            "status": output["status"],
            "card_id": output["card_id"],
            "shoot": output["shoot"],
            "file_count": output["file_count"],
            "bytes": output["bytes"],
            "destinations": output["destinations"],
        }, ensure_ascii=False, indent=2)
        manifest = json.loads((Path(actual_destinations[0]) / "WERDENS_MEDIA_SHA256.json").read_text())
        manifest_text = json.dumps({
            "card_id": manifest["card_id"],
            "algorithm": manifest["algorithm"],
            "files": [
                f"{item['path']}  sha256={item['sha256']}" for item in manifest["files"]
            ],
            "verified_destinations": manifest["verified_destinations"],
        }, ensure_ascii=False, indent=2)

    command = ".\\WerdensMediaMediaIngest.exe --bron E:\\ --doel F:\\IRIS G:\\IRIS --kaart CAM-A-001 --productie \"Pilot draaidag 1\""
    pages = {
        "01-help.html": shell_card(help_result.stdout.rstrip(), "Een eenvoudige opdrachtregel", "De bediening van de huidige pilot: bronkaart, twee bestemmingen en een productie-ID.", ".\\WerdensMediaMediaIngest.exe --help"),
        "02-resultaat.html": shell_card(result_text, "Twee kopieën gecontroleerd", "De echte CLI is uitgevoerd op tijdelijke, synthetische bestanden; de tijdelijke hostpaden zijn uit de weergave gelaten.", command),
        "03-manifest.html": shell_card(manifest_text, "Controleerbaar SHA-256-manifest", "Het manifest is door dezelfde testrun aangemaakt en bevat de bestandschecksums en het aantal gecontroleerde bestemmingen.", command),
    }
    for name, html in pages.items():
        (OUT / name).write_text(html, encoding="utf-8")
    print(f"Preview HTML klaar: {OUT}")
    print(f"--help bytes: {len(help_result.stdout.encode())}; files: {output['file_count']}; destinations: {len(output['destinations'])}; status: {output['status']}")
    print("Pages: " + ", ".join(pages))


if __name__ == "__main__":
    main()
