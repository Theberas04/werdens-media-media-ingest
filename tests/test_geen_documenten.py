"""Toets dat de documenten er niet meer in zitten, en er ook niet in kunnen terugkomen.

De documenten (de twaalf PDF's) zijn op verzoek van de eigenaar uit de software en van de schijven
gehaald. Deze toets bewaakt dat: geen enkel PDF in de projectmap, de documentatielijst leeg, en een
controle in de schijf-bouwer die een teruggekomen document laat mislukken in plaats van het stil op
de schijf van een klant te zetten.
"""
from __future__ import annotations

import re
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

    def test_de_controle_op_documenten_is_precies(self):
        """De bouwcontrole pakt onze documenten en laat de PDF's van het systeem zelf met rust.

        De eerste versie keek naar elke PDF in het systeem. Daarmee mislukte de bouw op de
        testpagina's van het afdrukprogramma (cups), die in elk Debian-systeem zitten en er horen
        te zijn. Het patroon staat daarom los in de bouw en wordt hier op echte paden getoetst.
        """
        script = (REPO / "tools" / "build_appliance_iso.sh").read_text(encoding="utf-8")
        app_map = re.search(r'^APP_MAP="([^"]*)"', script, re.M).group(1)
        ruw = re.search(r'^DOC_PATROON="(.*)"$', script, re.M).group(1)
        patroon = ruw.replace("${APP_MAP}", re.escape(app_map))

        van_het_systeem_zelf = [
            "squashfs-root/usr/share/cups/data/classified.pdf",
            "squashfs-root/usr/share/cups/data/default-testpage.pdf",
            "squashfs-root/usr/share/cups/data/form_english.pdf",
        ]
        onze_documenten = [
            f"squashfs-root{app_map}/docs/handleiding.pdf",
            f"squashfs-root{app_map}/naslag/ iets/anders.pdf",
            "squashfs-root/home/user/opties-250-uitbreidingen.pdf",
            "squashfs-root/tmp/meldpunt.pdf",
        ]
        for pad in van_het_systeem_zelf:
            self.assertIsNone(re.search(patroon, pad),
                              f"{pad} hoort de bouw niet te laten mislukken")
        for pad in onze_documenten:
            self.assertIsNotNone(re.search(patroon, pad),
                                 f"{pad} hoort de bouw juist wél te laten mislukken")

    def test_de_leesmij_beloofd_geen_documenten(self):
        """Wat op de schijf staat mag geen documenten of optieboeken beloven."""
        leesmij = (REPO / "deploy" / "appliance" / "LEESMIJ.TXT").read_text(encoding="utf-8")
        for woord in ("optieboek", "handleiding.pdf", "documenten", ".pdf"):
            self.assertNotIn(woord.lower(), leesmij.lower(),
                             f"de LEESMIJ op de schijf belooft nog {woord!r}")


if __name__ == "__main__":
    unittest.main()
