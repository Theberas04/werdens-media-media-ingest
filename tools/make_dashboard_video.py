"""Rondleiding-video van de schermafdrukken (dashboard en opstartmenu).

De beelden komen uit de pijplijn (`docs/screenshots/`); dit script zet ze in een vaste
volgorde achter elkaar met een Nederlandse titel onder elk scherm, plus een titel- en een
slotkaart. Vereist ffmpeg en ffprobe.

    python tools/make_dashboard_video.py

Het resultaat komt in `docs/video/media-ingest-dashboard-rondleiding.mp4`.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BEELDEN = ROOT / "docs" / "screenshots"
UIT = ROOT / "docs" / "video" / "media-ingest-dashboard-rondleiding.mp4"
WERK = ROOT / ".video-werk"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT2 = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

#: De volgorde van de rondleiding en de titel onder elk scherm.
TITELS: tuple[tuple[str, str], ...] = (
    ("dashboard-aanmelden", "Aanmelden met een rol"),
    ("dashboard-overzicht", "Overzicht van de werkruimte"),
    ("dashboard-ingest", "Een nieuwe ingest starten"),
    ("dashboard-controle", "De kopie controleren met het manifest"),
    ("dashboard-afwijking", "Een gevonden afwijking"),
    ("dashboard-resultaat", "Het resultaat van de ingest"),
    ("dashboard-onedrive", "De uploadwachtrij naar OneDrive"),
    ("dashboard-ruimteprognose", "Ruimteprognose voor de schijven"),
    ("dashboard-herstel", "Herstel na een onderbreking"),
    ("dashboard-gebruikers", "Gebruikers en rechten"),
    ("dashboard-werkruimtes-per-rol", "Werkruimtes per rol"),
    ("dashboard-werkruimte-eigen-ingest", "Een eigen werkruimte voor innemen"),
    ("dashboard-instellingen", "Instellingen"),
    ("dashboard-instellingen-kanalen", "Meldingskanalen"),
    ("dashboard-logboek", "Het logboek met elke handeling"),
    ("dashboard-logboek-geweigerd", "Een geweigerde handeling in het logboek"),
    ("dashboard-rol-operator", "Wat een operator ziet"),
    ("dashboard-rol-controleur", "Wat een controleur ziet"),
    ("dashboard-rol-controleur-controle", "De controleur mag geen ingest starten"),
    ("dashboard-rol-kijker", "Wat een kijker ziet"),
    ("opstart-bios", "De schijf start op in BIOS"),
    ("opstart-uefi", "En ook in UEFI"),
)

BREEDTE, HOOGTE = 1920, 1080
DUUR = 3.4


def _draai(args: list[str], wat: str) -> None:
    uit = subprocess.run(args, capture_output=True, text=True)
    if uit.returncode != 0:
        print(f"FOUT bij {wat}:\n{uit.stderr[-1200:]}")
        sys.exit(1)


def _kaart(naam: str, regel1: str, regel2: str, regel3: str, duur: float) -> Path:
    """Een effen kaart met tekst erop, voor het begin en het eind."""
    uit = WERK / f"{naam}.mp4"
    filter_ = (
        f"drawtext=fontfile={FONT}:text='{regel1}':fontcolor=white:fontsize=64:"
        f"x=(w-text_w)/2:y=380,"
        f"drawtext=fontfile={FONT2}:text='{regel2}':fontcolor=0x9fd3c7:fontsize=40:"
        f"x=(w-text_w)/2:y=500,"
        f"drawtext=fontfile={FONT2}:text='{regel3}':fontcolor=0xb9b9c9:fontsize=32:"
        f"x=(w-text_w)/2:y=580,"
        f"fade=t=in:st=0:d=0.6,fade=t=out:st={duur - 0.6}:d=0.6,format=yuv420p"
    )
    _draai(["ffmpeg", "-y", "-f", "lavfi", "-i",
            f"color=c=0x141821:s={BREEDTE}x{HOOGTE}:d={duur}:r=30",
            "-vf", filter_, "-c:v", "libx264", "-preset", "medium", "-crf", "20", str(uit)], naam)
    return uit


def _scherm(pad: Path, titel: str) -> Path:
    uit = WERK / f"scherm-{pad.stem}.mp4"
    filter_ = (
        f"scale={BREEDTE - 120}:{HOOGTE - 240}:force_original_aspect_ratio=decrease,"
        f"pad={BREEDTE}:{HOOGTE}:({BREEDTE}-iw)/2:({HOOGTE}-ih)/2-40:color=0xf4f2fa,"
        f"drawtext=fontfile={FONT}:text='{titel}':fontcolor=0x1b1f2a:fontsize=36:"
        f"x=(w-text_w)/2:y=h-96,"
        f"fade=t=in:st=0:d=0.4,fade=t=out:st={DUUR - 0.4}:d=0.4,format=yuv420p"
    )
    _draai(["ffmpeg", "-y", "-loop", "1", "-i", str(pad), "-t", str(DUUR), "-vf", filter_,
            "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "20", str(uit)], titel)
    return uit


def main() -> int:
    WERK.mkdir(parents=True, exist_ok=True)
    UIT.parent.mkdir(parents=True, exist_ok=True)
    versie = "0.9.27"
    for regel in (ROOT / "applicatie/dashboard_ui.py").read_text(encoding="utf-8").splitlines():
        if regel.startswith("APP_VERSION"):
            versie = regel.split('"')[1]
            break

    delen = [_kaart("00-titel", "Werdens Media - Media Ingest",
                    "Rondleiding door het dashboard", f"versie {versie}", 4.0)]
    ontbreekt = []
    for naam, titel in TITELS:
        pad = BEELDEN / f"{naam}.png"
        if not pad.exists():
            ontbreekt.append(naam)
            continue
        delen.append(_scherm(pad, titel))
    if ontbreekt:
        print(f"  overgeslagen (niet gevonden): {', '.join(ontbreekt)}")
    delen.append(_kaart("99-slot", "Klaar om te proberen",
                        "Opstartbare schijf, dashboard en opdrachtregel",
                        "Alles in het Nederlands, zonder extra pakketten", 4.5))

    lijst = WERK / "lijst.txt"
    lijst.write_text("".join(f"file '{d.as_posix()}'\n" for d in delen), encoding="utf-8")
    _draai(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lijst),
            "-c", "copy", "-movflags", "+faststart", str(UIT)], "de video aan elkaar zetten")

    info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
                           "-of", "csv=p=0", str(UIT)], capture_output=True, text=True).stdout.strip()
    print(f"  {UIT.relative_to(ROOT)}  (duur en omvang: {info})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
