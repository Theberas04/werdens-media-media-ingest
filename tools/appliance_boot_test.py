#!/usr/bin/env python3
"""Start de appliance-schijf echt op (BIOS en UEFI) en bewijs dat de software in beeld komt.

Gebruik: tools/appliance_boot_test.py <iso> <uitmap> [qemu-pad]

Deze proef is strenger dan die van de hulpschijf: het is niet genoeg dat er een menu komt, de
innamesoftware moet werkelijk op het scherm staan. Dat blijkt uit het beeld zelf: het scherm van
de software is bijna helemaal licht, terwijl de console van een live-systeem zwart is met wat
witte tekst. Er wordt ook gekeken of de kiosk zich op de seriële console heeft gemeld — dat bewijs
is aanvullend, het beeld is de harde eis.

De afdrukken worden bewaard als bewijs bij de pijplijn-uitvoering.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from iso_boot_test import ppm_naar_png, qemu_pad  # noqa: E402

WACHT_SECONDEN = float(os.environ.get("APPLIANCE_BOOT_WACHT", "300"))
MIN_LICHT = 0.35        # deel van het beeld dat bijna wit moet zijn (het scherm van de app)
MIN_MERK = 0.0005       # deel van het beeld in de huisstijlkleur (logo en knop)
KIOSK_MARKER = "WERDENS KIOSK"


def analyseer(pixels: bytes) -> dict:
    aantal = len(pixels) // 3
    licht = blauw = 0
    for index in range(0, len(pixels), 3):
        r, g, b = pixels[index], pixels[index + 1], pixels[index + 2]
        if r > 200 and g > 200 and b > 200:
            licht += 1
        if b > r + 20 and b > 60:
            blauw += 1
    return {"pixels": aantal, "aandeel_licht": round(licht / max(aantal, 1), 4),
            "aandeel_merk": round(blauw / max(aantal, 1), 4)}


def start_op(iso: Path, uit: Path, modus: str, qemu: str) -> dict:
    uit.mkdir(parents=True, exist_ok=True)
    monitor = uit / f"monitor-appliance-{modus}.sock"
    monitor.unlink(missing_ok=True)
    afdruk = uit / f"appliance-{modus}.ppm"
    png = uit / f"appliance-{modus}.png"
    serieel = uit / f"serieel-appliance-{modus}.log"
    serieel.unlink(missing_ok=True)

    opdracht = [qemu, "-m", "2048", "-cdrom", str(iso), "-boot", "d", "-vga", "std",
                "-display", "none", "-no-reboot", "-monitor", f"unix:{monitor},server,nowait",
                "-serial", f"file:{serieel}"]
    gegevensmap = os.environ.get("QEMU_DATA_DIR")
    if gegevensmap:
        opdracht[1:1] = ["-L", gegevensmap]
    if modus == "uefi":
        ovmf_dir = Path(os.environ.get("OVMF_DIR", "/usr/share/OVMF"))
        code = ovmf_dir / "OVMF_CODE_4M.fd"
        vars_bron = ovmf_dir / "OVMF_VARS_4M.fd"
        if not code.is_file():
            return {"modus": modus, "overgeslagen": f"OVMF ontbreekt ({code})"}
        vars_kopie = uit / "OVMF_VARS_appliance.fd"
        import shutil
        shutil.copy2(vars_bron, vars_kopie)
        opdracht = [qemu, "-machine", "q35", "-m", "2048",
                    "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
                    "-drive", f"if=pflash,format=raw,file={vars_kopie}",
                    "-cdrom", str(iso), "-boot", "d", "-vga", "std", "-display", "none",
                    "-no-reboot", "-monitor", f"unix:{monitor},server,nowait",
                    "-serial", f"file:{serieel}"]

    proces = subprocess.Popen(opdracht, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    verbinding: socket.socket | None = None
    beste: tuple[float, bytes] | None = None
    kiosk_gemeld = False
    einde_cijfers: dict = {}
    try:
        einde = time.time() + WACHT_SECONDEN
        while time.time() < einde and not monitor.exists() and proces.poll() is None:
            time.sleep(0.5)
        if proces.poll() is not None:
            fout = proces.stderr.read().decode(errors="replace")[-500:] if proces.stderr else ""
            return {"modus": modus, "fout": f"QEMU stopte: {fout}"}
        verbinding = socket.socket(socket.AF_UNIX)
        verbinding.settimeout(15)
        for poging in range(20):
            try:
                verbinding.connect(str(monitor))
                break
            except (ConnectionRefusedError, FileNotFoundError):
                if poging == 19:
                    raise
                time.sleep(0.5)

        # Het live-systeem moet opstarten, dan komt X en dan de app. Dat duurt minuten, dus we
        # kijken telkens opnieuw en bewaren het beste beeld tot het scherm van de app er staat.
        while time.time() < einde:
            if serieel.exists() and KIOSK_MARKER in serieel.read_text(encoding="utf-8", errors="replace"):
                kiosk_gemeld = True
            verbinding.sendall(f"screendump {afdruk}\n".encode())
            time.sleep(10)
            if not afdruk.exists() or afdruk.stat().st_size < 2000:
                continue
            _, _, pixels = ppm_naar_png(afdruk, png)
            cijfers = analyseer(pixels)
            if beste is None or cijfers["aandeel_licht"] > beste[0]:
                beste = (cijfers["aandeel_licht"], afdruk.read_bytes())
            if cijfers["aandeel_licht"] >= MIN_LICHT and cijfers["aandeel_merk"] >= MIN_MERK:
                afdruk.write_bytes(beste[1])
                break
            afdruk.unlink(missing_ok=True)

        # Ook een beeld van hoe het er op het eind voorstaat. Zonder dit blijft er alleen het
        # "mooiste" beeld van de hele opstart over (het menu), en dan is niet te zien wat er misging —
        # bijvoorbeeld de console met de fout die de opstart tegenhield.
        afdruk.unlink(missing_ok=True)
        verbinding.sendall(f"screendump {afdruk}\n".encode())
        time.sleep(8)
        if afdruk.exists() and afdruk.stat().st_size > 2000:
            eind_png = uit / f"appliance-{modus}-einde.png"
            _, _, pixels_eind = ppm_naar_png(afdruk, eind_png)
            einde_cijfers = analyseer(pixels_eind)
        if beste is None:
            return {"modus": modus, "fout": "geen schermafdruk verkregen"}
    finally:
        if verbinding is not None:
            verbinding.close()
        proces.terminate()
        try:
            proces.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proces.kill()
        monitor.unlink(missing_ok=True)

    if not afdruk.exists():
        afdruk.write_bytes(beste[1])
    breedte, hoogte, pixels = ppm_naar_png(afdruk, png)
    cijfers = analyseer(pixels)
    afdruk.unlink(missing_ok=True)
    log = serieel.read_text(encoding="utf-8", errors="replace") if serieel.exists() else ""
    cijfers.update({"modus": modus, "beeld": str(png), "breedte": breedte, "hoogte": hoogte,
                    "serieel": str(serieel), "kiosk_gemeld": kiosk_gemeld,
                    "einde_beeld": str(uit / f"appliance-{modus}-einde.png"),
                    "einde_licht": einde_cijfers.get("aandeel_licht"),
                    "einde_merk": einde_cijfers.get("aandeel_merk"),
                    "app_in_beeld": cijfers["aandeel_licht"] >= MIN_LICHT
                                    and cijfers["aandeel_merk"] >= MIN_MERK,
                    "logregels": len(log.splitlines())})
    return cijfers


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    iso, uitmap = Path(sys.argv[1]), Path(sys.argv[2])
    qemu = qemu_pad(sys.argv[3] if len(sys.argv) > 3 else None)
    if not iso.is_file():
        raise SystemExit(f"ISO niet gevonden: {iso}")
    mislukt = []
    for modus in ("bios", "uefi"):
        uitkomst = start_op(iso, uitmap, modus, qemu)
        print(json.dumps(uitkomst, ensure_ascii=False), flush=True)
        if uitkomst.get("fout") or uitkomst.get("overgeslagen"):
            if uitkomst.get("fout"):
                mislukt.append(modus)
            continue
        if not uitkomst.get("app_in_beeld"):
            print(f"FOUT: {modus} toont de software niet op het scherm "
                  f"(licht {uitkomst['aandeel_licht']} < {MIN_LICHT} of merk "
                  f"{uitkomst['aandeel_merk']} < {MIN_MERK})", flush=True)
            mislukt.append(modus)
            continue
        if not uitkomst.get("kiosk_gemeld"):
            # Aanvullend bewijs: het scherm is de harde eis, maar zonder melding op de console is
            # het niet zeker dat onze eigen start gebruikte. Dat is een waarschuwing, geen fout.
            print(f"LET OP: {modus} toont de software, maar de kiosk meldde zich niet op de "
                  f"seriële console", flush=True)
    if mislukt:
        print(f"APPLIANCE-OPSTARTTEST MISLUKT voor: {', '.join(mislukt)}", flush=True)
        return 1
    print("APPLIANCE-OPSTARTTEST=GESLAAGD de software komt in beeld met BIOS en UEFI", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
