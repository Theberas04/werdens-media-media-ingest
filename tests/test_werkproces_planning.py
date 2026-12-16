"""Tests voor groep J (250-boek 155-171): werkproces, planning en set."""
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from werkspoor import werkproces_planning as wp
from werkspoor.werkproces_planning import (
    DefectLog,
    Notities,
    Productie,
    Setformulier,
    Takenlijst,
)


class DraaidagplanningTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dag = [
            {"datum": "2026-12-16", "productie": "Docu", "kaarten": ["CAM-A-001", "CAM-A-002"],
             "operator": "Tom", "klant": "Omroep Noord", "tijd": "09:00"},
            {"datum": "2026-12-16", "productie": "Docu", "kaarten": ["CAM-B-001"],
             "operator": "Sanne", "klant": "Omroep Noord", "tijd": "14:30"},
        ]

    def test_bouwt_een_afvinklijst_van_de_verwachte_kaarten(self) -> None:
        plan = wp.draaidagplanning(self.dag, "2026-12-16")
        self.assertEqual(plan["aantal"], 3)
        self.assertEqual(plan["datum"], "2026-12-16")
        self.assertEqual([item["kaart"] for item in plan["verwacht"]],
                         ["CAM-A-001", "CAM-A-002", "CAM-B-001"])

    def test_sorteert_op_tijd_als_die_er_is(self) -> None:
        plan = wp.draaidagplanning(self.dag, "2026-12-16")
        self.assertEqual(plan["verwacht"][0]["tijd"], "09:00")
        self.assertEqual(plan["verwacht"][-1]["tijd"], "14:30")

    def test_toetst_tegen_een_tijdvenster(self) -> None:
        plan = wp.draaidagplanning(self.dag, "2026-12-16", venster=("08:00", "12:00"))
        in_venster = [item["kaart"] for item in plan["verwacht"] if item["in_venster"]]
        self.assertEqual(in_venster, ["CAM-A-001", "CAM-A-002"])

    def test_venster_zonder_tijd_verzint_niets(self) -> None:
        self.assertIsNone(wp.tijd_in_venster("", ("08:00", "12:00")))
        self.assertIsNone(wp.tijd_in_venster("kwart voor negen", ("08:00", "12:00")))

    def test_kaart_binnen_vinkt_af(self) -> None:
        plan = wp.draaidagplanning(self.dag, "2026-12-16")
        uit = wp.kaart_binnen(plan, "CAM-A-001")
        self.assertTrue(uit["gevonden"])
        self.assertIn("CAM-A-001", plan["binnen"])
        mis = wp.kaart_binnen(plan, "CAM-Z-999")
        self.assertFalse(mis["gevonden"])

    def test_lege_dag_geeft_een_nette_melding(self) -> None:
        plan = wp.draaidagplanning([], "2026-12-16")
        self.assertEqual(plan["aantal"], 0)
        self.assertIn("Geen verwachte kaarten", plan["tekst"])


class SetformulierTest(unittest.TestCase):
    def test_legt_een_afgifte_vast(self) -> None:
        formulier = Setformulier()
        regel = formulier.afgeven(kaart="CAM-A-001", camera="FX6", scène="12A",
                                  wie="Tom", nu=datetime(2026, 12, 16, 9, 0))
        self.assertEqual(regel["kaart"], "CAM-A-001")
        self.assertEqual(formulier.regels()[0]["scène"], "12A")

    def test_weigert_een_lege_kaart_of_scene(self) -> None:
        formulier = Setformulier()
        with self.assertRaises(ValueError):
            formulier.afgeven(kaart="", camera="FX6", scène="12A", wie="Tom")
        with self.assertRaises(ValueError):
            formulier.afgeven(kaart="CAM-A-001", camera="FX6", scène=" ", wie="Tom")

    def test_bundelt_per_kaart(self) -> None:
        formulier = Setformulier()
        formulier.afgeven(kaart="CAM-A-001", camera="FX6", scène="12A", wie="Tom")
        formulier.afgeven(kaart="CAM-A-001", camera="FX6", scène="12B", wie="Tom")
        uit = formulier.per_kaart()
        self.assertEqual(uit["CAM-A-001"]["malen"], 2)
        self.assertEqual(uit["CAM-A-001"]["scènes"], ["12A", "12B"])


