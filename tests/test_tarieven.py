"""Tests voor de prijslijst, pakketten en kostenberekening."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from klant.tarieven import (OMSCHRIJVINGEN, PAKKETTEN, TARIEVEN, bereken_kosten, kosten_csv, laad_tarieven,
                      prijslijst_regels)

WORTEL = Path(__file__).resolve().parent.parent


class BerekeningTests(unittest.TestCase):
    def test_losse_posten_tellen_op(self):
        uitslag = bereken_kosten(terabytes=2.0, uren=3.0, voorrijkosten=True)
        verwacht = 2.0 * (TARIEVEN["innemen_per_tb"] + TARIEVEN["archiveren_per_tb"]
                          + TARIEVEN["uploaden_per_tb"]) + 3.0 * TARIEVEN["uur_op_locatie"] \
            + TARIEVEN["voorrijkosten"]
        self.assertEqual(uitslag["subtotaal"], round(verwacht, 2))
        self.assertEqual(len(uitslag["posten"]), 5)
        self.assertEqual(uitslag["btw"], round(uitslag["subtotaal"] * 0.21, 2))
        self.assertEqual(uitslag["totaal"], round(uitslag["subtotaal"] + uitslag["btw"], 2))

    def test_zonder_aantallen_geen_posten(self):
        uitslag = bereken_kosten()
        self.assertEqual(uitslag["posten"], [])
        self.assertEqual(uitslag["totaal"], 0.0)
        self.assertTrue(uitslag["toelichting"])

    def test_korting_gaat_voor_de_btw(self):
        uitslag = bereken_kosten(uren=10.0, korting_percentage=10.0)
        zelf = 10.0 * TARIEVEN["uur_op_locatie"]
        self.assertEqual(uitslag["korting"], round(zelf * 0.10, 2))
        self.assertEqual(uitslag["btw"], round((zelf - zelf * 0.10) * 0.21, 2))

    def test_negatieve_invoer_wordt_geweigerd(self):
        with self.assertRaises(ValueError):
            bereken_kosten(uren=-1.0)
        with self.assertRaises(ValueError):
            bereken_kosten(korting_percentage=-5.0)
        with self.assertRaises(ValueError):
            bereken_kosten(korting_percentage=100.0)

    def test_pakket_geeft_vaste_prijs_met_inhoud(self):
        uitslag = bereken_kosten(terabytes=1.5, uren=3.0, pakket="klein")
        self.assertEqual(uitslag["subtotaal"], PAKKETTEN["klein"]["prijs"])
        self.assertEqual(len(uitslag["posten"]), 1)
        self.assertEqual(len(uitslag["toelichting"]), len(PAKKETTEN["klein"]["inhoud"]))
        self.assertIn("2 TB", uitslag["toelichting"][0])

    def test_pakket_buiten_zijn_grenzen_wordt_geweigerd(self):
        with self.assertRaises(ValueError):
            bereken_kosten(terabytes=3.0, pakket="klein")
        with self.assertRaises(ValueError):
            bereken_kosten(uren=11.0, pakket="groot")
        with self.assertRaises(ValueError):
            bereken_kosten(pakket="middelgroot")

    def test_eigen_tarief_wordt_gebruikt(self):
        uitslag = bereken_kosten(uren=2.0, tarieven={**TARIEVEN, "uur_op_locatie": 100.0,
                                                     "btw_percentage": 0.0})
        self.assertEqual(uitslag["subtotaal"], 200.0)
        self.assertEqual(uitslag["btw"], 0.0)
        self.assertEqual(uitslag["totaal"], 200.0)


class TarievenbestandTests(unittest.TestCase):
    def test_ontbrekend_bestand_geeft_de_standaardtarieven(self):
        self.assertEqual(laad_tarieven("/bestaat/niet.json"), TARIEVEN)

    def test_eigen_tarief_wordt_gelezen(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "tarieven.json"
            pad.write_text(json.dumps({"uur_op_locatie": 72.5, "onbekend": 3}), encoding="utf-8")
            prijzen = laad_tarieven(pad)
            self.assertEqual(prijzen["uur_op_locatie"], 72.5)
            self.assertEqual(prijzen["innemen_per_tb"], TARIEVEN["innemen_per_tb"])
            self.assertNotIn("onbekend", prijzen)

    def test_onzin_in_het_bestand_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "tarieven.json"
            pad.write_text(json.dumps({"uur_op_locatie": "veel"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                laad_tarieven(pad)
            pad.write_text(json.dumps({"uren": -1}), encoding="utf-8")
            self.assertEqual(laad_tarieven(pad), TARIEVEN)
            pad.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                laad_tarieven(pad)


class UitvoerTests(unittest.TestCase):
    def test_csv_opent_in_excel_vorm(self):
        uitslag = bereken_kosten(terabytes=1.0, uren=2.0)
        with tempfile.TemporaryDirectory() as tmp:
            pad = kosten_csv(uitslag, Path(tmp) / "kosten.csv")
            ruw = pad.read_bytes()
            self.assertTrue(ruw.startswith(b"\xef\xbb\xbf"), "UTF-8 met BOM voor Excel")
            tekst = pad.read_text(encoding="utf-8-sig")
            self.assertIn("Omschrijving;Aantal;Eenheid;Tarief;Bedrag", tekst)
            self.assertIn(f"Totaal;;;;{uitslag['totaal']:.2f}", tekst)

    def test_prijslijst_noemt_alle_diensten_en_pakketten(self):
        regels = prijslijst_regels()
        self.assertEqual(len(regels), len(OMSCHRIJVINGEN) + 1 + len(PAKKETTEN) + 1)
        self.assertTrue(any("Innemen van kaarten" in regel for regel in regels))
        self.assertTrue(any("Pakket grote productie" in regel for regel in regels))

    def test_opdrachtregel_toont_een_berekening(self):
        uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                              "--kosten", "--tb", "2", "--uren", "4"], capture_output=True,
                             text=True, cwd=WORTEL)
        self.assertEqual(uit.returncode, 0, uit.stderr)
        uitslag = json.loads(uit.stdout)
        self.assertEqual(uitslag["terabytes"], 2.0)
        self.assertEqual(uitslag["uren"], 4.0)
        self.assertTrue(uitslag["totaal"] > 0)

    def test_opdrachtregel_weigert_een_te_groot_pakket(self):
        uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                              "--kosten", "--pakket", "klein", "--tb", "5"], capture_output=True,
                             text=True, cwd=WORTEL)
        self.assertEqual(uit.returncode, 2)
        self.assertIn("dekt tot", uit.stderr)

    def test_opdrachtregel_toont_de_prijslijst(self):
        uit = subprocess.run([sys.executable, str(WORTEL / "werdens_media_ingest.py"),
                              "--prijslijst"], capture_output=True, text=True, cwd=WORTEL)
        self.assertEqual(uit.returncode, 0, uit.stderr)
        self.assertIn("per TB", uit.stdout)


if __name__ == "__main__":
    unittest.main()
