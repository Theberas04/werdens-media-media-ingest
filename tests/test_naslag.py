"""Naslag: dragers, functietitels en branches — de lijsten, het advies en de koppeling.

Deze lijsten komen uit de optieboeken (500-boek 81–100 rollen, 101–120 dragers,
241–260 branches). Een regel zonder bron of zonder advies is hier een fout: dan zou de
software iets beweren zonder te zeggen waar het vandaan komt.
"""

import tempfile
import unittest
from pathlib import Path

from applicatie.accounts import AccountsStore
from naslag.naslag import (
    BRANCHES,
    DRAGERS,
    ROLLEN,
    NaslagError,
    advies_voor_branche,
    advies_voor_drager,
    alles,
    branche,
    bronnen,
    drager,
    duur_tekst,
    functietitels_voor,
    rol,
    rol_voor_functietitel,
    tabel,
    verwachte_kopieertijd,
)


class LijstenTests(unittest.TestCase):
    def test_elke_lijst_heeft_twintig_regels_uit_het_eigen_optieboek(self):
        self.assertEqual(len(DRAGERS), 20)
        self.assertEqual(len(ROLLEN), 20)
        self.assertEqual(len(BRANCHES), 20)
        self.assertEqual([d.optie for d in DRAGERS], list(range(101, 121)))
        self.assertEqual([r.optie for r in ROLLEN], list(range(81, 101)))
        self.assertEqual([b.optie for b in BRANCHES], list(range(241, 261)))

    def test_namen_zijn_uniek_en_bevatten_geen_scheidingsteken(self):
        for soort in (DRAGERS, ROLLEN, BRANCHES):
            namen = [regel.naam for regel in soort]
            self.assertEqual(len(namen), len(set(namen)))
            for naam in namen:
                self.assertNotIn("|", naam)

    def test_elke_regel_heeft_een_bron_uitleg_en_advies(self):
        for regel in DRAGERS + ROLLEN + BRANCHES:
            with self.subTest(regel=regel.naam):
                self.assertTrue(regel.bron.startswith("http"), regel.naam)
                self.assertGreater(len(regel.omschrijving), 25, regel.naam)
        for regel in DRAGERS:
            self.assertTrue(regel.advies, regel.naam)
            self.assertIn(regel.soort, ("kaart", "ssd", "schijf", "tape", "stick"), regel.naam)
        for regel in ROLLEN:
            self.assertIn(regel.app_rol, ("beheerder", "operator", "controleur", "kijker"))
            self.assertTrue(regel.bij_aflevering, regel.naam)
        for regel in BRANCHES:
            self.assertTrue(regel.eisen, regel.naam)
            self.assertTrue(regel.advies, regel.naam)

    def test_elke_bron_is_een_bestaande_vorm_van_link(self):
        for soort in ("dragers", "rollen", "branches"):
            self.assertTrue(bronnen(soort), soort)
            for link in bronnen(soort):
                self.assertTrue(link.startswith("https://"), link)
                self.assertNotIn(" ", link)

    def test_de_lijst_is_met_een_soort_op_te_vragen_en_anders_niet(self):
        self.assertEqual(len(alles("dragers")), 20)
        self.assertEqual(len(alles("branches")), 20)
        with self.assertRaises(NaslagError):
            alles("kamers")


class OpzoekenTests(unittest.TestCase):
    def test_een_drager_wordt_gevonden_ongeacht_spaties_en_hoofdletters(self):
        self.assertEqual(drager("cfexpress type b").naam, "CFexpress Type B")
        self.assertEqual(drager("  SD UHS-II ").naam, "SD UHS-II")
        self.assertEqual(drager("lto-9").naam, "LTO-9")

    def test_een_bijna_naam_geeft_een_voorstel_in_plaats_van_een_gok(self):
        with self.assertRaises(NaslagError) as fout:
            drager("CFexpress")
        self.assertIn("Bedoelde je", str(fout.exception))
        self.assertIn("CFexpress", str(fout.exception))

    def test_een_onbekende_branche_noemt_de_mogelijkheden(self):
        with self.assertRaises(NaslagError) as fout:
            branche("ruimtevaart")
        self.assertIn("ruimtevaart", str(fout.exception))
        self.assertIn("Kies uit", str(fout.exception))

    def test_een_functietitel_hoort_bij_een_dashboardrol(self):
        self.assertEqual(rol_voor_functietitel("Digital Imaging Technician"), "operator")
        self.assertEqual(rol_voor_functietitel("Datawranger"), "operator")
        self.assertEqual(rol_voor_functietitel("Camera-assistent"), "operator")
        self.assertEqual(rol_voor_functietitel("IT-beheerder"), "beheerder")
        self.assertEqual(rol_voor_functietitel("Eindredacteur"), "controleur")
        self.assertEqual(rol_voor_functietitel("Regisseur"), "kijker")
        self.assertIn("Digital Imaging Technician", functietitels_voor("operator"))
        # Productieassistent, DIT, datawranger en camera-assistent zijn degenen die innemen.
        self.assertEqual(len(functietitels_voor("operator")), 4)
        self.assertEqual(functietitels_voor("controleur"), ["Eindredacteur", "Omroeptechnicus"])


