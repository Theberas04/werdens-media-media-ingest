"""Tests voor groep X en Z (500-boek 464-499): continuïteit en groei.

Deze tests gaan na dat elke optie echt werk doet: dat een back-up werkelijk wordt
weggeschreven en teruggelezen, dat een hersteltest de back-up in een proefmap zet,
dat de rekenfuncties hun uitkomst echt berekenen, en dat de plannen eerlijk zeggen
dat ze nog niet gebouwd zijn.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from applicatie import app_settings
from opslag import continuiteit
class OverbrugtijdTest(unittest.TestCase):
    """464 — noodstroom."""

    def test_rekent_de_overbrugtijd_uit_het_gemeten_verbruik(self) -> None:
        uit = continuiteit.overbrugtijd(100, 100, rendement=1.0)
        self.assertEqual(uit["beschikbaar_wattuur"], 100)
        self.assertEqual(uit["seconden"], 3600.0)
        self.assertEqual(uit["minuten"], 60.0)

    def test_rendement_verlaagt_de_beschikbare_energie(self) -> None:
        vol = continuiteit.overbrugtijd(100, 100, rendement=1.0)["seconden"]
        verlies = continuiteit.overbrugtijd(100, 100, rendement=0.9)["seconden"]
        self.assertLess(verlies, vol)
        self.assertAlmostEqual(verlies, 3240.0, places=1)

    def test_vergelijkt_met_de_nodige_tijd(self) -> None:
        kort = continuiteit.overbrugtijd(100, 100, rendement=1.0, nodige_minuten=120)
        self.assertFalse(kort["genoeg"])
        lang = continuiteit.overbrugtijd(100, 100, rendement=1.0, nodige_minuten=50)
        self.assertTrue(lang["genoeg"])

    def test_weigert_een_verbruik_van_nul(self) -> None:
        with self.assertRaises(continuiteit.ContinuiteitError):
            continuiteit.overbrugtijd(0, 100)

    def test_weigert_een_onmogelijk_rendement(self) -> None:
        with self.assertRaises(continuiteit.ContinuiteitError):
            continuiteit.overbrugtijd(100, 100, rendement=1.5)


class BackupTest(unittest.TestCase):
    """476-477 — back-up van instellingen en logboek."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.map = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_instellingenbackup_wordt_weggeschreven_en_teruggelezen(self) -> None:
        uit = continuiteit.backup_instellingen({"eerste": 1, "tweede": "twee"}, self.map)
        self.assertTrue(uit["gecontroleerd"])
        self.assertEqual(uit["sleutels"], 2)
        self.assertTrue(Path(uit["pad"]).is_file())
        # Het terugleesbare bestand is echte JSON met dezelfde waarden.
        gegevens = json.loads(Path(uit["pad"]).read_text(encoding="utf-8"))
        self.assertEqual(gegevens, {"eerste": 1, "tweede": "twee"})

    def test_instellingenbackup_van_een_store(self) -> None:
        store = app_settings.SettingsStore(self.map / "settings.json")
        uit = continuiteit.backup_instellingen(store, self.map)
        self.assertEqual(uit["sleutels"], len(app_settings.DEFAULTS))

    def test_herstel_instellingen_meldt_onbekende_en_ontbrekende_sleutels(self) -> None:
        uit = continuiteit.backup_instellingen({"verzonnen": 1}, self.map)
        terug = continuiteit.herstel_instellingen(uit["pad"])
        self.assertIn("verzonnen", terug["onbekend"])
        self.assertTrue(terug["ontbreekt"])  # alle echte standaardinstellingen ontbreken

    def test_herstel_instellingen_van_de_echte_standaard_klopt(self) -> None:
        uit = continuiteit.backup_instellingen(app_settings.DEFAULTS, self.map)
        terug = continuiteit.herstel_instellingen(uit["pad"])
        self.assertEqual(terug["onbekend"], [])
        self.assertEqual(terug["ontbreekt"], [])

    def test_logboekbackup_wordt_weggeschreven_en_geteld(self) -> None:
        regels = [{"actor": "Beheerder"}, {"actor": "Operator"}]
        uit = continuiteit.backup_logboek(regels, self.map)
        self.assertTrue(uit["gecontroleerd"])
        self.assertEqual(uit["regels"], 2)
        terug = json.loads(Path(uit["pad"]).read_text(encoding="utf-8"))
        self.assertEqual(terug, regels)

    def test_backup_weigert_een_map_die_niet_bestaat(self) -> None:
        with self.assertRaises(continuiteit.ContinuiteitError):
            continuiteit.backup_instellingen({}, self.map / "bestaat-niet")
        with self.assertRaises(continuiteit.ContinuiteitError):
            continuiteit.backup_logboek([], self.map / "bestaat-niet")


