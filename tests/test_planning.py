"""Tests voor het inlezen van een draaiplanning (CSV en ICS)."""
from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from klant.planning import (datum_uit, kaarten_uit, lees_planning, samenvatting, voor_datum,
                      voorstel_voor_ingest)

CSV_INHOUD = """datum;productie;kaart;operator;klant;bestemming
2026-12-15;Bruiloft Van Dijk;CAM-A-001;Tom;Familie Van Dijk;F:\\IRIS
2026-12-15;Sportdag Houtrust;CAM-B-014, CAM-B-015;Sanne;Gemeente;G:\\IRIS
16-12-2026;Bedrijfsfilm Kade;CAM-C-007;Tom;Kade BV;
2026-12-17;;;Tom;;
"""

ICS_INHOUD = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
DTSTART:20261215T090000
SUMMARY:Bruiloft Van Dijk
DESCRIPTION:kaart: CAM-A-001\\nklant: Familie Van Dijk
LOCATION:F:\\\\IRIS
ORGANIZER:Tom
END:VEVENT
BEGIN:VEVENT
DTSTART;VALUE=DATE:20261216
SUMMARY:Bedrijfsfilm Kade
LOCATION:CAM-C-007
END:VEVENT
BEGIN:VEVENT
DTSTART:20261218T090000
END:VEVENT
END:VCALENDAR
"""


class DatumEnKaartTests(unittest.TestCase):
    def test_datums_in_meerdere_vormen(self):
        self.assertEqual(datum_uit("2026-12-15"), "2026-12-15")
        self.assertEqual(datum_uit("15-12-2026"), "2026-12-15")
        self.assertEqual(datum_uit("15/12/2026"), "2026-12-15")
        self.assertEqual(datum_uit("2026-12-15T09:00:00"), "2026-12-15")
        self.assertIsNone(datum_uit("morgen"))
        self.assertIsNone(datum_uit(""))

    def test_kaartnummers_uit_een_veld(self):
        self.assertEqual(kaarten_uit("CAM-A-001, CAM-B-014 CAM-B-015"),
                         ["CAM-A-001", "CAM-B-014", "CAM-B-015"])
        self.assertEqual(kaarten_uit(""), [])
        # Een stationsletter of pad is geen kaartnummer.
        self.assertEqual(kaarten_uit("F:\\IRIS"), [])
        self.assertEqual(kaarten_uit("F"), [])


class CsvTests(unittest.TestCase):
    def test_planning_lezen_en_filteren(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "planning.csv"
            pad.write_text(CSV_INHOUD, encoding="utf-8")
            planning = lees_planning(pad)
            self.assertEqual(planning["soort"], "csv")
            self.assertEqual(planning["aantal"], 3)
            self.assertTrue(any("geen productie" in melding for melding in planning["warnings"]))
            dag = voor_datum(planning, "2026-12-15")
            self.assertEqual(len(dag), 2)
            self.assertEqual(dag[0]["productie"], "Bruiloft Van Dijk")
            self.assertEqual(dag[1]["kaarten"], ["CAM-B-014", "CAM-B-015"])

    def test_samenvatting_van_een_dag(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "planning.csv"
            pad.write_text(CSV_INHOUD, encoding="utf-8")
            overzicht = samenvatting(lees_planning(pad), date(2026, 12, 15))
            self.assertEqual(overzicht["datum"], "2026-12-15")
            self.assertEqual(overzicht["producties"], ["Bruiloft Van Dijk", "Sportdag Houtrust"])
            self.assertEqual(overzicht["kaarten"], ["CAM-A-001", "CAM-B-014", "CAM-B-015"])
            self.assertEqual(overzicht["klanten"], ["Familie Van Dijk", "Gemeente"])
            self.assertEqual(overzicht["aantal"], 2)

    def test_datum_in_een_ander_formaat_wordt_meegenomen(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "planning.csv"
            pad.write_text(CSV_INHOUD, encoding="utf-8")
            dag = voor_datum(lees_planning(pad), "2026-12-16")
            self.assertEqual(len(dag), 1)
            self.assertEqual(dag[0]["kaarten"], ["CAM-C-007"])

    def test_bestand_zonder_kopregel_wordt_gemeld(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "leeg.csv"
            pad.write_text("", encoding="utf-8")
            planning = lees_planning(pad)
            self.assertEqual(planning["aantal"], 0)
            self.assertTrue(planning["warnings"])

    def test_ontbrekend_bestand_geeft_duidelijke_fout(self):
        with self.assertRaises(ValueError):
            lees_planning("/bestaat/niet/planning.csv")


class IcsTests(unittest.TestCase):
    def test_ics_lezen(self):
        with tempfile.TemporaryDirectory() as tmp:
            pad = Path(tmp) / "planning.ics"
            pad.write_text(ICS_INHOUD, encoding="utf-8")
            planning = lees_planning(pad)
            self.assertEqual(planning["soort"], "ics")
            self.assertEqual(planning["aantal"], 2)
            eerste = voor_datum(planning, "2026-12-15")[0]
            self.assertEqual(eerste["productie"], "Bruiloft Van Dijk")
            self.assertEqual(eerste["kaarten"], ["CAM-A-001"])
            self.assertEqual(eerste["operator"], "Tom")
            tweede = voor_datum(planning, "2026-12-16")[0]
            self.assertEqual(tweede["kaarten"], ["CAM-C-007"])
            self.assertTrue(any("titel ontbreekt" in melding for melding in planning["warnings"]))


class VoorstelTests(unittest.TestCase):
    def _planning(self, tmp: str) -> dict:
        pad = Path(tmp) / "planning.csv"
        pad.write_text(CSV_INHOUD, encoding="utf-8")
        return lees_planning(pad)

    def test_voorstel_vult_lege_velden_aan(self):
        with tempfile.TemporaryDirectory() as tmp:
            voorstel = voorstel_voor_ingest(self._planning(tmp), datum="2026-12-15")
            self.assertFalse(voorstel["gevonden"], "twee draaidagen vragen een keuze")

    def test_voorstel_kiest_op_productie(self):
        with tempfile.TemporaryDirectory() as tmp:
            voorstel = voorstel_voor_ingest(self._planning(tmp), datum="2026-12-15",
                                            productie="sportdag houtrust")
            self.assertTrue(voorstel["gevonden"])
            self.assertEqual(voorstel["kaart"], "CAM-B-014")
            self.assertEqual(voorstel["operator"], "Sanne")
            self.assertIn("Sportdag Houtrust", voorstel["melding"])

    def test_voorstel_kiest_op_kaartnummer(self):
        with tempfile.TemporaryDirectory() as tmp:
            voorstel = voorstel_voor_ingest(self._planning(tmp), datum="2026-12-15",
                                            kaart="CAM-A-001")
            self.assertTrue(voorstel["gevonden"])
            self.assertEqual(voorstel["productie"], "Bruiloft Van Dijk")
            self.assertEqual(voorstel["klant"], "Familie Van Dijk")

    def test_ingevulde_velden_blijven_staan(self):
        with tempfile.TemporaryDirectory() as tmp:
            voorstel = voorstel_voor_ingest(self._planning(tmp), datum="2026-12-15",
                                            productie="Sportdag Houtrust", kaart="EIGEN-01")
            self.assertEqual(voorstel["kaart"], "EIGEN-01")
            self.assertEqual(voorstel["productie"], "Sportdag Houtrust")


if __name__ == "__main__":
    unittest.main()