class Rekentests(unittest.TestCase):
    def test_verwachte_leestijd_klopt_met_de_nominale_doorvoer(self):
        # 100 GB van een kaart die nominaal 300 MB/s haalt, op 85% van de specificatie:
        # 100000 MB / 255 MB/s = 392 seconden.
        seconden = verwachte_kopieertijd(100_000_000_000, "RED MINI-MAG")
        self.assertAlmostEqual(seconden, 392.2, places=1)
        self.assertEqual(duur_tekst(seconden), "7 min")

    def test_een_drager_zonder_bekende_doorvoer_geeft_geen_schatting(self):
        self.assertIsNone(verwachte_kopieertijd(10_000_000_000,
                                                "Losse camerakaart met eigen formattering"))
        regels = "\n".join(advies_voor_drager("Losse camerakaart met eigen formattering",
                                              bytes_=10_000_000_000))
        self.assertIn("meet de snelheid", regels)
        self.assertNotIn("duurt bij deze doorvoer", regels)

    def test_duur_is_leesbaar_in_seconden_minuten_en_uren(self):
        self.assertEqual(duur_tekst(45), "45 sec")
        self.assertEqual(duur_tekst(600), "10 min")
        self.assertEqual(duur_tekst(7200), "2 uur")
        self.assertEqual(duur_tekst(None), "onbekend")

    def test_advies_noemt_de_drager_de_tijd_en_de_bron(self):
        regels = "\n".join(advies_voor_drager("SD UHS-I", bytes_=64_000_000_000))
        self.assertIn("SD UHS-I", regels)
        self.assertIn("64.0 GB", regels)
        self.assertIn("sdcard.org", regels)

    def test_advies_voor_een_branche_noemt_de_eisen_en_de_bron(self):
        regels = "\n".join(advies_voor_branche("Omroep"))
        self.assertIn("specificaties", regels.lower())
        self.assertIn("npo.nl", regels)


class TabelTests(unittest.TestCase):
    def test_de_dragertabel_toont_alle_dragers_met_een_nominale_waarde(self):
        regels = tabel("dragers")
        self.assertIn("DRAGER", regels[0])
        self.assertEqual(len(regels), 21)
        samen = "\n".join(regels)
        for regel in DRAGERS:
            self.assertIn(regel.naam[:20], samen)
        self.assertIn("1.5 GB/s", samen)

    def test_de_rollentabel_koppelt_aan_een_dashboardrol(self):
        samen = "\n".join(tabel("rollen"))
        self.assertIn("ROL IN HET DASHBOARD", samen)
        self.assertIn("Digital Imaging Technician", samen)

    def test_de_branchentabel_toont_geen_afgekapte_eisen(self):
        regels = tabel("branches")
        self.assertEqual(len(regels), 21)
        for regel in regels[1:]:
            self.assertNotIn("|", regel)


