"""Tests voor groep S (500-boek 364-380): commercieel en financieel."""
from __future__ import annotations

import unittest
from datetime import date

from klant import commercie
class VerdienmodellenTest(unittest.TestCase):
    def test_abonnement_rekent_per_jaar_en_over_de_jaren(self) -> None:
        uit = commercie.abonnement(50.0, jaren=3)
        self.assertEqual(uit["per_jaar"], 600.0)
        self.assertEqual(uit["totaal"], 1800.0)
        self.assertEqual(len(uit["regels"]), 3)

    def test_abonnement_weigert_onmogelijke_getallen(self) -> None:
        with self.assertRaises(ValueError):
            commercie.abonnement(-1.0)
        with self.assertRaises(ValueError):
            commercie.abonnement(50.0, jaren=0)

    def test_jaarlicentie_telt_de_jaren_op(self) -> None:
        uit = commercie.jaarlicentie(500.0, jaren=3)
        self.assertEqual(uit["totaal"], 1500.0)
        self.assertEqual(uit["regels"][0]["bedrag"], 500.0)

    def test_eenmalige_licentie_met_onderhoud(self) -> None:
        uit = commercie.eenmalige_licentie(1200.0, jaren=3, onderhoud_per_jaar=100.0)
        self.assertEqual(uit["totaal"], 1500.0)
        self.assertEqual(uit["regels"][0]["bedrag"], 1300.0)
        self.assertEqual(uit["regels"][1]["bedrag"], 100.0)

    def test_licentievergelijking_noemt_het_omslagpunt(self) -> None:
        uit = commercie.licentievergelijking(50.0, 500.0, 1200.0, jaren=5,
                                             onderhoud_per_jaar=100.0)
        self.assertEqual(uit["abonnement"]["totaal"], 3000.0)
        self.assertEqual(uit["jaarlicentie"]["totaal"], 2500.0)
        self.assertEqual(uit["omslagpunt"], 2.4)
        self.assertIn("2.4", uit["omslagpunt_tekst"])

    def test_licentievergelijking_zonder_omslagpunt_zegt_dat(self) -> None:
        uit = commercie.licentievergelijking(50.0, 500.0, 1200.0,
                                             onderhoud_per_jaar=1000.0)
        self.assertIsNone(uit["omslagpunt"])
        self.assertIn("komt er niet", uit["omslagpunt_tekst"])


class AfsprakenTest(unittest.TestCase):
    def test_proefperiode_rekent_de_einddatum(self) -> None:
        uit = commercie.proefperiode("2026-12-01", nu=date(2026, 12, 14))
        self.assertEqual(uit["eind"], "2026-12-31")
        self.assertEqual(uit["resterend"], 17)
        self.assertFalse(uit["verlopen"])

    def test_proefperiode_kan_verlopen_zijn(self) -> None:
        uit = commercie.proefperiode("2026-01-01", dagen=30, nu=date(2026, 12, 14))
        self.assertTrue(uit["verlopen"])
        self.assertIn("verlopen", uit["tekst"])

    def test_servicecontract_met_indexatie(self) -> None:
        uit = commercie.servicecontract(1000.0, jaren=3, startjaar=2026,
                                        verhoging_percentage=10.0)
        self.assertEqual([r["bedrag"] for r in uit["regels"]], [1000.0, 1100.0, 1210.0])
        self.assertEqual(uit["totaal"], 3310.0)

    def test_serviceafspraken_wijst_te_traag_aan(self) -> None:
        uit = commercie.serviceafspraken([
            {"naam": "A", "reactietijd_uren": 4, "uren": 2, "tarief": 75},
            {"naam": "B", "reactietijd_uren": 12, "uren": 1, "tarief": 75},
        ], grens_uren=8.0)
        self.assertEqual(uit["totaal"], 225.0)
        self.assertEqual(uit["te_laat"], ["B"])
        self.assertEqual(uit["gemiddelde_reactietijd"], 8.0)

    def test_meerwerk_rekent_boven_de_inbegrepen_uren(self) -> None:
        uit = commercie.meerwerk([{"naam": "a", "uren": 3}, {"naam": "b", "uren": 2}],
                                 uurloon=50.0, inbegrepen_uren=2.0)
        self.assertEqual(uit["totaal_uren"], 5.0)
        self.assertEqual(uit["gefactureerd_uren"], 3.0)
        self.assertEqual(uit["gefactureerd_bedrag"], 150.0)


