#!/usr/bin/env python3
"""Bouwt de inhoudsmap voor de bootbare Werdens Media-schijf.

De map krijgt de Windows-software, de documentatie, de optieboeken en het
opstartmenu. Daarna maakt tools/make_bootable_iso.sh er een hybride ISO van.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MENU_TITEL = "WERDENS MEDIA MEDIA INGEST"

KOP = """\
================================================================
  WERDENS MEDIA - MEDIA INGEST
  Gecontroleerd innemen van camerakaarten
  Versie {versie} - gebouwd {datum}
================================================================

WAT STAAT ER OP DEZE SCHIJF
  /software      de Windows-programma's (.exe) en het ZIP-pakket
  /documenten    gebruikershandleiding en onderdelenplan (PDF)
  /optieboeken   de optieboeken met alle uitbreidingen (PDF)
  /beelden       schermafbeeldingen van het dashboard

WAT DIT OPSTARTMENU WEL EN NIET DOET
  Wel:  deze computer opstarten vanaf de interne schijf, de documentatie
        lezen op een machine die niet meer opstart, en de bestanden
        bekijken of kopieren.
  Niet: het innemen zelf start niet vanuit dit menu. De software is een
        Windows-programma en moet in Windows worden gestart. Deze schijf
        is bedoeld om software en documentatie altijd bij de hand te
        hebben, ook als een computer niet meer opstart.

VEILIG GEBRUIK
  - De bronkaart wordt nooit gewist of gewijzigd.
  - Gebruik twee fysiek onafhankelijke SSD's als bestemming.
  - Bewaar de originele kaart tot een extra onafhankelijke kopie is
    gecontroleerd.
  - Laat een ingest nooit onbeheerd achter zonder de uitkomst te lezen.

WERDENS MEDIA - eigen software, alle rechten voorbehouden.
================================================================
"""

MENU_UITLEG = """\
OPSTARTMENU IN HET KORT
  1  Deze computer normaal opstarten     start Windows van de interne schijf
  2  Lees mij eerst                      deze tekst
  3  Inhoud van de schijf                bestandslijst met groottes
  4  Opdrachtregel van de opstartlader   voor gevorderd gebruik
  5  Opnieuw opstarten / uitschakelen

Kies met de pijltjestoetsen en druk op Enter. Zonder keuze start na dertig
seconden de interne schijf, zodat een vergeten schijf geen kwaad kan.
"""


def _grootte(aantal: int) -> str:
    waarde = float(aantal)
    for eenheid in ("B", "kB", "MB", "GB"):
        if waarde < 1024 or eenheid == "GB":
            return f"{waarde:.1f} {eenheid}" if eenheid != "B" else f"{int(waarde)} B"
        waarde /= 1024
    return f"{waarde:.1f} GB"


def _bestandslijst(staging: Path) -> str:
    regels = []
    for pad in sorted(staging.rglob("*")):
        if not pad.is_file() or "boot" in pad.relative_to(staging).parts[:1]:
            continue
        regels.append(f"  {_grootte(pad.stat().st_size):>10}  /{pad.relative_to(staging).as_posix()}")
    return "\n".join(regels)


def kopieer(bron: Path, doel: Path) -> Path:
    doel.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(bron, doel)
    return doel


def bouw_menu(versie: str, grafisch: bool) -> str:
    grafisch_blok = ""
    if grafisch:
        grafisch_blok = """\
insmod all_video
insmod png
insmod gfxterm
insmod gfxterm_background
if loadfont ($root)/boot/grub/unicode.pf2; then
  set gfxmode=1024x768,800x600,auto
  terminal_output gfxterm
  background_image ($root)/boot/grub/achtergrond.png
  set theme=($root)/boot/grub/theme.txt
fi
"""
    return f"""\
# Werdens Media Media Ingest - opstartmenu ({versie})
set timeout=30
set default=0
set menu_color_normal=light-gray/black
set menu_color_highlight=black/green
{grafisch_blok}
# Dezelfde tekst ook naar de seriele poort, zodat een bouwpijplijn kan controleren
# dat het menu werkelijk verschijnt.
if serial --unit=0 --speed=115200; then
  terminal_output --append serial
fi
insmod part_gpt
insmod part_msdos
insmod fat
insmod exfat
insmod ntfs
insmod chain
insmod search_fs_file