class KoppelingTests(unittest.TestCase):
    """De functietitel in het dashboard en de branche in de ingest."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = AccountsStore.load(Path(self.tmp.name) / "accounts.json")
        self.admin = self.store.setup_admin("Beheerder", "Beheer-Wachtwoord-1")

    def tearDown(self):
        self.tmp.cleanup()

    def test_een_gebruiker_krijgt_een_functietitel_mee(self):
        user = self.store.create_user("Daan", "operator", "Operator-Wachtwoord-1",
                                      actor=self.admin, functietitel="digital imaging technician")
        self.assertEqual(user["functietitel"], "Digital Imaging Technician")

    def test_een_verzonnen_functietitel_wordt_geweigerd(self):
        with self.assertRaises(ValueError) as fout:
            self.store.create_user("Daan", "operator", "Operator-Wachtwoord-1",
                                   actor=self.admin, functietitel="Baas van alles")
        self.assertIn("functietitel", str(fout.exception))
        self.assertIn("Kies uit", str(fout.exception))
        self.assertEqual(len(self.store.users()), 1)  # de beheerder en niemand anders

    def test_een_typefout_in_een_functietitel_krijgt_een_voorstel(self):
        with self.assertRaises(ValueError) as fout:
            self.store.set_functietitel(self.admin["id"], "Kleuristt", actor=self.admin)
        self.assertIn("Bedoelde je: Kleurist", str(fout.exception))

    def test_een_functietitel_is_later_te_wijzigen_en_te_wissen(self):
        user = self.store.create_user("Daan", "operator", "Operator-Wachtwoord-1", actor=self.admin)
        self.assertEqual(user["functietitel"], "")
        gewijzigd = self.store.set_functietitel(user["id"], "Kleurist", actor=self.admin)
        self.assertEqual(gewijzigd["functietitel"], "Kleurist")
        leeg = self.store.set_functietitel(user["id"], "", actor=self.admin)
        self.assertEqual(leeg["functietitel"], "")
        self.assertIn("functietitel wijzigen", [regel["action"] for regel in self.store.audit_log()])

    def test_een_gebruiker_zonder_functietitel_blijft_werken(self):
        """Bestaande installaties hebben het veld niet; dat mag niets stukmaken."""
        self.assertEqual(self.admin["functietitel"], "")
        zonder = self.store.find(self.admin["id"])
        zonder.pop("functietitel", None)
        self.assertEqual(self.store.public(zonder)["functietitel"], "")


class IngestKoppelingTests(unittest.TestCase):
    """Branche en kaartsoort komen in het manifest en het advies."""

    def _kaart(self, root: Path) -> tuple[Path, Path, Path]:
        bron = root / "card"
        bron.mkdir()
        (bron / "clip.mov").write_bytes(b"beeld" * 500)
        a, b = root / "a", root / "b"
        a.mkdir()
        b.mkdir()
        return bron, a, b

    def test_branche_en_drager_staan_in_het_manifest_met_advies(self):
        from werdens_media_ingest import ingest_card

        with tempfile.TemporaryDirectory() as tmp:
            bron, a, b = self._kaart(Path(tmp))
            resultaat = ingest_card(bron, [a, b], "CAM-A-001", "Bruiloft Van Dijk",
                                    branch="bruiloft", medium="sd uhs-ii")
            self.assertEqual(resultaat["branch"], "Bruiloft")
            self.assertEqual(resultaat["medium"], "SD UHS-II")
            self.assertEqual(resultaat["manifest"]["branch"], "Bruiloft")
            self.assertEqual(resultaat["manifest"]["medium"], "SD UHS-II")
            tekst = "\n".join(resultaat["naslag"]["branche"] + resultaat["naslag"]["drager"])
            self.assertIn("twee kopi", tekst.lower())
            self.assertIn("sdcard.org", tekst)

    def test_een_verzonnen_branche_stopt_de_ingest_voor_er_iets_gebeurt(self):
        from werdens_media_ingest import ingest_card

        with tempfile.TemporaryDirectory() as tmp:
            bron, a, b = self._kaart(Path(tmp))
            with self.assertRaises(ValueError) as fout:
                ingest_card(bron, [a, b], "CAM-A-002", "Shoot", branch="ruimtevaart")
            self.assertIn("ruimtevaart", str(fout.exception))
            self.assertEqual(list(a.iterdir()), [])
            self.assertEqual(list(b.iterdir()), [])

    def test_zonder_branche_of_drager_verandert_er_niets(self):
        from werdens_media_ingest import ingest_card

        with tempfile.TemporaryDirectory() as tmp:
            bron, a, b = self._kaart(Path(tmp))
            resultaat = ingest_card(bron, [a, b], "CAM-A-003", "Shoot")
            self.assertEqual(resultaat["naslag"], {})
            self.assertEqual(resultaat["manifest"]["branch"], "")
            self.assertEqual(resultaat["manifest"]["medium"], "")

    def test_een_trage_lezer_levert_een_waarschuwing_op(self):
        """De gemeten snelheid blijft de echte; wijkt hij ver af van de drager, dan zeggen we dat."""
        from werdens_media_ingest import ingest_card

        with tempfile.TemporaryDirectory() as tmp:
            bron, a, b = self._kaart(Path(tmp))
            resultaat = ingest_card(bron, [a, b], "CAM-A-004", "Shoot", medium="SD UHS-I",
                                    max_megabytes_per_second=1.0)
            waarschuwingen = " ".join(resultaat["warnings"])
            self.assertIn("SD UHS-I", waarschuwingen)
            self.assertIn("Controleer de kaartlezer", waarschuwingen)


if __name__ == "__main__":
    unittest.main()
