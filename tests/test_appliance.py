"""Tests voor de appliance-bestanden onder deploy/appliance/.

Deze bestanden zetten een gewone pc om in een kiosk: hij start op in alleen de
innamesoftware, scherm vol, zonder bureaublad. De tests controleren de vorm van
de bestanden — dat ze bestaan, dat de shell-scripts zonder fouten door de
syntaxcontrole komen, dat de systemd- en udev-bestanden de juiste sleutels
bevatten en dat de kiosk-lus begrensd is. Ze draaien geen echt systeem en raken
geen netwerk aan.
"""
from __future__ import annotations

import re
import stat
import subprocess
import unittest
from pathlib import Path

WORTEL = Path(__file__).resolve().parents[1]
MAP = WORTEL / "deploy" / "appliance"

#: Alle bestanden die de appliance nodig heeft.
BESTANDEN = [
    "xinitrc",
    "kiosk-start.sh",
    "bash_profile",
    "autologin.conf",
    "mediamount.sh",
    "mediamount.service",
    "99-werdens-media.rules",
    "LEESMIJ.TXT",
]

#: De shell-scripts die uitvoerbaar moeten zijn.
SCRIPTS = [
    "xinitrc",
    "kiosk-start.sh",
    "bash_profile",
    "mediamount.sh",
]


class BestandenTest(unittest.TestCase):
    def test_alle_bestanden_bestaan_en_zijn_niet_leeg(self) -> None:
        for naam in BESTANDEN:
            pad = MAP / naam
            with self.subTest(bestand=naam):
                self.assertTrue(pad.is_file(), f"Ontbreekt: {pad}")
                self.assertGreater(pad.stat().st_size, 0, f"Leeg bestand: {pad}")


class SyntaxTest(unittest.TestCase):
    def test_bash_syntaxcontrole_loopt_zonder_fouten(self) -> None:
        for naam in SCRIPTS:
            with self.subTest(bestand=naam):
                resultaat = subprocess.run(
                    ["bash", "-n", str(MAP / naam)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(
                    resultaat.returncode, 0,
                    f"bash -n faalde op {naam}: {resultaat.stderr}",
                )

    def test_scripts_zijn_uitvoerbaar(self) -> None:
        for naam in SCRIPTS:
            with self.subTest(bestand=naam):
                mode = stat.S_IMODE((MAP / naam).stat().st_mode)
                self.assertEqual(
                    mode, 0o755,
                    f"{naam} heeft mode {oct(mode)}; verwacht 0o755.",
                )


class SystemdTest(unittest.TestCase):
    def test_service_bevat_type_en_execstart(self) -> None:
        tekst = (MAP / "mediamount.service").read_text(encoding="utf-8")
        self.assertIn("Type=", tekst, "mediamount.service mist de sleutel Type.")
        self.assertIn("ExecStart=", tekst, "mediamount.service mist de sleutel ExecStart.")

    def test_autologin_bevat_execstart(self) -> None:
        tekst = (MAP / "autologin.conf").read_text(encoding="utf-8")
        self.assertIn(
            "ExecStart=", tekst, "autologin.conf mist de sleutel ExecStart."
        )
        self.assertIn("[Service]", tekst, "autologin.conf mist het kopje [Service].")


class UdevTest(unittest.TestCase):
    def test_udev_regel_bevat_de_juiste_velden(self) -> None:
        tekst = (MAP / "99-werdens-media.rules").read_text(encoding="utf-8")
        self.assertIn('SUBSYSTEM=="block"', tekst, "udev-regel mist SUBSYSTEM.")
        self.assertIn('ENV{DEVTYPE}=="partition"', tekst, "udev-regel mist DEVTYPE.")
        self.assertTrue(
            "RUN" in tekst or "SYSTEMD_WANTS" in tekst,
            "udev-regel mist zowel RUN als SYSTEMD_WANTS.",
        )


class LeesmijTest(unittest.TestCase):
    def test_leesmij_noemt_de_onderhoudstoetsen_en_het_schijflabel(self) -> None:
        tekst = (MAP / "LEESMIJ.TXT").read_text(encoding="utf-8")
        self.assertIn("Ctrl+Alt+F2", tekst, "LEESMIJ noemt Ctrl+Alt+F2 niet.")
        self.assertIn("WMEDI", tekst, "LEESMIJ noemt het schijflabel WMEDI niet.")


class KioskLusTest(unittest.TestCase):
    def test_kiosk_start_kent_maximaal_drie_herstarts(self) -> None:
        tekst = (MAP / "kiosk-start.sh").read_text(encoding="utf-8")
        # De grens staat in een variabele met het getal 3.
        self.assertRegex(
            tekst, r"MAX_HERSTARTS\s*=\s*3",
            "kiosk-start.sh zet het maximum aantal herstarts niet op 3.",
        )
        # Die variabele wordt ook echt gebruikt als grens in de lus.
        self.assertIn(
            "$MAX_HERSTARTS", tekst,
            "kiosk-start.sh gebruikt de herstartgrens niet in de lus.",
        )
        # Geen oneindige lus: er moet een lus zijn én een uitweg met break.
        self.assertIn("while", tekst, "kiosk-start.sh mist de herstart-lus.")
        self.assertIn("break", tekst, "kiosk-start.sh mist een uitweg uit de lus.")


if __name__ == "__main__":
    unittest.main()
