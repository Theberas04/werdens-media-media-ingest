"""Tests voor groep M (250-boek 204-219): onderhoud, updates en support."""
from __future__ import annotations

import tempfile
import unittest
import zipfile
from datetime import datetime
from pathlib import Path

from naslag import beheer_support
from werkspoor import onderhoud
class UpdatesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_vergelijk_versies_zet_ze_op_volgorde(self) -> None:
        self.assertEqual(beheer_support.vergelijk_versies("1.2.0", "1.2.0"), 0)
        self.assertEqual(beheer_support.vergelijk_versies("1.2.0", "1.10.0"), -1)
        self.assertEqual(beheer_support.vergelijk_versies("2.0.0", "1.9.9"), 1)

    def test_update_is_niet_nodig_bij_een_gelijke_of_oudere_versie(self) -> None:
        uit = beheer_support.update_met_terugrol("1.2.0", huidige_versie="1.2.0")
        self.assertFalse(uit["nodig"])
        self.assertEqual(uit["plan"], [])

    def test_update_controleert_de_controlesom_en_weigert_een_verkeerde(self) -> None:
        pakket = self.map / "update.bin"
        pakket.write_bytes(b"werdens")
        goed = beheer_support.update_met_terugrol(
            "2.0.0", huidige_versie="1.0.0", pakket_pad=pakket,
            verwachte_sha256=beheer_support._sha256(pakket))
        self.assertTrue(goed["uitvoeren"])
        self.assertTrue(goed["controle"])
        self.assertTrue(goed["terugrol_mogelijk"])
        fout = beheer_support.update_met_terugrol(
            "2.0.0", huidige_versie="1.0.0", pakket_pad=pakket,
            verwachte_sha256="dood")
        self.assertFalse(fout["uitvoeren"])
        self.assertFalse(fout["controle"])

    def test_updateplan_noemt_de_bewaarstap(self) -> None:
        uit = beheer_support.update_met_terugrol("3.1.0", huidige_versie="3.0.0")
        self.assertTrue(uit["uitvoeren"])
        self.assertTrue(any("terugrolpunt" in stap for stap in uit["plan"]))
        self.assertEqual(uit["terugrol_naar"], "3.0.0")

    def test_updatekanaal_kiest_de_hoogste_versie(self) -> None:
        uit = beheer_support.updatekanaal(
            {"stabiel": ["1.0.0", "1.4.0", "1.2.0"], "test": ["2.0.0"]}, "stabiel")
        self.assertEqual(uit["gekozen"], "1.4.0")
        self.assertFalse(uit["testversie"])
        test = beheer_support.updatekanaal({"test": ["2.0.0"]}, "test")
        self.assertTrue(test["testversie"])
        self.assertIn("onverwachte", test["tekst"])

    def test_updatekanaal_meldt_een_onbekend_kanaal(self) -> None:
        uit = beheer_support.updatekanaal({"stabiel": ["1.0.0"]}, "beta")
        self.assertIsNone(uit["gekozen"])
        self.assertIn("bestaat niet", uit["tekst"])

    def test_bijwerken_alleen_buiten_een_draaidag(self) -> None:
        nacht = datetime(2026, 12, 16, 23, 30)
        uit = beheer_support.bijwerken_buiten_draaidagen([], nu=nacht)
        self.assertTrue(uit["mag_bijwerken"])
        met_draaidag = beheer_support.bijwerken_buiten_draaidagen(
            ["2026-12-16"], nu=nacht)
        self.assertFalse(met_draaidag["mag_bijwerken"])
        self.assertIn("draaidag", met_draaidag["tekst"])

    def test_bijwerken_overdag_valt_buiten_het_venster(self) -> None:
        overdag = datetime(2026, 12, 16, 15, 0)
        uit = beheer_support.bijwerken_buiten_draaidagen([], nu=overdag)
        self.assertFalse(uit["binnen_venster"])
        self.assertFalse(uit["mag_bijwerken"])


class GezondTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_zelftest_alles_in_orde(self) -> None:
        uit = beheer_support.zelftest({naam: True for naam in beheer_support.ZELFTEST_ONDERDELEN})
        self.assertTrue(uit["geslaagd"])
        self.assertEqual(uit["open"], [])

    def test_zelftest_meldt_storing_en_onbekende(self) -> None:
        uit = beheer_support.zelftest({"Kaartlezer": False, "Schijf A": True})
        self.assertFalse(uit["geslaagd"])
        self.assertIn("Kaartlezer", uit["open"])
        self.assertIn("Schijf B", uit["open"])
        oordeel = {r["naam"]: r["oordeel"] for r in uit["regels"]}
        self.assertEqual(oordeel["Schijf B"], "niet gemeten")

    def test_diagnosebundel_schrijft_echt_een_zip(self) -> None:
        logboek = self.map / "werdens.log"
        logboek.write_text("regel 1\nregel 2\n", encoding="utf-8")
        doel = self.map / "diagnose.zip"
        uit = beheer_support.diagnosebundel(
            [logboek, self.map / "ontbreekt.log"], {"versie": "1.2.0"}, doel_pad=doel)
        self.assertTrue(doel.is_file())
        self.assertIn("werdens.log", uit["opgenomen"])
        self.assertEqual(len(uit["ontbreekt"]), 1)
        with zipfile.ZipFile(doel) as archief:
            namen = archief.namelist()
        self.assertIn("status.json", namen)
        self.assertIn("werdens.log", namen)

    def test_foutcode_met_uitleg(self) -> None:
        uit = beheer_support.verklaar_fout("k001")
        self.assertTrue(uit["bekend"])
        self.assertIn("Kaartlezer", uit["titel"])
        self.assertIn("Advies", uit["tekst"])
        onbekend = beheer_support.verklaar_fout("X999")
        self.assertFalse(onbekend["bekend"])
        self.assertIn("onbekend", onbekend["tekst"])

    def test_hulp_zoeken_vindt_een_onderwerp(self) -> None:
        uit = beheer_support.hulp_zoeken("kaart")
        self.assertGreaterEqual(uit["aantal"], 1)
        niets = beheer_support.hulp_zoeken("onzin")
        self.assertEqual(niets["aantal"], 0)
        self.assertIn("Geen hulp", niets["tekst"])

    def test_sneltoets_geeft_de_combinatie(self) -> None:
        uit = beheer_support.sneltoets("hulp_openen")
        self.assertEqual(uit["toets"], "F1")
        alles = beheer_support.sneltoets("")
        self.assertEqual(alles["alle"], beheer_support.SNELTOETSEN)
        onbekend = beheer_support.sneltoets("bestaat_niet")
        self.assertIsNone(onbekend["toets"])


class LevensduurTest(unittest.TestCase):
    def test_vervangingsadvies_berekent_uit_de_draaiuren(self) -> None:
        uit = beheer_support.vervangingsadvies_machine([
            {"naam": "Schijf A", "uren": 1000},
            {"naam": "Schijf B", "uren": onderhoud.UREN_GRENS + 10},
        ])
        self.assertEqual(uit["aan_de_beurt"], ["Schijf B"])
        self.assertIn("Schijf B", uit["tekst"])

    def test_vervangingsadvies_plant_de_volgende_beurt(self) -> None:
        uit = beheer_support.vervangingsadvies_machine(
            [{"naam": "Schijf A", "uren": 10, "laatste_onderhoud": "2026-01-01"}])
        self.assertEqual(uit["volgende_beurt"], "2027-01-01")

    def test_instellingen_terugzetten_kiest_de_stand_van_gisteren(self) -> None:
        geschiedenis = [
            {"datum": "2026-12-14", "instellingen": {"thema": "donker"}},
            {"datum": "2026-12-15", "instellingen": {"thema": "licht"}},
            {"datum": "2026-12-16", "instellingen": {"thema": "auto"}},
        ]
        uit = beheer_support.instellingen_terugzetten(geschiedenis, "2026-12-16")
        self.assertTrue(uit["gevonden"])
        self.assertEqual(uit["instellingen"]["thema"], "licht")

    def test_instellingen_terugzetten_zonder_momentopname(self) -> None:
        uit = beheer_support.instellingen_terugzetten(
            [{"datum": "2026-12-14", "instellingen": {}}], "2026-12-14")
        self.assertFalse(uit["gevonden"])


class MeldenHerstelTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_proefomgeving_schrijft_niets_weg(self) -> None:
        doel = self.map / "proef.txt"
        proef = beheer_support.proefomgeving(doel, "inhoud")
        self.assertFalse(proef["geschreven"])
        self.assertFalse(doel.exists())
        echt = beheer_support.proefomgeving(doel, "inhoud", proef=False)
        self.assertTrue(echt["geschreven"])
        self.assertTrue(doel.exists())

    def test_serviceverzoek_binnen_de_afspraak(self) -> None:
        uit = beheer_support.serviceverzoek(
            "lezer hapert", gemeld=datetime(2026, 12, 16, 9, 0),
            gereageerd=datetime(2026, 12, 16, 12, 0))
        self.assertEqual(uit["nummer"], 1)
        self.assertTrue(uit["binnen_afspraak"])
        self.assertEqual(uit["record"]["doorlooptijd_uren"], 3.0)

    def test_serviceverzoek_over_de_afspraak_en_open(self) -> None:
        laat = beheer_support.serviceverzoek(
            "slaap", gemeld=datetime(2026, 12, 16, 9, 0),
            gereageerd=datetime(2026, 12, 17, 9, 0), afspraak_uren=4)
        self.assertFalse(laat["binnen_afspraak"])
        self.assertIn("over de afspraak", laat["tekst"])
        open_ = beheer_support.serviceverzoek(
            "open", gemeld=datetime(2026, 12, 16, 9, 0))
        self.assertIsNone(open_["binnen_afspraak"])
        self.assertIsNone(open_["record"]["doorlooptijd_uren"])

    def test_serviceverzoek_nummert_de_reeks_door(self) -> None:
        eerste = beheer_support.serviceverzoek("a", gemeld=datetime(2026, 12, 16, 9, 0))
        tweede = beheer_support.serviceverzoek(
            "b", gemeld=datetime(2026, 12, 16, 9, 0), verzoeken=eerste["verzoeken"])
        self.assertEqual(tweede["nummer"], 2)
        self.assertEqual(len(tweede["verzoeken"]), 2)

    def test_herstel_instellingen_ziet_een_verkeerd_type(self) -> None:
        uit = beheer_support.herstel_instellingen(
            {"thema": 5, "lettergrootte": 14}, {"thema": "donker", "lettergrootte": 12})
        self.assertEqual(uit["instellingen"]["thema"], "donker")
        self.assertIn("thema", uit["hersteld"])
        self.assertNotIn("lettergrootte", uit["hersteld"])


class MachineEnKeuringTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map = Path(tempfile.mkdtemp())

    def test_machine_gebeurtenissen_leest_het_onderhoudslog(self) -> None:
        log = onderhoud.Onderhoudslog(self.map / "machine.jsonl")
        log.noteer(wat="kabel vernieuwd", wie="Tom", nu=datetime(2026, 12, 14, 9, 0))
        log.noteer(wat="stof gezogen", wie="Sanne", nu=datetime(2026, 12, 15, 9, 0))
        log.noteer(wat="stof gezogen", wie="Sanne", nu=datetime(2026, 12, 16, 9, 0))
        uit = beheer_support.machine_gebeurtenissen(self.map / "machine.jsonl")
        self.assertEqual(uit["aantal"], 3)
        self.assertEqual(uit["per_soort"]["stof gezogen"], 2)
        self.assertEqual(uit["laatste"]["datum"], "2026-12-16T09:00:00")

    def test_machine_gebeurtenissen_zonder_log(self) -> None:
        uit = beheer_support.machine_gebeurtenissen(self.map / "leeg.jsonl")
        self.assertEqual(uit["aantal"], 0)
        self.assertIn("Nog niets", uit["tekst"])

    def test_lezer_overschakelen_valt_terug_op_de_reserve(self) -> None:
        uit = beheer_support.lezer_overschakelen([
            {"naam": "hoofdlezer", "ok": False},
            {"naam": "reserve", "ok": True},
        ])
        self.assertTrue(uit["overgeschakeld"])
        self.assertEqual(uit["gekozen"], "reserve")

    def test_lezer_overschakelen_zonder_werkende_lezer(self) -> None:
        uit = beheer_support.lezer_overschakelen([{"naam": "enige", "ok": False}])
        self.assertIsNone(uit["gekozen"])
        self.assertIn("niet worden overgeschakeld", uit["tekst"])

    def test_werkstation_keuren_haalt_de_eisen(self) -> None:
        uit = beheer_support.werkstation_keuren({
            "leesSnelheid": 900, "schrijfSnelheid": 800,
            "netwerkSnelheid": 200, "leesfouten": 0})
        self.assertTrue(uit["geslaagd"])
        self.assertEqual(uit["niet_gehaald"], [])

    def test_werkstation_keuren_zakt_op_snelheid_en_fouten(self) -> None:
        uit = beheer_support.werkstation_keuren({
            "leesSnelheid": 500, "schrijfSnelheid": 800,
            "netwerkSnelheid": 200, "leesfouten": 3})
        self.assertFalse(uit["geslaagd"])
        self.assertIn("leesSnelheid", uit["niet_gehaald"])
        self.assertIn("leesfouten", uit["niet_gehaald"])

    def test_werkstation_keuren_ontbrekende_meting_telt_niet_als_goed(self) -> None:
        uit = beheer_support.werkstation_keuren({"leesSnelheid": 900})
        self.assertFalse(uit["geslaagd"])
        self.assertIn("schrijfSnelheid", uit["niet_gehaald"])


class TabelTest(unittest.TestCase):
    def test_alle_zestien_opties_staan_er(self) -> None:
        self.assertEqual(len(beheer_support.OPTIES), 16)
        self.assertEqual(beheer_support.OPTIES[0][0], 204)
        self.assertEqual(beheer_support.OPTIES[-1][0], 219)

    def test_elke_functie_bestaat(self) -> None:
        for _, _, functie in beheer_support.OPTIES:
            self.assertTrue(callable(getattr(beheer_support, functie)), functie)

    def test_beschrijf_toont_de_opties(self) -> None:
        tekst = beheer_support.beschrijf()
        self.assertIn("204", tekst)
        self.assertIn("Diagnosebundel", tekst)
        self.assertIn("responstijd", tekst)


if __name__ == "__main__":
    unittest.main()
