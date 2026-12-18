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


    def test_de_pijplijn_neemt_de_versie_uit_de_software_en_niet_uit_een_vast_getal(self):
        """Een leeg gelaten invoerveld publiceerde elke release onder dezelfde oude versie.

        De workflow had ``default: 0.5.0``; een handmatige start zonder versie-invoer zette daardoor
        alles onder de tag v0.5.0, met clobber erover heen. De versie komt nu uit APP_VERSION.
        """
        workflow = (REPO / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        invoer = re.search(r"inputs:\s*\n\s*version:\n(?:.*\n)*?\s*type: string", workflow)
        self.assertIsNotNone(invoer, "geen versie-invoer in de workflow gevonden")
        self.assertIn('default: ""', invoer.group(0),
                      "de versie-invoer hoort geen vast getal als standaard te hebben")
        self.assertNotRegex(workflow, r"default: \d+\.\d+\.\d+",
                            "er hoort geen releaseversie in de pijplijn te staan")
        self.assertIn("APP_VERSION", workflow,
                      "de pijplijn hoort de versie uit de software te lezen")
        self.assertNotIn("VERSION: ${{ inputs.version }}", workflow,
                         "de release hoort niet rechtstreeks op het invoerveld te leunen")

    def test_de_workflow_is_geldige_yaml(self):
        try:
            import yaml
        except ImportError:  # pragma: no cover - PyYAML staat niet altijd op de machine
            self.skipTest("PyYAML staat niet op deze machine")
        inhoud = (REPO / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        gegevens = yaml.safe_load(inhoud)
        self.assertIn("workflow_dispatch", gegevens.get(True) or gegevens.get("on") or {})


if __name__ == "__main__":
    unittest.main()
