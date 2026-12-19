"""Toets dat de documenten er niet meer in zitten, en er ook niet in kunnen terugkomen.

De documenten (de twaalf PDF's) zijn op verzoek van de eigenaar uit de software en van de schijven
gehaald. Deze toets bewaakt dat: geen enkel PDF in de projectmap, de documentatielijst leeg, en een
controle in de schijf-bouwer die een teruggekomen document laat mislukken in plaats van het stil op
de schijf van een klant te zetten.
"""
from __future__ import annotations

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class GeenDocumentenTest(unittest.TestCase):
    def test_geen_pdf_in_de_projectmap(self):
        """Er hoort geen enkel document meer in de software te staan."""
        gevonden = [str(pad.relative_to(REPO)) for pad in REPO.rglob("*.pdf")
                    if ".git" not in pad.parts and ".venv" not in pad.parts]
        self.assertEqual(gevonden, [],
                         f"deze documenten horen niet meer in de software: {gevonden}")

    def test_de_documentenlijst_is_leeg(self):
        from applicatie.documentatie import DOCUMENTEN_PADEN

        self.assertEqual(tuple(DOCUMENTEN_PADEN), (),
                         "er mag niet meer naar documentbestanden verwezen worden")

    def test_de_schijf_bouwer_controleert_op_documenten(self):
        """De bouw van de appliance-schijf moet een teruggekomen document laten mislukken."""
        script = (REPO / "tools" / "build_appliance_iso.sh").read_text(encoding="utf-8")
        self.assertIn("er zit nog een document in het systeem van de schijf", script)
        self.assertIn(r"$NF ~ /\.pdf$/", script)
        self.assertIn("unsquashfs -lln", script)

    def test_de_leesmij_beloofd_geen_documenten(self):
        """Wat op de schijf staat mag geen documenten of optieboeken beloven."""
        leesmij = (REPO / "deploy" / "appliance" / "LEESMIJ.TXT").read_text(encoding="utf-8")
        for woord in ("optieboek", "handleiding.pdf", "documenten", ".pdf"):
            self.assertNotIn(woord.lower(), leesmij.lower(),
                             f"de LEESMIJ op de schijf belooft nog {woord!r}")


if __name__ == "__main__":
    unittest.main()