class HersteltestTest(unittest.TestCase):
    """478 — hersteltest."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.map = Path(self.tmp.name)
        self.proef = self.map / "proef"
        self.proef.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_zet_de_backup_in_de_proefmap_en_controleert(self) -> None:
        backup = continuiteit.backup_instellingen({"a": 1, "b": [2, 3]}, self.map)
        uit = continuiteit.hersteltest(backup["pad"], self.proef)
        self.assertTrue(uit["klopt"])
        self.assertEqual(uit["verschillen"], [])
        # Het bestand staat echt in de proefmap, niet elders.
        gezet = Path(uit["gezet"])
        self.assertEqual(gezet.parent, self.proef)
        self.assertEqual(json.loads(gezet.read_text(encoding="utf-8")), {"a": 1, "b": [2, 3]})

    def test_werkt_ook_voor_een_logboek_backup(self) -> None:
        regels = [{"actor": "A"}, {"actor": "B"}]
        backup = continuiteit.backup_logboek(regels, self.map)
        uit = continuiteit.hersteltest(backup["pad"], self.proef)
        self.assertTrue(uit["klopt"])
        self.assertEqual(uit["aantal_bron"], 2)

    def test_weigert_een_ontbrekende_backup(self) -> None:
        with self.assertRaises(FileNotFoundError):
            continuiteit.hersteltest(self.map / "weg.json", self.proef)

    def test_weigert_een_proefmap_die_niet_bestaat(self) -> None:
        backup = continuiteit.backup_instellingen({}, self.map)
        with self.assertRaises(continuiteit.ContinuiteitError):
            continuiteit.hersteltest(backup["pad"], self.map / "geen-map")


class GrootVolumeTest(unittest.TestCase):
    """485 — grotere volumes."""

    def test_een_volume_past_op_exfat(self) -> None:
        uit = continuiteit.toets_groot_volume(2 * continuiteit.TIB, 4 * continuiteit.TIB,
                                              bestandssysteem="exfat")
        self.assertTrue(uit["kan"])
        self.assertEqual(uit["knelpunten"], [])

    def test_fat32_weigert_een_bestand_boven_vier_gib(self) -> None:
        uit = continuiteit.toets_groot_volume(1 * continuiteit.GIB, 4 * continuiteit.TIB,
                                              bestandssysteem="fat32",
                                              grootste_bestand_bytes=5 * continuiteit.GIB)
        self.assertFalse(uit["kan"])
        self.assertTrue(any("past niet op fat32" in punt for punt in uit["knelpunten"]))

    def test_te_weinig_ruimte_geeft_een_knelpunt(self) -> None:
        uit = continuiteit.toets_groot_volume(10 * continuiteit.TIB, 1 * continuiteit.TIB)
        self.assertFalse(uit["kan"])
        self.assertTrue(any("vrije ruimte" in punt for punt in uit["knelpunten"]))

    def test_onbekend_bestandssysteem_blijft_onbekend(self) -> None:
        uit = continuiteit.toets_groot_volume(1, 1, bestandssysteem="onbekend-formaat")
        self.assertTrue(uit["onbekend_bestandssysteem"])
        self.assertIsNone(uit["kan"])


class SnellerNetwerkTest(unittest.TestCase):
    """486 — snellere netwerken."""

    def test_de_traagste_schakel_bepaalt(self) -> None:
        uit = continuiteit.toets_sneller_netwerk(2500, netwerkkaart_mbps=10000, kabel_mbps=1000)
        self.assertEqual(uit["traagste_schakel"], "kabel")
        self.assertEqual(uit["traagste_mbps"], 1000)
        self.assertFalse(uit["kan"])

    def test_snelle_schakels_halen_de_vraag(self) -> None:
        uit = continuiteit.toets_sneller_netwerk(2500, netwerkkaart_mbps=10000, kabel_mbps=10000,
                                                 schijf_mbps=5000)
        self.assertTrue(uit["kan"])
        self.assertEqual(uit["traagste_mbps"], 5000)

    def test_zonder_snelheden_weigert(self) -> None:
        with self.assertRaises(continuiteit.ContinuiteitError):
            continuiteit.toets_sneller_netwerk(1000)


class AchtKTest(unittest.TestCase):
    """487 — 8K-materiaal."""

    def test_h265_past_op_een_tien_gigabit_netwerk(self) -> None:
        uit = continuiteit.toets_8k("8K H.265", netwerk_mbps=1250)
        self.assertTrue(uit["kan_netwerk"])
        self.assertEqual(uit["bitdiepte"], 10)

    def test_raw_haalt_een_tien_gigabit_netwerk_niet(self) -> None:
        uit = continuiteit.toets_8k("8K RAW (compressieloos)", netwerk_mbps=1250, schijf_mbps=2000)
        self.assertFalse(uit["kan_netwerk"])
        self.assertTrue(uit["kan_schijf"])
        self.assertFalse(uit["kan"])

    def test_rekent_de_benodigde_opslag_uit(self) -> None:
        # 12,5 MB/s maal 3600 s = 45 000 000 000 bytes voor één uur.
        uit = continuiteit.toets_8k("8K H.265", opname_uren=1.0)
        self.assertEqual(uit["benodigde_opslag_bytes"], 45_000_000_000)

    def test_te_weinig_ruimte_geeft_een_knelpunt(self) -> None:
        uit = continuiteit.toets_8k("8K H.265", opname_uren=1.0, vrije_ruimte_bytes=1_000_000)
        self.assertFalse(uit["past"])
        self.assertTrue(any("ruimte" in punt for punt in uit["knelpunten"]))

    def test_onbekende_bron_wordt_geweigerd(self) -> None:
        with self.assertRaises(continuiteit.ContinuiteitError) as fout:
            continuiteit.toets_8k("8K Verzonnen")
        self.assertIn("Kies uit", str(fout.exception))


class HdrTest(unittest.TestCase):
    """488 — HDR-workflow."""

    def test_acht_bit_haalt_de_eis_niet(self) -> None:
        uit = continuiteit.toets_hdr(bitdiepte=8, kleurruimte="rec709")
        self.assertFalse(uit["kan_innemen"])
        self.assertTrue(any("10 bits" in eis for eis in uit["eisen_niet_gehaald"]))

    def test_tien_bit_rec2020_haalt_de_eis(self) -> None:
        uit = continuiteit.toets_hdr(bitdiepte=10, kleurruimte="rec2020")
        self.assertTrue(uit["kan_innemen"])
        self.assertEqual(uit["eisen_niet_gehaald"], [])

    def test_noemt_de_grenzen_die_buiten_de_software_vallen(self) -> None:
        uit = continuiteit.toets_hdr(bitdiepte=10, kleurruimte="rec2020")
        self.assertTrue(uit["grenzen"])
        self.assertTrue(any("gradeert niets" in grens for grens in uit["grenzen"]))

    def test_te_lage_doorvoer_komt_erbij(self) -> None:
        uit = continuiteit.toets_hdr(bitdiepte=10, kleurruimte="rec2020",
                                     benodigde_mbps=400, doorvoer_mbps=100)
        self.assertFalse(uit["kan_innemen"])


class PlanTest(unittest.TestCase):
    """489-491 — plannen die eerlijk zeggen dat ze nog niet gebouwd zijn."""

    def test_de_drie_plannen_zijn_nog_niet_gebouwd(self) -> None:
        for functie in (continuiteit.plan_transcriptie, continuiteit.plan_beeldherkenning,
                        continuiteit.plan_scenedetectie):
            uit = functie()
            with self.subTest(functie=functie.__name__):
                self.assertFalse(uit["gebouwd"])
                self.assertTrue(uit["plan"])
                self.assertTrue(uit["grenzen"])
                self.assertIn("nog niet", uit["tekst"])

    def test_transcriptie_rekent_de_verwerkingstijd_uit(self) -> None:
        uit = continuiteit.plan_transcriptie(opname_uren=8.0, versnelling=8.0)
        self.assertEqual(uit["verwerking_minuten"], 60.0)

    def test_zonder_opname_uren_geen_tijdschatting(self) -> None:
        uit = continuiteit.plan_transcriptie()
        self.assertNotIn("verwerking_minuten", uit)


class KoppelvlakTest(unittest.TestCase):
    """496 — eigen koppelvlak."""

    def test_leest_de_echte_opdrachten_van_de_opdrachtregel(self) -> None:
        uit = continuiteit.koppelvlak_contract()
        self.assertGreater(uit["aantal_opdrachten"], 0)
        vlaggen = [opdracht["opdracht"] for opdracht in uit["opdrachten"]]
        self.assertIn("--bron", vlaggen)
        self.assertIn("--doel", vlaggen)

    def test_het_contract_houdt_de_velden_bij(self) -> None:
        uit = continuiteit.koppelvlak_contract()
        self.assertEqual(uit["aantal_velden"], len(continuiteit.KOPPELVLAK_VELDEN))
        namen = [veld["veld"] for veld in uit["velden"]]
        self.assertIn("kaart", namen)
        self.assertIn("bytes", namen)


class AfstandTest(unittest.TestCase):
    """498-499 — op afstand kijken, met beveiliging."""

    def test_status_op_afstand_rekent_de_gegevensstroom_uit(self) -> None:
        uit = continuiteit.status_op_afstand(poll_seconden=60, kijkers=2)
        self.assertGreater(uit["per_dag_bytes"], 0)
        self.assertFalse(uit["gebouwd"])

    def test_status_op_afstand_weigert_een_onmogelijk_interval(self) -> None:
        with self.assertRaises(continuiteit.ContinuiteitError):
            continuiteit.status_op_afstand(poll_seconden=0)

    def test_mobiel_noemt_de_beveiliging_die_erbij_hoort(self) -> None:
        uit = continuiteit.mobiel_toegang()
        self.assertFalse(uit["gebouwd"])
        self.assertTrue(uit["beveiliging"])
        self.assertTrue(any("tunnel" in eis for eis in uit["beveiliging"]))

    def test_meekijken_en_bedienen_zijn_gescheiden(self) -> None:
        stil = continuiteit.mobiel_toegang(mag_ingest_starten=False)
        wel = continuiteit.mobiel_toegang(mag_ingest_starten=True)
        self.assertFalse(any("starten" in recht for recht in stil["rechten"]))
        self.assertTrue(any("starten" in recht for recht in wel["rechten"]))


class BeschrijfTest(unittest.TestCase):
    """De tabel met alle veertien opties."""

    def test_beschrijf_noemt_alle_veertien_opties(self) -> None:
        tekst = continuiteit.beschrijf()
        self.assertEqual(len(continuiteit.OPTIES), 14)
        for nummer, titel, functie in continuiteit.OPTIES:
            with self.subTest(nummer=nummer):
                self.assertIn(str(nummer), tekst)
                self.assertIn(titel, tekst)
                self.assertIn(functie, tekst)
        self.assertIn("464", tekst)
        self.assertIn("499", tekst)

    def test_elke_optie_hoort_bij_een_groep(self) -> None:
        nummers = [nummer for nummer, _, _ in continuiteit.OPTIES]
        self.assertEqual(sorted(continuiteit.GROEP_X + continuiteit.GROEP_Z), sorted(nummers))


if __name__ == "__main__":
    unittest.main()
