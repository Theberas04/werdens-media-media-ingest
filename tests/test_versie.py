"""Het versienummer staat op drie plekken: in de software, op de badge in de README en als kop van
de bovenste sectie in het CHANGELOG. Ze liepen uit elkaar (de kop van het dashboard meldde nog
v0.9.12 terwijl de release allang verder was), en dat is op een schermafdruk te zien. Deze test
houdt ze bij elkaar.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from applicatie.dashboard_ui import APP_VERSION

REPO = Path(__file__).resolve().parents[1]
PATROON = re.compile(r"^\d+\.\d+\.\d+$")


class VersieTests(unittest.TestCase):
    def test_het_versienummer_heeft_de_juiste_vorm(self):
        self.assertRegex(APP_VERSION, PATROON)

    def test_de_badge_in_de_readme_komt_overeen(self):
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        gevonden = re.search(r"release-v(\d+\.\d+\.\d+)", readme)
        self.assertIsNotNone(gevonden, "geen release-badge in de README gevonden")
        self.assertEqual(gevonden.group(1), APP_VERSION,
                         "de badge in de README en het versienummer in de software lopen uiteen")

    def test_de_bovenste_sectie_van_het_changelog_komt_overeen(self):
        changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
        koppen = re.findall(r"^## (\d+\.\d+\.\d+)", changelog, re.M)
        self.assertTrue(koppen, "geen versiekop in het CHANGELOG gevonden")
        self.assertEqual(koppen[0], APP_VERSION,
                         "het CHANGELOG begint niet bij het versienummer van de software")

    def test_elk_versienummer_in_het_changelog_is_uniek_en_loopt_af(self):
        changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
        koppen = re.findall(r"^## (\d+\.\d+\.\d+)", changelog, re.M)
        self.assertEqual(len(koppen), len(set(koppen)), "een versienummer staat er twee keer in")
        nieuw = [tuple(int(deel) for deel in versie.split(".")) for versie in koppen]
        self.assertEqual(nieuw, sorted(nieuw, reverse=True),
                         "het CHANGELOG hoort met de nieuwste versie bovenaan te staan")


if __name__ == "__main__":
    unittest.main()
