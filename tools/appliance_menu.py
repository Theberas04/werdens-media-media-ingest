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


def _zorg_voor_instelling(pad: Path, naam: str, waarde: str, uitleg: str) -> str:
    """Zorgt dat een `set <naam>=<waarde>`-regel in de GRUB-config staat, ook als die er niet is.

    De UEFI-config van de Debian-live-schijf heeft geen `set timeout`-regel. Zonder die regel blijft
    het menu staan tot iemand op een toets drukt — en in de flight case zit niemand achter het
    toetsenbord. En zonder `set default` naar de eerste regel start een onbeheerde pc misschien de
    installatie in plaats van onze software. Staat zo'n regel er niet, dan zetten we hem bovenaan;
    staat hij er wel, dan krijgt hij onze waarde.
    """
    tekst = pad.read_text(encoding="utf-8", errors="replace")
    patroon = re.compile(rf"^\s*set\s+{naam}=.*$", re.M)
    if patroon.search(tekst):
        tekst = patroon.sub(f"set {naam}={waarde}", tekst)
        melding = f"{pad.name}: {uitleg} op {waarde} gezet"
    else:
        tekst = f"set {naam}={waarde}\n" + tekst
        melding = f"{pad.name}: {uitleg} toegevoegd ({waarde}, er stond er geen)"
    pad.write_text(tekst, encoding="utf-8")
    return melding


def _startregel_schoon(regel: str) -> str:
    """Haalt `quiet` en `splash` uit de opstartregel en zet `debug` erbij.

    Op een apparaat dat je niet ziet is een stille opstart een gok: als er iets misgaat, staat er
    niets in het logboek en is de storing niet te vinden. Met `debug` vertelt het opstartsysteem wat
    het doet, en dat is precies wat de opstartproef in de pijplijn leest.
    """
    delen = [deel for deel in regel.split() if deel not in ("quiet", "splash", "loglevel=0")]
    if "debug" not in delen:
        delen.append("debug")
    return " ".join(delen)


def menu_grub(pad: Path) -> list[str]:
    meldingen = _vervang_in_bestand(pad, [
        (r"""menuentry ['"]Live system \(amd64\)['"]""", f'menuentry "{TITEL_LIVE}"'),
        (r"""menuentry ['"]Live system \(amd64 failsafe\)['"]""", f'menuentry "{TITEL_FAILSAFE}"'),
        (r"""menuentry ['"](?:Install|Debian installer)['"]""", f'menuentry "{TITEL_INSTALLER}"'),
    ])
    meldingen.append(_zorg_voor_instelling(pad, "timeout", str(WACHTTIJD), "wachttijd"))
    meldingen.append(_zorg_voor_instelling(pad, "default", '"0"', "standaardkeuze"))
    return meldingen


def menu_isolinux(pad: Path) -> list[str]:
    """Alleen de teksten en de wachttijd van het isolinux-menu.

    De opstartregel zelf wordt niet hier aangepast maar door ``_voeg_serial_toe_in_cmdline``: dat is
    één plek die zowel de console toevoegt als `quiet`/`splash` opruimt en `debug` erbij zet. Toen
    dat hier ook gebeurde, werd die tweede stap overgeslagen.
    """
    return _vervang_in_bestand(pad, [
        (r"^\s*timeout \d+\s*$", f"timeout {WACHTTIJD * 10}"),
        (r"^(\s*menu label \^?)Live system \(amd64\)$", rf"\g<1>{TITEL_LIVE}"),
        (r"^(\s*menu label \^?)Live system \(amd64 failsafe\)$", rf"\g<1>{TITEL_FAILSAFE}"),
        (r"^(\s*menu label \^?)(?:Install|Debian installer)$", rf"\g<1>{TITEL_INSTALLER}"),
    ])


def _voeg_serial_toe_in_cmdline(pad: Path) -> str:
    """Zet de seriële console op elke opstartregel die het live-systeem start."""
    tekst = pad.read_text(encoding="utf-8", errors="replace")
    regels = tekst.splitlines()
    geraakt = 0
    for i, regel in enumerate(regels):
        if "boot=live" in regel and SERIELE_CONSOLE not in regel:
            regel = _startregel_schoon(regel)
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