menuentry "Deze computer normaal opstarten (interne schijf)" {{
  for schijf in hd0 hd1 hd2 hd3; do
    if [ -f ($schijf)/bootmgr ]; then
      set root=$schijf
      chainloader /bootmgr
      boot
    fi
  done
  echo "Geen Windows-opstartbestand gevonden op hd0-hd3."
  echo "Kies een andere optie of herstart de computer."
  sleep 10
}}

menuentry "Deze computer opstarten (eerste schijf, zonder Windows-opstartbestand)" {{
  set root=(hd0)
  chainloader +1
  boot
}}

menuentry "Lees mij eerst - wat staat er op deze schijf" {{
  cat ($root)/LEESMIJ.TXT
  echo
  echo "Druk op Escape om terug te gaan naar het menu."
  sleep 120
}}

menuentry "Wat dit opstartmenu wel en niet doet" {{
  cat ($root)/MENU.TXT
  echo
  echo "Druk op Escape om terug te gaan naar het menu."
  sleep 120
}}

menuentry "Inhoud van deze schijf (software en documenten)" {{
  cat ($root)/INHOUD.TXT
  echo
  echo "Druk op Escape om terug te gaan naar het menu."
  sleep 180
}}

menuentry "Opdrachtregel van de opstartlader" {{
  commandline
}}

menuentry "Opnieuw opstarten" {{
  reboot
}}

menuentry "Uitschakelen" {{
  halt
}}
"""


def hoofdbestanddelen(versie: str, staging: Path) -> dict:
    """Zoek de bestanden die op de schijf horen."""
    gezocht = {
        "software/WerdensMediaMediaIngest.exe": ROOT / "dist" / "WerdensMediaMediaIngest.exe",
        "software/WerdensMediaIngestDashboard.exe": ROOT / "dist" / "WerdensMediaIngestDashboard.exe",
        "software/WerdensMediaMediaIngest.zip": ROOT / "dist" / "WerdensMediaMediaIngest.zip",
        "documenten/handleiding.pdf": ROOT / "docs" / "handleiding.pdf",
        "documenten/bouwplan.pdf": ROOT / "docs" / "bouwplan.pdf",
        "documenten/onderdelenlijst.pdf": ROOT / "docs" / "onderdelenlijst.pdf",
        "documenten/ontwerp.pdf": ROOT / "docs" / "ontwerp.pdf",
        "documenten/meldpunt.pdf": ROOT / "docs" / "meldpunt.pdf",
    }
    gevonden = {}
    for doel, bron in gezocht.items():
        if bron.is_file():
            gevonden[doel] = bron
    for boek in sorted((ROOT / "docs").glob("opties-*.pdf")):
        gevonden[f"optieboeken/{boek.name}"] = boek
    for beeld in sorted((ROOT / "docs" / "screenshots").glob("dashboard-*.png")):
        gevonden[f"beelden/{beeld.name}"] = beeld
    return gevonden


def _png_schrijven(pad: Path, breedte: int, hoogte: int, pixels: bytearray) -> None:
    """Schrijf een RGB-PNG zonder externe bibliotheken."""
    import struct
    import zlib

    ruw = bytearray()
    rij = breedte * 3
    for y in range(hoogte):
        ruw.append(0)
        ruw += pixels[y * rij:(y + 1) * rij]

    def chunk(naam: bytes, inhoud: bytes) -> bytes:
        return (struct.pack(">I", len(inhoud)) + naam + inhoud
                + struct.pack(">I", zlib.crc32(naam + inhoud) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", breedte, hoogte, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(ruw), 6))
           + chunk(b"IEND", b""))
    pad.write_bytes(png)


def achtergrond_maken(pad: Path, breedte: int = 1024, hoogte: int = 768) -> None:
    """Rustige donkere achtergrond met een dunne accentband; geen tekst erin."""
    boven = (10, 24, 39)
    onder = (18, 52, 82)
    accent = (31, 111, 235)
    pixels = bytearray()
    for y in range(hoogte):
        deel = y / max(hoogte - 1, 1)
        basis = tuple(round(boven[i] + (onder[i] - boven[i]) * deel) for i in range(3))
        for x in range(breedte):
            r, g, b = basis
            # Zachte diagonale band van linksonder naar rechtsboven.
            diag = ((x / breedte) + (1 - y / hoogte)) / 2
            if 0.62 <= diag <= 0.70:
                meng = 0.22 * (1 - abs(diag - 0.66) / 0.04)
                r = round(r + (accent[0] - r) * meng)
                g = round(g + (accent[1] - g) * meng)
                b = round(b + (accent[2] - b) * meng)
            if y < 4 or y > hoogte - 5:
                r, g, b = 6, 16, 27
            pixels += bytes((r, g, b))
    _png_schrijven(pad, breedte, hoogte, pixels)


THEMA = """\
# Werdens Media Media Ingest - vormgeving van het opstartmenu
title-text: "WERDENS MEDIA  -  MEDIA INGEST"
title-font: "Unknown Regular 20"
title-color: "#ffffff"
desktop-color: "#0a1827"
terminal-font: "Unknown Regular 16"

