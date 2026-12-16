"""Tests voor groep W (500-boek 441-460): afspraken, regels en contracten."""
from __future__ import annotations

import unittest
from datetime import date, datetime

from klant import contracten
class LeverenOverdragenTest(unittest.TestCase):
    def test_leveringsafspraken_vinkt_per_levering_af(self) -> None:
        uit = contracten.leveringsafspraken({
            "L1": set(contracten.LEVERINGPUNTEN),
            "L2": {contracten.LEVERINGPUNTEN[0]},
        })
        self.assertTrue(uit["per_levering"]["L1"]["afgerond"])
        self.assertFalse(uit["per_levering"]["L2"]["afgerond"])
        self.assertFalse(uit["klaar"])
        self.assertEqual(uit["open_leveringen"], ["L2"])

    def test_leveringsafspraken_zonder_invoer_is_open(self) -> None:
        uit = contracten.leveringsafspraken()
        self.assertFalse(uit["klaar"])
        self.assertEqual(len(uit["per_levering"]["levering"]["open"]),
                         len(contracten.LEVERINGPUNTEN))

    def test_eigendom_volgt_de_laatste_overdracht(self) -> None:
        uit = contracten.eigendom("camerakaart-01", "Werdens Media", [
            {"datum": "2026-05-01", "naar": "Klant A"},
            {"datum": "2026-09-01", "naar": "Klant B"},
        ])
        self.assertEqual(uit["huidige_eigenaar"], "Klant B")
        self.assertEqual(len(uit["overdrachten"]), 2)
        self.assertIn("Klant B", uit["tekst"])

    def test_eigendom_zonder_overdracht_blijft_bij_de_eigenaar(self) -> None:
        uit = contracten.eigendom("kaart", "Werdens Media", [])
        self.assertEqual(uit["huidige_eigenaar"], "Werdens Media")
        self.assertIn("nog", uit["tekst"])

    def test_uitleverplichting_meldt_wat_te_laat_is(self) -> None:
        uit = contracten.uitleverplichting([
            {"stuk": "backup-a", "uiterlijk": "2026-12-01"},
            {"stuk": "backup-b", "uiterlijk": "2026-12-31"},
        ], geleverd=set(), nu=date(2026, 12, 14))
        self.assertEqual(uit["te_laat"], ["backup-a"])
        self.assertFalse(uit["alles_geleverd"])

    def test_uitleverplichting_met_alles_geleverd(self) -> None:
        uit = contracten.uitleverplichting(
            [{"stuk": "backup-a", "uiterlijk": "2026-12-01"}],
            geleverd={"backup-a"}, nu=date(2026, 12, 14))
        self.assertTrue(uit["alles_geleverd"])
        self.assertIn("uitgeleverd", uit["tekst"])

    def test_verwijderbewijs_controlesom_klopt_en_verandert(self) -> None:
        bewijs = contracten.verwijderbewijs(["kaart-03", "kaart-01"],
                                            wie="Tom", wanneer=datetime(2026, 12, 14, 10, 0))
        self.assertEqual(bewijs["stukken"], ["kaart-01", "kaart-03"])
        self.assertEqual(bewijs["aantal"], 2)
        self.assertTrue(contracten.controleer_verwijderbewijs(bewijs)["klopt"])
        bewijs["stukken"].append("kaart-99")
        self.assertFalse(contracten.controleer_verwijderbewijs(bewijs)["klopt"])


