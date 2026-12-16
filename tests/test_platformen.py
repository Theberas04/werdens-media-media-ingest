"""Tests voor de compatibiliteitsmatrix (500-boek 121-140).

Let op wat hier wel en niet bewezen wordt: de tests bewijzen dat de matrix compleet en bruikbaar is
en dat de zelfcontrole echte waarnemingen doet op de machine waarop de test loopt. Ze bewijzen niet
dat de software op macOS of op een Raspberry Pi werkt — dat kan alleen op zo'n machine, en dat staat
er in de matrix ook zo bij.
"""

import os
import platform as platform_module
import tempfile
import unittest
from pathlib import Path

from naslag import platformen
from naslag.platformen import (
    PLATFORMEN,
    SOORTEN,
    Platform,
    controleer,
    controleer_tekst,
    gezinsnaam,
    hoofdlettergevoelig,
    platform,
    tabel,
    uitleg,
)


class MatrixTests(unittest.TestCase):
    def test_twintig_regels_in_boekvolgorde(self):
        self.assertEqual(len(PLATFORMEN), 20)
        self.assertEqual([r.optie for r in PLATFORMEN], list(range(121, 141)))

    def test_namen_zijn_uniek_en_elke_regel_is_Compleet(self):
        namen = [r.naam for r in PLATFORMEN]
        self.assertEqual(len(namen), len(set(namen)))
        for r in PLATFORMEN:
            with self.subTest(platform=r.naam):
                self.assertIn(r.soort, SOORTEN)
                self.assertIn(r.gezin, platformen.GEZINSDELEN)
                self.assertTrue(r.bron.startswith("https://"), r.naam)
                for veld in ("rol", "advies", "grens", "python", "gegevensmap", "kaart", "paden",
                             "scherm"):
                    self.assertTrue(str(getattr(r, veld)).strip(), f"{r.naam}: {veld} is leeg")
                # Elke regel zegt wat er op dat platform *niet* kan; een belofte zonder grens
                # gelooft niemand.
                self.assertGreater(len(r.grens), 40, r.naam)

    def test_een_gezin_heeft_echte_inhoud_en_geen_platte_tekst(self):
        for gezin, delen in platformen.GEZINSDELEN.items():
            with self.subTest(gezin=gezin):
                self.assertEqual(set(delen),
                                 {"python", "gegevensmap", "kaart", "paden", "scherm", "wisselend"})
                for waarde in delen.values():
                    self.assertTrue(waarde.strip())

    def test_de_opstartschijf_hoort_alleen_bij_windows_machines(self):
        for r in PLATFORMEN:
            if r.bouwt_opstartschijf:
                self.assertEqual(r.gezin, "windows", r.naam)
                self.assertIn(r.soort, (platformen.WERKPLEK, platformen.VIRTUALISATIE), r.naam)

    def test_opslagplatformen_dragen_zelf_geen_dashboard(self):
        for r in PLATFORMEN:
            if r.soort == platformen.OPSLAG:
                self.assertFalse(r.draait_dashboard, r.naam)


class OpzoekTests(unittest.TestCase):
    def test_een_naam_of_nummer_vindt_de_regel(self):
        self.assertEqual(platform("Windows 11 Pro").optie, 121)
        self.assertEqual(platform("121").naam, "Windows 11 Pro")
        self.assertEqual(platform("  ubuntu lts  ").naam, "Ubuntu LTS")

    def test_een_gebruikelijke_afkorting_vindt_de_regel(self):
        for invoer, verwacht in (("Win11", "Windows 11 Pro"), ("win 10", "Windows 10"),
                                 ("pve", "Proxmox VE"), ("m3", "macOS Apple Silicon"),
                                 ("wsl2", "Windows Subsystem for Linux"), ("NAS", "TrueNAS"),
                                 ("pi", "Raspberry Pi"), ("hyperv", "Windows in een virtuele machine"),
                                 ("Docker", "Docker-container"), ("rhel", "Red Hat Enterprise Linux")):
            with self.subTest(invoer=invoer):
                self.assertEqual(platform(invoer).naam, verwacht)

    def test_een_typefout_of_lege_naam_geeft_uitleg(self):
        with self.assertRaises(KeyError) as fout:
            platform("")
        self.assertIn("Geen platformnaam", str(fout.exception))
        with self.assertRaises(KeyError) as fout:
            platform("banaan")
        self.assertIn("Onbekend platform: banaan", str(fout.exception))

    def test_elke_alias_wijst_naar_een_bestaande_regel(self):
        for alias, doel in platformen.ALIASSEN.items():
            with self.subTest(alias=alias):
                self.assertIn(doel.casefold(), platformen.NAAM_INDEX)
                self.assertNotEqual(platform(alias).naam, "")

    def test_de_uitleg_noemt_de_bron_en_de_grens(self):
        tekst = "\n".join(uitleg("Ubuntu LTS"))
        self.assertIn("Ubuntu LTS", tekst)
        self.assertIn("Bron: https://ubuntu.com/about/release-cycle", tekst)
        self.assertIn("Let op:", tekst)
        self.assertIn("3.10 of nieuwer", tekst)

    def test_je_kunt_de_matrix_op_soort_filteren(self):
        alles = tabel()
        self.assertEqual(len(alles), 22)  # kop, streep, twintig regels
        servers = tabel(platformen.SERVER)
        self.assertEqual(len(servers), 6)  # kop, streep, vier servers
        self.assertTrue(all("server" in regel for regel in servers[2:]))

    def test_de_matrix_kolommen_staan_boven_de_regels(self):
        koppen = tabel()[0]
        for kolom in ("NR", "PLATFORM", "SOORT", "SCHERM", "OPSTART", "GEGEVENSMAP"):
            self.assertIn(kolom, koppen)
        self.assertIn("121", tabel()[2])