class KaartnummersTest(unittest.TestCase):
    def test_geeft_een_doorlopende_reeks(self) -> None:
        self.assertEqual(wp.kaartnummers_uitgeven("CAM-A", 3),
                         ["CAM-A-001", "CAM-A-002", "CAM-A-003"])

    def test_slaat_gebruikte_nummers_over(self) -> None:
        uit = wp.kaartnummers_uitgeven("CAM-A", 3, gebruikt=["CAM-A-002"])
        self.assertEqual(uit, ["CAM-A-001", "CAM-A-003", "CAM-A-004"])

    def test_nul_of_minder_geeft_niets(self) -> None:
        self.assertEqual(wp.kaartnummers_uitgeven("CAM-A", 0), [])

    def test_kan_verder_tellen_vanaf_een_start(self) -> None:
        self.assertEqual(wp.kaartnummers_uitgeven("CAM-B", 2, start=5),
                         ["CAM-B-005", "CAM-B-006"])


class StatusbordTest(unittest.TestCase):
    def test_scheidt_binnen_van_onderweg(self) -> None:
        uit = wp.statusbord([
            {"kaart": "A", "status": "veilig"},
            {"kaart": "B", "status": "binnen"},
            {"kaart": "C", "status": "onderweg"},
            {"kaart": "D"},  # geen status => verwacht
        ])
        self.assertEqual(sorted(uit["binnen"]), ["A", "B"])
        self.assertEqual(sorted(uit["onderweg"]), ["C", "D"])
        self.assertEqual(uit["totaal"], 4)

    def test_terugkoppeling_telt_alleen_veilige_kaarten(self) -> None:
        uit = wp.terugkoppeling_naar_set(
            [{"status": "veilig"}, {"status": "veilig"}, {"status": "binnen"},
             {"status": "onderweg"}], productie="Docu")
        self.assertEqual(uit["veilig"], 2)
        self.assertEqual(uit["totaal"], 4)
        self.assertIn("Kaart 2 van 4", uit["tekst"])
        self.assertIn("Docu", uit["tekst"])
        self.assertFalse(uit["klaar"])

    def test_terugkoppeling_klaar_als_alles_veilig_is(self) -> None:
        uit = wp.terugkoppeling_naar_set([{"status": "veilig"}])
        self.assertTrue(uit["klaar"])


class WachttijdTest(unittest.TestCase):
    def test_rekent_de_resttijd_uit(self) -> None:
        # 100 MB rest bij 100 MB/s => 1 seconde.
        uit = wp.wachttijd_voorspellen(200 * 1024 * 1024, bytes_klaar=100 * 1024 * 1024,
                                       mbps=100, nu=datetime(2026, 12, 16, 10, 0))
        self.assertEqual(uit["resterend_bytes"], 100 * 1024 * 1024)
        self.assertEqual(uit["seconden"], 1)
        self.assertTrue(uit["voorspelbaar"])
        self.assertIsNotNone(uit["eta"])

    def test_zonder_doorvoer_geen_getal(self) -> None:
        uit = wp.wachttijd_voorspellen(100, mbps=None)
        self.assertFalse(uit["voorspelbaar"])
        self.assertIsNone(uit["seconden"])
        self.assertIn("niet te zeggen", uit["tekst"])

    def test_berekent_de_doorlooptijd(self) -> None:
        uit = wp.wachttijd_voorspellen(
            100 * 1024 * 1024, bytes_klaar=0, mbps=100,
            gestart=datetime(2026, 12, 16, 9, 0), nu=datetime(2026, 12, 16, 9, 5))
        self.assertEqual(uit["doorlooptijd"], 300.0)

    def test_klare_kaart(self) -> None:
        uit = wp.wachttijd_voorspellen(100, bytes_klaar=100, mbps=10)
        self.assertTrue(uit["voorspelbaar"])
        self.assertEqual(uit["resterend_bytes"], 0)


class DraaiboekTest(unittest.TestCase):
    def test_koppelt_scenes_aan_kaarten(self) -> None:
        uit = wp.draaiboek_koppelen(
            [{"scène": "12A", "kaart": "CAM-A-001"},
             {"scène": "12B", "kaart": "CAM-A-002"},
             {"scène": "13A", "kaart": ""}],
            verwachte_kaarten=["CAM-A-001", "CAM-A-002", "CAM-A-003"])
        self.assertEqual(uit["per_scène"]["12A"], ["CAM-A-001"])
        self.assertEqual(uit["scènes_zonder_kaart"], ["13A"])
        self.assertEqual(uit["kaarten_zonder_scène"], ["CAM-A-003"])


