#!/usr/bin/env python3
"""Zet het opstartmenu van de appliance-schijf in het Nederlands en op de juiste wachttijd.

De appliance begint met de officiële Debian-live-schijf; dat menu is Engels en wacht lang. Dit
script past alleen de teksten, de wachttijd en de opstartregel aan, en laat de opstartbeelden,
de bestandspaden en de rest van de regels met rust. Zo blijft de schijf werken ook als een
bestand er in een nieuwe Debian-versie net anders uitziet: wat niet gevonden wordt, wordt gemeld
en overgeslagen in plaats van dat de hele bouw stopt.

Er wordt ook `console=ttyS0,115200` aan de opstartregel toegevoegd. Dat is niet voor de gebruiker
maar voor de proef: daardoor kan de opstartproef in de pijplijn lezen dat de kiosk werkelijk is
gestart. Op een pc zonder seriële poort merkt niemand daar iets van.

Gebruik: tools/appliance_menu.py <uitgepakte-schijfmap>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

TITEL_LIVE = "Start de innamesoftware (Werdens Media Media Ingest)"
TITEL_FAILSAFE = "Start de innamesoftware, veilige modus"
TITEL_INSTALLER = "Debian installeren op de interne schijf"
WACHTTIJD = 10
SERIELE_CONSOLE = "console=ttyS0,115200"


def _vervang_in_bestand(pad: Path, patronen: list[tuple[str, str]]) -> list[str]:
    """Past de patronen toe en geeft terug wat er veranderd is."""
    meldingen: list[str] = []
    tekst = pad.read_text(encoding="utf-8", errors="replace")
    origineel = tekst
    for patroon, vervanging in patronen:
        nieuw, aantal = re.subn(patroon, vervanging, tekst, flags=re.M)
        if aantal:
            meldingen.append(f"{pad.name}: {aantal}× {patroon[:40]}")
            tekst = nieuw
        else:
            meldingen.append(f"{pad.name}: NIET GEVONDEN: {patroon[:40]}")
    if tekst != origineel:
        pad.write_text(tekst, encoding="utf-8")
    return meldingen


def menu_grub(pad: Path) -> list[str]:
    return _vervang_in_bestand(pad, [
        (r"^set timeout=.*$", f"set timeout={WACHTTIJD}"),
        (r"^set default=.*$", 'set default="0"'),
        (r"menuentry 'Live system \(amd64\)'", f"menuentry '{TITEL_LIVE}'"),
        (r"menuentry 'Live system \(amd64 failsafe\)'", f"menuentry '{TITEL_FAILSAFE}'"),
        (r"menuentry 'Install'|menuentry 'Debian installer'", f"menuentry '{TITEL_INSTALLER}'"),
        (r"^(\s*linux\s+\S+(?:.*)boot=live(?:.*))$", rf"\1 {SERIELE_CONSOLE}"),
    ])


def menu_isolinux(pad: Path) -> list[str]:
    return _vervang_in_bestand(pad, [
        (r"^timeout \d+$", f"timeout {WACHTTIJD * 10}"),
        (r"^label live$", "label live"),
        (r"^(\s*append\s+.*boot=live(?:.*))$", rf"\1 {SERIELE_CONSOLE}"),
        (r"^(\s*menu label \^?)Live system \(amd64\)$", rf"\1{TITEL_LIVE}"),
        (r"^(\s*menu label \^?)Live system \(amd64 failsafe\)$", rf"\1{TITEL_FAILSAFE}"),
    ])


def _voeg_serial_toe_in_cmdline(pad: Path) -> str:
    """Zet de seriële console op elke opstartregel die het live-systeem start."""
    tekst = pad.read_text(encoding="utf-8", errors="replace")
    regels = tekst.splitlines()
    geraakt = 0
    for i, regel in enumerate(regels):
        if "boot=live" in regel and SERIELE_CONSOLE not in regel:
            regels[i] = regel.rstrip() + " " + SERIELE_CONSOLE
            geraakt += 1
    if geraakt:
        pad.write_text("\n".join(regels) + "\n", encoding="utf-8")
    return f"{pad.name}: seriële console op {geraakt} opstartregel(s)"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    schijf = Path(sys.argv[1])
    if not schijf.is_dir():
        print(f"FOUT: {schijf} bestaat niet", file=sys.stderr)
        return 2

    kandidaten = [schijf / "boot" / "grub" / "grub.cfg",
                  schijf / "isolinux" / "isolinux.cfg",
                  schijf / "isolinux" / "live.cfg",
                  schijf / "isolinux" / "gtk.cfg"]
    gevonden = 0
    for pad in kandidaten:
        if not pad.is_file():
            continue
        gevonden += 1
        if "grub" in pad.name:
            for melding in menu_grub(pad):
                print(melding)
        elif pad.name == "isolinux.cfg":
            for melding in menu_isolinux(pad):
                print(melding)
        print(_voeg_serial_toe_in_cmdline(pad))
    if not gevonden:
        print("LET OP: geen opstartmenu gevonden om aan te passen", file=sys.stderr)
        return 1
    print(f"opstartmenu aangepast in {gevonden} bestand(en), wachttijd {WACHTTIJD} seconden")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
