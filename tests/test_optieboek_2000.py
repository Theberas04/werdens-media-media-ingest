"""Toets op het vijfde optieboek (1001 tot en met 2000).

Het boek is bulkwerk van duizend regels: vijftig groepen van precies twintig, elke optie met een
eigen naam. Deze test bewaakt de vorm waarin het document gelezen wordt, zodat een verkeerd aantal
of een dubbele naam niet pas opvalt als Tom een nummer aanwijst dat naar iets anders wijst.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

WORTEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORTEL / "tools"))

from make_2000_opties_pdf import START, TOP10, groepen, nummers_per_naam  # noqa: E402

EERSTE, LAATSTE = 1001, 2000
AANTAL_GROEPEN, PER_GROEP = 50, 20


class Optieboek2000Test(unittest.TestCase):
    def test_vijftig_groepen_van_twintig(self):
        lijst = groepen()
        self.assertEqual(len(lijst), AANTAL_GROEPEN)
        for letter, titel, items in lijst:
            self.assertEqual(len(items), PER_GROEP, f"groep {letter} ({titel})")
            self.assertTrue(titel.strip(), f"groep {letter} heeft geen titel")

    def test_groepsletters_zijn_uniek_en_lopen_door_op_de_eerdere_boeken(self):
        letters = [letter for letter, _t, _i in groepen()]
        self.assertEqual(len(set(letters)), AANTAL_GROEPEN, "dubbele groepsletter")
        # De eerdere boeken gebruikten A–Z (250- en 500-boek) en AA–AZ (vierde boek); dit boek mag
        # daar niet door elkaar mee lopen.
        self.assertNotIn("A", letters)
        self.assertNotIn("AA", letters)
        self.assertEqual(letters[0], "BA")

    def test_duizend_unieke_namen_op_de_juiste_nummers(self):
        index = nummers_per_naam()
        self.assertEqual(len(index), 1000)
        self.assertEqual(min(index.values()), EERSTE)
        self.assertEqual(max(index.values()), LAATSTE)
        namen = list(index)
        self.assertEqual(len(set(namen)), len(namen), "dubbele optienaam")

    def test_elke_regel_heeft_een_korte_naam_en_een_echte_uitleg(self):
        for letter, _titel, items in groepen():
            for naam, uitleg in items:
                with self.subTest(groep=letter, optie=naam):
                    self.assertTrue(2 <= len(naam.split()) <= 8, f"naam te kort of te lang: {naam}")
                    self.assertNotIn("|", naam)
                    self.assertNotIn("|", uitleg)
                    self.assertGreaterEqual(len(uitleg), 40)
                    self.assertLessEqual(len(uitleg), 260)
                    self.assertTrue(uitleg.endswith("."), f"uitleg zonder punt: {naam}")

    def test_geen_emoji_in_de_inhoud(self):
        for _letter, _titel, items in groepen():
            for naam, uitleg in items:
                for teken in naam + uitleg:
                    self.assertLess(ord(teken), 0x2500, f"onverwacht teken in {naam}")

    def test_top10_wijst_naar_bestaande_opties(self):
        index = nummers_per_naam()
        self.assertEqual(len(TOP10), 10)
        for letter, naam, waarom in TOP10:
            self.assertIn(naam, index, f"top 10 noemt een optie die niet bestaat: {naam}")
            self.assertTrue(waarom.strip())
            self.assertIn(letter, [l for l, _t, _i in groepen()])

    def test_documenten_staan_in_de_repo(self):
        for naam in ("opties-1001-2000.pdf", "opties-1001-2000.html"):
            pad = WORTEL / "docs" / naam
            self.assertTrue(pad.is_file(), f"{naam} ontbreekt")
            self.assertGreater(pad.stat().st_size, 1000, f"{naam} is leeg")
        self.assertTrue((WORTEL / "docs" / "opties-1001-2000.pdf").read_bytes().startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
