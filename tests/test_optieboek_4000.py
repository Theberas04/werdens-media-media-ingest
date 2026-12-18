"""Toets op het zevende optieboek (3001 tot en met 4000).

Dit boek gaat over het werk na de inname en over het bedrijf eromheen: kunstmatige intelligentie en
beeldherkenning, spraak en ondertiteling, zoeken en taggen, multicamera en virtuele productie, live
en audio, effecten, archief en langetermijnopslag, koppelingen, het klantportaal en review, marketing
en sociale formaten, de soorten producties, verhuur en onderhoud, energie en certificering,
verzekering en contracten, facturen en uren, planning en veiligheid, reizen en meerdere vestigingen,
automatisering en meldingen, stuurinformatie, zoeken en versies, hergebruik, kwaliteitscontrole en
het opvangen van fouten.

De test bewaakt de vorm waarin het document gelezen wordt: vijftig groepen van precies twintig, duizend
unieke nummers, en geen enkele naam die al in een van de zes eerdere boeken stond. Zonder die laatste
controle kan een nieuw boek stilletjes hetzelfde voorstellen als een ouder boek.
"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

WORTEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORTEL / "tools"))

from make_4000_opties_pdf import START, TOP10, groepen, nummers_per_naam  # noqa: E402

EERSTE, LAATSTE = 3001, 4000
AANTAL_GROEPEN, PER_GROEP = 50, 20

#: De boeken die eerder verschenen. Hun namen mogen hier niet nog eens opduiken.
EERDERE_BOEKEN = ("make_opties_pdf.py", "make_250_opties_pdf.py", "make_500_opties_pdf.py",
                  "make_1000_opties_pdf.py", "make_2000_opties_pdf.py", "make_3000_opties_pdf.py")


def _namen_uit_eerder() -> set[str]:
    namen: set[str] = set()
    for bestand in EERDERE_BOEKEN:
        pad = WORTEL / "tools" / bestand
        spec = importlib.util.spec_from_file_location("eerder_" + pad.stem, pad)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        ruw = getattr(mod, "RUWE_GROEPEN", None) or getattr(mod, "GROUPS")
        for _letter, _titel, blok in ruw:
            if isinstance(blok, str):
                regels = [r for r in blok.strip().splitlines() if r.strip()]
                namen.update(r.split("|")[0].strip().casefold() for r in regels)
            else:
                for item in blok:
                    naam = item[0] if isinstance(item, (tuple, list)) else item
                    namen.add(str(naam).strip().casefold())
    return namen


class Optieboek4000Test(unittest.TestCase):
    def test_vijftig_groepen_van_twintig(self):
        lijst = groepen()
        self.assertEqual(len(lijst), AANTAL_GROEPEN)
        for letter, titel, items in lijst:
            self.assertEqual(len(items), PER_GROEP, f"groep {letter} ({titel})")
            self.assertTrue(titel.strip(), f"groep {letter} heeft geen titel")

    def test_groepsletters_zijn_uniek_en_lopen_door_op_de_eerdere_boeken(self):
        letters = [letter for letter, _t, _i in groepen()]
        self.assertEqual(len(set(letters)), AANTAL_GROEPEN, "dubbele groepsletter")
        self.assertEqual(letters[0], "EW")
        self.assertEqual(letters[-1], "GT")
        # De eerdere boeken gebruikten A-H (eerste boek), A-Z en AA-AZ (vierde), BA-CX (vijfde) en
        # CY-EV (zesde); dit boek mag daar niet door elkaar mee lopen.
        for teken in ("CY", "EV", "BA", "AA"):
            self.assertNotIn(teken, letters)
        for letter in letters:
            self.assertIn(letter[0], "EFG", f"letter buiten het zevende boek: {letter}")

    def test_duizend_unieke_namen_op_de_juiste_nummers(self):
        index = nummers_per_naam()
        self.assertEqual(len(index), 1000)
        self.assertEqual(min(index.values()), EERSTE)
        self.assertEqual(max(index.values()), LAATSTE)
        self.assertEqual(len(set(index)), len(index), "dubbele optienaam")

    def test_geen_naam_uit_een_van_de_zes_eerdere_boeken(self):
        eerdere = _namen_uit_eerder()
        self.assertGreater(len(eerdere), 2000, "de eerdere boeken leverden te weinig namen op")
        dubbel = sorted(naam for naam in nummers_per_naam() if naam.casefold() in eerdere)
        self.assertEqual(dubbel, [], f"namen die al in een eerder boek staan: {dubbel}")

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
        for naam in ("opties-3001-4000.pdf", "opties-3001-4000.html"):
            pad = WORTEL / "docs" / naam
            self.assertTrue(pad.is_file(), f"{naam} ontbreekt")
            self.assertGreater(pad.stat().st_size, 1000, f"{naam} is leeg")
        self.assertTrue((WORTEL / "docs" / "opties-3001-4000.pdf").read_bytes().startswith(b"%PDF"))
        self.assertEqual(START, EERSTE)


if __name__ == "__main__":
    unittest.main()