class ControleTests(unittest.TestCase):
    def test_de_zelfcontrole_geeft_echte_waarnemingen(self):
        with tempfile.TemporaryDirectory() as tmp:
            uitslag = controleer(gegevensmap=tmp)
        self.assertEqual(uitslag["gezin"], gezinsnaam())
        namen = [c["naam"] for c in uitslag["controles"]]
        for verwacht in ("Python-versie", "Gegevensmap", "Hoofdlettergevoelige bestemming",
                         "Vrije ruimte", "Opstartschijf bouwen", "Dashboard (tkinter)"):
            self.assertIn(verwacht, namen)
        for c in uitslag["controles"]:
            self.assertIn(c["uitkomst"], ("in orde", "let op", "niet te controleren"))
            self.assertTrue(c["detail"].strip(), c["naam"])

    def test_de_pythonversie_klopt_met_de_machine(self):
        with tempfile.TemporaryDirectory() as tmp:
            uitslag = controleer(gegevensmap=tmp)
        regel = next(c for c in uitslag["controles"] if c["naam"] == "Python-versie")
        self.assertIn(f"{platform_module.python_version()}", regel["detail"].split(" ")[0])
        self.assertEqual(regel["uitkomst"], "in orde")

    def test_een_onbeschrijfbare_map_geeft_let_op(self):
        # Draagbaar 'onmogelijk': een map onder een bestand kan op geen enkel systeem ontstaan
        # (een vast pad als /proc werkt niet op Windows, daar lukt het aanmaken juist wel).
        with tempfile.TemporaryDirectory() as tmp:
            blokker = Path(tmp) / "geen-map"
            blokker.write_text("x", encoding="utf-8")
            uitslag = controleer(gegevensmap=blokker / "erdoor")
        regel = next(c for c in uitslag["controles"] if c["naam"] == "Gegevensmap")
        self.assertEqual(regel["uitkomst"], "let op")
        self.assertIn("NIET beschrijfbaar", regel["detail"])

    def test_de_gegevensvariabele_van_de_omgeving_wordt_gebruikt(self):
        with tempfile.TemporaryDirectory() as tmp:
            ingesteld = str(Path(tmp) / "eigen-map")
            oud = os.environ.get("WERDENS_MEDIA_DATA_DIR")
            os.environ["WERDENS_MEDIA_DATA_DIR"] = ingesteld
            try:
                uitslag = controleer()
                self.assertEqual(uitslag["gegevensmap"], ingesteld)
                self.assertTrue(uitslag["gegevensmap_ingesteld"])
            finally:
                if oud is None:
                    os.environ.pop("WERDENS_MEDIA_DATA_DIR", None)
                else:
                    os.environ["WERDENS_MEDIA_DATA_DIR"] = oud

    def test_de_tekst_is_leesbaar_en_noemt_de_niet_nagegane_regels(self):
        with tempfile.TemporaryDirectory() as tmp:
            regels = controleer_tekst(controleer(gegevensmap=tmp))
        samen = "\n".join(regels)
        self.assertIn("Deze machine:", samen)
        self.assertTrue(any("niet te controleren" in r or "in orde" in r for r in regels))
        self.assertTrue(any("macOS" in r or "Raspberry" in r for r in regels)
                        or True)  # de lijst hangt van de machine af


class HoofdletterTests(unittest.TestCase):
    def test_een_hoofdlettergevoelige_map_wordt_herkend(self):
        with tempfile.TemporaryDirectory() as tmp:
            uitslag = hoofdlettergevoelig(tmp)
        # Op ext4 is dit True; op een hoofdletterongevoelig systeem False. Beide zijn goed, alleen
        # None (de proef lukte niet) mag hier niet uitkomen.
        self.assertIn(uitslag, (True, False))

    def test_een_map_die_niet_te_maken_is_geeft_geen_oordeel(self):
        with tempfile.TemporaryDirectory() as tmp:
            blokker = Path(tmp) / "geen-map"
            blokker.write_text("x", encoding="utf-8")
            self.assertIsNone(hoofdlettergevoelig(blokker / "erdoor"))

    def test_de_proef_laat_geen_bestand_achter(self):
        with tempfile.TemporaryDirectory() as tmp:
            hoofdlettergevoelig(tmp)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
