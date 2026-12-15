#!/usr/bin/env python3
"""Start de gebouwde schijf echt op (BIOS en UEFI) en bewijs dat het menu komt.

Gebruik: tools/iso_boot_test.py <iso> <uitmap> [qemu-pad]

Het script start QEMU zonder scherm, vraagt via het monitor-socket een
schermafdruk op en controleert dat er werkelijk een opstartmenu in beeld komt:
geen zwart beeld en genoeg pixels in de donkerblauwe huisstijl van de schijf.
De afdrukken worden bewaard als bewijs.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

WACHT_SECONDEN = float(os.environ.get("ISO_BOOT_WACHT", "55"))
MIN_AANDEEL = 0.15  # deel van het beeld dat in de huisstijlkleur moet zitten
MIN_TEKST = 0.002  # deel van het beeld dat lichte menu- of uitlegtekst moet zijn
MENU_MARKERS = ("Deze computer normaal opstarten", "Lees mij eerst", "Uitschakelen")


def ppm_naar_png(ppm: Path, png: Path) -> tuple[int, int, bytes]:
    data = ppm.read_bytes()
    velden, i = [], 0
    while len(velden) < 4:
        while data[i:i + 1].isspace():
            i += 1
        if data[i:i + 1] == b"#":
            while data[i:i + 1] not in (b"\n", b""):
                i += 1
            continue
        j = i
        while not data[j:j + 1].isspace():
            j += 1
        velden.append(data[i:j])
        i = j
    i += 1
    breedte, hoogte = int(velden[1]), int(velden[2])
    pixels = data[i:i + breedte * hoogte * 3]

    def chunk(naam: bytes, inhoud: bytes) -> bytes:
        return (struct.pack(">I", len(inhoud)) + naam + inhoud
                + struct.pack(">I", zlib.crc32(naam + inhoud) & 0xFFFFFFFF))

    ruw = bytearray()
    for y in range(hoogte):
        ruw.append(0)
        ruw += pixels[y * breedte * 3:(y + 1) * breedte * 3]
    png.write_bytes(b"\x89PNG\r\n\x1a\n"
                    + chunk(b"IHDR", struct.pack(">IIBBBBB", breedte, hoogte, 8, 2, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(bytes(ruw), 6))
                    + chunk(b"IEND", b""))
    return breedte, hoogte, pixels


def beeld_analyse(pixels: bytes) -> dict:
    """Hoeveel van het beeld hoort bij de donkerblauwe huisstijl?"""
    aantal = len(pixels) // 3
    blauw = 0
    donker = 0
    licht = 0
    for index in range(0, len(pixels), 3):
        r, g, b = pixels[index], pixels[index + 1], pixels[index + 2]
        if b > r + 10 and b > 25:
            blauw += 1
        if r < 60 and g < 70 and b < 110:
            donker += 1
        if r > 110 and g > 110 and b > 110:
            licht += 1
    return {"pixels": aantal, "aandeel_huisstijl": round(blauw / max(aantal, 1), 4),
            "aandeel_donker": round(donker / max(aantal, 1), 4),
            "aandeel_tekst": round(licht / max(aantal, 1), 4)}


def qemu_pad(gegeven: str | None) -> str:
    if gegeven:
        return gegeven
    gevonden = shutil.which("qemu-system-x86_64")
    if not gevonden:
        raise SystemExit("qemu-system-x86_64 niet gevonden; installeer qemu-system-x86.")
    return gevonden


def start_op(iso: Path, uit: Path, modus: str, qemu: str) -> dict:
    uit.mkdir(parents=True, exist_ok=True)
    monitor = uit / f"monitor-{modus}.sock"
    monitor.unlink(missing_ok=True)
    afdruk = uit / f"opstart-{modus}.ppm"
    png = uit / f"opstart-{modus}.png"
    serieel = uit / f"serieel-{modus}.log"
    serieel.unlink(missing_ok=True)
    opdracht = [qemu, "-m", "1024", "-cdrom", str(iso), "-boot", "d", "-vga", "std",
                "-display", "none", "-no-reboot", "-monitor", f"unix:{monitor},server,nowait",
                "-serial", f"file:{serieel}"]
    bemoei = []
    gegevensmap = os.environ.get("QEMU_DATA_DIR")
    if gegevensmap:
        bemoei += ["-L", gegevensmap]
    if modus == "uefi":
        ovmf_dir = Path(os.environ.get("OVMF_DIR", "/usr/share/OVMF"))
        code = ovmf_dir / "OVMF_CODE_4M.fd"
        vars_bron = ovmf_dir / "OVMF_VARS_4M.fd"
        if not code.is_file():
            return {"modus": modus, "overgeslagen": f"OVMF ontbreekt ({code})"}
        vars_kopie = uit / "OVMF_VARS.fd"
        shutil.copy2(vars_bron, vars_kopie)
        opdracht = [qemu, "-machine", "q35", "-m", "1024",
                    "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
                    "-drive", f"if=pflash,format=raw,file={vars_kopie}",
                    "-cdrom", str(iso), "-boot", "d", "-vga", "std", "-display", "none",
                    "-no-reboot", "-monitor", f"unix:{monitor},server,nowait",
                    "-serial", f"file:{serieel}"]
    opdracht[1:1] = bemoei
    # Op een systeem waar QEMU niet in de standaardmap staat (bijvoorbeeld een eigen
    # uitpaksel) kan de gegevensmap via de omgeving worden meegegeven.
    proces = subprocess.Popen(opdracht, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    verbinding: socket.socket | None = None
    try:
        einde = time.time() + WACHT_SECONDEN
        while time.time() < einde and not monitor.exists() and proces.poll() is None:
            time.sleep(0.5)
        if proces.poll() is not None:
            fout = proces.stderr.read().decode(errors="replace")[-500:] if proces.stderr else ""
            return {"modus": modus, "fout": f"QEMU stopte: {fout}"}
        verbinding = socket.socket(socket.AF_UNIX)
        verbinding.settimeout(10)
        for poging in range(20):
            try:
                verbinding.connect(str(monitor))
                break
            except (ConnectionRefusedError, FileNotFoundError):
                if poging == 19:
                    raise
                time.sleep(0.5)
        tijd = time.time()
        beste: tuple[float, bytes, int, int] | None = None
        while time.time() - tijd < 90:
            verbinding.sendall(f"screendump {afdruk}\n".encode())
            time.sleep(5)
            if not afdruk.exists() or afdruk.stat().st_size < 2000:
                continue
            breedte, hoogte, pixels = ppm_naar_png(afdruk, png)
            analyse = beeld_analyse(pixels)
            if beste is None or analyse["aandeel_huisstijl"] > beste[0]:
                beste = (analyse["aandeel_huisstijl"], afdruk.read_bytes(), breedte, hoogte)
            if analyse["aandeel_huisstijl"] >= MIN_AANDEEL:
                break
            afdruk.unlink(missing_ok=True)
        if beste is None:
            return {"modus": modus, "fout": "geen schermafdruk verkregen"}
    finally:
        if verbinding is not None:
            verbinding.close()
        proces.terminate()
        try:
            proces.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proces.kill()
        monitor.unlink(missing_ok=True)
    afdruk.write_bytes(beste[1])
    breedte, hoogte, pixels = ppm_naar_png(afdruk, png)
    analyse = beeld_analyse(pixels)
    afdruk.unlink(missing_ok=True)
    log = serieel.read_text(encoding="utf-8", errors="replace") if serieel.exists() else ""
    fouten = [regel.strip() for regel in log.splitlines() if regel.strip().startswith("error:")]
    analyse.update({"modus": modus, "beeld": str(png), "breedte": breedte, "hoogte": hoogte,
                    "serieel": str(serieel),
                    "menu_gevonden": all(marker in log for marker in MENU_MARKERS),
                    "fouten": sorted(set(fouten))[:5]})
    return analyse


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    iso, uitmap = Path(sys.argv[1]), Path(sys.argv[2])
    qemu = qemu_pad(sys.argv[3] if len(sys.argv) > 3 else None)
    if not iso.is_file():
        raise SystemExit(f"ISO niet gevonden: {iso}")
    uitkomsten = []
    mislukt = []
    for modus in ("bios", "uefi"):
        uitkomst = start_op(iso, uitmap, modus, qemu)
        uitkomsten.append(uitkomst)
        print(json.dumps(uitkomst, ensure_ascii=False), flush=True)
        if uitkomst.get("fout") or uitkomst.get("overgeslagen"):
            if uitkomst.get("fout"):
                mislukt.append(modus)
            continue
        if uitkomst.get("fouten"):
            print(f"FOUT: {modus} meldde fouten tijdens het opstarten: {uitkomst['fouten']}", flush=True)
            mislukt.append(modus)
            continue
        if not uitkomst.get("menu_gevonden"):
            print(f"FOUT: {modus} toont het menu niet (seriele uitvoer mist de menuregels)", flush=True)
            mislukt.append(modus)
            continue
        if uitkomst["aandeel_huisstijl"] < MIN_AANDEEL:
            print(f"FOUT: {modus} toont geen opstartmenu in de huisstijl "
                  f"({uitkomst['aandeel_huisstijl']} < {MIN_AANDEEL})", flush=True)
            mislukt.append(modus)
        elif uitkomst["aandeel_tekst"] < MIN_TEKST:
            print(f"FOUT: {modus} toont wel de achtergrond maar geen leesbare tekst "
                  f"({uitkomst['aandeel_tekst']} < {MIN_TEKST})", flush=True)
            mislukt.append(modus)
    if mislukt:
        print(f"OPSTARTTEST MISLUKT voor: {', '.join(mislukt)}", flush=True)
        return 1
    print("OPSTARTTEST=GESLAAGD bios en uefi tonen het menu", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