class MachinesTest(unittest.TestCase):
    def test_verdeelt_het_werk_gelijk_over_twee_machines(self) -> None:
        kaarten = [{"kaart": "A", "bytes": 100}, {"kaart": "B", "bytes": 100},
                   {"kaart": "C", "bytes": 100}]
        uit = wp.verdeel_over_machines(kaarten, ["M1", "M2"])
        self.assertEqual(sorted(uit["last"].values()), [100, 200])
        self.assertEqual(len(uit["toewijzing"]), 3)

    def test_zonder_machine_weigert(self) -> None:
        with self.assertRaises(ValueError):
            wp.verdeel_over_machines([{"kaart": "A", "bytes": 1}], [])


class TakenlijstTest(unittest.TestCase):
    def test_voegt_toe_en_vinkt_af(self) -> None:
        lijst = Takenlijst()
        taak = lijst.toevoegen(taak="kaart A innemen", productie="Docu", wie="Tom")
        self.assertEqual(taak["status"], "open")
        self.assertEqual(len(lijst.open_taken()), 1)
        af = lijst.afvinken(taak["id"], nu=datetime(2026, 12, 16, 11, 0))
        self.assertEqual(af["status"], "af")
        self.assertEqual(len(lijst.open_taken()), 0)

    def test_lege_taak_weigert(self) -> None:
        with self.assertRaises(ValueError):
            Takenlijst().toevoegen(taak="  ")

    def test_afvinken_van_onbekende_taak_faalt(self) -> None:
        with self.assertRaises(KeyError):
            Takenlijst().afvinken(99)

    def test_overdracht_aan_de_volgende_ploeg(self) -> None:
        lijst = Takenlijst()
        a = lijst.toevoegen(taak="kaart A", productie="Docu")
        lijst.toevoegen(taak="kaart B", productie="Docu")
        lijst.afvinken(a["id"])
        overdracht = lijst.overdracht("nachtploeg")
        self.assertEqual(overdracht["aantal"], 1)
        self.assertEqual(overdracht["taken"], ["kaart B"])

    def test_per_productie_telt_open_en_af(self) -> None:
        lijst = Takenlijst()
        a = lijst.toevoegen(taak="A", productie="Docu")
        lijst.toevoegen(taak="B", productie="Docu")
        lijst.toevoegen(taak="C", productie="Reclame")
        lijst.afvinken(a["id"])
        uit = lijst.per_productie()
        self.assertEqual(uit["Docu"], {"open": 1, "af": 1})
        self.assertEqual(uit["Reclame"], {"open": 1, "af": 0})


class VerantwoordelijkeTest(unittest.TestCase):
    def test_wijst_en_meldt_ontbrekende(self) -> None:
        uit = wp.verantwoordelijke_per_kaart(
            ["CAM-A-001", "CAM-A-002"], {"CAM-A-001": "Tom"})
        self.assertEqual(uit["verantwoordelijke"]["CAM-A-001"], "Tom")
        self.assertIsNone(uit["verantwoordelijke"]["CAM-A-002"])
        self.assertEqual(uit["zonder_verantwoordelijke"], ["CAM-A-002"])


class DefectTest(unittest.TestCase):
    def test_meldt_een_defect(self) -> None:
        log = DefectLog()
        regel = log.meld(onderdeel="CAM-A-003", soort="kaart", wie="Tom",
                         nu=datetime(2026, 12, 16, 12, 0), omschrijving="kras")
        self.assertEqual(regel["soort"], "kaart")
        self.assertEqual(len(log.openstaand()), 1)

    def test_weigert_een_onbekende_soort(self) -> None:
        with self.assertRaises(ValueError):
            DefectLog().meld(onderdeel="X", soort="raket", wie="Tom")

    def test_weigert_een_leeg_onderdeel(self) -> None:
        with self.assertRaises(ValueError):
            DefectLog().meld(onderdeel="", soort="kaart", wie="Tom")

    def test_schrijft_naar_een_logbestand(self) -> None:
        map_ = Path(tempfile.mkdtemp())
        log = DefectLog(map_ / "defect.jsonl")
        log.meld(onderdeel="FX6", soort="camera", wie="Sanne")
        inhoud = (map_ / "defect.jsonl").read_text(encoding="utf-8")
        self.assertIn("FX6", inhoud)


class NotitiesTest(unittest.TestCase):
    def test_bewaart_notities_per_kaart(self) -> None:
        notities = Notities()
        notities.noteer(kaart="CAM-A-001", tekst="laatste take is de goede", wie="Tom")
        notities.noteer(kaart="CAM-A-001", tekst="audio was uit", wie="Sanne")
        self.assertEqual(len(notities.per_kaart()["CAM-A-001"]), 2)

    def test_weigert_een_lege_notitie(self) -> None:
        with self.assertRaises(ValueError):
            Notities().noteer(kaart="CAM-A-001", tekst="  ", wie="Tom")


