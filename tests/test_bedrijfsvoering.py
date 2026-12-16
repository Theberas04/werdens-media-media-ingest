"""Tests voor groep O (250-boek 236-250): bedrijfsvoering en dienstverlening."""
from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from klant import bedrijfsvoering
from klant import commercie
from klant import tarieven
class PrijslijstTest(unittest.TestCase):
    def test_prijslijst_geeft_elke_dienst_met_btw(self) -> None:
        uit = bedrijfsvoering.prijslijst_per_dienst()
        self.assertEqual(uit["aantal"], len(tarieven.OMSCHRIJVINGEN))
        self.assertEqual(uit["btw_percentage"], tarieven.TARIEVEN["btw_percentage"])
        innemen = next(d for d in uit["diensten"] if d["dienst"] == "Innemen van kaarten")
        self.assertEqual(innemen["eenheid"], "TB")
        self.assertAlmostEqual(innemen["tarief_incl"],
                               round(innemen["tarief_excl"] * 1.21, 2), places=2)

    def test_prijslijst_gebruikt_opgegeven_tarieven(self) -> None:
        prijzen = dict(tarieven.TARIEVEN)
        prijzen["innemen_per_tb"] = 100.0
        uit = bedrijfsvoering.prijslijst_per_dienst(prijzen)
        innemen = next(d for d in uit["diensten"] if d["dienst"] == "Innemen van kaarten")
        self.assertEqual(innemen["tarief_excl"], 100.0)


class DraaidagTest(unittest.TestCase):
    def test_kosten_per_draaidag_licht_opslag_en_upload_uit(self) -> None:
        uit = bedrijfsvoering.kosten_per_draaidag(4.0, uren=2.0, voorrijkosten=True)
        verwacht = round(4.0 * (tarieven.TARIEVEN["archiveren_per_tb"]
                                + tarieven.TARIEVEN["uploaden_per_tb"]), 2)
        self.assertEqual(uit["opslag_en_upload"], verwacht)
        self.assertEqual(uit["totaal"], uit["berekening"]["totaal"])
        self.assertGreater(uit["totaal"], uit["subtotaal"])

    def test_pakketten_rekent_het_voordeel_uit(self) -> None:
        uit = bedrijfsvoering.pakketten()
        self.assertEqual(len(uit["pakketten"]), len(tarieven.PAKKETTEN))
        klein = next(k for k in uit["pakketten"] if k["sleutel"] == "klein")
        self.assertEqual(klein["per_tb"], round(klein["prijs"] / klein["grens_tb"], 2))
        self.assertEqual(klein["voordeel"], round(klein["losse_posten"] - klein["prijs"], 2))


class VerdienmodelTest(unittest.TestCase):
    def test_maandabonnement_telt_de_posten_op(self) -> None:
        uit = bedrijfsvoering.maandabonnement([
            {"naam": "opslag", "bedrag_per_maand": 40.0},
            {"naam": "dienstverlening", "bedrag_per_maand": 60.0},
        ], maanden=12)
        self.assertEqual(uit["per_maand"], 100.0)
        self.assertEqual(uit["totaal"], 1200.0)
        self.assertEqual(uit["jaarlijks"]["per_jaar"], 1200.0)

    def test_maandabonnement_weigert_negatief_bedrag(self) -> None:
        with self.assertRaises(ValueError):
            bedrijfsvoering.maandabonnement([{"naam": "x", "bedrag_per_maand": -1.0}])

    def test_licentiemodel_wijst_het_goedkoopste_aan(self) -> None:
        uit = bedrijfsvoering.licentiemodel(50.0, 500.0, 1200.0, jaren=5, onderhoud_per_jaar=100.0)
        goedkoopst = min(uit["totalen"], key=uit["totalen"].get)
        self.assertEqual(uit["goedkoopst"], goedkoopst)
        self.assertIn("Goedkoopst", uit["tekst"])

    def test_proefperiode_zet_een_herinnering(self) -> None:
        uit = bedrijfsvoering.proefperiode("2026-12-01", dagen=30, nu=date(2026, 12, 14),
                                           herinnering_dagen=5)
        self.assertEqual(uit["eind"], "2026-12-31")
        self.assertEqual(uit["herinnering_op"], "2026-12-26")

    def test_servicecontract_rekent_btw_erbij(self) -> None:
        uit = bedrijfsvoering.servicecontract(600.0, jaren=3, startjaar=2026)
        self.assertEqual(uit["btw_percentage"], tarieven.TARIEVEN["btw_percentage"])
        self.assertEqual(uit["totaal_incl"], round(uit["totaal"] * 1.21, 2))

    def test_storingafspraken_zet_het_ernstigste_vooraan(self) -> None:
        uit = bedrijfsvoering.storingafspraken([
            {"naam": "vertraging", "reactietijd_uren": 24.0, "wie": "support"},
            {"naam": "stroomuitval", "reactietijd_uren": 1.0, "wie": "dienstdoende"},
        ])
        self.assertEqual([r["naam"] for r in uit["regels"]], ["stroomuitval", "vertraging"])
        self.assertEqual(uit["langste_reactietijd_uren"], 24.0)

    def test_storingafspraken_weigert_een_lege_lijst(self) -> None:
        with self.assertRaises(ValueError):
            bedrijfsvoering.storingafspraken([])


class BewijsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_verzekeringsbewijs_schrijft_een_bestand_met_de_waarde(self) -> None:
        uit = bedrijfsvoering.verzekeringsbewijs([
            {"naam": "Commercial", "terabytes": 1.5},
            {"naam": "Docu", "terabytes": 2.5},
        ], herbouwwaarde_per_tb=100.0, bewaartermijn_dagen=365, map_=self.map)
        self.assertEqual(uit["totaal_tb"], 4.0)
        self.assertEqual(uit["totaal_waarde"], 400.0)
        self.assertTrue(Path(uit["bestand"]).is_file())
        self.assertEqual(len(list(self.map.iterdir())), 1)

    def test_verzekeringsbewijs_weigert_een_map_die_niet_bestaat(self) -> None:
        with self.assertRaises(NotADirectoryError):
            bedrijfsvoering.verzekeringsbewijs([], herbouwwaarde_per_tb=100.0,
                                               bewaartermijn_dagen=365,
                                               map_=self.map / "bestaat-niet")

    def test_oplevering_eindklant_volgt_de_offerte(self) -> None:
        regels = [{"omschrijving": "Innemen van kaarten", "aantal": 4.0, "tarief": 45.0}]
        uit = bedrijfsvoering.oplevering_eindklant("Werdens Media", regels, map_=self.map)
        verwacht = commercie.offerte(regels, klant="Werdens Media")
        self.assertEqual(uit["offerte"]["totaal"], verwacht["totaal"])
        self.assertTrue(Path(uit["bestand"]).is_file())


class GroeiTest(unittest.TestCase):
    def test_capaciteitsplanning_wijst_het_jaar_aan(self) -> None:
        uit = bedrijfsvoering.capaciteitsplanning(1.0, 100.0, capaciteit_tb=2.0, jaren=5,
                                                  startjaar=2026)
        self.assertEqual(uit["tweede_machine_jaar"], 2028)
        self.assertEqual([r["volume_tb"] for r in uit["regels"]], [1.0, 2.0, 4.0, 8.0, 16.0])

    def test_capaciteitsplanning_zonder_groei_blijft_op_een_machine(self) -> None:
        uit = bedrijfsvoering.capaciteitsplanning(1.0, 0.0, capaciteit_tb=5.0, jaren=3)
        self.assertIsNone(uit["tweede_machine_jaar"])
        self.assertIn("één machine", uit["tekst"])

    def test_onderscheidend_vermogen_rekent_het_verschil(self) -> None:
        uit = bedrijfsvoering.onderscheidend_vermogen(
            {"naam": "eigen", "doorlooptijd_uren": 2.0, "kosten_per_productie": 100.0},
            {"naam": "ander", "doorlooptijd_uren": 5.0, "kosten_per_productie": 150.0},
            producties_per_jaar=10)
        self.assertEqual(uit["uren_winst_per_jaar"], 30.0)
        self.assertEqual(uit["kosten_winst_per_jaar"], 500.0)

    def test_opleidingsplan_telt_uren_en_dagen(self) -> None:
        uit = bedrijfsvoering.opleidingsplan([
            {"naam": "kaartlezer", "uren": 3.0},
            {"naam": "software", "uren": 3.0},
        ], uurtarief=50.0, uren_per_dag=4.0, start="2026-12-14")
        self.assertEqual(uit["totaal_uren"], 6.0)
        self.assertEqual(uit["kosten"], 300.0)
        self.assertEqual(uit["dagen"], 2)
        self.assertEqual(uit["planning"][0]["datum"], "2026-12-14")
        self.assertEqual(uit["planning"][-1]["dag"], 2)


class DemoTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_demonstratiemodus_schrijft_twee_bestanden(self) -> None:
        uit = bedrijfsvoering.demonstratiemodus(
            {"terabytes": 3.0, "uren": 4.0, "klant": "Voorbeeldklant"}, map_=self.map)
        self.assertEqual(len(uit["bestanden"]), 2)
        for bestand in uit["bestanden"]:
            self.assertTrue(Path(bestand).is_file())
        self.assertEqual(len(list(self.map.iterdir())), 2)
        self.assertGreater(uit["totaal"], 0)

    def test_demonstratiemodus_weigert_een_map_die_niet_bestaat(self) -> None:
        with self.assertRaises(NotADirectoryError):
            bedrijfsvoering.demonstratiemodus({}, map_=self.map / "bestaat-niet")

    def test_beschrijf_toont_de_opties_en_vermelding_van_246(self) -> None:
        tekst = bedrijfsvoering.beschrijf()
        self.assertIn("Prijslijst per dienst", tekst)
        self.assertIn("demonstratiemodus()", tekst)
        self.assertIn("246", tekst)
        self.assertEqual(len(bedrijfsvoering.OPTIES), 14)
        self.assertNotIn(246, [nummer for nummer, _, _ in bedrijfsvoering.OPTIES])


if __name__ == "__main__":
    unittest.main()