+ boot_menu {
  left = 10%
  top = 30%
  width = 80%
  height = 42%
  item_font = "Unknown Regular 16"
  item_color = "#c9d6e4"
  selected_item_color = "#08131f"
  item_height = 32
  item_spacing = 6
  selected_item_pixmap_style = "select_*.png"
  scrollbar = false
}

+ label {
  left = 10%
  top = 78%
  width = 80%
  align = left
  color = "#8aa0b6"
  font = "Unknown Regular 14"
  text = "Kies met de pijltjestoetsen en druk op Enter. Zonder keuze start na dertig seconden de interne schijf."
}
"""


def thema_bouwen(pad: Path) -> None:
    import struct
    import zlib

    def chunk(naam: bytes, inhoud: bytes) -> bytes:
        return (struct.pack(">I", len(inhoud)) + naam + inhoud
                + struct.pack(">I", zlib.crc32(naam + inhoud) & 0xFFFFFFFF))

    # Negen lapjes van 1 pixel voor de selectiebalk: donkergroen met lichte rand.
    kleuren = {
        "select_c.png": (23, 92, 60), "select_n.png": (23, 92, 60), "select_s.png": (23, 92, 60),
        "select_e.png": (23, 92, 60), "select_w.png": (23, 92, 60),
        "select_nw.png": (120, 200, 150), "select_ne.png": (120, 200, 150),
        "select_sw.png": (120, 200, 150), "select_se.png": (120, 200, 150),
    }
    for naam, (r, g, b) in kleuren.items():
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes((0, r, g, b)), 6))
               + chunk(b"IEND", b""))
        (pad / naam).write_bytes(png)
    (pad / "theme.txt").write_text(THEMA, encoding="utf-8")


def bouw(staging: Path, versie: str, *, met_achtergrond: bool = True,
         font_pad: Path | None = None) -> dict:
    staging = Path(staging)
    if staging.exists():
        shutil.rmtree(staging)
    (staging / "boot" / "grub").mkdir(parents=True)

    datum = time.strftime("%d-%m-%Y")
    gevonden = hoofdbestanddelen(versie, staging)
    for doel, bron in gevonden.items():
        kopieer(bron, staging / doel)

    (staging / "LEESMIJ.TXT").write_text(KOP.format(versie=versie, datum=datum), encoding="utf-8")
    (staging / "MENU.TXT").write_text(MENU_UITLEG, encoding="utf-8")
    inhoud = ["BESTANDEN OP DEZE SCHIJF", ""]
    inhoud += [_bestandslijst(staging)]
    inhoud += ["", f"Versie {versie} - gebouwd {datum} - Werdens Media"]
    (staging / "INHOUD.TXT").write_text("\n".join(inhoud) + "\n", encoding="utf-8")

    font = Path(font_pad) if font_pad else Path("/usr/share/grub/unicode.pf2")
    grafisch = bool(met_achtergrond and font.is_file())
    if grafisch:
        shutil.copy2(font, staging / "boot" / "grub" / "unicode.pf2")
        achtergrond_maken(staging / "boot" / "grub" / "achtergrond.png")
        thema_bouwen(staging / "boot" / "grub")
    (staging / "boot" / "grub" / "grub.cfg").write_text(bouw_menu(versie, grafisch), encoding="utf-8")
    return {"versie": versie, "grafisch": grafisch, "bestanden": sorted(gevonden),
            "staging": str(staging)}


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Inhoudsmap voor de bootbare Werdens Media-schijf")
    parser.add_argument("--uit", default="build/isomap")
    parser.add_argument("--versie", default="0.0.0")
    parser.add_argument("--geen-achtergrond", action="store_true")
    parser.add_argument("--font", default="/usr/share/grub/unicode.pf2",
                        help="Pad naar unicode.pf2 (GRUB-lettertype voor het grafische menu)")
    args = parser.parse_args()
    uitkomst = bouw(Path(args.uit), args.versie, met_achtergrond=not args.geen_achtergrond,
                    font_pad=Path(args.font) if args.font else None)
    print(json.dumps(uitkomst, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