class RechtenPlichtenTest(unittest.TestCase):
    def test_geheimhouding_loopt_en_verloopt(self) -> None:
        loopt = contracten.geheimhouding("2026-01-01", 3, nu=date(2026, 12, 14))
        self.assertTrue(loopt["geldig"])
        self.assertEqual(loopt["verloopt"], "2029-01-01")
        verlopen = contracten.geheimhouding("2026-01-01", 3, nu=date(2030, 1, 1))
        self.assertFalse(verlopen["geldig"])
        self.assertIn("verlopen", verlopen["tekst"])

    def test_gebruiksrecht_toetst_doel_en_gebied(self) -> None:
        licentie = {"toegestane_doelen": ["social", "web"], "gebied": "NL", "tot": "2026-12-31"}
        self.assertTrue(contracten.gebruiksrecht(licentie, "social", gebied="NL",
                                                 nu=date(2026, 12, 14))["toegestaan"])
        niet = contracten.gebruiksrecht(licentie, "print", nu=date(2026, 12, 14))
        self.assertFalse(niet["toegestaan"])
        self.assertIn("print", niet["tekst"])

    def test_gebruiksrecht_meldt_een_verlopen_licentie(self) -> None:
        uit = contracten.gebruiksrecht({"toegestane_doelen": ["web"], "tot": "2026-06-01"},
                                       "web", nu=date(2026, 12, 14))
        self.assertFalse(uit["toegestaan"])
        self.assertTrue(uit["verlopen"])

    def test_bewaarplicht_met_en_zonder_grondslag(self) -> None:
        uit = contracten.bewaarplicht([
            {"naam": "a", "grondslag": "factuur", "bewaar_tot": "2026-01-01"},
            {"naam": "b", "grondslag": "overeenkomst", "bewaar_tot": "2030-01-01"},
            {"naam": "c"},
        ], nu=date(2026, 12, 14))
        self.assertEqual(uit["te_vernietigen"], ["a"])
        self.assertEqual(uit["zonder_grondslag"], ["c"])
        self.assertIn("c", uit["tekst"])

    def test_aansprakelijkheid_binnen_en_boven_de_grens(self) -> None:
        binnen = contracten.aansprakelijkheid(10000.0, 8000.0)
        self.assertFalse(binnen["overschrijdt"])
        self.assertEqual(binnen["gedekt"], 8000.0)
        boven = contracten.aansprakelijkheid(10000.0, 12500.0)
        self.assertTrue(boven["overschrijdt"])
        self.assertEqual(boven["boven_grens"], 2500.0)

    def test_aansprakelijkheid_weigert_negatieve_bedragen(self) -> None:
        with self.assertRaises(ValueError):
            contracten.aansprakelijkheid(-1.0, 10.0)

    def test_verzekering_ziet_onderverzekering(self) -> None:
        uit = contracten.verzekering(5000.0, 8000.0)
        self.assertTrue(uit["onderverzekerd"])
        self.assertEqual(uit["tekort"], 3000.0)
        self.assertLess(uit["verhouding"], 1.0)
        goed = contracten.verzekering(9000.0, 8000.0)
        self.assertFalse(goed["onderverzekerd"])

    def test_garantie_binnen_en_buiten_de_termijn(self) -> None:
        binnen = contracten.garantie("2026-01-01", 24, nu=date(2026, 12, 14))
        self.assertTrue(binnen["onder_garantie"])
        self.assertEqual(binnen["garantie_tot"], "2028-01-01")
        buiten = contracten.garantie("2024-01-01", 12, nu=date(2026, 12, 14))
        self.assertFalse(buiten["onder_garantie"])
        self.assertIn("afgelopen", buiten["tekst"])


class MisgaatTest(unittest.TestCase):
    def test_klachtenprocedure_wijst_traaggeval_aan(self) -> None:
        uit = contracten.klachtenprocedure([
            {"nummer": "K1", "datum": "2026-11-01", "status": "in behandeling"},
            {"nummer": "K2", "datum": "2026-12-10", "status": "afgehandeld"},
        ], behandeltijd_dagen=14, nu=date(2026, 12, 14))
        self.assertEqual(uit["te_laat"], ["K1"])
        self.assertIn("K1", uit["tekst"])

    def test_escalatiepad_controleert_volgorde_en_geeft_de_volgende(self) -> None:
        stappen = [
            {"volgorde": 1, "naam": "accountmanager", "contact": "san@x.nl"},
            {"volgorde": 2, "naam": "teamleider", "contact": "rt@x.nl"},
        ]
        uit = contracten.escalatiepad(stappen, huidige_stap="accountmanager")
        self.assertEqual(uit["volgende"], "teamleider")
        self.assertFalse(uit["top_bereikt"])
        top = contracten.escalatiepad(stappen, huidige_stap="teamleider")
        self.assertTrue(top["top_bereikt"])
        gat = contracten.escalatiepad(
            [{"volgorde": 1, "naam": "a"}, {"volgorde": 3, "naam": "c"}])
        self.assertEqual(gat["gaten_in_volgorde"], [2])

    def test_contactpersonen_meldt_ontbrekende_rol(self) -> None:
        uit = contracten.contactpersonen(
            [{"rol": "opdrachtgever", "naam": "Klant A", "bereikbaar": "06-1234"}],
            rollen=("opdrachtgever", "opdrachtnemer"))
        self.assertEqual(uit["ontbreekt"], ["opdrachtnemer"])
        self.assertFalse(uit["compleet"])
        self.assertEqual(uit["per_rol"]["opdrachtgever"][0]["naam"], "Klant A")

    def test_responstijden_binnen_en_te_laat(self) -> None:
        binnen = contracten.responstijden(
            4.0, datetime(2026, 12, 14, 9, 0), datetime(2026, 12, 14, 12, 0))
        self.assertTrue(binnen["binnen_tijd"])
        te_laat = contracten.responstijden(
            4.0, datetime(2026, 12, 14, 9, 0), datetime(2026, 12, 14, 14, 0))
        self.assertTrue(te_laat["te_laat"])
        nog = contracten.responstijden(
            4.0, datetime(2026, 12, 14, 9, 0), None, nu=datetime(2026, 12, 14, 15, 0))
        self.assertTrue(nog["te_laat"])

    def test_responstijden_weigert_een_onmogelijke_afspraak(self) -> None:
        with self.assertRaises(ValueError):
            contracten.responstijden(0.0, datetime(2026, 12, 14, 9, 0))

    def test_meldplicht_op_tijd_te_laat_en_open(self) -> None:
        op_tijd = contracten.meldplicht(
            datetime(2026, 12, 14, 9, 0), 72, gemeld=datetime(2026, 12, 15, 9, 0))
        self.assertTrue(op_tijd["op_tijd"])
        te_laat = contracten.meldplicht(
            datetime(2026, 12, 14, 9, 0), 72, gemeld=datetime(2026, 12, 20, 9, 0))
        self.assertTrue(te_laat["te_laat"])
        open_ = contracten.meldplicht(
            datetime(2026, 12, 14, 9, 0), 72, nu=datetime(2026, 12, 15, 9, 0))
        self.assertIsNone(open_["op_tijd"])
        self.assertFalse(open_["te_laat"])