class ProefdraaienTest(unittest.TestCase):
    def test_oefent_zonder_iets_weg_te_schrijven(self) -> None:
        uit = wp.proefdraaien(
            [{"bestand": "test1.mov", "bytes": 1000}, {"bestand": "test2.mov", "bytes": 2000}],
            wie="nieuweling", nu=datetime(2026, 12, 16, 13, 0))
        self.assertEqual(uit["aantal"], 2)
        self.assertEqual(uit["totaal_bytes"], 3000)
        self.assertEqual(uit["geschreven_bytes"], 0)
        self.assertTrue(uit["geslaagd"])


class InwerkmodusTest(unittest.TestCase):
    def test_geeft_een_sessie_zonder_rechten(self) -> None:
        sessie = wp.inwerkmodus("nieuweling", minuten=30,
                                nu=datetime(2026, 12, 16, 13, 0))
        self.assertEqual(sessie["rechten"], [])
        self.assertTrue(sessie["meekijken"])
        self.assertTrue(wp.inwerkmodus_actief(sessie, nu=datetime(2026, 12, 16, 13, 15)))

    def test_sessie_vervalt(self) -> None:
        sessie = wp.inwerkmodus("nieuweling", minuten=30,
                                nu=datetime(2026, 12, 16, 13, 0))
        self.assertFalse(wp.inwerkmodus_actief(sessie, nu=datetime(2026, 12, 16, 14, 0)))

    def test_weigert_een_lege_naam(self) -> None:
        with self.assertRaises(ValueError):
            wp.inwerkmodus("")


class ProductieTest(unittest.TestCase):
    def test_sluit_af_en_heropent_met_reden(self) -> None:
        productie = Productie("Docu")
        wp.productie_afsluiten(productie, wie="Tom", nu=datetime(2026, 12, 16, 17, 0))
        self.assertTrue(productie.afgesloten)
        wp.heropenen_met_reden(productie, wie="Sanne", reden="vergeten scène",
                               nu=datetime(2026, 12, 17, 9, 0))
        self.assertFalse(productie.afgesloten)
        self.assertEqual(productie.gebeurtenissen[-1]["reden"], "vergeten scène")

    def test_dubbel_afsluiten_weigert(self) -> None:
        productie = Productie("Docu")
        wp.productie_afsluiten(productie, wie="Tom")
        with self.assertRaises(ValueError):
            wp.productie_afsluiten(productie, wie="Tom")

    def test_heropenen_zonder_reden_weigert(self) -> None:
        productie = Productie("Docu")
        wp.productie_afsluiten(productie, wie="Tom")
        with self.assertRaises(ValueError):
            wp.heropenen_met_reden(productie, wie="Sanne", reden="  ")

    def test_heropenen_van_een_open_productie_weigert(self) -> None:
        with self.assertRaises(ValueError):
            wp.heropenen_met_reden(Productie("Docu"), wie="Tom", reden="omdat het kan")


class SjabloonTest(unittest.TestCase):
    def test_geeft_het_sjabloon_van_een_bekende_klant(self) -> None:
        uit = wp.sjabloon_voor_klant("Omroep Noord")
        self.assertTrue(uit["bekend"])
        self.assertEqual(uit["sjabloon"]["voorvoegsel"], "ON")

    def test_onbekende_klant_krijgt_de_standaard(self) -> None:
        uit = wp.sjabloon_voor_klant("Nieuwe Klant BV")
        self.assertFalse(uit["bekend"])
        self.assertEqual(uit["sjabloon"], wp.STANDAARD_SJABLOON)
        self.assertIn("geen sjabloon", uit["tekst"])


class BeschrijfTest(unittest.TestCase):
    def test_noemt_de_opties_en_de_klanten(self) -> None:
        tekst = wp.beschrijf()
        self.assertIn("Draaidagplanning", tekst)
        self.assertIn("heropenen_met_reden", tekst)
        self.assertIn("Omroep Noord", tekst)

    def test_elke_optie_heeft_een_functie_die_bestaat(self) -> None:
        for nummer, titel, functie in wp.OPTIES:
            self.assertTrue(hasattr(wp, functie), f"{functie} ontbreekt voor optie {nummer}")


if __name__ == "__main__":
    unittest.main()
