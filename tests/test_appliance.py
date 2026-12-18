"""Tests voor de appliance-bestanden onder deploy/appliance/.

Deze bestanden zetten een gewone pc om in een kiosk: hij start op in alleen de
innamesoftware, scherm vol, zonder bureaublad. De tests controleren de vorm van
de bestanden — dat ze bestaan, dat de shell-scripts zonder fouten door de
syntaxcontrole komen, dat de systemd- en udev-bestanden de juiste sleutels
bevatten en dat de kiosk-lus begrensd is. Ze draaien geen echt systeem en raken
geen netwerk aan.
"""
from __future__ import annotations

import fnmatch
import os
import re
import shutil
import stat
import subprocess
import tempfile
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
    "appliance-toestand.sh",
    "appliance-toestand.service",
    "99-werdens-media.rules",
    "LEESMIJ.TXT",
]

#: De shell-scripts die uitvoerbaar moeten zijn.
SCRIPTS = [
    "xinitrc",
    "kiosk-start.sh",
    "bash_profile",
    "mediamount.sh",
    "appliance-toestand.sh",
]


def werkende_bash() -> str | None:
    """Het pad naar een bash die ook echt iets doet, of None.

    Op Windows heet ``bash`` vaak het hulpje van Windows-Subsystem-for-Linux in System32, en dat
    hulpje weigert alles met een lege foutmelding; dan is eerlijk overslaan beter dan een mislukking
    die niets over de bestanden zegt. Op Linux, waar de schijf gebouwd en de shell gelezen wordt,
    draait deze toets ook — in de pijplijn, in de taak ``toetsen-op-linux``.
    """
    pad = shutil.which("bash")
    if not pad:
        return None
    try:
        proef = subprocess.run([pad, "-c", "echo ok"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return pad if proef.returncode == 0 and "ok" in proef.stdout else None


class BestandenTest(unittest.TestCase):
    def test_elk_appliance_bestand_heeft_de_regeleinden_vastgelegd(self) -> None:
        """Elk bestand onder deploy/appliance hoort onder een .gitattributes-regel met eol=lf te vallen.

        Zonder zo'n regel zet git bij het uitchecken op Windows carriage returns in het bestand, en de
        shell of systemd struikelt daarover. Dat is één keer misgegaan met een systemd-dienst: de toets
        viel om in de Windows-taak en dat kostte een hele pijplijnuitvoering. Deze toets merkt een
        vergeten bestand meteen, op elke machine.
        """
        regels = []
        for regel in (WORTEL / ".gitattributes").read_text(encoding="utf-8").splitlines():
            regel = regel.strip()
            if regel and not regel.startswith("#") and "eol=lf" in regel:
                regels.append(regel.split()[0])
        self.assertTrue(regels, ".gitattributes hoort regels met eol=lf te hebben")
        for pad in sorted(MAP.iterdir()):
            if not pad.is_file() or pad.name == ".gitkeep":
                continue
            patroon = f"deploy/appliance/{pad.name}"
            with self.subTest(bestand=pad.name):
                self.assertTrue(
                    any(fnmatch.fnmatch(patroon, regel) for regel in regels),
                    f"{patroon} valt onder geen enkele .gitattributes-regel met eol=lf")

    def test_alle_bestanden_bestaan_en_zijn_niet_leeg(self) -> None:
        for naam in BESTANDEN:
            pad = MAP / naam
            with self.subTest(bestand=naam):
                self.assertTrue(pad.is_file(), f"Ontbreekt: {pad}")
                self.assertGreater(pad.stat().st_size, 0, f"Leeg bestand: {pad}")


class SyntaxTest(unittest.TestCase):
    def test_bash_syntaxcontrole_loopt_zonder_fouten(self) -> None:
        bash = werkende_bash()
        if bash is None:
            self.skipTest(
                "geen werkende bash op deze machine (op Windows heet bash daar vaak het hulpje van "
                "Windows-Subsystem-for-Linux in System32, en dat weigert alles): de syntaxis wordt "
                "hier niet gecontroleerd. Op Linux — waar de schijf gebouwd en de shell gelezen "
                "wordt — draait precies deze toets in de pijplijn."
            )
        for naam in SCRIPTS:
            with self.subTest(bestand=naam):
                resultaat = subprocess.run(
                    [bash, "-n", str(MAP / naam)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(
                    resultaat.returncode, 0,
                    f"bash -n faalde op {naam}: {resultaat.stderr}",
                )

    def test_scripts_zijn_uitvoerbaar(self) -> None:
        """De shebang is de dragende toets; het uitvoerbaar-bit alleen waar dat bestaat.

        Op Windows kent het bestandssysteem geen uitvoerbaar-bit: een uitgepakte kloon geeft daar
        altijd 0o666, hoeveel goedheid er ook in de git-boom zit. Op de schijf zelf zet het
        bouwscript de rechten goed; hier wordt gecontroleerd wat overdraagbaar is — dat een script
        dat het systeem *start* met een shebang begint — en op een echt systeem ook de rechten.

        ``bash_profile`` is de uitzondering: dat bestand wordt door de shell *ingelezen* zodra er
        wordt ingelogd, nooit gestart, en heeft dus geen shebang nodig; een shebang erin zou zelfs
        misleiden. Voor dat bestand telt alleen de rechten op een systeem dat die kent.
        """
        for naam in SCRIPTS:
            with self.subTest(bestand=naam):
                inhoud = (MAP / naam).read_text(encoding="utf-8")
                if naam != "bash_profile":
                    self.assertTrue(inhoud.startswith("#!"), f"{naam} begint niet met een shebang-regel.")
                if os.name == "nt":
                    continue
                mode = stat.S_IMODE((MAP / naam).stat().st_mode)
                self.assertEqual(
                    mode, 0o755,
                    f"{naam} heeft mode {oct(mode)}; verwacht 0o755.",
                )

    def test_geen_windows_regeleinden_in_de_schijfbestanden(self) -> None:
        """Een carriage return maakt een shell-script op de schijf onbruikbaar.

        Op Windows uitgepakt zou de shell op ``\\r`` struikelen; daarom staan deze bestanden in
        ``.gitattributes`` op regeleinden met alleen een nieuwe regel. Deze toets houdt dat dicht,
        ook als iemand zo'n bestand ooit met een Windows-editor aanpast.
        """
        for naam in BESTANDEN:
            with self.subTest(bestand=naam):
                ruw = (MAP / naam).read_bytes()
                self.assertNotIn(b"\r", ruw, f"{naam} bevat een carriage return (Windows-regeleinde).")

    def test_een_bash_die_weigert_telt_niet_mee(self) -> None:
        """Een bash die alles weigert mag geen mislukking geven, maar eerlijk overslaan.

        Op Windows is ``bash`` vaak het hulpje van Windows-Subsystem-for-Linux in System32: dat
        hulpje weigert elk commando met een lege foutmelding. Zo'n bash telt hier niet mee als
        werkende controle; deze toets bewijst dat de keuring dat doorheeft.
        """
        if os.name == "nt":
            self.skipTest(
                "deze proef werkt met een nagemaakt shell-script; Windows voert zo'n bestand niet uit "
                "en zoekt in PATH alleen uitvoerbare bestanden, dus de proef zegt daar niets"
            )
        with tempfile.TemporaryDirectory() as map_:
            nep = Path(map_) / "bash"
            nep.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            nep.chmod(0o755)
            oud = os.environ.get("PATH", "")
            os.environ["PATH"] = map_ + os.pathsep + oud
            try:
                self.assertIsNone(werkende_bash())
            finally:
                os.environ["PATH"] = oud
            # En met een bash die wél antwoordt, komt er ook echt een pad uit.
            goed = Path(map_) / "bash"
            goed.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
            goed.chmod(0o755)
            os.environ["PATH"] = map_ + os.pathsep + oud
            try:
                self.assertEqual(werkende_bash(), str(goed))
            finally:
                os.environ["PATH"] = oud


class KioskLusUitvoeringTest(unittest.TestCase):
    """De kiosk-lus echt laten lopen, met een nagemaakt programma in plaats van de software.

    De tekst van het script is aardig, maar wat telt is of de lus zich aan zijn eigen regels houdt:
    een programma dat meteen stopt wordt hooguit drie keer geprobeerd, daarna stopt de kiosk met
    een leesbare melding in plaats van te blijven proberen, en het logboek noemt de afsluitcode van
    het programma (zonder dat cijfer is een storing niet te herleiden).
    """

    def test_een_programma_dat_meteen_stopt_wordt_drie_keer_geprobeerd(self) -> None:
        if os.name == "nt":
            self.skipTest("deze proef laat een shell-script lopen; op Windows is er geen bruikbare sh")
        with tempfile.TemporaryDirectory() as map_:
            huis = Path(map_)
            (huis / "nep.py").write_text("import sys\nsys.exit(3)\n", encoding="utf-8")
            script = (MAP / "kiosk-start.sh").read_text(encoding="utf-8")
            script = re.sub(
                r"^PROGRAMMA=.*$", f'PROGRAMMA="{huis / "nep.py"}"', script, count=1, flags=re.MULTILINE
            )
            proef = huis / "kiosk.sh"
            proef.write_text(script, encoding="utf-8")
            uit = subprocess.run(
                ["sh", str(proef)],
                capture_output=True,
                text=True,
                env={**os.environ, "HOME": str(huis)},
                timeout=120,
            )
            logboek = (huis / "werdens-kiosk.log").read_text(encoding="utf-8")
            self.assertEqual(logboek.count("wordt gestart (poging"), 3, f"verwacht drie pogingen:\n{logboek}")
            self.assertIn("afsluitcode 3", logboek, "de afsluitcode van het programma hoort in het logboek")
            self.assertIn("Gestopt met herstarten", logboek)
            self.assertEqual(uit.returncode, 0)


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