class LevendHoudenTest(unittest.TestCase):
    def test_onderhoudsvenster_binnen_en_buiten(self) -> None:
        venster = {"dag": "zondag", "van": "02:00", "tot": "04:00"}
        self.assertTrue(contracten.onderhoudsvenster(
            venster, datetime(2026, 12, 20, 3, 0))["binnen_venster"])
        self.assertFalse(contracten.onderhoudsvenster(
            venster, datetime(2026, 12, 20, 5, 0))["binnen_venster"])
        self.assertFalse(contracten.onderhoudsvenster(
            venster, datetime(2026, 12, 14, 3, 0))["binnen_venster"])

    def test_onderhoudsvenster_over_middernacht(self) -> None:
        venster = {"van": "23:00", "tot": "01:00"}
        self.assertTrue(contracten.onderhoudsvenster(
            venster, datetime(2026, 12, 14, 23, 30))["binnen_venster"])
        self.assertTrue(contracten.onderhoudsvenster(
            venster, datetime(2026, 12, 14, 0, 30))["binnen_venster"])
        self.assertFalse(contracten.onderhoudsvenster(
            venster, datetime(2026, 12, 14, 12, 0))["binnen_venster"])

    def test_wijzigingsbeheer_eist_akkoord_test_en_terugrol(self) -> None:
        onvolledig = contracten.wijzigingsbeheer(
            {"nummer": "W1", "goedgekeurd": True, "getest": False,
             "terugrol_gedocumenteerd": True})
        self.assertFalse(onvolledig["mag_door"])
        self.assertEqual(onvolledig["mist"], ["een geslaagde test"])
        vol = contracten.wijzigingsbeheer(
            {"nummer": "W2", "goedgekeurd": True, "getest": True,
             "terugrol_gedocumenteerd": True})
        self.assertTrue(vol["mag_door"])

    def test_releasebeleid_laat_de_volgorde_zien(self) -> None:
        uit = contracten.releasebeleid([
            {"versie": "1.0.0", "datum": "2026-01-01"},
            {"versie": "1.1.0", "datum": "2026-06-01"},
            {"versie": "1.0.0", "datum": "2026-03-01"},
        ])
        self.assertEqual(uit["dubbelen"], ["1.0.0"])
        self.assertIn("1.0.0", uit["niet_oplopend"])
        self.assertEqual(uit["laatste"]["versie"], "1.1.0")

    def test_bewaartermijnen_per_klant_rekent_de_vervaldatum_uit(self) -> None:
        uit = contracten.bewaartermijnen_per_klant([
            {"naam": "Klant A", "laatste_activiteit": "2026-01-01", "termijn_maanden": 6},
            {"naam": "Klant B", "laatste_activiteit": "2026-11-01", "termijn_maanden": 12},
        ], nu=date(2026, 12, 14))
        self.assertEqual(uit["mag_verwijderen"], ["Klant A"])
        self.assertEqual(uit["per_klant"]["Klant A"]["verloopt"], "2026-07-01")
        self.assertFalse(uit["per_klant"]["Klant B"]["mag_verwijderen"])

    def test_jaarlijkse_evaluatie_rekent_een_score_uit(self) -> None:
        uit = contracten.jaarlijkse_evaluatie({
            contracten.EVALUATIEPUNTEN[0]: 5,
            contracten.EVALUATIEPUNTEN[1]: 4,
        })
        self.assertEqual(uit["gemiddelde"], 4.5)
        self.assertEqual(uit["oordeel"], "uitstekend")
        self.assertEqual(len(uit["ontbrekend"]), len(contracten.EVALUATIEPUNTEN) - 2)

    def test_jaarlijkse_evaluatie_weigert_een_onmogelijk_cijfer(self) -> None:
        with self.assertRaises(ValueError):
            contracten.jaarlijkse_evaluatie({contracten.EVALUATIEPUNTEN[0]: 9})


class OverzichtTest(unittest.TestCase):
    def test_beschrijf_noemt_alle_twintig_opties(self) -> None:
        tekst = contracten.beschrijf()
        self.assertEqual(len(contracten.OPTIES), 20)
        for nummer, titel, functie in contracten.OPTIES:
            self.assertIn(str(nummer), tekst)
            self.assertIn(functie, tekst)
            self.assertTrue(callable(getattr(contracten, functie)))
        self.assertIn("441", tekst)
        self.assertIn("460", tekst)


if __name__ == "__main__":
    unittest.main()
