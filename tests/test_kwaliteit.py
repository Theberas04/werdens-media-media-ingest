"""Tests voor groep U (500-boek 401-420): kwaliteit en testen."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from opslag import kwaliteit
class TestLadderTest(unittest.TestCase):
    def test_unittests_draait_een_echte_module(self) -> None:
        uit = kwaliteit.unittests("tests.test_onderhoud")
        self.assertGreater(uit["gedraaid"], 0)
        self.assertTrue(uit["geslaagd"])

    def test_integratietests_voert_de_keten_uit(self) -> None:
        uit = kwaliteit.integratietests([
            ("begin", lambda _: 2),
            ("keer om", lambda vorige: vorige * 5),
        ])
        self.assertTrue(uit["geslaagd"])
        self.assertEqual(uit["einduitkomst"], 10)

    def test_integratietests_stopt_bij_een_fout(self) -> None:
        def klapt(_):
            raise ValueError("stuk")

        uit = kwaliteit.integratietests([("goed", lambda _: 1), ("fout", klapt),
                                         ("nooit", lambda _: 3)])
        self.assertFalse(uit["geslaagd"])
        self.assertTrue(uit["stappen"][-1]["overgeslagen"])


class MaptestsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.map, ignore_errors=True)

    def test_rooktest_op_een_bestaande_map(self) -> None:
        uit = kwaliteit.rooktest(self.map)
        self.assertTrue(uit["geslaagd"])
        self.assertEqual(list(self.map.iterdir()), [])  # proefbestand opgeruimd

    def test_rooktest_op_een_map_die_niet_bestaat(self) -> None:
        uit = kwaliteit.rooktest(self.map / "nergens")
        self.assertFalse(uit["geslaagd"])

    def test_acceptatietest_keurt_een_nette_set_goed(self) -> None:
        (self.map / "clip.mov").write_bytes(b"media")
        uit = kwaliteit.acceptatietest(self.map)
        self.assertTrue(uit["geslaagd"])

    def test_acceptatietest_ziet_een_achtergebleven_tmp(self) -> None:
        (self.map / "clip.mov").write_bytes(b"media")
        (self.map / "clip.mov.tmp").write_bytes(b"half")
        uit = kwaliteit.acceptatietest(self.map)
        self.assertFalse(uit["geslaagd"])


class TestsetTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.map, ignore_errors=True)

    def test_maak_testset_zet_media_neer_en_klopt(self) -> None:
        uit = kwaliteit.maak_testset(self.map, aantal=3, grootte=4096)
        self.assertTrue(uit["klopt"])
        self.assertEqual(uit["manifest"]["aantal"], 3)
        self.assertEqual((self.map / "CAM_A_0000.MOV").stat().st_size, 4096)

    def test_stresstest_leest_alles_goed_terug_en_ruimt_op(self) -> None:
        uit = kwaliteit.stresstest(self.map, aantal=8, grootte=4096)
        self.assertEqual(uit["goed_terug"], 8)
        self.assertTrue(uit["opgeruimd"])

    def test_grote_kaart_meet_en_ruimt_op(self) -> None:
        uit = kwaliteit.grote_kaart(self.map, grootte_bytes=2 * 1024 * 1024)
        self.assertEqual(uit["bytes"], 2 * 1024 * 1024)
        self.assertGreater(uit["lezen_mbps"], 0)
        self.assertTrue(uit["opgeruimd"])

    def test_kleine_bestanden_telt_ze(self) -> None:
        uit = kwaliteit.kleine_bestanden(self.map, aantal=15)
        self.assertEqual(uit["gevonden"], 15)
        self.assertEqual(uit["totaal_bytes"], 15 * 512)

    def test_veel_bestanden_in_een_map(self) -> None:
        uit = kwaliteit.veel_bestanden(self.map, aantal=50)
        self.assertEqual(uit["gevonden"], 50)
        self.assertGreaterEqual(uit["opsommen_ms"], 0)

    def test_lange_namen_zijn_echt_lang(self) -> None:
        uit = kwaliteit.lange_namen(self.map, lengte=120)
        self.assertTrue(uit["allen_bestaan"])
        self.assertEqual(uit["langste"], 124)  # 120 stam + ".MOV"

    def test_vreemde_tekens_overleven(self) -> None:
        uit = kwaliteit.vreemde_tekens(self.map)
        self.assertTrue(uit["geslaagd"])

    def test_lege_bestanden_zijn_nul_byte(self) -> None:
        uit = kwaliteit.lege_bestanden(self.map, aantal=4)
        self.assertEqual(uit["aantal"], 4)
        self.assertTrue(uit["allemaal_nul"])

    def test_beschadigde_bestanden_veranderen_de_controlesom(self) -> None:
        uit = kwaliteit.beschadigde_bestanden(self.map, aantal=3)
        self.assertTrue(uit["allemaal_beschadigd"])

    def test_langzame_kaart_meet_een_lage_doorvoer(self) -> None:
        uit = kwaliteit.langzame_kaart(self.map, vertraging=0.1, brokken=4)
        self.assertTrue(uit["traag"])
        self.assertEqual(list(self.map.iterdir()), [])  # proef opgeruimd


class MetenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.map, ignore_errors=True)

    def test_snelheidsmeting_meet_beide_richtingen(self) -> None:
        uit = kwaliteit.snelheidsmeting(self.map, grootte_bytes=2 * 1024 * 1024)
        self.assertEqual(uit["bytes"], 2 * 1024 * 1024)
        self.assertGreater(uit["schrijven_mbps"], 0)
        self.assertGreater(uit["lezen_mbps"], 0)
        self.assertTrue(uit["opgeruimd"])

    def test_terugleescontrole_maakt_eerst_een_manifest(self) -> None:
        (self.map / "a.bin").write_bytes(b"inhoud")
        uit = kwaliteit.terugleescontrole(self.map)
        self.assertTrue(uit["verwachte_basis"])

    def test_terugleescontrole_vindt_een_afwijking(self) -> None:
        (self.map / "a.bin").write_bytes(b"inhoud")
        manifest = kwaliteit.maak_manifest(self.map)
        (self.map / "a.bin").write_bytes(b"andere inhoud")
        uit = kwaliteit.terugleescontrole(self.map, manifest)
        self.assertFalse(uit["schoon"])
        self.assertEqual(uit["verkeerd"], ["a.bin"])


class FoutEnHerstartTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.map, ignore_errors=True)

    def test_foutinjectie_wordt_opgemerkt(self) -> None:
        uit = kwaliteit.foutinjectie(self.map)
        self.assertTrue(uit["alles_opgemerkt"])
        self.assertTrue(uit["gedetecteerd"]["ontbrekend"])
        self.assertTrue(uit["gedetecteerd"]["half_bestand"])

    def test_herstarttest_maakt_de_kopie_af(self) -> None:
        uit = kwaliteit.herstarttest(self.map, grootte_bytes=512 * 1024)
        self.assertTrue(uit["herkend_onvolledig"])
        self.assertTrue(uit["compleet"])
        self.assertTrue(uit["opgeruimd"])


class NetwerkEnRegressieTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.map, ignore_errors=True)

    def test_netwerktest_haalt_de_ronde(self) -> None:
        uit = kwaliteit.netwerktest(bytes_=1024 * 1024)
        self.assertTrue(uit["gelukt"])
        self.assertGreater(uit["mbps"], 0)

    def test_regressietest_meldt_een_teruggang(self) -> None:
        pad = self.map / "stand.json"
        eerste = kwaliteit.regressietest(pad, [("goed", lambda: True)])
        self.assertEqual(eerste["nieuw"], ["goed"])
        tweede = kwaliteit.regressietest(pad, [("goed", lambda: False)])
        self.assertEqual(tweede["regressies"], ["goed"])

    def test_regressietest_vangt_een_klappende_controle(self) -> None:
        def klapt():
            raise RuntimeError("stuk")

        uit = kwaliteit.regressietest(self.map / "stand.json", [("klap", klapt)])
        self.assertFalse(uit["uitslagen"]["klap"])


class BeschrijvingTest(unittest.TestCase):
    def test_beschrijf_toont_alle_twintig_opties(self) -> None:
        tekst = kwaliteit.beschrijf()
        for nummer, optie, functie, _ in kwaliteit.OPTIES:
            self.assertIn(str(nummer), tekst)
            self.assertIn(functie, tekst)
        self.assertEqual(len(kwaliteit.OPTIES), 20)


if __name__ == "__main__":
    unittest.main()
