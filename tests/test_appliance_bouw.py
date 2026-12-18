"""Toets op de appliance-bouw: het bouwscript, het opstartmenu, de opstartproef en de pijplijn.

De appliance is de schijf waarmee een pc alleen de innamesoftware doet. Die schijf wordt in de
pijplijn gebouwd en daar ook echt opgestart; dat kan op deze machine niet (het ophalen van de
basis-schijf duurt hier uren en er is geen root). Wat hier wél te toetsen is, is getoetst:

* het bouwscript loopt taalkundig door de shell en noemt elke stap die er echt toe doet —
  en elk bestand dat het uit deploy/appliance/ op de schijf zet, bestaat ook werkelijk;
* het menu-gereedschap wordt op een nagemaakte schijfboom echt uitgevoerd: het zet de Nederlandse
  titels, de wachttijd en de seriële console, en laat de regels die het niet kent met rust;
* de opstartproef eist dat de software in beeld komt (licht scherm met de huisstijlkleur) en heeft
  zinnige drempels;
* de pijplijn bouwt de appliance ook, start hem op, en levert hem mee in de release — anders is het
  bouwen zinloos.

Wat hier niet te toetsen is (en dus in de echte pijplijn-uitvoering bewezen moet worden): dat de
Deze schijf werkelijk opstart tot in de software. Dat bewijs bestaat uit de schermafdrukken en de
seriële logboeken van de uitvoering.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WORTEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORTEL / "tools"))

BOUW = WORTEL / "tools" / "build_appliance_iso.sh"
MENU = WORTEL / "tools" / "appliance_menu.py"
PROEF = WORTEL / "tools" / "appliance_boot_test.py"
PAYLOAD = WORTEL / "deploy" / "appliance"
PIJPLIJN = WORTEL / ".github" / "workflows" / "build.yml"


def werkende_bash() -> str | None:
    """Het pad naar een bash die ook echt iets doet, of None (zie tests/test_appliance.py)."""
    pad = shutil.which("bash")
    if not pad:
        return None
    try:
        proef = subprocess.run([pad, "-c", "echo ok"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return pad if proef.returncode == 0 and "ok" in proef.stdout else None


class BouwscriptTest(unittest.TestCase):
    """Het script dat de schijf maakt."""

    def test_script_bestaat_en_loopt_door_de_shell(self):
        self.assertTrue(BOUW.is_file())
        inhoud = BOUW.read_text(encoding="utf-8")
        self.assertTrue(inhoud.startswith("#!"), "het bouwscript begint niet met een shebang-regel")
        self.assertNotIn("\r", inhoud, "het bouwscript bevat een carriage return (Windows-regeleinde)")
        if os.name != "nt":  # op Windows bestaat het uitvoerbaar-bit niet; de shebang zegt daar genoeg
            self.assertTrue(BOUW.stat().st_mode & 0o111, "het bouwscript moet uitvoerbaar zijn")
        if shutil.which("bash") is None:
            self.skipTest("geen bash op deze machine: alleen bestaan, shebang en regeleinden gecontroleerd")
        bash = werkende_bash()
        if bash is None:
            self.skipTest(
                "geen werkende bash op deze machine (op Windows is bash daar vaak het hulpje van "
                "Windows-Subsystem-for-Linux): alleen bestaan, shebang en regeleinden gecontroleerd"
            )
        uit = subprocess.run([bash, "-n", str(BOUW)], capture_output=True, text=True)
        self.assertEqual(uit.returncode, 0, uit.stderr)

    def test_alle_stappen_staan_er(self):
        tekst = BOUW.read_text(encoding="utf-8")
        for stap in ("BASIS_ISO", "SHA256SUMS", "xorriso -osirrox on", "unsquashfs", "mksquashfs",
                     "fetch_debian_packages.py", "--alles", "appliance_menu.py",
                     "grub-pc-bin", "boot_hybrid.img", "eltorito-alt-boot", "El Torito boot img :   1  BIOS",
                     "El Torito boot img :   2  UEFI"):
            with self.subTest(stap=stap):
                self.assertIn(stap, tekst, f"stap ontbreekt in het bouwscript: {stap}")

    def test_elk_bestand_uit_de_appliance_map_bestaat(self):
        """Een script dat een bestand op de schijf zet dat er niet is, faalt pas in de pijplijn."""
        tekst = BOUW.read_text(encoding="utf-8")
        genoemd = sorted(set(re.findall(r"deploy/appliance/([A-Za-z0-9_.-]+)", tekst)))
        self.assertGreaterEqual(len(genoemd), 6, f"te weinig appliance-bestanden genoemd: {genoemd}")
        for naam in genoemd:
            with self.subTest(bestand=naam):
                self.assertTrue((PAYLOAD / naam).is_file(), f"ontbreekt: deploy/appliance/{naam}")

    def test_de_app_wordt_zelf_ook_meegekopieerd(self):
        tekst = BOUW.read_text(encoding="utf-8")
        self.assertIn("/opt/werdens-media-ingest", tekst)
        self.assertIn("--exclude=./.git", tekst, "de git-geschiedenis hoort niet op de schijf")

    def test_het_systeem_wordt_van_root_gemaakt(self):
        """Zonder `-all-root` komt elk bestand in handen van de bouwer en valt het apparaat om.

        De bouw pakt het systeem uit als de gebruiker van de bouw (in de pijplijn nummer 1001) en pakt
        het daarna weer in. Zonder deze schakelaar worden alle bestanden eigendom van díe gebruiker, en
        dan verliest het setuid-programma `mount` zijn bevoegdheid. Het gevolg was een apparaat dat in
        de noodmodus viel met "must be superuser to use mount". Deze toets houdt de schakelaar én de
        controle erop vast.
        """
        tekst = BOUW.read_text(encoding="utf-8")
        self.assertIn("-all-root", tekst)
        self.assertIn("usr/bin/mount", tekst, "de bouw hoort de eigenaar van mount te controleren")
        self.assertIn("noodmodus", tekst)

    def test_het_toestandrapport_hangt_aan_de_noodmodus(self):
        """Het rapport hoort af te gaan als het systeem in de noodmodus staat, en niet eerder.

        Het hangt daarom aan emergency.target: bij een gezonde opstart merkt de gebruiker er niets van,
        en staat het apparaat wel in de noodmodus, dan vertelt het zelf op de seriële console wat er
        mis is. Dat is precies wat er bij het zoeken naar de huidige storing ontbrak.
        """
        tekst = BOUW.read_text(encoding="utf-8")
        self.assertIn("emergency.target.wants/appliance-toestand.service", tekst)
        dienst = (PAYLOAD / "appliance-toestand.service").read_text(encoding="utf-8")
        self.assertIn("WantedBy=emergency.target", dienst)
        self.assertIn("/usr/share/appliance/appliance-toestand.sh", dienst)
        script = (PAYLOAD / "appliance-toestand.sh").read_text(encoding="utf-8")
        self.assertIn("/dev/console", script, "het rapport moet op de console komen")
        self.assertIn("dmesg", script, "kernelmeldingen zijn nodig om een mountfout te vinden")


class MenuGereedschapTest(unittest.TestCase):
    """Het aanpassen van het opstartmenu, op een nagemaakte schijfboom."""

    def _maak_schijfboom(self, map_: Path) -> None:
        (map_ / "boot" / "grub").mkdir(parents=True)
        (map_ / "isolinux").mkdir(parents=True)
        (map_ / "boot" / "grub" / "grub.cfg").write_text(
            "set timeout=30\nset default=\"2\"\n"
            "menuentry 'Live system (amd64)' {\n"
            "  linux /live/vmlinuz boot=live components quiet splash\n"
            "  initrd /live/initrd.img\n"
            "}\n"
            "menuentry 'Live system (amd64 failsafe)' {\n"
            "  linux /live/vmlinuz boot=live components\n"
            "}\n", encoding="utf-8")
        (map_ / "isolinux" / "isolinux.cfg").write_text(
            "timeout 300\nlabel live\n  menu label ^Live system (amd64)\n"
            "  kernel /live/vmlinuz\n  append initrd=/live/initrd.img boot=live components\n",
            encoding="utf-8")

    def _draai(self, map_: Path) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(MENU), str(map_)],
                              capture_output=True, text=True)

    def test_menu_wordt_nederlands_kort_en_met_seriele_console(self):
        with tempfile.TemporaryDirectory() as tijdelijk:
            schijf = Path(tijdelijk)
            self._maak_schijfboom(schijf)
            uit = self._draai(schijf)
            self.assertEqual(uit.returncode, 0, uit.stderr + uit.stdout)

            grub = (schijf / "boot" / "grub" / "grub.cfg").read_text(encoding="utf-8")
            self.assertIn("set timeout=10", grub)
            self.assertIn('set default="0"', grub)
            self.assertIn("Start de innamesoftware", grub)
            self.assertNotIn("Live system", grub)
            self.assertIn("console=ttyS0,115200", grub)
            self.assertEqual(grub.count("console=ttyS0,115200"), 2, "elke live-regel moet meekrijgen")
            self.assertNotIn("quiet", grub, "een stille opstart is op zo'n apparaat niet te onderzoeken")
            self.assertNotIn(" splash", grub)
            self.assertIn("debug", grub, "de opstart hoort te vertellen wat hij doet")

            # De opstartbestanden en de rest van de regel blijven staan.
            self.assertIn("linux /live/vmlinuz boot=live components debug console=ttyS0,115200", grub)
            self.assertIn("initrd /live/initrd.img", grub)

            isolinux = (schijf / "isolinux" / "isolinux.cfg").read_text(encoding="utf-8")
            self.assertIn("timeout 100", isolinux)
            self.assertIn("menu label ^Start de innamesoftware", isolinux)
            self.assertIn("boot=live components debug console=ttyS0,115200", isolinux)

    def test_menu_krijgt_een_wachttijd_ook_als_die_er_niet_staat(self):
        """De UEFI-config van Debian heeft geen `set timeout`; zonder regel blijft het menu staan.

        Dat is één keer misgegaan in de pijplijn: de UEFI-kant bleef in het menu hangen tot de
        opstartproef afliep. Een apparaat zonder toetsenbord moet vanzelf starten, dus de regel
        wordt toegevoegd als hij ontbreekt.
        """
        with tempfile.TemporaryDirectory() as tijdelijk:
            schijf = Path(tijdelijk)
            self._maak_schijfboom(schijf)
            (schijf / "boot" / "grub" / "grub.cfg").write_text(
                "menuentry 'Live system (amd64)' {\n"
                "  linux /live/vmlinuz boot=live components\n"
                "}\n", encoding="utf-8")
            uit = self._draai(schijf)
            self.assertEqual(uit.returncode, 0, uit.stderr + uit.stdout)
            grub = (schijf / "boot" / "grub" / "grub.cfg").read_text(encoding="utf-8")
            self.assertIn("set timeout=10", grub)
            self.assertIn('set default="0"', grub)
            self.assertIn("wachttijd toegevoegd", uit.stdout)

    def test_een_onbekende_boom_geeft_een_melding_maar_geen_uitzondering(self):
        with tempfile.TemporaryDirectory() as tijdelijk:
            uit = self._draai(Path(tijdelijk))
            self.assertEqual(uit.returncode, 1)
            self.assertIn("geen opstartmenu", uit.stderr + uit.stdout)

    def test_zonder_argumenten_volgt_uitleg(self):
        uit = subprocess.run([sys.executable, str(MENU)], capture_output=True, text=True)
        self.assertEqual(uit.returncode, 2)
        self.assertIn("Gebruik", uit.stdout)


class OpstartproefTest(unittest.TestCase):
    """De proef die bewijst dat de software werkelijk in beeld komt."""

    def test_proef_bestaat_en_is_in_te_lezen(self):
        self.assertTrue(PROEF.is_file())
        uit = subprocess.run([sys.executable, "-c",
                              f"import sys; sys.path.insert(0, {str(PROEF.parent)!r});"
                              "import appliance_boot_test as p;"
                              "print(p.MIN_LICHT, p.MIN_MERK, p.KIOSK_MARKER, sep='|')"],
                             capture_output=True, text=True)
        self.assertEqual(uit.returncode, 0, uit.stderr)
        min_licht, min_merk, marker = uit.stdout.splitlines()[-1].split("|")
        self.assertTrue(0.2 < float(min_licht) < 0.9, "een zwarte console mag hier niet door komen")
        self.assertTrue(0 < float(min_merk) < 0.05, "de huisstijlkleur is maar een klein deel")
        self.assertIn("WERDENS KIOSK", marker)

    def test_proef_eist_bios_en_uefi(self):
        tekst = PROEF.read_text(encoding="utf-8")
        self.assertIn('for modus in ("bios", "uefi")', tekst)
        self.assertIn("APPLIANCE-OPSTARTTEST", tekst)


class PijplijnTest(unittest.TestCase):
    """De pijplijn moet de schijf bouwen, opstarten en meesturen."""

    def setUp(self):
        self.tekst = PIJPLIJN.read_text(encoding="utf-8")

    def test_de_pijplijn_maakt_en_probeert_de_appliance(self):
        self.assertIn("make-appliance-iso:", self.tekst)
        self.assertIn("tools/build_appliance_iso.sh", self.tekst)
        self.assertIn("tools/appliance_boot_test.py", self.tekst)
        self.assertIn("squashfs-tools", self.tekst, "unsquashfs/mksquashfs moeten er zijn")
        self.assertIn("ovmf", self.tekst, "zonder OVMF kan de UEFI-proef niet")

    def test_het_bewijs_van_de_proef_wordt_bewaard(self):
        self.assertIn("appliance-boot-screenshots", self.tekst)
        self.assertIn("appliance-*.png", self.tekst)
        self.assertIn("serieel-appliance-*.log", self.tekst)

    def test_de_schijf_wordt_meegestuurd_in_de_release(self):
        self.assertIn("appliance-release-file", self.tekst)
        self.assertIn("release-files/WerdensMediaMediaIngestAppliance.iso", self.tekst)
        self.assertIn("needs: [windows-build, make-iso, make-appliance-iso]", self.tekst)

    def test_het_bouwscript_van_de_schijf_heet_ook_zo_in_de_pijplijn(self):
        """De naam in de pijplijn moet bestaan; een typefout valt nu door de mand."""
        for pad in re.findall(r"tools/[a-z_]+\.(?:py|sh)", self.tekst):
            if pad.startswith("tools/build_appliance") or pad.startswith("tools/appliance"):
                with self.subTest(pad=pad):
                    self.assertTrue((WORTEL / pad).is_file(), f"pijplijn noemt een niet-bestaand bestand: {pad}")

    def test_geen_runner_context_in_de_env_van_een_hele_taak(self):
        """`${{ runner.* }}` mag alleen in een stap staan, niet in de env van een taak.

        Staat het er toch, dan weigert GitHub het hele werkstroombestand en start er geen enkele
        taak. Dat is precies één keer gebeurd en kostte een hele uitvoering; deze toets houdt dat
        dicht, naast de actionlint-controle vooraan in de pijplijn.
        """
        regels = self.tekst.splitlines()
        for nummer, regel in enumerate(regels, start=1):
            if regel.strip() != "env:" or len(regel) - len(regel.lstrip()) != 4:
                continue
            blok: list[str] = []
            for volgende in regels[nummer:]:
                if volgende.strip() and len(volgende) - len(volgende.lstrip()) <= 4:
                    break
                blok.append(volgende)
            with self.subTest(regel=nummer):
                self.assertNotIn("runner.", "\n".join(blok),
                                 "de runner-context hoort in een stap, niet in een taak-env")

    def test_de_pijplijn_controleert_zichzelf(self):
        self.assertIn("actionlint", self.tekst)

    def test_het_hybride_mbr_komt_van_grub(self):
        """isohdpfx.bin bestaat niet meer; het hybride MBR komt van grub-pc-bin (boot_hybrid.img).

        Zonder die code start de schijf wel op met BIOS en UEFI, maar is hij niet met een schijfkopie
        naar een USB-stick te schrijven — en dat is net waar de flight case op draait. In de pijplijn
        stopte xorriso hier met "Given path does not exist on disk" op het oude isohdpfx.bin.
        """
        inhoud = BOUW.read_text(encoding="utf-8")
        self.assertNotIn('isohybrid-mbr', inhoud,
                         "isohdpfx.bin staat niet op de Debian-schijf en niet meer in de pakketten")
        self.assertIn("grub-pc-bin", inhoud, "het hybride MBR hoort uit grub-pc-bin te komen")
        self.assertIn("--grub2-mbr", inhoud)
        self.assertIn("isohybrid-gpt-basdat", inhoud)
        self.assertIn("geen hybride MBR", inhoud, "er hoort een eerlijke terugval te zijn")
        self.assertIn("report_system_area", inhoud,
                      "of de schijf naar USB te schrijven is, hoort op de schijf zelf gecontroleerd te worden")

    def test_toetsen_draaien_ook_op_linux(self):
        """De syntaxis van de schijfbestanden moet op Linux gecontroleerd worden.

        Op Windows kan dat niet betrouwbaar: daar is ``bash`` vaak het hulpje van
        Windows-Subsystem-for-Linux, dat alles weigert. Zonder deze taak zou de shell-syntaxis in de
        hele pijplijn niet meer gecontroleerd worden en zou de schijf stuk kunnen zijn zonder dat
        iemand het merkt.
        """
        self.assertIn("toetsen-op-linux", self.tekst)
        blok = self.tekst.split("toetsen-op-linux", 1)[1]
        self.assertIn("runs-on: ubuntu-latest", blok)
        self.assertIn("unittest discover", blok)

    def test_de_som_van_de_basisschijf_wordt_met_een_exacte_naam_gezocht(self):
        """De som moet bij de regel van de schijf zelf gezocht worden, niet bij een buurregel.

        In SHA256SUMS van Debian staan vier regels die met dezelfde naam beginnen: de schijf zelf
        plus ``.contents``, ``.files`` en ``.packages``. Een gewone grep pakt de laatste en dan
        lijkt een goede schijf corrupt — dat is één keer gebeurd en kostte een hele uitvoering,
        vlak voordat de schijf gebouwd zou worden. Het uitvoerende bewijs staat in de toets
        hieronder, waar een shell werkt.
        """
        inhoud = BOUW.read_text(encoding="utf-8")
        self.assertIn('awk -v naam="$(basename "$BASIS_URL")"', inhoud,
                      "de som wordt niet meer met een exacte naam gezocht")
        self.assertNotIn('SHA256SUMS" | grep', inhoud,
                         "een gewone grep pakt de regels van .contents/.files/.packages")

    def test_de_keuring_pakt_de_som_van_de_schijf_zelf(self):
        """Dezelfde keuring, nu echt uitgevoerd op een lijst met vier gelijknamige regels."""
        if os.name == "nt":
            self.skipTest(
                "deze keuring draait in de pijplijn op Linux (daar wordt de schijf gebouwd). Op "
                "Windows zou de shell een Unix-pad naar de tijdelijke map nodig hebben, en dat "
                "maakt Python daar niet; de tekstcontrole hierboven draait er wel."
            )
        bash = werkende_bash()
        if bash is None:
            self.skipTest("geen werkende shell op deze machine; de tekst is hierboven al getoetst")
        with tempfile.TemporaryDirectory() as map_:
            sommen = Path(map_) / "SHA256SUMS"
            sommen.write_text(
                "aaaa1111  debian-live-13.8.0-amd64-standard.iso\n"
                "bbbb2222  debian-live-13.8.0-amd64-standard.iso.contents\n"
                "cccc3333  debian-live-13.8.0-amd64-standard.iso.files\n"
                "dddd4444  debian-live-13.8.0-amd64-standard.iso.packages\n",
                encoding="utf-8",
            )
            uit = subprocess.run(
                [bash, "-c",
                 "awk -v naam=debian-live-13.8.0-amd64-standard.iso "
                 "'{ n = $2; sub(/^\\*/, \"\", n); if (n == naam) { print $1; exit } }' "
                 + str(sommen)],
                capture_output=True, text=True,
            )
            self.assertEqual(uit.stdout.strip(), "aaaa1111",
                             "de keuring pakt niet de som van de schijf zelf")


class ApplianceBestandenTest(unittest.TestCase):
    """De inrichting op de schijf zelf."""

    def test_de_kiosk_start_de_app_met_volledig_scherm(self):
        start = (PAYLOAD / "kiosk-start.sh").read_text(encoding="utf-8")
        self.assertIn("--kiosk", start, "de kioskmodus van de app moet gebruikt worden")

    def test_het_scherm_start_onze_kiosk_en_geen_bureaublad(self):
        xinit = (PAYLOAD / "xinitrc").read_text(encoding="utf-8")
        self.assertIn("kiosk-start.sh", xinit)
        for bureaublad in ("xfce", "gnome", "kde", "plasma"):
            self.assertNotIn(bureaublad, xinit.lower(), "de appliance heeft geen bureaublad nodig")


if __name__ == "__main__":
    unittest.main()
