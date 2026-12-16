"""Tests voor de schijfcontrole, het vervangingsadvies en de temperatuurbewaking.

De cijfers komen op een echte machine uit het besturingssysteem; hier wordt de
lezer vervangen door een vaste bron, zodat de regels zelf te toetsen zijn zonder
de schijven van de computer aan te raken.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from opslag import drive_health
import werdens_media_ingest as ingest


def lezer_met(**waarden):
    def lezer(_pad=None, **_extra):
        stand = {"bekend": True, "temperatuur_c": 35.0, "gezondheid": "Healthy",
                 "slijtage_procent": 5, "draaiuren": 1000, "pad": str(_pad)}
        stand.update(waarden)
        return stand

    return lezer


class AdviesTests(unittest.TestCase):
    def test_gezonde_schijf_geeft_geen_advies(self):
        advies, reden = drive_health.vervangingsadvies(lezer_met()(None))
        self.assertEqual(advies, "geen")
        self.assertIn("geen aanleiding", reden)

    def test_slijtage_geeft_advies_binnenkort(self):
        advies, reden = drive_health.vervangingsadvies(lezer_met(slijtage_procent=85)(None))
        self.assertEqual(advies, "binnenkort")
        self.assertIn("slijtage", reden)

    def test_zeer_versleten_schijf_moet_weg(self):
        advies, _reden = drive_health.vervangingsadvies(lezer_met(slijtage_procent=97)(None))
        self.assertEqual(advies, "nu")

    def test_oude_schijf_en_twee_redenen_geven_advies_nu(self):
        advies, reden = drive_health.vervangingsadvies(
            lezer_met(draaiuren=6 * 365 * 24, temperatuur_c=64.0)(None))
        self.assertEqual(advies, "nu")
        self.assertIn("draaiuren", reden)
        self.assertIn("temperatuur", reden)

    def test_onbekende_schijf_geeft_onbekend(self):
        advies, reden = drive_health.vervangingsadvies({"bekend": False, "note": "geen gegevens"})
        self.assertEqual(advies, "onbekend")
        self.assertEqual(reden, "geen gegevens")


class ControleTests(unittest.TestCase):
    def test_schijfcontrole_meldt_warme_schijf(self):
        rapport = drive_health.schijfcontrole(["/mnt/ssd1"], lezer=lezer_met(temperatuur_c=68.0))
        self.assertEqual(len(rapport["schijven"]), 1)
        self.assertTrue(any("warm" in melding for melding in rapport["warnings"]))

    def test_schijfcontrole_meldt_onbekend_zonder_te_verzinnen(self):
        rapport = drive_health.schijfcontrole(["/mnt/ssd1"],
                                              lezer=lambda _pad=None, **_e: {"bekend": False,
                                                                             "note": "geen opslaggegevens"})
        self.assertEqual(rapport["schijven"][0]["advies"], "onbekend")
        self.assertTrue(any("niet te lezen" in melding for melding in rapport["warnings"]))

    def test_schijfcontrole_opdracht_werkt_zonder_schijven(self):
        with self.assertRaises(ValueError):
            ingest.schijf_controle_opdracht([])

    def test_temperatuurbewaking_verzamelt_metingen(self):
        bewaking = drive_health.Temperatuurbewaking(["/mnt/ssd1", "/mnt/ssd2"],
                                                    lezer=lezer_met(temperatuur_c=70.0),
                                                    interval=0.05)
        with bewaking:
            pass
        samenvatting = bewaking.samenvatting()
        self.assertGreaterEqual(samenvatting["metingen"], 2)
        self.assertEqual(samenvatting["hoogste_temperatuur_c"], 70.0)
        self.assertTrue(any("70 °C" in melding for melding in samenvatting["meldingen"]))

    def test_temperatuurbewaking_zwijgt_zonder_gegevens(self):
        bewaking = drive_health.Temperatuurbewaking(["/mnt/ssd1"],
                                                    lezer=lambda _pad=None, **_e: {"bekend": False},
                                                    interval=0.05)
        with bewaking:
            pass
        samenvatting = bewaking.samenvatting()
        self.assertEqual(samenvatting["metingen"], 0)
        self.assertEqual(samenvatting["meldingen"], [])


class IngestMetSchijfcontroleTests(unittest.TestCase):
    def _kaart(self, root: Path) -> Path:
        bron = root / "card"
        bron.mkdir()
        for nummer in range(2):
            (bron / f"clip{nummer}.mov").write_bytes(b"beeld" * 500)
        return bron

    def test_ingest_neemt_schijfgegevens_en_temperatuur_mee(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bron = self._kaart(root)
            a, b = root / "a", root / "b"
            a.mkdir()
            b.mkdir()
            result = ingest.ingest_card(bron, [a, b], "KAART-8", "Draaidag 8",
                                        health_reader=lezer_met(temperatuur_c=66.0),
                                        temperature_interval=0.05,
                                        temperature_limit=60.0)
            self.assertEqual(result["status"], "verified")
            self.assertTrue(result["drive_health"]["schijven"][0]["bekend"])
            self.assertEqual(result["temperature"]["hoogste_temperatuur_c"], 66.0)
            self.assertTrue(any("66 °C" in w for w in result["warnings"]))

    def test_ingest_zonder_schijfcontrole_blijft_werken(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bron = self._kaart(root)
            a, b = root / "a", root / "b"
            a.mkdir()
            b.mkdir()
            result = ingest.ingest_card(bron, [a, b], "KAART-9", "Draaidag 9",
                                        health_check=False)
            self.assertEqual(result["status"], "verified")
            self.assertIsNone(result["drive_health"])
            self.assertEqual(result["temperature"]["metingen"], 0)

    def test_onleesbare_schijfgegevens_houden_de_ingest_niet_tegen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bron = self._kaart(root)
            a, b = root / "a", root / "b"
            a.mkdir()
            b.mkdir()
            result = ingest.ingest_card(bron, [a, b], "KAART-10", "Draaidag 10",
                                        health_reader=lambda _pad=None,
                                        **_e: {"bekend": False, "note": "geen opslaggegevens"})
            self.assertEqual(result["status"], "verified")
            self.assertTrue(any("niet te lezen" in w for w in result["warnings"]))


if __name__ == "__main__":
    unittest.main()