class PrijskaartjesTest(unittest.TestCase):
    def test_kosten_per_terabyte_inclusief_vaste_kosten(self) -> None:
        uit = commercie.kosten_per_terabyte(4.0, tarief_per_tb=40.0, vaste_kosten=200.0)
        self.assertEqual(uit["variabel"], 160.0)
        self.assertEqual(uit["totaal"], 360.0)
        self.assertEqual(uit["per_terabyte"], 90.0)
        self.assertEqual(uit["per_terabyte_zonder_vaste"], 40.0)

    def test_kosten_per_terabyte_weigert_nul(self) -> None:
        with self.assertRaises(ValueError):
            commercie.kosten_per_terabyte(0.0, tarief_per_tb=40.0)

    def test_tarief_per_upload_met_korting(self) -> None:
        uit = commercie.tarief_per_upload(20.0, 10, korting_percentage=10.0)
        self.assertEqual(uit["subtotaal"], 200.0)
        self.assertEqual(uit["korting"], 20.0)
        self.assertEqual(uit["totaal"], 180.0)
        self.assertEqual(uit["per_upload"], 18.0)

    def test_prijs_per_draaidag_met_opslag(self) -> None:
        uit = commercie.prijs_per_draaidag(800.0, 3, opslag_per_dag=100.0)
        self.assertEqual(uit["per_dag"], 900.0)
        self.assertEqual(uit["totaal"], 2700.0)


class KortingEnOfferteTest(unittest.TestCase):
    def test_volume_korting_loopt_per_schijf_op(self) -> None:
        uit = commercie.volume_korting(3000.0)
        self.assertEqual([r["korting"] for r in uit["regels"]], [0.0, 75.0, 100.0])
        self.assertEqual(uit["totaal_korting"], 175.0)
        self.assertEqual(uit["effectief_percentage"], 5.83)

    def test_volume_korting_met_eigen_staffel(self) -> None:
        staffel = ({"tot": 100.0, "korting": 10.0}, {"tot": None, "korting": 20.0})
        uit = commercie.volume_korting(150.0, staffel=staffel)
        self.assertEqual(uit["totaal_korting"], 20.0)

    def test_offerte_rekent_regels_korting_btw_en_totaal(self) -> None:
        uit = commercie.offerte([
            {"omschrijving": "Innemen", "aantal": 2, "tarief": 50.0},
            {"omschrijving": "Uploaden", "aantal": 1, "tarief": 100.0},
        ])
        self.assertEqual(uit["subtotaal"], 200.0)
        self.assertEqual(uit["btw"], 42.0)
        self.assertEqual(uit["totaal"], 242.0)
        self.assertIn("Totaal: € 242.00", uit["tekst"])

    def test_offerte_met_korting_en_klant(self) -> None:
        uit = commercie.offerte([{"omschrijving": "Werk", "aantal": 1, "tarief": 100.0}],
                                korting_percentage=10.0, klant="Gemeente X")
        self.assertEqual(uit["korting"], 10.0)
        self.assertEqual(uit["totaal"], 108.90)
        self.assertIn("Gemeente X", uit["tekst"])


class CijfersTest(unittest.TestCase):
    def test_winstberekening_met_kostenposten(self) -> None:
        uit = commercie.winstberekening(1000.0, kostenposten=[
            {"naam": "a", "bedrag": 300.0}, {"naam": "b", "bedrag": 200.0}])
        self.assertEqual(uit["kosten"], 500.0)
        self.assertEqual(uit["winst"], 500.0)
        self.assertEqual(uit["marge_percentage"], 50.0)
        self.assertEqual(uit["break_even"], 500.0)

    def test_winstberekening_met_een_bedrag(self) -> None:
        uit = commercie.winstberekening(1000.0, 250.0)
        self.assertEqual(uit["winst"], 750.0)
        self.assertEqual(uit["marge_percentage"], 75.0)

    def test_groeiplanning_groeit_met_een_percentage(self) -> None:
        uit = commercie.groeiplanning(1000.0, 10.0, jaren=3, startjaar=2026)
        self.assertEqual([r["omzet"] for r in uit["regels"]], [1000.0, 1100.0, 1210.0])
        self.assertEqual(uit["eind_omzet"], 1210.0)
        self.assertEqual(uit["totaal"], 3310.0)

    def test_investeringsplan_schrijft_af_en_verdient_terug(self) -> None:
        uit = commercie.investeringsplan([{"naam": "A", "bedrag": 1000.0}],
                                         jaarlijkse_opbrengst=500.0, jaren=4, startjaar=2026)
        self.assertEqual(uit["totaal"], 1000.0)
        self.assertEqual(uit["per_jaar_afschrijving"], 250.0)
        self.assertEqual(uit["terugverdientijd_jaren"], 2.0)
        self.assertEqual(uit["regels"][-1]["boekwaarde"], 0.0)

    def test_investeringsplan_weigert_een_opbrengst_van_nul(self) -> None:
        with self.assertRaises(ValueError):
            commercie.investeringsplan([{"naam": "A", "bedrag": 1000.0}],
                                       jaarlijkse_opbrengst=0.0)


class BeschrijfTest(unittest.TestCase):
    def test_beschrijf_toont_de_vijftien_opties(self) -> None:
        tekst = commercie.beschrijf()
        for nummer, titel, _ in commercie.OPTIES:
            self.assertIn(str(nummer), tekst)
        self.assertIn("Abonnement", tekst)
        self.assertIn("Investeringsplan", tekst)
        self.assertEqual(len(commercie.OPTIES), 15)

    def test_beschrijf_noemt_het_btw_percentage(self) -> None:
        self.assertIn("Btw-percentage", commercie.beschrijf())


if __name__ == "__main__":
    unittest.main()
