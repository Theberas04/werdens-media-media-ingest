"""Toetsen op het kofferscherm: het dashboard volgt de flightcase ook als hij ergens anders staat.

De echte waarde van dit scherm zit in twee gevallen die je niet met de hand kunt narekenen: een
koffer die op een vreemd netwerk staat (dan is er geen rechtstreeks antwoord), en het einde van een
ingest (dan moet de status op rust gaan met de uitkomst erbij). Die twee worden hier getoetst met
een klein neponderdashboard, zonder venster, zoals elders in deze map ook gebeurt.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from applicatie import dashboard_ui
from applicatie.app_settings import SettingsStore
from applicatie.dashboard_ui import VIEWS, MediaIngestDashboard
from applicatie.kofferstatus import bouw_status, lees_status, schrijf_status


class NepDashboard:
    """Net genoeg van het dashboard om de koffermethoden te kunnen aanroepen.

    De methoden van het echte dashboard worden onveranderd gebruikt; dit object vult alleen de
    attributen (instellingen, proefmodus) en de terugverwijzingen aan die ze nodig hebben.
    """

    def __init__(self, settings):
        self.settings = settings
        self.test_mode = True

    def _koffer_pad(self):
        return MediaIngestDashboard._koffer_pad(self)

    def _koffer_doel(self):
        return MediaIngestDashboard._koffer_doel(self)

    def _koffer_hartslag(self):
        return MediaIngestDashboard._koffer_hartslag(self)


class KofferschermTest(unittest.TestCase):
    def setUp(self):
        self.tijdelijk = tempfile.TemporaryDirectory()
        self.map = Path(self.tijdelijk.name)
        self.settings = SettingsStore(self.map / "settings.json")
        self.settings.set("koffer_status_pad", str(self.map / "kofferstatus.json"))
        self.dashboard = NepDashboard(self.settings)

    def tearDown(self):
        hartslag = getattr(self.dashboard, "_hartslag", None)
        if hartslag is not None:
            hartslag.stop(nog_een_keer=False)
        self.tijdelijk.cleanup()

    def test_het_scherm_staat_in_de_navigatie_en_heeft_de_knoppen(self):
        self.assertIn("koffer", dict(VIEWS))
        for naam in ("_render_koffer", "_koffer_stand", "_koffer_hartslag", "_koffer_afgerond",
                     "_start_statusdienst", "_stop_statusdienst", "_publiceer_kofferstatus",
                     "_meet_schijven", "_teken_koffers", "_koffer_detail"):
            self.assertTrue(callable(getattr(MediaIngestDashboard, naam, None)),
                            f"het kofferscherm mist {naam}")

    def test_statuspad_volgt_de_instelling(self):
        self.assertEqual(MediaIngestDashboard._koffer_pad(self.dashboard),
                         self.map / "kofferstatus.json")
        self.assertIsNone(MediaIngestDashboard._koffer_doel(self.dashboard))
        self.settings.set("koffer_publiceer_doel", str(self.map / "cloud"))
        self.assertEqual(MediaIngestDashboard._koffer_doel(self.dashboard), self.map / "cloud")

    def test_hartslag_zet_de_status_op_rust_met_de_uitkomst(self):
        hartslag = MediaIngestDashboard._koffer_hartslag(self.dashboard)
        hartslag.bijwerken(activiteit="inname", kaart="CAM-A-001", voortgang={"percent": 61.5})
        MediaIngestDashboard._koffer_afgerond(self.dashboard, "ok", {"files_copied": 214})
        gelezen = lees_status(hartslag.pad)
        self.assertEqual(gelezen["status"]["activiteit"], "rust")
        self.assertEqual(gelezen["status"]["laatste_controle"]["uitkomst"], "geslaagd")
        self.assertEqual(gelezen["status"]["laatste_controle"]["bestanden"], 214)
        # De voortgang wordt weggelaten in plaats van op nul gezet: een nul zou als "klaar" lezen,
        # terwijl het hier "deze koffer doet nu niets" betekent.
        self.assertNotIn("voortgang", gelezen["status"])

    def test_mislukte_ingest_komt_als_fout_in_de_status(self):
        hartslag = MediaIngestDashboard._koffer_hartslag(self.dashboard)
        MediaIngestDashboard._koffer_afgerond(self.dashboard, "error", "OSError: schijf vol")
        gelezen = lees_status(hartslag.pad)
        self.assertEqual(gelezen["status"]["activiteit"], "fout")
        self.assertIn("mislukt", gelezen["status"]["laatste_controle"]["uitkomst"])

    def test_onbereikbare_koffer_zonder_doel_is_eerlijk_geen_antwoord(self):
        gelezen = MediaIngestDashboard._koffer_stand(
            self.dashboard, {"naam": "set", "adres": "192.0.2.1", "url": "http://192.0.2.1:8080/status.json"})
        self.assertFalse(gelezen["gevonden"])
        self.assertIn("geen antwoord", gelezen["reden"])
        self.assertEqual(gelezen["naam"], "set")

    def test_onbereikbare_koffer_valt_terug_op_de_laatst_gepubliceerde_stand(self):
        doel = self.map / "cloud"
        schrijf_status(doel / "kofferstatus-set.json",
                       bouw_status(machine="Koffer-Set", activiteit="inname", kaart="CAM-B-002",
                                   voortgang={"percent": 22.0}))
        self.settings.set("koffer_publiceer_doel", str(doel))
        gelezen = MediaIngestDashboard._koffer_stand(
            self.dashboard, {"naam": "set", "adres": "192.0.2.1", "url": "http://192.0.2.1:8080/status.json"})
        self.assertTrue(gelezen["gevonden"])
        self.assertEqual(gelezen["status"]["machine"], "Koffer-Set")
        self.assertIn("laatst gepubliceerde stand", gelezen["reden"])

    def test_detailregel_wint_de_gegevens_uit_het_bericht(self):
        detail = MediaIngestDashboard._koffer_detail(self.dashboard, bouw_status(
            machine="K", versie="0.9.34", voortgang={"percent": 40.0, "files_total": 100, "mbps": 512.5},
            schijven=[{"naam": "ssd-a", "meetbaar": True, "vrij_procent": 62.0, "oordeel": "ruim"}],
            waarschuwingen=["schijf B bijna vol"], laatste_controle={"uitkomst": "geslaagd"}))
        self.assertIn("versie 0.9.34", detail)
        self.assertIn("40.0% van 100 bestanden", detail)
        self.assertIn("512.5 MB/s", detail)
        self.assertIn("ssd-a: 62.0% vrij (ruim)", detail)
        self.assertIn("laatste ingest: geslaagd", detail)
        self.assertIn("let op: schijf B bijna vol", detail)

    def test_detailregel_zegt_het_als_er_niets_is(self):
        self.assertIn("Nog geen bericht", MediaIngestDashboard._koffer_detail(self.dashboard, None))
        self.assertIn("Geen bijzonderheden",
                      MediaIngestDashboard._koffer_detail(self.dashboard,
                                                          bouw_status(machine="K")))

    def test_diensttekst_noemt_de_poort_uit_de_instellingen(self):
        tekst = MediaIngestDashboard._koffer_dienst_tekst(self.dashboard)
        self.assertIn("staat uit", tekst)
        self.assertIn(str(self.settings.get("koffer_poort")), tekst)

    def test_instellingen_weigeren_een_kapotte_kofferlijst(self):
        self.settings.set("koffers", "set=192.168.1.40, montage=192.168.1.41:8080")
        self.assertEqual(self.settings.get("koffers"), "set=192.168.1.40, montage=192.168.1.41:8080")
        with self.assertRaises(ValueError):
            self.settings.set("koffers", "set=192.168.1.40, kapot=")
        with self.assertRaises(ValueError):
            self.settings.set("koffer_poort", 70000)


class KoffersInDeInstellingenTest(unittest.TestCase):
    def test_de_standaardlijst_is_leeg_en_de_poort_klopt(self):
        with tempfile.TemporaryDirectory() as tijdelijk:
            settings = SettingsStore(Path(tijdelijk) / "settings.json")
            self.assertEqual(settings.get("koffers"), "")
            self.assertEqual(settings.get("koffer_poort"), 8080)
            self.assertFalse(settings.get("koffer_dienst"))


if __name__ == "__main__":
    unittest.main()
